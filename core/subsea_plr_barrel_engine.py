"""
core/subsea_plr_barrel_engine.py

Design and 3D modeling engine for Subsea Pipeline Pig Launcher / Receiver (PLR)
Barrel & Quick-Opening Closure Skid (Tekla Component 1076).
Compliant with ASME B31.8 Chapter VIII, ASME BPVC Section VIII Div 1, and ISO 13628-15.
"""

import math
from dataclasses import dataclass
from enum import Enum
from typing import List, Dict, Any, Tuple, Optional


class PlrTrapType(str, Enum):
    PIG_LAUNCHER = "PIG_LAUNCHER"     # Subsea Pig Launcher (flow pushing pig into line)
    PIG_RECEIVER = "PIG_RECEIVER"     # Subsea Pig Receiver (flow receiving pig from line)


class ClosureDoorType(str, Enum):
    CLAMP_RING_QUICK_OPENING = "CLAMP_RING_QUICK_OPENING" # Segmented locking clamp ring door
    THREADED_BREECH_LOCK = "THREADED_BREECH_LOCK"         # Rotating breech-lock threaded door


@dataclass
class SubseaPlrBarrelParameters:
    """Design parameters for Subsea Pipeline Pig Launcher / Receiver (Component 1076)."""
    # Trap Configuration
    trap_type: PlrTrapType = PlrTrapType.PIG_LAUNCHER
    closure_type: ClosureDoorType = ClosureDoorType.CLAMP_RING_QUICK_OPENING
    
    # Pressure Barrel Geometry
    major_barrel_od_mm: float = 762.0              # Oversized major barrel OD (30", mm)
    major_barrel_wall_thk_mm: float = 40.0         # Major barrel wall thickness (mm)
    major_barrel_length_m: float = 4.5             # Major barrel loading chamber length (m)
    minor_barrel_od_mm: float = 610.0              # Nominal pipeline minor barrel OD (24", mm)
    minor_barrel_wall_thk_mm: float = 28.0         # Minor barrel wall thickness (mm)
    minor_barrel_length_m: float = 3.0             # Minor barrel length (m)
    corrosion_allowance_mm: float = 3.0            # Internal corrosion allowance CA (mm)
    
    # Internal Pressure & Design Factors (ASME B31.8 / BPVC VIII)
    design_pressure_mpa: float = 25.0              # Internal design pressure (250 bar / 25.0 MPa)
    design_factor: float = 0.60                    # ASME B31.8 offshore design factor F
    
    # Kicker & Equalization Piping
    kicker_line_od_mm: float = 219.1               # 8" Kicker line outer diameter (mm)
    kicker_line_wall_mm: float = 18.0              # Kicker line wall thickness (mm)
    has_subsea_valves: bool = True                 # Include dual ROV-operated ball valves
    
    # Structural Skid & Mudmat Base
    skid_length_m: float = 9.5                     # Overall structural skid length (m)
    skid_width_m: float = 3.6                      # Overall structural skid width (m)
    skid_height_m: float = 2.8                     # Overall structural skid height (m)
    sliding_saddle_clearance_stroke_mm: float = 100.0 # Thermal expansion sliding stroke (mm)
    dry_mass_tonnes: float = 38.0                  # Total dry mass of PLR skid assembly (tonnes)
    seabed_allowable_bearing_kpa: float = 65.0     # Seabed soil allowable bearing capacity (kPa)
    mudmat_skirt_depth_mm: float = 300.0           # Anti-scour penetration skirt depth (mm)
    
    # Material Specification
    steel_grade: str = "API 5L X65 / S355ML"
    yield_strength_mpa: float = 450.0              # Barrel yield strength fy (MPa, X65)
    skid_yield_strength_mpa: float = 355.0         # Structural skid steel yield fy (MPa, S355)


@dataclass
class SubseaPlrBarrelDesignReport:
    """Engineering verification report for Subsea Pipeline Pig Launcher / Receiver."""
    major_barrel_hoop_stress_mpa: float
    allowable_hoop_stress_mpa: float
    major_barrel_hoop_utilization: float
    
    required_barrel_wall_mm: float
    actual_corroded_wall_mm: float
    
    closure_end_thrust_kn: float
    closure_clamp_stress_mpa: float
    allowable_clamp_stress_mpa: float
    closure_clamp_utilization: float
    
    submerged_weight_kn: float
    soil_bearing_pressure_kpa: float
    soil_bearing_utilization: float
    
    thermal_sliding_resistance_kn: float
    
    adequacy: str
    summary_message: str


class SubseaPlrBarrelEngine:
    """
    Design and 3D modeling engine for Subsea Pipeline Pig Launcher / Receiver (Component 1076).
    """

    @staticmethod
    def calculate_design(params: SubseaPlrBarrelParameters) -> SubseaPlrBarrelDesignReport:
        fy_pipe = params.yield_strength_mpa
        fy_skid = params.skid_yield_strength_mpa
        p = params.design_pressure_mpa
        ca = params.corrosion_allowance_mm
        
        # 1. Major Barrel Internal Pressure Hoop Stress (ASME B31.8 / BPVC VIII Div 1)
        # S_allow = F * E * fy (E = 1.0)
        s_allow = params.design_factor * fy_pipe
        d_maj_od = params.major_barrel_od_mm
        t_maj = params.major_barrel_wall_thk_mm
        t_corr = t_maj - ca
        r_i = (d_maj_od / 2.0) - t_maj
        
        # Required wall thickness per ASME Sec VIII Div 1: t_req = (P * R_i) / (S * E - 0.6 * P) + CA
        denom = (s_allow - 0.60 * p)
        t_req = ((p * r_i) / max(1.0, denom)) + ca
        
        # Mean diameter formula hoop stress: sigma_h = P * (D_od - t_corr) / (2 * t_corr)
        sigma_hoop = (p * (d_maj_od - t_corr)) / (2.0 * max(1.0, t_corr))
        util_hoop = sigma_hoop / s_allow if s_allow > 0 else 1.0
        
        # 2. Quick-Opening Closure End Thrust & Clamp Ring Stress
        # Axial end thrust F_end = P * (pi / 4) * D_maj_inner^2
        d_inner = d_maj_od - 2.0 * t_maj
        a_inner_mm2 = (math.pi / 4.0) * (d_inner ** 2)
        f_end_n = p * a_inner_mm2
        f_end_kn = f_end_n / 1000.0
        
        # Clamp ring effective shear area A_clamp ~ pi * D_inner * t_clamp (assume t_clamp = 55 mm)
        t_clamp_eff = 55.0
        a_clamp_mm2 = math.pi * d_inner * t_clamp_eff
        tau_clamp = f_end_n / max(1.0, a_clamp_mm2)
        allow_clamp = 0.50 * fy_pipe  # Shear allowable
        util_clamp = tau_clamp / allow_clamp if allow_clamp > 0 else 1.0
        
        # 3. Submerged Weight & Seabed Mudmat Bearing
        # Submerged weight W' ~ 0.85 * Dry Weight (steel displacement in seawater)
        w_dry_kn = params.dry_mass_tonnes * 9.80665
        w_sub_kn = w_dry_kn * 0.85
        
        skid_l = params.skid_length_m
        skid_w = params.skid_width_m
        mat_area_m2 = (skid_l * skid_w) * 0.70  # Effective mudmat footprint
        q_bearing_kpa = w_sub_kn / max(1.0, mat_area_m2)
        q_allow = params.seabed_allowable_bearing_kpa
        util_bearing = q_bearing_kpa / q_allow if q_allow > 0 else 1.0
        
        # 4. Thermal Sliding Resistance on PTFE Cradles
        # mu_ptfe ~ 0.08
        mu_ptfe = 0.08
        f_slide_kn = w_sub_kn * mu_ptfe
        
        # Overall Adequacy
        max_util = max(util_hoop, util_clamp, util_bearing)
        adequate = max_util <= 1.00 and (t_corr >= (t_req - ca))
        adequacy_str = "ADEQUATE" if adequate else "INADEQUATE"
        
        summary = (
            f"Subsea PLR Barrel Skid 1076: Max Util = {max_util:.2f} ({adequacy_str}). "
            f"Major Barrel Hoop = {sigma_hoop:.1f} MPa (util {util_hoop:.2f}, t_act {t_maj:.0f}mm vs t_req {t_req:.1f}mm), "
            f"Closure Thrust = {f_end_kn:.0f} kN (Clamp Shear {tau_clamp:.1f} MPa, util {util_clamp:.2f}), "
            f"Mudmat Bearing = {q_bearing_kpa:.1f} kPa (util {util_bearing:.2f})."
        )
        
        return SubseaPlrBarrelDesignReport(
            major_barrel_hoop_stress_mpa=round(sigma_hoop, 2),
            allowable_hoop_stress_mpa=round(s_allow, 2),
            major_barrel_hoop_utilization=round(util_hoop, 3),
            required_barrel_wall_mm=round(t_req, 2),
            actual_corroded_wall_mm=round(t_corr, 2),
            closure_end_thrust_kn=round(f_end_kn, 2),
            closure_clamp_stress_mpa=round(tau_clamp, 2),
            allowable_clamp_stress_mpa=round(allow_clamp, 2),
            closure_clamp_utilization=round(util_clamp, 3),
            submerged_weight_kn=round(w_sub_kn, 2),
            soil_bearing_pressure_kpa=round(q_bearing_kpa, 2),
            soil_bearing_utilization=round(util_bearing, 3),
            thermal_sliding_resistance_kn=round(f_slide_kn, 2),
            adequacy=adequacy_str,
            summary_message=summary
        )

    @classmethod
    def generate_plr_elements(cls, *args, **kwargs) -> List[Dict[str, Any]]:
        """
        Generates 3D CAD elements for Subsea Pipeline Pig Launcher / Receiver (PLR) Skid.
        Accepts either (origin, params) or (params,) signature.
        """
        if len(args) >= 2:
            ox, oy, oz = args[0]
            params = args[1]
        elif len(args) == 1:
            if isinstance(args[0], SubseaPlrBarrelParameters):
                ox, oy, oz = (0.0, 0.0, 0.0)
                params = args[0]
            else:
                ox, oy, oz = args[0]
                params = kwargs.get("params", SubseaPlrBarrelParameters())
        else:
            ox, oy, oz = (0.0, 0.0, 0.0)
            params = kwargs.get("params", SubseaPlrBarrelParameters())

        elements = []
        elem_id = 46000
        
        maj_od = params.major_barrel_od_mm
        maj_l = params.major_barrel_length_m * 1000.0
        min_od = params.minor_barrel_od_mm
        min_l = params.minor_barrel_length_m * 1000.0
        skid_l = params.skid_length_m * 1000.0
        skid_w = params.skid_width_m * 1000.0
        skid_h = params.skid_height_m * 1000.0
        
        barrel_cl_z = oz + skid_h * 0.55
        
        # 1. Structural Space Frame Skid Base Girders (Tubular / Box frame)
        elem_id += 1
        elements.append({
            "id": elem_id,
            "name": f"PLR_SKID_BASE_RUNNER_PORT",
            "type": "BEAM",
            "profile": "UB406x178x74",
            "material": params.skid_yield_strength_mpa,
            "class": "1", # Tekla blue structural steel
            "cx": ox,
            "cy": oy - skid_w / 2.0 + 300.0,
            "cz": oz + 200.0,
            "dx": skid_l,
            "dy": 178.0,
            "dz": 406.0,
            "color": "#0284c7"
        })
        
        elem_id += 1
        elements.append({
            "id": elem_id,
            "name": f"PLR_SKID_BASE_RUNNER_STBD",
            "type": "BEAM",
            "profile": "UB406x178x74",
            "material": params.skid_yield_strength_mpa,
            "class": "1",
            "cx": ox,
            "cy": oy + skid_w / 2.0 - 300.0,
            "cz": oz + 200.0,
            "dx": skid_l,
            "dy": 178.0,
            "dz": 406.0,
            "color": "#0284c7"
        })
        
        # 2. Mudmat Foundation Plates with Perimeter Skirts
        elem_id += 1
        elements.append({
            "id": elem_id,
            "name": "PLR_FOUNDATION_MUDMAT_PLATE",
            "type": "PLATE",
            "profile": f"PL20*{int(skid_l)}*{int(skid_w)}",
            "material": "S355ML Mudmat",
            "class": "8", # Silver mudmat
            "cx": ox,
            "cy": oy,
            "cz": oz + 10.0,
            "dx": skid_l,
            "dy": skid_w,
            "dz": 20.0,
            "color": "#64748b"
        })
        
        # Anti-scour perimeter penetration skirt
        elem_id += 1
        elements.append({
            "id": elem_id,
            "name": "PLR_ANTI_SCOUR_SKIRT",
            "type": "PLATE",
            "profile": f"PL16*{int(skid_l)}*{int(params.mudmat_skirt_depth_mm)}",
            "material": "S355ML Skirt",
            "class": "8",
            "cx": ox,
            "cy": oy,
            "cz": oz - params.mudmat_skirt_depth_mm / 2.0,
            "dx": skid_l,
            "dy": skid_w,
            "dz": params.mudmat_skirt_depth_mm,
            "color": "#334155"
        })
        
        # 3. Oversized Major Barrel (Loading / Launching Chamber)
        elem_id += 1
        maj_cx = ox - skid_l / 2.0 + maj_l / 2.0 + 800.0
        elements.append({
            "id": elem_id,
            "name": f"MAJOR_BARREL_CHAMBER_OD{int(maj_od)}",
            "type": "COLUMN",
            "profile": f"CHS{int(maj_od)}x{int(params.major_barrel_wall_thk_mm)}",
            "material": params.steel_grade,
            "class": "6", # Cyan heavy pressure vessel barrel
            "cx": maj_cx,
            "cy": oy,
            "cz": barrel_cl_z,
            "dx": maj_l,
            "dy": maj_od,
            "dz": maj_od,
            "color": "#06b6d4"
        })
        
        # 4. Quick-Opening Closure Door (Clamp ring door at rear of major barrel)
        elem_id += 1
        door_x = maj_cx - maj_l / 2.0 - 200.0
        elements.append({
            "id": elem_id,
            "name": f"QUICK_OPENING_CLOSURE_DOOR_{params.closure_type.name}",
            "type": "BEAM",
            "profile": f"CLOSURE_HUB_DIA{int(maj_od + 150)}x400",
            "material": "Forged Alloy 4130 / Q&T",
            "class": "7", # Orange high-pressure closure hub
            "cx": door_x,
            "cy": oy,
            "cz": barrel_cl_z,
            "dx": 400.0,
            "dy": maj_od + 150.0,
            "dz": maj_od + 150.0,
            "color": "#f97316"
        })
        
        # 5. Eccentric Cone Reducer (Connecting Major to Minor Barrel)
        elem_id += 1
        red_len = 1000.0
        red_cx = maj_cx + maj_l / 2.0 + red_len / 2.0
        elements.append({
            "id": elem_id,
            "name": f"ECCENTRIC_CONE_REDUCER_{int(maj_od)}x{int(min_od)}",
            "type": "BEAM",
            "profile": f"REDUCER_{int(maj_od)}x{int(min_od)}x{int(red_len)}",
            "material": params.steel_grade,
            "class": "6",
            "cx": red_cx,
            "cy": oy,
            "cz": barrel_cl_z - (maj_od - min_od) / 4.0, # Eccentric flat-on-bottom
            "dx": red_len,
            "dy": (maj_od + min_od) / 2.0,
            "dz": (maj_od + min_od) / 2.0,
            "color": "#0891b2"
        })
        
        # 6. Minor Nominal Pipeline Barrel (Lead-in section)
        elem_id += 1
        min_cx = red_cx + red_len / 2.0 + min_l / 2.0
        elements.append({
            "id": elem_id,
            "name": f"MINOR_BARREL_LINE_OD{int(min_od)}",
            "type": "COLUMN",
            "profile": f"CHS{int(min_od)}x{int(params.minor_barrel_wall_thk_mm)}",
            "material": params.steel_grade,
            "class": "2", # Red pipe line
            "cx": min_cx,
            "cy": oy,
            "cz": barrel_cl_z - (maj_od - min_od) / 2.0,
            "dx": min_l,
            "dy": min_od,
            "dz": min_od,
            "color": "#ef4444"
        })
        
        # 7. Sliding Support Cradles (PTFE expansion saddles)
        for s_idx, sx in enumerate([maj_cx - maj_l * 0.25, maj_cx + maj_l * 0.25, min_cx]):
            elem_id += 1
            elements.append({
                "id": elem_id,
                "name": f"SLIDING_SADDLE_CRADLE_PTFE_{s_idx+1}",
                "type": "BEAM",
                "profile": "PL30*800*700",
                "material": "S355ML with PTFE Insert",
                "class": "13", # Yellow support saddle
                "cx": sx,
                "cy": oy,
                "cz": (oz + 200.0 + barrel_cl_z) / 2.0,
                "dx": 400.0,
                "dy": maj_od * 1.2,
                "dz": barrel_cl_z - (oz + 200.0),
                "color": "#eab308"
            })
            
        # 8. Kicker Line Bypass Nozzle & Subsea Ball Valve
        elem_id += 1
        kick_y = oy + skid_w / 3.0
        elements.append({
            "id": elem_id,
            "name": f"KICKER_BYPASS_PIPE_CHS{int(params.kicker_line_od_mm)}",
            "type": "BEAM",
            "profile": f"CHS{int(params.kicker_line_od_mm)}x{int(params.kicker_line_wall_mm)}",
            "material": params.steel_grade,
            "class": "3", # Green process bypass line
            "cx": maj_cx,
            "cy": kick_y,
            "cz": barrel_cl_z + 400.0,
            "dx": maj_l * 0.70,
            "dy": params.kicker_line_od_mm,
            "dz": params.kicker_line_od_mm,
            "color": "#22c55e"
        })
        
        if params.has_subsea_valves:
            elem_id += 1
            elements.append({
                "id": elem_id,
                "name": "ROV_SUBSEA_BALL_VALVE_BODY",
                "type": "BEAM",
                "profile": f"VALVE_BODY_DIA{int(params.kicker_line_od_mm * 1.8)}",
                "material": "Forged Super Duplex 25Cr",
                "class": "7", # Orange valve body
                "cx": maj_cx,
                "cy": kick_y,
                "cz": barrel_cl_z + 400.0,
                "dx": 600.0,
                "dy": params.kicker_line_od_mm * 1.8,
                "dz": params.kicker_line_od_mm * 1.8,
                "color": "#ea580c"
            })

        return elements
