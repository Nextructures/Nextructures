"""
core/semi_column_pontoon_node_engine.py

Design and 3D modeling engine for Offshore Heavy Marine Semi-Submersible
Column-to-Pontoon Node & Internal Ring Bulkheads (Tekla Macro S65).
Compliant with DNVGL-OS-C101, ABS MODU Rules, and API RP 2A-WSD.
"""

import math
from dataclasses import dataclass
from enum import Enum
from typing import List, Dict, Any, Tuple, Optional


class ColumnCrossSectionType(str, Enum):
    CIRCULAR_CYLINDER = "CIRCULAR_CYLINDER"       # Large circular cylindrical column
    ROUNDED_RECTANGULAR = "ROUNDED_RECTANGULAR"   # Rounded-corner rectangular box column


class BulkheadStiffenerType(str, Enum):
    TEE_PROFILE_STIFFENER = "TEE_PROFILE_STIFFENER" # Welded T-bar stiffeners
    FLAT_BAR_STIFFENER = "FLAT_BAR_STIFFENER"       # Flat bar rib stiffeners


@dataclass
class SemiColumnPontoonNodeParameters:
    """Design parameters for Semi-Submersible Column-to-Pontoon Node (Macro S65)."""
    # Column Geometry
    column_type: ColumnCrossSectionType = ColumnCrossSectionType.CIRCULAR_CYLINDER
    column_outer_dia_m: float = 14.0               # Column diameter or width (m)
    column_shell_thk_mm: float = 35.0              # Outer shell plate thickness (mm)
    column_height_modeled_m: float = 12.0          # Modeled stub height above pontoon (m)
    
    # Pontoon Box Girder Geometry
    pontoon_width_m: float = 15.0                  # Transverse pontoon breadth (m)
    pontoon_depth_m: float = 9.0                   # Vertical pontoon depth (m)
    pontoon_deck_thk_mm: float = 30.0              # Top/bottom deck plate thickness (mm)
    pontoon_side_shell_thk_mm: float = 28.0        # Side shell plate thickness (mm)
    pontoon_stub_length_m: float = 12.0            # Modeled pontoon arm length from node (m)
    
    # Node Corner Knuckle Transition
    knuckle_radius_mm: float = 2500.0              # Corner transition radius (mm)
    knuckle_insert_thk_mm: float = 50.0            # Thick insert doubler plate at knuckle (mm)
    
    # Internal Bulkheads & Diaphragm Frames
    stiffener_type: BulkheadStiffenerType = BulkheadStiffenerType.TEE_PROFILE_STIFFENER
    num_watertight_bulkheads: int = 2              # Number of full transverse bulkheads in node
    bulkhead_plate_thk_mm: float = 22.0            # Bulkhead diaphragm plate thickness (mm)
    num_column_radial_diaphragms: int = 8          # Radial diaphragm web frames in column base
    radial_diaphragm_thk_mm: float = 25.0          # Radial diaphragm thickness (mm)
    manhole_dia_mm: float = 800.0                  # Access coaming manhole diameter (mm)
    
    # Hydrodynamic & Environmental Loads (DNVGL-OS-C101 / ABS MODU)
    operating_draft_m: float = 22.0                # Water depth from waterline to pontoon keel (m)
    wave_prying_moment_knm: float = 350000.0       # 100-year wave split / prying moment (kNm)
    wave_shear_force_kn: float = 24000.0           # Associated prying shear force (kN)
    
    # Material Specification
    steel_grade: str = "NV-36 / S355ML Offshore"
    yield_strength_mpa: float = 355.0              # Structural steel yield strength fy (MPa)


@dataclass
class SemiColumnPontoonNodeDesignReport:
    """Engineering verification report for Semi-Submersible Column-Pontoon Node."""
    global_deck_bending_stress_mpa: float
    allowable_bending_stress_mpa: float
    global_bending_utilization: float
    
    stress_concentration_factor_scf: float
    hot_spot_peak_stress_mpa: float
    allowable_hot_spot_mpa: float
    hot_spot_stress_utilization: float
    
    hydrostatic_bottom_pressure_kpa: float
    bottom_plate_bending_stress_mpa: float
    allowable_plate_bending_mpa: float
    bottom_plate_utilization: float
    
    bulkhead_shear_stress_mpa: float
    allowable_bulkhead_shear_mpa: float
    bulkhead_shear_utilization: float
    
    adequacy: str
    summary_message: str


class SemiColumnPontoonNodeEngine:
    """
    Design and 3D modeling engine for Semi-Submersible Column-to-Pontoon Node (Macro S65).
    """

    @staticmethod
    def calculate_design(params: SemiColumnPontoonNodeParameters) -> SemiColumnPontoonNodeDesignReport:
        fy = params.yield_strength_mpa
        
        # 1. Global Deck Bending Stress from Wave Prying Moment
        # Section modulus of pontoon box girder Z = B * t_deck * H
        B = params.pontoon_width_m * 1000.0       # mm
        H = params.pontoon_depth_m * 1000.0       # mm
        t_deck = params.pontoon_deck_thk_mm       # mm
        
        # Flange area equivalent Z_flange = B * t_deck * H (top/bottom couple)
        z_approx_mm3 = max(1e6, B * t_deck * H)
        m_knm = params.wave_prying_moment_knm
        m_nmm = m_knm * 1e6
        
        sigma_bend = m_nmm / z_approx_mm3
        allow_bend = 0.85 * fy
        util_bend = sigma_bend / allow_bend if allow_bend > 0 else 1.0
        
        # 2. Corner Knuckle Transition Stress Concentration Factor (SCF)
        R_k = max(500.0, params.knuckle_radius_mm)
        t_ins = max(20.0, params.knuckle_insert_thk_mm)
        # Empirical parametric SCF formula for rounded box-to-cylinder transition:
        scf = 1.0 + 1.25 * math.pow(H / (2.0 * R_k), 0.45) * math.pow(t_deck / t_ins, 0.50)
        scf = min(2.50, max(1.15, scf))
        
        sigma_peak = scf * sigma_bend
        allow_peak = 1.50 * fy  # Peak elastic hot-spot limit for extreme 100-year storm
        util_peak = sigma_peak / allow_peak if allow_peak > 0 else 1.0
        
        # 3. External Hydrostatic Sea Water Head Pressure at Keel
        # p = rho * g * Draft (density 1025 kg/m3)
        rho_sw = 1025.0
        g = 9.80665
        p_hydro_kpa = (rho_sw * g * params.operating_draft_m) / 1000.0
        p_hydro_mpa = p_hydro_kpa / 1000.0
        
        # Bottom deck plate bending between longitudinal stiffeners (spacing s = 750 mm)
        s_stiff_mm = 750.0
        sigma_plate = (0.50 * p_hydro_mpa * (s_stiff_mm ** 2)) / (t_deck ** 2)
        allow_plate = 0.67 * fy
        util_plate = sigma_plate / allow_plate if allow_plate > 0 else 1.0
        
        # 4. Watertight Bulkhead Vertical/Horizontal Shear Stress
        # V transferred across bulkheads in node zone
        v_kn = params.wave_shear_force_kn
        v_n = v_kn * 1000.0
        t_bulk = params.bulkhead_plate_thk_mm
        n_bulk = max(1, params.num_watertight_bulkheads)
        
        # Effective shear area = n_bulk * H * t_bulk
        a_shear = n_bulk * H * t_bulk
        tau_bulk = v_n / max(1.0, a_shear)
        allow_tau = 0.40 * fy
        util_bulk = tau_bulk / allow_tau if allow_tau > 0 else 1.0
        
        # Overall Adequacy
        max_util = max(util_bend, util_peak, util_plate, util_bulk)
        adequate = max_util <= 1.00
        adequacy_str = "ADEQUATE" if adequate else "INADEQUATE"
        
        summary = (
            f"Semi-Sub Column-Pontoon Node S65: Max Util = {max_util:.2f} ({adequacy_str}). "
            f"Wave Bending = {sigma_bend:.1f} MPa (util {util_bend:.2f}), "
            f"Hot-Spot Peak = {sigma_peak:.1f} MPa (SCF={scf:.2f}, util {util_peak:.2f}), "
            f"Hydrostatic p = {p_hydro_kpa:.1f} kPa (Plate Util {util_plate:.2f}), "
            f"Bulkhead Shear = {tau_bulk:.1f} MPa (util {util_bulk:.2f})."
        )
        
        return SemiColumnPontoonNodeDesignReport(
            global_deck_bending_stress_mpa=round(sigma_bend, 2),
            allowable_bending_stress_mpa=round(allow_bend, 2),
            global_bending_utilization=round(util_bend, 3),
            stress_concentration_factor_scf=round(scf, 2),
            hot_spot_peak_stress_mpa=round(sigma_peak, 2),
            allowable_hot_spot_mpa=round(allow_peak, 2),
            hot_spot_stress_utilization=round(util_peak, 3),
            hydrostatic_bottom_pressure_kpa=round(p_hydro_kpa, 2),
            bottom_plate_bending_stress_mpa=round(sigma_plate, 2),
            allowable_plate_bending_mpa=round(allow_plate, 2),
            bottom_plate_utilization=round(util_plate, 3),
            bulkhead_shear_stress_mpa=round(tau_bulk, 2),
            allowable_bulkhead_shear_mpa=round(allow_tau, 2),
            bulkhead_shear_utilization=round(util_bulk, 3),
            adequacy=adequacy_str,
            summary_message=summary
        )

    @classmethod
    def generate_node_elements(cls, *args, **kwargs) -> List[Dict[str, Any]]:
        """
        Generates 3D CAD elements for the Semi-Submersible Column-to-Pontoon Node.
        Accepts either (origin, params) or (params,) signature.
        """
        if len(args) >= 2:
            ox, oy, oz = args[0]
            params = args[1]
        elif len(args) == 1:
            if isinstance(args[0], SemiColumnPontoonNodeParameters):
                ox, oy, oz = (0.0, 0.0, 0.0)
                params = args[0]
            else:
                ox, oy, oz = args[0]
                params = kwargs.get("params", SemiColumnPontoonNodeParameters())
        else:
            ox, oy, oz = (0.0, 0.0, 0.0)
            params = kwargs.get("params", SemiColumnPontoonNodeParameters())

        elements = []
        elem_id = 45000
        
        col_d = params.column_outer_dia_m * 1000.0
        col_h = params.column_height_modeled_m * 1000.0
        pon_w = params.pontoon_width_m * 1000.0
        pon_h = params.pontoon_depth_m * 1000.0
        pon_l = params.pontoon_stub_length_m * 1000.0
        t_deck = params.pontoon_deck_thk_mm
        t_side = params.pontoon_side_shell_thk_mm
        r_knuckle = params.knuckle_radius_mm
        
        # 1. Main Corner Column Shell (Vertical cylindrical column stub)
        elem_id += 1
        elements.append({
            "id": elem_id,
            "name": f"SEMI_COLUMN_SHELL_DIA{int(col_d)}",
            "type": "COLUMN",
            "profile": f"CHS{int(col_d)}x{int(params.column_shell_thk_mm)}",
            "material": params.steel_grade,
            "class": "1", # Tekla blue main hull shell
            "cx": ox,
            "cy": oy,
            "cz": oz + pon_h + col_h / 2.0,
            "dx": col_d,
            "dy": col_d,
            "dz": col_h,
            "color": "#0284c7"
        })
        
        # 2. Pontoon Longitudinal Arm (Box girder extending along X-axis)
        elem_id += 1
        elements.append({
            "id": elem_id,
            "name": f"PONTOON_BOX_ARM_X_{int(pon_w)}x{int(pon_h)}",
            "type": "BEAM",
            "profile": f"BOX{int(pon_w)}x{int(pon_h)}x{int(t_deck)}",
            "material": params.steel_grade,
            "class": "1",
            "cx": ox + col_d / 2.0 + pon_l / 2.0,
            "cy": oy,
            "cz": oz + pon_h / 2.0,
            "dx": pon_l,
            "dy": pon_w,
            "dz": pon_h,
            "color": "#0369a1"
        })
        
        # 3. Pontoon Transverse Arm (Box girder extending along Y-axis for 90-deg corner node)
        elem_id += 1
        elements.append({
            "id": elem_id,
            "name": f"PONTOON_BOX_ARM_Y_{int(pon_w)}x{int(pon_h)}",
            "type": "BEAM",
            "profile": f"BOX{int(pon_w)}x{int(pon_h)}x{int(t_deck)}",
            "material": params.steel_grade,
            "class": "1",
            "cx": ox,
            "cy": oy + col_d / 2.0 + pon_l / 2.0,
            "cz": oz + pon_h / 2.0,
            "dx": pon_w,
            "dy": pon_l,
            "dz": pon_h,
            "color": "#0369a1"
        })
        
        # 4. Corner Knuckle Transition Curvature Plates (Heavy insert plates)
        for arm_angle, name_suffix in [(0.0, "X_ARM"), (90.0, "Y_ARM")]:
            elem_id += 1
            rad = math.radians(arm_angle)
            kx = ox + math.cos(rad) * (col_d / 2.0 + r_knuckle / 2.0)
            ky = oy + math.sin(rad) * (col_d / 2.0 + r_knuckle / 2.0)
            elements.append({
                "id": elem_id,
                "name": f"KNUCKLE_TRANSITION_INSERT_{name_suffix}",
                "type": "PLATE",
                "profile": f"PL{int(params.knuckle_insert_thk_mm)}*{int(pon_w)}*{int(r_knuckle)}",
                "material": params.steel_grade,
                "class": "6", # Cyan heavy insert
                "cx": kx,
                "cy": ky,
                "cz": oz + pon_h,
                "dx": r_knuckle,
                "dy": pon_w * 0.9,
                "dz": params.knuckle_insert_thk_mm,
                "color": "#06b6d4"
            })
            
        # 5. Internal Watertight Ring Bulkheads (Transverse bulkheads inside node)
        for i in range(params.num_watertight_bulkheads):
            elem_id += 1
            bx = ox + col_d / 4.0 + i * 3500.0
            elements.append({
                "id": elem_id,
                "name": f"WATERTIGHT_BULKHEAD_FRAME_{i+1}",
                "type": "PLATE",
                "profile": f"PL{int(params.bulkhead_plate_thk_mm)}*{int(pon_w)}*{int(pon_h)}",
                "material": params.steel_grade,
                "class": "5", # Magenta internal structural bulkhead
                "cx": bx,
                "cy": oy,
                "cz": oz + pon_h / 2.0,
                "dx": params.bulkhead_plate_thk_mm,
                "dy": pon_w * 0.95,
                "dz": pon_h * 0.95,
                "color": "#a855f7"
            })
            
            # Manhole access coaming on bulkhead
            elem_id += 1
            elements.append({
                "id": elem_id,
                "name": f"BULKHEAD_MANHOLE_COAMING_{i+1}",
                "type": "BEAM",
                "profile": f"CHS{int(params.manhole_dia_mm)}x12.5",
                "material": params.steel_grade,
                "class": "7", # Orange access ring
                "cx": bx,
                "cy": oy + 1200.0,
                "cz": oz + pon_h / 2.0,
                "dx": 200.0,
                "dy": params.manhole_dia_mm,
                "dz": params.manhole_dia_mm,
                "color": "#f97316"
            })
            
        # 6. Radial Diaphragms in Column Base (Radiating web frames)
        num_rad = max(4, params.num_column_radial_diaphragms)
        for r_idx in range(num_rad):
            elem_id += 1
            ang_rad = (2.0 * math.pi * r_idx) / num_rad
            diag_len = col_d * 0.45
            cx_diag = ox + (diag_len / 2.0) * math.cos(ang_rad)
            cy_diag = oy + (diag_len / 2.0) * math.sin(ang_rad)
            elements.append({
                "id": elem_id,
                "name": f"COLUMN_RADIAL_DIAPHRAGM_{r_idx+1}",
                "type": "PLATE",
                "profile": f"PL{int(params.radial_diaphragm_thk_mm)}*{int(diag_len)}*{int(pon_h)}",
                "material": params.steel_grade,
                "class": "4", # Yellow internal diaphragm
                "cx": cx_diag,
                "cy": cy_diag,
                "cz": oz + pon_h / 2.0,
                "dx": diag_len,
                "dy": params.radial_diaphragm_thk_mm,
                "dz": pon_h * 0.90,
                "color": "#eab308"
            })
            
        # 7. Pontoon Keel / Bottom Plating (Hydrostatic pressure hull base)
        elem_id += 1
        elements.append({
            "id": elem_id,
            "name": "PONTOON_BOTTOM_KEEL_PLATE",
            "type": "PLATE",
            "profile": f"PL{int(t_deck)}*{int(pon_w * 1.5)}*{int(pon_l * 1.5)}",
            "material": params.steel_grade,
            "class": "2", # Dark steel keel
            "cx": ox + col_d / 4.0,
            "cy": oy + col_d / 4.0,
            "cz": oz + t_deck / 2.0,
            "dx": pon_l * 1.2,
            "dy": pon_w * 1.2,
            "dz": t_deck,
            "color": "#334155"
        })

        return elements
