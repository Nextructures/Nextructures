"""
core/offshore_drilling_rotary_table_substructure_engine.py

Design and 3D parametric modeling engine for Offshore Drilling Floor
Rotary Table Substructure & Setback Truss (Tekla Component S69).
Compliant with API Spec 4F, AISC 360, DNV-OS-E101, and ISO 19902.
"""

import math
from dataclasses import dataclass
from enum import Enum
from typing import List, Dict, Any, Tuple, Optional


class DrillFloorSubstructureType(str, Enum):
    BOX_ON_BOX_SLINGSHOT = "BOX_ON_BOX_SLINGSHOT"       # Slingshot self-elevating box-on-box substructure
    CANTILEVER_SUBSTRUCTURE = "CANTILEVER_SUBSTRUCTURE" # Jack-up cantilever drill floor skid frame
    INTEGRAL_DRILLSHIP = "INTEGRAL_DRILLSHIP"           # Deepwater drillship/semi-sub integrated substructure


@dataclass
class OffshoreDrillingRotaryTableSubstructureParameters:
    """Design parameters for Offshore Drilling Rotary Table Substructure (Component S69)."""
    substructure_type: DrillFloorSubstructureType = DrillFloorSubstructureType.BOX_ON_BOX_SLINGSHOT
    steel_grade: str = "S355ML (fy=355 MPa)"
    steel_yield_mpa: float = 355.0
    bolt_grade: str = "Grade 10.9 Preloaded (fyb=900 MPa)"
    bolt_yield_mpa: float = 900.0

    # Primary Rotary Table Box Girders
    rotary_girder_span_mm: float = 8500.0               # Clear span between substructure main columns (mm)
    rotary_girder_width_mm: float = 1200.0              # Primary box girder width (mm)
    rotary_girder_depth_mm: float = 2200.0              # Primary box girder depth (mm)
    rotary_girder_wall_thk_mm: float = 45.0             # Box girder flange and web plate thickness (mm)

    # Center Rotary Table Well & Bushing Seat
    rotary_table_opening_dia_mm: float = 1500.0         # Master bushing bore opening diameter (mm)
    master_bushing_seat_od_mm: float = 1800.0           # Rotary table master bushing ring seat OD (mm)
    well_collar_thk_mm: float = 50.0                    # Center rotary well reinforcement ring thickness (mm)

    # Pipe Racking Setback Floor & Transverse Beams
    setback_transverse_w_mm: float = 900.0              # Transverse setback beam width (mm)
    setback_transverse_h_mm: float = 1800.0             # Transverse setback beam height (mm)
    setback_transverse_thk_mm: float = 35.0             # Transverse beam plate thickness (mm)
    setback_area_m2: float = 48.0                       # Drill pipe setback racking area (m2)
    wear_plate_thk_mm: float = 20.0                     # Hardened setback floor wear plate thickness (mm)

    # Diagonal Knee Braces & Conductor Sleeves
    knee_brace_od_mm: float = 508.0                     # Diagonal knee brace pipe OD (mm)
    knee_brace_wt_mm: float = 25.0                      # Diagonal knee brace pipe wall thickness (mm)
    mousehole_dia_mm: float = 350.0                     # Mousehole tubular sleeve diameter (mm)
    rathole_dia_mm: float = 350.0                       # Rathole tubular sleeve diameter (mm)
    floor_deck_thk_mm: float = 12.0                     # Non-skid safety checker plate deck thickness (mm)

    # API Spec 4F Rated Hook Load & Dynamic Operational Demands
    rotary_hook_capacity_tonnes: float = 1250.0         # Rated maximum rotary hook load (tonnes)
    setback_capacity_tonnes: float = 850.0              # Rated drill pipe setback capacity (tonnes)
    drilling_torque_knm: float = 110.0                  # Maximum breakout/drilling string torque (kNm)


@dataclass
class OffshoreDrillingRotaryTableSubstructureReport:
    """Calculated engineering checks and capacity ratios for Component S69."""
    rotary_point_load_kn: float
    rotary_bending_moment_knm: float
    rotary_moment_capacity_knm: float
    rotary_flexure_utilization: float

    web_shear_force_kn: float
    web_shear_capacity_kn: float
    web_shear_utilization: float

    setback_bending_moment_knm: float
    setback_moment_capacity_knm: float
    setback_flexure_utilization: float

    knee_brace_axial_load_kn: float
    knee_brace_buckling_capacity_kn: float
    knee_brace_buckling_utilization: float

    bushing_bearing_stress_mpa: float
    allowable_bearing_mpa: float
    bushing_bearing_utilization: float

    torque_shear_force_kn: float
    allowable_torque_shear_kn: float
    torque_shear_utilization: float

    overall_utilization: float
    status: str
    governing_mode: str


class OffshoreDrillingRotaryTableSubstructureEngine:
    """Engineering calculation and 3D solid element generator for Rotary Substructure (S69)."""

    def __init__(self, params: Optional[OffshoreDrillingRotaryTableSubstructureParameters] = None):
        self.params = params or OffshoreDrillingRotaryTableSubstructureParameters()

    def calculate(self, params: Optional[OffshoreDrillingRotaryTableSubstructureParameters] = None) -> OffshoreDrillingRotaryTableSubstructureReport:
        """Evaluates box girder flexure, web shear, setback beam stress, knee brace buckling, and torque reaction."""
        p = params or self.params

        # 1. Primary Rotary Table Box Girder 3-Point Bending (API Spec 4F / AISC 360)
        p_rotary_kn = p.rotary_hook_capacity_tonnes * 9.81
        l_span_m = p.rotary_girder_span_mm / 1000.0
        # Total midspan moment shared equally by twin parallel box girders (Port & Starboard)
        m_total_knm = (p_rotary_kn * l_span_m) / 4.0
        m_single_knm = m_total_knm * 0.5

        bw = p.rotary_girder_width_mm
        bh = p.rotary_girder_depth_mm
        t_box = p.rotary_girder_wall_thk_mm
        bw_in = max(10.0, bw - 2.0 * t_box)
        bh_in = max(10.0, bh - 2.0 * t_box)
        w_pl_mm3 = (bw * (bh ** 2) / 4.0) - (bw_in * (bh_in ** 2) / 4.0)
        m_cap_knm = (w_pl_mm3 * p.steel_yield_mpa / 1.05) / 1.0e6
        u_rotary_flex = m_single_knm / max(1.0, m_cap_knm)

        # 2. Box Girder Web Shear Capacity
        v_single_kn = (p_rotary_kn * 0.5) * 0.5
        area_web_mm2 = 2.0 * (bh - 2.0 * t_box) * t_box
        v_cap_kn = (area_web_mm2 * (p.steel_yield_mpa / math.sqrt(3.0)) / 1.05) / 1000.0
        u_shear = v_single_kn / max(1.0, v_cap_kn)

        # 3. Transverse Setback Beam Flexure under Pipe Racking Load
        p_setback_kn = p.setback_capacity_tonnes * 9.81
        l_setback_span_m = 6.0
        m_setback_knm = (p_setback_kn * l_setback_span_m) / 8.0
        # Setback box section capacity
        sb_w = p.setback_transverse_w_mm
        sb_h = p.setback_transverse_h_mm
        sb_t = p.setback_transverse_thk_mm
        w_setback_mm3 = (sb_w * (sb_h ** 2) / 4.0) - ((sb_w - 2.0 * sb_t) * ((sb_h - 2.0 * sb_t) ** 2) / 4.0)
        m_setback_cap_knm = (w_setback_mm3 * p.steel_yield_mpa / 1.05) / 1.0e6
        u_setback = m_setback_knm / max(1.0, m_setback_cap_knm)

        # 4. Diagonal Knee Brace Column Buckling
        brace_thrust_kn = p_rotary_kn * 0.32
        d_br = p.knee_brace_od_mm
        t_br = p.knee_brace_wt_mm
        area_br_mm2 = math.pi * (d_br - t_br) * t_br
        eff_len_mm = 5200.0
        i_gyr = math.sqrt((d_br**2 + (d_br - 2.0 * t_br)**2) / 16.0)
        slenderness = eff_len_mm / max(1.0, i_gyr)
        lambda_rel = (slenderness / math.pi) * math.sqrt(p.steel_yield_mpa / 210000.0)
        chi = 1.0 / max(1.0, (1.0 + 0.34 * (lambda_rel - 0.2) + lambda_rel**2))
        brace_buckling_cap_kn = (chi * area_br_mm2 * p.steel_yield_mpa / 1.10) / 1000.0
        u_brace = brace_thrust_kn / max(1.0, brace_buckling_cap_kn)

        # 5. Rotary Master Bushing Ring Seat Bearing Stress
        area_seat_mm2 = (math.pi / 4.0) * (p.master_bushing_seat_od_mm**2 - p.rotary_table_opening_dia_mm**2)
        bushing_bearing_mpa = (p_rotary_kn * 1000.0) / max(1.0, area_seat_mm2)
        allowable_bearing_mpa = 0.90 * p.steel_yield_mpa
        u_bushing = bushing_bearing_mpa / max(1.0, allowable_bearing_mpa)

        # 6. Drill String Torque Reaction Shear on Lug Pins
        torque_arm_m = 1.2
        f_torque_kn = p.drilling_torque_knm / torque_arm_m
        allowable_torque_kn = 450.0  # Shear pin capacity
        u_torque = f_torque_kn / allowable_torque_kn

        utils = {
            "Rotary Box Girder 3-Point Flexure": u_rotary_flex,
            "Primary Box Girder Web Shear": u_shear,
            "Setback Transverse Beam Flexure": u_setback,
            "Diagonal Knee Brace Column Buckling": u_brace,
            "Master Bushing Seat Bearing Stress": u_bushing,
            "Drill String Torque Reaction Shear": u_torque,
        }
        gov_mode = max(utils, key=utils.get)
        ov_util = utils[gov_mode]
        status = "PASS" if ov_util <= 1.00 else "FAIL"

        return OffshoreDrillingRotaryTableSubstructureReport(
            rotary_point_load_kn=p_rotary_kn,
            rotary_bending_moment_knm=m_single_knm,
            rotary_moment_capacity_knm=m_cap_knm,
            rotary_flexure_utilization=u_rotary_flex,
            web_shear_force_kn=v_single_kn,
            web_shear_capacity_kn=v_cap_kn,
            web_shear_utilization=u_shear,
            setback_bending_moment_knm=m_setback_knm,
            setback_moment_capacity_knm=m_setback_cap_knm,
            setback_flexure_utilization=u_setback,
            knee_brace_axial_load_kn=brace_thrust_kn,
            knee_brace_buckling_capacity_kn=brace_buckling_cap_kn,
            knee_brace_buckling_utilization=u_brace,
            bushing_bearing_stress_mpa=bushing_bearing_mpa,
            allowable_bearing_mpa=allowable_bearing_mpa,
            bushing_bearing_utilization=u_bushing,
            torque_shear_force_kn=f_torque_kn,
            allowable_torque_shear_kn=allowable_torque_kn,
            torque_shear_utilization=u_torque,
            overall_utilization=ov_util,
            status=status,
            governing_mode=gov_mode,
        )

    def generate_cad_elements(
        self,
        origin: Any = (0.0, 0.0, 0.0),
        params: Optional[OffshoreDrillingRotaryTableSubstructureParameters] = None
    ) -> List[Dict[str, Any]]:
        """Generates 3D CAD parametric geometry elements for the Rotary Substructure (Component S69)."""
        if isinstance(origin, OffshoreDrillingRotaryTableSubstructureParameters):
            params = origin
            origin = (0.0, 0.0, 0.0)
        p = params or self.params
        ox, oy, oz = origin
        elements: List[Dict[str, Any]] = []

        half_span = p.rotary_girder_span_mm * 0.5
        spacing_y = 1800.0  # Spacing between twin parallel box girders

        # 1. Primary Rotary Table Box Girder (Port)
        elements.append({
            "name": "Primary Rotary Box Girder Port",
            "type": "PRIMARY_ROTARY_TABLE_BOX_GIRDER_PORT",
            "origin": [ox - half_span, oy - spacing_y * 0.5 - p.rotary_girder_width_mm, oz],
            "dimensions": [p.rotary_girder_span_mm, p.rotary_girder_width_mm, p.rotary_girder_depth_mm],
            "wall_thickness": p.rotary_girder_wall_thk_mm,
            "material": p.steel_grade,
            "color": "#1e3a8a",  # Deep Industrial Blue
            "description": f"Port primary box girder {p.rotary_girder_span_mm:.0f}x{p.rotary_girder_width_mm:.0f}x{p.rotary_girder_depth_mm:.0f}mm t={p.rotary_girder_wall_thk_mm:.0f}mm",
        })

        # 2. Primary Rotary Table Box Girder (Starboard)
        elements.append({
            "name": "Primary Rotary Box Girder Starboard",
            "type": "PRIMARY_ROTARY_TABLE_BOX_GIRDER_STARBOARD",
            "origin": [ox - half_span, oy + spacing_y * 0.5, oz],
            "dimensions": [p.rotary_girder_span_mm, p.rotary_girder_width_mm, p.rotary_girder_depth_mm],
            "wall_thickness": p.rotary_girder_wall_thk_mm,
            "material": p.steel_grade,
            "color": "#1e40af",  # Deep Cobalt Blue
            "description": f"Starboard primary box girder {p.rotary_girder_span_mm:.0f}x{p.rotary_girder_width_mm:.0f}x{p.rotary_girder_depth_mm:.0f}mm",
        })

        # 3. Transverse Setback Transfer Beams
        elements.append({
            "name": "Transverse Setback Transfer Beams",
            "type": "TRANSVERSE_SETBACK_TRANSFER_BEAMS",
            "origin": [ox - half_span * 0.5, oy - spacing_y, oz],
            "dimensions": [p.setback_transverse_w_mm, spacing_y * 2.0, p.setback_transverse_h_mm],
            "wall_thickness": p.setback_transverse_thk_mm,
            "material": p.steel_grade,
            "color": "#0284c7",  # Structural Ocean Blue
            "description": "Transverse load transfer box beams supporting pipe setback racking area",
        })

        # 4. Rotary Table Well Opening & Bushing Ring Seat
        elements.append({
            "name": "Rotary Table Well & Bushing Seat",
            "type": "ROTARY_TABLE_WELL_AND_BUSHING_SEAT",
            "origin": [ox, oy, oz + p.rotary_girder_depth_mm - 100.0],
            "bore_diameter": p.rotary_table_opening_dia_mm,
            "seat_diameter": p.master_bushing_seat_od_mm,
            "collar_thickness": p.well_collar_thk_mm,
            "material": "Forged Master Bushing Ring",
            "color": "#f59e0b",  # Amber Master Bushing Seat
            "description": f"Rotary table well opening bore={p.rotary_table_opening_dia_mm:.0f}mm with {p.rotary_hook_capacity_tonnes:.0f}t capacity bushing ring",
        })

        # 5. Racking Setback Floor & Hardened Wear Plating
        elements.append({
            "name": "Racking Setback Wear Plate Floor",
            "type": "RACKING_SETBACK_WEAR_PLATE_FLOOR",
            "origin": [ox - half_span * 0.8, oy - spacing_y * 1.5, oz + p.rotary_girder_depth_mm],
            "area_m2": p.setback_area_m2,
            "wear_plate_thk": p.wear_plate_thk_mm,
            "material": "Hardened 400 HB Wear Steel",
            "color": "#334155",  # Dark Slate Wear Plate
            "description": f"Drill pipe setback racking floor ({p.setback_capacity_tonnes:.0f}t capacity) with {p.wear_plate_thk_mm:.0f}mm wear plate",
        })

        # 6. Heavy Diagonal Knee Braces
        elements.append({
            "name": "Heavy Diagonal Knee Braces",
            "type": "HEAVY_DIAGONAL_KNEE_BRACES",
            "origin": [ox, oy, oz],
            "brace_od": p.knee_brace_od_mm,
            "brace_wt": p.knee_brace_wt_mm,
            "material": p.steel_grade,
            "color": "#0369a1",  # Deep Sky Blue Knee Braces
            "description": f"Heavy tubular knee braces CHS {p.knee_brace_od_mm:.0f}x{p.knee_brace_wt_mm:.0f}mm transferring hook loads to substructure",
        })

        # 7. Mousehole and Rathole Guide Sleeves
        elements.append({
            "name": "Mousehole & Rathole Guide Sleeves",
            "type": "MOUSEHOLE_AND_RATHOLE_GUIDE_SLEEVES",
            "origin": [ox + 1600.0, oy + 800.0, oz + p.rotary_girder_depth_mm],
            "mousehole_dia": p.mousehole_dia_mm,
            "rathole_dia": p.rathole_dia_mm,
            "material": "Tubular Guide Sleeves",
            "color": "#16a34a",  # Guide Green
            "description": "Mousehole and rathole conductor sleeves for single-joint makeup and Kelly/swivel storage",
        })

        # 8. Torque Reaction Shear Lug Brackets
        elements.append({
            "name": "Torque Reaction Shear Lug Brackets",
            "type": "TORQUE_REACTION_SHEAR_LUG_BRACKETS",
            "origin": [ox + 1200.0, oy, oz + p.rotary_girder_depth_mm - 200.0],
            "lug_count": 4,
            "material": "Forged Torque Reaction Lugs",
            "color": "#dc2626",  # Red Torque Lugs
            "description": f"High-capacity shear lugs reacting {p.drilling_torque_knm:.0f} kNm drill string breakout torque",
        })

        # 9. Skid Rail Claws and Hydraulic Jacking Lugs
        elements.append({
            "name": "Skid Rail Claws & Jacking Lugs",
            "type": "SKID_RAIL_CLAW_AND_JACKING_LUGS",
            "origin": [ox - half_span, oy, oz - 400.0],
            "claw_count": 4,
            "material": "Forged Skidding Claws",
            "color": "#ea580c",  # Safety Orange Skid Lugs
            "description": "Hydraulic skidding push-pull gripper claws and jacking brackets for X-Y wellhead positioning",
        })

        # 10. High-Strength Bolted Splice Connections Array
        elements.append({
            "name": "High-Strength Bolted Splice Array",
            "type": "HIGH_STRENGTH_BOLTED_SPLICE_ARRAY",
            "origin": [ox, oy, oz],
            "bolt_grade": p.bolt_grade,
            "material": "Preloaded Grade 10.9 Splices",
            "color": "#cbd5e1",  # Metallic Bolt Silver
            "description": "Heavy bolted flange splice array connecting substructure modules during rig-up",
        })

        return elements
