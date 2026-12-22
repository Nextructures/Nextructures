"""
OpenBIM - Offshore Mooring Chain Fairlead & Swivel Sheave Foundation Engine (Tekla Component 1074)
Compliant with API RP 2SK / DNVGL-OS-E301 / ABS Mooring Rules / ISO 19901-7.
"""

from __future__ import annotations
import math
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Any, Tuple


class FairleadWheelType(str, Enum):
    POCKET_WILDCAT_CHAIN = "POCKET_WILDCAT_CHAIN"     # 5-pocket cast/forged alloy wildcat for chain
    GROOVED_WIRE_SHEAVE = "GROOVED_WIRE_SHEAVE"       # Heavy machined wire rope sheave


class HullMountType(str, Enum):
    PONTOON_CORNER_SPONSON = "PONTOON_CORNER_SPONSON" # Cantilevered off pontoon corner sponson
    COLUMN_SHELL_BRACKET = "COLUMN_SHELL_BRACKET"     # Welded to corner column cylindrical shell


@dataclass
class MooringChainFairleadParameters:
    """Design parameters for Offshore Mooring Chain Fairlead & Foundation (Component 1074)."""
    # Architecture & Mount
    wheel_type: FairleadWheelType = FairleadWheelType.POCKET_WILDCAT_CHAIN
    mount_type: HullMountType = HullMountType.PONTOON_CORNER_SPONSON
    
    # Mooring Chain Sizing & Loads
    chain_nominal_dia_mm: float = 142.0            # R4 offshore studless mooring chain (mm)
    design_breaking_load_mbl_kn: float = 14850.0   # 100% Minimum Breaking Load MBL (kN)
    chain_declination_deg: float = 45.0            # Catenary line declination angle below horizontal (deg)
    horizontal_swivel_angle_deg: float = 65.0      # Extreme azimuth swivel angle (deg)
    
    # Swivel Housing & Trunnion Pin
    trunnion_pin_dia_mm: float = 240.0             # Forged alloy swivel trunnion pin OD (mm)
    trunnion_pin_yield_mpa: float = 780.0          # 34CrNiMo6 quenched & tempered pin yield fy (MPa)
    housing_cheek_thk_mm: float = 85.0             # Fork yoke cheek plate thickness (mm)
    wildcat_pitch_dia_mm: float = 1200.0           # Wildcat wheel pitch circle diameter (mm)
    
    # Foundation Sponson Box
    sponson_cantilever_m: float = 2.4              # Sponson extension from hull shell (m)
    sponson_width_m: float = 2.8                   # Sponson box transverse width (m)
    sponson_depth_m: float = 2.2                   # Sponson box vertical depth (m)
    hull_insert_plate_thk_mm: float = 55.0         # Hull shell insert reinforcement plate (mm)
    sponson_flange_thk_mm: float = 45.0            # Sponson top/bottom flange thickness (mm)
    sponson_web_thk_mm: float = 30.0               # Sponson twin web thickness (mm)
    
    # Material Specification
    steel_grade: str = "S355ML / S460ML Offshore"
    yield_strength_mpa: float = 355.0              # Structural steel yield strength fy (MPa)


@dataclass
class MooringChainFairleadDesignReport:
    """Engineering verification report for Offshore Mooring Chain Fairlead."""
    extreme_design_tension_kn: float
    trunnion_pin_shear_stress_mpa: float
    allowable_pin_shear_mpa: float
    trunnion_pin_shear_utilization: float
    
    housing_cheek_bearing_stress_mpa: float
    allowable_cheek_bearing_mpa: float
    cheek_bearing_utilization: float
    
    sponson_overturning_moment_knm: float
    sponson_bending_stress_mpa: float
    allowable_sponson_bending_mpa: float
    sponson_bending_utilization: float
    
    hull_punching_shear_stress_mpa: float
    allowable_hull_shear_mpa: float
    hull_punching_shear_utilization: float
    
    adequacy: str
    summary_message: str


class MooringChainFairleadEngine:
    """
    Design and 3D modeling engine for Offshore Mooring Chain Fairlead (Tekla Component 1074).
    """

    @staticmethod
    def calculate_design(params: MooringChainFairleadParameters) -> MooringChainFairleadDesignReport:
        # Design load based on 100% MBL of mooring chain per API RP 2SK
        T_des_kn = params.design_breaking_load_mbl_kn
        
        # 1. Swivel Trunnion Pin in Double Shear
        pin_d_mm = params.trunnion_pin_dia_mm
        A_pin_single_mm2 = (math.pi / 4.0) * (pin_d_mm ** 2)
        # Double shear: 2 cross sections
        tau_pin_mpa = (T_des_kn * 1000.0) / (2.0 * max(1.0, A_pin_single_mm2))
        allowable_pin_shear_mpa = 0.40 * params.trunnion_pin_yield_mpa
        pin_shear_util = tau_pin_mpa / allowable_pin_shear_mpa
        
        # 2. Housing Fork Yoke Cheek Bearing Stress
        t_cheek_mm = params.housing_cheek_thk_mm
        brg_area_mm2 = 2.0 * pin_d_mm * t_cheek_mm
        sigma_brg_mpa = (T_des_kn * 1000.0) / max(1.0, brg_area_mm2)
        allowable_brg_mpa = 1.25 * params.yield_strength_mpa
        cheek_brg_util = sigma_brg_mpa / allowable_brg_mpa
        
        # 3. Foundation Sponson Cantilever Bending Stress
        L_cant_m = params.sponson_cantilever_m
        M_overturn_knm = T_des_kn * L_cant_m
        
        # Sponson box girder elastic section modulus Z
        w_mm = params.sponson_width_m * 1000.0
        d_mm = params.sponson_depth_m * 1000.0
        tf_mm = params.sponson_flange_thk_mm
        tw_mm = params.sponson_web_thk_mm
        
        # I_box ~ 2 * [ w * tf * (d/2)^2 ] + 2 * [ (tw * d^3) / 12 ]
        I_box_mm4 = 2.0 * (w_mm * tf_mm * ((d_mm / 2.0) ** 2)) + 2.0 * ((tw_mm * (d_mm ** 3)) / 12.0)
        Z_box_mm3 = I_box_mm4 / (d_mm / 2.0)
        sigma_bend_mpa = (M_overturn_knm * 1e6) / max(1.0, Z_box_mm3)
        allowable_bend_mpa = 0.66 * params.yield_strength_mpa
        sponson_bend_util = sigma_bend_mpa / allowable_bend_mpa
        
        # 4. Hull Insert Doubler Plate Local Punching Shear
        t_insert_mm = params.hull_insert_plate_thk_mm
        perimeter_mm = 2.0 * (w_mm + d_mm)
        tau_hull_mpa = (T_des_kn * 1000.0) / max(1.0, perimeter_mm * t_insert_mm)
        allowable_hull_shear_mpa = 0.40 * params.yield_strength_mpa
        hull_shear_util = tau_hull_mpa / allowable_hull_shear_mpa
        
        max_util = max(pin_shear_util, cheek_brg_util, sponson_bend_util, hull_shear_util)
        adequacy = "ADEQUATE" if max_util <= 1.0 else "REVISE"
        
        summary = (
            f"Mooring Fairlead (1074): Status = {adequacy} (Max Util = {max_util:.2f}). "
            f"Design MBL = {T_des_kn:.0f} kN, Pin Double Shear = {tau_pin_mpa:.1f} MPa ({pin_shear_util:.2f}), "
            f"Cheek Bearing = {sigma_brg_mpa:.1f} MPa ({cheek_brg_util:.2f}), "
            f"Sponson Bending = {sigma_bend_mpa:.1f} MPa ({sponson_bend_util:.2f}), "
            f"Hull Punching = {tau_hull_mpa:.1f} MPa ({hull_shear_util:.2f})."
        )

        return MooringChainFairleadDesignReport(
            extreme_design_tension_kn=round(T_des_kn, 1),
            trunnion_pin_shear_stress_mpa=round(tau_pin_mpa, 1),
            allowable_pin_shear_mpa=round(allowable_pin_shear_mpa, 1),
            trunnion_pin_shear_utilization=round(pin_shear_util, 3),
            housing_cheek_bearing_stress_mpa=round(sigma_brg_mpa, 1),
            allowable_cheek_bearing_mpa=round(allowable_brg_mpa, 1),
            cheek_bearing_utilization=round(cheek_brg_util, 3),
            sponson_overturning_moment_knm=round(M_overturn_knm, 1),
            sponson_bending_stress_mpa=round(sigma_bend_mpa, 1),
            allowable_sponson_bending_mpa=round(allowable_bend_mpa, 1),
            sponson_bending_utilization=round(sponson_bend_util, 3),
            hull_punching_shear_stress_mpa=round(tau_hull_mpa, 1),
            allowable_hull_shear_mpa=round(allowable_hull_shear_mpa, 1),
            hull_punching_shear_utilization=round(hull_shear_util, 3),
            adequacy=adequacy,
            summary_message=summary
        )

    @staticmethod
    def generate_fairlead_elements(
        origin: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        params: MooringChainFairleadParameters = None
    ) -> List[Dict[str, Any]]:
        """
        Generates 3D CAD elements for Offshore Mooring Chain Fairlead (Tekla Component 1074).
        """
        if isinstance(origin, MooringChainFairleadParameters):
            params = origin
            origin = (0.0, 0.0, 0.0)
        elif params is None:
            params = MooringChainFairleadParameters()

        ox, oy, oz = origin
        L_cant = params.sponson_cantilever_m * 1000.0 # mm
        w_box = params.sponson_width_m * 1000.0       # mm
        d_box = params.sponson_depth_m * 1000.0       # mm
        pin_d = params.trunnion_pin_dia_mm           # mm
        t_cheek = params.housing_cheek_thk_mm         # mm
        d_wheel = params.wildcat_pitch_dia_mm         # mm

        elements: List[Dict[str, Any]] = []
        elem_id = 74000

        # 1. Hull Shell Insert Doubler Plate (At root X = ox)
        elem_id += 1
        t_ins = params.hull_insert_plate_thk_mm
        elements.append({
            "id": elem_id,
            "name": f"HULL_INSERT_DOUBLER_PLATE_PL{int(t_ins)}",
            "type": "PLATE",
            "profile": f"PL{int(t_ins)}*{int(w_box + 600.0)}*{int(d_box + 600.0)}",
            "material": params.steel_grade,
            "class": "5", # Purple reinforcement
            "cx": ox - t_ins / 2.0,
            "cy": oy,
            "cz": oz,
            "dx": t_ins,
            "dy": w_box + 600.0,
            "dz": d_box + 600.0,
            "color": "#9333ea"
        })

        # 2. Foundation Sponson Box Girder Top & Bottom Flanges
        tf_box = params.sponson_flange_thk_mm
        for side, z_sign in [("Top", 1), ("Bottom", -1)]:
            elem_id += 1
            flg_z = oz + z_sign * (d_box / 2.0 - tf_box / 2.0)
            elements.append({
                "id": elem_id,
                "name": f"SPONSON_FLANGE_{side.upper()}",
                "type": "PLATE",
                "profile": f"PL{int(tf_box)}*{int(L_cant)}*{int(w_box)}",
                "material": params.steel_grade,
                "class": "1",
                "cx": ox + L_cant / 2.0,
                "cy": oy,
                "cz": flg_z,
                "dx": L_cant,
                "dy": w_box,
                "dz": tf_box,
                "color": "#475569"
            })

        # 3. Foundation Sponson Twin Web Plates
        tw_box = params.sponson_web_thk_mm
        for side, y_sign in [("Port", -1), ("Starboard", 1)]:
            elem_id += 1
            web_y = oy + y_sign * (w_box / 2.0 - tw_box / 2.0)
            elements.append({
                "id": elem_id,
                "name": f"SPONSON_WEB_{side.upper()}",
                "type": "PLATE",
                "profile": f"PL{int(tw_box)}*{int(L_cant)}*{int(d_box)}",
                "material": params.steel_grade,
                "class": "1",
                "cx": ox + L_cant / 2.0,
                "cy": web_y,
                "cz": oz,
                "dx": L_cant,
                "dy": tw_box,
                "dz": d_box,
                "color": "#334155"
            })

        # 4. Internal Diaphragm Stiffener Ribs
        for i, frac in enumerate([0.33, 0.67]):
            elem_id += 1
            diaph_x = ox + frac * L_cant
            elements.append({
                "id": elem_id,
                "name": f"SPONSON_INTERNAL_DIAPHRAGM_{i+1}",
                "type": "PLATE",
                "profile": f"PL25*{int(w_box)}*{int(d_box)}",
                "material": params.steel_grade,
                "class": "3",
                "cx": diaph_x,
                "cy": oy,
                "cz": oz,
                "dx": 25.0,
                "dy": w_box - 2.0 * tw_box,
                "dz": d_box - 2.0 * tf_box,
                "color": "#0284c7"
            })

        # 5. Swivel Fork Yoke Housing (Mounted at outboard tip of sponson)
        tip_x = ox + L_cant
        fork_gap = d_wheel * 0.55
        for side, y_sign in [("Port", -1), ("Starboard", 1)]:
            elem_id += 1
            fork_y = oy + y_sign * (fork_gap / 2.0 + t_cheek / 2.0)
            elements.append({
                "id": elem_id,
                "name": f"SWIVEL_HOUSING_CHEEK_{side.upper()}",
                "type": "PLATE",
                "profile": f"PL{int(t_cheek)}*1400*1600",
                "material": "Cast Alloy GS-20Mn5",
                "class": "2",
                "cx": tip_x + 500.0,
                "cy": fork_y,
                "cz": oz,
                "dx": 1000.0,
                "dy": t_cheek,
                "dz": 1400.0,
                "color": "#64748b"
            })

        # 6. \u00d8240mm Forged Alloy Double-Shear Swivel Trunnion Pin
        elem_id += 1
        pin_x = tip_x + 500.0
        elements.append({
            "id": elem_id,
            "name": f"SWIVEL_TRUNNION_PIN_DIA{int(pin_d)}",
            "type": "COLUMN",
            "profile": f"ROUND{int(pin_d)}",
            "material": "34CrNiMo6 Forged Alloy",
            "class": "7", # Orange pin
            "cx": pin_x,
            "cy": oy,
            "cz": oz,
            "dx": pin_d,
            "dy": fork_gap + 2.0 * t_cheek + 150.0,
            "dz": pin_d,
            "color": "#f97316"
        })

        # 7. Pocket Wildcat Wheel / Sheave Assembly
        elem_id += 1
        elements.append({
            "id": elem_id,
            "name": f"WILDCAT_POCKET_WHEEL_DIA{int(d_wheel)}",
            "type": "BEAM",
            "profile": f"WILDCAT_{int(d_wheel)}x{int(fork_gap)}",
            "material": "Cast Steel GS-25CrMo4",
            "class": "13", # Gold/Yellow wildcat
            "cx": pin_x,
            "cy": oy,
            "cz": oz,
            "dx": d_wheel,
            "dy": fork_gap * 0.90,
            "dz": d_wheel,
            "color": "#eab308"
        })

        # 8. Anti-Jam Chain Stripper Horn
        elem_id += 1
        elements.append({
            "id": elem_id,
            "name": "ANTI_JAM_CHAIN_STRIPPER_HORN",
            "type": "PLATE",
            "profile": "PL40*350*600",
            "material": params.steel_grade,
            "class": "2",
            "cx": pin_x + d_wheel / 2.0 + 100.0,
            "cy": oy,
            "cz": oz + 150.0,
            "dx": 350.0,
            "dy": 100.0,
            "dz": 500.0,
            "color": "#ef4444"
        })

        # 9. Catenary Mooring Chain Vector Lead (Heading down to seabed)
        elem_id += 1
        chain_theta = math.radians(params.chain_declination_deg)
        chain_len = 3500.0
        chain_dx = chain_len * math.cos(chain_theta)
        chain_dz = -chain_len * math.sin(chain_theta)
        elements.append({
            "id": elem_id,
            "name": f"MOORING_CHAIN_STUDLESS_DIA{int(params.chain_nominal_dia_mm)}",
            "type": "BEAM",
            "profile": f"CHAIN{int(params.chain_nominal_dia_mm)}",
            "material": "Grade R4 Mooring Chain",
            "class": "7",
            "cx": pin_x + chain_dx / 2.0,
            "cy": oy,
            "cz": oz + chain_dz / 2.0,
            "dx": chain_dx,
            "dy": params.chain_nominal_dia_mm * 1.8,
            "dz": abs(chain_dz),
            "color": "#f59e0b"
        })

        return elements
