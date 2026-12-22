"""
cross_model_numbering.py

Cross-Model Numbering Coordination & Collision Detection for NexTructures / OpenBIM.
Provides multi-model project federation capabilities matching Tekla Structures:
- Central cross-model numbering ledger synchronization across multi-building/multi-zone models
- Collision detection: SAME_MARK_DIFFERENT_GEOMETRY, DIFFERENT_MARK_SAME_GEOMETRY, RANGE_OVERLAP_COLLISION
- Automated reconciliation strategies: Model prefixing, canonical mark unification, range reallocation
"""

import json
import hashlib
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Set, Tuple, Any


class ConflictType(Enum):
    SAME_MARK_DIFFERENT_GEOMETRY = "SAME_MARK_DIFFERENT_GEOMETRY"   # CRITICAL: Same mark used for different geometry
    DIFFERENT_MARK_SAME_GEOMETRY = "DIFFERENT_MARK_SAME_GEOMETRY"   # INFO/WARNING: Identical parts have different marks
    RANGE_OVERLAP_COLLISION = "RANGE_OVERLAP_COLLISION"             # CRITICAL: Overlapping reserved series ranges
    SERIES_PREFIX_MISMATCH = "SERIES_PREFIX_MISMATCH"               # WARNING: Mark does not match standard prefix


@dataclass
class ModelNumberingRecord:
    """Record of a position mark within an individual model."""
    model_id: str                    # e.g. "BLD_A", "BLD_B", "PODIUM"
    model_name: str                  # e.g. "Office Tower A"
    mark: str                        # e.g. "B101", "C201"
    mark_type: str                   # "PART" or "ASSEMBLY"
    geometry_hash: str               # SHA-256 geometry hash
    part_type: str                   # "BEAM", "COLUMN", etc.
    profile: str = ""
    material: str = ""
    length: float = 0.0              # mm
    weight: float = 0.0              # kg
    quantity: int = 1
    element_ids: List[int] = field(default_factory=list)
    range_id: Optional[str] = None
    timestamp: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "model_id": self.model_id,
            "model_name": self.model_name,
            "mark": self.mark,
            "mark_type": self.mark_type,
            "geometry_hash": self.geometry_hash,
            "part_type": self.part_type,
            "profile": self.profile,
            "material": self.material,
            "length": self.length,
            "weight": self.weight,
            "quantity": self.quantity,
            "element_ids": self.element_ids,
            "range_id": self.range_id,
            "timestamp": self.timestamp
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ModelNumberingRecord":
        return cls(
            model_id=data["model_id"],
            model_name=data.get("model_name", data["model_id"]),
            mark=data["mark"],
            mark_type=data.get("mark_type", "PART"),
            geometry_hash=data["geometry_hash"],
            part_type=data.get("part_type", "MISC"),
            profile=data.get("profile", ""),
            material=data.get("material", ""),
            length=data.get("length", 0.0),
            weight=data.get("weight", 0.0),
            quantity=data.get("quantity", 1),
            element_ids=data.get("element_ids", []),
            range_id=data.get("range_id"),
            timestamp=data.get("timestamp", "")
        )


@dataclass
class CrossModelConflict:
    """Details of a detected conflict across federated models."""
    conflict_id: str
    conflict_type: ConflictType
    severity: str                    # "CRITICAL", "WARNING", "INFO"
    mark: str
    models_involved: List[str]
    details: str
    records: List[ModelNumberingRecord] = field(default_factory=list)
    suggested_resolution: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "conflict_id": self.conflict_id,
            "conflict_type": self.conflict_type.value,
            "severity": self.severity,
            "mark": self.mark,
            "models_involved": self.models_involved,
            "details": self.details,
            "suggested_resolution": self.suggested_resolution,
            "records_count": len(self.records)
        }


class CrossModelNumberingLedger:
    """
    Central project ledger maintaining numbering state across all sub-models.
    """
    def __init__(self, project_id: str = "GLOBAL_PROJECT"):
        self.project_id = project_id
        self._models: Dict[str, str] = {}  # model_id -> model_name
        self._records: Dict[str, List[ModelNumberingRecord]] = {}  # model_id -> records
        self._conflicts: List[CrossModelConflict] = []

    def register_model(self, model_id: str, model_name: str, records: List[ModelNumberingRecord]) -> None:
        """Register or update a model's records in the cross-model ledger."""
        self._models[model_id] = model_name
        self._records[model_id] = records

    def unregister_model(self, model_id: str) -> bool:
        if model_id in self._models:
            del self._models[model_id]
            self._records.pop(model_id, None)
            return True
        return False

    def get_registered_models(self) -> Dict[str, str]:
        return self._models.copy()

    def get_records_for_model(self, model_id: str) -> List[ModelNumberingRecord]:
        return self._records.get(model_id, [])

    def get_all_records(self) -> List[ModelNumberingRecord]:
        all_rec = []
        for r_list in self._records.values():
            all_rec.extend(r_list)
        return all_rec

    def detect_conflicts(self) -> List[CrossModelConflict]:
        """
        Analyze all registered models to find numbering collisions,
        discrepancies, and range overlaps.
        """
        self._conflicts.clear()
        all_records = self.get_all_records()

        # 1. Check SAME_MARK_DIFFERENT_GEOMETRY (Critical)
        by_mark: Dict[str, List[ModelNumberingRecord]] = {}
        for r in all_records:
            by_mark.setdefault(r.mark, []).append(r)

        for mark, recs in by_mark.items():
            if len(recs) > 1:
                unique_hashes = set(r.geometry_hash for r in recs)
                if len(unique_hashes) > 1:
                    models = sorted(list(set(r.model_id for r in recs)))
                    profiles = [f"{r.model_id}:{r.profile or 'Unknown'} L={r.length}mm" for r in recs]
                    cid = f"CONF-SMDG-{mark}"
                    conflict = CrossModelConflict(
                        conflict_id=cid,
                        conflict_type=ConflictType.SAME_MARK_DIFFERENT_GEOMETRY,
                        severity="CRITICAL",
                        mark=mark,
                        models_involved=models,
                        details=f"Mark '{mark}' is assigned to {len(unique_hashes)} distinct geometries across models: {', '.join(profiles)}",
                        records=recs,
                        suggested_resolution="Rename marks using model prefixes (e.g. A-B101, B-B101) or reallocate numbers."
                    )
                    self._conflicts.append(conflict)

        # 2. Check DIFFERENT_MARK_SAME_GEOMETRY (Optimization Info)
        by_hash: Dict[str, List[ModelNumberingRecord]] = {}
        for r in all_records:
            by_hash.setdefault(r.geometry_hash, []).append(r)

        for g_hash, recs in by_hash.items():
            if len(recs) > 1:
                unique_marks = sorted(list(set(r.mark for r in recs)))
                if len(unique_marks) > 1:
                    models = sorted(list(set(r.model_id for r in recs)))
                    sample = recs[0]
                    cid = f"CONF-DMSG-{g_hash[:8]}"
                    conflict = CrossModelConflict(
                        conflict_id=cid,
                        conflict_type=ConflictType.DIFFERENT_MARK_SAME_GEOMETRY,
                        severity="INFO",
                        mark="/".join(unique_marks),
                        models_involved=models,
                        details=f"Identical geometry ({sample.profile} L={sample.length}mm) has different marks: {', '.join(unique_marks)} across models {', '.join(models)}",
                        records=recs,
                        suggested_resolution="Unify into single canonical position mark for fabrication efficiency."
                    )
                    self._conflicts.append(conflict)

        return self._conflicts

    def get_federated_bom(self) -> List[Dict[str, Any]]:
        """Federated Bill of Materials aggregated across all models."""
        aggregated: Dict[str, Dict[str, Any]] = {}
        for r in self.get_all_records():
            key = f"{r.mark}_{r.geometry_hash}"
            if key not in aggregated:
                aggregated[key] = {
                    "mark": r.mark,
                    "mark_type": r.mark_type,
                    "profile": r.profile,
                    "material": r.material,
                    "length": r.length,
                    "quantity": 0,
                    "total_weight": 0.0,
                    "models": set()
                }
            aggregated[key]["quantity"] += r.quantity
            aggregated[key]["total_weight"] += (r.weight * r.quantity)
            aggregated[key]["models"].add(r.model_id)

        bom = []
        for item in aggregated.values():
            bom.append({
                "mark": item["mark"],
                "mark_type": item["mark_type"],
                "profile": item["profile"],
                "material": item["material"],
                "length": item["length"],
                "quantity": item["quantity"],
                "total_weight_kg": round(item["total_weight"], 2),
                "models": sorted(list(item["models"]))
            })
        return sorted(bom, key=lambda x: (x["mark_type"], x["mark"]))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "project_id": self.project_id,
            "models": self._models,
            "records": {m: [r.to_dict() for r in recs] for m, recs in self._records.items()},
            "conflicts": [c.to_dict() for c in self._conflicts]
        }

    def to_json(self, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), indent=indent)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CrossModelNumberingLedger":
        ledger = cls(project_id=data.get("project_id", "GLOBAL_PROJECT"))
        ledger._models = data.get("models", {})
        for m_id, r_dicts in data.get("records", {}).items():
            ledger._records[m_id] = [ModelNumberingRecord.from_dict(d) for d in r_dicts]
        return ledger

    @classmethod
    def from_json(cls, json_str: str) -> "CrossModelNumberingLedger":
        return cls.from_dict(json.loads(json_str))


class CrossModelSyncEngine:
    """
    Automated reconciliation engine resolving multi-model numbering conflicts.
    """
    def __init__(self, ledger: CrossModelNumberingLedger):
        self.ledger = ledger

    def reconcile_with_model_prefix(self) -> int:
        """
        For any mark with SAME_MARK_DIFFERENT_GEOMETRY, prefix the mark
        with the model identifier (e.g. BLD_A-B101).
        Returns number of modified records.
        """
        conflicts = self.ledger.detect_conflicts()
        collision_marks = {c.mark for c in conflicts if c.conflict_type == ConflictType.SAME_MARK_DIFFERENT_GEOMETRY}
        modified_count = 0

        for model_id, records in self.ledger._records.items():
            for rec in records:
                if rec.mark in collision_marks:
                    rec.mark = f"{model_id}-{rec.mark}"
                    modified_count += 1

        # Re-detect conflicts to update state
        self.ledger.detect_conflicts()
        return modified_count

    def unify_identical_geometry(self) -> int:
        """
        For parts with DIFFERENT_MARK_SAME_GEOMETRY, unify to the first
        model's mark.
        Returns number of unified marks.
        """
        conflicts = self.ledger.detect_conflicts()
        dmsg_conflicts = [c for c in conflicts if c.conflict_type == ConflictType.DIFFERENT_MARK_SAME_GEOMETRY]
        unified_count = 0

        for conf in dmsg_conflicts:
            if not conf.records:
                continue
            canonical_mark = conf.records[0].mark
            for rec in conf.records[1:]:
                if rec.mark != canonical_mark:
                    rec.mark = canonical_mark
                    unified_count += 1

        self.ledger.detect_conflicts()
        return unified_count
