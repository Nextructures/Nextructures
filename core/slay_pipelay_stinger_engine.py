"""
OpenBIM - Offshore S-Lay Pipe Laying Articulated Stinger & Roller Supports Engine (Tekla Component 1092)
Compliant with DNV-ST-F101 / ABS Rules for Pipelay / ISO 13623.
"""

import math
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Any


class StingerProfileType(str, Enum):
    CIRCULAR_ARC = "CIRCULAR_ARC"         # Constant radius overbend curve
    PARABOLIC_PROGRESSIVE = "PARABOLIC_PROGRESSIVE" # Progressive radius relaxing curvature towards tip


@dataclass
class SLayPipelayStingerParameters:
    """Design parameters for Offshore S-Lay Pipelay Stinger (Component 1092)."""
    # Stinger Geometry & Multi-Section Articulation
    stinger_total_length_m: float = 65.0         # Total length along stinger arc (m)
    num_stinger_sections: int = 3                # 3 articulated truss segments (Hitch, Middle, Tip)
    stinger_curvature_radius_m: float = 240.0    # Pipeline overbend radius R (240 m)
    stinger_tip_depth_m: float = 24.0            # Tip submerged depth below water line (m)
    profile_type: StingerProfileType = StingerProfileType.CIRCULAR_ARC
    
    # Stern Hinge Pivot Connection
    stern_hinge_pin_dia_mm: float = 280.0        # Stern main pivot pin diameter (mm)
    stern_hinge_pin_yield_mpa: float = 650.0     # High-strength 42CrMo4 forged alloy pin yield (MPa)
    
    # Lay Vessel Operating Tension & Pipeline
    pipeline_outer_dia_mm: float = 762.0         # 30" OD offshore transmission pipe (mm)
    pipeline_wall_thk_mm: float = 25.4           # 1.0" wall thickness (mm)
    pipeline_submerged_weight_kn_m: float = 2.8  # Submerged pipe wet weight (kN/m)
    lay_tension_kn: float = 1200.0               # Tensioner pull tension holding pipe catenary (kN)
    
    # Roller Cradles & Buoyancy System
    num_roller_stations: int = 8                 # Number of V-roller support boxes along stinger
    roller_load_capacity_kn: float = 450.0       # Safe working load per roller cradle (kN)
    stinger_dry_weight_tonnes: float = 240.0     # Total stinger dry steel mass (tonnes)
    buoyancy_tank_volume_m3: float = 160.0       # Integrated floodable buoyancy tanks volume (m3)
    wave_current_drag_kn: float = 380.0          # Hydrodynamic drag force under operational sea state (kN)
    
    # Material Specification
    steel_grade: str = "S460ML / Marine Offshore High-Strength"
    yield_strength_mpa: float = 460.0            # Chords structural yield fy (MPa)


@dataclass
class SLayPipelayStingerDesignReport:
    """DNV-ST-F101 pipeline overbend & stinger structural verification report."""
    stinger_arc_length_m: float
    tip_departure_angle_deg: float
    stinger_submerged_net_weight_kn: float
    
    # Pipeline Overbend Curvature & Strain (DNV-ST-F101)
    overbend_bending_strain_percent: float
    allowable_overbend_strain_percent: float
    overbend_strain_utilization: float
    
    # Stern Hinge Pivot Pin
    stern_hinge_resultant_force_kn: float
    stern_hinge_pin_shear_stress_mpa: float
    stern_hinge_allowable_shear_mpa: float
    stern_hinge_pin_utilization: float
    
    # Roller Station Loadings
    max_roller_cradle_load_kn: float
    allowable_roller_load_kn: float
    roller_load_utilization: float
    
    # Stinger Truss Chords Flexure
    stinger_root_bending_moment_knm: float
    stinger_chord_bending_stress_mpa: float
    stinger_chord_allowable_stress_mpa: float
    stinger_chord_flexure_utilization: float
    
    adequacy: str
    summary_message: str


class SLayPipelayStingerEngine:
    """
    Design and 3D modeling engine for Offshore S-Lay Pipelay Stinger (Component 1092).
    """

    @staticmethod
    def calculate_design(params: SLayPipelayStingerParameters) -> SLayPipelayStingerDesignReport:
        L_st = params.stinger_total_length_m
        R_curve = max(20.0, params.stinger_curvature_radius_m)
        
        # 1. Stinger Departure Geometry & Tip Departure Angle
        # Arc angle theta = L / R
        theta_tip_rad = L_st / R_curve
        theta_tip_deg = math.degrees(theta_tip_rad)
        
        # 2. Pipeline Overbend Bending Strain (DNV-ST-F101)
        # Bending strain: epsilon = D_ext / (2 * R)
        D_pipe_m = params.pipeline_outer_dia_mm / 1000.0
        eps_overbend = (D_pipe_m / (2.0 * R_curve)) * 100.0 # in percent (%)
        eps_allow = 0.20 # DNV-ST-F101 allowable overbend strain 0.20% (0.0020)
        eps_util = eps_overbend / eps_allow
        
        # 3. Submerged Weight & Buoyancy Equilibrium
        # Steel submerged weight factor ~ 0.869
        W_steel_dry_kn = params.stinger_dry_weight_tonnes * 9.80665
        W_steel_sub_kn = W_steel_dry_kn * (1.0 - (1.025 / 7.850))
        # Buoyancy uplift force from tanks (seawater density 1.025 t/m3)
        F_buoy_kn = params.buoyancy_tank_volume_m3 * 1.025 * 9.80665
        W_net_stinger_kn = max(100.0, W_steel_sub_kn - F_buoy_kn)
        
        # 4. Roller Station Maximum Radial Bearing Reaction
        # Pipe normal reaction per unit length: q_norm = (Tension / R) + (q_sub * cos(theta))
        N_roll = max(2, params.num_roller_stations)
        roller_spacing_m = L_st / float(N_roll)
        q_rad_pipe_kn_m = (params.lay_tension_kn / R_curve) + params.pipeline_submerged_weight_kn_m
        F_roll_max_kn = q_rad_pipe_kn_m * roller_spacing_m
        roll_util = F_roll_max_kn / max(1.0, params.roller_load_capacity_kn)
        
        # 5. Stern Hinge Pivot Pin Resultant Force & Double Shear
        # Horizontal force: Lay tension horizontal component + Wave drag
        F_h_kn = params.lay_tension_kn * (1.0 - math.cos(theta_tip_rad)) + params.wave_current_drag_kn
        # Vertical force: Net stinger gravity + Pipe normal reaction transferred to hinge
        F_v_kn = (W_net_stinger_kn / 2.0) + (q_rad_pipe_kn_m * L_st * 0.40)
        F_resultant_hinge_kn = math.sqrt((F_h_kn ** 2) + (F_v_kn ** 2))
        
        D_pin = params.stern_hinge_pin_dia_mm
        A_pin_mm2 = (math.pi / 4.0) * (D_pin ** 2)
        # Double shear on stern hinge pin
        tau_pin_mpa = (F_resultant_hinge_kn * 1000.0) / (2.0 * A_pin_mm2)
        tau_allow_pin_mpa = 0.40 * params.stern_hinge_pin_yield_mpa
        pin_util = tau_pin_mpa / max(1.0, tau_allow_pin_mpa)
        
        # 6. Stinger Truss Main Chords Flexure
        # Articulated truss suspended by A-frame handling tackle lines at section junctions
        N_sec = max(2, params.num_stinger_sections)
        L_span = L_st / float(N_sec)
        M_stinger_root_knm = (
            ((W_net_stinger_kn / float(N_sec)) * (L_span / 3.0)) +
            ((params.wave_current_drag_kn / float(N_sec)) * (L_span / 2.0)) +
            (F_roll_max_kn * (L_span / 4.0))
        )
        # 4-chord space truss: chords Dia 508x30mm, spread 4.2m
        # Section modulus Z_truss ~ 0.042 m3
        Z_truss_m3 = 0.042
        sigma_chord_mpa = (M_stinger_root_knm / max(1e-4, Z_truss_m3)) / 1000.0
        sigma_allow_chord_mpa = 0.66 * params.yield_strength_mpa
        chord_util = sigma_chord_mpa / max(1.0, sigma_allow_chord_mpa)
        
        # Overall Adequacy
        is_adequate = (
            eps_util <= 1.00 and
            roll_util <= 1.00 and
            pin_util <= 1.00 and
            chord_util <= 1.00
        )
        adequacy_str = "ADEQUATE" if is_adequate else "INADEQUATE"
        
        msg = (
            f"S-Lay Stinger L={L_st:.1f}m ({params.num_stinger_sections} Sections): Overbend R={R_curve:.0f}m, "
            f"Tip Departure {theta_tip_deg:.1f} deg (Depth {params.stinger_tip_depth_m:.1f}m). "
            f"Pipe Dia {params.pipeline_outer_dia_mm:.0f}mm Bending Strain {eps_overbend:.3f}% vs {eps_allow:.2f}% (util {eps_util:.2f}). "
            f"Rollers ({N_roll}x) Max Load {F_roll_max_kn:.0f}kN vs {params.roller_load_capacity_kn:.0f}kN (util {roll_util:.2f}). "
            f"Stern Pin Dia {D_pin:.0f}mm Shear {tau_pin_mpa:.1f}MPa (util {pin_util:.2f}). "
            f"Chords Root Moment {M_stinger_root_knm:.0f}kNm (util {chord_util:.2f}). Status: {adequacy_str}."
        )
        
        return SLayPipelayStingerDesignReport(
            stinger_arc_length_m=L_st,
            tip_departure_angle_deg=round(theta_tip_deg, 1),
            stinger_submerged_net_weight_kn=round(W_net_stinger_kn, 1),
            overbend_bending_strain_percent=round(eps_overbend, 4),
            allowable_overbend_strain_percent=eps_allow,
            overbend_strain_utilization=round(eps_util, 3),
            stern_hinge_resultant_force_kn=round(F_resultant_hinge_kn, 1),
            stern_hinge_pin_shear_stress_mpa=round(tau_pin_mpa, 1),
            stern_hinge_allowable_shear_mpa=round(tau_allow_pin_mpa, 1),
            stern_hinge_pin_utilization=round(pin_util, 3),
            max_roller_cradle_load_kn=round(F_roll_max_kn, 1),
            allowable_roller_load_kn=params.roller_load_capacity_kn,
            roller_load_utilization=round(roll_util, 3),
            stinger_root_bending_moment_knm=round(M_stinger_root_knm, 1),
            stinger_chord_bending_stress_mpa=round(sigma_chord_mpa, 1),
            stinger_chord_allowable_stress_mpa=round(sigma_allow_chord_mpa, 1),
            stinger_chord_flexure_utilization=round(chord_util, 3),
            adequacy=adequacy_str,
            summary_message=msg
        )

    @staticmethod
    def generate_scene_elements(params: SLayPipelayStingerParameters) -> List[Dict[str, Any]]:
        elements = []
        L_st = params.stinger_total_length_m * 1000.0
        R_mm = params.stinger_curvature_radius_m * 1000.0
        N_sec = max(2, params.num_stinger_sections)
        
        # 1. Stern Transom Hinge Pivot Lugs
        elements.append({
            "type": "STERN_HINGE_PIVOT_LUG",
            "position": (0.0, -2100.0, 0.0),
            "pin_diameter": params.stern_hinge_pin_dia_mm,
            "color": "#ef4444"
        })
        elements.append({
            "type": "STERN_HINGE_PIVOT_LUG",
            "position": (0.0, 2100.0, 0.0),
            "pin_diameter": params.stern_hinge_pin_dia_mm,
            "color": "#ef4444"
        })
        
        # 2. Articulated Box Truss Sections along Overbend Arc
        sec_len_mm = L_st / float(N_sec)
        truss_width_mm = 4200.0
        truss_depth_mm = 3500.0
        
        current_s = 0.0
        for s in range(N_sec):
            s_start = s * sec_len_mm
            s_end = (s + 1) * sec_len_mm
            
            # Parametric circular arc coordinates (x = R sin(s/R), z = -R (1 - cos(s/R)))
            theta_s = s_start / R_mm
            theta_e = s_end / R_mm
            
            p_start_x = R_mm * math.sin(theta_s)
            p_start_z = -R_mm * (1.0 - math.cos(theta_s))
            p_end_x = R_mm * math.sin(theta_e)
            p_end_z = -R_mm * (1.0 - math.cos(theta_e))
            
            # Main Upper Chords (Left & Right)
            elements.append({
                "type": "STINGER_UPPER_CHORD",
                "section_index": s + 1,
                "start": (p_start_x, -truss_width_mm / 2.0, p_start_z),
                "end": (p_end_x, -truss_width_mm / 2.0, p_end_z),
                "outer_diameter": 508.0,
                "color": "#0284c7"
            })
            elements.append({
                "type": "STINGER_UPPER_CHORD",
                "section_index": s + 1,
                "start": (p_start_x, truss_width_mm / 2.0, p_start_z),
                "end": (p_end_x, truss_width_mm / 2.0, p_end_z),
                "outer_diameter": 508.0,
                "color": "#0284c7"
            })
            
            # Lower Chords (Left & Right)
            elements.append({
                "type": "STINGER_LOWER_CHORD",
                "section_index": s + 1,
                "start": (p_start_x, -truss_width_mm / 2.0, p_start_z - truss_depth_mm),
                "end": (p_end_x, -truss_width_mm / 2.0, p_end_z - truss_depth_mm),
                "outer_diameter": 508.0,
                "color": "#0369a1"
            })
            elements.append({
                "type": "STINGER_LOWER_CHORD",
                "section_index": s + 1,
                "start": (p_start_x, truss_width_mm / 2.0, p_start_z - truss_depth_mm),
                "end": (p_end_x, truss_width_mm / 2.0, p_end_z - truss_depth_mm),
                "outer_diameter": 508.0,
                "color": "#0369a1"
            })
            
            # Cylindrical Floodable Buoyancy Tanks (Inside lower chords)
            mid_x = (p_start_x + p_end_x) / 2.0
            mid_z = (p_start_z + p_end_z) / 2.0 - truss_depth_mm / 2.0
            elements.append({
                "type": "STINGER_BUOYANCY_TANK",
                "section_index": s + 1,
                "center": (mid_x, 0.0, mid_z),
                "length": sec_len_mm * 0.70,
                "diameter": 1600.0,
                "color": "#10b981"
            })
            
            # Inter-Section Articulation Joint Hinge
            if s > 0:
                elements.append({
                    "type": "STINGER_INTER_SECTION_HINGE",
                    "section_junction": s,
                    "position": (p_start_x, 0.0, p_start_z),
                    "color": "#f59e0b"
                })
                
        # 3. V-Roller Support Cradle Stations
        N_roll = max(2, params.num_roller_stations)
        for r in range(N_roll):
            s_roll = (r + 0.5) * (L_st / float(N_roll))
            th_r = s_roll / R_mm
            rx = R_mm * math.sin(th_r)
            rz = -R_mm * (1.0 - math.cos(th_r))
            
            elements.append({
                "type": "V_ROLLER_SUPPORT_CRADLE",
                "roller_index": r + 1,
                "position": (rx, 0.0, rz + 200.0),
                "v_angle_deg": 120.0,
                "roller_diameter_mm": 400.0,
                "color": "#eab308"
            })
            
        # 4. Pipeline Continuous Overbend Ghost Path
        pipe_pts = []
        for step in range(25):
            s_p = (step / 24.0) * L_st
            th_p = s_p / R_mm
            pipe_pts.append((R_mm * math.sin(th_p), 0.0, -R_mm * (1.0 - math.cos(th_p)) + 200.0))
            
        elements.append({
            "type": "PIPELINE_OVERBEND_PATH_GHOST",
            "points": pipe_pts,
            "outer_diameter": params.pipeline_outer_dia_mm,
            "color": "#38bdf8"
        })

        return elements
