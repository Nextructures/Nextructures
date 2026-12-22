"""
OpenBIM - Topside Modular Process Skid Base Frame & Equipment Saddles Engine (Tekla Component 1091)
Compliant with API RP 2A / AISC 360 / DNV-OS-C101 / ISO 19902.
"""

import math
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Any


class SkidSupportType(str, Enum):
    FOUR_POINT_GIMBAL = "FOUR_POINT_GIMBAL"       # 4-point spherical gimbal bearings isolating deck deflection
    THREE_POINT_ISOSTATIC = "THREE_POINT_ISOSTATIC" # 3-point kinematic isostatic mount for FPSO decks
    ELASTOMERIC_PADS = "ELASTOMERIC_PADS"         # Resilient elastomeric vibration isolation pads


@dataclass
class TopsideProcessSkidParameters:
    """Design parameters for Topside Modular Process Skid Base Frame (Component 1091)."""
    # Skid Dimensions & Frame Layout
    skid_length_m: float = 12.0                  # Skid frame overall length (m)
    skid_width_m: float = 4.5                    # Skid frame overall width (m)
    skid_height_m: float = 3.2                   # Skid structure total height (m)
    support_type: SkidSupportType = SkidSupportType.FOUR_POINT_GIMBAL
    support_span_x_m: float = 8.5                # Longitudinal distance between support points (8.5 m)
    
    # Primary Skid Longitudinal Girders (AISC 360 / S355)
    main_girder_depth_mm: float = 762.0          # W30x116 / HEB 700 depth (mm)
    main_girder_flange_w_mm: float = 267.0       # Flange width (mm)
    main_girder_flange_thk_mm: float = 22.0      # Flange thickness (mm)
    main_girder_web_thk_mm: float = 14.5         # Web thickness (mm)
    num_cross_transoms: int = 5                  # Number of transverse floor beams
    
    # Equipment Package Payload (Separator / Compressor)
    equipment_operating_mass_tonnes: float = 55.0 # Operating equipment weight (tonnes)
    equipment_hydrotest_mass_tonnes: float = 80.0 # Full liquid hydrostatic test weight (tonnes)
    equipment_cog_height_m: float = 1.8          # Height of equipment CoG above skid base (m)
    vessel_outer_diameter_mm: float = 1800.0     # Process vessel outer diameter (mm)
    vessel_length_mm: float = 7500.0             # Process vessel length (mm)
    
    # Offshore Floating Vessel Dynamic Accelerations (DNV-OS-C101)
    heave_accel_az_g: float = 0.35               # Vertical dynamic heave acceleration (g)
    transverse_accel_ay_g: float = 0.30          # Lateral roll / sway acceleration (g)
    longitudinal_accel_ax_g: float = 0.20        # Longitudinal pitch / surge acceleration (g)
    deck_deflection_hog_mm: float = 25.0         # Platform deck relative hogging/sagging deflection (mm)
    
    # Material Specification
    steel_grade: str = "S355ML / Offshore Structural"
    yield_strength_mpa: float = 355.0            # Yield strength fy (MPa)


@dataclass
class TopsideProcessSkidDesignReport:
    """API RP 2A & DNV-OS-C101 skid frame structural verification report."""
    skid_structural_mass_tonnes: float
    total_operating_mass_tonnes: float
    factored_dynamic_vertical_load_kn: float
    factored_dynamic_lateral_force_kn: float
    
    # Longitudinal Skid Girder Stresses
    max_bending_moment_vertical_knm: float
    max_bending_moment_lateral_knm: float
    girder_bending_stress_vertical_mpa: float
    girder_bending_stress_lateral_mpa: float
    girder_biaxial_interaction_ratio: float
    
    # Skid Frame Deflection
    midspan_deflection_hydrotest_mm: float
    allowable_deflection_mm: float
    deflection_status: str
    
    # Gimbal Support Bearings
    max_support_reaction_kn: float
    gimbal_bearing_contact_stress_mpa: float
    bearing_utilization: float
    
    adequacy: str
    summary_message: str


class TopsideProcessSkidEngine:
    """
    Design and 3D modeling engine for Topside Modular Process Skid Base Frame (Component 1091).
    """

    @staticmethod
    def calculate_design(params: TopsideProcessSkidParameters) -> TopsideProcessSkidDesignReport:
        L = params.skid_length_m
        W = params.skid_width_m
        
        # 1. Skid Frame Steel Mass
        d_g_m = params.main_girder_depth_mm / 1000.0
        bf_m = params.main_girder_flange_w_mm / 1000.0
        tf_m = params.main_girder_flange_thk_mm / 1000.0
        tw_m = params.main_girder_web_thk_mm / 1000.0
        
        A_girder_m2 = 2.0 * (bf_m * tf_m) + ((d_g_m - 2.0 * tf_m) * tw_m)
        vol_long_m3 = 2.0 * A_girder_m2 * L
        vol_trans_m3 = params.num_cross_transoms * (A_girder_m2 * 0.60) * W
        vol_drip_pan_m3 = L * W * 0.006 # 6mm drip pan plate
        
        M_skid_steel_tonnes = (vol_long_m3 + vol_trans_m3 + vol_drip_pan_m3) * 7.85 + 2.5 # equipment cradles & brackets
        M_total_op_tonnes = M_skid_steel_tonnes + params.equipment_operating_mass_tonnes
        M_total_test_tonnes = M_skid_steel_tonnes + params.equipment_hydrotest_mass_tonnes
        
        # 2. Factored Dynamic Forces (DNV-OS-C101 / API RP 2A)
        # Vertical load under heave
        F_vert_dyn_kn = M_total_test_tonnes * 9.80665 * (1.0 + params.heave_accel_az_g)
        # Lateral load under roll / sway
        F_lat_dyn_kn = M_total_op_tonnes * 9.80665 * params.transverse_accel_ay_g
        
        # 3. Longitudinal Skid Girder Bending Stresses
        # Supported on longitudinal span L_span
        L_span = params.support_span_x_m
        # Two main longitudinal girders share load
        q_vert_per_girder_kn_m = F_vert_dyn_kn / (2.0 * L)
        M_vert_knm = (q_vert_per_girder_kn_m * (L_span ** 2)) / 8.0
        
        # Lateral bending from transverse inertia force acting at equipment CoG height
        H_cog = params.equipment_cog_height_m
        M_overturn_knm = F_lat_dyn_kn * H_cog
        delta_vert_couple_kn = M_overturn_knm / max(1.0, W)
        
        # Lateral shear distribution to skid girders
        q_lat_per_girder_kn_m = F_lat_dyn_kn / (2.0 * L)
        M_lat_knm = (q_lat_per_girder_kn_m * (L_span ** 2)) / 8.0
        
        # Section Moduli (Major x-x and Minor y-y axes)
        I_xx_m4 = (bf_m * (d_g_m ** 3) / 12.0) - ((bf_m - tw_m) * ((d_g_m - 2.0 * tf_m) ** 3) / 12.0)
        Z_xx_m3 = I_xx_m4 / (d_g_m / 2.0)
        
        I_yy_m4 = 2.0 * (tf_m * (bf_m ** 3) / 12.0) + ((d_g_m - 2.0 * tf_m) * (tw_m ** 3) / 12.0)
        Z_yy_m3 = I_yy_m4 / (bf_m / 2.0)
        
        sigma_vx_mpa = (M_vert_knm / max(1e-6, Z_xx_m3)) / 1000.0
        sigma_ly_mpa = (M_lat_knm / max(1e-6, Z_yy_m3)) / 1000.0
        
        fy = params.yield_strength_mpa
        f_allow_major_mpa = 0.66 * fy
        f_allow_minor_mpa = 0.75 * fy
        
        # AISC Biaxial interaction: (sigma_x / F_ax) + (sigma_y / F_ay) <= 1.00
        interaction = (sigma_vx_mpa / max(1.0, f_allow_major_mpa)) + (sigma_ly_mpa / max(1.0, f_allow_minor_mpa))
        
        # 4. Deflection under Hydrostatic Test Condition
        E_steel = 205000.0  # MPa
        I_xx_mm4 = I_xx_m4 * 1.0e12
        q_n_mm = (q_vert_per_girder_kn_m)
        L_span_mm = L_span * 1000.0
        delta_mid_mm = (5.0 * q_n_mm * (L_span_mm ** 4)) / (384.0 * E_steel * I_xx_mm4)
        
        allowable_deflection_mm = L_span_mm / 450.0  # L/450 limit for equipment skids (22.2 mm)
        deflection_ok = delta_mid_mm <= allowable_deflection_mm
        deflection_status = "ADEQUATE" if deflection_ok else "EXCESSIVE"
        
        # 5. Support Gimbal Bearings
        N_supp = 4 if params.support_type != SkidSupportType.THREE_POINT_ISOSTATIC else 3
        R_max_kn = (F_vert_dyn_kn / float(N_supp)) + (delta_vert_couple_kn / 2.0)
        
        # Spherical gimbal bearing contact diameter 250 mm
        D_gimbal_mm = 250.0
        A_bear_mm2 = (math.pi / 4.0) * (D_gimbal_mm ** 2)
        sigma_bear_mpa = (R_max_kn * 1000.0) / max(1.0, A_bear_mm2)
        f_allow_bear_mpa = 25.0  # MPa allowable contact pressure on bronze/PTFE spherical disc
        bear_util = sigma_bear_mpa / f_allow_bear_mpa
        
        # Overall Adequacy
        is_adequate = (
            interaction <= 1.00 and
            deflection_ok and
            bear_util <= 1.00
        )
        adequacy = "ADEQUATE" if is_adequate else "INADEQUATE"
        
        summary = (
            f"Topside Process Skid L={L:.1f}m x W={W:.1f}m: Mass {M_total_op_tonnes:.1f}t (Test {M_total_test_tonnes:.1f}t). "
            f"DNV Dynamic Load Vert {F_vert_dyn_kn:.0f}kN (+{params.heave_accel_az_g:.2f}g), Lat {F_lat_dyn_kn:.0f}kN (+{params.transverse_accel_ay_g:.2f}g). "
            f"Main Girders W{params.main_girder_depth_mm/25.4:.0f} Biaxial Interaction {interaction:.2f} (svx={sigma_vx_mpa:.1f}MPa, sly={sigma_ly_mpa:.1f}MPa). "
            f"Midspan Sag {delta_mid_mm:.1f}mm vs limit {allowable_deflection_mm:.1f}mm. "
            f"Gimbal Bearings ({N_supp}x) R={R_max_kn:.0f}kN util {bear_util:.2f} ({sigma_bear_mpa:.1f}MPa). Status: {adequacy}."
        )
        
        return TopsideProcessSkidDesignReport(
            skid_structural_mass_tonnes=round(M_skid_steel_tonnes, 1),
            total_operating_mass_tonnes=round(M_total_op_tonnes, 1),
            factored_dynamic_vertical_load_kn=round(F_vert_dyn_kn, 1),
            factored_dynamic_lateral_force_kn=round(F_lat_dyn_kn, 1),
            max_bending_moment_vertical_knm=round(M_vert_knm, 1),
            max_bending_moment_lateral_knm=round(M_lat_knm, 1),
            girder_bending_stress_vertical_mpa=round(sigma_vx_mpa, 1),
            girder_bending_stress_lateral_mpa=round(sigma_ly_mpa, 1),
            girder_biaxial_interaction_ratio=round(interaction, 3),
            midspan_deflection_hydrotest_mm=round(delta_mid_mm, 1),
            allowable_deflection_mm=round(allowable_deflection_mm, 1),
            deflection_status=deflection_status,
            max_support_reaction_kn=round(R_max_kn, 1),
            gimbal_bearing_contact_stress_mpa=round(sigma_bear_mpa, 2),
            bearing_utilization=round(bear_util, 3),
            adequacy=adequacy,
            summary_message=summary
        )

    @staticmethod
    def generate_scene_elements(params: TopsideProcessSkidParameters) -> List[Dict[str, Any]]:
        """Generates 3D CAD scene elements for Topside Modular Process Skid Base Frame."""
        elements = []
        L_mm = params.skid_length_m * 1000.0
        W_mm = params.skid_width_m * 1000.0
        H_g_mm = params.main_girder_depth_mm
        span_x_mm = params.support_span_x_m * 1000.0
        
        # 1. 4 Corner Spherical Gimbal Bearings
        supp_xs = [-span_x_mm / 2.0, span_x_mm / 2.0]
        supp_ys = [-W_mm / 2.0, W_mm / 2.0]
        
        for sx in supp_xs:
            for sy in supp_ys:
                elements.append({
                    "type": "SKID_GIMBAL_SUPPORT_BEARING",
                    "position": (sx, sy, -150.0),
                    "diameter": 250.0,
                    "height": 150.0,
                    "color": "#ef4444"
                })

        # 2. Main Longitudinal Perimeter Girders (Left & Right)
        for side, sy in [("LEFT", -W_mm / 2.0), ("RIGHT", W_mm / 2.0)]:
            elements.append({
                "type": "SKID_LONGITUDINAL_GIRDER",
                "side": side,
                "start": (-L_mm / 2.0, sy, 0.0),
                "end": (L_mm / 2.0, sy, 0.0),
                "depth": H_g_mm,
                "flange_width": params.main_girder_flange_w_mm,
                "color": "#38bdf8"
            })

        # 3. Transverse Floor Transoms & Equipment Saddles
        N_trans = max(2, params.num_cross_transoms)
        dx_trans = L_mm / max(1, N_trans - 1)
        
        for t in range(N_trans):
            tx = -L_mm / 2.0 + t * dx_trans
            elements.append({
                "type": "SKID_TRANSVERSE_TRANSOM",
                "index": t + 1,
                "start": (tx, -W_mm / 2.0, 0.0),
                "end": (tx, W_mm / 2.0, 0.0),
                "depth": H_g_mm * 0.75,
                "color": "#0ea5e9"
            })

        # 4. Galvanized Drip Pan Floor Plate with 100mm Bund Wall
        elements.append({
            "type": "SKID_DRIP_PAN_PLATE",
            "center": (0.0, 0.0, -H_g_mm / 2.0 + 10.0),
            "length": L_mm,
            "width": W_mm,
            "thickness": 6.0,
            "color": "#94a3b8"
        })

        # 5. Process Vessel & Saddles (Horizontal Separator Cylinder)
        D_vess = params.vessel_outer_diameter_mm
        L_vess = params.vessel_length_mm
        vess_z = H_g_mm / 2.0 + D_vess / 2.0 + 150.0
        
        elements.append({
            "type": "PROCESS_VESSEL_CYLINDER",
            "center": (0.0, 0.0, vess_z),
            "diameter": D_vess,
            "length": L_vess,
            "color": "#0284c7"
        })

        # Vessel Saddles (2 heavy cradles)
        for s_sign in [-1.0, 1.0]:
            sx = s_sign * (L_vess * 0.30)
            elements.append({
                "type": "PROCESS_VESSEL_SADDLE",
                "center": (sx, 0.0, vess_z - D_vess / 2.0),
                "width": W_mm * 0.65,
                "thickness": 35.0,
                "color": "#f59e0b"
            })

        # 6. Skid Corner Heavy Lifting Pad-Eyes (4x for crane lifting)
        for lx in [-L_mm / 2.0 + 200.0, L_mm / 2.0 - 200.0]:
            for ly in [-W_mm / 2.0, W_mm / 2.0]:
                elements.append({
                    "type": "SKID_CORNER_LIFTING_PADEYE",
                    "position": (lx, ly, H_g_mm / 2.0 + 80.0),
                    "thickness": 50.0,
                    "hole_diameter": 95.0,
                    "color": "#eab308"
                })

        return elements
