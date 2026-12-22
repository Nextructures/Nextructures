"""
OpenBIM - Offshore Heavy Lift Modular Trunnion & Pad-Eye Engine (Tekla Macro S92)
Compliant with DNV-ST-N001 / ISO 19901-6 / Noble Denton 0027/ND / AISC 360.
"""

import math
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Any


class LiftPointType(str, Enum):
    TUBULAR_TRUNNION = "TUBULAR_TRUNNION"     # Heavy tubular trunnion with keeper plate for cable grommets
    FABRICATED_PAD_EYE = "FABRICATED_PAD_EYE" # Heavy plate pad-eye with cheek doubler plates for shackles


@dataclass
class OffshoreLiftingTrunnionParameters:
    """Design parameters for Offshore Heavy Lift Trunnion & Pad-Eye (Macro S92)."""
    # Module Lift Characteristics (DNV-ST-N001)
    module_weight_tonnes: float = 1200.0         # Total topside module dry mass (tonnes)
    num_lift_points: int = 4                     # 4-point primary lift configuration
    sling_angle_deg: float = 60.0                # Sling angle from horizontal (60\u00b0)
    lift_point_type: LiftPointType = LiftPointType.TUBULAR_TRUNNION
    
    # DNV-ST-N001 Safety Factors
    dynamic_amplification_factor_daf: float = 1.30 # DAF for offshore crane vessel lift
    sling_skew_factor_skf: float = 1.10          # SKF for sling length mismatch
    tilt_factor_tf: float = 1.05                 # Center of gravity shift factor
    consequence_factor_cof: float = 1.30         # Lift point critical consequence factor
    
    # Tubular Trunnion Geometry
    trunnion_outer_dia_mm: float = 711.0         # 28" OD heavy forged trunnion (mm)
    trunnion_wall_thk_mm: float = 50.0           # Trunnion wall thickness (mm)
    trunnion_length_mm: float = 650.0            # Trunnion projection length (mm)
    sling_bearing_width_mm: float = 220.0        # Cable grommet sling bearing width (mm)
    keeper_plate_dia_mm: float = 1050.0          # Keeper / guide plate diameter (mm)
    keeper_plate_thk_mm: float = 35.0            # Keeper plate thickness (mm)
    num_internal_diaphragms: int = 2             # Ring stiffener diaphragms inside trunnion
    
    # Alternative Fabricated Pad-Eye Geometry
    padeye_main_plate_thk_mm: float = 80.0       # Main plate thickness (mm)
    padeye_cheek_plate_thk_mm: float = 40.0      # Cheek doubler plate thickness each side (mm)
    padeye_pin_hole_dia_mm: float = 185.0        # Shackle pin hole diameter (mm)
    padeye_outer_radius_mm: float = 320.0        # Pad-eye outer edge radius (mm)
    
    # Material Specification
    steel_grade: str = "S460ML / Forged Alloy"   # High-strength quenched & tempered offshore steel
    yield_strength_mpa: float = 460.0            # Yield strength fy (MPa)


@dataclass
class OffshoreLiftingTrunnionDesignReport:
    """DNV-ST-N001 & ISO 19901-6 heavy lift engineering report."""
    static_sling_load_kn: float
    total_safety_factor: float
    factored_design_lift_load_kn: float
    sling_bearing_distance_mm: float
    
    # Trunnion Barrel Stresses
    trunnion_bending_moment_knm: float
    trunnion_bending_stress_mpa: float
    trunnion_shear_stress_mpa: float
    trunnion_von_mises_stress_mpa: float
    trunnion_allowable_stress_mpa: float
    trunnion_stress_utilization: float
    
    # Grommet Sling Contact Bearing
    sling_contact_bearing_stress_mpa: float
    sling_bearing_utilization: float
    
    # Pad-Eye Pin Hole Checks (if Pad-Eye)
    hole_bearing_stress_mpa: float
    tearout_shear_stress_mpa: float
    tearout_utilization: float
    
    adequacy: str
    summary_message: str


class OffshoreLiftingTrunnionEngine:
    """
    Design and 3D modeling engine for Offshore Heavy Lift Trunnion & Pad-Eye (Macro S92).
    """

    @staticmethod
    def calculate_design(params: OffshoreLiftingTrunnionParameters) -> OffshoreLiftingTrunnionDesignReport:
        # 1. Lift Loads & DNV Safety Factors
        W_total_kn = params.module_weight_tonnes * 9.80665
        theta_rad = math.radians(params.sling_angle_deg)
        N_pts = max(2, params.num_lift_points)
        
        # Nominal static load per sling
        P_static_sling_kn = W_total_kn / (float(N_pts) * math.sin(theta_rad))
        
        # Combined DNV-ST-N001 factor
        total_sf = (
            params.dynamic_amplification_factor_daf *
            params.sling_skew_factor_skf *
            params.tilt_factor_tf *
            params.consequence_factor_cof
        )
        F_design_kn = P_static_sling_kn * total_sf
        
        fy = params.yield_strength_mpa
        allowable_vm_mpa = 0.85 * fy # DNV allowable Von Mises under factored lift
        
        # 2. Tubular Trunnion Calculations
        D_tr = params.trunnion_outer_dia_mm
        t_tr = params.trunnion_wall_thk_mm
        w_sling = params.sling_bearing_width_mm
        
        # Sling bearing centroid: positioned adjacent to column wrapper plate with 60mm clear
        a_arm_mm = 60.0 + (w_sling / 2.0)
        M_tr_knm = (F_design_kn * a_arm_mm) / 1000.0
        
        # Section modulus of trunnion barrel
        r_o = D_tr / 2.0
        r_i = r_o - t_tr
        I_tr_mm4 = (math.pi / 4.0) * ((r_o ** 4) - (r_i ** 4))
        Z_tr_mm3 = I_tr_mm4 / r_o
        A_tr_mm2 = math.pi * (D_tr - t_tr) * t_tr
        
        sigma_b_mpa = (M_tr_knm * 1.0e6) / max(1.0, Z_tr_mm3)
        # Transverse shear in circular tubular barrel
        tau_tr_mpa = (2.0 * F_design_kn * 1000.0) / max(1.0, A_tr_mm2)
        
        # Von Mises combined stress
        vm_tr_mpa = math.sqrt((sigma_b_mpa ** 2) + 3.0 * (tau_tr_mpa ** 2))
        tr_util = vm_tr_mpa / max(1.0, allowable_vm_mpa)
        
        # Grommet sling contact bearing stress
        sigma_bear_mpa = (F_design_kn * 1000.0) / (D_tr * w_sling)
        bear_util = sigma_bear_mpa / (0.90 * fy)
        
        # 3. Pad-Eye Hole Bearing & Tearout (for Pad-Eye configuration)
        t_eff_mm = params.padeye_main_plate_thk_mm + 2.0 * params.padeye_cheek_plate_thk_mm
        D_hole = params.padeye_pin_hole_dia_mm
        R_out = params.padeye_outer_radius_mm
        
        # Contact bearing on shackle pin
        sigma_hole_mpa = (F_design_kn * 1000.0) / max(1.0, D_hole * t_eff_mm)
        # Tearout shear along two shear planes
        A_tearout_mm2 = 2.0 * (R_out - D_hole / 2.0) * t_eff_mm
        tau_tearout_mpa = (F_design_kn * 1000.0) / max(1.0, A_tearout_mm2)
        tearout_util = tau_tearout_mpa / (0.40 * fy)
        
        governing_util = tr_util if params.lift_point_type == LiftPointType.TUBULAR_TRUNNION else max(tearout_util, sigma_hole_mpa / (0.90 * fy))
        is_adequate = governing_util <= 1.00
        adequacy = "ADEQUATE" if is_adequate else "INADEQUATE"
        
        summary = (
            f"Offshore Lift Trunnion ({params.lift_point_type.value}): Module {params.module_weight_tonnes:.0f}t @ {params.sling_angle_deg:.0f} deg. "
            f"DNV Factors (DAF {params.dynamic_amplification_factor_daf:.2f} x SKF {params.sling_skew_factor_skf:.2f} x TF {params.tilt_factor_tf:.2f} x CoF {params.consequence_factor_cof:.2f}) = {total_sf:.2f}. "
            f"Design Sling Load {F_design_kn:.0f}kN. Trunnion Dia {D_tr:.0f}x{t_tr:.0f}mm: M={M_tr_knm:.0f}kNm, Von Mises {vm_tr_mpa:.1f}MPa (util {tr_util:.2f}). "
            f"Grommet Bearing {sigma_bear_mpa:.1f}MPa (util {bear_util:.2f}). Status: {adequacy}."
        )
        
        return OffshoreLiftingTrunnionDesignReport(
            static_sling_load_kn=round(P_static_sling_kn, 1),
            total_safety_factor=round(total_sf, 3),
            factored_design_lift_load_kn=round(F_design_kn, 1),
            sling_bearing_distance_mm=round(a_arm_mm, 1),
            trunnion_bending_moment_knm=round(M_tr_knm, 1),
            trunnion_bending_stress_mpa=round(sigma_b_mpa, 1),
            trunnion_shear_stress_mpa=round(tau_tr_mpa, 1),
            trunnion_von_mises_stress_mpa=round(vm_tr_mpa, 1),
            trunnion_allowable_stress_mpa=round(allowable_vm_mpa, 1),
            trunnion_stress_utilization=round(tr_util, 3),
            sling_contact_bearing_stress_mpa=round(sigma_bear_mpa, 1),
            sling_bearing_utilization=round(bear_util, 3),
            hole_bearing_stress_mpa=round(sigma_hole_mpa, 1),
            tearout_shear_stress_mpa=round(tau_tearout_mpa, 1),
            tearout_utilization=round(tearout_util, 3),
            adequacy=adequacy,
            summary_message=summary
        )

    @staticmethod
    def generate_scene_elements(params: OffshoreLiftingTrunnionParameters) -> List[Dict[str, Any]]:
        """Generates 3D CAD scene elements for Offshore Lifting Trunnion / Pad-Eye."""
        elements = []
        D_tr = params.trunnion_outer_dia_mm
        t_tr = params.trunnion_wall_thk_mm
        L_tr = params.trunnion_length_mm
        D_kp = params.keeper_plate_dia_mm
        t_kp = params.keeper_plate_thk_mm
        
        # 1. Module Column Interface Wrapper Backing Plate
        wrap_w = D_tr * 1.8
        wrap_h = D_tr * 2.2
        elements.append({
            "type": "TRUNNION_WRAPPER_REINFORCEMENT_PLATE",
            "center": (0.0, 0.0, 0.0),
            "width": wrap_w,
            "height": wrap_h,
            "thickness": 40.0,
            "color": "#64748b"
        })

        # 2. Horizontal Tubular Trunnion Barrel
        elements.append({
            "type": "TRUNNION_TUBULAR_BARREL",
            "start": (0.0, 0.0, 0.0),
            "end": (L_tr, 0.0, 0.0),
            "outer_diameter": D_tr,
            "wall_thickness": t_tr,
            "color": "#38bdf8"
        })

        # 3. Outer Circular Keeper Guide Plate (prevents sling slipping off)
        elements.append({
            "type": "TRUNNION_KEEPER_PLATE",
            "center": (L_tr + t_kp / 2.0, 0.0, 0.0),
            "diameter": D_kp,
            "thickness": t_kp,
            "color": "#0284c7"
        })

        # 4. Internal Ring Diaphragm Stiffeners
        N_diaph = max(1, params.num_internal_diaphragms)
        for d in range(N_diaph):
            pos_x = (L_tr / (N_diaph + 1)) * (d + 1)
            elements.append({
                "type": "INTERNAL_RING_DIAPHRAGM",
                "center": (pos_x, 0.0, 0.0),
                "outer_diameter": D_tr - 2.0 * t_tr,
                "hole_diameter": (D_tr - 2.0 * t_tr) * 0.40,
                "thickness": 25.0,
                "color": "#0ea5e9"
            })

        # 5. Fabricated Pad-Eye Elements (Twin Cheek Plates & Pin Hole)
        t_main = params.padeye_main_plate_thk_mm
        t_chk = params.padeye_cheek_plate_thk_mm
        elements.append({
            "type": "PADEYE_MAIN_PLATE",
            "position": (0.0, 0.0, D_tr * 0.80),
            "thickness": t_main,
            "outer_radius": params.padeye_outer_radius_mm,
            "pin_hole_diameter": params.padeye_pin_hole_dia_mm,
            "color": "#f59e0b"
        })
        for side in [-1.0, 1.0]:
            elements.append({
                "type": "PADEYE_CHEEK_PLATE",
                "side": "LEFT" if side < 0 else "RIGHT",
                "offset_y": side * (t_main / 2.0 + t_chk / 2.0),
                "position": (0.0, side * (t_main / 2.0 + t_chk / 2.0), D_tr * 0.80),
                "thickness": t_chk,
                "diameter": params.padeye_pin_hole_dia_mm * 1.8,
                "pin_hole_diameter": params.padeye_pin_hole_dia_mm,
                "color": "#d97706"
            })

        # 6. Wire Rope Grommet Sling Loop Outline (Ghost / Reference)
        sling_ang_rad = math.radians(params.sling_angle_deg)
        sling_len = 3000.0
        sling_end = (
            L_tr * 0.55 + sling_len * math.cos(sling_ang_rad),
            0.0,
            sling_len * math.sin(sling_ang_rad)
        )
        elements.append({
            "type": "LIFTING_SLING_GROMMET_GHOST",
            "start": (L_tr * 0.55, 0.0, 0.0),
            "end": sling_end,
            "diameter": 180.0,
            "color": "#22c55e"
        })

        return elements
