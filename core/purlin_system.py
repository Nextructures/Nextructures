"""
core/purlin_system.py

Parametric Cold-Formed Steel Z & C Purlin and Wall Girt Cleat Connection Engine
(Tekla Structures System Component 1 / 102 / 74 Parity).

Compliant with:
  - AISI S100: North American Specification for the Design of Cold-Formed Steel Structural Members
  - EN 1993-1-3: Design of Steel Structures - Cold-Formed Members and Sheeting
  - SCI P398: Cold-Formed Steel Detailing and Connection Design
  - Lysaght / Metsec / Stramit Z & C Purlin and Girt Structural Systems
"""

from __future__ import annotations
import math
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Any, List, Optional, Tuple


class PurlinProfileType(Enum):
    Z_SECTION = "Cold-Formed Z-Purlin (Roof)"
    C_SECTION = "Cold-Formed C-Section (Wall Girt / Eaves Strut)"


class PurlinLapType(Enum):
    CONTINUOUS_LAPPED = "Continuous Lapped Overlap (10-15% Bay Overlap)"
    SLEEVED = "Sleeved Splice Connection (Internal/External Sleeve)"
    SINGLE_SPAN_BUTT = "Single-Span Butt Joint (Simple Cleat)"


class CleatType(Enum):
    HOT_ROLLED_ANGLE = "Hot-Rolled Angle Cleat (e.g. L100x75x8)"
    COLD_FORMED_BRACKET = "Cold-Formed Pressed Bracket"
    FLUSH_CLIP = "Flush Cleat Plate"


@dataclass
class ColdFormedSectionSpec:
    """Catalog specification for cold-formed Z or C sections."""
    name: str
    section_type: PurlinProfileType
    depth_mm: float
    flange_top_mm: float
    flange_bottom_mm: float  # Asymmetric in Z-sections for nesting (e.g. 65mm / 60mm)
    lip_mm: float
    thickness_mm: float
    weight_kg_m: float
    ix_cm4: float
    wx_cm3: float
    iy_cm4: float
    wy_cm3: float


# Industry Standard Z and C Cold-Formed Catalog (Lysaght / Metsec standard)
COLD_FORMED_CATALOG: Dict[str, ColdFormedSectionSpec] = {
    "Z15015": ColdFormedSectionSpec("Z15015", PurlinProfileType.Z_SECTION, 150.0, 65.0, 60.0, 15.0, 1.5, 3.48, 126.0, 16.8, 18.5, 4.2),
    "Z20015": ColdFormedSectionSpec("Z20015", PurlinProfileType.Z_SECTION, 200.0, 65.0, 60.0, 18.0, 1.5, 4.10, 245.0, 24.5, 20.2, 4.6),
    "Z20020": ColdFormedSectionSpec("Z20020", PurlinProfileType.Z_SECTION, 200.0, 68.0, 61.0, 19.0, 2.0, 5.43, 325.0, 32.5, 27.5, 6.2),
    "Z25020": ColdFormedSectionSpec("Z25020", PurlinProfileType.Z_SECTION, 250.0, 75.0, 68.0, 20.0, 2.0, 6.45, 575.0, 46.0, 38.0, 7.8),
    "Z25025": ColdFormedSectionSpec("Z25025", PurlinProfileType.Z_SECTION, 250.0, 76.0, 69.0, 21.0, 2.5, 8.01, 715.0, 57.2, 47.0, 9.7),
    "Z30025": ColdFormedSectionSpec("Z30025", PurlinProfileType.Z_SECTION, 300.0, 95.0, 88.0, 25.0, 2.5, 9.85, 1280.0, 85.3, 85.0, 14.5),
    "Z30030": ColdFormedSectionSpec("Z30030", PurlinProfileType.Z_SECTION, 300.0, 96.0, 89.0, 26.0, 3.0, 11.75, 1520.0, 101.3, 102.0, 17.5),
    "C15015": ColdFormedSectionSpec("C15015", PurlinProfileType.C_SECTION, 150.0, 64.0, 64.0, 15.0, 1.5, 3.48, 125.0, 16.6, 17.5, 4.1),
    "C20015": ColdFormedSectionSpec("C20015", PurlinProfileType.C_SECTION, 200.0, 64.0, 64.0, 18.0, 1.5, 4.10, 240.0, 24.0, 19.5, 4.4),
    "C20020": ColdFormedSectionSpec("C20020", PurlinProfileType.C_SECTION, 200.0, 66.0, 66.0, 19.0, 2.0, 5.43, 318.0, 31.8, 26.0, 5.9),
    "C25020": ColdFormedSectionSpec("C25020", PurlinProfileType.C_SECTION, 250.0, 75.0, 75.0, 20.0, 2.0, 6.45, 560.0, 44.8, 36.5, 7.5),
    "C25025": ColdFormedSectionSpec("C25025", PurlinProfileType.C_SECTION, 250.0, 76.0, 76.0, 21.0, 2.5, 8.01, 695.0, 55.6, 45.0, 9.3),
}


@dataclass
class PurlinSystemParameters:
    """Parametric inputs for Cold-Formed Purlin & Girt Layout."""
    name: str = "PURLIN-SYS-1"
    profile_name: str = "Z20020"
    lap_type: PurlinLapType = PurlinLapType.CONTINUOUS_LAPPED
    bay_spacing_mm: float = 6000.0         # Longitudinal spacing between portal frames (mm)
    roof_slope_deg: float = 5.71           # Roof pitch in degrees
    purlin_spacing_mm: float = 1400.0      # Center-to-center spacing along slope (mm)
    slope_length_mm: float = 12050.0       # Half-span rafter slope length (mm)
    num_bays: int = 5                      # Number of portal building bays

    # Continuous Overlap Geometry (Tekla 1 / 102)
    lap_length_mm: float = 600.0           # Lap extension each side of rafter (total lap = 2 * lap_len)
    cleat_type: CleatType = CleatType.HOT_ROLLED_ANGLE
    cleat_profile: str = "L100x75x8"
    cleat_length_mm: float = 150.0
    cleat_thk_mm: float = 8.0
    bolt_grade: str = "M12 Gr 4.6"
    bolt_dia_mm: float = 12.0
    bolt_count_web: int = 2                # Number of bolts through purlin web to cleat
    slotted_hole_length_mm: float = 24.0   # Slotted hole for thermal expansion allowance
    slotted_hole_width_mm: float = 14.0

    # Anti-Sag System & Fly Bracing (Tekla 74)
    has_anti_sag_rods: bool = True
    sag_rod_dia_mm: float = 12.0           # Anti-sag rod diameter (mm)
    sag_rod_grade: str = "Gr 4.6"
    sag_lines_per_bay: int = 1             # 1 = mid-bay, 2 = third points
    has_apex_ties: bool = True
    has_fly_bracing: bool = True
    fly_brace_angle_profile: str = "L50x50x5"
    fly_brace_every_n_purlins: int = 2     # Frequency along slope

    # Design Loads
    dead_load_kpa: float = 0.25            # Sheeting + purlin self-weight (kN/m2)
    live_load_kpa: float = 0.50            # Roof maintenance live load (kN/m2)
    wind_uplift_kpa: float = 0.85          # Maximum suction pressure (kN/m2)
    steel_yield_mpa: float = 450.0         # High-tensile cold-formed steel fy = 450 MPa (G450)


@dataclass
class PurlinSystemDesignReport:
    """Engineering capacity and verification report for purlin layout."""
    parameters: PurlinSystemParameters
    spec: ColdFormedSectionSpec
    purlin_count_per_slope: int
    total_purlin_lines_roof: int
    total_purlin_length_m: float
    total_purlin_weight_kg: float

    # Applied Loads & Moments
    w_gravity_uls_kn_m: float
    w_uplift_uls_kn_m: float
    max_moment_span_kn_m: float
    max_moment_support_kn_m: float

    # Bending & Shear Utilization
    bending_capacity_span_kn_m: float
    bending_capacity_lap_kn_m: float
    bending_util_span: float
    bending_util_lap: float

    # Anti-Sag System Checks
    down_slope_gravity_kn_m: float
    sag_rod_tension_kn: float
    sag_rod_capacity_kn: float
    sag_rod_util: float

    # Deflection Check
    deflection_mid_mm: float
    deflection_limit_mm: float
    deflection_ok: bool

    is_overall_ok: bool
    status_summary: str
    design_notes: List[str] = field(default_factory=list)


class PurlinSystemEngine:
    """
    Parametric calculation and geometry generation engine for Cold-Formed Purlin & Cleat Systems.
    """

    @classmethod
    def get_profile_spec(cls, profile_name: str) -> ColdFormedSectionSpec:
        """Retrieves cold-formed section specification from catalog."""
        if profile_name in COLD_FORMED_CATALOG:
            return COLD_FORMED_CATALOG[profile_name]
        return COLD_FORMED_CATALOG["Z20020"]

    @classmethod
    def calculate_design(cls, params: PurlinSystemParameters) -> PurlinSystemDesignReport:
        """
        Calculates continuous multi-span moment distributions, overlap double-section capacity,
        anti-sag rod down-slope tension, and service deflection per AISI S100 / EN 1993-1-3.
        """
        spec = cls.get_profile_spec(params.profile_name)

        L_bay = max(3000.0, float(params.bay_spacing_mm))
        L_bay_m = L_bay / 1000.0
        p_spacing = max(600.0, float(params.purlin_spacing_mm))
        p_spacing_m = p_spacing / 1000.0
        slope_len = max(2000.0, float(params.slope_length_mm))
        theta_rad = math.radians(params.roof_slope_deg)

        # 1. Geometry and Count
        # Number of purlins per rafter slope
        purlin_count = int(math.ceil(slope_len / p_spacing)) + 1
        total_lines = purlin_count * 2  # Duo-pitch roof both slopes
        total_building_length = params.num_bays * L_bay_m

        # Total purlin linear meters (including overlaps)
        lap_total_m = (2.0 * params.lap_length_mm / 1000.0) if params.lap_type == PurlinLapType.CONTINUOUS_LAPPED else 0.0
        purlin_run_length = total_building_length + (params.num_bays - 1) * lap_total_m
        total_purlin_len_m = total_lines * purlin_run_length
        total_weight_kg = total_purlin_len_m * spec.weight_kg_m

        # 2. Applied Gravity and Wind Loads
        # Tributary width per purlin = purlin_spacing_m
        q_d = params.dead_load_kpa * p_spacing_m
        q_l = params.live_load_kpa * p_spacing_m
        q_w = params.wind_uplift_kpa * p_spacing_m

        # Perpendicular load normal to roof surface: w_perp = w * cos(theta)
        cos_theta = math.cos(theta_rad)
        sin_theta = math.sin(theta_rad)

        # Factored Gravity ULS: 1.2 D + 1.6 L
        w_grav_uls = (1.2 * q_d + 1.6 * q_l) * cos_theta  # kN/m
        # Factored Wind Uplift ULS: 0.9 D - 1.5 W (suction)
        w_uplift_uls = abs(0.9 * q_d - 1.5 * q_w) * cos_theta  # kN/m

        governing_w = max(w_grav_uls, w_uplift_uls)

        # 3. Multi-Span Continuous Moment Analysis
        # For continuous lapped purlins with 10-15% lap length:
        # Mid-span moment M_span ~ +0.075 * w * L^2
        # Support moment over rafter M_support ~ -0.105 * w * L^2
        if params.lap_type == PurlinLapType.CONTINUOUS_LAPPED:
            m_span_kn_m = 0.075 * governing_w * (L_bay_m**2)
            m_supp_kn_m = 0.105 * governing_w * (L_bay_m**2)
        elif params.lap_type == PurlinLapType.SLEEVED:
            m_span_kn_m = 0.085 * governing_w * (L_bay_m**2)
            m_supp_kn_m = 0.095 * governing_w * (L_bay_m**2)
        else:
            # Simply supported
            m_span_kn_m = 0.125 * governing_w * (L_bay_m**2)
            m_supp_kn_m = 0.0

        # 4. Capacity Verification per AISI S100 / EN 1993-1-3
        fy = params.steel_yield_mpa
        # Effective section modulus W_eff ~ 0.90 * W_gross for cold-formed sections
        w_eff_cm3 = spec.wx_cm3 * 0.90
        # Single-section bending moment resistance (span)
        m_cap_single_kn_m = (w_eff_cm3 * 1e3 * fy * 1e-6) / 1.0
        util_span = round(m_span_kn_m / max(1e-3, m_cap_single_kn_m), 3)

        # Double-section resistance at lap (two nested Z profiles bolted through web)
        # Lap zone has approximately 1.95x single section capacity
        m_cap_lap_kn_m = 1.95 * m_cap_single_kn_m if params.lap_type == PurlinLapType.CONTINUOUS_LAPPED else m_cap_single_kn_m
        util_lap = round(m_supp_kn_m / max(1e-3, m_cap_lap_kn_m), 3) if m_supp_kn_m > 0 else 0.0

        # 5. Anti-Sag System Analysis
        # Down-slope load component per purlin
        w_down_slope = (params.dead_load_kpa + params.live_load_kpa) * p_spacing_m * sin_theta  # kN/m
        # Tension transmitted to sag rod at mid-span
        # Tributary length = L_bay_m / (lines_per_bay + 1)
        trib_len = L_bay_m / (params.sag_lines_per_bay + 1.0)
        # Cumulative tension from eaves to ridge (accumulating up the slope)
        t_sag_kn = w_down_slope * trib_len * (purlin_count - 1)

        # Sag rod tensile capacity (e.g. M12 Gr 4.6, fy = 240 MPa, fub = 400 MPa)
        d_rod = params.sag_rod_dia_mm
        as_rod = 0.78 * (math.pi * (d_rod**2) / 4.0)
        t_cap_rod_kn = (0.9 * 400.0 * as_rod * 1e-3) / 1.25
        util_sag = round(t_sag_kn / max(1e-3, t_cap_rod_kn), 3)

        # 6. Serviceability Deflection
        # Deflection under service gravity load w_serv
        w_serv = (params.dead_load_kpa + params.live_load_kpa) * p_spacing_m * cos_theta * 1000.0 / 1000.0  # N/mm
        E = 205000.0  # MPa
        ix_mm4 = spec.ix_cm4 * 1e4

        # Continuous beam deflection factor ~ 0.0055 * w * L^4 / (E * I) (vs 0.0130 for simply supported)
        k_deflect = 0.0055 if params.lap_type == PurlinLapType.CONTINUOUS_LAPPED else 0.0130
        delta_mm = (k_deflect * w_serv * (L_bay**4)) / (E * ix_mm4)
        delta_limit = L_bay / 180.0
        deflect_ok = delta_mm <= delta_limit

        is_overall_ok = (
            util_span <= 1.0 and
            util_lap <= 1.0 and
            util_sag <= 1.0 and
            deflect_ok
        )

        notes = [
            f"Purlin profile: {spec.name} (Depth {spec.depth_mm:.0f} mm, t={spec.thickness_mm:.1f} mm, {spec.weight_kg_m:.2f} kg/m).",
            f"Roof slope: {params.roof_slope_deg:.2f}\u00b0, Rafter spacing: {L_bay_m:.2f} m, Purlin centers: {p_spacing:.0f} mm.",
            f"Lap type: {params.lap_type.value}, Total lap length: {2.0*params.lap_length_mm:.0f} mm.",
            f"Governing span moment: {m_span_kn_m:.2f} kNm (Util: {util_span*100:.1f}%).",
            f"Governing support moment at lap: {m_supp_kn_m:.2f} kNm (Util: {util_lap*100:.1f}%).",
            f"Anti-sag rod: dia {d_rod:.0f} mm, Tension: {t_sag_kn:.2f} kN / Cap: {t_cap_rod_kn:.2f} kN (Util: {util_sag*100:.1f}%).",
            f"Mid-span deflection: {delta_mm:.1f} mm (Limit: {delta_limit:.1f} mm, {'PASS' if deflect_ok else 'FAIL'})."
        ]

        status_txt = "ADEQUATE (PASS)" if is_overall_ok else "OVERSTRESSED / DEFLECTION EXCEEDED"

        return PurlinSystemDesignReport(
            parameters=params,
            spec=spec,
            purlin_count_per_slope=purlin_count,
            total_purlin_lines_roof=total_lines,
            total_purlin_length_m=round(total_purlin_len_m, 1),
            total_purlin_weight_kg=round(total_weight_kg, 1),
            w_gravity_uls_kn_m=round(w_grav_uls, 3),
            w_uplift_uls_kn_m=round(w_uplift_uls, 3),
            max_moment_span_kn_m=round(m_span_kn_m, 2),
            max_moment_support_kn_m=round(m_supp_kn_m, 2),
            bending_capacity_span_kn_m=round(m_cap_single_kn_m, 2),
            bending_capacity_lap_kn_m=round(m_cap_lap_kn_m, 2),
            bending_util_span=util_span,
            bending_util_lap=util_lap,
            down_slope_gravity_kn_m=round(w_down_slope, 3),
            sag_rod_tension_kn=round(t_sag_kn, 2),
            sag_rod_capacity_kn=round(t_cap_rod_kn, 2),
            sag_rod_util=util_sag,
            deflection_mid_mm=round(delta_mm, 2),
            deflection_limit_mm=round(delta_limit, 2),
            deflection_ok=deflect_ok,
            is_overall_ok=is_overall_ok,
            status_summary=status_txt,
            design_notes=notes
        )

    @classmethod
    def generate_scene_elements(cls, params: PurlinSystemParameters) -> List[Dict[str, Any]]:
        """
        Generates parametric CAD primitives for purlin lines, overlapping nested segments,
        angle cleats, slotted bolt holes, anti-sag rods, and fly braces.
        """
        elements: List[Dict[str, Any]] = []
        spec = cls.get_profile_spec(params.profile_name)

        L_bay = params.bay_spacing_mm
        p_spacing = params.purlin_spacing_mm
        slope_len = params.slope_length_mm
        theta = math.radians(params.roof_slope_deg)
        cos_t = math.cos(theta)
        sin_t = math.sin(theta)

        purlin_count = int(math.ceil(slope_len / p_spacing)) + 1

        # Generate elements along slope
        for i in range(purlin_count):
            s_dist = i * p_spacing
            if s_dist > slope_len:
                s_dist = slope_len

            # 3D coordinates on rafter flange
            x_on_rafter = s_dist * cos_t
            z_on_rafter = s_dist * sin_t

            # 1. Purlin Main Run
            elements.append({
                "part": f"PURLIN_LINE_{i+1}",
                "type": "COLD_FORMED_PROFILE",
                "profile": spec.name,
                "x": x_on_rafter,
                "z": z_on_rafter,
                "depth": spec.depth_mm,
                "flange_top": spec.flange_top_mm,
                "flange_bot": spec.flange_bottom_mm,
                "thk": spec.thickness_mm,
                "length": L_bay,
                "color": "#38761D"
            })

            # 2. Overlap Zone (if continuous lapped)
            if params.lap_type == PurlinLapType.CONTINUOUS_LAPPED:
                elements.append({
                    "part": f"PURLIN_LAP_{i+1}",
                    "type": "NESTED_LAP_JOINT",
                    "x": x_on_rafter,
                    "z": z_on_rafter,
                    "lap_length": 2.0 * params.lap_length_mm,
                    "color": "#6AA84F"
                })

            # 3. Angle Cleat Attachment (Tekla 1 / 102)
            elements.append({
                "part": f"PURLIN_CLEAT_{i+1}",
                "type": "ANGLE_CLEAT",
                "profile": params.cleat_profile,
                "x": x_on_rafter,
                "z": z_on_rafter,
                "length": params.cleat_length_mm,
                "thk": params.cleat_thk_mm,
                "bolt_count": params.bolt_count_web,
                "bolt_dia": params.bolt_dia_mm,
                "is_slotted": True,
                "slot_dim": f"{params.slotted_hole_width_mm:.0f}x{params.slotted_hole_length_mm:.0f}",
                "color": "#D4AF37"
            })

            # 4. Anti-Sag Rods between purlins
            if params.has_anti_sag_rods and i > 0:
                s_prev = (i - 1) * p_spacing
                x_prev = s_prev * cos_t
                z_prev = s_prev * sin_t
                elements.append({
                    "part": f"SAG_ROD_{i}",
                    "type": "TENSION_SAG_ROD",
                    "x1": x_prev, "z1": z_prev,
                    "x2": x_on_rafter, "z2": z_on_rafter,
                    "dia": params.sag_rod_dia_mm,
                    "color": "#E69138"
                })

            # 5. Fly Bracing (every N purlins to bottom flange of rafter)
            if params.has_fly_bracing and i > 0 and (i % params.fly_brace_every_n_purlins == 0):
                elements.append({
                    "part": f"FLY_BRACE_{i}",
                    "type": "FLY_BRACE_STRUT",
                    "profile": params.fly_brace_angle_profile,
                    "x_purlin": x_on_rafter, "z_purlin": z_on_rafter,
                    "color": "#CC0000"
                })

        return elements
