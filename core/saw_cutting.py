"""
saw_cutting.py

Automated CNC DSTV Sawing & Bevel Cut Angle Engine for OpenBIM / NexTructures.
Calculates true compound miter (web rotation alpha) and bevel (flange tilt beta)
saw cuts for structural steel beams, columns, rafters, hip/valley members, and purlins.
Generates standard DSTV NC1 'KA' (Kappschnitt / Saw Cut) blocks for automated CNC
band saws (Kaltenbach, Voortman, Peddinghaus, Ficep) with envelope verification.
"""

from __future__ import annotations
import math
from dataclasses import dataclass, field
from typing import Dict, Any, List, Optional, Tuple


@dataclass
class SawMachineSpec:
    """CNC Structural Steel Band Saw Envelope & Operational Limits."""
    model_name: str = "Kaltenbach KBS 620 DG"
    max_miter_angle_deg: float = 60.0    # Horizontal miter angle (+/- deg)
    max_bevel_angle_deg: float = 45.0    # Vertical bevel tilt angle (+/- deg)
    max_section_width: float = 620.0     # Maximum clampable profile width (mm)
    max_section_height: float = 500.0    # Maximum clampable profile height (mm)
    blade_kerf_mm: float = 2.5           # Saw blade cutting thickness (mm)
    feed_rate_cm2_min: float = 55.0      # Average cutting area rate (cm2/min) for S355


@dataclass
class SawCutParameters:
    """Input parameters for compound miter and bevel sawing."""
    member_id: str = "B101"
    member_mark: str = "B101"
    profile_name: str = "IPE300"
    total_length: float = 6000.0         # Nominal length along centerline (mm)
    depth: float = 300.0                 # Section total height h (mm)
    flange_width: float = 150.0          # Flange width b (mm)
    web_thickness: float = 7.1           # Web thickness tw (mm)
    flange_thickness: float = 10.7       # Flange thickness tf (mm)
    start_miter_deg: float = 15.0        # Horizontal miter angle at start (X=0)
    start_bevel_deg: float = 0.0         # Vertical tilt bevel angle at start (X=0)
    start_clearance: float = 5.0         # Fit-up gap deduction at start (mm)
    end_miter_deg: float = -15.0         # Horizontal miter angle at end (X=L)
    end_bevel_deg: float = 0.0           # Vertical tilt bevel angle at end (X=L)
    end_clearance: float = 5.0           # Fit-up gap deduction at end (mm)
    blade_kerf: float = 2.5              # Saw kerf allowance (mm)
    steel_grade: str = "S355JR"


@dataclass
class SawCutResult:
    """Computed saw cut geometry, developed cuts, machine checks, and DSTV NC blocks."""
    member_id: str
    member_mark: str
    profile_name: str
    nominal_length: float
    effective_length: float              # Shortened centerline length accounting for cuts & gaps
    start_miter_deg: float
    start_bevel_deg: float
    end_miter_deg: float
    end_bevel_deg: float
    start_cut_vertices: List[Tuple[float, float, float]]  # 3D vertices of start cut plane
    end_cut_vertices: List[Tuple[float, float, float]]    # 3D vertices of end cut plane
    developed_cut_length_start: float    # Developed length along profile perimeter at start (mm)
    developed_cut_length_end: float      # Developed length along profile perimeter at end (mm)
    cut_cross_section_area_mm2: float    # True steel cross-section area cut by blade
    estimated_saw_time_min: float        # Total band saw cycle time for both cuts
    is_feasible: bool                    # Machine envelope check
    feasibility_notes: List[str]         # Warnings or confirmations
    dstv_ka_block: str                   # DSTV NC1 'KA' block
    full_dstv_nc1: str                   # Full sample DSTV NC1 file content


class SawCuttingEngine:
    """Calculates compound saw cutting angles, geometry, and DSTV NC1 output."""

    @staticmethod
    def calculate_saw_cut(
        params: SawCutParameters,
        machine: Optional[SawMachineSpec] = None
    ) -> SawCutResult:
        if machine is None:
            machine = SawMachineSpec()

        h = max(10.0, float(params.depth))
        b = max(10.0, float(params.flange_width))
        tw = max(1.0, float(params.web_thickness))
        tf = max(1.0, float(params.flange_thickness))
        nom_l = max(10.0, float(params.total_length))

        # Convert angles to radians
        a1_rad = math.radians(params.start_miter_deg)
        b1_rad = math.radians(params.start_bevel_deg)
        a2_rad = math.radians(params.end_miter_deg)
        b2_rad = math.radians(params.end_bevel_deg)

        # Centerline setback / deduction from miter and bevel
        # For miter cut (angle alpha about Y axis across width b):
        # max setback dx = (b / 2) * tan(|alpha|)
        # For bevel cut (angle beta about Z axis across height h):
        # max setback dx = (h / 2) * tan(|beta|)
        dx_start_miter = (b / 2.0) * math.tan(abs(a1_rad))
        dx_start_bevel = (h / 2.0) * math.tan(abs(b1_rad))
        start_setback = math.sqrt(dx_start_miter**2 + dx_start_bevel**2) + params.start_clearance

        dx_end_miter = (b / 2.0) * math.tan(abs(a2_rad))
        dx_end_bevel = (h / 2.0) * math.tan(abs(b2_rad))
        end_setback = math.sqrt(dx_end_miter**2 + dx_end_bevel**2) + params.end_clearance

        effective_l = max(1.0, nom_l - start_setback - end_setback)

        # 3D cut vertices calculation for I-beam cross section at start and end
        # Web is in Y-Z plane, beam extends along X axis
        # Coordinates: X (along beam), Y (across flange [-b/2, b/2]), Z (along depth [-h/2, h/2])
        def _compute_cut_vertices(x_base: float, alpha_rad: float, beta_rad: float, sign: float) -> List[Tuple[float, float, float]]:
            corners_2d = [
                (-b / 2.0, -h / 2.0),
                (b / 2.0, -h / 2.0),
                (b / 2.0, h / 2.0),
                (-b / 2.0, h / 2.0),
            ]
            verts: List[Tuple[float, float, float]] = []
            for y, z in corners_2d:
                # Plane equation: X(y, z) = x_base + sign * (y * tan(alpha) + z * tan(beta))
                x = x_base + sign * (y * math.tan(alpha_rad) + z * math.tan(beta_rad))
                verts.append((round(x, 2), round(y, 2), round(z, 2)))
            return verts

        start_verts = _compute_cut_vertices(0.0 + params.start_clearance, a1_rad, b1_rad, 1.0)
        end_verts = _compute_cut_vertices(nom_l - params.end_clearance, a2_rad, b2_rad, -1.0)

        # Developed cut length along perimeter
        # Normal profile perimeter: 2 * (b + h)
        # Scaled by 1/cos(alpha) for width and 1/cos(beta) for height
        cos_a1 = max(0.01, math.cos(a1_rad))
        cos_b1 = max(0.01, math.cos(b1_rad))
        dev_start = 2.0 * (b / cos_a1 + h / cos_b1)

        cos_a2 = max(0.01, math.cos(a2_rad))
        cos_b2 = max(0.01, math.cos(b2_rad))
        dev_end = 2.0 * (b / cos_a2 + h / cos_b2)

        # Cross section area
        # 2 flanges + web
        steel_area_mm2 = 2.0 * (b * tf) + (h - 2.0 * tf) * tw

        # Cut cross section area increases with angle incline
        eff_area_start = steel_area_mm2 / (cos_a1 * cos_b1)
        eff_area_end = steel_area_mm2 / (cos_a2 * cos_b2)
        total_cut_area_cm2 = (eff_area_start + eff_area_end) / 100.0

        # Estimated cycle time
        feed = max(1.0, float(machine.feed_rate_cm2_min))
        est_cut_time_min = round(total_cut_area_cm2 / feed + 0.5, 2)  # + 0.5 min handling/indexing

        # Feasibility verification
        feasibility_notes: List[str] = []
        is_feasible = True

        if abs(params.start_miter_deg) > machine.max_miter_angle_deg:
            is_feasible = False
            feasibility_notes.append(
                f"Start miter ({params.start_miter_deg:.1f}\u00b0) exceeds machine limit ({machine.max_miter_angle_deg:.1f}\u00b0)."
            )
        if abs(params.end_miter_deg) > machine.max_miter_angle_deg:
            is_feasible = False
            feasibility_notes.append(
                f"End miter ({params.end_miter_deg:.1f}\u00b0) exceeds machine limit ({machine.max_miter_angle_deg:.1f}\u00b0)."
            )
        if abs(params.start_bevel_deg) > machine.max_bevel_angle_deg:
            is_feasible = False
            feasibility_notes.append(
                f"Start bevel ({params.start_bevel_deg:.1f}\u00b0) exceeds machine limit ({machine.max_bevel_angle_deg:.1f}\u00b0)."
            )
        if abs(params.end_bevel_deg) > machine.max_bevel_angle_deg:
            is_feasible = False
            feasibility_notes.append(
                f"End bevel ({params.end_bevel_deg:.1f}\u00b0) exceeds machine limit ({machine.max_bevel_angle_deg:.1f}\u00b0)."
            )
        if b > machine.max_section_width:
            is_feasible = False
            feasibility_notes.append(
                f"Profile width ({b:.1f} mm) exceeds saw vise jaw capacity ({machine.max_section_width:.1f} mm)."
            )
        if h > machine.max_section_height:
            is_feasible = False
            feasibility_notes.append(
                f"Profile depth ({h:.1f} mm) exceeds saw frame clearance ({machine.max_section_height:.1f} mm)."
            )

        if is_feasible:
            feasibility_notes.append(
                f"FEASIBLE: Full compound saw cut executable on {machine.model_name} within certified envelope."
            )

        # Generate DSTV KA block
        ka_block = SawCuttingEngine._build_ka_block(params, effective_l)

        # Generate sample full DSTV NC1 file
        full_nc1 = SawCuttingEngine._build_full_nc1(params, effective_l, ka_block)

        return SawCutResult(
            member_id=str(params.member_id),
            member_mark=str(params.member_mark),
            profile_name=str(params.profile_name),
            nominal_length=round(nom_l, 2),
            effective_length=round(effective_l, 2),
            start_miter_deg=params.start_miter_deg,
            start_bevel_deg=params.start_bevel_deg,
            end_miter_deg=params.end_miter_deg,
            end_bevel_deg=params.end_bevel_deg,
            start_cut_vertices=start_verts,
            end_cut_vertices=end_verts,
            developed_cut_length_start=round(dev_start, 2),
            developed_cut_length_end=round(dev_end, 2),
            cut_cross_section_area_mm2=round(eff_area_start + eff_area_end, 2),
            estimated_saw_time_min=est_cut_time_min,
            is_feasible=is_feasible,
            feasibility_notes=feasibility_notes,
            dstv_ka_block=ka_block,
            full_dstv_nc1=full_nc1
        )

    @staticmethod
    def _build_ka_block(params: SawCutParameters, eff_l: float) -> str:
        """
        Builds DSTV NC1 standard 'KA' (Kappschnitt / sawing cut) block.
        Format per DSTV-Arbeitsausschuss Standard:
        KA
          v       0.00       0.00   alpha1   beta1
          h    6000.00       0.00   alpha2   beta2
        EN
        v = Vorne (Start, X=0)
        h = Hinten (End, X=Length)
        """
        lines = ["KA"]
        lines.append(
            f"  v{0.0:11.2f}{0.0:11.2f}{params.start_miter_deg:9.2f}{params.start_bevel_deg:8.2f}"
        )
        lines.append(
            f"  h{eff_l:11.2f}{0.0:11.2f}{params.end_miter_deg:9.2f}{params.end_bevel_deg:8.2f}"
        )
        lines.append("EN")
        return "\n".join(lines)

    @staticmethod
    def _build_full_nc1(params: SawCutParameters, eff_l: float, ka_block: str) -> str:
        """Assembles complete DSTV NC1 file with ST header, KA sawing cuts, and EN."""
        nc1_lines = [
            "ST",
            f"  1",
            f"  {params.member_mark}",
            f"  1",
            f"  {params.steel_grade}",
            f"  1",
            f"  {params.member_mark}",
            f"  {params.profile_name}",
            f"  I",
            f"  {eff_l:.2f}",
            f"  {params.depth:.2f}",
            f"  {params.flange_width:.2f}",
            f"  {params.flange_thickness:.2f}",
            f"  {params.web_thickness:.2f}",
            f"  0.00",
            f"  {eff_l * (params.depth * params.web_thickness + 2 * params.flange_width * params.flange_thickness) * 7.85e-6:.2f}",
            f"  0.00",
            f"  0.00",
            ka_block,
            "EN"
        ]
        return "\n".join(nc1_lines)

    @staticmethod
    def extract_saw_cuts_from_scene(scene_objects: List[Dict[str, Any]]) -> List[SawCutParameters]:
        """Scans 3D scene elements to identify beams with non-orthogonal cuts or rafter slopes."""
        cut_list: List[SawCutParameters] = []
        for obj in scene_objects:
            obj_type = str(obj.get("type", "")).upper()
            if obj_type in ("BEAM", "COLUMN", "CONTOUR_PLATE", "MEMBER"):
                dx = float(obj.get("dx", 6000.0))
                dy = float(obj.get("dy", 150.0))
                dz = float(obj.get("dz", 300.0))
                prof = str(obj.get("profile", "IPE300"))
                mark = str(obj.get("name", obj.get("id", "B1")))

                # Check if object has sloped end points or explicit cut angles
                sp = obj.get("start_point")
                ep = obj.get("end_point")
                start_miter = 0.0
                end_miter = 0.0
                if sp and ep:
                    vx = ep[0] - sp[0]
                    vy = ep[1] - sp[1]
                    vz = ep[2] - sp[2]
                    # If rafter is sloped in Z
                    if abs(vx) > 1e-3 and abs(vz) > 1e-3:
                        slope_deg = math.degrees(math.atan2(vz, vx))
                        start_miter = round(slope_deg, 1)
                        end_miter = round(-slope_deg, 1)

                cut_list.append(SawCutParameters(
                    member_id=str(obj.get("id", "1")),
                    member_mark=mark,
                    profile_name=prof,
                    total_length=dx,
                    depth=dz if dz > 50.0 else 300.0,
                    flange_width=dy if dy > 50.0 else 150.0,
                    web_thickness=7.1,
                    flange_thickness=10.7,
                    start_miter_deg=start_miter,
                    start_bevel_deg=0.0,
                    start_clearance=5.0,
                    end_miter_deg=end_miter,
                    end_bevel_deg=0.0,
                    end_clearance=5.0
                ))
        return cut_list
