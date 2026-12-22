"""
core/monopile_transition_piece_engine.py

Design and 3D modeling engine for Offshore Wind Monopile Transition Piece (TP)
Connection & Secondary Steel (Tekla Macro S63).
Compliant with DNV-ST-0126, IEC 61400-3, and DNVGL-RP-0419.
"""

import math
from dataclasses import dataclass
from enum import Enum
from typing import List, Dict, Any, Tuple, Optional


class TpConnectionType(str, Enum):
    GROUTED_CONNECTION_SHEAR_KEYS = "GROUTED_CONNECTION_SHEAR_KEYS" # Grouted annulus with welded weld-bead shear keys
    BOLTED_L_FLANGE_RING = "BOLTED_L_FLANGE_RING"                   # Prestressed forged L-flange ring (M72/M80)


class BoatLandingType(str, Enum):
    TWIN_RUB_RAIL_LADDER = "TWIN_RUB_RAIL_LADDER"   # Standard twin shock-absorbing rubber fender rails with ladder
    BUMPING_FENDER_CAGE = "BUMPING_FENDER_CAGE"     # Heavy reinforced cage with cantilever bumpers


@dataclass
class MonopileTransitionPieceParameters:
    """Design parameters for Offshore Monopile Transition Piece (Macro S63)."""
    # Connection Architecture
    connection_type: TpConnectionType = TpConnectionType.GROUTED_CONNECTION_SHEAR_KEYS
    boat_landing_type: BoatLandingType = BoatLandingType.TWIN_RUB_RAIL_LADDER
    
    # Monopile (MP) Foundation Sizing
    monopile_outer_dia_m: float = 8.5              # XL Monopile outer diameter (m)
    monopile_wall_thk_mm: float = 85.0             # Monopile wall thickness (mm)
    monopile_top_level_m: float = 8.0              # Monopile stick-up above LAT (m)
    
    # Transition Piece (TP) Sleeve Sizing
    tp_outer_dia_m: float = 8.9                    # TP sleeve outer diameter (m)
    tp_wall_thk_mm: float = 75.0                   # TP sleeve wall thickness (mm)
    tp_height_m: float = 26.0                      # Total TP vertical length (m)
    tp_overlap_length_m: float = 10.0              # Grout / sleeve overlap length (m)
    annulus_grout_width_mm: float = 120.0          # Radial grout annulus gap thickness (mm)
    
    # Bolted Flange Details (when BOLTED_L_FLANGE_RING)
    num_flange_bolts: int = 120                    # Number of prestressed flange bolts
    bolt_diameter_mm: float = 72.0                 # High-strength bolt size (M72 Gr 10.9)
    
    # Secondary Steel Components
    j_tube_outer_dia_mm: float = 457.2             # Subsea array cable J-tube OD (18", mm)
    j_tube_wall_thk_mm: float = 16.0               # J-tube wall thickness (mm)
    has_boat_landing: bool = True                  # Include CTV boat landing fender
    has_external_platform: bool = True             # Include external work platform & railing
    platform_width_m: float = 2.4                  # Platform cantilever clearance (m)
    
    # Wind Turbine Dynamic Design Loads (15 MW Offshore Turbine, DNV-ST-0126)
    extreme_overturning_moment_knm: float = 180000.0 # Extreme storm overturning moment M_base (kNm)
    extreme_base_shear_kn: float = 4500.0          # Extreme wave/wind shear V_base (kN)
    extreme_vertical_thrust_kn: float = 18000.0    # Turbine self-weight + dynamic downdraft (kN)
    
    # Material Specification
    steel_grade: str = "S355ML / S420ML Offshore"
    yield_strength_mpa: float = 355.0              # Structural steel yield strength fy (MPa)
    grout_compressive_strength_mpa: float = 130.0  # Ultra-high-performance grout fc (MPa, Ducorit)


@dataclass
class MonopileTransitionPieceDesignReport:
    """Engineering verification report for Monopile Transition Piece."""
    tp_shell_bending_stress_mpa: float
    allowable_tp_bending_mpa: float
    tp_shell_bending_utilization: float
    
    connection_shear_stress_mpa: float
    allowable_connection_shear_mpa: float
    connection_utilization: float
    
    monopile_bending_stress_mpa: float
    allowable_monopile_bending_mpa: float
    monopile_bending_utilization: float
    
    ovalization_displacement_mm: float
    allowable_ovalization_mm: float
    ovalization_utilization: float
    
    adequacy: str
    summary_message: str


class MonopileTransitionPieceEngine:
    """
    Design and 3D modeling engine for Offshore Monopile Transition Piece (Macro S63).
    """

    @staticmethod
    def calculate_design(params: MonopileTransitionPieceParameters) -> MonopileTransitionPieceDesignReport:
        fy = params.yield_strength_mpa
        m_base_knm = params.extreme_overturning_moment_knm
        v_base_kn = params.extreme_base_shear_kn
        n_base_kn = params.extreme_vertical_thrust_kn
        
        d_tp_mm = params.tp_outer_dia_m * 1000.0
        t_tp_mm = params.tp_wall_thk_mm
        d_mp_mm = params.monopile_outer_dia_m * 1000.0
        t_mp_mm = params.monopile_wall_thk_mm
        l_ov_mm = params.tp_overlap_length_m * 1000.0
        
        # 1. TP Sleeve Shell Global Bending & Axial Stress
        a_tp_mm2 = math.pi * d_tp_mm * t_tp_mm
        z_tp_mm3 = (math.pi / 4.0) * (d_tp_mm ** 2) * t_tp_mm
        
        sigma_axial_tp = (n_base_kn * 1000.0) / max(1.0, a_tp_mm2)
        sigma_bend_tp = (m_base_knm * 1e6) / max(1.0, z_tp_mm3)
        sigma_tot_tp = sigma_axial_tp + sigma_bend_tp
        allow_tp = 0.85 * fy
        util_tp = sigma_tot_tp / allow_tp if allow_tp > 0 else 1.0
        
        # 2. Connection Stress (Grouted Annulus or Bolted Flange)
        if params.connection_type == TpConnectionType.GROUTED_CONNECTION_SHEAR_KEYS:
            # Grout contact shear stress under couple M and shear V per DNVGL-RP-0419
            # tau = V / (pi * D * L) + 2 * M / (pi * D^2 * L)
            tau_v = (v_base_kn * 1000.0) / max(1.0, math.pi * d_mp_mm * l_ov_mm)
            tau_m = (2.0 * m_base_knm * 1e6) / max(1.0, math.pi * (d_mp_mm ** 2) * l_ov_mm)
            tau_conn = tau_v + tau_m
            # Allowable grout shear with shear keys ~ 0.03 * fc
            allow_conn = max(1.5, 0.03 * params.grout_compressive_strength_mpa)
            util_conn = tau_conn / allow_conn
        else:
            # Bolted Flange M72/M80 tension capacity
            n_bolts = max(24, params.num_flange_bolts)
            pcd_mm = d_tp_mm * 0.98
            # Max bolt tension F_bolt = 4 * M / (N * PCD) - N_base / N
            f_bolt_n = (4.0 * m_base_knm * 1e6) / max(1.0, n_bolts * pcd_mm) - (n_base_kn * 1000.0) / n_bolts
            a_bolt = (math.pi / 4.0) * (params.bolt_diameter_mm ** 2)
            sigma_bolt = max(0.0, f_bolt_n) / max(1.0, a_bolt)
            allow_conn = 0.70 * 900.0  # Gr 10.9 bolt allowable
            tau_conn = sigma_bolt
            util_conn = tau_conn / allow_conn
            
        # 3. Monopile Foundation Shell Stress at Mudline / TP overlap base
        z_mp_mm3 = (math.pi / 4.0) * (d_mp_mm ** 2) * t_mp_mm
        a_mp_mm2 = math.pi * d_mp_mm * t_mp_mm
        sigma_axial_mp = (n_base_kn * 1000.0) / max(1.0, a_mp_mm2)
        sigma_bend_mp = (m_base_knm * 1e6) / max(1.0, z_mp_mm3)
        sigma_tot_mp = sigma_axial_mp + sigma_bend_mp
        allow_mp = 0.85 * fy
        util_mp = sigma_tot_mp / allow_mp if allow_mp > 0 else 1.0
        
        # 4. Monopile Ovalization Displacement Check (DNV-ST-0126)
        # delta_oval = (M / (E * t_tp^3)) * empirical factor
        e_steel = 210000.0
        delta_oval_mm = (m_base_knm * 1e6) / (e_steel * (t_tp_mm ** 2) * d_tp_mm) * 0.40
        allow_oval_mm = 0.005 * d_tp_mm  # 0.5% diameter limit
        util_oval = delta_oval_mm / max(1.0, allow_oval_mm)
        
        # Overall Adequacy
        max_util = max(util_tp, util_conn, util_mp, util_oval)
        adequate = max_util <= 1.00
        adequacy_str = "ADEQUATE" if adequate else "INADEQUATE"
        
        summary = (
            f"Monopile TP S63 ({params.connection_type.name}): Max Util = {max_util:.2f} ({adequacy_str}). "
            f"TP Shell Bending = {sigma_tot_tp:.1f} MPa (util {util_tp:.2f}), "
            f"Connection Stress = {tau_conn:.2f} MPa (util {util_conn:.2f}), "
            f"Monopile Stress = {sigma_tot_mp:.1f} MPa (util {util_mp:.2f}), "
            f"Ovalization = {delta_oval_mm:.1f} mm (util {util_oval:.2f})."
        )
        
        return MonopileTransitionPieceDesignReport(
            tp_shell_bending_stress_mpa=round(sigma_tot_tp, 2),
            allowable_tp_bending_mpa=round(allow_tp, 2),
            tp_shell_bending_utilization=round(util_tp, 3),
            connection_shear_stress_mpa=round(tau_conn, 2),
            allowable_connection_shear_mpa=round(allow_conn, 2),
            connection_utilization=round(util_conn, 3),
            monopile_bending_stress_mpa=round(sigma_tot_mp, 2),
            allowable_monopile_bending_mpa=round(allow_mp, 2),
            monopile_bending_utilization=round(util_mp, 3),
            ovalization_displacement_mm=round(delta_oval_mm, 2),
            allowable_ovalization_mm=round(allow_oval_mm, 2),
            ovalization_utilization=round(util_oval, 3),
            adequacy=adequacy_str,
            summary_message=summary
        )

    @classmethod
    def generate_tp_elements(cls, *args, **kwargs) -> List[Dict[str, Any]]:
        """
        Generates 3D CAD elements for Offshore Wind Monopile Transition Piece (Macro S63).
        Accepts either (origin, params) or (params,) signature.
        """
        if len(args) >= 2:
            ox, oy, oz = args[0]
            params = args[1]
        elif len(args) == 1:
            if isinstance(args[0], MonopileTransitionPieceParameters):
                ox, oy, oz = (0.0, 0.0, 0.0)
                params = args[0]
            else:
                ox, oy, oz = args[0]
                params = kwargs.get("params", MonopileTransitionPieceParameters())
        else:
            ox, oy, oz = (0.0, 0.0, 0.0)
            params = kwargs.get("params", MonopileTransitionPieceParameters())

        elements = []
        elem_id = 47000
        
        mp_d = params.monopile_outer_dia_m * 1000.0
        tp_d = params.tp_outer_dia_m * 1000.0
        tp_h = params.tp_height_m * 1000.0
        l_ov = params.tp_overlap_length_m * 1000.0
        
        # 1. Monopile Top Stub (XL Foundation driven tubular)
        elem_id += 1
        mp_len = 16000.0
        elements.append({
            "id": elem_id,
            "name": f"XL_MONOPILE_FOUNDATION_OD{int(mp_d)}",
            "type": "COLUMN",
            "profile": f"CHS{int(mp_d)}x{int(params.monopile_wall_thk_mm)}",
            "material": params.steel_grade,
            "class": "1", # Tekla blue steel monopile
            "cx": ox,
            "cy": oy,
            "cz": oz + mp_len / 2.0,
            "dx": mp_d,
            "dy": mp_d,
            "dz": mp_len,
            "color": "#0284c7"
        })
        
        # 2. Transition Piece Outer Sleeve (Yellow high-visibility marine coating)
        elem_id += 1
        tp_base_z = oz + mp_len - l_ov
        elements.append({
            "id": elem_id,
            "name": f"TRANSITION_PIECE_SLEEVE_OD{int(tp_d)}",
            "type": "COLUMN",
            "profile": f"CHS{int(tp_d)}x{int(params.tp_wall_thk_mm)}",
            "material": params.steel_grade,
            "class": "13", # Tekla yellow offshore wind TP
            "cx": ox,
            "cy": oy,
            "cz": tp_base_z + tp_h / 2.0,
            "dx": tp_d,
            "dy": tp_d,
            "dz": tp_h,
            "color": "#eab308"
        })
        
        # 3. Connection Band (Grouted annulus or Bolted L-Flange)
        elem_id += 1
        if params.connection_type == TpConnectionType.GROUTED_CONNECTION_SHEAR_KEYS:
            elements.append({
                "id": elem_id,
                "name": f"GROUTED_ANNULUS_SLEEVE_{int(params.annulus_grout_width_mm)}MM",
                "type": "BEAM",
                "profile": f"GROUT_RING_OD{int(tp_d)}x{int(l_ov)}",
                "material": "Ducorit D4 Ultra-High Performance Grout",
                "class": "8", # Light gray grout
                "cx": ox,
                "cy": oy,
                "cz": tp_base_z + l_ov / 2.0,
                "dx": tp_d,
                "dy": tp_d,
                "dz": l_ov,
                "color": "#cbd5e1"
            })
        else:
            elements.append({
                "id": elem_id,
                "name": f"BOLTED_L_FLANGE_RING_{params.num_flange_bolts}xM{int(params.bolt_diameter_mm)}",
                "type": "BEAM",
                "profile": f"FLANGE_RING_DIA{int(tp_d)}x600",
                "material": "Forged 34CrNiMo6 Alloy",
                "class": "7", # Orange flange ring
                "cx": ox,
                "cy": oy,
                "cz": tp_base_z + l_ov,
                "dx": tp_d * 1.05,
                "dy": tp_d * 1.05,
                "dz": 600.0,
                "color": "#f97316"
            })
            
        # 4. External Curved J-Tube Subsea Cable Conduit
        elem_id += 1
        j_tube_od = params.j_tube_outer_dia_mm
        j_x = ox + tp_d / 2.0 + 400.0
        elements.append({
            "id": elem_id,
            "name": f"EXTERNAL_CABLE_J_TUBE_CHS{int(j_tube_od)}",
            "type": "COLUMN",
            "profile": f"CHS{int(j_tube_od)}x{int(params.j_tube_wall_thk_mm)}",
            "material": params.steel_grade,
            "class": "6", # Cyan J-Tube pipe
            "cx": j_x,
            "cy": oy,
            "cz": tp_base_z + tp_h / 2.0,
            "dx": j_tube_od,
            "dy": j_tube_od,
            "dz": tp_h * 1.1,
            "color": "#06b6d4"
        })
        
        # 5. External Access Boat Landing & Fender Rub Rails
        if params.has_boat_landing:
            for side_offset, name_sfx in [(-1200.0, "LEFT"), (1200.0, "RIGHT")]:
                elem_id += 1
                fender_y = oy + tp_d / 2.0 + 750.0
                elements.append({
                    "id": elem_id,
                    "name": f"BOAT_LANDING_RUB_RAIL_{name_sfx}",
                    "type": "COLUMN",
                    "profile": "CHS355.6x16.0",
                    "material": "Polyurethane Coated Heavy Steel",
                    "class": "2", # Red rubber fender rail
                    "cx": ox + side_offset,
                    "cy": fender_y,
                    "cz": tp_base_z + 6000.0,
                    "dx": 355.6,
                    "dy": 355.6,
                    "dz": 10000.0,
                    "color": "#ef4444"
                })
                
        # 6. External Work Platform & Handrail Cage
        if params.has_external_platform:
            elem_id += 1
            plat_z = tp_base_z + tp_h - 2000.0
            plat_w = params.platform_width_m * 1000.0
            elements.append({
                "id": elem_id,
                "name": f"WORK_PLATFORM_ANNULAR_GRATING",
                "type": "PLATE",
                "profile": f"GRATING_DIA{int(tp_d + plat_w * 2)}",
                "material": "Galvanized High-Traction Grating",
                "class": "4", # Yellow grating platform
                "cx": ox,
                "cy": oy,
                "cz": plat_z,
                "dx": tp_d + plat_w * 2.0,
                "dy": tp_d + plat_w * 2.0,
                "dz": 100.0,
                "color": "#facc15"
            })
            
            # Platform Perimeter Safety Handrail
            elem_id += 1
            elements.append({
                "id": elem_id,
                "name": "PLATFORM_SAFETY_HANDRAIL_CAGE",
                "type": "BEAM",
                "profile": "HANDRAIL_CHS48.3",
                "material": "Galvanized Carbon Steel",
                "class": "7",
                "cx": ox,
                "cy": oy,
                "cz": plat_z + 600.0,
                "dx": tp_d + plat_w * 2.0,
                "dy": tp_d + plat_w * 2.0,
                "dz": 1100.0,
                "color": "#fb923c"
            })

        return elements
