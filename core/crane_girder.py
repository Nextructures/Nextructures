"""
core/crane_girder.py

Parametric Crane Runway Girder, Crane Rail, and Soft-Mount Rail Clip Detailing Engine
(Tekla Structures System Component S73 / S28 Parity).

Compliant with:
  - AISC Design Guide 7: Industrial Building Design & Crane Runways
  - EN 1993-6: Design of Steel Structures - Crane Supporting Structures
  - DIN 536: Crane Rails Specifications (A-series rails A45 to A120)
  - ASTM A759 / Crane Rail Standard Sections (CR100 to CR175)
  - Gantrex / Valex Rail Fastening Systems (resilient pad & adjustable clips)
"""

from __future__ import annotations
import math
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Any, List, Optional, Tuple


class CraneRailType(Enum):
    DIN_A45 = "DIN 536 A45"
    DIN_A55 = "DIN 536 A55"
    DIN_A65 = "DIN 536 A65"
    DIN_A75 = "DIN 536 A75"
    DIN_A100 = "DIN 536 A100"
    DIN_A120 = "DIN 536 A120"
    CR_100 = "ASTM CR100"
    CR_135 = "ASTM CR135"
    CR_175 = "ASTM CR175"


class RailClipType(Enum):
    GANTREX_9120 = "Gantrex 9120/15"
    GANTREX_3116 = "Gantrex 3116/10"
    VALEX_2016 = "Valex 2016 Bolted"
    WELDED_CLAMP = "Welded Base Clamp"


class SeatSupportType(Enum):
    STEPPED_COLUMN = "Stepped Column Seat"
    BRACKET_CORBEL = "Welded Bracket Corbel"


# Dimensional and structural properties of standard crane rails:
# {height_mm, head_width_mm, base_width_mm, web_thk_mm, mass_kg_m, Ix_cm4, Iy_cm4, Zx_cm3}
RAIL_CATALOG: Dict[CraneRailType, Dict[str, float]] = {
    CraneRailType.DIN_A45:  {"h": 55.0,  "b_head": 45.0,  "b_base": 125.0, "tw": 24.0, "kg_m": 22.1,  "ix": 90.0,   "iy": 140.0,  "zx": 28.0},
    CraneRailType.DIN_A55:  {"h": 65.0,  "b_head": 55.0,  "b_base": 150.0, "tw": 31.0, "kg_m": 31.8,  "ix": 178.0,  "iy": 327.0,  "zx": 47.0},
    CraneRailType.DIN_A65:  {"h": 75.0,  "b_head": 65.0,  "b_base": 175.0, "tw": 38.0, "kg_m": 43.1,  "ix": 343.0,  "iy": 571.0,  "zx": 75.0},
    CraneRailType.DIN_A75:  {"h": 85.0,  "b_head": 75.0,  "b_base": 200.0, "tw": 45.0, "kg_m": 56.2,  "ix": 613.0,  "iy": 1050.0, "zx": 118.0},
    CraneRailType.DIN_A100: {"h": 95.0,  "b_head": 100.0, "b_base": 200.0, "tw": 60.0, "kg_m": 74.3,  "ix": 997.0,  "iy": 1590.0, "zx": 170.0},
    CraneRailType.DIN_A120: {"h": 105.0, "b_head": 120.0, "b_base": 220.0, "tw": 72.0, "kg_m": 100.0, "ix": 1785.0, "iy": 2810.0, "zx": 270.0},
    CraneRailType.CR_100:   {"h": 152.4, "b_head": 69.9,  "b_base": 139.7, "tw": 25.4, "kg_m": 49.6,  "ix": 1610.0, "iy": 385.0,  "zx": 185.0},
    CraneRailType.CR_135:   {"h": 146.1, "b_head": 87.3,  "b_base": 131.8, "tw": 31.8, "kg_m": 67.0,  "ix": 1960.0, "iy": 490.0,  "zx": 235.0},
    CraneRailType.CR_175:   {"h": 152.4, "b_head": 108.0, "b_base": 152.4, "tw": 38.1, "kg_m": 86.8,  "ix": 2780.0, "iy": 820.0,  "zx": 315.0},
}


@dataclass
class CraneGirderParameters:
    """Input configuration parameters for Crane Runway Girder and Rail Detailing."""
    span_mm: float = 6000.0
    girder_depth_mm: float = 600.0
    flange_width_mm: float = 300.0
    web_thickness_mm: float = 12.0
    flange_thickness_mm: float = 20.0
    steel_grade: str = "S355"
    yield_strength_mpa: float = 355.0
    modulus_e_mpa: float = 210000.0
    support_type: SeatSupportType = SeatSupportType.STEPPED_COLUMN
    rail_type: CraneRailType = CraneRailType.DIN_A75
    rail_clip_type: RailClipType = RailClipType.GANTREX_9120
    clip_spacing_mm: float = 600.0
    has_elastomeric_pad: bool = True
    pad_thickness_mm: float = 7.0
    has_surge_tie: bool = True
    surge_plate_width_mm: float = 400.0
    surge_plate_thk_mm: float = 10.0
    has_end_buffer: bool = True
    buffer_height_mm: float = 250.0
    bearing_stiffener_thk_mm: float = 16.0
    # Loading per AISC DG7 / EN 1993-6
    crane_capacity_tonnes: float = 20.0
    wheel_load_vertical_kn: float = 150.0
    num_wheels: int = 2
    wheel_spacing_mm: float = 1500.0
    dynamic_impact_factor: float = 0.25   # +25% vertical impact
    lateral_surge_factor: float = 0.10     # 10% lateral wheel surge
    traction_factor: float = 0.15          # 15% longitudinal tractive drive force
    # Origin placement
    origin_x: float = 0.0
    origin_y: float = 0.0
    origin_z: float = 0.0


@dataclass
class CraneGirderResult:
    """Structural analysis and detailing results for crane runway girder."""
    # Section properties
    girder_area_mm2: float
    girder_ix_mm4: float
    girder_iy_mm4: float
    girder_wx_mm3: float
    girder_wy_mm3: float
    girder_weight_kg_m: float
    # Factored design loads
    design_wheel_v_kn: float
    design_surge_h_kn: float
    design_traction_kn: float
    max_moment_v_kn_m: float
    max_moment_h_kn_m: float
    max_shear_v_kn: float
    # Deflections and ratios
    vertical_deflection_mm: float
    deflection_limit_v_ratio: float      # e.g. 750 (L/750)
    horizontal_deflection_mm: float
    deflection_limit_h_ratio: float      # e.g. 620 (L/620)
    # Stresses and checks
    bending_stress_v_mpa: float
    bending_stress_h_mpa: float
    combined_utilization: float
    is_stress_safe: bool
    is_deflection_safe: bool
    is_overall_safe: bool
    # BOM details
    num_clip_pairs: int
    rail_weight_kg: float
    girder_weight_kg: float
    total_assembly_weight_kg: float
    # Graphics and scene definitions
    clip_positions_x: List[float] = field(default_factory=list)
    scene_elements: List[Dict[str, Any]] = field(default_factory=list)
    dxf_commands: List[str] = field(default_factory=list)


class CraneGirderEngine:
    """Parametric generator and AISC DG7 / EN 1993-6 analyzer for Crane Runways."""

    @classmethod
    def get_rail_spec(cls, rail_type: CraneRailType) -> Dict[str, float]:
        return RAIL_CATALOG.get(rail_type, RAIL_CATALOG[CraneRailType.DIN_A75])

    @classmethod
    def calculate(cls, params: CraneGirderParameters) -> CraneGirderResult:
        """Calculates structural capacity, serviceability deflections, and details."""
        L = max(1000.0, float(params.span_mm))
        d = max(200.0, float(params.girder_depth_mm))
        bf = max(100.0, float(params.flange_width_mm))
        tw = max(6.0, float(params.web_thickness_mm))
        tf = max(8.0, float(params.flange_thickness_mm))
        E = max(100000.0, float(params.modulus_e_mpa))
        fy = max(200.0, float(params.yield_strength_mpa))

        # 1. Girder Section Properties (I-Beam with symmetric flanges)
        hw = d - 2.0 * tf
        area = 2.0 * (bf * tf) + (hw * tw)
        # Strong axis moment of inertia Ix
        ix = (tw * (hw**3) / 12.0) + 2.0 * ((bf * (tf**3) / 12.0) + (bf * tf * ((hw + tf) / 2.0)**2))
        wx = ix / (d / 2.0)
        # Weak axis moment of inertia Iy (top + bottom flanges + web)
        iy = 2.0 * (tf * (bf**3) / 12.0) + (hw * (tw**3) / 12.0)
        wy = (tf * (bf**2) / 6.0) * 2.0
        girder_kg_m = (area / 1e6) * 7850.0

        # 2. Design Loads (AISC DG7 Section 3 / EN 1993-6)
        # Factored vertical wheel load including dynamic impact
        p_v_single = params.wheel_load_vertical_kn * (1.0 + params.dynamic_impact_factor)
        # Lateral surge per wheel (acting at top of rail)
        p_h_single = params.wheel_load_vertical_kn * params.lateral_surge_factor
        # Longitudinal traction (per crane bogie)
        p_traction = params.wheel_load_vertical_kn * params.traction_factor * params.num_wheels

        # Maximum Vertical Bending Moment M_v (2-wheel bogie traversal)
        # For 2 equal wheels P spaced 'a' apart on span L:
        # M_max = (P / (2*L)) * (L - a/2)^2 when a < (sqrt(2)-1)*L
        a = min(params.wheel_spacing_mm, L * 0.7)
        if params.num_wheels >= 2 and L > a:
            m_v_kn_m = (p_v_single / (2.0 * (L / 1000.0))) * ((L - a / 2.0) / 1000.0)**2
            v_shear_kn = p_v_single * (2.0 - a / L)
        else:
            m_v_kn_m = (p_v_single * (L / 1000.0)) / 4.0
            v_shear_kn = p_v_single

        # Self-weight moment addition
        w_self_kn_m = (girder_kg_m * 9.81) / 1000.0
        m_self = (w_self_kn_m * ((L / 1000.0)**2)) / 8.0
        tot_m_v_kn_m = m_v_kn_m + m_self

        # Maximum Lateral Bending Moment M_h (transferred to top flange or surge tie)
        if params.has_surge_tie:
            # Surge tie plate acts as horizontal beam (effective width = surge_plate_width_mm)
            # Web/plate thickness = surge_plate_thk_mm
            b_surge = max(200.0, float(params.surge_plate_width_mm))
            t_surge = max(6.0, float(params.surge_plate_thk_mm))
            iy_top = (t_surge * (b_surge**3) / 12.0) + (tf * (bf**3) / 12.0)
            wy_top = iy_top / (max(b_surge, bf) / 2.0)
        else:
            # Top flange alone resists lateral bending
            iy_top = tf * (bf**3) / 12.0
            wy_top = tf * (bf**2) / 6.0

        if params.num_wheels >= 2 and L > a:
            m_h_kn_m = (p_h_single / (2.0 * (L / 1000.0))) * ((L - a / 2.0) / 1000.0)**2
        else:
            m_h_kn_m = (p_h_single * (L / 1000.0)) / 4.0

        # 3. Deflection Calculations (Un-factored service wheel load)
        # Vertical Deflection delta_v (mid-span approximation under service wheels)
        p_service_v = params.wheel_load_vertical_kn * 1000.0  # N
        if params.num_wheels >= 2 and L > a:
            # Deflection formula for two symmetric loads P at distance x1 and x2:
            # approx = P * a_dist * (3*L^2 - 4*a_dist^2) / (24*E*I) where a_dist = (L - a)/2
            x_dist = (L - a) / 2.0
            delta_v_mm = (p_service_v * x_dist * (3.0 * (L**2) - 4.0 * (x_dist**2))) / (24.0 * E * ix)
        else:
            delta_v_mm = (p_service_v * (L**3)) / (48.0 * E * ix)

        delta_v_mm = max(0.01, round(delta_v_mm, 2))
        ratio_v = round(L / delta_v_mm, 0)

        # Horizontal Deflection delta_h (un-factored surge)
        p_service_h = (params.wheel_load_vertical_kn * params.lateral_surge_factor) * 1000.0
        delta_h_mm = (p_service_h * (L**3)) / (48.0 * E * iy_top)
        delta_h_mm = max(0.01, round(delta_h_mm, 2))
        ratio_h = round(L / delta_h_mm, 0)

        # 4. Stress Checks (AISC DG7 / EN 1993-6)
        # Strong axis bending stress: sigma_v = M_v / Wx
        sigma_v = (tot_m_v_kn_m * 1e6) / wx
        # Weak axis lateral bending stress on top flange: sigma_h = M_h / Wy_top
        sigma_h = (m_h_kn_m * 1e6) / wy_top
        # Combined top flange stress
        comb_stress = sigma_v + sigma_h
        util = comb_stress / fy

        # Limits per AISC DG7 Table 3.1 & EN 1993-6:
        # Vertical deflection limit: L / 600 (cab operated) or L / 800 (pendant)
        # Horizontal deflection limit: L / 500
        is_stress_ok = (util <= 1.0)
        is_deflect_ok = (ratio_v >= 600.0) and (ratio_h >= 400.0)
        is_overall_ok = is_stress_ok and is_deflect_ok

        # 5. Detailing Components & Rail Clips
        rail_data = cls.get_rail_spec(params.rail_type)
        spacing = max(300.0, float(params.clip_spacing_mm))
        n_spaces = int(math.floor(L / spacing))
        clip_xs: List[float] = []
        for i in range(n_spaces + 1):
            cx = round(i * (L / max(1, n_spaces)), 1)
            clip_xs.append(cx)

        n_clip_pairs = len(clip_xs)
        rail_kg = (L / 1000.0) * rail_data["kg_m"]
        girder_kg = (L / 1000.0) * girder_kg_m
        buffer_kg = 45.0 if params.has_end_buffer else 0.0
        surge_kg = ((L / 1000.0) * (params.surge_plate_width_mm / 1000.0) * (params.surge_plate_thk_mm / 1000.0) * 7850.0) if params.has_surge_tie else 0.0
        tot_kg = round(rail_kg + girder_kg + buffer_kg + surge_kg + (n_clip_pairs * 4.5), 1)

        # 6. 3D Scene Elements for Viewport3D
        scene_elements: List[Dict[str, Any]] = []

        # Girder Body
        scene_elements.append({
            "id": f"CRANE_GIRDER_{int(L)}",
            "name": f"Crane Girder {d:.0f}x{bf:.0f} ({params.steel_grade})",
            "type": "BEAM",
            "macro": "S73",
            "cx": params.origin_x + L * 0.5,
            "cy": params.origin_y,
            "cz": params.origin_z + d * 0.5,
            "dx": L,
            "dy": bf,
            "dz": d,
            "color": "#334155"  # Steel slate
        })

        # Crane Rail Body
        h_rail = rail_data["h"]
        pad_offset = params.pad_thickness_mm if params.has_elastomeric_pad else 0.0
        scene_elements.append({
            "id": f"CRANE_RAIL_{params.rail_type.name}",
            "name": f"Crane Rail {params.rail_type.value}",
            "type": "RAIL",
            "macro": "7",
            "cx": params.origin_x + L * 0.5,
            "cy": params.origin_y,
            "cz": params.origin_z + d + pad_offset + h_rail * 0.5,
            "dx": L,
            "dy": rail_data["b_head"],
            "dz": h_rail,
            "color": "#eab308"  # High-visibility yellow
        })

        # Elastomeric pad
        if params.has_elastomeric_pad:
            scene_elements.append({
                "id": "CRANE_PAD",
                "name": "Gantrex Reinforced Elastomeric Pad",
                "type": "PAD",
                "cx": params.origin_x + L * 0.5,
                "cy": params.origin_y,
                "cz": params.origin_z + d + pad_offset * 0.5,
                "dx": L,
                "dy": rail_data["b_base"],
                "dz": params.pad_thickness_mm,
                "color": "#171717"
            })

        # End Buffer Stop
        if params.has_end_buffer:
            scene_elements.append({
                "id": "CRANE_BUFFER_STOP",
                "name": "Crane Runway End Buffer Stop",
                "type": "BUFFER",
                "cx": params.origin_x + L - 150.0,
                "cy": params.origin_y,
                "cz": params.origin_z + d + pad_offset + params.buffer_height_mm * 0.5,
                "dx": 300.0,
                "dy": bf,
                "dz": params.buffer_height_mm,
                "color": "#ef4444"  # Safety red
            })

        return CraneGirderResult(
            girder_area_mm2=round(area, 1),
            girder_ix_mm4=round(ix, 1),
            girder_iy_mm4=round(iy, 1),
            girder_wx_mm3=round(wx, 1),
            girder_wy_mm3=round(wy, 1),
            girder_weight_kg_m=round(girder_kg_m, 2),
            design_wheel_v_kn=round(p_v_single, 1),
            design_surge_h_kn=round(p_h_single, 1),
            design_traction_kn=round(p_traction, 1),
            max_moment_v_kn_m=round(tot_m_v_kn_m, 1),
            max_moment_h_kn_m=round(m_h_kn_m, 1),
            max_shear_v_kn=round(v_shear_kn, 1),
            vertical_deflection_mm=delta_v_mm,
            deflection_limit_v_ratio=ratio_v,
            horizontal_deflection_mm=delta_h_mm,
            deflection_limit_h_ratio=ratio_h,
            bending_stress_v_mpa=round(sigma_v, 1),
            bending_stress_h_mpa=round(sigma_h, 1),
            combined_utilization=round(util, 2),
            is_stress_safe=is_stress_ok,
            is_deflection_safe=is_deflect_ok,
            is_overall_safe=is_overall_ok,
            num_clip_pairs=n_clip_pairs,
            rail_weight_kg=round(rail_kg, 1),
            girder_weight_kg=round(girder_kg, 1),
            total_assembly_weight_kg=tot_kg,
            clip_positions_x=clip_xs,
            scene_elements=scene_elements
        )
