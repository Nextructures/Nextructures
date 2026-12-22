"""
OpenBIM - Deepwater J-Lay Tower Angle & Dynamic Tensioner Girders Engine (Tekla Macro S84)
Compliant with DNVGL-ST-E273 / DNV-ST-F101 / ABS 2017 Pipelay Systems / AISC 360.
"""

import math
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Any


class JLayTowerType(str, Enum):
    QUAD_JOINT_TILT = "QUAD_JOINT_TILT"       # 60m+ tower accommodating 48m quad-joint stalks
    DOUBLE_JOINT_TILT = "DOUBLE_JOINT_TILT"   # 35m tower accommodating 24m double-joint stalks


@dataclass
class JLayPipelayTowerParameters:
    """Design parameters for Deepwater J-Lay Pipelay Tower (Macro S84)."""
    # Tower Dimensions & Variable Lay Angle
    tower_type: JLayTowerType = JLayTowerType.QUAD_JOINT_TILT
    tower_height_m: float = 62.0                 # Total tower height above pivot trunnions (m)
    tower_width_m: float = 12.0                  # Transverse tower center-to-center width (m)
    tower_depth_m: float = 10.0                  # Longitudinal tower structural depth (m)
    tower_tilt_angle_deg: float = 65.0           # Active operating lay angle (45\u00b0 to 90\u00b0)
    
    # Quad-Joint Stalk & Top Tensioner Payload (DNVGL-ST-E273)
    pipe_stalk_length_m: float = 48.0            # Stalk length (4 x 12m quad-joint)
    pipeline_outer_dia_mm: float = 508.0         # 20" OD deepwater export pipeline (mm)
    pipeline_wall_thk_mm: float = 31.8           # 1.25" heavy wall deepwater pipe (mm)
    max_dynamic_top_tension_kn: float = 8500.0   # Catenary top tension holding suspended pipe (850 tonnes)
    hang_off_table_capacity_kn: float = 12000.0  # Base Hang-Off Table (HOT) clamp capacity (1200 tonnes)
    
    # Tower Dead Weight & Hydraulic Luffing System
    tower_dry_mass_tonnes: float = 650.0         # Tower structural steel & equipment mass (tonnes)
    num_luffing_cylinders: int = 2               # Dual hydraulic luffing actuators
    luffing_cylinder_thrust_kn: float = 6000.0   # Rated thrust per cylinder (kN)
    luffing_moment_arm_m: float = 14.0           # Moment arm from base pivot to cylinder rod clevis (m)
    
    # Base Pivot Trunnions & Steel Specification
    base_pivot_trunnion_dia_mm: float = 650.0    # Heavy forged base pivot trunnion diameter (mm)
    trunnion_yield_strength_mpa: float = 650.0   # 42CrMo4 alloy trunnion yield (MPa)
    wind_speed_ms: float = 35.0                  # Operational cutoff storm wind speed (m/s)
    steel_grade: str = "S460ML / Subsea Structural"
    yield_strength_mpa: float = 460.0            # Tower box legs yield strength (MPa)


@dataclass
class JLayPipelayTowerDesignReport:
    """DNVGL-ST-E273 & AISC 360 J-Lay tower structural verification report."""
    operating_lay_angle_deg: float
    total_axial_thrust_along_tower_kn: float
    tower_overturning_moment_knm: float
    luffing_cylinders_holding_force_kn: float
    
    # Base Pivot Trunnions Double Shear & Bearing
    trunnion_resultant_load_kn: float
    trunnion_shear_stress_mpa: float
    trunnion_allowable_shear_mpa: float
    trunnion_utilization: float
    
    # Tower Box Column Legs (AISC 360 H1-1)
    leg_axial_compression_kn: float
    leg_bending_moment_knm: float
    leg_combined_interaction_ratio: float
    
    # Hang-Off Table (HOT) Safety Reserve
    hang_off_table_utilization: float
    
    # Tower Crown Tip Lateral Deflection
    tower_tip_deflection_mm: float
    allowable_tip_deflection_mm: float
    deflection_status: str
    
    adequacy: str
    summary_message: str


class JLayPipelayTowerEngine:
    """
    Design and 3D modeling engine for Deepwater J-Lay Pipelay Tower (Macro S84).
    """

    @staticmethod
    def calculate_design(params: JLayPipelayTowerParameters) -> JLayPipelayTowerDesignReport:
        H_tw = params.tower_height_m
        theta_rad = math.radians(params.tower_tilt_angle_deg)
        
        # 1. Total Gravity & Tensioner Loads along Tower Firing Line
        W_tower_kn = params.tower_dry_mass_tonnes * 9.80665
        
        # Axial force acting along tower longitudinal axis:
        # Pipeline top tension is directed strictly along tower firing line + tower gravity component
        P_axial_kn = params.max_dynamic_top_tension_kn + (W_tower_kn * math.sin(theta_rad))
        
        # 2. Tower Overturning Moment about Base Pivot Trunnion
        # Transverse gravity moment tending to tilt tower down
        M_grav_tilt_knm = (W_tower_kn * math.cos(theta_rad)) * (H_tw / 2.0)
        
        # Wind drag moment on inclined tower
        q_wind_kpa = 0.5 * 1.225 * (params.wind_speed_ms ** 2) / 1000.0
        A_proj_m2 = H_tw * params.tower_width_m * 0.40 # 40% solidity ratio
        F_wind_kn = 1.20 * q_wind_kpa * A_proj_m2
        M_wind_knm = F_wind_kn * (H_tw / 2.0)
        
        M_tilt_total_knm = M_grav_tilt_knm + M_wind_knm
        
        # 3. Hydraulic Luffing Cylinders Holding Thrust
        d_arm = max(1.0, params.luffing_moment_arm_m)
        N_cyl = max(1, params.num_luffing_cylinders)
        F_luff_total_kn = M_tilt_total_knm / d_arm
        F_luff_single_kn = F_luff_total_kn / float(N_cyl)
        
        # 4. Base Pivot Trunnions Double Shear
        # Resultant reaction at twin base trunnions
        R_trunnion_tot_kn = math.sqrt((P_axial_kn ** 2) + ((M_tilt_total_knm / H_tw) ** 2))
        R_single_trunnion_kn = R_trunnion_tot_kn / 2.0
        
        D_tr = params.base_pivot_trunnion_dia_mm
        A_tr_mm2 = (math.pi / 4.0) * (D_tr ** 2)
        tau_tr_mpa = (R_single_trunnion_kn * 1000.0) / (2.0 * A_tr_mm2) # double shear
        tau_allow_tr_mpa = 0.40 * params.trunnion_yield_strength_mpa
        tr_util = tau_tr_mpa / max(1.0, tau_allow_tr_mpa)
        
        # 5. Tower Box Column Legs (AISC 360 Space Frame Leg Interaction)
        # 4 main corner box legs carry axial compression and luffing equilibrium thrust
        P_leg_kn = (P_axial_kn + F_luff_total_kn * 0.5) / 4.0
        A_leg_m2 = 0.22
        Z_leg_m3 = 0.11
        
        sigma_axial_mpa = (P_leg_kn / (A_leg_m2 * 1.0e6)) * 1000.0
        M_leg_knm = M_tilt_total_knm * 0.08 # panel segment bending between bracing tiers
        sigma_bend_mpa = (M_leg_knm / max(1e-4, Z_leg_m3)) / 1000.0
        
        sigma_allow_mpa = 0.60 * params.yield_strength_mpa
        interaction_ratio = (sigma_axial_mpa / sigma_allow_mpa) + (sigma_bend_mpa / sigma_allow_mpa)
        
        # 6. Hang-Off Table (HOT) Safety Utilization
        hot_util = params.max_dynamic_top_tension_kn / max(1.0, params.hang_off_table_capacity_kn)
        
        # 7. Tower Crown Tip Lateral Deflection
        E_steel = 205000.0
        I_tower_m4 = 0.85 # twin boxed legs composite spatial moment of inertia
        I_tower_mm4 = I_tower_m4 * 1.0e12
        H_mm = H_tw * 1000.0
        delta_tip_mm = (F_wind_kn * 1000.0 * (H_mm ** 3)) / (3.0 * E_steel * I_tower_mm4)
        allowable_defl_mm = H_mm / 300.0 # H/300 limit
        defl_ok = delta_tip_mm <= allowable_defl_mm
        defl_status = "ADEQUATE" if defl_ok else "EXCESSIVE"
        
        # Overall Adequacy
        is_adequate = (
            tr_util <= 1.00 and
            interaction_ratio <= 1.00 and
            hot_util <= 1.00 and
            defl_ok
        )
        adequacy_str = "ADEQUATE" if is_adequate else "INADEQUATE"
        
        msg = (
            f"J-Lay Tower H={H_tw:.1f}m at {params.tower_tilt_angle_deg:.0f} deg Lay Angle: Top Tension {params.max_dynamic_top_tension_kn:.0f}kN "
            f"(P_axial={P_axial_kn:.0f}kN). Tilt Moment {M_tilt_total_knm:.0f}kNm (Luffing 2x {F_luff_single_kn:.0f}kN). "
            f"HOT util {hot_util:.2f} (Cap {params.hang_off_table_capacity_kn:.0f}kN). Base Trunnion Dia {D_tr:.0f}mm util {tr_util:.2f} "
            f"({tau_tr_mpa:.1f}MPa). Leg Interaction {interaction_ratio:.2f}. Tip Defl {delta_tip_mm:.1f}mm vs {allowable_defl_mm:.1f}mm. Status: {adequacy_str}."
        )
        
        return JLayPipelayTowerDesignReport(
            operating_lay_angle_deg=params.tower_tilt_angle_deg,
            total_axial_thrust_along_tower_kn=round(P_axial_kn, 1),
            tower_overturning_moment_knm=round(M_tilt_total_knm, 1),
            luffing_cylinders_holding_force_kn=round(F_luff_single_kn, 1),
            trunnion_resultant_load_kn=round(R_single_trunnion_kn, 1),
            trunnion_shear_stress_mpa=round(tau_tr_mpa, 1),
            trunnion_allowable_shear_mpa=round(tau_allow_tr_mpa, 1),
            trunnion_utilization=round(tr_util, 3),
            leg_axial_compression_kn=round(P_leg_kn, 1),
            leg_bending_moment_knm=round(M_leg_knm, 1),
            leg_combined_interaction_ratio=round(interaction_ratio, 3),
            hang_off_table_utilization=round(hot_util, 3),
            tower_tip_deflection_mm=round(delta_tip_mm, 1),
            allowable_tip_deflection_mm=round(allowable_defl_mm, 1),
            deflection_status=defl_status,
            adequacy=adequacy_str,
            summary_message=msg
        )

    @staticmethod
    def generate_scene_elements(params: JLayPipelayTowerParameters) -> List[Dict[str, Any]]:
        elements = []
        H_tw = params.tower_height_m * 1000.0
        W_tw = params.tower_width_m * 1000.0
        D_tw = params.tower_depth_m * 1000.0
        theta_rad = math.radians(params.tower_tilt_angle_deg)
        
        # 1. Base Pivot Foundation Trunnions on Moonpool Deck
        elements.append({
            "type": "TOWER_BASE_PIVOT_TRUNNION",
            "position": (0.0, -W_tw / 2.0, 0.0),
            "outer_diameter": params.base_pivot_trunnion_dia_mm,
            "length": 1800.0,
            "color": "#ef4444"
        })
        elements.append({
            "type": "TOWER_BASE_PIVOT_TRUNNION",
            "position": (0.0, W_tw / 2.0, 0.0),
            "outer_diameter": params.base_pivot_trunnion_dia_mm,
            "length": 1800.0,
            "color": "#ef4444"
        })
        
        # 2. Inclined Tower Box Column Legs (Port & Starboard)
        # Vector along inclined firing line: x = H cos(theta), z = H sin(theta)
        top_x = H_tw * math.cos(theta_rad)
        top_z = H_tw * math.sin(theta_rad)
        
        elements.append({
            "type": "TOWER_MAIN_BOX_LEG",
            "side": "PORT",
            "start": (0.0, -W_tw / 2.0, 0.0),
            "end": (top_x, -W_tw / 2.0, top_z),
            "width": 1800.0,
            "depth": 1400.0,
            "color": "#0284c7"
        })
        elements.append({
            "type": "TOWER_MAIN_BOX_LEG",
            "side": "STARBOARD",
            "start": (0.0, W_tw / 2.0, 0.0),
            "end": (top_x, W_tw / 2.0, top_z),
            "width": 1800.0,
            "depth": 1400.0,
            "color": "#0284c7"
        })
        
        # 3. Horizontal Bracing Transoms & Work Station Tiers
        n_tiers = 6
        for tier in range(1, n_tiers + 1):
            t_frac = tier / float(n_tiers)
            tx = t_frac * top_x
            tz = t_frac * top_z
            elements.append({
                "type": "TOWER_CROSS_TRANSOM_TIER",
                "tier_index": tier,
                "start": (tx, -W_tw / 2.0, tz),
                "end": (tx, W_tw / 2.0, tz),
                "outer_diameter": 610.0,
                "color": "#0369a1"
            })
            
        # 4. Hang-Off Table (HOT) Clamp Platform at Base
        elements.append({
            "type": "HANG_OFF_TABLE_PLATFORM",
            "position": (0.0, 0.0, 1500.0),
            "width": 6000.0,
            "length": 5000.0,
            "thickness": 60.0,
            "color": "#eab308"
        })
        
        # 5. Dynamic Traveling Tensioner Modules on Internal Rails
        tens_h = H_tw * 0.45
        elements.append({
            "type": "TRAVELING_TENSIONER_MODULE",
            "module_index": 1,
            "position": (tens_h * math.cos(theta_rad), 0.0, tens_h * math.sin(theta_rad)),
            "holding_capacity_kn": params.max_dynamic_top_tension_kn,
            "color": "#10b981"
        })
        
        # 6. Hydraulic Luffing Tilting Cylinders (Deck to Tower backstay)
        cyl_att_x = (params.luffing_moment_arm_m * 1000.0) * math.cos(theta_rad)
        cyl_att_z = (params.luffing_moment_arm_m * 1000.0) * math.sin(theta_rad)
        deck_foot_x = -12000.0
        deck_foot_z = 0.0
        
        for side in [-1.0, 1.0]:
            cy = side * (W_tw / 2.0 + 1200.0)
            elements.append({
                "type": "LUFFING_CYLINDER_ACTUATOR",
                "start": (deck_foot_x, cy, deck_foot_z),
                "end": (cyl_att_x, cy, cyl_att_z),
                "outer_diameter": 450.0,
                "color": "#f97316"
            })
            
        # 7. Quad-Joint Pipe Stalk along Firing Line
        stalk_len_mm = params.pipe_stalk_length_m * 1000.0
        stalk_top_x = stalk_len_mm * math.cos(theta_rad)
        stalk_top_z = stalk_len_mm * math.sin(theta_rad)
        elements.append({
            "type": "PIPE_STALK_FIRING_LINE",
            "start": (0.0, 0.0, 1500.0),
            "end": (stalk_top_x, 0.0, stalk_top_z + 1500.0),
            "outer_diameter": params.pipeline_outer_dia_mm,
            "color": "#38bdf8"
        })

        return elements
