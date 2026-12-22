"""
numbering_series.py

Advanced Numbering Series & Range Allocation Manager for NexTructures / OpenBIM.
Provides enterprise-grade Tekla Structures commercial parity for:
- Multi-series prefix management (Columns C100-C499, Beams B500-B999, Braces BR1000-BR1499, etc.)
- Contractor & phase reserved range block allocation with capacity tracking & collision checks
- Flexible renumbering policies: REUSE_OLD_NUMBERS, KEEP_EXISTING_NUMBERS, and FORCE_SEQUENTIAL
- Part and assembly geometry signature matching with tolerance
"""

import hashlib
import json
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Set, Tuple, Any, Union


class NumberingPolicy(Enum):
    """Renumbering rules matching Tekla Structures numbering settings."""
    KEEP_EXISTING_NUMBERS = "KEEP_EXISTING_NUMBERS"  # Retain mark if geometry unchanged; allocate new for changes
    REUSE_OLD_NUMBERS = "REUSE_OLD_NUMBERS"          # Recycle released/deleted position numbers first
    FORCE_SEQUENTIAL = "FORCE_SEQUENTIAL"            # Renumber all parts sequentially from start number


class PartTypeEnum(Enum):
    BEAM = "BEAM"
    COLUMN = "COLUMN"
    PLATE = "PLATE"
    BRACE = "BRACE"
    STIFFENER = "STIFFENER"
    TRUSS = "TRUSS"
    POLYBEAM = "POLYBEAM"
    FOOTING = "FOOTING"
    WALL = "WALL"
    MISC = "MISC"


@dataclass
class NumberingRange:
    """A designated range block reserved for a specific contractor, phase, or zone."""
    range_id: str
    prefix: str
    start_number: int
    end_number: int
    assigned_to: str = "Default"
    description: str = ""
    current_number: int = 0
    used_numbers: Set[int] = field(default_factory=set)
    released_numbers: Set[int] = field(default_factory=set)

    def __post_init__(self):
        if self.start_number > self.end_number:
            raise ValueError(f"Invalid range: start_number ({self.start_number}) cannot exceed end_number ({self.end_number})")
        if self.current_number < self.start_number:
            self.current_number = self.start_number

    @property
    def capacity(self) -> int:
        """Total numbers in this range block."""
        return self.end_number - self.start_number + 1

    @property
    def used_count(self) -> int:
        return len(self.used_numbers)

    @property
    def available_count(self) -> int:
        return max(0, self.capacity - self.used_count)

    @property
    def utilization_ratio(self) -> float:
        if self.capacity <= 0:
            return 1.0
        return min(1.0, self.used_count / self.capacity)

    @property
    def is_exhausted(self) -> bool:
        if self.released_numbers:
            return False
        return self.current_number > self.end_number and self.used_count >= self.capacity

    def contains(self, number: int) -> bool:
        return self.start_number <= number <= self.end_number

    def mark_used(self, number: int) -> bool:
        """Explicitly record a number as occupied."""
        if not self.contains(number):
            return False
        self.used_numbers.add(number)
        if number in self.released_numbers:
            self.released_numbers.remove(number)
        if number >= self.current_number:
            self.current_number = number + 1
        return True

    def release(self, number: int) -> bool:
        """Release a number back for reuse."""
        if number in self.used_numbers:
            self.used_numbers.remove(number)
            self.released_numbers.add(number)
            return True
        return False

    def allocate_next(self, reuse_old: bool = False) -> int:
        """Allocate next number in range according to reuse policy."""
        # 1. Try recycling released number if requested
        if reuse_old and self.released_numbers:
            num = sorted(self.released_numbers)[0]
            self.released_numbers.remove(num)
            self.used_numbers.add(num)
            return num

        # 2. Sequential advance
        while self.current_number <= self.end_number:
            candidate = self.current_number
            self.current_number += 1
            if candidate not in self.used_numbers:
                self.used_numbers.add(candidate)
                return candidate

        # 3. Fallback: check released even if reuse_old was false when range is full
        if self.released_numbers:
            num = sorted(self.released_numbers)[0]
            self.released_numbers.remove(num)
            self.used_numbers.add(num)
            return num

        raise OverflowError(f"Numbering range [{self.range_id}] for prefix '{self.prefix}' is exhausted ({self.start_number}-{self.end_number})")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "range_id": self.range_id,
            "prefix": self.prefix,
            "start_number": self.start_number,
            "end_number": self.end_number,
            "assigned_to": self.assigned_to,
            "description": self.description,
            "current_number": self.current_number,
            "used_numbers": sorted(list(self.used_numbers)),
            "released_numbers": sorted(list(self.released_numbers)),
            "capacity": self.capacity,
            "utilization_ratio": round(self.utilization_ratio, 4)
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "NumberingRange":
        nr = cls(
            range_id=data["range_id"],
            prefix=data["prefix"],
            start_number=data["start_number"],
            end_number=data["end_number"],
            assigned_to=data.get("assigned_to", "Default"),
            description=data.get("description", ""),
            current_number=data.get("current_number", data["start_number"])
        )
        nr.used_numbers = set(data.get("used_numbers", []))
        nr.released_numbers = set(data.get("released_numbers", []))
        return nr


@dataclass
class NumberingSeriesConfig:
    """Configuration definition for a prefix series."""
    prefix: str
    part_type: str
    default_start: int = 1
    default_step: int = 1
    allocated_ranges: List[str] = field(default_factory=list)


class RangeAllocationManager:
    """
    Manages multi-series numbering ranges, reservations, and overlap detection.
    """
    def __init__(self):
        self._ranges: Dict[str, NumberingRange] = {}
        self._init_default_ranges()

    def _init_default_ranges(self):
        """Standard structural series allocation."""
        defaults = [
            NumberingRange("RANGE-COL-STD", "C", 100, 499, "General Fabrication", "Main structural columns"),
            NumberingRange("RANGE-BEAM-STD", "B", 500, 999, "General Fabrication", "Primary and secondary beams"),
            NumberingRange("RANGE-BRACE-STD", "BR", 1000, 1499, "General Fabrication", "Vertical and roof bracing"),
            NumberingRange("RANGE-PLATE-STD", "PL", 2000, 2999, "Plate Shop", "Connection and gusset plates"),
            NumberingRange("RANGE-STIFF-STD", "ST", 3000, 3499, "Plate Shop", "Web and flange stiffeners"),
            NumberingRange("RANGE-TRUSS-STD", "TR", 4000, 4499, "Truss Shop", "Pipe and angle trusses"),
            NumberingRange("RANGE-ASS-STD", "A", 1, 999, "Assembly Yard", "Default assembly series"),
        ]
        for r in defaults:
            self._ranges[r.range_id] = r

    def add_range(self, range_obj: NumberingRange) -> None:
        self._ranges[range_obj.range_id] = range_obj

    def remove_range(self, range_id: str) -> bool:
        if range_id in self._ranges:
            del self._ranges[range_id]
            return True
        return False

    def get_range(self, range_id: str) -> Optional[NumberingRange]:
        return self._ranges.get(range_id)

    def get_all_ranges(self) -> List[NumberingRange]:
        return list(self._ranges.values())

    def get_ranges_for_prefix(self, prefix: str) -> List[NumberingRange]:
        return [r for r in self._ranges.values() if r.prefix == prefix]

    def reserve_range(
        self,
        range_id: str,
        prefix: str,
        start_number: int,
        end_number: int,
        assigned_to: str,
        description: str = ""
    ) -> NumberingRange:
        """Reserve a new range block and register it."""
        new_range = NumberingRange(
            range_id=range_id,
            prefix=prefix,
            start_number=start_number,
            end_number=end_number,
            assigned_to=assigned_to,
            description=description
        )
        self.add_range(new_range)
        return new_range

    def detect_range_collisions(self) -> List[Dict[str, Any]]:
        """
        Detect any overlapping range allocations with the same prefix.
        Returns a list of collision descriptor dicts.
        """
        collisions = []
        ranges_by_prefix: Dict[str, List[NumberingRange]] = {}
        for r in self._ranges.values():
            ranges_by_prefix.setdefault(r.prefix, []).append(r)

        for prefix, r_list in ranges_by_prefix.items():
            n = len(r_list)
            for i in range(n):
                for j in range(i + 1, n):
                    r1 = r_list[i]
                    r2 = r_list[j]
                    # Check overlap: start1 <= end2 and start2 <= end1
                    if r1.start_number <= r2.end_number and r2.start_number <= r1.end_number:
                        overlap_start = max(r1.start_number, r2.start_number)
                        overlap_end = min(r1.end_number, r2.end_number)
                        collisions.append({
                            "prefix": prefix,
                            "range_1": r1.range_id,
                            "range_2": r2.range_id,
                            "overlap_span": (overlap_start, overlap_end),
                            "assigned_to_1": r1.assigned_to,
                            "assigned_to_2": r2.assigned_to,
                            "description": f"Collision: Range {r1.range_id} [{r1.start_number}-{r1.end_number}] overlaps with {r2.range_id} [{r2.start_number}-{r2.end_number}] for prefix '{prefix}' (Span: {overlap_start}-{overlap_end})"
                        })
        return collisions

    def allocate_number(
        self,
        prefix: str,
        reuse_old: bool = False,
        preferred_range_id: Optional[str] = None
    ) -> Tuple[int, str]:
        """
        Allocate next number for given prefix.
        Returns tuple of (number, range_id).
        """
        candidate_ranges = []
        if preferred_range_id and preferred_range_id in self._ranges:
            preferred = self._ranges[preferred_range_id]
            if preferred.prefix == prefix and not preferred.is_exhausted:
                candidate_ranges.append(preferred)

        if not candidate_ranges:
            matching = [r for r in self.get_ranges_for_prefix(prefix) if not r.is_exhausted]
            # Sort by start_number to allocate lowest blocks first
            candidate_ranges = sorted(matching, key=lambda r: r.start_number)

        if not candidate_ranges:
            # Auto-create fallback extension range
            all_for_prefix = self.get_ranges_for_prefix(prefix)
            highest_end = max((r.end_number for r in all_for_prefix), default=0)
            new_start = highest_end + 1 if highest_end > 0 else 1
            new_end = new_start + 499
            fallback_id = f"RANGE-{prefix}-AUTO-{new_start}"
            fallback = self.reserve_range(
                fallback_id, prefix, new_start, new_end, "Auto-Extension", "Generated due to range exhaustion"
            )
            candidate_ranges.append(fallback)

        target_range = candidate_ranges[0]
        allocated_num = target_range.allocate_next(reuse_old=reuse_old)
        return allocated_num, target_range.range_id

    def release_number(self, prefix: str, number: int) -> bool:
        """Release number in the matching range."""
        for r in self.get_ranges_for_prefix(prefix):
            if r.contains(number):
                return r.release(number)
        return False

    def mark_number_used(self, prefix: str, number: int) -> bool:
        """Record number as used in the matching range."""
        for r in self.get_ranges_for_prefix(prefix):
            if r.contains(number):
                return r.mark_used(number)
        # If no range contains it, create/expand a range
        auto_range = self.reserve_range(
            f"RANGE-{prefix}-IMPORT", prefix, number, number + 999, "External Import", "Created for imported marks"
        )
        return auto_range.mark_used(number)

    def get_summary(self) -> List[Dict[str, Any]]:
        return [r.to_dict() for r in sorted(self._ranges.values(), key=lambda x: (x.prefix, x.start_number))]


@dataclass
class AdvancedPositionMark:
    mark: str                        # e.g. "C101", "B502"
    prefix: str                      # e.g. "C"
    number: int                      # e.g. 101
    mark_type: str                   # "PART" or "ASSEMBLY"
    part_type: str                   # "COLUMN", "BEAM", etc.
    geometry_hash: str
    range_id: str
    quantity: int = 1
    part_ids: List[int] = field(default_factory=list)


class AdvancedNumberingSeries:
    """
    Main Advanced Numbering Series Engine for NexTructures.
    Provides complete Tekla-grade numbering workflows with ranges,
    re-use policies, tolerance, and multi-part synchronization.
    """
    def __init__(
        self,
        length_tolerance: float = 1.0,
        default_policy: NumberingPolicy = NumberingPolicy.KEEP_EXISTING_NUMBERS
    ):
        self.length_tolerance = length_tolerance
        self.policy = default_policy
        self.range_manager = RangeAllocationManager()

        # Default prefix mappings
        self.part_prefixes: Dict[str, str] = {
            "COLUMN": "C",
            "BEAM": "B",
            "PLATE": "PL",
            "BRACE": "BR",
            "STIFFENER": "ST",
            "TRUSS": "TR",
            "POLYBEAM": "PB",
            "FOOTING": "F",
            "WALL": "W",
            "MISC": "M",
        }
        self.assembly_prefixes: Dict[str, str] = {
            "COLUMN": "C",
            "BEAM": "B",
            "BRACE": "BR",
            "TRUSS": "TR",
            "PLATE": "PL",
            "DEFAULT": "A",
        }

        # Internal state
        self._marks_by_hash: Dict[str, AdvancedPositionMark] = {}
        self._element_to_mark: Dict[int, AdvancedPositionMark] = {}
        self._element_signatures: Dict[int, Dict[str, Any]] = {}

    def compute_geometry_hash(
        self,
        profile: str,
        material: str,
        length: float,
        holes: Optional[List[Dict[str, Any]]] = None,
        cuts: Optional[List[Dict[str, Any]]] = None,
        contour: Optional[List[Tuple[float, float, float]]] = None
    ) -> str:
        """Compute normalized deterministic SHA-256 geometry hash."""
        norm_len = round(length / self.length_tolerance) * self.length_tolerance if self.length_tolerance > 0 else length
        hole_str = ""
        if holes:
            s_holes = sorted(holes, key=lambda h: (h.get("x", 0), h.get("y", 0), h.get("z", 0), h.get("dia", 0)))
            hole_str = json.dumps(s_holes, sort_keys=True)

        cut_str = ""
        if cuts:
            cut_str = json.dumps(sorted(cuts, key=lambda c: json.dumps(c, sort_keys=True)), sort_keys=True)

        contour_str = ""
        if contour:
            c_rounded = [(round(p[0], 2), round(p[1], 2), round(p[2], 2)) for p in contour]
            contour_str = json.dumps(c_rounded)

        data = {
            "profile": profile.strip().upper(),
            "material": material.strip().upper(),
            "length": norm_len,
            "holes": hole_str,
            "cuts": cut_str,
            "contour": contour_str
        }
        return hashlib.sha256(json.dumps(data, sort_keys=True).encode("utf-8")).hexdigest()

    def register_part(
        self,
        part_id: int,
        part_type: str,
        profile: str,
        material: str,
        length: float,
        holes: Optional[List[Dict[str, Any]]] = None,
        cuts: Optional[List[Dict[str, Any]]] = None,
        contour: Optional[List[Tuple[float, float, float]]] = None,
        preferred_range_id: Optional[str] = None
    ) -> AdvancedPositionMark:
        """Register a structural part into the numbering series engine."""
        geom_hash = self.compute_geometry_hash(profile, material, length, holes, cuts, contour)
        self._element_signatures[part_id] = {
            "type": part_type, "profile": profile, "material": material,
            "length": length, "hash": geom_hash
        }

        # Check if identical geometry already exists
        if geom_hash in self._marks_by_hash:
            mark = self._marks_by_hash[geom_hash]
            if part_id not in mark.part_ids:
                mark.quantity += 1
                mark.part_ids.append(part_id)
            self._element_to_mark[part_id] = mark
            return mark

        # If keeping existing numbers and part already had a mark with same prefix
        existing_mark = self._element_to_mark.get(part_id)
        prefix = self.part_prefixes.get(part_type.upper(), "M")

        if self.policy == NumberingPolicy.KEEP_EXISTING_NUMBERS and existing_mark and existing_mark.prefix == prefix:
            # Retain mark number if within series
            mark_num = existing_mark.number
            self.range_manager.mark_number_used(prefix, mark_num)
            range_id = existing_mark.range_id
        else:
            reuse_old = (self.policy == NumberingPolicy.REUSE_OLD_NUMBERS)
            mark_num, range_id = self.range_manager.allocate_number(
                prefix=prefix,
                reuse_old=reuse_old,
                preferred_range_id=preferred_range_id
            )

        mark_str = f"{prefix}{mark_num}"
        pos_mark = AdvancedPositionMark(
            mark=mark_str,
            prefix=prefix,
            number=mark_num,
            mark_type="PART",
            part_type=part_type,
            geometry_hash=geom_hash,
            range_id=range_id,
            quantity=1,
            part_ids=[part_id]
        )
        self._marks_by_hash[geom_hash] = pos_mark
        self._element_to_mark[part_id] = pos_mark
        return pos_mark

    def register_assembly(
        self,
        assembly_id: int,
        main_part_id: int,
        main_type: str,
        secondary_part_ids: Optional[List[int]] = None,
        preferred_range_id: Optional[str] = None
    ) -> AdvancedPositionMark:
        """Register an assembly (main part + secondaries)."""
        sec_ids = secondary_part_ids or []
        main_sig = self._element_signatures.get(main_part_id, {})
        sec_hashes = [self._element_signatures.get(sid, {}).get("hash", "") for sid in sec_ids]

        ass_data = {
            "main_hash": main_sig.get("hash", ""),
            "main_type": main_type,
            "secondaries": sorted(sec_hashes)
        }
        ass_hash = hashlib.sha256(json.dumps(ass_data, sort_keys=True).encode("utf-8")).hexdigest()

        if ass_hash in self._marks_by_hash:
            mark = self._marks_by_hash[ass_hash]
            if assembly_id not in mark.part_ids:
                mark.quantity += 1
                mark.part_ids.append(assembly_id)
            self._element_to_mark[assembly_id] = mark
            return mark

        prefix = self.assembly_prefixes.get(main_type.upper(), self.assembly_prefixes.get("DEFAULT", "A"))
        reuse_old = (self.policy == NumberingPolicy.REUSE_OLD_NUMBERS)
        mark_num, range_id = self.range_manager.allocate_number(
            prefix=prefix,
            reuse_old=reuse_old,
            preferred_range_id=preferred_range_id
        )

        mark_str = f"{prefix}{mark_num}"
        pos_mark = AdvancedPositionMark(
            mark=mark_str,
            prefix=prefix,
            number=mark_num,
            mark_type="ASSEMBLY",
            part_type=main_type,
            geometry_hash=ass_hash,
            range_id=range_id,
            quantity=1,
            part_ids=[assembly_id]
        )
        self._marks_by_hash[ass_hash] = pos_mark
        self._element_to_mark[assembly_id] = pos_mark
        return pos_mark

    def get_mark(self, element_id: int) -> Optional[AdvancedPositionMark]:
        return self._element_to_mark.get(element_id)

    def renumber_all(self, policy: Optional[NumberingPolicy] = None) -> Dict[int, AdvancedPositionMark]:
        """
        Execute full project renumbering according to chosen policy.
        """
        active_policy = policy or self.policy
        if active_policy == NumberingPolicy.FORCE_SEQUENTIAL:
            # Reset all ranges
            for r in self.range_manager.get_all_ranges():
                r.current_number = r.start_number
                r.used_numbers.clear()
                r.released_numbers.clear()

            old_elements = list(self._element_signatures.items())
            self._marks_by_hash.clear()
            self._element_to_mark.clear()

            # Deterministic sorting: element type, profile, length descending
            sorted_elements = sorted(
                old_elements,
                key=lambda item: (
                    item[1].get("type", ""),
                    item[1].get("profile", ""),
                    -item[1].get("length", 0.0)
                )
            )
            for eid, sig in sorted_elements:
                self.register_part(
                    part_id=eid,
                    part_type=sig["type"],
                    profile=sig["profile"],
                    material=sig["material"],
                    length=sig["length"]
                )
        return self._element_to_mark.copy()

    def get_bom_summary(self) -> List[Dict[str, Any]]:
        """Extract Bill of Materials summary table."""
        summary = []
        for mark in self._marks_by_hash.values():
            if not mark.part_ids:
                continue
            sample_id = mark.part_ids[0]
            sig = self._element_signatures.get(sample_id, {})
            summary.append({
                "mark": mark.mark,
                "prefix": mark.prefix,
                "number": mark.number,
                "mark_type": mark.mark_type,
                "part_type": mark.part_type,
                "quantity": mark.quantity,
                "profile": sig.get("profile", "-"),
                "material": sig.get("material", "-"),
                "length": sig.get("length", 0.0),
                "range_id": mark.range_id
            })
        return sorted(summary, key=lambda x: (x["mark_type"], x["prefix"], x["number"]))
