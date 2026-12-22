"""
assembly_numbering.py

Topological Assembly Numbering Engine for OpenBIM / NexTructures.
Provides deterministic, SHA-256 geometry- and topology-based assignment of Tekla-standard:
- Part Marks (e.g. 'w1', 'p1', 'f1', 'br1', 'tr1', 'pb1', 'm1')
- Assembly Marks (e.g. 'C1', 'B1', 'TR1', 'BR1', 'PL1', 'W1', 'F1', 'A1')
Includes comprehensive Bill of Materials (BOM) summary table generation with unit/total weights,
dimensions, material grades, profile sections, and component breakdowns.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
from datetime import datetime
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Tuple, Any, Set, Union


class MarkType(Enum):
    PART = "PART"
    ASSEMBLY = "ASSEMBLY"


@dataclass
class AssemblyTopologySignature:
    """Signature representing the topological structure of an assembly."""
    main_part_hash: str
    main_profile: str
    main_material: str
    main_type: str
    secondary_hashes: List[str] = field(default_factory=list)
    secondary_offsets: List[Tuple[float, float, float]] = field(default_factory=list)

    def compute_hash(self) -> str:
        """SHA-256 digest of the entire assembly topology."""
        data = {
            "main_part_hash": self.main_part_hash,
            "main_profile": self.main_profile,
            "main_material": self.main_material,
            "main_type": self.main_type,
            "secondaries": sorted(self.secondary_hashes),
            "offsets": sorted(self.secondary_offsets)
        }
        json_str = json.dumps(data, sort_keys=True)
        return hashlib.sha256(json_str.encode("utf-8")).hexdigest()


@dataclass
class PartMarkResult:
    element_id: int
    part_mark: str
    part_type_prefix: str
    geometry_hash: str
    quantity: int = 1


@dataclass
class AssemblyMarkResult:
    assembly_id: int
    assembly_mark: str
    main_part_id: int
    secondary_part_ids: List[int] = field(default_factory=list)
    topology_hash: str = ""
    quantity: int = 1


@dataclass
class BOMItem:
    """Detailed Bill of Materials item."""
    mark: str
    mark_type: str  # "PART" or "ASSEMBLY"
    name: str
    profile: str
    material: str
    quantity: int = 1
    length: float = 0.0          # mm
    width: float = 0.0           # mm (or flange width)
    thickness: float = 0.0       # mm (or flange thickness)
    unit_weight: float = 0.0     # kg
    total_weight: float = 0.0    # kg (unit_weight * quantity)
    area: float = 0.0            # m\u00b2 surface area
    element_ids: List[int] = field(default_factory=list)
    main_part_mark: str = ""
    secondary_marks: List[str] = field(default_factory=list)
    components_summary: Dict[str, int] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "mark": self.mark,
            "mark_type": self.mark_type,
            "name": self.name,
            "profile": self.profile,
            "material": self.material,
            "quantity": self.quantity,
            "length": round(self.length, 1),
            "width": round(self.width, 1),
            "thickness": round(self.thickness, 1),
            "unit_weight": round(self.unit_weight, 2),
            "total_weight": round(self.total_weight, 2),
            "area": round(self.area, 3),
            "element_ids": self.element_ids,
            "main_part_mark": self.main_part_mark,
            "secondary_marks": self.secondary_marks,
            "components_summary": self.components_summary,
        }


class AssemblyNumberingEngine:
    """
    Tekla-standard Topological & Deterministic Assembly Numbering Engine.
    
    Analyzes scene object geometry, cross-sectional profiles, material grades,
    and spatial connection topology to assign Tekla-standard:
    - Part Marks: lower-case prefixes (e.g. w1, p1, f1, br1, tr1)
    - Assembly Marks: upper-case prefixes (e.g. C1, B1, TR1, BR1, PL1, W1, F1)
    """

    # Tekla Standard Part Mark Prefixes
    DEFAULT_PART_PREFIXES = {
        "BEAM": "w",        # Web / main beam part
        "COLUMN": "w",      # Web / main column part
        "PLATE": "p",       # Plate / Baseplate / Endplate
        "BASEPLATE": "p",   # Baseplate
        "ENDPLATE": "p",    # Endplate
        "GUSSET": "p",      # Gusset plate
        "STIFFENER": "f",   # Flange / Stiffener / Fitting plate
        "FITTING": "f",     # Fitting plate
        "FLANGE": "f",      # Flange plate
        "BRACE": "br",      # Bracing part
        "BRACING": "br",    # Bracing part
        "TRUSS": "tr",      # Truss element
        "POLYBEAM": "pb",   # Polybeam part
        "WALL": "wl",       # Wall part
        "FOOTING": "ft",    # Footing part
        "MISC": "m",        # Miscellaneous
    }

    # Tekla Standard Assembly Mark Prefixes
    DEFAULT_ASSEMBLY_PREFIXES = {
        "COLUMN": "C",
        "BEAM": "B",
        "TRUSS": "TR",
        "BRACE": "BR",
        "BRACING": "BR",
        "PLATE": "PL",
        "BASEPLATE": "PL",
        "ENDPLATE": "PL",
        "GUSSET": "PL",
        "WALL": "W",
        "FOOTING": "F",
        "CONCRETE_BEAM": "CB",
        "CONCRETE_COLUMN": "CC",
        "SLAB": "S",
        "CAST_UNIT": "CU",
        "PAD_FOOTING": "F",
        "STRIP_FOOTING": "SF",
        "MISC": "A",
    }

    def __init__(
        self,
        length_tolerance: float = 1.0,
        hole_tolerance: float = 1.0,
        part_prefixes: Optional[Dict[str, str]] = None,
        assembly_prefixes: Optional[Dict[str, str]] = None,
    ):
        self.length_tolerance = length_tolerance
        self.hole_tolerance = hole_tolerance
        self.part_prefixes = part_prefixes or self.DEFAULT_PART_PREFIXES.copy()
        self.assembly_prefixes = assembly_prefixes or self.DEFAULT_ASSEMBLY_PREFIXES.copy()

        # State tracking for numbering series
        self._part_series_counters: Dict[str, int] = {}
        self._assembly_series_counters: Dict[str, int] = {}
        
        # Mappings
        self._part_hash_to_mark: Dict[str, str] = {}
        self._assembly_hash_to_mark: Dict[str, str] = {}
        
        # Quantity counters & object metadata caches
        self._part_mark_counts: Dict[str, int] = {}
        self._assembly_mark_counts: Dict[str, int] = {}
        self._part_objects_by_mark: Dict[str, List[Dict[str, Any]]] = {}
        self._assembly_records_by_mark: Dict[str, List[Dict[str, Any]]] = {}

    def _normalize(self, val: float) -> float:
        """Normalize floating point metric dimension using tolerance."""
        if self.length_tolerance <= 0:
            return round(val, 2)
        return round(val / self.length_tolerance) * self.length_tolerance

    def _get_part_prefix(self, element_type: str, profile: str = "", name: str = "") -> str:
        """Determines Tekla part mark prefix (e.g. 'w', 'p', 'f', 'br', 'tr')."""
        el_upper = element_type.upper()
        name_upper = name.upper()

        if "STIFFENER" in name_upper or "FITTING" in name_upper or "FLANGE" in name_upper:
            return "f"
        if "PLATE" in name_upper or "BASEPLATE" in name_upper or "GUSSET" in name_upper or "ENDPLATE" in name_upper:
            return "p"
        if "BRACE" in name_upper or "BRACING" in name_upper:
            return "br"
        if "TRUSS" in name_upper:
            return "tr"
        if "POLYBEAM" in name_upper:
            return "pb"
        
        return self.part_prefixes.get(el_upper, self.part_prefixes.get("MISC", "m"))

    def _get_assembly_prefix(self, element_type: str, name: str = "") -> str:
        """Determines Tekla assembly mark prefix (e.g. 'C', 'B', 'TR', 'BR', 'PL', 'CU', 'CB', 'CC')."""
        el_upper = element_type.upper()
        name_upper = name.upper()

        if el_upper in self.assembly_prefixes and el_upper not in ("MISC", "BEAM", "COLUMN"):
            return self.assembly_prefixes[el_upper]

        if "CAST_UNIT" in el_upper or "CAST_UNIT" in name_upper:
            return "CU"
        if "CONCRETE_BEAM" in el_upper:
            return "CB"
        if "CONCRETE_COLUMN" in el_upper:
            return "CC"
        if "FOOTING" in el_upper or "FOOTING" in name_upper:
            return "F"
        if "TRUSS" in name_upper or "TRUSS" in el_upper:
            return "TR"
        if "BRACE" in name_upper or "BRACING" in name_upper or "BRACE" in el_upper:
            return "BR"
        if "COLUMN" in el_upper or "COLUMN" in name_upper:
            return "C"
        if "BEAM" in el_upper or "BEAM" in name_upper:
            return "B"
        if "PLATE" in el_upper or "PLATE" in name_upper or "BASEPLATE" in el_upper or "ENDPLATE" in el_upper:
            return "PL"
        if "WALL" in el_upper or "WALL" in name_upper:
            return "W"

        return self.assembly_prefixes.get(el_upper, self.assembly_prefixes.get("MISC", "A"))

    def estimate_part_weight(self, profile_str: str, length_mm: float, dx: float = 0, dy: float = 0, dz: float = 0, obj_type: str = "BEAM") -> float:
        """
        Calculates theoretical steel weight in kg based on profile cross-section and length.
        Steel density = 7850 kg/m\u00b3.
        """
        p_str = profile_str.upper().strip()
        length_m = max(length_mm, max(dx, dy, dz)) / 1000.0
        if length_m <= 0:
            length_m = 1.0

        # 1. Plate profile (e.g. PL25*500*500, PL10x200x300, PL20)
        if "PL" in p_str or obj_type in ("PLATE", "BASEPLATE", "ENDPLATE", "GUSSET", "STIFFENER"):
            nums = re.findall(r"[-+]?\d*\.\d+|\d+", p_str)
            if len(nums) >= 3:
                t_mm = float(nums[0])
                l_mm = float(nums[1])
                w_mm = float(nums[2])
                vol_m3 = (t_mm / 1000.0) * (l_mm / 1000.0) * (w_mm / 1000.0)
                return vol_m3 * 7850.0
            elif len(nums) == 1:
                t_mm = float(nums[0])
                l_mm = max(dx, dy)
                w_mm = min(dx, dy) if min(dx, dy) > 0 else 200.0
                vol_m3 = (t_mm / 1000.0) * (l_mm / 1000.0) * (w_mm / 1000.0)
                return vol_m3 * 7850.0
            else:
                vol_m3 = (dx / 1000.0) * (dy / 1000.0) * (dz / 1000.0)
                return max(0.5, vol_m3 * 7850.0)

        # 2. AISC W-Shapes (e.g. W14X82 -> 82 lbs/ft = 122.0 kg/m)
        if p_str.startswith("W"):
            nums = re.findall(r"\d+", p_str)
            if len(nums) >= 2:
                weight_lb_ft = float(nums[1])
                weight_kg_m = weight_lb_ft * 1.48816
                return weight_kg_m * length_m

        # 3. European HEA shapes
        if "HEA" in p_str:
            nums = re.findall(r"\d+", p_str)
            size = int(nums[0]) if nums else 300
            table = {100: 16.7, 120: 19.9, 140: 24.7, 160: 30.4, 180: 35.5, 200: 42.3, 220: 50.5, 240: 60.3, 260: 68.2, 280: 76.4, 300: 88.3, 320: 97.6, 340: 105.0, 360: 112.0, 400: 125.0, 450: 140.0, 500: 155.0}
            weight_kg_m = table.get(size, size * 0.3)
            return weight_kg_m * length_m

        # 4. European HEB shapes
        if "HEB" in p_str:
            nums = re.findall(r"\d+", p_str)
            size = int(nums[0]) if nums else 300
            table = {100: 20.4, 120: 26.7, 140: 33.7, 160: 42.6, 180: 51.2, 200: 61.3, 220: 71.5, 240: 83.2, 260: 93.0, 280: 103.0, 300: 117.0, 320: 127.0, 340: 134.0, 360: 142.0, 400: 155.0, 450: 171.0, 500: 187.0}
            weight_kg_m = table.get(size, size * 0.4)
            return weight_kg_m * length_m

        # 5. European IPE shapes
        if "IPE" in p_str:
            nums = re.findall(r"\d+", p_str)
            size = int(nums[0]) if nums else 300
            table = {80: 6.0, 100: 8.1, 120: 10.4, 140: 12.9, 160: 15.8, 180: 18.8, 200: 22.4, 220: 26.2, 240: 30.7, 270: 36.1, 300: 42.2, 330: 49.1, 360: 57.1, 400: 66.3, 450: 77.6, 500: 90.7}
            weight_kg_m = table.get(size, size * 0.14)
            return weight_kg_m * length_m

        # 6. Hollow Structural Sections (RHS / SHS / CHS)
        if "RHS" in p_str or "SHS" in p_str or "HSS" in p_str:
            nums = re.findall(r"\d+", p_str)
            if len(nums) >= 3:
                h, b, t = float(nums[0]), float(nums[1]), float(nums[2])
                area_mm2 = 2 * (h + b - 2 * t) * t
                weight_kg_m = (area_mm2 / 1e6) * 7850.0
                return weight_kg_m * length_m

        # Default approximation
        return max(1.0, length_m * 45.0)

    def compute_part_geometry_hash(self, obj: Dict[str, Any]) -> str:
        """Computes deterministic SHA-256 hash of a single part's geometry & profile."""
        profile = str(obj.get("profile", "")).strip().upper()
        material = str(obj.get("material", "")).strip().upper()
        obj_type = str(obj.get("type", "")).strip().upper()
        
        dx = self._normalize(float(obj.get("dx", 0.0)))
        dy = self._normalize(float(obj.get("dy", 0.0)))
        dz = self._normalize(float(obj.get("dz", 0.0)))

        # Length determination based on main dimension axis
        length = max(dx, dy, dz)

        holes_val = obj.get("holes", "")
        if isinstance(holes_val, list):
            norm_holes = []
            for h in holes_val:
                if isinstance(h, (list, tuple)):
                    h_norm = tuple(round(coord / self.hole_tolerance) * self.hole_tolerance if self.hole_tolerance > 0 else round(coord, 2) for coord in h)
                    norm_holes.append(h_norm)
                elif isinstance(h, dict):
                    h_norm = {k: (round(v / self.hole_tolerance) * self.hole_tolerance if self.hole_tolerance > 0 and isinstance(v, (int, float)) else v) for k, v in h.items()}
                    norm_holes.append(h_norm)
                else:
                    norm_holes.append(str(h))
            holes_str = json.dumps(norm_holes, sort_keys=True)
        else:
            holes_str = str(holes_val)

        sig_data = {
            "type": obj_type,
            "profile": profile,
            "material": material,
            "dx": dx,
            "dy": dy,
            "dz": dz,
            "length": length,
            "cuts": str(obj.get("cuts", "")),
            "holes": holes_str,
        }
        json_str = json.dumps(sig_data, sort_keys=True)
        return hashlib.sha256(json_str.encode("utf-8")).hexdigest()

    def assign_part_mark(self, obj: Dict[str, Any]) -> str:
        """Assigns Tekla-standard Part Mark (e.g. w1, p1, f1, br1, tr1)."""
        # Preserve frozen / locked marks (e.g., imported from Tekla or released to shop)
        if obj.get("frozen") or obj.get("mark_frozen") or obj.get("is_frozen"):
            frozen_mark = obj.get("part_mark") or obj.get("mark")
            if frozen_mark:
                self._part_mark_counts[frozen_mark] = self._part_mark_counts.get(frozen_mark, 0) + 1
                self._part_objects_by_mark.setdefault(frozen_mark, []).append(obj)
                return str(frozen_mark)

        geom_hash = self.compute_part_geometry_hash(obj)
        
        if geom_hash in self._part_hash_to_mark:
            mark = self._part_hash_to_mark[geom_hash]
            self._part_mark_counts[mark] = self._part_mark_counts.get(mark, 0) + 1
            self._part_objects_by_mark.setdefault(mark, []).append(obj)
            return mark

        prefix = self._get_part_prefix(
            str(obj.get("type", "")),
            str(obj.get("profile", "")),
            str(obj.get("name", ""))
        )
        
        next_num = self._part_series_counters.get(prefix, 1)
        mark = f"{prefix}{next_num}"
        self._part_series_counters[prefix] = next_num + 1

        self._part_hash_to_mark[geom_hash] = mark
        self._part_mark_counts[mark] = 1
        self._part_objects_by_mark.setdefault(mark, []).append(obj)
        return mark

    def _detect_assemblies(self, scene_objects: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Topologically groups scene objects into Assemblies.
        Primary load-bearing elements (Columns, Beams, Trusses) act as assembly main parts.
        Secondary attachment parts (Plates, Stiffeners, Brackets) within spatial proximity 
        are merged into the primary member's assembly.
        """
        assemblies = []
        assigned_secondaries: Set[Any] = set()

        # Identify main parts vs secondary parts
        main_parts = []
        secondary_parts = []

        for obj in scene_objects:
            obj_type = str(obj.get("type", "")).upper()
            name_upper = str(obj.get("name", "")).upper()

            if (obj.get("is_main") or
                obj_type in ("COLUMN", "BEAM", "WALL", "FOOTING", "POLYBEAM", "TRUSS", "BRACE",
                             "CAST_UNIT", "CONCRETE_COLUMN", "CONCRETE_BEAM", "SLAB", "PAD_FOOTING", "STRIP_FOOTING") or
                ("COLUMN" in name_upper or "COL" in name_upper or "BEAM" in name_upper or "TRUSS" in name_upper or "GIRDER" in name_upper)):
                main_parts.append(obj)
            else:
                secondary_parts.append(obj)

        # Build assembly node for each main part
        for main_part in main_parts:
            m_cx = float(main_part.get("cx", 0.0))
            m_cy = float(main_part.get("cy", 0.0))
            m_cz = float(main_part.get("cz", 0.0))
            m_dx = float(main_part.get("dx", 0.0)) / 2.0 + 150.0  # Search tolerance margin
            m_dy = float(main_part.get("dy", 0.0)) / 2.0 + 150.0
            m_dz = float(main_part.get("dz", 0.0)) / 2.0 + 150.0

            attached_secondaries = []
            for sec in secondary_parts:
                sec_id = sec.get("id")
                if sec_id in assigned_secondaries:
                    continue
                
                s_cx = float(sec.get("cx", 0.0))
                s_cy = float(sec.get("cy", 0.0))
                s_cz = float(sec.get("cz", 0.0))

                # Check bounding box proximity attachment
                if (abs(s_cx - m_cx) <= m_dx and
                    abs(s_cy - m_cy) <= m_dy and
                    abs(s_cz - m_cz) <= m_dz):
                    attached_secondaries.append(sec)
                    assigned_secondaries.add(sec_id)

            assemblies.append({
                "main_part": main_part,
                "secondaries": attached_secondaries,
            })

        # Standalone secondary parts form plate/fitting assemblies
        for sec in secondary_parts:
            if sec.get("id") not in assigned_secondaries:
                assemblies.append({
                    "main_part": sec,
                    "secondaries": [],
                })

        return assemblies

    def assign_numbering(self, scene_objects: List[Dict[str, Any]]) -> Tuple[Dict[Any, str], Dict[Any, str]]:
        """
        Executes full Topological Part & Assembly Numbering pass on scene objects.
        Assigns Tekla Part Marks (w1, p1, f1, br1, tr1) and Assembly Marks (C1, B1, TR1, BR1, PL1).
        
        Returns:
            (part_marks_map, assembly_marks_map) mapping element_id -> mark_string.
            Also mutates scene_objects dicts in-place updating 'part_mark' & 'assembly_mark'.
        """
        part_marks_map: Dict[Any, str] = {}
        assembly_marks_map: Dict[Any, str] = {}

        if not scene_objects:
            return part_marks_map, assembly_marks_map

        # Reset state for fresh deterministic run
        self._part_series_counters.clear()
        self._assembly_series_counters.clear()
        self._part_hash_to_mark.clear()
        self._assembly_hash_to_mark.clear()
        self._part_mark_counts.clear()
        self._assembly_mark_counts.clear()
        self._part_objects_by_mark.clear()
        self._assembly_records_by_mark.clear()

        # Step 1: Assign Part Marks for all individual objects
        # Sort objects deterministically by type, profile, length, and id
        sorted_objects = sorted(
            scene_objects,
            key=lambda o: (
                str(o.get("type", "")),
                str(o.get("profile", "")),
                -max(float(o.get("dx", 0)), float(o.get("dy", 0)), float(o.get("dz", 0))),
                str(o.get("id", 0))
            )
        )

        for obj in sorted_objects:
            part_mark = self.assign_part_mark(obj)
            obj["part_mark"] = part_mark
            oid = obj.get("id")
            part_marks_map[oid] = part_mark
            if isinstance(oid, int):
                part_marks_map[str(oid)] = part_mark
            elif isinstance(oid, str) and oid.isdigit():
                part_marks_map[int(oid)] = part_mark

        # Step 2: Detect topological assemblies and assign Assembly Marks
        assemblies = self._detect_assemblies(sorted_objects)

        for ass in assemblies:
            main_part = ass["main_part"]
            secondaries = ass["secondaries"]

            main_hash = self.compute_part_geometry_hash(main_part)
            m_cx = float(main_part.get("cx", 0.0))
            m_cy = float(main_part.get("cy", 0.0))
            m_cz = float(main_part.get("cz", 0.0))

            sec_info = []
            for sec in secondaries:
                sec_hash = self.compute_part_geometry_hash(sec)
                rel_offset = (
                    self._normalize(float(sec.get("cx", 0.0)) - m_cx),
                    self._normalize(float(sec.get("cy", 0.0)) - m_cy),
                    self._normalize(float(sec.get("cz", 0.0)) - m_cz),
                )
                sec_info.append((sec_hash, rel_offset))

            top_sig = AssemblyTopologySignature(
                main_part_hash=main_hash,
                main_profile=str(main_part.get("profile", "")),
                main_material=str(main_part.get("material", "")),
                main_type=str(main_part.get("type", "")),
                secondary_hashes=[s[0] for s in sec_info],
                secondary_offsets=[s[1] for s in sec_info],
            )

            ass_hash = top_sig.compute_hash()

            if main_part.get("frozen") or main_part.get("assembly_mark_frozen") or main_part.get("is_frozen"):
                frozen_ass = main_part.get("assembly_mark") or main_part.get("assembly_number")
                if frozen_ass:
                    ass_mark = str(frozen_ass)
                    self._assembly_hash_to_mark[ass_hash] = ass_mark
                    self._assembly_mark_counts[ass_mark] = self._assembly_mark_counts.get(ass_mark, 0) + 1
                elif ass_hash in self._assembly_hash_to_mark:
                    ass_mark = self._assembly_hash_to_mark[ass_hash]
                    self._assembly_mark_counts[ass_mark] = self._assembly_mark_counts.get(ass_mark, 0) + 1
                else:
                    prefix = self._get_assembly_prefix(
                        str(main_part.get("type", "")),
                        str(main_part.get("name", ""))
                    )
                    next_num = self._assembly_series_counters.get(prefix, 1)
                    ass_mark = f"{prefix}{next_num}"
                    self._assembly_series_counters[prefix] = next_num + 1
                    self._assembly_hash_to_mark[ass_hash] = ass_mark
                    self._assembly_mark_counts[ass_mark] = 1
            elif ass_hash in self._assembly_hash_to_mark:
                ass_mark = self._assembly_hash_to_mark[ass_hash]
                self._assembly_mark_counts[ass_mark] = self._assembly_mark_counts.get(ass_mark, 0) + 1
            else:
                prefix = self._get_assembly_prefix(
                    str(main_part.get("type", "")),
                    str(main_part.get("name", ""))
                )
                next_num = self._assembly_series_counters.get(prefix, 1)
                ass_mark = f"{prefix}{next_num}"
                self._assembly_series_counters[prefix] = next_num + 1

                self._assembly_hash_to_mark[ass_hash] = ass_mark
                self._assembly_mark_counts[ass_mark] = 1

            self._assembly_records_by_mark.setdefault(ass_mark, []).append({
                "assembly_mark": ass_mark,
                "main_part": main_part,
                "secondaries": secondaries,
                "topology_hash": ass_hash,
            })

            # Assign assembly mark to main part & secondaries
            main_part["assembly_mark"] = ass_mark
            m_id = main_part.get("id")
            assembly_marks_map[m_id] = ass_mark
            if isinstance(m_id, int):
                assembly_marks_map[str(m_id)] = ass_mark
            elif isinstance(m_id, str) and m_id.isdigit():
                assembly_marks_map[int(m_id)] = ass_mark

            for sec in secondaries:
                sec["assembly_mark"] = ass_mark
                s_id = sec.get("id")
                assembly_marks_map[s_id] = ass_mark
                if isinstance(s_id, int):
                    assembly_marks_map[str(s_id)] = ass_mark
                elif isinstance(s_id, str) and s_id.isdigit():
                    assembly_marks_map[int(s_id)] = ass_mark

        return part_marks_map, assembly_marks_map

    # Alias for convenience and backward compatibility
    assign_marks = assign_numbering

    def assign_structural_elements(self, elements: List[Any], assemblies: Optional[List[Any]] = None) -> None:
        """Runs numbering on high-level StructuralElement and Assembly objects."""
        scene_objs = []
        elem_map = {}

        for el in elements:
            e_type = el.element_type.name if hasattr(getattr(el, "element_type", None), "name") else str(getattr(el, "element_type", "BEAM"))
            length_val = getattr(el, "length", None)
            if length_val is None:
                sp = getattr(el, "start_point", None)
                ep = getattr(el, "end_point", None)
                if sp and ep:
                    length_val = math.sqrt((ep.x - sp.x)**2 + (ep.y - sp.y)**2 + (ep.z - sp.z)**2)
                else:
                    length_val = 1000.0

            obj_dict = {
                "id": el.id,
                "name": getattr(el, "name", f"PART_{el.id}"),
                "type": e_type,
                "profile": getattr(el, "profile_string", "HEA300"),
                "material": getattr(el, "material_string", "S355JR"),
                "cx": 0.0, "cy": 0.0, "cz": 0.0,
                "dx": length_val, "dy": 200.0, "dz": 200.0
            }
            scene_objs.append(obj_dict)
            elem_map[el.id] = el

        part_map, ass_map = self.assign_numbering(scene_objs)

        for el_id, p_mark in part_map.items():
            if el_id in elem_map and hasattr(elem_map[el_id], "set_part_mark"):
                elem_map[el_id].set_part_mark(p_mark)

        if assemblies:
            for ass in assemblies:
                main_p = getattr(ass, "main_part", None)
                if main_p and main_p.id in ass_map and hasattr(ass, "set_assembly_mark"):
                    ass.set_assembly_mark(ass_map[main_p.id])

    def assign_preliminary_numbers(
        self,
        scene_objects: List[Dict[str, Any]],
        prefix_separator: str = "-"
    ) -> Dict[str, Dict[str, str]]:
        """
        Assigns preliminary marks to scene objects according to Tekla Structures 2022
        preliminary numbering workflow (e.g. preliminary part mark 'w-1', 'p-1', and
        preliminary assembly mark 'C-1', 'B-1', 'CU-1').
        
        Returns a mapping of element ID -> {'preliminary_mark': str, 'preliminary_assembly_mark': str}.
        Also writes 'preliminary_mark' and 'preliminary_assembly_mark' into scene_objects dictionaries.
        """
        results: Dict[str, Dict[str, str]] = {}
        part_counters: Dict[str, int] = {}
        ass_counters: Dict[str, int] = {}

        for obj in scene_objects:
            obj_id = str(obj.get("id", ""))
            el_type = str(obj.get("type", "BEAM"))
            name = str(obj.get("name", ""))
            
            p_prefix = self._get_part_prefix(el_type, str(obj.get("profile", "")), name)
            part_num = part_counters.get(p_prefix, 1)
            part_counters[p_prefix] = part_num + 1
            prelim_part = f"{p_prefix}{prefix_separator}{part_num}"

            a_prefix = self._get_assembly_prefix(el_type, name)
            ass_num = ass_counters.get(a_prefix, 1)
            ass_counters[a_prefix] = ass_num + 1
            prelim_ass = f"{a_prefix}{prefix_separator}{ass_num}"

            obj["preliminary_mark"] = prelim_part
            obj["preliminary_assembly_mark"] = prelim_ass
            results[obj_id] = {
                "preliminary_mark": prelim_part,
                "preliminary_assembly_mark": prelim_ass,
            }

        return results

    def get_bom_summary(self, scene_objects: Optional[List[Dict[str, Any]]] = None) -> List[Dict[str, Any]]:
        """
        Generates Bill of Materials summary report table.
        Returns a structured list of dictionaries with full physical metadata:
        - mark: Part Mark or Assembly Mark
        - quantity: Count of elements
        - mark_type: "PART" or "ASSEMBLY"
        - name: Part/Assembly name
        - profile: Profile cross-section
        - material: Material grade
        - length: Length in mm
        - unit_weight: Unit weight in kg
        - total_weight: Total weight in kg
        - components_summary: Dict of child part counts (for assemblies)
        """
        if scene_objects:
            self.assign_numbering(scene_objects)

        summary: List[Dict[str, Any]] = []

        # 1. Part Marks BOM entries
        for mark, count in self._part_mark_counts.items():
            objs = self._part_objects_by_mark.get(mark, [])
            sample = objs[0] if objs else {}
            prof = str(sample.get("profile", "HEA300"))
            mat = str(sample.get("material", "S355JR"))
            name = str(sample.get("name", f"Part {mark}"))
            dx = float(sample.get("dx", 0.0))
            dy = float(sample.get("dy", 0.0))
            dz = float(sample.get("dz", 0.0))
            length_val = max(dx, dy, dz) if max(dx, dy, dz) > 0 else 1000.0
            
            unit_wt = self.estimate_part_weight(prof, length_val, dx, dy, dz, str(sample.get("type", "BEAM")))
            tot_wt = unit_wt * count

            summary.append({
                "mark": mark,
                "quantity": count,
                "mark_type": "PART",
                "name": name,
                "profile": prof,
                "material": mat,
                "length": round(length_val, 1),
                "unit_weight": round(unit_wt, 2),
                "total_weight": round(tot_wt, 2),
                "element_ids": [o.get("id") for o in objs if o.get("id") is not None],
            })

        # 2. Assembly Marks BOM entries
        for mark, count in self._assembly_mark_counts.items():
            ass_recs = self._assembly_records_by_mark.get(mark, [])
            sample_rec = ass_recs[0] if ass_recs else {}
            main_p = sample_rec.get("main_part", {})
            secondaries = sample_rec.get("secondaries", [])
            
            prof = str(main_p.get("profile", "HEA300"))
            mat = str(main_p.get("material", "S355JR"))
            name = str(main_p.get("name", f"Assembly {mark}"))
            m_dx = float(main_p.get("dx", 0.0))
            m_dy = float(main_p.get("dy", 0.0))
            m_dz = float(main_p.get("dz", 0.0))
            length_val = max(m_dx, m_dy, m_dz) if max(m_dx, m_dy, m_dz) > 0 else 1000.0

            # Calculate total assembly unit weight (main part + secondaries)
            main_wt = self.estimate_part_weight(prof, length_val, m_dx, m_dy, m_dz, str(main_p.get("type", "BEAM")))
            sec_wt_sum = 0.0
            comp_counts: Dict[str, int] = {}
            main_p_mark = main_p.get("part_mark", "")
            if main_p_mark:
                comp_counts[main_p_mark] = comp_counts.get(main_p_mark, 0) + 1

            for sec in secondaries:
                s_prof = str(sec.get("profile", "PL20"))
                s_dx = float(sec.get("dx", 0.0))
                s_dy = float(sec.get("dy", 0.0))
                s_dz = float(sec.get("dz", 0.0))
                s_len = max(s_dx, s_dy, s_dz)
                sec_wt_sum += self.estimate_part_weight(s_prof, s_len, s_dx, s_dy, s_dz, str(sec.get("type", "PLATE")))
                s_mark = sec.get("part_mark", "")
                if s_mark:
                    comp_counts[s_mark] = comp_counts.get(s_mark, 0) + 1

            unit_ass_wt = main_wt + sec_wt_sum
            tot_ass_wt = unit_ass_wt * count

            all_elem_ids = []
            for rec in ass_recs:
                if rec.get("main_part", {}).get("id") is not None:
                    all_elem_ids.append(rec["main_part"]["id"])
                for s in rec.get("secondaries", []):
                    if s.get("id") is not None:
                        all_elem_ids.append(s["id"])

            summary.append({
                "mark": mark,
                "quantity": count,
                "mark_type": "ASSEMBLY",
                "name": name,
                "profile": prof,
                "material": mat,
                "length": round(length_val, 1),
                "unit_weight": round(unit_ass_wt, 2),
                "total_weight": round(tot_ass_wt, 2),
                "main_part_mark": main_p_mark,
                "components_summary": comp_counts,
                "element_ids": all_elem_ids,
            })

        return sorted(summary, key=lambda x: (x["mark_type"], x["mark"]))

    def get_detailed_bom(self, scene_objects: Optional[List[Dict[str, Any]]] = None) -> List[BOMItem]:
        """Returns strongly-typed list of BOMItem dataclass instances."""
        raw_summary = self.get_bom_summary(scene_objects)
        bom_items = []
        for r in raw_summary:
            bom_items.append(BOMItem(
                mark=r["mark"],
                mark_type=r["mark_type"],
                name=r.get("name", ""),
                profile=r.get("profile", ""),
                material=r.get("material", ""),
                quantity=r.get("quantity", 1),
                length=r.get("length", 0.0),
                unit_weight=r.get("unit_weight", 0.0),
                total_weight=r.get("total_weight", 0.0),
                element_ids=r.get("element_ids", []),
                main_part_mark=r.get("main_part_mark", ""),
                components_summary=r.get("components_summary", {}),
            ))
        return bom_items

    def generate_bom_markdown(self, scene_objects: Optional[List[Dict[str, Any]]] = None, title: str = "TEKLA BILL OF MATERIALS (BOM)") -> str:
        """Generates a clean GitHub Flavored Markdown table summary of the BOM."""
        summary = self.get_bom_summary(scene_objects)
        lines = [
            f"# {title}",
            "",
            "## Assembly Summary (A-Marks)",
            "| Assembly Mark | Name | Profile | Material | Length (mm) | Qty | Unit Wt (kg) | Total Wt (kg) | Components |",
            "|---|---|---|---|---|---|---|---|---|",
        ]
        
        ass_items = [s for s in summary if s["mark_type"] == "ASSEMBLY"]
        total_ass_weight = 0.0
        for a in ass_items:
            comps = ", ".join([f"{k}x{v}" for k, v in a.get("components_summary", {}).items()]) or "-"
            lines.append(f"| **{a['mark']}** | {a['name']} | {a['profile']} | {a['material']} | {a['length']} | {a['quantity']} | {a['unit_weight']} | {a['total_weight']} | {comps} |")
            total_ass_weight += a["total_weight"]

        lines.extend([
            "",
            f"**Total Fabricated Assembly Steel Weight:** {total_ass_weight:.2f} kg",
            "",
            "## Single Part Summary (W-Marks)",
            "| Part Mark | Name | Profile | Material | Length (mm) | Qty | Unit Wt (kg) | Total Wt (kg) |",
            "|---|---|---|---|---|---|---|---|",
        ])

        part_items = [s for s in summary if s["mark_type"] == "PART"]
        total_part_weight = 0.0
        for p in part_items:
            lines.append(f"| **{p['mark']}** | {p['name']} | {p['profile']} | {p['material']} | {p['length']} | {p['quantity']} | {p['unit_weight']} | {p['total_weight']} |")
            total_part_weight += p["total_weight"]

        lines.extend([
            "",
            f"**Total Single-Part Cut Weight:** {total_part_weight:.2f} kg",
            ""
        ])

        return "\n".join(lines)

    def generate_bom_html(self, scene_objects: Optional[List[Dict[str, Any]]] = None, project_name: str = "NexTructures OpenBIM Portal Frame") -> str:
        """Generates an HTML Bill of Materials report table."""
        summary = self.get_bom_summary(scene_objects)
        ass_items = [s for s in summary if s["mark_type"] == "ASSEMBLY"]
        part_items = [s for s in summary if s["mark_type"] == "PART"]

        ass_rows = ""
        tot_ass_wt = 0.0
        for a in ass_items:
            comps = ", ".join([f"<code>{k}</code>x{v}" for k, v in a.get("components_summary", {}).items()]) or "-"
            ass_rows += f"""
            <tr>
                <td><strong>{a['mark']}</strong></td>
                <td>{a['name']}</td>
                <td><span class="badge">{a['profile']}</span></td>
                <td>{a['material']}</td>
                <td style="text-align:right;">{a['length']}</td>
                <td style="text-align:center;"><strong>{a['quantity']}</strong></td>
                <td style="text-align:right;">{a['unit_weight']:.2f}</td>
                <td style="text-align:right;"><strong>{a['total_weight']:.2f}</strong></td>
                <td>{comps}</td>
            </tr>
            """
            tot_ass_wt += a["total_weight"]

        part_rows = ""
        tot_part_wt = 0.0
        for p in part_items:
            part_rows += f"""
            <tr>
                <td><strong>{p['mark']}</strong></td>
                <td>{p['name']}</td>
                <td><span class="badge">{p['profile']}</span></td>
                <td>{p['material']}</td>
                <td style="text-align:right;">{p['length']}</td>
                <td style="text-align:center;"><strong>{p['quantity']}</strong></td>
                <td style="text-align:right;">{p['unit_weight']:.2f}</td>
                <td style="text-align:right;"><strong>{p['total_weight']:.2f}</strong></td>
            </tr>
            """
            tot_part_wt += p["total_weight"]

        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Bill of Materials - {project_name}</title>
    <style>
        body {{ font-family: 'Segoe UI', Arial, sans-serif; background-color: #0f172a; color: #f8fafc; margin: 0; padding: 24px; }}
        h1, h2 {{ color: #38bdf8; }}
        .badge {{ background-color: #1e293b; color: #38bdf8; padding: 3px 8px; border-radius: 4px; font-family: Consolas, monospace; font-size: 12px; }}
        table {{ width: 100%; border-collapse: collapse; margin-bottom: 24px; background-color: #1e293b; border-radius: 8px; overflow: hidden; }}
        th, td {{ padding: 10px 14px; border-bottom: 1px solid #334155; font-size: 13px; }}
        th {{ background-color: #0284c7; color: #ffffff; text-align: left; }}
        tr:hover {{ background-color: #243248; }}
        .total-box {{ background-color: #0369a1; padding: 12px 18px; border-radius: 6px; font-weight: bold; margin-bottom: 24px; }}
    </style>
</head>
<body>
    <h1>Bill of Materials (BOM) Report</h1>
    <p>Project: <strong>{project_name}</strong> | Topological Tekla Series</p>
    
    <h2>1. Assemblies (A-Marks)</h2>
    <div class="total-box">Total Assembly Weight: {tot_ass_wt:.2f} kg ({tot_ass_wt/1000.0:.3f} tonnes)</div>
    <table>
        <thead>
            <tr>
                <th>Assembly Mark</th><th>Name</th><th>Profile</th><th>Material</th><th>Length (mm)</th><th>Qty</th><th>Unit Wt (kg)</th><th>Total Wt (kg)</th><th>Components</th>
            </tr>
        </thead>
        <tbody>{ass_rows}</tbody>
    </table>

    <h2>2. Single Parts (W-Marks)</h2>
    <div class="total-box">Total Part Weight: {tot_part_wt:.2f} kg ({tot_part_wt/1000.0:.3f} tonnes)</div>
    <table>
        <thead>
            <tr>
                <th>Part Mark</th><th>Name</th><th>Profile</th><th>Material</th><th>Length (mm)</th><th>Qty</th><th>Unit Wt (kg)</th><th>Total Wt (kg)</th>
            </tr>
        </thead>
        <tbody>{part_rows}</tbody>
    </table>
</body>
</html>
"""
        return html

    def compare_runs(
        self,
        baseline_data: Any,
        current_data: Any,
        baseline_rev: str = "0",
        current_rev: str = "1"
    ) -> NumberingDeltaReport:
        """Compares baseline numbering data with current numbering data."""
        return compare_numbering_runs(baseline_data, current_data, baseline_rev, current_rev)


class DeltaCategory(Enum):
    UNCHANGED = "UNCHANGED"
    MODIFIED = "MODIFIED"
    NEW = "NEW"
    DELETED = "DELETED"
    FROZEN_VIOLATION = "FROZEN_VIOLATION"


@dataclass
class DeltaItem:
    mark: str
    mark_type: str  # "PART" or "ASSEMBLY"
    category: DeltaCategory
    profile: str = ""
    baseline_profile: Optional[str] = None
    length: float = 0.0
    baseline_length: Optional[float] = None
    quantity: int = 1
    baseline_quantity: Optional[int] = None
    baseline_hash: Optional[str] = None
    current_hash: Optional[str] = None
    is_frozen: bool = False
    message: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "mark": self.mark,
            "mark_type": self.mark_type,
            "category": self.category.value,
            "profile": self.profile,
            "baseline_profile": self.baseline_profile,
            "length": self.length,
            "baseline_length": self.baseline_length,
            "quantity": self.quantity,
            "baseline_quantity": self.baseline_quantity,
            "baseline_hash": self.baseline_hash,
            "current_hash": self.current_hash,
            "is_frozen": self.is_frozen,
            "message": self.message,
        }


@dataclass
class NumberingDeltaReport:
    """Audit report comparing two distinct numbering releases or project revisions."""
    baseline_rev: str = "0"
    current_rev: str = "1"
    timestamp: str = field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    items: List[DeltaItem] = field(default_factory=list)

    @property
    def summary_counts(self) -> Dict[str, int]:
        counts: Dict[str, int] = {cat.value: 0 for cat in DeltaCategory}
        for item in self.items:
            counts[item.category.value] = counts.get(item.category.value, 0) + 1
        return counts

    def has_frozen_violations(self) -> bool:
        return any(item.category == DeltaCategory.FROZEN_VIOLATION for item in self.items)

    def get_violations(self) -> List[DeltaItem]:
        return [item for item in self.items if item.category == DeltaCategory.FROZEN_VIOLATION]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "baseline_rev": self.baseline_rev,
            "current_rev": self.current_rev,
            "timestamp": self.timestamp,
            "summary_counts": self.summary_counts,
            "has_frozen_violations": self.has_frozen_violations(),
            "items": [it.to_dict() for it in self.items],
        }

    def to_text(self) -> str:
        """Formatted ASCII transmittal report for shop audit logs."""
        counts = self.summary_counts
        lines = [
            "================================================================================",
            f"          NEXTRUCTURES NUMBERING DELTA AUDIT REPORT (Rev {self.baseline_rev} -> Rev {self.current_rev})",
            f"          Timestamp: {self.timestamp}",
            "================================================================================",
            f"Summary: UNCHANGED: {counts['UNCHANGED']} | MODIFIED: {counts['MODIFIED']} | NEW: {counts['NEW']} | DELETED: {counts['DELETED']} | FROZEN VIOLATIONS: {counts['FROZEN_VIOLATION']}",
            "--------------------------------------------------------------------------------",
        ]

        if self.has_frozen_violations():
            lines.extend([
                "*** CRITICAL ALERT: FROZEN MARK CLASHES DETECTED ***",
                "Shop drawing or CNC fabrication rework required! The following locked piece marks have changed geometry:",
            ])
            for v in self.get_violations():
                lines.append(f"  [!] {v.mark_type} Mark: {v.mark:<8} -> {v.message}")
            lines.append("--------------------------------------------------------------------------------")

        lines.extend([
            f"{'Type':<10} {'Mark':<8} {'Status':<18} {'Profile':<16} {'Len (mm)':<10} {'Qty':<6} {'Remark'}",
            f"{'-'*10} {'-'*8} {'-'*18} {'-'*16} {'-'*10} {'-'*6} {'-'*20}",
        ])

        for it in sorted(self.items, key=lambda x: (x.category != DeltaCategory.FROZEN_VIOLATION, x.mark_type, x.mark)):
            status = it.category.value
            prof = it.profile or it.baseline_profile or "-"
            length = f"{it.length:.1f}" if it.length > 0 else (f"{it.baseline_length:.1f}" if it.baseline_length else "-")
            qty = str(it.quantity)
            lines.append(f"{it.mark_type:<10} {it.mark:<8} {status:<18} {prof:<16} {length:<10} {qty:<6} {it.message}")

        lines.append("================================================================================")
        return "\n".join(lines)

    def to_html(self, project_name: str = "NexTructures OpenBIM Portal Frame") -> str:
        """Formatted HTML audit transmittal dashboard."""
        counts = self.summary_counts
        violation_alert = ""
        if self.has_frozen_violations():
            v_list = "".join([f"<li><strong>{v.mark_type} {v.mark}</strong>: {v.message}</li>" for v in self.get_violations()])
            violation_alert = f"""
            <div style="background-color: #ef4444; color: #ffffff; padding: 16px; border-radius: 8px; margin-bottom: 24px;">
                <h3 style="margin-top:0;">CRITICAL: FROZEN MARK CLASHES DETECTED</h3>
                <p>The following locked/issued marks have altered geometry downstream:</p>
                <ul>{v_list}</ul>
            </div>
            """

        badge_colors = {
            "UNCHANGED": "#64748b",
            "MODIFIED": "#f59e0b",
            "NEW": "#10b981",
            "DELETED": "#6366f1",
            "FROZEN_VIOLATION": "#ef4444",
        }

        rows = ""
        for it in sorted(self.items, key=lambda x: (x.category != DeltaCategory.FROZEN_VIOLATION, x.mark_type, x.mark)):
            bg = badge_colors.get(it.category.value, "#64748b")
            prof = it.profile or it.baseline_profile or "-"
            length = f"{it.length:.1f}" if it.length > 0 else (f"{it.baseline_length:.1f}" if it.baseline_length else "-")
            rows += f"""
            <tr>
                <td>{it.mark_type}</td>
                <td><strong>{it.mark}</strong></td>
                <td><span style="background-color:{bg}; color:#fff; padding:3px 8px; border-radius:4px; font-size:11px; font-weight:bold;">{it.category.value}</span></td>
                <td><code>{prof}</code></td>
                <td style="text-align:right;">{length}</td>
                <td style="text-align:center;">{it.quantity}</td>
                <td>{it.message}</td>
            </tr>
            """

        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Numbering Delta Audit - Rev {self.baseline_rev} vs Rev {self.current_rev}</title>
    <style>
        body {{ font-family: 'Segoe UI', Arial, sans-serif; background-color: #0f172a; color: #f8fafc; margin: 0; padding: 24px; }}
        h1, h2 {{ color: #38bdf8; }}
        table {{ width: 100%; border-collapse: collapse; margin-bottom: 24px; background-color: #1e293b; border-radius: 8px; overflow: hidden; }}
        th, td {{ padding: 10px 14px; border-bottom: 1px solid #334155; font-size: 13px; }}
        th {{ background-color: #0284c7; color: #ffffff; text-align: left; }}
        tr:hover {{ background-color: #243248; }}
        .stats-grid {{ display: flex; gap: 16px; margin-bottom: 24px; }}
        .stat-card {{ background-color: #1e293b; padding: 14px 20px; border-radius: 6px; flex: 1; border-left: 4px solid #0284c7; }}
        .stat-title {{ font-size: 12px; color: #94a3b8; text-transform: uppercase; }}
        .stat-val {{ font-size: 24px; font-weight: bold; margin-top: 4px; }}
    </style>
</head>
<body>
    <h1>Numbering Delta Audit Report</h1>
    <p>Project: <strong>{project_name}</strong> | Baseline: <strong>Rev {self.baseline_rev}</strong> &rarr; Current: <strong>Rev {self.current_rev}</strong> | Timestamp: {self.timestamp}</p>
    
    {violation_alert}

    <div class="stats-grid">
        <div class="stat-card" style="border-left-color: #64748b;"><div class="stat-title">Unchanged</div><div class="stat-val">{counts['UNCHANGED']}</div></div>
        <div class="stat-card" style="border-left-color: #f59e0b;"><div class="stat-title">Modified</div><div class="stat-val">{counts['MODIFIED']}</div></div>
        <div class="stat-card" style="border-left-color: #10b981;"><div class="stat-title">New Parts</div><div class="stat-val">{counts['NEW']}</div></div>
        <div class="stat-card" style="border-left-color: #6366f1;"><div class="stat-title">Deleted</div><div class="stat-val">{counts['DELETED']}</div></div>
        <div class="stat-card" style="border-left-color: #ef4444;"><div class="stat-title">Frozen Violations</div><div class="stat-val" style="color:#ef4444;">{counts['FROZEN_VIOLATION']}</div></div>
    </div>

    <h2>Audit Comparison Details</h2>
    <table>
        <thead>
            <tr>
                <th>Type</th><th>Mark</th><th>Delta Status</th><th>Profile</th><th>Length (mm)</th><th>Qty</th><th>Remark / Change Explanation</th>
            </tr>
        </thead>
        <tbody>{rows}</tbody>
    </table>
</body>
</html>
"""
        return html


def _normalize_input_records(data: Any) -> Tuple[Dict[Tuple[str, str], Dict[str, Any]], Dict[str, Any]]:
    """
    Extracts a normalized mapping of (mark_type, mark) -> item_dict and element_hashes.
    Supports BOM summary lists, scene objects, or AssemblyNumberingEngine instances.
    """
    records: Dict[Tuple[str, str], Dict[str, Any]] = {}
    engine = AssemblyNumberingEngine()

    if isinstance(data, AssemblyNumberingEngine):
        bom = data.get_bom_summary()
        for b in bom:
            key = (b["mark_type"], b["mark"])
            records[key] = dict(b)
        return records, {}

    if not isinstance(data, (list, tuple)):
        return records, {}

    if not data:
        return records, {}

    first = data[0]
    # Check if this is already a BOMItem or BOM dictionary
    if isinstance(first, dict) and "mark_type" in first and "mark" in first:
        for b in data:
            key = (b["mark_type"], b["mark"])
            records[key] = dict(b)
        return records, {}
    elif hasattr(first, "mark_type") and hasattr(first, "mark"):
        for b in data:
            key = (b.mark_type, b.mark)
            records[key] = b.to_dict() if hasattr(b, "to_dict") else vars(b)
        return records, {}

    # Otherwise, data is scene_objects list
    normalized_scene: List[Dict[str, Any]] = []
    for obj in data:
        if isinstance(obj, dict):
            normalized_scene.append(dict(obj))
        else:
            e_type = getattr(obj, "element_type", "BEAM")
            e_type_str = e_type.name if hasattr(e_type, "name") else str(e_type)
            normalized_scene.append({
                "id": getattr(obj, "id", 0),
                "name": getattr(obj, "name", "ELEM"),
                "type": e_type_str,
                "profile": getattr(obj, "profile_string", "HEA300"),
                "material": getattr(obj, "material_string", "S355JR"),
                "part_mark": getattr(obj, "_part_mark", ""),
                "frozen": getattr(obj, "mark_frozen", False) or getattr(obj, "frozen", False),
                "dx": getattr(obj, "length", 0.0),
                "dy": 0.0,
                "dz": 0.0,
            })

    # Run numbering pass
    engine.assign_numbering(normalized_scene)
    bom = engine.get_bom_summary(normalized_scene)

    # Map frozen flags and geom hashes per mark
    frozen_marks: Set[str] = set()
    mark_hashes: Dict[str, str] = {}
    for obj in normalized_scene:
        m = obj.get("part_mark") or obj.get("mark")
        if m:
            if obj.get("frozen") or obj.get("mark_frozen") or obj.get("is_frozen"):
                frozen_marks.add(str(m))
            h = engine.compute_part_geometry_hash(obj)
            mark_hashes[str(m)] = h

    for b in bom:
        key = (b["mark_type"], b["mark"])
        item = dict(b)
        if b["mark"] in frozen_marks:
            item["is_frozen"] = True
        if b["mark"] in mark_hashes:
            item["hash"] = mark_hashes[b["mark"]]
        records[key] = item

    return records, mark_hashes


def compare_numbering_runs(
    baseline_data: Any,
    current_data: Any,
    baseline_rev: str = "0",
    current_rev: str = "1"
) -> NumberingDeltaReport:
    """
    Compares two distinct numbering runs / BOM snapshots and audits changes:
    - UNCHANGED: Geometry, profile, and quantity are identical.
    - MODIFIED: Element existed in baseline, but profile, length, cuts, holes, or quantity changed.
    - NEW: Element introduced in current revision.
    - DELETED: Element removed since baseline revision.
    - FROZEN_VIOLATION: Locked/frozen element was altered downstream (Critical shop alert!).
    """
    baseline_records, _ = _normalize_input_records(baseline_data)
    current_records, _ = _normalize_input_records(current_data)

    all_keys = set(baseline_records.keys()) | set(current_records.keys())
    delta_items: List[DeltaItem] = []

    for key in sorted(all_keys, key=lambda k: (k[0], k[1])):
        mark_type, mark = key
        in_baseline = key in baseline_records
        in_current = key in current_records

        if in_baseline and not in_current:
            b = baseline_records[key]
            delta_items.append(DeltaItem(
                mark=mark,
                mark_type=mark_type,
                category=DeltaCategory.DELETED,
                baseline_profile=b.get("profile"),
                baseline_length=b.get("length", 0.0),
                baseline_quantity=b.get("quantity", 1),
                quantity=0,
                baseline_hash=b.get("hash"),
                is_frozen=b.get("is_frozen", False),
                message=f"Removed from model since Rev {baseline_rev}",
            ))
        elif in_current and not in_baseline:
            c = current_records[key]
            delta_items.append(DeltaItem(
                mark=mark,
                mark_type=mark_type,
                category=DeltaCategory.NEW,
                profile=c.get("profile", ""),
                length=c.get("length", 0.0),
                quantity=c.get("quantity", 1),
                current_hash=c.get("hash"),
                is_frozen=c.get("is_frozen", False),
                message=f"New {mark_type.lower()} introduced in Rev {current_rev}",
            ))
        else:
            b = baseline_records[key]
            c = current_records[key]
            is_frozen = bool(b.get("is_frozen") or c.get("is_frozen"))

            # Check geometry / profile delta
            b_prof = str(b.get("profile", "")).strip().upper()
            c_prof = str(c.get("profile", "")).strip().upper()
            b_len = float(b.get("length", 0.0))
            c_len = float(c.get("length", 0.0))
            b_hash = b.get("hash")
            c_hash = c.get("hash")

            geom_modified = False
            mod_reasons = []

            if b_hash and c_hash:
                if b_hash != c_hash:
                    geom_modified = True
                    mod_reasons.append("Geometry/cuts/holes modified")
            elif b_prof != c_prof:
                geom_modified = True
                mod_reasons.append(f"Profile changed ({b_prof} -> {c_prof})")
            elif abs(b_len - c_len) > 1.0:
                geom_modified = True
                mod_reasons.append(f"Length changed ({b_len:.1f} -> {c_len:.1f} mm)")

            b_qty = int(b.get("quantity", 1))
            c_qty = int(c.get("quantity", 1))
            if b_qty != c_qty:
                mod_reasons.append(f"Quantity changed ({b_qty} -> {c_qty})")

            # Determine category
            if is_frozen and geom_modified:
                cat = DeltaCategory.FROZEN_VIOLATION
                msg = f"CRITICAL: Mark is FROZEN/ISSUED but altered in Rev {current_rev}! {', '.join(mod_reasons)}"
            elif geom_modified or (b_qty != c_qty):
                cat = DeltaCategory.MODIFIED
                msg = ", ".join(mod_reasons)
            else:
                cat = DeltaCategory.UNCHANGED
                msg = "Identical geometry and schedule"

            delta_items.append(DeltaItem(
                mark=mark,
                mark_type=mark_type,
                category=cat,
                profile=c.get("profile", ""),
                baseline_profile=b_prof,
                length=c_len,
                baseline_length=b_len,
                quantity=c_qty,
                baseline_quantity=b_qty,
                baseline_hash=b_hash,
                current_hash=c_hash,
                is_frozen=is_frozen,
                message=msg,
            ))

    return NumberingDeltaReport(
        baseline_rev=baseline_rev,
        current_rev=current_rev,
        items=delta_items,
    )

compute_numbering_deltas = compare_numbering_runs
