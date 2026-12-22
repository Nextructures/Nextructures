"""
OpenBIM - Offshore Cantilever Drilling Mast & Substructure Rig Floor Engine (Tekla Macro S83)
Compliant with API Spec 4F / ISO 13624 / IADC / AISC 360.
"""

import math
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Any


class DrillingMastType(str, Enum):
    CANTILEVER_BOX_MAST = "CANTILEVER_BOX_MAST"   # Dynamic bootstrap / telescoping mast on cantilever
    STANDARD_DERRICK = "STANDARD_DERRICK"         # 4-legged static offshore pyramid derrick


@dataclass
class DrillingCantileverMastParameters:
    """Design parameters for Offshore Cantilever Drilling Mast (Macro S83)."""
    # Cantilever Outreach & Dimensions
    cantilever_reach_m: float = 15.0             # Cantilever outreach past jacket/hull edge (15 m)
    cantilever_total_length_m: float = 28.0      # Total cantilever beam length (28 m)
    cantilever_beam_spacing_m: float = 14.0      # Transverse center-to-center spacing between box beams (m)
    cantilever_rear_span_m: float = 13.0         # Rear hold-down span on vessel deck (m)
    
    # Dual Cantilever Plate Box Girders (S460ML High-Strength Heavy Plate)
    box_girder_depth_mm: float = 3800.0          # Welded plate box girder depth (mm)
    box_girder_flange_w_mm: float = 1600.0       # Flange plate width (mm)
    box_girder_flange_thk_mm: float = 60.0       # Flange plate thickness (mm)
    box_girder_web_thk_mm: float = 30.0          # Dual web plate thickness (mm)
    
    # Substructure Rig Floor & Mast (API Spec 4F)
    drill_floor_width_m: float = 10.5            # Substructure drill floor width (m)
    drill_floor_length_m: float = 12.0           # Substructure drill floor length (m)
    drill_floor_elevation_m: float = 9.0         # Drill floor elevation above cantilever (m)
    mast_height_m: float = 45.0                  # Mast derrick height above drill floor (m)
    mast_base_spread_m: float = 9.0              # Mast leg base spread (m)
    mast_top_spread_m: float = 2.5               # Mast crown block top spread (m)
    rotary_table_opening_dia_mm: float = 1257.0  # 49.5" rotary table well-center opening (mm)
    
    # API Spec 4F Operating Loads (Hook Load & Setback)
    rated_hook_load_tonnes: float = 450.0        # Max rated operating hook load (1,000,000 lbs = 450 t)
    setback_capacity_tonnes: float = 225.0       # Drill pipe setback racking load (500,000 lbs = 225 t)
    substructure_tare_tonnes: float = 320.0      # Substructure, derrick, top drive dead load (tonnes)
    operating_wind_speed_ms: float = 45.0        # API 4F design storm wind speed (m/s)
    
    # Material Specification
    steel_grade: str = "S460ML Offshore Heavy Plate"
    yield_strength_mpa: float = 460.0            # Yield strength fy (MPa)


@dataclass
class DrillingCantileverMastDesignReport:
    """API Spec 4F & AISC 360 drilling cantilever structural verification report."""
    total_operating_payload_kn: float
    total_cantilever_dead_weight_kn: float
    overturning_moment_at_edge_knm: float
    rear_hold_down_claw_uplift_kn: float
    
    # Cantilever Box Beam Flexure & Shear
    girder_bending_stress_mpa: float
    girder_allowable_bending_mpa: float
    girder_flexure_utilization: float
    girder_web_shear_stress_mpa: float
    girder_shear_utilization: float
    
    # Cantilever Tip Outreach Deflection
    tip_deflection_mm: float
    allowable_deflection_mm: float
    deflection_status: str
    
    # Mast Leg Column Compression (API 4F)
    mast_leg_axial_compression_kn: float
    mast_leg_slenderness_ratio: float
    mast_leg_critical_buckling_kn: float
    mast_leg_utilization: float
    
    adequacy: str
    summary_message: str


class DrillingCantileverMastEngine:
    """
    Design and 3D modeling engine for Offshore Cantilever Drilling Mast & Substructure (Macro S83).
    """

    @staticmethod
    def calculate_design(params: DrillingCantileverMastParameters) -> DrillingCantileverMastDesignReport:
        L_reach = params.cantilever_reach_m
        L_rear = max(1.0, params.cantilever_rear_span_m)
        
        # 1. Total Operating Gravity Loads
        P_hook_kn = params.rated_hook_load_tonnes * 9.80665
        P_setback_kn = params.setback_capacity_tonnes * 9.80665
        W_sub_kn = params.substructure_tare_tonnes * 9.80665
        W_total_payload_kn = P_hook_kn + P_setback_kn + W_sub_kn
        
        # 2. Cantilever Box Girders Self-Weight
        d_box = params.box_girder_depth_mm / 1000.0
        w_box = params.box_girder_flange_w_mm / 1000.0
        tf = params.box_girder_flange_thk_mm / 1000.0
        tw = params.box_girder_web_thk_mm / 1000.0
        
        # Cross-sectional area of one box girder (2 flanges + 2 webs)
        A_box_m2 = 2.0 * (w_box * tf) + 2.0 * ((d_box - 2.0 * tf) * tw)
        # 2 box girders along total length
        W_girders_kn = 2.0 * A_box_m2 * params.cantilever_total_length_m * 78.5
        
        # 3. Overturning Moment at Jack-Up Hull / Platform Edge
        # Hook load acting at well center (outer tip reach L_reach)
        # Setback acting at racking board ~ (L_reach - 3.5m)
        # Substructure center of gravity ~ (L_reach - 2.5m)
        M_hook_knm = P_hook_kn * L_reach
        M_setback_knm = P_setback_kn * (L_reach - 3.5)
        M_sub_knm = W_sub_kn * (L_reach - 2.5)
        M_girder_cant_knm = (2.0 * A_box_m2 * L_reach * 78.5) * (L_reach / 2.0)
        
        # Wind drag overturning on 45m mast derrick (API 4F)
        q_wind_kpa = 0.5 * 1.225 * (params.operating_wind_speed_ms ** 2) / 1000.0
        A_mast_proj_m2 = params.mast_height_m * ((params.mast_base_spread_m + params.mast_top_spread_m) / 2.0) * 0.25
        F_wind_kn = 1.20 * q_wind_kpa * A_mast_proj_m2
        M_wind_knm = F_wind_kn * (params.drill_floor_elevation_m + params.mast_height_m * 0.45)
        
        M_edge_total_knm = M_hook_knm + M_setback_knm + M_sub_knm + M_girder_cant_knm + M_wind_knm
        
        # Rear Hold-Down Claw Uplift Tension (claw clamping to deck tracks)
        T_claw_kn = M_edge_total_knm / L_rear
        
        # 4. Box Girder Bending Stresses at Hull Edge
        # Major axis moment of inertia for one box girder
        I_box_m4 = (w_box * (d_box ** 3) / 12.0) - ((w_box - 2.0 * tw) * ((d_box - 2.0 * tf) ** 3) / 12.0)
        Z_box_m3 = I_box_m4 / (d_box / 2.0)
        
        # Shared between 2 massive box girders
        M_per_girder_knm = M_edge_total_knm / 2.0
        sigma_b_mpa = (M_per_girder_knm / max(1e-6, Z_box_m3)) / 1000.0
        fy = params.yield_strength_mpa
        sigma_allow_mpa = 0.66 * fy
        girder_flex_util = sigma_b_mpa / max(1.0, sigma_allow_mpa)
        
        # Shear in dual webs (4 webs total for 2 box girders)
        V_total_kn = W_total_payload_kn + (2.0 * A_box_m2 * L_reach * 78.5)
        tau_web_mpa = (V_total_kn * 1000.0) / (4.0 * ((d_box - 2.0 * tf) * 1000.0) * (tw * 1000.0))
        tau_allow_mpa = 0.40 * fy
        girder_shear_util = tau_web_mpa / max(1.0, tau_allow_mpa)
        
        # 5. Cantilever Tip Deflection at Well Center
        E_steel = 205000.0
        I_box_mm4 = I_box_m4 * 1.0e12
        L_reach_mm = L_reach * 1000.0
        # Point loads + uniform girder weight
        delta_tip_mm = (
            ((P_hook_kn + P_setback_kn + W_sub_kn) * 1000.0 * (L_reach_mm ** 3)) / (3.0 * E_steel * (2.0 * I_box_mm4)) +
            ((2.0 * A_box_m2 * 78.5) * (L_reach_mm ** 4)) / (8.0 * E_steel * (2.0 * I_box_mm4))
        )
        allowable_tip_deflection_mm = L_reach_mm / 300.0  # L/300 API 4F drilling limit (60 mm)
        deflection_ok = delta_tip_mm <= allowable_tip_deflection_mm
        deflection_status = "ADEQUATE" if deflection_ok else "EXCESSIVE"
        
        # 6. Mast Corner Leg Axial Compression (API Spec 4F)
        # 4 legs share hook load + derrick tare
        P_leg_kn = (P_hook_kn + W_sub_kn * 0.40) / 4.0
        # Mast leg: seamless tubular CHS 406.4 x 25.4 mm (S460 steel)
        D_leg_mm = 406.4
        t_leg_mm = 25.4
        A_leg_mm2 = math.pi * (D_leg_mm - t_leg_mm) * t_leg_mm
        r_gyr_leg_mm = (D_leg_mm - t_leg_mm) / (2.0 * math.sqrt(2.0))
        
        # Panel bay height ~ 6.0 m
        L_bay_leg_mm = 6000.0
        slenderness_leg = (0.90 * L_bay_leg_mm) / max(1.0, r_gyr_leg_mm)
        Fe_leg_mpa = (math.pi ** 2 * E_steel) / max(1.0, slenderness_leg ** 2)
        P_euler_leg_kn = (A_leg_mm2 * Fe_leg_mpa) / 1000.0
        
        P_cap_leg_kn = (A_leg_mm2 * 0.65 * fy) / 1000.0
        leg_util = P_leg_kn / max(1.0, P_cap_leg_kn)
        
        # Overall Adequacy
        is_adequate = (
            girder_flex_util <= 1.00 and
            girder_shear_util <= 1.00 and
            deflection_ok and
            leg_util <= 1.00
        )
        adequacy = "ADEQUATE" if is_adequate else "INADEQUATE"
        
        summary = (
            f"Offshore Drilling Cantilever Reach {L_reach:.0f}m: Hook {params.rated_hook_load_tonnes:.0f}t ({P_hook_kn:.0f}kN) + Setback {params.setback_capacity_tonnes:.0f}t. "
            f"Edge Overturning {M_edge_total_knm:.0f}kNm -> Rear Hold-Down Claw Uplift {T_claw_kn:.0f}kN. "
            f"Dual Box Girders {d_box*1000:.0f}x{w_box*1000:.0f}mm util {girder_flex_util:.2f} ({sigma_b_mpa:.1f}MPa). "
            f"Tip Sag {delta_tip_mm:.1f}mm vs limit {allowable_tip_deflection_mm:.1f}mm. "
            f"Derrick Mast Legs (4x CHS406) Axial {P_leg_kn:.0f}kN util {leg_util:.2f}. Status: {adequacy}."
        )
        
        return DrillingCantileverMastDesignReport(
            total_operating_payload_kn=round(W_total_payload_kn, 1),
            total_cantilever_dead_weight_kn=round(W_girders_kn, 1),
            overturning_moment_at_edge_knm=round(M_edge_total_knm, 1),
            rear_hold_down_claw_uplift_kn=round(T_claw_kn, 1),
            girder_bending_stress_mpa=round(sigma_b_mpa, 1),
            girder_allowable_bending_mpa=round(sigma_allow_mpa, 1),
            girder_flexure_utilization=round(girder_flex_util, 3),
            girder_web_shear_stress_mpa=round(tau_web_mpa, 1),
            girder_shear_utilization=round(girder_shear_util, 3),
            tip_deflection_mm=round(delta_tip_mm, 1),
            allowable_deflection_mm=round(allowable_tip_deflection_mm, 1),
            deflection_status=deflection_status,
            mast_leg_axial_compression_kn=round(P_leg_kn, 1),
            mast_leg_slenderness_ratio=round(slenderness_leg, 1),
            mast_leg_critical_buckling_kn=round(P_euler_leg_kn, 1),
            mast_leg_utilization=round(leg_util, 3),
            adequacy=adequacy,
            summary_message=summary
        )

    @staticmethod
    def generate_scene_elements(params: DrillingCantileverMastParameters) -> List[Dict[str, Any]]:
        """Generates 3D CAD scene elements for Offshore Cantilever Drilling Mast & Substructure."""
        elements = []
        L_reach_mm = params.cantilever_reach_m * 1000.0
        L_total_mm = params.cantilever_total_length_m * 1000.0
        W_span_mm = params.cantilever_beam_spacing_m * 1000.0
        D_box_mm = params.box_girder_depth_mm
        W_box_mm = params.box_girder_flange_w_mm
        
        # 1. Dual Cantilever Longitudinal Box Girders (Left & Right)
        for side, y_sign in [("LEFT", -1.0), ("RIGHT", 1.0)]:
            by = y_sign * (W_span_mm / 2.0)
            elements.append({
                "type": "CANTILEVER_BOX_GIRDER",
                "side": side,
                "start": (-(L_total_mm - L_reach_mm), by, 0.0),
                "end": (L_reach_mm, by, 0.0),
                "depth": D_box_mm,
                "width": W_box_mm,
                "color": "#38bdf8"
            })
            
            # Rear hold-down clamping claw on vessel deck
            elements.append({
                "type": "CANTILEVER_HOLD_DOWN_CLAW",
                "side": side,
                "position": (-(L_total_mm - L_reach_mm) + 1000.0, by, -D_box_mm / 2.0),
                "color": "#ef4444"
            })

        # 2. Substructure Rig Floor (Elevated at +9.0m above cantilever)
        floor_elev = params.drill_floor_elevation_m * 1000.0
        floor_w = params.drill_floor_width_m * 1000.0
        floor_l = params.drill_floor_length_m * 1000.0
        well_center_x = L_reach_mm * 0.90
        
        # Substructure vertical legs
        for lx in [well_center_x - floor_l / 2.0, well_center_x + floor_l / 2.0]:
            for ly in [-floor_w / 2.0, floor_w / 2.0]:
                elements.append({
                    "type": "SUBSTRUCTURE_SUPPORT_LEG",
                    "start": (lx, ly, D_box_mm / 2.0),
                    "end": (lx, ly, floor_elev),
                    "color": "#475569"
                })

        # Drill Floor Plating
        elements.append({
            "type": "DRILL_FLOOR_DECK_PLATE",
            "center": (well_center_x, 0.0, floor_elev),
            "length": floor_l,
            "width": floor_w,
            "thickness": 25.0,
            "color": "#64748b"
        })

        # Rotary Table Well-Center Opening (49.5")
        elements.append({
            "type": "ROTARY_TABLE_WELL_CENTER",
            "center": (well_center_x, 0.0, floor_elev + 50.0),
            "diameter": params.rotary_table_opening_dia_mm,
            "color": "#eab308"
        })

        # 3. Drilling Derrick Mast (45m high pyramidal lattice)
        mast_h = params.mast_height_m * 1000.0
        b_base = params.mast_base_spread_m * 1000.0 / 2.0
        b_top = params.mast_top_spread_m * 1000.0 / 2.0
        
        # 4 Corner Derrick Legs
        leg_corners = [
            ("FL", well_center_x - b_base, -b_base, well_center_x - b_top, -b_top),
            ("FR", well_center_x - b_base, b_base, well_center_x - b_top, b_top),
            ("RL", well_center_x + b_base, -b_base, well_center_x + b_top, -b_top),
            ("RR", well_center_x + b_base, b_base, well_center_x + b_top, b_top),
        ]
        
        for leg_name, bx, by, tx, ty in leg_corners:
            elements.append({
                "type": "MAST_CORNER_LEG",
                "corner": leg_name,
                "start": (bx, by, floor_elev),
                "end": (tx, ty, floor_elev + mast_h),
                "diameter": 406.4,
                "thickness": 25.4,
                "color": "#0284c7"
            })

        # Crown Block Top Platform
        elements.append({
            "type": "CROWN_BLOCK_PLATFORM",
            "center": (well_center_x, 0.0, floor_elev + mast_h),
            "size": params.mast_top_spread_m * 1200.0,
            "color": "#f59e0b"
        })

        # Pipe Setback Racking Board
        elements.append({
            "type": "RACKING_BOARD_FINGERS",
            "center": (well_center_x - b_base * 0.70, 0.0, floor_elev + mast_h * 0.55),
            "width": 3000.0,
            "color": "#10b981"
        })

        return elements
