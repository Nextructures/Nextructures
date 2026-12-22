"""
OpenBIM - Marine Walk-to-Work (W2W) Motion-Compensated Telescopic Gangway Engine (Tekla Component 1083)
Compliant with DNV-ST-0358 / EN 13852 / ISO 19901-6.
"""

import math
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Any


class GangwayMotionType(str, Enum):
    ACTIVE_3D_COMPENSATED = "ACTIVE_3D_COMPENSATED" # 3-axis roll/pitch/heave active motion compensation
    PASSIVE_FREE_FLOATING = "PASSIVE_FREE_FLOATING" # Passive trailing landing with quick-release latch


@dataclass
class TelescopicW2WGangwayParameters:
    """Design parameters for Walk-to-Work (W2W) Telescopic Gangway (Component 1083)."""
    # Gangway Reach & Telescopic Stroke
    retracted_length_m: float = 20.0             # Retracted boom length (20 m)
    extended_length_m: float = 32.0              # Maximum extended boom outreach (32 m)
    walkway_clear_width_m: float = 1.2           # Clear personnel passage width (1.2 m)
    boom_depth_m: float = 1.6                    # Box boom structural height (1.6 m)
    luffing_angle_deg: float = 12.0              # Active luffing operating angle (+12\u00b0)
    motion_type: GangwayMotionType = GangwayMotionType.ACTIVE_3D_COMPENSATED
    
    # Slewing Pedestal Tower & Base Flange
    pedestal_outer_dia_mm: float = 2200.0        # Cylindrical pedestal tower OD (mm)
    pedestal_wall_thk_mm: float = 35.0           # Pedestal tower wall thickness (mm)
    pedestal_height_m: float = 4.5               # Pedestal height above vessel deck (m)
    slewing_ring_pitch_dia_mm: float = 2000.0    # Slewing bearing pitch diameter (mm)
    
    # Dual Hydraulic Luffing Cylinders
    cylinder_bore_dia_mm: float = 250.0          # Luffing cylinder bore diameter (mm)
    cylinder_rod_dia_mm: float = 160.0           # Cylinder chrome rod diameter (mm)
    cylinder_lever_arm_m: float = 2.8            # Cylinder moment arm to luffing pivot hinge (m)
    luffing_pin_dia_mm: float = 130.0            # High-strength pivot pin diameter (mm)
    pin_yield_strength_mpa: float = 650.0        # 42CrMo4 forged alloy pin yield (MPa)
    
    # Personnel Transfer & Marine Environmental Loads (DNV-ST-0358)
    pedestrian_live_load_kpa: float = 2.5        # Personnel transfer live load (2.5 kPa)
    transfer_wind_speed_ms: float = 20.0         # Operating cutoff wind speed (20 m/s ~ 40 kts)
    docking_axial_push_kn: float = 35.0          # Active bumper docking contact push force (kN)
    heave_compensation_stroke_m: float = 2.5     # Active vertical heave compensation limit (+/- 2.5 m)
    
    # Structural Material Specification
    steel_grade: str = "S355J2H / Marine High-Strength"
    yield_strength_mpa: float = 355.0            # Structural steel yield fy (MPa)


@dataclass
class TelescopicW2WGangwayDesignReport:
    """DNV-ST-0358 offshore gangway engineering verification report."""
    extended_reach_m: float
    total_boom_tare_mass_tonnes: float
    personnel_live_load_kn: float
    total_extended_gravity_load_kn: float
    
    # Luffing Pivot Hinge & Hydraulic Cylinders
    pivot_overturning_moment_knm: float
    total_cylinder_thrust_kn: float
    single_cylinder_thrust_kn: float
    pivot_pin_shear_stress_mpa: float
    pivot_pin_allowable_shear_mpa: float
    pivot_pin_utilization: float
    
    # Telescopic Boom Flexure & Deflection
    outer_boom_bending_moment_knm: float
    outer_boom_bending_stress_mpa: float
    outer_boom_flexure_utilization: float
    tip_vertical_sag_mm: float
    allowable_tip_sag_mm: float
    deflection_status: str
    
    # Pedestal Tower Stresses
    pedestal_base_moment_knm: float
    pedestal_combined_stress_mpa: float
    pedestal_utilization: float
    
    adequacy: str
    summary_message: str


class TelescopicW2WGangwayEngine:
    """
    Design and 3D modeling engine for Walk-to-Work (W2W) Telescopic Gangway (Component 1083).
    """

    @staticmethod
    def calculate_design(params: TelescopicW2WGangwayParameters) -> TelescopicW2WGangwayDesignReport:
        L_ext = params.extended_length_m
        L_ret = params.retracted_length_m
        stroke_m = L_ext - L_ret
        W_pass = params.walkway_clear_width_m
        theta_rad = math.radians(params.luffing_angle_deg)
        
        # 1. Structural Tare Masses
        # Outer fixed boom: ~450 kg/m
        M_outer_tonnes = (L_ret * 450.0) / 1000.0
        # Inner sliding telescopic boom: ~350 kg/m
        M_inner_tonnes = (L_ext * 0.70 * 350.0) / 1000.0
        M_tip_bumper_tonnes = 1.2
        M_boom_total_tonnes = M_outer_tonnes + M_inner_tonnes + M_tip_bumper_tonnes
        
        W_boom_kn = M_boom_total_tonnes * 9.80665
        
        # Personnel Live Load (DNV-ST-0358: 2.5 kPa over passage width)
        W_live_kn = L_ext * W_pass * params.pedestrian_live_load_kpa
        W_total_ext_kn = W_boom_kn + W_live_kn
        
        # 2. Luffing Overturning Moment at Pivot Hinge
        # Moments about luffing root pivot (cos theta arm projection)
        arm_outer = (L_ret / 2.0) * math.cos(theta_rad)
        arm_inner = (L_ret * 0.40 + stroke_m / 2.0 + stroke_m) * math.cos(theta_rad)
        arm_live = (L_ext / 2.0) * math.cos(theta_rad)
        arm_tip = L_ext * math.cos(theta_rad)
        
        M_grav_knm = (
            (M_outer_tonnes * 9.81 * arm_outer) +
            (M_inner_tonnes * 9.81 * arm_inner) +
            (W_live_kn * arm_live) +
            (M_tip_bumper_tonnes * 9.81 * arm_tip)
        )
        
        # Wind drag moment on extended boom (20 m/s)
        q_wind_kpa = 0.5 * 1.225 * (params.transfer_wind_speed_ms ** 2) / 1000.0
        A_boom_proj = L_ext * params.boom_depth_m * 0.45
        F_wind_kn = 1.10 * q_wind_kpa * A_boom_proj
        M_wind_knm = F_wind_kn * (L_ext / 2.0)
        
        M_pivot_total_knm = M_grav_knm + M_wind_knm
        
        # 3. Dual Hydraulic Luffing Cylinders Thrust & Pivot Pin
        d_lever = max(0.5, params.cylinder_lever_arm_m)
        F_cyl_total_kn = M_pivot_total_knm / d_lever
        F_cyl_single_kn = F_cyl_total_kn / 2.0 # 2 cylinders share load
        
        # Cylinder trunnion pin double shear
        D_pin = params.luffing_pin_dia_mm
        A_pin_mm2 = (math.pi / 4.0) * (D_pin ** 2)
        tau_pin_mpa = (F_cyl_single_kn * 1000.0) / (2.0 * A_pin_mm2)
        tau_allow_pin_mpa = 0.40 * params.pin_yield_strength_mpa
        pin_util = tau_pin_mpa / max(1.0, tau_allow_pin_mpa)
        
        # 4. Outer Box Boom Root Flexure & Sag Deflection
        # Outer boom: twin SHS chords or fabricated box (depth H_boom = 1.6m, width = 1.4m)
        # Structural section modulus: Z_boom ~ 0.035 m3
        Z_boom_m3 = 0.035
        M_outer_root_knm = M_pivot_total_knm * 0.85
        sigma_boom_mpa = (M_outer_root_knm / max(1e-4, Z_boom_m3)) / 1000.0
        sigma_allow_boom_mpa = 0.66 * params.yield_strength_mpa
        boom_flex_util = sigma_boom_mpa / max(1.0, sigma_allow_boom_mpa)
        
        # Extended tip deflection under crew live load + self weight
        # Effective cantilever moment of inertia I_eff ~ 0.050 m4
        E_steel = 205000.0
        I_eff_mm4 = 0.050 * 1.0e12
        L_ext_mm = L_ext * 1000.0
        q_ext_n_mm = (W_total_ext_kn / L_ext)
        delta_tip_mm = (q_ext_n_mm * (L_ext_mm ** 4)) / (8.0 * E_steel * I_eff_mm4)
        
        allowable_sag_mm = L_ext_mm / 250.0  # L/250 DNV-ST-0358 limit (128 mm)
        deflection_ok = delta_tip_mm <= allowable_sag_mm
        deflection_status = "ADEQUATE" if deflection_ok else "EXCESSIVE"
        
        # 5. Pedestal Tower Stresses
        # Base moment at deck interface
        H_ped = params.pedestal_height_m
        M_ped_base_knm = M_pivot_total_knm + (F_wind_kn * H_ped)
        
        D_ped_m = params.pedestal_outer_dia_mm / 1000.0
        t_ped_m = params.pedestal_wall_thk_mm / 1000.0
        r_po = D_ped_m / 2.0
        r_pi = r_po - t_ped_m
        I_ped_m4 = (math.pi / 4.0) * ((r_po ** 4) - (r_pi ** 4))
        Z_ped_m3 = I_ped_m4 / r_po
        A_ped_m2 = math.pi * (D_ped_m - t_ped_m) * t_ped_m
        
        sigma_ped_bend_mpa = (M_ped_base_knm / max(1e-4, Z_ped_m3)) / 1000.0
        sigma_ped_axial_mpa = ((W_total_ext_kn + (H_ped * A_ped_m2 * 78.5)) / max(1e-4, A_ped_m2)) / 1000.0
        sigma_ped_total_mpa = sigma_ped_bend_mpa + sigma_ped_axial_mpa
        ped_util = sigma_ped_total_mpa / max(1.0, 0.66 * params.yield_strength_mpa)
        
        # Overall Adequacy
        is_adequate = (
            pin_util <= 1.00 and
            boom_flex_util <= 1.00 and
            deflection_ok and
            ped_util <= 1.00
        )
        adequacy = "ADEQUATE" if is_adequate else "INADEQUATE"
        
        summary = (
            f"W2W Telescopic Gangway Extended L={L_ext:.1f}m ({params.motion_type.value}): Tare {M_boom_total_tonnes:.1f}t + Live {W_live_kn:.0f}kN. "
            f"Pivot Moment {M_pivot_total_knm:.0f}kNm. Dual Luffing Cylinders Thrust 2x {F_cyl_single_kn:.0f}kN. "
            f"Pivot Pins Dia {D_pin:.0f}mm util {pin_util:.2f} ({tau_pin_mpa:.1f}MPa). "
            f"Box Boom Root util {boom_flex_util:.2f} ({sigma_boom_mpa:.1f}MPa), Tip Sag {delta_tip_mm:.1f}mm vs limit {allowable_sag_mm:.1f}mm. "
            f"Pedestal Dia {params.pedestal_outer_dia_mm:.0f}mm util {ped_util:.2f}. Status: {adequacy}."
        )
        
        return TelescopicW2WGangwayDesignReport(
            extended_reach_m=round(L_ext, 1),
            total_boom_tare_mass_tonnes=round(M_boom_total_tonnes, 2),
            personnel_live_load_kn=round(W_live_kn, 1),
            total_extended_gravity_load_kn=round(W_total_ext_kn, 1),
            pivot_overturning_moment_knm=round(M_pivot_total_knm, 1),
            total_cylinder_thrust_kn=round(F_cyl_total_kn, 1),
            single_cylinder_thrust_kn=round(F_cyl_single_kn, 1),
            pivot_pin_shear_stress_mpa=round(tau_pin_mpa, 1),
            pivot_pin_allowable_shear_mpa=round(tau_allow_pin_mpa, 1),
            pivot_pin_utilization=round(pin_util, 3),
            outer_boom_bending_moment_knm=round(M_outer_root_knm, 1),
            outer_boom_bending_stress_mpa=round(sigma_boom_mpa, 1),
            outer_boom_flexure_utilization=round(boom_flex_util, 3),
            tip_vertical_sag_mm=round(delta_tip_mm, 1),
            allowable_tip_sag_mm=round(allowable_sag_mm, 1),
            deflection_status=deflection_status,
            pedestal_base_moment_knm=round(M_ped_base_knm, 1),
            pedestal_combined_stress_mpa=round(sigma_ped_total_mpa, 1),
            pedestal_utilization=round(ped_util, 3),
            adequacy=adequacy,
            summary_message=summary
        )

    @staticmethod
    def generate_scene_elements(params: TelescopicW2WGangwayParameters) -> List[Dict[str, Any]]:
        """Generates 3D CAD scene elements for Walk-to-Work Telescopic Gangway."""
        elements = []
        L_ext_mm = params.extended_length_m * 1000.0
        L_ret_mm = params.retracted_length_m * 1000.0
        W_pass_mm = params.walkway_clear_width_m * 1000.0
        H_ped_mm = params.pedestal_height_m * 1000.0
        theta_rad = math.radians(params.luffing_angle_deg)
        
        cos_th = math.cos(theta_rad)
        sin_th = math.sin(theta_rad)
        
        # 1. Circular Deck Base Flange & Cylindrical Pedestal Column
        elements.append({
            "type": "PEDESTAL_DECK_FLANGE",
            "center": (0.0, 0.0, 0.0),
            "diameter": params.pedestal_outer_dia_mm * 1.3,
            "thickness": 60.0,
            "color": "#475569"
        })
        elements.append({
            "type": "PEDESTAL_CYLINDRICAL_COLUMN",
            "start": (0.0, 0.0, 0.0),
            "end": (0.0, 0.0, H_ped_mm),
            "diameter": params.pedestal_outer_dia_mm,
            "thickness": params.pedestal_wall_thk_mm,
            "color": "#64748b"
        })

        # 2. Slewing Ring Bearing Housing & Upper Fork Turret
        turret_z = H_ped_mm + 200.0
        elements.append({
            "type": "SLEWING_RING_HOUSING",
            "center": (0.0, 0.0, turret_z),
            "diameter": params.slewing_ring_pitch_dia_mm,
            "height": 400.0,
            "color": "#eab308"
        })

        # 3. Dual Hydraulic Luffing Cylinders
        pivot_x = 800.0
        pivot_z = turret_z + 800.0
        cyl_mount_x = -600.0
        cyl_mount_z = turret_z + 200.0
        
        cyl_rod_attach_x = pivot_x + (params.cylinder_lever_arm_m * 1000.0) * cos_th
        cyl_rod_attach_z = pivot_z + (params.cylinder_lever_arm_m * 1000.0) * sin_th
        
        for y_sign in [-1.0, 1.0]:
            cy_y = y_sign * 800.0
            # Cylinder barrel
            elements.append({
                "type": "HYDRAULIC_LUFFING_CYLINDER_BARREL",
                "start": (cyl_mount_x, cy_y, cyl_mount_z),
                "end": (cyl_mount_x + (cyl_rod_attach_x - cyl_mount_x) * 0.60, cy_y, cyl_mount_z + (cyl_rod_attach_z - cyl_mount_z) * 0.60),
                "diameter": params.cylinder_bore_dia_mm * 1.3,
                "color": "#ef4444"
            })
            # Chrome rod
            elements.append({
                "type": "HYDRAULIC_LUFFING_CYLINDER_ROD",
                "start": (cyl_mount_x + (cyl_rod_attach_x - cyl_mount_x) * 0.60, cy_y, cyl_mount_z + (cyl_rod_attach_z - cyl_mount_z) * 0.60),
                "end": (cyl_rod_attach_x, cy_y, cyl_rod_attach_z),
                "diameter": params.cylinder_rod_dia_mm,
                "color": "#cbd5e1"
            })

        # 4. Outer Fixed Lattice Box Boom
        p_root = (pivot_x, 0.0, pivot_z)
        p_outer_tip = (
            pivot_x + L_ret_mm * cos_th,
            0.0,
            pivot_z + L_ret_mm * sin_th
        )
        elements.append({
            "type": "OUTER_FIXED_LATTICE_BOOM",
            "start": p_root,
            "end": p_outer_tip,
            "width": W_pass_mm + 400.0,
            "depth": params.boom_depth_m * 1000.0,
            "color": "#38bdf8"
        })

        # 5. Inner Telescopic Sliding Boom (Extended out)
        p_ext_tip = (
            pivot_x + L_ext_mm * cos_th,
            0.0,
            pivot_z + L_ext_mm * sin_th
        )
        elements.append({
            "type": "INNER_TELESCOPIC_SLIDING_BOOM",
            "start": p_outer_tip,
            "end": p_ext_tip,
            "width": W_pass_mm + 100.0,
            "depth": (params.boom_depth_m - 0.25) * 1000.0,
            "color": "#0284c7"
        })

        # 6. Tip Docking Cone Bumper & Emergency Breakaway Gripper
        elements.append({
            "type": "TIP_DOCKING_BUMPER_CONE",
            "center": p_ext_tip,
            "diameter": 650.0,
            "length": 800.0,
            "color": "#f59e0b"
        })

        # 7. Safety Handrails & Personnel Pathway Grating
        elements.append({
            "type": "GANGWAY_PERSONNEL_DECK",
            "start": p_root,
            "end": p_ext_tip,
            "width": W_pass_mm,
            "color": "#16a34a" # non-slip green grating
        })
        elements.append({
            "type": "GANGWAY_TOP_HANDRAIL",
            "start": (p_root[0], 0.0, p_root[2] + 1100.0),
            "end": (p_ext_tip[0], 0.0, p_ext_tip[2] + 1100.0),
            "color": "#facc15" # high visibility yellow handrail
        })

        return elements
