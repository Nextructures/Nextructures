"""
core/subsea_riser_base_foundation_engine.py

Design and 3D parametric modeling engine for Subsea Riser Base (SRB)
Tie-In Foundation & Articulated Gooseneck Porch (Tekla Component S55).
Compliant with API 17D, DNV-ST-F101, ASME B31.8, ISO 13628-4, and DNV-RP-B401.
"""

import math
from dataclasses import dataclass
from enum import Enum
from typing import List, Dict, Any, Tuple, Optional


class SrbPorchType(str, Enum):
    ARTICULATED_GOOSENECK = "ARTICULATED_GOOSENECK"     # Swivel gooseneck receptacle with collet hub
    RIGID_SPOOL_RECEIVER = "RIGID_SPOOL_RECEIVER"       # Fixed termination receiver for rigid spool tie-ins
    VERTICAL_RETRIEVABLE = "VERTICAL_RETRIEVABLE"       # Retrievable flowline jumper connector porch


@dataclass
class SubseaRiserBaseFoundationParameters:
    """Design parameters for Subsea Riser Base (SRB) Foundation (Component S55)."""
    porch_type: SrbPorchType = SrbPorchType.ARTICULATED_GOOSENECK
    steel_grade: str = "S355ML (fy=355 MPa)"
    steel_yield_mpa: float = 355.0
    bolt_grade: str = "Grade 10.9 (fyb=900 MPa)"
    bolt_yield_mpa: float = 900.0

    # Mudmat Stiffened Base Frame Dimensions
    mudmat_length_mm: float = 8000.0                    # Mudmat longitudinal length (mm)
    mudmat_width_mm: float = 6000.0                     # Mudmat transverse width (mm)
    mudmat_height_mm: float = 1200.0                    # Structural girder depth (mm)
    base_plate_thk_mm: float = 25.0                     # Bottom mudmat plate thickness (mm)
    skirt_depth_mm: float = 600.0                       # Clay penetration skirt depth (mm)
    skirt_thk_mm: float = 16.0                          # Skirt blade thickness (mm)
    soil_undrained_shear_kpa: float = 35.0              # Undrained seabed clay shear strength su (kPa)

    # Catenary / Vertical Riser Clamp Details
    riser_od_mm: float = 406.4                          # 16-inch export/production riser OD (mm)
    riser_wt_mm: float = 28.6                           # Riser nominal wall thickness (mm)
    clamp_length_mm: float = 1600.0                     # Trunnion clamp shell length (mm)
    clamp_shell_thk_mm: float = 45.0                    # Clamp shell thickness (mm)
    clamp_bolt_count: int = 8                           # Number of heavy clamp preloaded studs
    clamp_bolt_dia_mm: float = 56.0                     # M56 stud bolt diameter (mm)
    clamp_bolt_preload_kn: float = 850.0                # Preload force per stud bolt (kN)
    clamp_friction_coeff: float = 0.35                  # Elastomeric / metal liner friction coeff

    # Articulated Gooseneck Porch & Flowline Hub
    porch_projection_mm: float = 1800.0                 # Cantilever reach of tie-in porch (mm)
    collet_hub_dia_mm: float = 650.0                    # API 17D standard collet connector hub dia (mm)
    cradle_isolation_thk_mm: float = 30.0               # Elastomeric acoustic/damping pad thickness (mm)

    # API 17D Standard 4-Post ROV Guide Frame
    guide_post_spacing_x_mm: float = 2500.0             # Guide post center spacing X (mm)
    guide_post_spacing_y_mm: float = 2500.0             # Guide post center spacing Y (mm)
    guide_post_height_mm: float = 2600.0                # Guide post height above mudmat (mm)
    guide_post_od_mm: float = 219.1                     # API standard 8.625-inch guide post OD (mm)
    guide_post_wt_mm: float = 14.2                      # Guide post wall thickness (mm)
    guide_cone_flare_angle_deg: float = 60.0            # Guide funnel entry angle (deg)
    guide_cone_top_dia_mm: float = 750.0                # Top entry funnel diameter (mm)

    # Diagonal Tubular Truss Bracing
    brace_od_mm: float = 273.0                          # Tubular brace pipe OD (mm)
    brace_wt_mm: float = 16.0                           # Brace pipe wall thickness (mm)

    # Cathodic Protection (DNV-RP-B401)
    anode_count: int = 16                               # Number of sacrificial anodes
    anode_mass_kg: float = 180.0                        # Single anode alloy mass (kg)
    design_life_years: float = 30.0                     # Operational design life (years)

    # Dynamic Riser Metocean Design Loads
    catenary_riser_tension_kn: float = 3500.0           # Factored peak riser catenary tension (kN)
    departure_angle_deg: float = 25.0                   # Departure inclination from vertical (deg)
    submerged_deadweight_kn: float = 4500.0             # Total submerged deadweight + ballast (kN)
    rov_impact_force_kn: float = 45.0                   # Accidental ROV docking impact force (kN) (API 17D)


@dataclass
class SubseaRiserBaseFoundationReport:
    """Calculated engineering checks and capacity ratios for Component S55."""
    vertical_uplift_kn: float
    uplift_stability_utilization: float

    horizontal_drag_kn: float
    sliding_capacity_kn: float
    sliding_utilization: float

    clamp_slip_capacity_kn: float
    clamp_grip_utilization: float

    brace_axial_load_kn: float
    brace_buckling_capacity_kn: float
    brace_buckling_utilization: float

    guide_post_impact_moment_knm: float
    guide_post_allowable_knm: float
    guide_post_impact_utilization: float

    required_anode_mass_kg: float
    installed_anode_mass_kg: float
    anode_utilization: float

    overall_utilization: float
    status: str
    governing_mode: str


class SubseaRiserBaseFoundationEngine:
    """Engineering calculation and 3D solid element generator for Subsea Riser Base Foundation (S55)."""

    def __init__(self, params: Optional[SubseaRiserBaseFoundationParameters] = None):
        self.params = params or SubseaRiserBaseFoundationParameters()

    def calculate(self, params: Optional[SubseaRiserBaseFoundationParameters] = None) -> SubseaRiserBaseFoundationReport:
        """Evaluates vertical stability, sliding, clamp slip, brace buckling, and guide post impact."""
        p = params or self.params

        rad_dep = math.radians(p.departure_angle_deg)
        v_uplift_kn = p.catenary_riser_tension_kn * math.cos(rad_dep)
        h_drag_kn = p.catenary_riser_tension_kn * math.sin(rad_dep)

        # 1. Vertical Stability vs Uplift (Submerged Deadweight Factor of Safety)
        # Required factor of safety = 1.25 under 100-yr extreme storm
        u_uplift = (v_uplift_kn * 1.25) / max(1.0, p.submerged_deadweight_kn)

        # 2. Seabed Mudmat Undrained Sliding Resistance (API RP 2GEO)
        base_area_m2 = (p.mudmat_length_mm / 1000.0) * (p.mudmat_width_mm / 1000.0)
        skirt_peri_m = 2.0 * ((p.mudmat_length_mm + p.mudmat_width_mm) / 1000.0)
        h_skirt_kn = skirt_peri_m * (p.skirt_depth_mm / 1000.0) * p.soil_undrained_shear_kpa * 2.0
        h_base_kn = base_area_m2 * p.soil_undrained_shear_kpa
        h_sliding_cap_kn = (h_base_kn + h_skirt_kn) / 1.15
        u_sliding = h_drag_kn / max(1.0, h_sliding_cap_kn)

        # 3. Riser Anchor Clamp Friction Anti-Slip Grip (API 17D / DNV-ST-F101)
        # Normal bolt clamping force with friction contact
        total_normal_kn = p.clamp_bolt_count * p.clamp_bolt_preload_kn * 2.0
        clamp_slip_cap_kn = (p.clamp_friction_coeff * total_normal_kn) / 1.10
        u_clamp_grip = p.catenary_riser_tension_kn / max(1.0, clamp_slip_cap_kn)

        # 4. Diagonal Tubular Brace Column Buckling (EN 1993-1-1 / API RP 2A)
        # Axial reaction load transferred into diagonal brace
        brace_load_kn = p.catenary_riser_tension_kn * 0.65
        d_b = p.brace_od_mm
        t_b = p.brace_wt_mm
        area_b_mm2 = math.pi * (d_b - t_b) * t_b
        # Radius of gyration for tubular
        i_gyr = math.sqrt((d_b**2 + (d_b - 2.0 * t_b)**2) / 16.0)
        eff_length_mm = 3200.0
        slenderness = eff_length_mm / max(1.0, i_gyr)
        # Column buckling reduction factor chi
        lambda_rel = (slenderness / math.pi) * math.sqrt(p.steel_yield_mpa / 210000.0)
        chi = 1.0 / max(1.0, (1.0 + 0.34 * (lambda_rel - 0.2) + lambda_rel**2))
        brace_buckling_cap_kn = (chi * area_b_mm2 * p.steel_yield_mpa / 1.10) / 1000.0
        u_brace = brace_load_kn / max(1.0, brace_buckling_cap_kn)

        # 5. API 17D Guide Post Accidental ROV Impact Bending
        impact_arm_m = max(1.0, (p.guide_post_height_mm - 400.0) / 1000.0)
        m_impact_knm = p.rov_impact_force_kn * impact_arm_m
        d_p = p.guide_post_od_mm
        t_p = p.guide_post_wt_mm
        d_in = max(10.0, d_p - 2.0 * t_p)
        w_el_mm3 = (math.pi / 32.0) * ((d_p**4 - d_in**4) / d_p)
        m_allowable_knm = (w_el_mm3 * p.steel_yield_mpa / 1.10) / 1.0e6
        u_post = m_impact_knm / max(0.1, m_allowable_knm)

        # 6. Cathodic Protection Sacrificial Anode Mass (DNV-RP-B401)
        wetted_area_m2 = (base_area_m2 * 2.0) + (skirt_peri_m * 1.5) + 30.0
        design_current_a = wetted_area_m2 * 0.075  # 75 mA/m2
        anode_cap_ah_kg = 2000.0
        req_anode_kg = (design_current_a * p.design_life_years * 8760.0) / (anode_cap_ah_kg * 0.85)
        inst_anode_kg = p.anode_count * p.anode_mass_kg
        u_anode = req_anode_kg / max(1.0, inst_anode_kg)

        utils = {
            "Submerged Deadweight Uplift Stability": u_uplift,
            "Seabed Mudmat Sliding Resistance": u_sliding,
            "Riser Clamp Anti-Slip Friction": u_clamp_grip,
            "Diagonal Brace Column Buckling": u_brace,
            "API Guide Post Accidental Impact": u_post,
            "Cathodic Sacrificial Anode Mass": u_anode,
        }
        gov_mode = max(utils, key=utils.get)
        ov_util = utils[gov_mode]
        status = "PASS" if ov_util <= 1.00 else "FAIL"

        return SubseaRiserBaseFoundationReport(
            vertical_uplift_kn=v_uplift_kn,
            uplift_stability_utilization=u_uplift,
            horizontal_drag_kn=h_drag_kn,
            sliding_capacity_kn=h_sliding_cap_kn,
            sliding_utilization=u_sliding,
            clamp_slip_capacity_kn=clamp_slip_cap_kn,
            clamp_grip_utilization=u_clamp_grip,
            brace_axial_load_kn=brace_load_kn,
            brace_buckling_capacity_kn=brace_buckling_cap_kn,
            brace_buckling_utilization=u_brace,
            guide_post_impact_moment_knm=m_impact_knm,
            guide_post_allowable_knm=m_allowable_knm,
            guide_post_impact_utilization=u_post,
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
        params: Optional[SubseaRiserBaseFoundationParameters] = None
    ) -> List[Dict[str, Any]]:
        """Generates 3D CAD parametric geometry elements for the SRB foundation (Component S55)."""
        if isinstance(origin, SubseaRiserBaseFoundationParameters):
            params = origin
            origin = (0.0, 0.0, 0.0)
        p = params or self.params
        ox, oy, oz = origin
        elements: List[Dict[str, Any]] = []

        half_l = p.mudmat_length_mm * 0.5
        half_w = p.mudmat_width_mm * 0.5

        # 1. Mudmat Base Plate and Primary Girder Frame
        elements.append({
            "name": "Mudmat Base Plate & Girder Frame",
            "type": "MUDMAT_BASE_PLATE_AND_GIRDER_FRAME",
            "origin": [ox - half_l, oy - half_w, oz],
            "dimensions": [p.mudmat_length_mm, p.mudmat_width_mm, p.mudmat_height_mm],
            "base_thickness": p.base_plate_thk_mm,
            "material": p.steel_grade,
            "color": "#1e293b",  # Pitch Slate Base
            "description": f"Stiffened mudmat base foundation {p.mudmat_length_mm:.0f}x{p.mudmat_width_mm:.0f}x{p.mudmat_height_mm:.0f}mm",
        })

        # 2. Perimeter Clay Shear Skirts
        elements.append({
            "name": "Perimeter Clay Shear Skirts",
            "type": "PERIMETER_CLAY_SHEAR_SKIRTS",
            "origin": [ox - half_l, oy - half_w, oz - p.skirt_depth_mm],
            "dimensions": [p.mudmat_length_mm, p.mudmat_width_mm, p.skirt_depth_mm],
            "thickness": p.skirt_thk_mm,
            "material": "S355ML Penetration Skirt",
            "color": "#0f172a",  # Deep Charcoal Skirt
            "description": f"Seabed clay penetration skirts d={p.skirt_depth_mm:.0f}mm t={p.skirt_thk_mm:.0f}mm",
        })

        # 3. Riser Anchor Clamp Trunnion Collar
        elements.append({
            "name": "Riser Anchor Clamp Trunnion Collar",
            "type": "RISER_ANCHOR_CLAMP_TRUNNION_COLLAR",
            "origin": [ox, oy, oz + p.mudmat_height_mm],
            "diameter": p.riser_od_mm,
            "length": p.clamp_length_mm,
            "shell_thickness": p.clamp_shell_thk_mm,
            "bolt_count": p.clamp_bolt_count,
            "bolt_dia": p.clamp_bolt_dia_mm,
            "material": "Forged Trunnion Collar",
            "color": "#0284c7",  # Structural Ocean Blue
            "description": f"Heavy split trunnion clamp OD={p.riser_od_mm:.0f}mm with {p.clamp_bolt_count}x M{p.clamp_bolt_dia_mm:.0f} studs",
        })

        # 4. Tie-In Spool Gooseneck Porch
        elements.append({
            "name": "Tie-In Spool Gooseneck Porch",
            "type": "TIE_IN_SPOOL_GOOSENECK_PORCH",
            "origin": [ox + half_l, oy, oz + p.mudmat_height_mm * 0.5],
            "projection": p.porch_projection_mm,
            "hub_diameter": p.collet_hub_dia_mm,
            "material": p.steel_grade,
            "color": "#f59e0b",  # Amber Porch
            "description": f"Cantilever tie-in porch L={p.porch_projection_mm:.0f}mm with API 17D Collet Hub dia={p.collet_hub_dia_mm:.0f}mm",
        })

        # 5. API 17D Four-Post ROV Guide Frame
        elements.append({
            "name": "API 17D 4-Post Guide Frame",
            "type": "API_17D_FOUR_POST_ROV_GUIDE_FRAME",
            "origin": [ox, oy, oz + p.mudmat_height_mm],
            "spacing_x": p.guide_post_spacing_x_mm,
            "spacing_y": p.guide_post_spacing_y_mm,
            "post_height": p.guide_post_height_mm,
            "post_od": p.guide_post_od_mm,
            "material": "API 17D Guide Posts",
            "color": "#16a34a",  # Guide Frame Green
            "description": f"Standard API 17D 4-post ROV guide array {p.guide_post_spacing_x_mm:.0f}x{p.guide_post_spacing_y_mm:.0f}mm",
        })

        # 6. Guide Entry Cones Group
        elements.append({
            "name": "Guide Entry Cones Group",
            "type": "GUIDE_ENTRY_CONES_GROUP",
            "origin": [ox, oy, oz + p.mudmat_height_mm + p.guide_post_height_mm],
            "top_diameter": p.guide_cone_top_dia_mm,
            "flare_angle": p.guide_cone_flare_angle_deg,
            "material": p.steel_grade,
            "color": "#eab308",  # ROV Yellow Cones
            "description": f"4x Flared guide funnels top dia={p.guide_cone_top_dia_mm:.0f}mm",
        })

        # 7. Diagonal Tubular Brace Truss
        elements.append({
            "name": "Diagonal Tubular Brace Truss",
            "type": "DIAGONAL_TUBULAR_BRACE_TRUSS",
            "origin": [ox, oy, oz + p.mudmat_height_mm],
            "pipe_od": p.brace_od_mm,
            "pipe_wt": p.brace_wt_mm,
            "material": p.steel_grade,
            "color": "#0369a1",  # Deep Sky Blue Braces
            "description": f"Tubular outrigger bracing CHS {p.brace_od_mm:.0f}x{p.brace_wt_mm:.0f} reacting catenary loads",
        })

        # 8. Piping Swivel Cradle & Isolation Pad
        elements.append({
            "name": "Piping Swivel Cradle & Damping Pad",
            "type": "PIPING_SWIVEL_CRADLE_AND_ISOLATION_PAD",
            "origin": [ox + 600.0, oy, oz + p.mudmat_height_mm],
            "isolation_thickness": p.cradle_isolation_thk_mm,
            "material": "Elastomeric Damping Neoprene",
            "color": "#475569",  # Charcoal Pad
            "description": f"Acoustic/vibration isolation swivel support pad t={p.cradle_isolation_thk_mm:.0f}mm",
        })

        # 9. Seabed Mud Drain Vent Valves
        elements.append({
            "name": "Seabed Mud Drain Vent Valves",
            "type": "SEABED_MUD_DRAIN_VENT_VALVES",
            "origin": [ox - half_l * 0.6, oy, oz + p.mudmat_height_mm],
            "valve_count": 4,
            "material": "Marine Vent Valves",
            "color": "#dc2626",  # Red Vent Valves
            "description": "4x Suction penetration water/mud relief venting check valves",
        })

        # 10. Cathodic Sacrificial Anode Array
        elements.append({
            "name": "Cathodic Sacrificial Anode Array",
            "type": "CATHODIC_SACRIFICIAL_ANODE_ARRAY",
            "origin": [ox, oy, oz],
            "anode_count": p.anode_count,
            "single_mass_kg": p.anode_mass_kg,
            "material": "Al-Zn-In Sacrificial Anodes",
            "color": "#cbd5e1",  # Zinc Silver
            "description": f"{p.anode_count}x DNV-RP-B401 stand-off anodes ({p.anode_count * p.anode_mass_kg:.0f}kg total)",
        })

        return elements
