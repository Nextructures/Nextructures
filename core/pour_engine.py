"""
core/pour_engine.py

Tekla Structures 2022 Cast-in-Place (CIP) Concrete Pour Management Engine.
Provides:
- Pour Break plane definitions (construction joints, expansion joints, waterstops).
- Geometric segmentation of continuous monolithic concrete slabs and walls into distinct Pour Objects.
- Pour Phase assignment (Phase 1, 2, ...) and Pour Unit aggregation.
- Calculation of Pour Volume (m3), Formwork Area (m2), Top Surface Area (m2), and Cold Joint Faces.
- Reinforcement ratio (kg/m3) integration with Rebar Sets and Rebar Assemblies for concrete logistics.

Strict zero-emoji compliance.
"""

from __future__ import annotations
import math
from dataclasses import dataclass, field
from typing import List, Dict, Any, Tuple, Optional, Union


@dataclass
class PourBreak:
    """Represents a physical or construction joint cutting continuous concrete."""
    break_id: str
    plane_point: Tuple[float, float, float]
    plane_normal: Tuple[float, float, float]  # Unit normal vector (e.g. (1.0, 0.0, 0.0))
    break_type: str = "CONSTRUCTION_JOINT"     # CONSTRUCTION_JOINT, EXPANSION_JOINT, CONTRACTION_JOINT
    waterstop: bool = False
    joint_width_mm: float = 0.0


@dataclass
class PourObject:
    """Individual segment of cast-in-place concrete created by pour breaks."""
    pour_id: str
    pour_phase: int = 1
    concrete_grade: str = "C30/37"
    volume_m3: float = 0.0
    formwork_area_m2: float = 0.0
    top_surface_m2: float = 0.0
    cold_joint_area_m2: float = 0.0
    bounding_box: Tuple[Tuple[float, float, float], Tuple[float, float, float]] = (
        (0.0, 0.0, 0.0), (0.0, 0.0, 0.0)
    )
    source_element_ids: List[Union[int, str]] = field(default_factory=list)


@dataclass
class PourUnit:
    """
    Tekla Structures-equivalent Pour Unit.
    Groups cast-in-place concrete pour objects, embedded rebars, and steel embeds
    belonging to a specific concrete casting phase.
    """
    unit_id: str
    pour_phase: int
    name: str = "POUR_UNIT"
    pour_objects: List[PourObject] = field(default_factory=list)
    embedded_rebars: List[Any] = field(default_factory=list)
    embedded_parts: List[Dict[str, Any]] = field(default_factory=list)

    @property
    def total_concrete_volume_m3(self) -> float:
        """Total concrete volume for ready-mix batching (m3)."""
        return round(sum(po.volume_m3 for po in self.pour_objects), 2)

    @property
    def total_formwork_area_m2(self) -> float:
        """Total contact formwork surface area (m2)."""
        return round(sum(po.formwork_area_m2 for po in self.pour_objects), 2)

    @property
    def total_top_surface_m2(self) -> float:
        """Total flat slab finishing or screeding area (m2)."""
        return round(sum(po.top_surface_m2 for po in self.pour_objects), 2)

    @property
    def total_rebar_weight_kg(self) -> float:
        """Total steel reinforcement embedded in this pour unit (kg)."""
        total = 0.0
        for r in self.embedded_rebars:
            if hasattr(r, "compute_total_weight"):
                total += r.compute_total_weight()
            elif hasattr(r, "total_weight"):
                total += r.total_weight
            elif isinstance(r, dict):
                total += float(r.get("weight", 0.0))
        return round(total, 2)

    @property
    def rebar_density_kg_per_m3(self) -> float:
        """Reinforcement density ratio (kg steel / m3 concrete)."""
        vol = self.total_concrete_volume_m3
        if vol <= 1e-4:
            return 0.0
        return round(self.total_rebar_weight_kg / vol, 1)

    def generate_pour_summary(self) -> Dict[str, Any]:
        """Generates ready-mix batching and site pour transmittal report."""
        return {
            "pour_unit_id": self.unit_id,
            "pour_phase": self.pour_phase,
            "name": self.name,
            "pour_object_count": len(self.pour_objects),
            "total_volume_m3": self.total_concrete_volume_m3,
            "formwork_area_m2": self.total_formwork_area_m2,
            "finishing_area_m2": self.total_top_surface_m2,
            "rebar_weight_kg": self.total_rebar_weight_kg,
            "rebar_density_kg_m3": self.rebar_density_kg_per_m3,
            "embed_count": len(self.embedded_parts)
        }


class PourEngine:
    """
    Manages Cast-in-Place concrete segmentation, pour breaks, and pour units.
    """

    def __init__(self) -> None:
        self.pour_breaks: List[PourBreak] = []
        self._pour_units: Dict[int, PourUnit] = {}
        self._break_counter = 1

    def add_pour_break(
        self,
        plane_point: Tuple[float, float, float],
        plane_normal: Tuple[float, float, float] = (1.0, 0.0, 0.0),
        break_type: str = "CONSTRUCTION_JOINT",
        waterstop: bool = False
    ) -> PourBreak:
        """Registers a new Pour Break cutting plane."""
        # Normalize normal vector
        mag = math.sqrt(sum(c * c for c in plane_normal))
        if mag > 1e-6:
            norm = (plane_normal[0] / mag, plane_normal[1] / mag, plane_normal[2] / mag)
        else:
            norm = (1.0, 0.0, 0.0)

        pb = PourBreak(
            break_id=f"PB_{self._break_counter}",
            plane_point=plane_point,
            plane_normal=norm,
            break_type=break_type,
            waterstop=waterstop
        )
        self._break_counter += 1
        self.pour_breaks.append(pb)
        return pb

    def split_continuous_slab(
        self,
        slab: Dict[str, Any],
        pour_breaks: Optional[List[PourBreak]] = None
    ) -> List[PourObject]:
        """
        Segments a continuous concrete slab along intersecting pour break planes.
        Returns ordered list of PourObjects with calculated physical volumes and contact areas.
        """
        breaks = pour_breaks if pour_breaks is not None else self.pour_breaks
        s_id = slab.get("id", "SLAB_1")
        cx = float(slab.get("cx", 0.0))
        cy = float(slab.get("cy", 0.0))
        cz = float(slab.get("cz", 0.0))
        dx = float(slab.get("dx", 12000.0))  # Length in X
        dy = float(slab.get("dy", 6000.0))   # Width in Y
        dz = float(slab.get("dz", 300.0))    # Thickness in Z
        grade = str(slab.get("material", "C30/37"))

        x_start = cx - dx / 2.0
        x_end = cx + dx / 2.0
        y_start = cy - dy / 2.0
        y_end = cy + dy / 2.0
        z_start = cz - dz / 2.0
        z_end = cz + dz / 2.0

        # Find transverse cutting coordinates along X (normal approx (1,0,0))
        cut_x_coords = []
        for pb in breaks:
            # Check if break plane is approximately perpendicular to X
            if abs(pb.plane_normal[0]) > 0.7:
                px = pb.plane_point[0]
                if x_start < px < x_end:
                    cut_x_coords.append(px)

        cut_x_coords = sorted(list(set(cut_x_coords)))
        segment_boundaries = [x_start] + cut_x_coords + [x_end]

        pour_objects: List[PourObject] = []
        for i in range(len(segment_boundaries) - 1):
            seg_x0 = segment_boundaries[i]
            seg_x1 = segment_boundaries[i + 1]
            seg_len = seg_x1 - seg_x0
            phase = i + 1  # Sequential pour phases: 1, 2, 3...

            # Dimensions in meters
            len_m = seg_len / 1000.0
            wid_m = dy / 1000.0
            thk_m = dz / 1000.0

            vol_m3 = round(len_m * wid_m * thk_m, 2)
            top_m2 = round(len_m * wid_m, 2)
            
            # Formwork area = side edges + exterior ends (excluding internal cold joints)
            cold_joint_face_m2 = round(wid_m * thk_m, 2)
            side_edges_m2 = round(2.0 * len_m * thk_m, 2)
            
            # Exterior ends get formwork, interior ends are cold joints
            ext_ends = 0
            cold_joints = 0
            if i == 0:
                ext_ends += 1
            else:
                cold_joints += 1

            if i == len(segment_boundaries) - 2:
                ext_ends += 1
            else:
                cold_joints += 1

            formwork_m2 = round(side_edges_m2 + ext_ends * (wid_m * thk_m), 2)
            total_cold_joint_m2 = round(cold_joints * cold_joint_face_m2, 2)

            po = PourObject(
                pour_id=f"PO_{s_id}_P{phase}",
                pour_phase=phase,
                concrete_grade=grade,
                volume_m3=vol_m3,
                formwork_area_m2=formwork_m2,
                top_surface_m2=top_m2,
                cold_joint_area_m2=total_cold_joint_m2,
                bounding_box=(
                    (round(seg_x0, 1), round(y_start, 1), round(z_start, 1)),
                    (round(seg_x1, 1), round(y_end, 1), round(z_end, 1))
                ),
                source_element_ids=[s_id]
            )
            pour_objects.append(po)

        return pour_objects

    def create_pour_unit(
        self,
        pour_phase: int,
        pour_objects: List[PourObject],
        embedded_rebars: Optional[List[Any]] = None,
        embedded_parts: Optional[List[Dict[str, Any]]] = None,
        name: Optional[str] = None
    ) -> PourUnit:
        """Aggregates pour objects and reinforcement into a Pour Unit."""
        u_name = name or f"POUR_PHASE_{pour_phase}"
        pu = PourUnit(
            unit_id=f"PU_{pour_phase}",
            pour_phase=pour_phase,
            name=u_name,
            pour_objects=pour_objects,
            embedded_rebars=embedded_rebars or [],
            embedded_parts=embedded_parts or []
        )
        self._pour_units[pour_phase] = pu
        return pu

    def get_pour_unit(self, pour_phase: int) -> Optional[PourUnit]:
        """Retrieves a registered Pour Unit by its phase number."""
        return self._pour_units.get(pour_phase)

    def list_pour_units(self) -> List[PourUnit]:
        """Returns all registered Pour Units ordered by phase."""
        return [self._pour_units[k] for k in sorted(self._pour_units.keys())]
