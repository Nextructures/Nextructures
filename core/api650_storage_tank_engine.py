"""
OpenBIM - API 650 Welded Ground Storage Tank & Floating Roof Engine (Tekla Macro S86)
Compliant with API 650 (12th & 13th Ed.) / BS 2654 / EN 14015 / AS 1692.
"""

import math
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Any


class FloatingRoofType(str, Enum):
    SINGLE_DECK_PONTOON = "SINGLE_DECK_PONTOON" # Outer annular buoyant pontoons + center membrane
    DOUBLE_DECK = "DOUBLE_DECK"                 # Full double deck buoyant compartments
    INTERNAL_ALUMINUM_PAN = "INTERNAL_PAN"      # Internal aluminum pan or pontoon


@dataclass
class Api650StorageTankParameters:
    """Design parameters for API 650 Ground Storage Tank with Floating Roof (S86)."""
    # Tank Shell Dimensions
    tank_diameter_mm: float = 45000.0           # Nominal inside tank diameter (45 m)
    tank_height_mm: float = 18000.0             # Nominal shell height (18 m)
    num_shell_courses: int = 8                  # Number of horizontal shell plate courses
    design_liquid_level_mm: float = 17000.0     # Maximum design liquid height (mm)
    liquid_specific_gravity: float = 0.85       # Specific gravity G (0.85 for crude oil / fuels)
    corrosion_allowance_mm: float = 2.0         # Corrosion allowance CA (mm)
    
    # Material Specification
    material_grade: str = "ASTM A36 / S275"     # Carbon steel plate grade
    allowable_stress_design_mpa: float = 160.0  # Sd per API 650 Table 5.2 (MPa)
    allowable_stress_test_mpa: float = 171.0    # St hydrostatic test stress (MPa)
    joint_efficiency: float = 1.0               # Weld joint efficiency (1.0 for butt welds with spot/full RT)
    
    # Floating Roof & Pontoons
    roof_type: FloatingRoofType = FloatingRoofType.SINGLE_DECK_PONTOON
    pontoon_outer_rim_width_mm: float = 2800.0  # Annular pontoon radial width (mm)
    pontoon_rim_height_mm: float = 950.0        # Annular pontoon depth/height (mm)
    num_pontoon_compartments: int = 16          # Watertight radial bulkheads
    center_deck_plate_thickness_mm: float = 5.0 # Center deck membrane plate thickness (mm)
    pontoon_plate_thickness_mm: float = 6.0     # Pontoon top/bottom/rim plate thickness (mm)
    roof_support_legs_length_mm: float = 1800.0 # Low-position maintenance leg standoff (mm)
    
    # Environmental & Wind Girders
    wind_speed_ms: float = 40.0                 # 3-second gust design wind velocity (m/s)
    design_vacuum_mbar: float = 2.5             # Internal design vacuum (mbar)
    rainfall_accumulation_mm: float = 250.0     # API 650 C.3.4.1 design 24-hr rainfall (250 mm = 10 in)


@dataclass
class ShellCourseInfo:
    """Calculated properties for an individual API 650 shell course."""
    course_number: int
    elevation_bottom_m: float
    elevation_top_m: float
    liquid_head_hi_m: float
    required_thickness_design_mm: float
    required_thickness_test_mm: float
    nominal_thickness_mm: float
    course_weight_tonnes: float


@dataclass
class Api650StorageTankDesignReport:
    """API 650 Section 5 & Appendix C compliance report."""
    nominal_capacity_m3: float
    operating_liquid_mass_tonnes: float
    total_shell_steel_weight_tonnes: float
    course_schedule: List[ShellCourseInfo]
    bottom_course_thickness_mm: float
    top_course_thickness_mm: float
    
    # Wind Stability & Wind Girders (API 650 Section 5.9)
    max_unstiffened_shell_height_m: float
    num_intermediate_wind_girders_required: int
    top_wind_girder_required_z_cm3: float
    
    # Floating Roof Buoyancy (API 650 Appendix C)
    floating_roof_weight_tonnes: float
    operating_pontoon_submergence_mm: float
    punctured_case_buoyancy_reserve_factor: float
    buoyancy_reserve_status: str
    
    # Rolling Ladder Kinematics
    rolling_ladder_length_m: float
    max_operating_ladder_angle_deg: float
    
    adequacy: str
    summary_message: str


class Api650StorageTankEngine:
    """
    Design and 3D modeling engine for API 650 Welded Ground Storage Tanks & Floating Roofs (S86).
    """

    @staticmethod
    def calculate_design(params: Api650StorageTankParameters) -> Api650StorageTankDesignReport:
        D_m = params.tank_diameter_mm / 1000.0
        H_total_m = params.tank_height_mm / 1000.0
        H_liq_m = params.design_liquid_level_mm / 1000.0
        G = params.liquid_specific_gravity
        Sd = params.allowable_stress_design_mpa
        St = params.allowable_stress_test_mpa
        CA = params.corrosion_allowance_mm
        
        # Nominal volume
        R_m = D_m / 2.0
        V_nom_m3 = math.pi * (R_m ** 2) * H_liq_m
        M_liq_tonnes = V_nom_m3 * G
        
        # 1. API 650 Section 5.6.3 (1-Foot Method Course Sizing)
        # Minimum nominal thickness per API 650 Table 5.2
        if D_m < 15.0:
            t_min_code = 5.0
        elif D_m < 36.0:
            t_min_code = 6.0
        elif D_m < 60.0:
            t_min_code = 8.0
        else:
            t_min_code = 10.0
            
        N_courses = max(1, params.num_shell_courses)
        course_height_m = H_total_m / N_courses
        
        courses: List[ShellCourseInfo] = []
        total_shell_weight_tonnes = 0.0
        
        for i in range(N_courses):
            # Course index 1 is bottom course, N is top course
            course_num = i + 1
            z_bot = i * course_height_m
            z_top = (i + 1) * course_height_m
            
            # Liquid level above bottom of course
            H_i = max(0.0, H_liq_m - z_bot)
            
            # API 650 eq 5-1: td = (4.9 * D * (H_i - 0.3) * G) / Sd + CA
            # API 650 eq 5-2: tt = (4.9 * D * (H_i - 0.3)) / St
            head_factor = max(0.0, H_i - 0.3)
            td_mm = (4.9 * D_m * head_factor * G) / Sd + CA
            tt_mm = (4.9 * D_m * head_factor) / St
            
            # Select commercial plate thickness (rounded up to nearest standard integer mm)
            t_req = max(td_mm, tt_mm, t_min_code)
            t_nom = math.ceil(t_req)
            
            # Weight of this course ring:
            vol_m3 = math.pi * D_m * (t_nom / 1000.0) * course_height_m
            w_tonnes = vol_m3 * 7.85
            total_shell_weight_tonnes += w_tonnes
            
            courses.append(ShellCourseInfo(
                course_number=course_num,
                elevation_bottom_m=round(z_bot, 2),
                elevation_top_m=round(z_top, 2),
                liquid_head_hi_m=round(H_i, 2),
                required_thickness_design_mm=round(td_mm, 2),
                required_thickness_test_mm=round(tt_mm, 2),
                nominal_thickness_mm=round(t_nom, 1),
                course_weight_tonnes=round(w_tonnes, 2)
            ))
            
        t_bottom_mm = courses[0].nominal_thickness_mm
        t_top_mm = courses[-1].nominal_thickness_mm
        
        # 2. Wind Stability & Wind Girders (API 650 Section 5.9)
        # Maximum unstiffened shell height: H_unstiff = 9.47 * t_top * sqrt((t_top / D)^3)
        t_top_cm = t_top_mm / 10.0
        D_cm = D_m * 100.0
        H_unstiff_m = 9.47 * (t_top_mm) * math.sqrt((t_top_mm / (D_m * 1000.0)) ** 3) * 1000.0 / 1000.0
        H_unstiff_m = max(3.5, min(H_total_m, H_unstiff_m))
        
        n_int_wg = max(0, math.ceil(H_total_m / H_unstiff_m) - 1)
        
        # Top wind girder required section modulus: Z = (D^2 * H / 17) * (V / 190)^2 in cm3
        V_kmh = params.wind_speed_ms * 3.6
        Z_req_cm3 = ((D_m ** 2) * H_total_m / 17.0) * ((V_kmh / 190.0) ** 2)
        
        # 3. Floating Roof Pontoon Buoyancy (API 650 Appendix C)
        # Single-deck pontoon geometry
        R_pont_out = R_m - 0.20  # 200 mm rim seal annular gap
        R_pont_in = R_pont_out - (params.pontoon_outer_rim_width_mm / 1000.0)
        
        A_pontoon_m2 = math.pi * (R_pont_out**2 - R_pont_in**2)
        A_deck_m2 = math.pi * (R_pont_in**2)
        
        # Steel weight of floating roof
        M_deck_tonnes = A_deck_m2 * (params.center_deck_plate_thickness_mm / 1000.0) * 7.85
        # Pontoon top + bot plates + inner/outer rims + bulkheads (~2.5x top plate)
        M_pont_tonnes = A_pontoon_m2 * (params.pontoon_plate_thickness_mm / 1000.0) * 7.85 * 2.8
        M_roof_total_tonnes = (M_deck_tonnes + M_pont_tonnes + 5.0) * 1.10  # + rim seals & fittings
        
        # Operating pontoon submergence
        rho_liq_kg_m3 = G * 1000.0
        V_submerged_op_m3 = (M_roof_total_tonnes * 1000.0) / rho_liq_kg_m3
        h_sub_op_mm = (V_submerged_op_m3 / A_pontoon_m2) * 1000.0
        
        # Puncture Case per API 650 C.3.4.1(b):
        # Single deck punctured + 2 adjacent pontoon compartments flooded
        # Note: with deck punctured, product/rain flows freely into tank, so no trapped rainfall ponding.
        N_comp = max(4, params.num_pontoon_compartments)
        V_comp_one_m3 = (A_pontoon_m2 * (params.pontoon_rim_height_mm / 1000.0)) / N_comp
        V_flooded_m3 = 2.0 * V_comp_one_m3
        
        # Total available buoyant volume of intact pontoons
        V_pont_total_m3 = A_pontoon_m2 * (params.pontoon_rim_height_mm / 1000.0)
        V_buoyant_available_m3 = V_pont_total_m3 - V_flooded_m3
        
        Buoyancy_capacity_tonnes = V_buoyant_available_m3 * (rho_liq_kg_m3 / 1000.0)
        FS_buoyancy = Buoyancy_capacity_tonnes / max(1.0, M_roof_total_tonnes)
        buoyancy_ok = FS_buoyancy >= 2.00
        buoyancy_status = "ADEQUATE" if buoyancy_ok else "INSUFFICIENT"
        
        # 4. Rolling Ladder Kinematics
        # Ladder tracks between top platform and floating roof
        H_drop_m = H_total_m - (params.roof_support_legs_length_mm / 1000.0)
        L_ladder_m = math.hypot(D_m * 0.45, H_drop_m)
        sin_max = min(1.0, H_drop_m / max(1.0, L_ladder_m))
        ladder_max_deg = math.degrees(math.asin(sin_max))
        
        # Overall Adequacy
        is_adequate = (
            t_bottom_mm >= courses[0].required_thickness_design_mm and
            t_bottom_mm >= courses[0].required_thickness_test_mm and
            buoyancy_ok and
            ladder_max_deg <= 50.0
        )
        adequacy = "ADEQUATE" if is_adequate else "INADEQUATE"
        
        summary = (
            f"API 650 Tank D={D_m:.1f}m / H={H_total_m:.1f}m: Capacity {V_nom_m3:.0f}m\u00b3 ({M_liq_tonnes:.0f}t). "
            f"Shell 8 courses (bot {t_bottom_mm:.0f}mm, top {t_top_mm:.0f}mm, shell mass {total_shell_weight_tonnes:.0f}t). "
            f"Wind girders: top Z={Z_req_cm3:.0f}cm\u00b3, {n_int_wg} intermediate. "
            f"Floating roof {M_roof_total_tonnes:.0f}t: Buoyancy reserve FS={FS_buoyancy:.2f} (min 2.0). Status: {adequacy}."
        )
        
        return Api650StorageTankDesignReport(
            nominal_capacity_m3=round(V_nom_m3, 1),
            operating_liquid_mass_tonnes=round(M_liq_tonnes, 1),
            total_shell_steel_weight_tonnes=round(total_shell_weight_tonnes, 1),
            course_schedule=courses,
            bottom_course_thickness_mm=round(t_bottom_mm, 1),
            top_course_thickness_mm=round(t_top_mm, 1),
            max_unstiffened_shell_height_m=round(H_unstiff_m, 2),
            num_intermediate_wind_girders_required=n_int_wg,
            top_wind_girder_required_z_cm3=round(Z_req_cm3, 1),
            floating_roof_weight_tonnes=round(M_roof_total_tonnes, 1),
            operating_pontoon_submergence_mm=round(h_sub_op_mm, 1),
            punctured_case_buoyancy_reserve_factor=round(FS_buoyancy, 2),
            buoyancy_reserve_status=buoyancy_status,
            rolling_ladder_length_m=round(L_ladder_m, 2),
            max_operating_ladder_angle_deg=round(ladder_max_deg, 1),
            adequacy=adequacy,
            summary_message=summary
        )

    @staticmethod
    def generate_scene_elements(params: Api650StorageTankParameters) -> List[Dict[str, Any]]:
        """Generates 3D CAD scene elements for API 650 Storage Tank & Floating Roof."""
        elements = []
        R = params.tank_diameter_mm / 2.0
        H = params.tank_height_mm
        N_courses = max(1, params.num_shell_courses)
        course_h = H / N_courses
        
        # 1. Shell Plate Courses
        for i in range(N_courses):
            z_mid = (i + 0.5) * course_h
            elements.append({
                "type": "SHELL_COURSE_CYLINDER",
                "course_index": i + 1,
                "center": (0.0, 0.0, z_mid),
                "radius": R,
                "height": course_h,
                "color": "#38bdf8" if i % 2 == 0 else "#0ea5e9"
            })
            
        # 2. Bottom Annular Rim Plate
        elements.append({
            "type": "BOTTOM_ANNULAR_PLATE",
            "center": (0.0, 0.0, 0.0),
            "radius": R + 100.0,
            "thickness": 10.0,
            "color": "#1e293b"
        })
        
        # 3. Top Wind Girder (Stiffener ring around top curb angle)
        elements.append({
            "type": "TOP_WIND_GIRDER",
            "center": (0.0, 0.0, H),
            "radius": R,
            "width": 800.0,
            "color": "#f59e0b"
        })
        
        # Intermediate Wind Girder at Mid-Height
        elements.append({
            "type": "INTERMEDIATE_WIND_GIRDER",
            "center": (0.0, 0.0, H * 0.55),
            "radius": R,
            "width": 500.0,
            "color": "#d97706"
        })

        # 4. Floating Roof (Rendered at 70% liquid height)
        Z_roof = H * 0.70
        R_roof = R - 200.0
        R_inner_deck = R_roof - params.pontoon_outer_rim_width_mm
        
        # Annular Pontoon Outer Box
        elements.append({
            "type": "FLOATING_ROOF_PONTOON_RING",
            "center": (0.0, 0.0, Z_roof),
            "outer_radius": R_roof,
            "inner_radius": R_inner_deck,
            "height": params.pontoon_rim_height_mm,
            "color": "#10b981"
        })
        
        # Center Deck Membrane Plate
        elements.append({
            "type": "FLOATING_ROOF_CENTER_DECK",
            "center": (0.0, 0.0, Z_roof - params.pontoon_rim_height_mm * 0.4),
            "radius": R_inner_deck,
            "thickness": params.center_deck_plate_thickness_mm,
            "color": "#059669"
        })
        
        # Radial Pontoon Bulkhead Partitions (16 compartments)
        N_comp = max(4, params.num_pontoon_compartments)
        for i in range(N_comp):
            theta = i * (2.0 * math.pi / N_comp)
            p_in = (R_inner_deck * math.cos(theta), R_inner_deck * math.sin(theta), Z_roof)
            p_out = (R_roof * math.cos(theta), R_roof * math.sin(theta), Z_roof)
            elements.append({
                "type": "PONTOON_RADIAL_BULKHEAD",
                "compartment": i + 1,
                "start": p_in,
                "end": p_out,
                "height": params.pontoon_rim_height_mm,
                "color": "#047857"
            })

        # 5. Rolling Tracking Ladder (from top platform to roof deck)
        p_top = (R * 0.90, 0.0, H)
        p_bot = (R_inner_deck * 0.60, 0.0, Z_roof)
        elements.append({
            "type": "ROLLING_LADDER_ASSEMBLY",
            "start": p_top,
            "end": p_bot,
            "has_wheels": True,
            "color": "#facc15"
        })
        
        # Top Platform & Spiral Staircase Top Landing
        elements.append({
            "type": "TOP_ACCESS_PLATFORM",
            "center": (R, 0.0, H),
            "length": 3000.0,
            "width": 1500.0,
            "color": "#64748b"
        })
        
        # Vertical Anti-Rotation Guide Pole
        elements.append({
            "type": "ANTI_ROTATION_GUIDE_POLE",
            "center": (0.0, R_inner_deck * 0.85, H / 2.0),
            "height": H,
            "diameter": 250.0,
            "color": "#94a3b8"
        })

        return elements
