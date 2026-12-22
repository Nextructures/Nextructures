import hashlib
import json
from dataclasses import dataclass, field
from typing import Optional
from enum import Enum


class PartType(Enum):
    BEAM = 'B'
    COLUMN = 'C'
    PLATE = 'PL'
    BRACE = 'BR'
    STIFFENER = 'ST'
    MISC = 'M'


@dataclass
class NumberingSeries:
    prefix: str
    start_number: int = 1
    current_number: int = 1
    
    def next_mark(self) -> str:
        mark = f"{self.prefix}{self.current_number}"
        self.current_number += 1
        return mark
    
    def reset(self) -> None:
        self.current_number = self.start_number


@dataclass
class PartGeometrySignature:
    """All geometric properties that define a unique part."""
    profile_string: str
    material_grade: str
    length: float                    # mm, rounded
    hole_topology: str = ''          # Serialized hole positions
    cut_topology: str = ''           # Serialized cut geometry
    fitting_planes: str = ''         # Serialized fitting data
    contour_hash: str = ''           # Hash of contour points for plates
    
    def compute_hash(self) -> str:
        """SHA-256 hash of all geometric properties."""
        data = {
            "profile": self.profile_string,
            "material": self.material_grade,
            "length": self.length,
            "holes": self.hole_topology,
            "cuts": self.cut_topology,
            "fittings": self.fitting_planes,
            "contour": self.contour_hash
        }
        json_str = json.dumps(data, sort_keys=True)
        return hashlib.sha256(json_str.encode('utf-8')).hexdigest()


@dataclass
class PositionMark:
    mark: str              # e.g., 'B1', 'C3', 'PL7'
    part_type: PartType
    geometry_hash: str
    quantity: int = 1
    part_ids: list[int] = field(default_factory=list)


class NumberingEngine:
    """Deterministic numbering engine for structural parts."""
    def __init__(self, length_tolerance: float = 1.0, numbering_series: dict[PartType, NumberingSeries] | None = None):
        self.length_tolerance = length_tolerance
        if numbering_series is None:
            self.numbering_series = {
                PartType.BEAM: NumberingSeries('B', 1),
                PartType.COLUMN: NumberingSeries('C', 1),
                PartType.PLATE: NumberingSeries('PL', 1),
                PartType.BRACE: NumberingSeries('BR', 1),
                PartType.STIFFENER: NumberingSeries('ST', 1),
                PartType.MISC: NumberingSeries('M', 1),
            }
        else:
            self.numbering_series = numbering_series
            
        # Internal state
        self._parts_registry: dict[int, tuple[PartType, PartGeometrySignature]] = {}
        self._marks_by_hash: dict[str, PositionMark] = {}
        self._part_to_mark: dict[int, PositionMark] = {}
        
    def register_part(self, part_id: int, part_type: PartType, signature: PartGeometrySignature) -> PositionMark:
        """Register a part and get/assign its position mark."""
        # Normalize length based on tolerance
        signature.length = GeometricHash.normalize_length(signature.length, self.length_tolerance)
        self._parts_registry[part_id] = (part_type, signature)
        
        geom_hash = signature.compute_hash()
        
        if geom_hash in self._marks_by_hash:
            mark = self._marks_by_hash[geom_hash]
            if part_id not in mark.part_ids:
                mark.quantity += 1
                mark.part_ids.append(part_id)
        else:
            # Generate new mark
            series = self.numbering_series.get(part_type, self.numbering_series.get(PartType.MISC))
            if series is None:
                series = NumberingSeries('M', 1) # Fallback
            new_mark_str = series.next_mark()
            
            mark = PositionMark(
                mark=new_mark_str,
                part_type=part_type,
                geometry_hash=geom_hash,
                quantity=1,
                part_ids=[part_id]
            )
            self._marks_by_hash[geom_hash] = mark
            
        self._part_to_mark[part_id] = mark
        return mark

    def run_numbering(self, parts: list[tuple[int, PartType, PartGeometrySignature]]) -> dict[int, PositionMark]:
        """Run numbering on all parts. Returns mapping of part_id -> PositionMark."""
        # Optional optimization: reset numbering and renumber all provided parts
        # If we just want to process a batch of new parts:
        for part_id, part_type, sig in parts:
            self.register_part(part_id, part_type, sig)
        return self._part_to_mark.copy()

    def get_mark(self, part_id: int) -> Optional[PositionMark]:
        return self._part_to_mark.get(part_id)

    def get_parts_by_mark(self, mark: str) -> list[int]:
        for pos_mark in self._marks_by_hash.values():
            if pos_mark.mark == mark:
                return pos_mark.part_ids
        return []

    def get_summary(self) -> dict[str, int]:
        """Returns mark -> quantity summary."""
        return {pm.mark: pm.quantity for pm in self._marks_by_hash.values()}

    def renumber(self) -> dict[int, PositionMark]:
        """Clear all marks and re-run numbering."""
        for series in self.numbering_series.values():
            series.reset()
            
        old_registry = self._parts_registry.copy()
        
        self._marks_by_hash.clear()
        self._part_to_mark.clear()
        self._parts_registry.clear()
        
        # Sort by part type and then profile, then length to ensure deterministic numbering order
        sorted_parts = sorted(
            old_registry.items(), 
            key=lambda item: (item[1][0].value, item[1][1].profile_string, -item[1][1].length)
        )
        
        for part_id, (part_type, sig) in sorted_parts:
            self.register_part(part_id, part_type, sig)
            
        return self._part_to_mark.copy()

    def export_bom(self) -> list[dict]:
        """Export Bill of Materials."""
        bom = []
        for geom_hash, pos_mark in self._marks_by_hash.items():
            if not pos_mark.part_ids:
                continue
            
            sample_part_id = pos_mark.part_ids[0]
            _, sig = self._parts_registry[sample_part_id]
            
            bom.append({
                "Mark": pos_mark.mark,
                "Quantity": pos_mark.quantity,
                "Profile": sig.profile_string,
                "Material": sig.material_grade,
                "Length": sig.length,
                "PartType": pos_mark.part_type.name
            })
            
        # Sort BOM by PartType then Mark
        return sorted(bom, key=lambda row: (row["PartType"], row["Mark"]))


class GeometricHash:
    """Helper class to compute deterministic geometry hashes."""
    
    @staticmethod
    def hash_holes(holes: list[dict]) -> str:
        """Create deterministic hash of hole topology."""
        if not holes:
            return ""
        # Sort holes deterministically to ensure same hash regardless of order
        sorted_holes = sorted(holes, key=lambda h: (h.get('x', 0), h.get('y', 0), h.get('z', 0), h.get('dia', 0)))
        return hashlib.sha256(json.dumps(sorted_holes).encode('utf-8')).hexdigest()

    @staticmethod
    def hash_contour(points: list[tuple[float, float, float]]) -> str:
        """Create deterministic hash of contour geometry."""
        if not points:
            return ""
        # Don't sort points as the order defines the polygon contour, but we could find a canonical start point
        # For simplicity, we just round them to ensure float inaccuracies don't change hash
        rounded_points = [(round(p[0], 2), round(p[1], 2), round(p[2], 2)) for p in points]
        return hashlib.sha256(json.dumps(rounded_points).encode('utf-8')).hexdigest()

    @staticmethod
    def hash_cuts(cuts: list[dict]) -> str:
        """Create deterministic hash of cut geometry."""
        if not cuts:
            return ""
        sorted_cuts = sorted(cuts, key=lambda c: json.dumps(c, sort_keys=True))
        return hashlib.sha256(json.dumps(sorted_cuts).encode('utf-8')).hexdigest()

    @staticmethod  
    def normalize_length(length: float, tolerance: float = 1.0) -> float:
        """Round length to tolerance."""
        if tolerance <= 0:
            return length
        return round(length / tolerance) * tolerance
