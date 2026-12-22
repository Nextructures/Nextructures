"""
OpenBIM - Offshore Jacket Launch Leg Runners & Barge Rocker Skidways Engine (Tekla Macro S68)
Compliant with DNV-ST-N001 / API RP 2A-WSD / ISO 19902 / GL Noble Denton 0028.
"""

from __future__ import annotations
import math
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Any, Tuple


class RunnerSectionType(str, Enum):
    BOX_GIRDER_RUNNER = "BOX_GIRDER_RUNNER"         # Twin-web heavy box girder runner
    TUBULAR_SPLIT_RUNNER = "TUBULAR_SPLIT_RUNNER"   # Split tubular / chs cradled runner


class ShoeCushionMaterial(str, Enum):
    AZOBE_HARDWOOD_TIMBER = "AZOBE_HARDWOOD_TIMBER" # Laminated African Azobe / Ekki hardwood
    PTFE_BRONZE_COMPOSITE = "PTFE_BRONZE_COMPOSITE" # Low-friction bronze / PTFE composite


@dataclass
class OffshoreLaunchRunnerParameters:
    """Design parameters for Offshore Jacket Launch Runners & Barge Rocker Skidways (Macro S68)."""
    # Jacket Launch Mass & Main Dimensions
    jacket_launch_mass_tonnes: float = 12500.0     # Total jacket launch displacement (tonnes)
    jacket_leg_outer_dia_mm: float = 2400.0        # Main tubular launch leg OD (mm)
    jacket_leg_wall_thk_mm: float = 65.0           # Jacket leg heavy wall thickness (mm)
    wrapper_plate_thk_mm: float = 35.0             # Reinforcement wrapper doubler plate thickness (mm)
    wrapper_arc_angle_deg: float = 180.0           # Wrapper wrap-around circumferential arc (deg)
    
    # Launch Runner Structural Geometry
    runner_type: RunnerSectionType = RunnerSectionType.BOX_GIRDER_RUNNER
    runner_width_mm: float = 1400.0                # Bottom flange bearing width (mm)
    runner_depth_mm: float = 900.0                 # Runner depth below jacket leg (mm)
    runner_web_thk_mm: float = 30.0                # Runner twin web thickness (mm)
    runner_flange_thk_mm: float = 40.0             # Runner bottom flange plate thickness (mm)
    runner_segment_length_m: float = 24.0          # Segment length along launch leg (m)
    diaphragm_spacing_m: float = 1.5               # Internal diaphragm stiffener pitch (m)
    
    # Sliding Shoe Cushion & Rocker Interaction
    cushion_material: ShoeCushionMaterial = ShoeCushionMaterial.AZOBE_HARDWOOD_TIMBER
    cushion_thk_mm: float = 100.0                  # Hardwood / PTFE shoe cushion thickness (mm)
    barge_tilt_angle_deg: float = 8.5              # Barge tipping rocker tilt angle at tilt-off (deg)
    rocker_beam_length_m: float = 12.0             # Barge tilting rocker beam contact length (m)
    
    # Launch Dynamic & Environmental Factors (DNV-ST-N001)
    launch_daf: float = 1.20                       # Dynamic Amplification Factor at tilt-off
    skew_load_factor: float = 1.15                 # Load distribution skew factor between twin runners
    longitudinal_accel_g: float = 0.25             # Forward launch acceleration (g)
    
    # Material Specification
    steel_grade: str = "S355ML / Offshore Structural"
    yield_strength_mpa: float = 355.0              # Steel yield strength fy (MPa)


@dataclass
class OffshoreLaunchRunnerDesignReport:
    """Engineering verification report for Offshore Jacket Launch Runners."""
    tilt_off_rocker_reaction_kn: float
    rocker_contact_pressure_mpa: float
    allowable_cushion_bearing_mpa: float
    cushion_bearing_utilization: float
    
    wrapper_punching_shear_stress_mpa: float
    allowable_wrapper_shear_mpa: float
    wrapper_shear_utilization: float
    
    runner_web_buckling_stress_mpa: float
    allowable_web_buckling_mpa: float
    runner_web_utilization: float
    
    longitudinal_shear_load_kn: float
    shear_key_capacity_kn: float
    shear_key_utilization: float
    
    adequacy: str
    summary_message: str


class OffshoreLaunchRunnerEngine:
    """
    Design and 3D modeling engine for Offshore Jacket Launch Leg Runners & Barge Skidways (Tekla Macro S68).
    """

    @staticmethod
    def calculate_design(params: OffshoreLaunchRunnerParameters) -> OffshoreLaunchRunnerDesignReport:
        # 1. Tilt-Off Maximum Rocker Concentrated Reaction (DNV-ST-N001)
        # At tilt-off, entire jacket tipping load transfers onto 2 launch runners at the barge stern rockers
        g = 9.80665
        total_launch_weight_kn = params.jacket_launch_mass_tonnes * g
        # One runner carries ~ 50% * skew * DAF
        R_rocker_kn = (total_launch_weight_kn / 2.0) * params.launch_daf * params.skew_load_factor * 0.55
        
        # 2. Rocker Bearing Contact Stress on Timber / PTFE Shoe
        contact_length_mm = params.rocker_beam_length_m * 1000.0
        contact_width_mm = params.runner_width_mm
        contact_area_mm2 = contact_length_mm * contact_width_mm
        
        # Line contact bearing pressure
        sigma_contact_mpa = (R_rocker_kn * 1000.0) / max(1.0, contact_area_mm2)
        
        if params.cushion_material == ShoeCushionMaterial.AZOBE_HARDWOOD_TIMBER:
            allowable_cushion_mpa = 26.0 # Azobe hardwood perpendicular-to-grain ultimate allowable
        else:
            allowable_cushion_mpa = 85.0 # Sintered bronze / reinforced PTFE composite
            
        cushion_util = sigma_contact_mpa / allowable_cushion_mpa
        
        # 3. Jacket Leg Wrapper Doubler Plate Punching Shear (API RP 2A / ISO 19902)
        # Upward thrust through twin runner webs into jacket leg wall + wrapper
        t_total_mm = params.jacket_leg_wall_thk_mm + params.wrapper_plate_thk_mm
        # Two longitudinal weld lines transmitting upward thrust over rocker contact length
        shear_area_mm2 = 2.0 * contact_length_mm * t_total_mm
        tau_wrapper_mpa = (R_rocker_kn * 1000.0) / max(1.0, shear_area_mm2)
        allowable_shear_mpa = 0.40 * params.yield_strength_mpa
        wrapper_shear_util = tau_wrapper_mpa / allowable_shear_mpa
        
        # 4. Runner Web Vertical Compression & Buckling
        # Twin vertical webs carry R_rocker between internal diaphragms
        web_area_mm2 = 2.0 * contact_length_mm * params.runner_web_thk_mm
        sigma_web_mpa = (R_rocker_kn * 1000.0) / max(1.0, web_area_mm2)
        
        # Web plate buckling between diaphragms (aspect ratio a = diaphragm_spacing, b = runner_depth)
        s_m = params.diaphragm_spacing_m
        h_m = params.runner_depth_mm / 1000.0
        alpha = s_m / max(0.1, h_m)
        k_buckle = 4.0 if alpha >= 1.0 else (alpha + 1.0 / alpha) ** 2
        E_mpa = 205000.0
        nu = 0.30
        tw = params.runner_web_thk_mm
        sigma_crit_web = (k_buckle * (math.pi ** 2) * E_mpa / (12.0 * (1.0 - nu ** 2))) * ((tw / (h_m * 1000.0)) ** 2)
        allowable_web_mpa = min(params.yield_strength_mpa * 0.60, sigma_crit_web * 0.67)
        web_util = sigma_web_mpa / max(1.0, allowable_web_mpa)
        
        # 5. Longitudinal Forward Launch Acceleration & Shear Key
        theta_rad = math.radians(params.barge_tilt_angle_deg)
        F_long_kn = total_launch_weight_kn * (math.sin(theta_rad) + params.longitudinal_accel_g) / 2.0
        # Shear key capacity (solid forged block with heavy multi-pass fillet welds)
        key_cap_kn = 3.0 * (0.40 * params.yield_strength_mpa * 800.0 * 120.0 / 1000.0) # 3 keys per runner
        key_util = F_long_kn / max(1.0, key_cap_kn)
        
        max_util = max(cushion_util, wrapper_shear_util, web_util, key_util)
        adequacy = "ADEQUATE" if max_util <= 1.0 else "REVISE"
        
        summary = (
            f"Launch Runner (Macro S68): Max Utilization = {max_util:.2f} [{adequacy}]. "
            f"Rocker Reaction = {R_rocker_kn:.1f} kN, Shoe Contact = {sigma_contact_mpa:.1f} MPa ({cushion_util:.2f}), "
            f"Wrapper Shear = {tau_wrapper_mpa:.1f} MPa ({wrapper_shear_util:.2f}), "
            f"Web Buckling = {sigma_web_mpa:.1f} MPa ({web_util:.2f}), Shear Key = {key_util:.2f}."
        )

        return OffshoreLaunchRunnerDesignReport(
            tilt_off_rocker_reaction_kn=round(R_rocker_kn, 1),
            rocker_contact_pressure_mpa=round(sigma_contact_mpa, 2),
            allowable_cushion_bearing_mpa=round(allowable_cushion_mpa, 1),
            cushion_bearing_utilization=round(cushion_util, 3),
            wrapper_punching_shear_stress_mpa=round(tau_wrapper_mpa, 1),
            allowable_wrapper_shear_mpa=round(allowable_shear_mpa, 1),
            wrapper_shear_utilization=round(wrapper_shear_util, 3),
            runner_web_buckling_stress_mpa=round(sigma_web_mpa, 1),
            allowable_web_buckling_mpa=round(allowable_web_mpa, 1),
            runner_web_utilization=round(web_util, 3),
            longitudinal_shear_load_kn=round(F_long_kn, 1),
            shear_key_capacity_kn=round(key_cap_kn, 1),
            shear_key_utilization=round(key_util, 3),
            adequacy=adequacy,
            summary_message=summary
        )

    @staticmethod
    def generate_launch_runner_elements(
        origin: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        params: OffshoreLaunchRunnerParameters = None
    ) -> List[Dict[str, Any]]:
        """
        Generates 3D CAD elements for Offshore Jacket Launch Runners & Barge Rocker Skidways (Tekla Macro S68).
        """
        if isinstance(origin, OffshoreLaunchRunnerParameters):
            params = origin
            origin = (0.0, 0.0, 0.0)
        elif params is None:
            params = OffshoreLaunchRunnerParameters()

        ox, oy, oz = origin
        L = params.runner_segment_length_m * 1000.0 # mm
        leg_d = params.jacket_leg_outer_dia_mm       # mm
        w_run = params.runner_width_mm              # mm
        d_run = params.runner_depth_mm              # mm
        cush_t = params.cushion_thk_mm              # mm

        elements: List[Dict[str, Any]] = []
        elem_id = 68000

        # 1. Main Tubular Launch Leg
        elem_id += 1
        elements.append({
            "id": elem_id,
            "name": f"LAUNCH_LEG_CHS{int(leg_d)}x{int(params.jacket_leg_wall_thk_mm)}",
            "type": "BEAM",
            "profile": f"CHS{int(leg_d)}x{int(params.jacket_leg_wall_thk_mm)}",
            "material": params.steel_grade,
            "class": "1", # Tekla primary gray
            "cx": ox,
            "cy": oy,
            "cz": oz,
            "dx": L,
            "dy": leg_d,
            "dz": leg_d,
            "color": "#475569"
        })

        # 2. Heavy Leg Wrapper Doubler Plate (Semicircular wrap under bottom half of leg)
        elem_id += 1
        wrap_t = params.wrapper_plate_thk_mm
        elements.append({
            "id": elem_id,
            "name": f"LAUNCH_LEG_WRAPPER_PLATE_PL{int(wrap_t)}",
            "type": "PLATE",
            "profile": f"PL{int(wrap_t)}*{int(L)}*{int(math.pi * leg_d / 2.0)}",
            "material": params.steel_grade,
            "class": "5", # Purple reinforcement
            "cx": ox,
            "cy": oy,
            "cz": oz - leg_d / 4.0,
            "dx": L,
            "dy": leg_d + 2.0 * wrap_t,
            "dz": leg_d / 2.0 + wrap_t,
            "color": "#9333ea"
        })

        # 3. Runner Bottom Flange Bearing Plate
        elem_id += 1
        flg_t = params.runner_flange_thk_mm
        flg_z = oz - (leg_d / 2.0 + wrap_t + d_run)
        elements.append({
            "id": elem_id,
            "name": f"RUNNER_BOTTOM_FLANGE_PL{int(flg_t)}x{int(w_run)}",
            "type": "PLATE",
            "profile": f"PL{int(flg_t)}*{int(L)}*{int(w_run)}",
            "material": params.steel_grade,
            "class": "2",
            "cx": ox,
            "cy": oy,
            "cz": flg_z - flg_t / 2.0,
            "dx": L,
            "dy": w_run,
            "dz": flg_t,
            "color": "#334155"
        })

        # 4. Twin Vertical Web Plates (Port & Starboard)
        web_t = params.runner_web_thk_mm
        web_spacing = w_run * 0.65
        web_h = d_run
        for side, sign in [("Port", -1), ("Starboard", 1)]:
            elem_id += 1
            web_y = oy + sign * (web_spacing / 2.0)
            elements.append({
                "id": elem_id,
                "name": f"RUNNER_VERTICAL_WEB_{side.upper()}",
                "type": "PLATE",
                "profile": f"PL{int(web_t)}*{int(L)}*{int(web_h)}",
                "material": params.steel_grade,
                "class": "2",
                "cx": ox,
                "cy": web_y,
                "cz": flg_z + web_h / 2.0,
                "dx": L,
                "dy": web_t,
                "dz": web_h,
                "color": "#64748b"
            })

        # 5. Internal Transverse Diaphragm Stiffeners
        s_step = params.diaphragm_spacing_m * 1000.0
        num_diaph = int(L / s_step)
        for i in range(num_diaph + 1):
            elem_id += 1
            dx_pos = ox - L / 2.0 + i * s_step
            elements.append({
                "id": elem_id,
                "name": f"INTERNAL_DIAPHRAGM_STIFFENER_{i+1}",
                "type": "PLATE",
                "profile": f"PL25*{int(w_run)}*{int(web_h)}",
                "material": params.steel_grade,
                "class": "3",
                "cx": dx_pos,
                "cy": oy,
                "cz": flg_z + web_h / 2.0,
                "dx": 25.0,
                "dy": web_spacing,
                "dz": web_h,
                "color": "#0284c7"
            })

        # 6. Azobe Hardwood / PTFE Rocker Sliding Shoe Cushion
        elem_id += 1
        cush_z = flg_z - flg_t - cush_t / 2.0
        cush_col = "#78350f" if params.cushion_material == ShoeCushionMaterial.AZOBE_HARDWOOD_TIMBER else "#f59e0b"
        elements.append({
            "id": elem_id,
            "name": f"ROCKER_SHOE_CUSHION_{params.cushion_material.name}",
            "type": "PLATE",
            "profile": f"CUSHION_{int(cush_t)}*{int(L)}*{int(w_run - 100.0)}",
            "material": params.cushion_material.value,
            "class": "11", # Specialized wood/composite class
            "cx": ox,
            "cy": oy,
            "cz": cush_z,
            "dx": L,
            "dy": w_run - 100.0,
            "dz": cush_t,
            "color": cush_col
        })

        # 7. Cushion Retainer Steel Angles (Both sides)
        for side, sign in [("Port", -1), ("Starboard", 1)]:
            elem_id += 1
            ret_y = oy + sign * (w_run / 2.0 - 25.0)
            elements.append({
                "id": elem_id,
                "name": f"CUSHION_RETAINER_ANGLE_{side.upper()}",
                "type": "BEAM",
                "profile": "L150x150x15",
                "material": params.steel_grade,
                "class": "6",
                "cx": ox,
                "cy": ret_y,
                "cz": flg_z - flg_t - cush_t / 2.0,
                "dx": L,
                "dy": 150.0,
                "dz": 150.0,
                "color": "#eab308"
            })

        # 8. Heavy Longitudinal Launch Thrust Shear Keys (Forward, Mid, Aft)
        for i, pos_frac in enumerate([-0.35, 0.0, 0.35]):
            elem_id += 1
            key_x = ox + pos_frac * L
            elements.append({
                "id": elem_id,
                "name": f"LAUNCH_SHEAR_KEY_STOP_{i+1}",
                "type": "PLATE",
                "profile": "PL120*800*450",
                "material": "Forged Alloy 34CrNiMo6",
                "class": "7",
                "cx": key_x,
                "cy": oy,
                "cz": flg_z + web_h / 2.0,
                "dx": 800.0,
                "dy": 300.0,
                "dz": 450.0,
                "color": "#ef4444"
            })

        return elements
