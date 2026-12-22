"""
core/erection_phasing.py

3D Construction Phasing & 4D Erection Tiers Engine for NexTructures.
Provides structural sequencing, erection lifecycle management, 4D viewport color coding,
and phase-based quantity takeoff (QTO) transmittals.
"""

from __future__ import annotations
import math
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Tuple, Any, Optional

from core.profiles import catalog


class ErectionStatus(Enum):
    PLANNED = "PLANNED"
    IN_FABRICATION = "IN_FABRICATION"
    SHIPPED = "SHIPPED"
    ON_SITE = "ON_SITE"
    ERECTED = "ERECTED"
    TORQUED_APPROVED = "TORQUED_APPROVED"


STATUS_COLOR_PALETTE: Dict[ErectionStatus, str] = {
    ErectionStatus.PLANNED: "#94a3b8",          # Slate Gray
    ErectionStatus.IN_FABRICATION: "#3b82f6",   # Royal Blue
    ErectionStatus.SHIPPED: "#f59e0b",          # Amber
    ErectionStatus.ON_SITE: "#8b5cf6",          # Violet
    ErectionStatus.ERECTED: "#10b981",          # Emerald
    ErectionStatus.TORQUED_APPROVED: "#059669", # Dark Cyan / Forest
}

PHASE_PALETTE: List[str] = [
    "#0284c7",  # Phase 1: Ocean Blue
    "#ea580c",  # Phase 2: Bright Orange
    "#16a34a",  # Phase 3: Green
    "#7c3aed",  # Phase 4: Purple
    "#db2777",  # Phase 5: Pink
    "#ca8a04",  # Phase 6: Gold
    "#0891b2",  # Phase 7: Teal
    "#e11d48",  # Phase 8: Crimson
]


@dataclass
class ErectionTier:
    """Represents a construction phase / erection tier."""
    phase_number: int
    name: str
    status: ErectionStatus = ErectionStatus.PLANNED
    target_date: str = "2026-10-01"
    completion_date: Optional[str] = None
    crane_radius_max: float = 35.0  # Max crane reach in meters
    max_lift_weight_kg: float = 8500.0  # Max single crane pick capacity
    color_hex: str = "#0284c7"
    lot_number: str = "LOT-01"
    description: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "phase_number": self.phase_number,
            "name": self.name,
            "status": self.status.value,
            "target_date": self.target_date,
            "completion_date": self.completion_date,
            "crane_radius_max": self.crane_radius_max,
            "max_lift_weight_kg": self.max_lift_weight_kg,
            "color_hex": self.color_hex,
            "lot_number": self.lot_number,
            "description": self.description,
        }


@dataclass
class PhaseQuantityTakeoff:
    """Detailed summary of material and components within a phase."""
    phase_number: int
    phase_name: str
    total_pieces: int = 0
    total_tonnage: float = 0.0  # Metric tonnes
    profile_breakdown: Dict[str, int] = field(default_factory=dict)
    bolt_count: int = 0
    estimated_surface_area_m2: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "phase_number": self.phase_number,
            "phase_name": self.phase_name,
            "total_pieces": self.total_pieces,
            "total_tonnage": round(self.total_tonnage, 3),
            "profile_breakdown": self.profile_breakdown,
            "bolt_count": self.bolt_count,
            "estimated_surface_area_m2": round(self.estimated_surface_area_m2, 2),
        }


class ErectionPhasingManager:
    """
    Coordinates 3D construction phasing, erection tiers, and 4D visualization states.
    """

    def __init__(self):
        self.tiers: Dict[int, ErectionTier] = {}
        self._initialize_default_tiers()

    def _initialize_default_tiers(self):
        self.create_tier(
            phase_number=1,
            name="Tier 1 - Substructure & Anchor Bolts",
            status=ErectionStatus.TORQUED_APPROVED,
            target_date="2026-09-01",
            color_hex=PHASE_PALETTE[0],
            lot_number="LOT-01"
        )
        self.create_tier(
            phase_number=2,
            name="Tier 2 - Ground to Level 3 Columns & Girders",
            status=ErectionStatus.ERECTED,
            target_date="2026-09-15",
            color_hex=PHASE_PALETTE[1],
            lot_number="LOT-02"
        )
        self.create_tier(
            phase_number=3,
            name="Tier 3 - Secondary Framing & Bracing",
            status=ErectionStatus.IN_FABRICATION,
            target_date="2026-10-01",
            color_hex=PHASE_PALETTE[2],
            lot_number="LOT-03"
        )
        self.create_tier(
            phase_number=4,
            name="Tier 4 - Roof Trusses & Purlins",
            status=ErectionStatus.PLANNED,
            target_date="2026-10-20",
            color_hex=PHASE_PALETTE[3],
            lot_number="LOT-04"
        )

    def create_tier(
        self,
        phase_number: int,
        name: str,
        status: ErectionStatus = ErectionStatus.PLANNED,
        target_date: str = "2026-10-01",
        color_hex: Optional[str] = None,
        lot_number: str = "LOT-01",
        description: str = "",
        max_lift_weight_kg: float = 8500.0
    ) -> ErectionTier:
        """Creates or updates an erection tier."""
        c_hex = color_hex or PHASE_PALETTE[(phase_number - 1) % len(PHASE_PALETTE)]
        tier = ErectionTier(
            phase_number=phase_number,
            name=name,
            status=status,
            target_date=target_date,
            color_hex=c_hex,
            lot_number=lot_number,
            description=description,
            max_lift_weight_kg=max_lift_weight_kg
        )
        self.tiers[phase_number] = tier
        return tier

    def get_tier(self, phase_number: int) -> Optional[ErectionTier]:
        return self.tiers.get(phase_number)

    def get_all_tiers(self) -> List[ErectionTier]:
        return sorted(self.tiers.values(), key=lambda t: t.phase_number)

    # --------------------------------------------------------------------------
    # Member Phase & Status Assignment
    # --------------------------------------------------------------------------

    def assign_members_to_tier(
        self,
        scene_objects: List[Dict[str, Any]],
        member_ids: List[str],
        phase_number: int
    ) -> int:
        """Assigns a set of scene objects to a specific phase."""
        assigned = 0
        tier = self.get_tier(phase_number)
        tier_status = tier.status if tier else ErectionStatus.PLANNED

        for obj in scene_objects:
            obj_id = str(obj.get("id", obj.get("name", "")))
            if obj_id in member_ids:
                obj["phase"] = phase_number
                if "erection_status" not in obj:
                    obj["erection_status"] = tier_status.value
                assigned += 1
        return assigned

    def set_member_status(
        self,
        scene_objects: List[Dict[str, Any]],
        member_ids: List[str],
        status: ErectionStatus
    ) -> int:
        """Updates the erection status for specific members."""
        updated = 0
        for obj in scene_objects:
            obj_id = str(obj.get("id", obj.get("name", "")))
            if obj_id in member_ids:
                obj["erection_status"] = status.value
                updated += 1
        return updated

    # --------------------------------------------------------------------------
    # 4D Viewport Color Mapping
    # --------------------------------------------------------------------------

    def get_4d_color_map(
        self,
        scene_objects: List[Dict[str, Any]],
        mode: str = "STATUS"  # "STATUS" or "PHASE"
    ) -> Dict[str, str]:
        """
        Generates a 3D viewport color mapping {member_id: hex_color}
        for 4D model visualization.
        """
        color_map: Dict[str, str] = {}

        for obj in scene_objects:
            obj_id = str(obj.get("id", obj.get("name", "")))
            if not obj_id:
                continue

            if mode.upper() == "STATUS":
                raw_stat = obj.get("erection_status", ErectionStatus.PLANNED.value)
                try:
                    stat_enum = ErectionStatus(raw_stat)
                except ValueError:
                    stat_enum = ErectionStatus.PLANNED
                color_map[obj_id] = STATUS_COLOR_PALETTE.get(stat_enum, "#94a3b8")

            else:  # "PHASE"
                phase_num = int(obj.get("phase", 1))
                tier = self.get_tier(phase_num)
                if tier:
                    color_map[obj_id] = tier.color_hex
                else:
                    color_map[obj_id] = PHASE_PALETTE[(phase_num - 1) % len(PHASE_PALETTE)]

        return color_map

    # --------------------------------------------------------------------------
    # Phase Quantity Takeoff (QTO) & Shipping Transmittal
    # --------------------------------------------------------------------------

    def calculate_phase_qto(
        self,
        scene_objects: List[Dict[str, Any]],
        target_phase: Optional[int] = None
    ) -> List[PhaseQuantityTakeoff]:
        """
        Computes itemized tonnage, piece count, profile breakdown, and bolt inventory
        grouped by erection phase.
        """
        qto_by_phase: Dict[int, PhaseQuantityTakeoff] = {}

        # Initialize for known tiers
        for p_num, tier in self.tiers.items():
            if target_phase is None or target_phase == p_num:
                qto_by_phase[p_num] = PhaseQuantityTakeoff(
                    phase_number=p_num,
                    phase_name=tier.name
                )

        for obj in scene_objects:
            p_num = int(obj.get("phase", 1))
            if target_phase is not None and p_num != target_phase:
                continue

            if p_num not in qto_by_phase:
                qto_by_phase[p_num] = PhaseQuantityTakeoff(
                    phase_number=p_num,
                    phase_name=f"Phase {p_num}"
                )

            qto = qto_by_phase[p_num]
            qto.total_pieces += 1

            profile_name = str(obj.get("profile", "HEA300")).upper()
            qto.profile_breakdown[profile_name] = qto.profile_breakdown.get(profile_name, 0) + 1

            # Length in mm
            length_mm = float(obj.get("length", obj.get("dx", 6000.0)))
            length_m = length_mm / 1000.0

            # Weight calculation
            weight_kg = 0.0
            prof = catalog.get_profile(profile_name)
            if prof and hasattr(prof, "dimensions") and prof.dimensions.weight_per_meter > 0:
                weight_kg = prof.dimensions.weight_per_meter * length_m
            else:
                # Estimate: Steel density = 7850 kg/m3
                dy = float(obj.get("dy", obj.get("width", 200.0))) / 1000.0
                dz = float(obj.get("dz", obj.get("height", 300.0))) / 1000.0
                # Assuming typical I-beam area is ~0.15 of bounding box
                area_m2 = dy * dz * 0.15
                weight_kg = area_m2 * length_m * 7850.0

            qto.total_tonnage += weight_kg / 1000.0

            # Bolts
            bolts = obj.get("bolts", [])
            qto.bolt_count += len(bolts) if isinstance(bolts, list) else int(getattr(bolts, "total_bolts", 0))

        return sorted(qto_by_phase.values(), key=lambda q: q.phase_number)

    def generate_shipping_manifest(
        self,
        scene_objects: List[Dict[str, Any]],
        phase_number: int
    ) -> Dict[str, Any]:
        """
        Generates a formal erection shipping manifest for a specific phase lot.
        """
        tier = self.get_tier(phase_number)
        tier_name = tier.name if tier else f"Phase {phase_number}"
        lot = tier.lot_number if tier else f"LOT-{phase_number:02d}"

        members = []
        total_weight_kg = 0.0

        for obj in scene_objects:
            if int(obj.get("phase", 1)) == phase_number:
                obj_id = str(obj.get("id", obj.get("name", "M")))
                prof = str(obj.get("profile", "HEA300")).upper()
                length_mm = float(obj.get("length", obj.get("dx", 6000.0)))
                
                # Weight
                p_obj = catalog.get_profile(prof)
                w_per_m = p_obj.dimensions.weight_per_meter if (p_obj and hasattr(p_obj, "dimensions")) else 50.0
                w_kg = w_per_m * (length_mm / 1000.0)
                total_weight_kg += w_kg

                members.append({
                    "mark": obj_id,
                    "profile": prof,
                    "length_mm": int(length_mm),
                    "weight_kg": round(w_kg, 1),
                    "erection_status": obj.get("erection_status", "PLANNED")
                })

        return {
            "phase_number": phase_number,
            "tier_name": tier_name,
            "lot_number": lot,
            "target_date": tier.target_date if tier else "2026-10-01",
            "total_pieces": len(members),
            "total_weight_kg": round(total_weight_kg, 1),
            "total_tonnage": round(total_weight_kg / 1000.0, 3),
            "crane_lift_alert": total_weight_kg > (tier.max_lift_weight_kg if tier else 8500.0),
            "members": members
        }
