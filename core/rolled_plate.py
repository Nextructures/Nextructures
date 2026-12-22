"""
rolled_plate.py

Parametric Rolled Cylindrical & Conical Plate Engine for OpenBIM / NexTructures.
Provides full parity with Tekla Structures Rolled Plate Modeling, Conical Transitions,
Neutral-Axis Flat Pattern Unfolding (Development), Springback Compensation,
Press-Brake Bumping Marks, and CNC DXF Blank Generation.
"""

from __future__ import annotations
import math
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Tuple, Dict, Any, Optional


class RolledPlateType(str, Enum):
    CYLINDRICAL = "CYLINDRICAL"
    CONICAL = "CONICAL"


class RadiusReference(str, Enum):
    INSIDE = "INSIDE"
    NEUTRAL = "NEUTRAL"
    OUTSIDE = "OUTSIDE"


class BendMarkingType(str, Enum):
    ROLL_TANGENTS = "ROLL_TANGENTS"
    PRESS_BRAKE_STEPS = "PRESS_BRAKE_STEPS"
    NONE = "NONE"


@dataclass
class BendLine:
    """Marking line on developed flat blank for roll machine or press brake bumping."""
    station_mm: float
    angle_deg: float
    start_pt: Tuple[float, float]
    end_pt: Tuple[float, float]
    label: str


@dataclass
class RolledPlateParameters:
    """Input parameters for parametric rolled/curved plate."""
    plate_id: str = "RP-1"
    plate_mark: str = "RP101"
    plate_type: RolledPlateType = RolledPlateType.CYLINDRICAL
    radius_mm: float = 1200.0             # Radius for cylinder, or bottom radius R1 for cone
    top_radius_mm: float = 800.0          # Top radius R2 for conical plate/transition
    radius_ref: RadiusReference = RadiusReference.INSIDE
    arc_angle_deg: float = 180.0          # Subtended circumferential arc angle (deg)
    thickness_mm: float = 12.0            # Plate thickness t (mm)
    axial_length_mm: float = 2400.0       # Length along cylinder roll axis / Cone height H (mm)
    k_factor: float = 0.44                # Neutral axis factor (standard 0.44 - 0.50)
    material_grade: str = "S355JR"
    density_kg_m3: float = 7850.0
    yield_strength_mpa: float = 355.0     # fy (MPa)
    elastic_modulus_mpa: float = 210000.0 # E (MPa)
    num_bend_lines: int = 8               # Number of incremental press brake bump lines
    marking_type: BendMarkingType = BendMarkingType.ROLL_TANGENTS
    bevel_angle_deg: float = 30.0         # Longitudinal seam weld prep bevel


@dataclass
class RolledPlateResult:
    """Calculated 3D rolled plate geometry, flat pattern blank, springback and CNC marks."""
    plate_id: str
    plate_mark: str
    plate_type: RolledPlateType
    radius_inside_mm: float
    radius_neutral_mm: float
    radius_outside_mm: float
    arc_angle_deg: float
    chord_length_mm: float
    developed_width_mm: float             # Width along the curved circumferential neutral axis
    developed_length_mm: float            # Height/length of flat sheet (or slant height for cone)
    blank_area_m2: float
    weight_kg: float
    springback_factor: float              # Ks = ratio of pre-spring angle to target angle
    pre_bend_angle_deg: float             # Required machine bend angle to achieve target angle
    min_roll_diameter_mm: float           # Minimum machine roll radius/diameter to avoid excessive strain
    max_fiber_strain_pct: float           # Max extreme fiber plastic strain (%)
    flat_contour: List[Tuple[float, float]] # 2D contour points of the unfolded blank
    bend_lines: List[BendLine]
    is_conical: bool
    cone_slant_length_mm: float
    cone_developed_angle_deg: float
    cone_inner_radius_mm: float
    cone_outer_radius_mm: float
    mesh_vertices: List[Tuple[float, float, float]] # 3D outer and inner surface vertices
    mesh_indices: List[Tuple[int, int, int]]        # Triangle indices for 3D rendering
    dxf_content: str
    shop_sheet_text: str


class RolledPlateEngine:
    """Calculates rolled plate kinematics, unfolding, springback and CNC marks."""

    @staticmethod
    def calculate(params: RolledPlateParameters) -> RolledPlateResult:
        t = max(1.0, float(params.thickness_mm))
        k = max(0.1, min(0.9, float(params.k_factor)))
        theta_deg = max(1.0, min(360.0, float(params.arc_angle_deg)))
        theta_rad = math.radians(theta_deg)
        fy = max(100.0, float(params.yield_strength_mpa))
        e_mod = max(10000.0, float(params.elastic_modulus_mpa))

        is_conical = (params.plate_type == RolledPlateType.CONICAL)
        r_bottom = max(10.0, float(params.radius_mm))
        r_top = max(10.0, float(params.top_radius_mm)) if is_conical else r_bottom
        h_axial = max(10.0, float(params.axial_length_mm))

        # 1. Resolve radii based on RadiusReference
        if params.radius_ref == RadiusReference.INSIDE:
            r_in = r_bottom
            r_neut = r_in + k * t
            r_out = r_in + t
            r2_in = r_top
            r2_neut = r2_in + k * t
            r2_out = r2_in + t
        elif params.radius_ref == RadiusReference.OUTSIDE:
            r_out = r_bottom
            r_neut = r_out - (1.0 - k) * t
            r_in = max(1.0, r_out - t)
            r2_out = r_top
            r2_neut = r2_out - (1.0 - k) * t
            r2_in = max(1.0, r2_out - t)
        else: # NEUTRAL
            r_neut = r_bottom
            r_in = max(1.0, r_neut - k * t)
            r_out = r_neut + (1.0 - k) * t
            r2_neut = r_top
            r2_in = max(1.0, r2_neut - k * t)
            r2_out = r2_neut + (1.0 - k) * t

        # Chord of the neutral arc at bottom
        chord_len = 2.0 * r_neut * math.sin(theta_rad / 2.0)

        # 2. Plastic fiber strain and springback factor
        # Extreme fiber strain: epsilon = t / (2 * r_neut)
        max_strain_pct = (t / (2.0 * r_neut)) * 100.0
        # Springback factor Ks ~ 1 + 3 * (fy * r_neut) / (E * t)
        ks = 1.0 + 3.0 * (fy * r_neut) / (e_mod * t)
        pre_bend_deg = theta_deg * ks
        min_roll_dia = max(50.0, 2.0 * r_in * 0.9)

        flat_contour: List[Tuple[float, float]] = []
        bend_lines: List[BendLine] = []

        if not is_conical or abs(r_bottom - r_top) < 1.0:
            # --- CYLINDRICAL PLATE DEVELOPMENT ---
            dev_width = r_neut * theta_rad
            dev_length = h_axial
            slant_length = h_axial
            cone_dev_angle = theta_deg
            cone_inner_r = 0.0
            cone_outer_r = 0.0

            # 2D Flat Contour (Rectangle: 0,0 -> W,0 -> W,L -> 0,L)
            flat_contour = [
                (0.0, 0.0),
                (dev_width, 0.0),
                (dev_width, dev_length),
                (0.0, dev_length)
            ]

            # Bend / Roll Tangent Lines
            n_lines = max(1, params.num_bend_lines)
            if params.marking_type != BendMarkingType.NONE:
                step_w = dev_width / (n_lines + 1)
                for i in range(1, n_lines + 1):
                    x_pos = i * step_w
                    ang_step = (theta_deg / (n_lines + 1)) * i
                    bend_lines.append(BendLine(
                        station_mm=x_pos,
                        angle_deg=ang_step,
                        start_pt=(x_pos, 0.0),
                        end_pt=(x_pos, dev_length),
                        label=f"BEND {i} ({ang_step:.1f}\u00b0)"
                    ))

            blank_area = (dev_width / 1000.0) * (dev_length / 1000.0)

        else:
            # --- CONICAL PLATE DEVELOPMENT ---
            delta_r = abs(r_neut - r2_neut)
            slant_length = math.sqrt(delta_r**2 + h_axial**2)
            dev_length = slant_length

            # Large and small neutral radii
            r_big_neut = max(r_neut, r2_neut)
            r_small_neut = min(r_neut, r2_neut)

            # Slant radius to apex
            s_outer = r_big_neut * (slant_length / delta_r)
            s_inner = s_outer - slant_length

            # Developed flat sector angle
            # theta_flat = theta * (delta_r / slant_length) = theta * sin(cone_angle)
            cone_dev_angle = theta_deg * (delta_r / slant_length)
            cone_dev_rad = math.radians(cone_dev_angle)

            cone_inner_r = s_inner
            cone_outer_r = s_outer

            # Approximate developed width across outer arc
            dev_width = s_outer * cone_dev_rad

            # Discretize developed circular sector contour (outer arc and inner arc)
            arc_segments = 24
            outer_pts: List[Tuple[float, float]] = []
            inner_pts: List[Tuple[float, float]] = []

            for i in range(arc_segments + 1):
                frac = i / arc_segments
                phi = frac * cone_dev_rad
                # Polar coordinates centered at apex (s_outer, 0)
                px_out = s_outer * math.cos(phi)
                py_out = s_outer * math.sin(phi)
                outer_pts.append((px_out, py_out))

                px_in = s_inner * math.cos(phi)
                py_in = s_inner * math.sin(phi)
                inner_pts.append((px_in, py_in))

            # Combine: outer arc from 0 to phi, then inner arc from phi back to 0
            flat_contour = outer_pts + list(reversed(inner_pts))

            # Conical bend / bump lines (radial rays between inner and outer arcs)
            n_lines = max(1, params.num_bend_lines)
            if params.marking_type != BendMarkingType.NONE:
                for i in range(1, n_lines + 1):
                    frac = i / (n_lines + 1)
                    phi = frac * cone_dev_rad
                    ang_step = (theta_deg / (n_lines + 1)) * i
                    p_start = (s_inner * math.cos(phi), s_inner * math.sin(phi))
                    p_end = (s_outer * math.cos(phi), s_outer * math.sin(phi))
                    bend_lines.append(BendLine(
                        station_mm=s_inner * phi,
                        angle_deg=ang_step,
                        start_pt=p_start,
                        end_pt=p_end,
                        label=f"BEND {i} ({ang_step:.1f}\u00b0)"
                    ))

            # Annular sector area: 0.5 * (s_outer^2 - s_inner^2) * cone_dev_rad
            blank_area = 0.5 * (s_outer**2 - s_inner**2) * cone_dev_rad / 1.0e6

        # Weight
        density = max(1000.0, float(params.density_kg_m3))
        volume_m3 = blank_area * (t / 1000.0)
        weight_kg = volume_m3 * density

        # 3. Generate 3D Parametric Mesh (Cylindrical / Conical shell)
        mesh_verts: List[Tuple[float, float, float]] = []
        mesh_faces: List[Tuple[int, int, int]] = []

        segments_u = 32 # around arc
        segments_v = 4  # along axial length

        # Outer surface vertices (index 0 .. N-1)
        # Inner surface vertices (index N .. 2N-1)
        for v_i in range(segments_v + 1):
            v_frac = v_i / segments_v
            z = v_frac * h_axial
            # Radius at this axial height
            r_cur_out = r_out + (r2_out - r_out) * v_frac
            r_cur_in = r_in + (r2_in - r_in) * v_frac

            for u_i in range(segments_u + 1):
                u_frac = u_i / segments_u
                angle = u_frac * theta_rad
                x_out = r_cur_out * math.cos(angle)
                y_out = r_cur_out * math.sin(angle)
                mesh_verts.append((x_out, y_out, z))

        offset_in = len(mesh_verts)
        for v_i in range(segments_v + 1):
            v_frac = v_i / segments_v
            z = v_frac * h_axial
            r_cur_in = r_in + (r2_in - r_in) * v_frac

            for u_i in range(segments_u + 1):
                u_frac = u_i / segments_u
                angle = u_frac * theta_rad
                x_in = r_cur_in * math.cos(angle)
                y_in = r_cur_in * math.sin(angle)
                mesh_verts.append((x_in, y_in, z))

        # Quad faces on outer surface
        for v_i in range(segments_v):
            for u_i in range(segments_u):
                i0 = v_i * (segments_u + 1) + u_i
                i1 = i0 + 1
                i2 = (v_i + 1) * (segments_u + 1) + u_i
                i3 = i2 + 1
                mesh_faces.append((i0, i1, i3))
                mesh_faces.append((i0, i3, i2))

        # Quad faces on inner surface
        for v_i in range(segments_v):
            for u_i in range(segments_u):
                i0 = offset_in + v_i * (segments_u + 1) + u_i
                i1 = i0 + 1
                i2 = offset_in + (v_i + 1) * (segments_u + 1) + u_i
                i3 = i2 + 1
                mesh_faces.append((i0, i3, i1))
                mesh_faces.append((i0, i2, i3))

        # 4. Generate DXF Content for Flat Blank Cutting
        dxf_str = RolledPlateEngine._build_dxf(params, flat_contour, bend_lines, dev_width, dev_length)

        # 5. Generate Fabrication Shop Sheet
        shop_txt = RolledPlateEngine._build_shop_sheet(
            params, r_in, r_neut, r_out, dev_width, dev_length, weight_kg,
            ks, pre_bend_deg, max_strain_pct, min_roll_dia, chord_len, bend_lines
        )

        return RolledPlateResult(
            plate_id=params.plate_id,
            plate_mark=params.plate_mark,
            plate_type=params.plate_type,
            radius_inside_mm=round(r_in, 2),
            radius_neutral_mm=round(r_neut, 2),
            radius_outside_mm=round(r_out, 2),
            arc_angle_deg=round(theta_deg, 2),
            chord_length_mm=round(chord_len, 2),
            developed_width_mm=round(dev_width, 2),
            developed_length_mm=round(dev_length, 2),
            blank_area_m2=round(blank_area, 3),
            weight_kg=round(weight_kg, 2),
            springback_factor=round(ks, 4),
            pre_bend_angle_deg=round(pre_bend_deg, 2),
            min_roll_diameter_mm=round(min_roll_dia, 1),
            max_fiber_strain_pct=round(max_strain_pct, 2),
            flat_contour=flat_contour,
            bend_lines=bend_lines,
            is_conical=is_conical,
            cone_slant_length_mm=round(slant_length, 2),
            cone_developed_angle_deg=round(cone_dev_angle, 2),
            cone_inner_radius_mm=round(cone_inner_r, 2),
            cone_outer_radius_mm=round(cone_outer_r, 2),
            mesh_vertices=mesh_verts,
            mesh_indices=mesh_faces,
            dxf_content=dxf_str,
            shop_sheet_text=shop_txt
        )

    @staticmethod
    def _build_dxf(
        params: RolledPlateParameters,
        contour: List[Tuple[float, float]],
        bend_lines: List[BendLine],
        width: float,
        length: float
    ) -> str:
        """Construct standard DXF ASCII file containing developed plate blank and bend lines."""
        lines = [
            "0", "SECTION",
            "2", "HEADER",
            "9", "$ACADVER",
            "1", "AC1015",
            "0", "ENDSEC",
            "0", "SECTION",
            "2", "TABLES",
            "0", "TABLE",
            "2", "LAYER",
            "70", "3",
            "0", "LAYER",
            "2", "OUTLINE",
            "70", "0",
            "62", "7",
            "6", "CONTINUOUS",
            "0", "LAYER",
            "2", "BEND_LINES",
            "70", "0",
            "62", "1",
            "6", "DASHED",
            "0", "LAYER",
            "2", "MARKING",
            "70", "0",
            "62", "3",
            "6", "CONTINUOUS",
            "0", "ENDTAB",
            "0", "ENDSEC",
            "0", "SECTION",
            "2", "ENTITIES"
        ]

        # Draw outer perimeter polyline on OUTLINE layer
        if contour:
            lines.extend([
                "0", "LWPOLYLINE",
                "8", "OUTLINE",
                "90", str(len(contour)),
                "70", "1" # Closed polyline
            ])
            for pt in contour:
                lines.extend([
                    "10", f"{pt[0]:.3f}",
                    "20", f"{pt[1]:.3f}"
                ])

        # Draw bend lines on BEND_LINES layer
        for bl in bend_lines:
            lines.extend([
                "0", "LINE",
                "8", "BEND_LINES",
                "10", f"{bl.start_pt[0]:.3f}",
                "20", f"{bl.start_pt[1]:.3f}",
                "30", "0.000",
                "11", f"{bl.end_pt[0]:.3f}",
                "21", f"{bl.end_pt[1]:.3f}",
                "31", "0.000"
            ])

        # Text labels on MARKING layer
        mid_x = width * 0.5
        mid_y = length * 0.5
        lines.extend([
            "0", "TEXT",
            "8", "MARKING",
            "10", f"{mid_x:.3f}",
            "20", f"{mid_y:.3f}",
            "30", "0.000",
            "40", "25.0", # Text height
            "1", f"{params.plate_mark} PL{params.thickness_mm:.0f} [{params.material_grade}] ROLL-DIR ->",
            "0", "ENDSEC",
            "0", "EOF"
        ])
        return "\n".join(lines)

    @staticmethod
    def _build_shop_sheet(
        params: RolledPlateParameters,
        r_in: float,
        r_neut: float,
        r_out: float,
        w_dev: float,
        l_dev: float,
        weight: float,
        ks: float,
        pre_bend: float,
        strain: float,
        min_roll_dia: float,
        chord: float,
        bend_lines: List[BendLine]
    ) -> str:
        """Generate formatted shop floor routing and fabrication instructions."""
        type_str = "CONICAL TRANSITION / FRUSTUM" if params.plate_type == RolledPlateType.CONICAL else "CYLINDRICAL ROLLED PLATE"
        lines = [
            "=" * 78,
            f"TEKLA FABRICATION WORK INSTRUCTION: {type_str}",
            f"PART MARK: {params.plate_mark} | ID: {params.plate_id} | MATERIAL: {params.material_grade}",
            "=" * 78,
            f"  Plate Thickness (t):           {params.thickness_mm:.1f} mm",
            f"  Subtended Arc Angle:           {params.arc_angle_deg:.1f}\u00b0",
            f"  Inside Radius (R_in):          {r_in:.1f} mm",
            f"  Neutral Axis Radius (R_neut):  {r_neut:.1f} mm (k-factor = {params.k_factor:.2f})",
            f"  Outside Radius (R_out):        {r_out:.1f} mm",
            f"  Inside Chord Width:            {chord:.1f} mm",
            "",
            "DEVELOPED FLAT BLANK SPECIFICATIONS (CUTTING CNC):",
            f"  Flat Blank Cutting Width:      {w_dev:.1f} mm",
            f"  Flat Blank Cutting Length:     {l_dev:.1f} mm",
            f"  Calculated Part Mass:          {weight:.1f} kg",
            f"  Weld Edge Prep Bevel:          {params.bevel_angle_deg:.1f}\u00b0 V-Groove",
            "",
            "ROLLING & FORMING MACHINE KINEMATICS:",
            f"  Springback Ratio (K_s):        {ks:.4f}",
            f"  Target Machine Overbend Angle: {pre_bend:.1f}\u00b0 (Target Formed: {params.arc_angle_deg:.1f}\u00b0)",
            f"  Max Extreme Fiber Strain:      {strain:.2f}% " + ("(Within elastic-plastic limit)" if strain < 5.0 else "(Stress relief recommended)"),
            f"  Minimum Roll Barrel Diameter:  {min_roll_dia:.1f} mm",
            "",
            f"INCREMENTAL BENDING / ROLL BUMP LINES ({len(bend_lines)} LINES):"
        ]
        if bend_lines:
            lines.append("  Station (mm)      Bending Angle      Description")
            lines.append("  -------------------------------------------------------------")
            for bl in bend_lines:
                lines.append(f"  {bl.station_mm:10.1f} mm    {bl.angle_deg:10.1f}\u00b0     {bl.label}")
        else:
            lines.append("  Continuous 3-roll / 4-roll automatic plate bending machine.")

        lines.extend([
            "=" * 78,
            "QUALITY CONTROL INSPECTION CHECKPOINTS:",
            "  [ ] 1. Verify plate diagonal squareness of flat blank prior to rolling.",
            "  [ ] 2. Check radius with 1000mm sweep template at middle and ends of strake.",
            "  [ ] 3. Verify longitudinal seam alignment (peaking tolerance <= 3.0 mm).",
            "=" * 78
        ])
        return "\n".join(lines)
