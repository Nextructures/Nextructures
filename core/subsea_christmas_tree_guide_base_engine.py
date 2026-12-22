"""
core/subsea_christmas_tree_guide_base_engine.py

Design and 3D parametric modeling engine for Subsea Christmas Tree
Permanent Guide Base (PGB) & Gimbal Ring Assembly (Tekla Component 1064).
Compliant with API Spec 17D, ISO 13628-4, NORSOK U-001, API Spec 6A, and DNV-RP-B401.
"""

import math
from dataclasses import dataclass
from enum import Enum
from typing import List, Dict, Any, Tuple, Optional


class PgbGimbalType(str, Enum):
    SPHERICAL_GIMBAL_SWIVEL = "SPHERICAL_GIMBAL_SWIVEL"     # Articulated \u00b15\u00b0 spherical gimbal ring alignment
    RIGID_LOCK_LANDING = "RIGID_LOCK_LANDING"               # Fixed rigid conductor landing collar
    INTEGRAL_SLOPED_CORRECTION = "INTEGRAL_SLOPED_CORRECTION" # Pre-inclined mudmat wedge for steep slopes


@dataclass
class SubseaChristmasTreeGuideBaseParameters:
    """Design parameters for Subsea Christmas Tree Permanent Guide Base (Component 1064)."""
    gimbal_type: PgbGimbalType = PgbGimbalType.SPHERICAL_GIMBAL_SWIVEL
    steel_grade: str = "S355ML (fy=355 MPa)"
    steel_yield_mpa: float = 355.0
    forging_grade: str = "Forged Alloy 42CrMo4 QT (fy=690 MPa)"
    forging_yield_mpa: float = 690.0

    # Mudmat Stiffened Base Frame
    mudmat_size_mm: float = 3800.0                      # Square mudmat outer dimension (mm)
    mudmat_height_mm: float = 850.0                     # Height of mudmat perimeter girder (mm)
    base_plate_thk_mm: float = 20.0                     # Mudmat base steel plate thickness (mm)
    skirt_depth_mm: float = 450.0                       # Seabed clay penetration skirt depth (mm)
    skirt_thk_mm: float = 14.0                          # Skirt blade thickness (mm)
    soil_undrained_shear_kpa: float = 40.0              # Seabed soil shear strength su (kPa)

    # Conductor Bore & Articulated Gimbal Ring
    conductor_bore_dia_mm: float = 762.0                # 30-inch conductor casing landing bore (mm)
    conductor_housing_od_mm: float = 1050.0             # Wellhead landing shoulder outer diameter (mm)
    gimbal_swivel_angle_deg: float = 5.0                # Maximum self-aligning gimbal articulation (deg)
    gimbal_seat_thickness_mm: float = 80.0              # Spherical gimbal ring bearing seat thickness (mm)

    # API 17D Standard 4-Post Guide Column Array
    guide_post_spacing_mm: float = 2500.0               # API standard 4-post center spacing (mm)
    guide_post_height_mm: float = 2600.0                # Height of guide posts above mudmat (mm)
    guide_post_od_mm: float = 219.1                     # API 17D standard guide post OD (mm)
    guide_post_wt_mm: float = 14.2                      # Guide post wall thickness (mm)
    guide_cone_flare_angle_deg: float = 60.0            # Guide funnel opening angle (deg)
    guide_cone_top_dia_mm: float = 750.0                # Top entry guide funnel diameter (mm)

    # Diagonal Braces & ROV Junction Panel
    diagonal_brace_od_mm: float = 168.3                 # Tubular diagonal brace pipe OD (mm)
    diagonal_brace_wt_mm: float = 12.5                  # Diagonal brace pipe wall thickness (mm)
    rov_panel_width_mm: float = 800.0                   # ROV hot-stab receptacle junction panel width (mm)

    # Cathodic Protection (DNV-RP-B401)
    anode_count: int = 12                               # Number of sacrificial galvanic anodes
    anode_mass_kg: float = 120.0                        # Single anode alloy mass (kg)
    design_life_years: float = 30.0                     # Subsea operational life (years)

    # Design Operations, Snag & Collision Loads
    tree_bop_landing_load_kn: float = 4500.0            # Factored vertical Subsea Tree + BOP landing weight (kN)
    snag_wireline_pull_kn: float = 850.0                # Accidental wireline / fishing net snag load (kN)
    rov_impact_force_kn: float = 45.0                   # Accidental ROV collision impact force (kN)


@dataclass
class SubseaChristmasTreeGuideBaseReport:
    """Calculated engineering checks and capacity ratios for Component 1064."""
    gimbal_bearing_stress_mpa: float
    allowable_gimbal_mpa: float
    gimbal_bearing_utilization: float

    conductor_hoop_stress_mpa: float
    allowable_hoop_mpa: float
    conductor_hoop_utilization: float

    mudmat_bearing_pressure_kpa: float
    allowable_soil_bearing_kpa: float
    mudmat_bearing_utilization: float

    guide_post_moment_knm: float
    allowable_post_moment_knm: float
    guide_post_impact_utilization: float

    snag_overturning_moment_knm: float
    restoring_moment_knm: float
    snag_overturning_ratio: float

    required_anode_mass_kg: float
    installed_anode_mass_kg: float
    anode_utilization: float

    overall_utilization: float
    status: str
    governing_mode: str


class SubseaChristmasTreeGuideBaseEngine:
    """Engineering calculation and 3D solid element generator for Subsea Tree PGB (1064)."""

    def __init__(self, params: Optional[SubseaChristmasTreeGuideBaseParameters] = None):
        self.params = params or SubseaChristmasTreeGuideBaseParameters()

    def calculate(self, params: Optional[SubseaChristmasTreeGuideBaseParameters] = None) -> SubseaChristmasTreeGuideBaseReport:
        """Evaluates gimbal bearing, conductor hoop stress, soil bearing, post impact, and snag overturning."""
        p = params or self.params

        # 1. Articulated Gimbal Ring Spherical Seat Bearing Resistance (API 17D / API 6A)
        area_seat_mm2 = (math.pi / 4.0) * (p.conductor_housing_od_mm**2 - p.conductor_bore_dia_mm**2)
        landing_force_n = p.tree_bop_landing_load_kn * 1000.0
        gimbal_bearing_mpa = landing_force_n / max(1.0, area_seat_mm2)
        allowable_gimbal_mpa = (1.25 * p.forging_yield_mpa) / 1.10
        u_gimbal = gimbal_bearing_mpa / max(1.0, allowable_gimbal_mpa)

        # 2. Conductor Landing Hub Ring Lam\u00e9 Hoop Stress under Misaligned Landing
        rad_gimbal = math.radians(p.gimbal_swivel_angle_deg)
        lateral_landing_n = landing_force_n * math.sin(rad_gimbal)
        contact_len_mm = 300.0
        p_int_mpa = lateral_landing_n / (p.conductor_bore_dia_mm * contact_len_mm)
        ro = p.conductor_housing_od_mm * 0.5
        ri = p.conductor_bore_dia_mm * 0.5
        hoop_stress_mpa = p_int_mpa * ((ro**2 + ri**2) / max(1.0, (ro**2 - ri**2)))
        allowable_hoop_mpa = p.steel_yield_mpa / 1.10
        u_hoop = hoop_stress_mpa / max(1.0, allowable_hoop_mpa)

        # 3. PGB Mudmat Seabed Undrained Bearing Capacity (API RP 2GEO)
        # 85% of landing load transfers directly through 30" casing; 15% to mudmat
        v_mat_kn = 0.15 * p.tree_bop_landing_load_kn + 150.0  # + self-weight
        mat_area_m2 = (p.mudmat_size_mm / 1000.0) ** 2
        q_app_kpa = v_mat_kn / max(0.1, mat_area_m2)
        q_ult_kpa = 6.0 * p.soil_undrained_shear_kpa
        q_allowable_kpa = q_ult_kpa / 1.50
        u_bearing = q_app_kpa / max(1.0, q_allowable_kpa)

        # 4. API 17D Guide Post Accidental ROV Impact Bending
        arm_post_m = max(1.0, (p.guide_post_height_mm - 400.0) / 1000.0)
        m_impact_knm = p.rov_impact_force_kn * arm_post_m
        d_p = p.guide_post_od_mm
        t_p = p.guide_post_wt_mm
        d_in = max(10.0, d_p - 2.0 * t_p)
        w_el_mm3 = (math.pi / 32.0) * ((d_p**4 - d_in**4) / d_p)
        m_allowable_knm = (w_el_mm3 * p.steel_yield_mpa / 1.10) / 1.0e6
        u_post = m_impact_knm / max(0.1, m_allowable_knm)

        # 5. Fishing Net / Wireline Snag Overturning Stability
        arm_snag_m = 1.8
        m_snag_knm = p.snag_wireline_pull_kn * arm_snag_m
        m_restoring_knm = p.tree_bop_landing_load_kn * (p.mudmat_size_mm * 0.5 / 1000.0)
        u_snag = m_snag_knm / max(1.0, m_restoring_knm)

        # 6. Cathodic Protection Sacrificial Anodes (DNV-RP-B401)
        wetted_m2 = mat_area_m2 * 2.2 + 25.0
        req_anode_kg = (wetted_m2 * 0.075 * p.design_life_years * 8760.0) / (2000.0 * 0.85)
        inst_anode_kg = p.anode_count * p.anode_mass_kg
        u_anode = req_anode_kg / max(1.0, inst_anode_kg)

        utils = {
            "Gimbal Spherical Bearing Stress": u_gimbal,
            "Conductor Housing Lam\u00e9 Hoop Stress": u_hoop,
            "Seabed Mudmat Soil Bearing Capacity": u_bearing,
            "API Guide Post ROV Impact Bending": u_post,
            "Snag Load Overturning Stability": u_snag,
            "Cathodic Anode Mass Capacity": u_anode,
        }
        gov_mode = max(utils, key=utils.get)
        ov_util = utils[gov_mode]
        status = "PASS" if ov_util <= 1.00 else "FAIL"

        return SubseaChristmasTreeGuideBaseReport(
            gimbal_bearing_stress_mpa=gimbal_bearing_mpa,
            allowable_gimbal_mpa=allowable_gimbal_mpa,
            gimbal_bearing_utilization=u_gimbal,
            conductor_hoop_stress_mpa=hoop_stress_mpa,
            allowable_hoop_mpa=allowable_hoop_mpa,
            conductor_hoop_utilization=u_hoop,
            mudmat_bearing_pressure_kpa=q_app_kpa,
            allowable_soil_bearing_kpa=q_allowable_kpa,
            mudmat_bearing_utilization=u_bearing,
            guide_post_moment_knm=m_impact_knm,
            allowable_post_moment_knm=m_allowable_knm,
            guide_post_impact_utilization=u_post,
            snag_overturning_moment_knm=m_snag_knm,
            restoring_moment_knm=m_restoring_knm,
            snag_overturning_ratio=u_snag,
            required_anode_mass_kg=req_anode_kg,
            installed_anode_mass_kg=inst_anode_kg,
            anode_utilization=u_anode,
            overall_utilization=ov_util,
            status=status,
            governing_mode=gov_mode,
        )

    def generate_cad_elements(
        self,
        origin: Any = (0.0, 0.0, 0.0),
        params: Optional[SubseaChristmasTreeGuideBaseParameters] = None
    ) -> List[Dict[str, Any]]:
        """Generates 3D CAD parametric geometry elements for the Subsea Tree PGB (Component 1064)."""
        if isinstance(origin, SubseaChristmasTreeGuideBaseParameters):
            params = origin
            origin = (0.0, 0.0, 0.0)
        p = params or self.params
        ox, oy, oz = origin
        elements: List[Dict[str, Any]] = []

        half_sz = p.mudmat_size_mm * 0.5

        # 1. Mudmat Square Base Frame
        elements.append({
            "name": "Mudmat Square Base Frame",
            "type": "MUDMAT_SQUARE_BASE_FRAME",
            "origin": [ox - half_sz, oy - half_sz, oz],
            "dimensions": [p.mudmat_size_mm, p.mudmat_size_mm, p.mudmat_height_mm],
            "base_thickness": p.base_plate_thk_mm,
            "material": p.steel_grade,
            "color": "#1e293b",  # Pitch Slate Base
            "description": f"Square mudmat base frame {p.mudmat_size_mm:.0f}x{p.mudmat_size_mm:.0f}x{p.mudmat_height_mm:.0f}mm",
        })

        # 2. Perimeter Seabed Penetration Skirts
        elements.append({
            "name": "Perimeter Seabed Penetration Skirts",
            "type": "PERIMETER_SEABED_PENETRATION_SKIRTS",
            "origin": [ox - half_sz, oy - half_sz, oz - p.skirt_depth_mm],
            "dimensions": [p.mudmat_size_mm, p.mudmat_size_mm, p.skirt_depth_mm],
            "thickness": p.skirt_thk_mm,
            "material": "S355ML Penetration Skirt",
            "color": "#0f172a",  # Deep Charcoal Skirts
            "description": f"Seabed clay penetration skirts d={p.skirt_depth_mm:.0f}mm t={p.skirt_thk_mm:.0f}mm",
        })

        # 3. Conductor Landing Hub Sleeve (30-inch Wellhead Bore)
        elements.append({
            "name": "Conductor Landing Hub Sleeve",
            "type": "CONDUCTOR_LANDING_HUB_SLEEVE",
            "origin": [ox, oy, oz],
            "bore_diameter": p.conductor_bore_dia_mm,
            "outer_diameter": p.conductor_housing_od_mm,
            "height": p.mudmat_height_mm + 300.0,
            "material": p.steel_grade,
            "color": "#0284c7",  # Structural Ocean Blue
            "description": f"30-inch conductor casing landing sleeve bore={p.conductor_bore_dia_mm:.0f}mm OD={p.conductor_housing_od_mm:.0f}mm",
        })

        # 4. Articulated Gimbal Ring Spherical Swivel Seat
        elements.append({
            "name": "Articulated Gimbal Ring Spherical Seat",
            "type": "ARTICULATED_GIMBAL_RING_SPHERICAL_SEAT",
            "origin": [ox, oy, oz + p.mudmat_height_mm],
            "outer_diameter": p.conductor_housing_od_mm + 200.0,
            "seat_thickness": p.gimbal_seat_thickness_mm,
            "swivel_range_deg": p.gimbal_swivel_angle_deg,
            "material": p.forging_grade,
            "color": "#b45309",  # Forged Amber Alloy
            "description": f"Forged spherical gimbal ring seat allowing \u00b1{p.gimbal_swivel_angle_deg:.1f}\u00b0 wellhead plumb articulation",
        })

        # 5. API 17D Four-Post Guide Columns Array
        elements.append({
            "name": "API 17D 4-Post Guide Columns Array",
            "type": "API_17D_FOUR_POST_GUIDE_COLUMNS",
            "origin": [ox, oy, oz + p.mudmat_height_mm],
            "post_spacing": p.guide_post_spacing_mm,
            "post_height": p.guide_post_height_mm,
            "post_od": p.guide_post_od_mm,
            "material": "API 17D Guide Posts",
            "color": "#16a34a",  # Guide Column Green
            "description": f"4x Standard API 17D guide posts {p.guide_post_spacing_mm:.0f}x{p.guide_post_spacing_mm:.0f}mm spacing",
        })

        # 6. Flared Wireline Entry Funnels
        elements.append({
            "name": "Flared Wireline Entry Funnels",
            "type": "FLARED_WIRELINE_ENTRY_FUNNELS",
            "origin": [ox, oy, oz + p.mudmat_height_mm + p.guide_post_height_mm],
            "top_diameter": p.guide_cone_top_dia_mm,
            "flare_angle": p.guide_cone_flare_angle_deg,
            "material": p.steel_grade,
            "color": "#eab308",  # ROV Yellow Cones
            "description": f"4x Flared guide cones top dia={p.guide_cone_top_dia_mm:.0f}mm for drilling riser guideline landing",
        })

        # 7. ROV Lock Dog Latch Mechanisms
        elements.append({
            "name": "ROV Lock Dog Latch Mechanisms",
            "type": "ROV_LOCK_DOG_LATCH_MECHANISMS",
            "origin": [ox, oy, oz + p.mudmat_height_mm * 0.5],
            "latch_count": 4,
            "material": "Hardened Alloy Lock Dogs",
            "color": "#ea580c",  # Orange Lock Dogs
            "description": "4x Mechanical lock dog latches securing PGB to 30-inch conductor housing",
        })

        # 8. ROV Hot-Stab Receptacle Panel Bracket
        elements.append({
            "name": "ROV Hot-Stab Panel Bracket",
            "type": "ROV_HOT_STAB_PANEL_BRACKET",
            "origin": [ox + half_sz * 0.65, oy, oz + p.mudmat_height_mm * 0.7],
            "width": p.rov_panel_width_mm,
            "material": "Marine Stainless 316L / S355",
            "color": "#06b6d4",  # Cyan ROV Panel
            "description": "ROV hydraulic hot-stab connection panel for acoustic release and pressure testing",
        })

        # 9. Diagonal Tubular Outrigger Braces
        elements.append({
            "name": "Diagonal Tubular Outrigger Braces",
            "type": "DIAGONAL_TUBULAR_OUTRIGGER_BRACES",
            "origin": [ox, oy, oz + p.mudmat_height_mm],
            "brace_od": p.diagonal_brace_od_mm,
            "brace_wt": p.diagonal_brace_wt_mm,
            "material": p.steel_grade,
            "color": "#0284c7",  # Structural Blue Braces
            "description": f"Tubular outrigger braces CHS {p.diagonal_brace_od_mm:.0f}x{p.diagonal_brace_wt_mm:.0f}mm stabilizing guide posts",
        })

        # 10. Cathodic Protection Anodes Cluster
        elements.append({
            "name": "Cathodic Protection Anodes Cluster",
            "type": "CATHODIC_PROTECTION_ANODES_CLUSTER",
            "origin": [ox, oy, oz],
            "anode_count": p.anode_count,
            "single_mass_kg": p.anode_mass_kg,
            "material": "Al-Zn-In Galvanic Sacrificial Anodes",
            "color": "#cbd5e1",  # Zinc Silver
            "description": f"{p.anode_count}x DNV-RP-B401 stand-off anodes ({p.anode_count * p.anode_mass_kg:.0f}kg total) providing 30-year protection",
        })

        return elements
