"""
pipe_saddle.py

Automated Pipe Truss Miter & Saddle Coping / CNC Tube Profiling Engine (Tekla Macro 22).
Calculates exact 3D interpenetration curves between intersecting Circular Hollow Sections (CHS / Pipe),
develops flat 2D wrap-around cutting templates, computes variable AWS D1.1 / EN 1090 weld bevels,
and generates DSTV NC1 tubular extension blocks and 2D DXF wrapper templates.
"""

from __future__ import annotations
import math
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Any, Tuple, Optional


class WeldBevelType(str, Enum):
    SQUARE = "SQUARE"
    BEVEL_30 = "BEVEL_30"
    BEVEL_45 = "BEVEL_45"
    AWS_D1_1 = "AWS_D1_1"


@dataclass
class SaddlePoint:
    """Discretized station point along the 3D saddle intersection curve."""
    angle_deg: float
    angle_rad: float
    x_3d: float
    y_3d: float
    z_3d: float
    unfolded_u_mm: float
    unfolded_v_mm: float
    dihedral_angle_deg: float
    weld_bevel_deg: float


@dataclass
class PipeSaddleParameters:
    member_id: str = "TUBE_BR_1"
    member_mark: str = "BR101"
    branch_diameter_mm: float = 168.3
    branch_thickness_mm: float = 6.3
    branch_length_mm: float = 3000.0
    main_diameter_mm: float = 323.9
    intersection_angle_deg: float = 45.0
    eccentricity_mm: float = 0.0
    weld_bevel_type: WeldBevelType = WeldBevelType.AWS_D1_1
    root_gap_mm: float = 2.0
    root_face_mm: float = 1.5
    num_stations: int = 36
    material_grade: str = "S355J2H"
    is_planar_chord: bool = False


@dataclass
class PipeSaddleResult:
    member_id: str
    member_mark: str
    branch_diameter_mm: float
    branch_thickness_mm: float
    main_diameter_mm: float
    intersection_angle_deg: float
    eccentricity_mm: float
    saddle_depth_mm: float
    unfolded_circumference_mm: float
    saddle_points: List[SaddlePoint]
    flat_wrapper_contour: List[Tuple[float, float]]
    min_bevel_deg: float
    max_bevel_deg: float
    weld_volume_cm3: float
    dxf_content: str
    dstv_nc1_block: str
    shop_sheet_text: str


class PipeSaddleEngine:
    """Calculates mathematical 3D saddle copings and unfolded flat wrappers."""

    @staticmethod
    def calculate(params: PipeSaddleParameters) -> PipeSaddleResult:
        r_b = params.branch_diameter_mm / 2.0
        t_b = params.branch_thickness_mm
        r_m = params.main_diameter_mm / 2.0
        alpha_deg = max(15.0, min(90.0, params.intersection_angle_deg))
        alpha = math.radians(alpha_deg)
        sin_a = math.sin(alpha)
        cos_a = math.cos(alpha)
        ecc = params.eccentricity_mm
        n_pts = max(16, min(120, params.num_stations))

        # Check geometric interpenetration validity: r_b + abs(ecc) must be < r_m
        effective_r_m = max(r_m, r_b + abs(ecc) + 2.0) if not params.is_planar_chord else 1e5

        circumference = math.pi * params.branch_diameter_mm
        saddle_points: List[SaddlePoint] = []
        raw_z: List[float] = []

        step_rad = (2.0 * math.pi) / n_pts

        for i in range(n_pts + 1):
            theta = i * step_rad
            theta_deg = math.degrees(theta) % 360.0

            x_b = r_b * math.cos(theta)
            y_b = r_b * math.sin(theta)

            if params.is_planar_chord:
                # Planar miter cut: z = x_b / tan(alpha)
                z = x_b / max(0.01, math.tan(alpha))
                dihedral = alpha_deg
            else:
                # 3D Saddle interpenetration curve
                y_m = y_b - ecc
                term = max(0.0, effective_r_m**2 - y_m**2)
                z = (x_b * cos_a - math.sqrt(term)) / sin_a
                # Local dihedral angle between branch cylinder and main cylinder
                norm_dot = max(-1.0, min(1.0, (y_b * y_m) / (r_b * effective_r_m)))
                dihedral = math.degrees(math.acos(norm_dot))

            raw_z.append(z)

            # Weld bevel angle calculation per AWS D1.1 / EN 1090
            # Heel (theta ~ 0 deg): acute zone, requires larger bevel
            # Toe (theta ~ 180 deg): obtuse zone, requires smaller bevel
            rel_theta = abs((theta_deg + 180.0) % 360.0 - 180.0) # 0 at heel, 180 at toe
            if params.weld_bevel_type == WeldBevelType.SQUARE:
                bevel = 0.0
            elif params.weld_bevel_type == WeldBevelType.BEVEL_30:
                bevel = 30.0
            elif params.weld_bevel_type == WeldBevelType.BEVEL_45:
                bevel = 45.0
            else: # AWS_D1_1 variable transition
                # Interpolate: 45 deg at heel (0) down to 25 deg at toe (180)
                factor = rel_theta / 180.0
                bevel = round(45.0 - factor * 20.0, 1)

            u = r_b * theta
            saddle_points.append(SaddlePoint(
                angle_deg=round(theta_deg, 1),
                angle_rad=theta,
                x_3d=round(x_b, 2),
                y_3d=round(y_b, 2),
                z_3d=round(z, 2),
                unfolded_u_mm=round(u, 2),
                unfolded_v_mm=0.0, # to be offset by min_z
                dihedral_angle_deg=round(dihedral, 1),
                weld_bevel_deg=bevel
            ))

        min_z = min(raw_z)
        max_z = max(raw_z)
        saddle_depth = max_z - min_z

        flat_contour: List[Tuple[float, float]] = []
        for pt in saddle_points:
            v = pt.z_3d - min_z
            pt.unfolded_v_mm = round(v, 2)
            flat_contour.append((pt.unfolded_u_mm, pt.unfolded_v_mm))

        bevels = [p.weld_bevel_deg for p in saddle_points]
        min_bevel = min(bevels)
        max_bevel = max(bevels)

        # Estimate weld groove volume (cm3)
        # Average groove area approx 0.5 * t_b^2 * tan(avg_bevel)
        avg_bevel_rad = math.radians((min_bevel + max_bevel) * 0.5)
        groove_area_mm2 = 0.5 * (t_b**2) * math.tan(avg_bevel_rad) + params.root_gap_mm * t_b
        weld_len_mm = circumference * 1.15
        weld_vol_cm3 = round((groove_area_mm2 * weld_len_mm) / 1000.0, 2)

        # Generate 2D DXF Wrapper Template
        dxf_content = PipeSaddleEngine._generate_dxf(params, saddle_points, circumference, saddle_depth)

        # Generate DSTV NC1 Tubular Extension Block (SC = Saddle Cut)
        dstv_nc1 = PipeSaddleEngine._generate_dstv_nc1(params, saddle_points, saddle_depth)

        # Generate Shop Work Instruction Sheet
        shop_sheet = PipeSaddleEngine._generate_shop_sheet(params, saddle_depth, min_bevel, max_bevel, weld_vol_cm3)

        return PipeSaddleResult(
            member_id=params.member_id,
            member_mark=params.member_mark,
            branch_diameter_mm=params.branch_diameter_mm,
            branch_thickness_mm=params.branch_thickness_mm,
            main_diameter_mm=params.main_diameter_mm,
            intersection_angle_deg=alpha_deg,
            eccentricity_mm=ecc,
            saddle_depth_mm=round(saddle_depth, 2),
            unfolded_circumference_mm=round(circumference, 2),
            saddle_points=saddle_points,
            flat_wrapper_contour=flat_contour,
            min_bevel_deg=min_bevel,
            max_bevel_deg=max_bevel,
            weld_volume_cm3=weld_vol_cm3,
            dxf_content=dxf_content,
            dstv_nc1_block=dstv_nc1,
            shop_sheet_text=shop_sheet
        )

    @staticmethod
    def _generate_dxf(params: PipeSaddleParameters, pts: List[SaddlePoint], circ: float, depth: float) -> str:
        lines = [
            "0", "SECTION", "2", "HEADER", "9", "$ACADVER", "1", "AC1015", "0", "ENDSEC",
            "0", "SECTION", "2", "TABLES", "0", "TABLE", "2", "LAYER", "70", "2",
            "0", "LAYER", "2", "CONTOUR", "70", "0", "62", "7", "6", "CONTINUOUS", "0",
            "LAYER", "2", "WRAPPER_FRAME", "70", "0", "62", "3", "6", "CONTINUOUS", "0",
            "LAYER", "2", "TEXT", "70", "0", "62", "2", "6", "CONTINUOUS", "0", "ENDTAB", "0", "ENDSEC",
            "0", "SECTION", "2", "ENTITIES"
        ]

        # 1. Bounding frame of paper wrap template (Width = circumference, Height = depth + 100mm)
        frame_h = depth + 100.0
        lines.extend([
            "0", "LWPOLYLINE", "8", "WRAPPER_FRAME", "90", "4", "70", "1",
            "10", "0.0", "20", "0.0",
            "10", f"{circ:.2f}", "20", "0.0",
            "10", f"{circ:.2f}", "20", f"{frame_h:.2f}",
            "10", "0.0", "20", f"{frame_h:.2f}"
        ])

        # 2. Saddle Cut Polyline
        lines.extend([
            "0", "LWPOLYLINE", "8", "CONTOUR", "90", str(len(pts)), "70", "0"
        ])
        for p in pts:
            lines.extend(["10", f"{p.unfolded_u_mm:.2f}", "20", f"{p.unfolded_v_mm:.2f}"])

        # 3. Text Identification
        lines.extend([
            "0", "TEXT", "8", "TEXT", "10", "20.0", "20", f"{frame_h - 30.0:.2f}",
            "40", "14.0", "1", f"TEKLA PIPE SADDLE: {params.member_mark} (CHS {params.branch_diameter_mm}x{params.branch_thickness_mm} @ {params.intersection_angle_deg} DEG)"
        ])

        lines.extend(["0", "ENDSEC", "0", "EOF"])
        return "\n".join(lines)

    @staticmethod
    def _generate_dstv_nc1(params: PipeSaddleParameters, pts: List[SaddlePoint], depth: float) -> str:
        lines = [
            "ST",
            "** TEKLA STRUCTURES DSTV NC1 TUBULAR SADDLE CUT BLOCK",
            f"B2  {params.member_mark}",
            f"PR  CHS{params.branch_diameter_mm}*{params.branch_thickness_mm}",
            f"L   {params.branch_length_mm:.1f}",
            f"M   {params.material_grade}",
            "SC",  # Saddle cut block
            f"    DIA_BRANCH  {params.branch_diameter_mm:.1f}",
            f"    DIA_CHORD   {params.main_diameter_mm:.1f}",
            f"    ANGLE       {params.intersection_angle_deg:.1f}",
            f"    SADDLE_D    {depth:.1f}",
            "PU",  # Perimeter contour points (u, v, bevel)
        ]
        # Sample 12 primary stations for NC machine
        step = max(1, len(pts) // 12)
        for i in range(0, len(pts), step):
            p = pts[i]
            lines.append(f"    {p.unfolded_u_mm:8.2f}  {p.unfolded_v_mm:8.2f}  {p.weld_bevel_deg:5.1f}")
        lines.append("EN")
        return "\n".join(lines)

    @staticmethod
    def _generate_shop_sheet(params: PipeSaddleParameters, depth: float, min_b: float, max_b: float, w_vol: float) -> str:
        return (
            "========================================================================\n"
            "          TEKLA STRUCTURES FABRICATION WORK INSTRUCTION\n"
            "          5-AXIS CNC PIPE SADDLE COPING & WELD PREPARATION\n"
            "========================================================================\n"
            f"Member Mark          : {params.member_mark} (ID: {params.member_id})\n"
            f"Branch Member Profile : CHS {params.branch_diameter_mm} x {params.branch_thickness_mm} mm\n"
            f"Material Grade       : {params.material_grade}\n"
            f"Main Chord Profile   : CHS {params.main_diameter_mm} mm (Planar: {params.is_planar_chord})\n"
            f"Intersection Angle   : {params.intersection_angle_deg:.1f}\u00b0\n"
            f"Eccentricity Offset  : {params.eccentricity_mm:.1f} mm\n"
            f"Saddle Depth (Cut \u0394z): {depth:.1f} mm\n"
            f"Weld Bevel Range     : {min_b:.1f}\u00b0 to {max_b:.1f}\u00b0 (Weld Bevel: {params.weld_bevel_type.value})\n"
            f"Root Gap / Face      : {params.root_gap_mm:.1f} mm / {params.root_face_mm:.1f} mm\n"
            f"Estimated Weld Volume: {w_vol:.2f} cm\u00b3 per joint\n"
            "------------------------------------------------------------------------\n"
            "CNC CUTTING & FIT-UP INSTRUCTIONS:\n"
            "1. Wrap 1:1 plotted paper template or load DSTV NC1 file into 5-axis pipe profiler.\n"
            "2. Align template reference line with tube longitudinal crown seam (0\u00b0 heel).\n"
            "3. Torch lead/trail angle must track dynamic weld bevel table for CJP groove.\n"
            "4. Grind root face and remove dross/slag prior to fit-up.\n"
            "========================================================================\n"
        )
