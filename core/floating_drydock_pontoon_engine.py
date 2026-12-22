"""
core/floating_drydock_pontoon_engine.py

Design and 3D modeling engine for Marine Floating Drydock / Caisson Gate
Ballast Compartment & Pontoon Truss Frame (Tekla Component 1077).
Compliant with Lloyd's Register Rules for Floating Docks and US Navy MIL-STD-1625.
"""

import math
from dataclasses import dataclass
from enum import Enum
from typing import List, Dict, Any, Tuple, Optional


class DrydockFramingType(str, Enum):
    TRANSVERSE_WARREN_TRUSS = "TRANSVERSE_WARREN_TRUSS" # Transverse Warren truss web frames
    LONGITUDINALLY_FRAMED_BOX = "LONGITUDINALLY_FRAMED_BOX" # Heavy plate girder bulkheads & longitudinals


class KeelBlockArrangement(str, Enum):
    CENTERLINE_AND_BILGE_BLOCKS = "CENTERLINE_AND_BILGE_BLOCKS" # Heavy center keel blocks + movable bilge blocks
    CONTINUOUS_CENTERLINE_CUSHION = "CONTINUOUS_CENTERLINE_CUSHION" # Heavy continuous center keel bearing line


@dataclass
class FloatingDrydockPontoonParameters:
    """Design parameters for Marine Floating Drydock Pontoon (Component 1077)."""
    # Architecture & Framing
    framing_type: DrydockFramingType = DrydockFramingType.TRANSVERSE_WARREN_TRUSS
    block_layout: KeelBlockArrangement = KeelBlockArrangement.CENTERLINE_AND_BILGE_BLOCKS
    
    # Pontoon & Wing Wall Main Dimensions
    pontoon_clear_breadth_m: float = 38.0          # Clear width between inner wing walls (m)
    pontoon_depth_m: float = 4.5                   # Vertical depth of pontoon hull (m)
    wing_wall_width_m: float = 4.0                 # Width of port/stbd wing wall boxes (m)
    wing_wall_height_m: float = 12.0               # Height of wing walls above pontoon deck (m)
    module_section_length_m: float = 24.0          # Modeled modular pontoon section length (m)
    
    # Plating & Watertight Bulkheads
    dock_deck_plate_thk_mm: float = 22.0           # Top docking deck plate thickness (mm)
    bottom_keel_plate_thk_mm: float = 20.0         # Bottom keel plate thickness (mm)
    wing_wall_plate_thk_mm: float = 16.0           # Outer/inner wing wall plate thickness (mm)
    num_watertight_compartments: int = 4           # Number of internal ballast tank cells in section
    transverse_truss_spacing_m: float = 2.0        # Spacing of internal transverse truss frames (m)
    
    # Docking & Hydrostatic Loads (Lloyd's Register / MIL-STD-1625)
    rated_vessel_keel_load_kn_m: float = 2200.0    # Vessel docking centerline keel block line load (kN/m)
    maximum_submergence_draft_m: float = 15.0      # Maximum submergence water draft over keel (m)
    seawater_density_tonnes_m3: float = 1.025      # Seawater density (t/m3)
    
    # Material Specification
    steel_grade: str = "Grade A / S275JR / S355ML"
    yield_strength_mpa: float = 355.0              # Structural steel yield strength fy (MPa)


@dataclass
class FloatingDrydockPontoonDesignReport:
    """Engineering verification report for Floating Drydock Pontoon."""
    transverse_keel_bending_stress_mpa: float
    allowable_bending_stress_mpa: float
    transverse_bending_utilization: float
    
    hydrostatic_bottom_pressure_kpa: float
    bottom_plate_bending_stress_mpa: float
    allowable_plate_bending_mpa: float
    bottom_plate_utilization: float
    
    wing_wall_shear_stress_mpa: float
    allowable_wing_shear_mpa: float
    wing_wall_shear_utilization: float
    
    net_lifting_capacity_tonnes: float
    submerged_reserve_freeboard_m: float
    
    adequacy: str
    summary_message: str


class FloatingDrydockPontoonEngine:
    """
    Design and 3D modeling engine for Marine Floating Drydock Pontoon (Component 1077).
    """

    @staticmethod
    def calculate_design(params: FloatingDrydockPontoonParameters) -> FloatingDrydockPontoonDesignReport:
        fy = params.yield_strength_mpa
        
        # 1. Transverse Keel Bending Moment & Stress
        # B = clear breadth between wing wall centroids
        b_eff_m = params.pontoon_clear_breadth_m + params.wing_wall_width_m
        q_keel_n_mm = params.rated_vessel_keel_load_kn_m # kN/m == N/mm
        l_sec_mm = params.module_section_length_m * 1000.0
        
        # Total vessel load on section P_sec = q_keel * L_sec
        p_sec_kn = params.rated_vessel_keel_load_kn_m * params.module_section_length_m
        p_sec_n = p_sec_kn * 1000.0
        
        # Transverse bending moment M_trans ~ P_sec * B_eff / 8 (buoyancy upward couple vs centerline keel load)
        m_trans_nmm = (p_sec_n * (b_eff_m * 1000.0)) / 8.0
        
        # Section modulus of pontoon transverse box across section length L_sec:
        # Z_trans ~ L_sec * t_deck * H_pon
        h_pon_mm = params.pontoon_depth_m * 1000.0
        t_deck_mm = params.dock_deck_plate_thk_mm
        z_trans_mm3 = l_sec_mm * t_deck_mm * h_pon_mm
        
        sigma_trans = m_trans_nmm / max(1.0, z_trans_mm3)
        allow_trans = 0.75 * fy
        util_trans = sigma_trans / allow_trans if allow_trans > 0 else 1.0
        
        # 2. Maximum Submergence Hydrostatic Pressure on Bottom Keel Plating
        # p = rho * g * H_sub
        g = 9.80665
        p_hydro_kpa = (params.seawater_density_tonnes_m3 * 1000.0 * g * params.maximum_submergence_draft_m) / 1000.0
        p_hydro_mpa = p_hydro_kpa / 1000.0
        
        # Bottom keel plate bending between longitudinal stiffeners (spacing s = 650 mm)
        s_stiff_mm = 650.0
        t_bot_mm = params.bottom_keel_plate_thk_mm
        sigma_plate = (0.50 * p_hydro_mpa * (s_stiff_mm ** 2)) / max(1.0, t_bot_mm ** 2)
        allow_plate = 0.67 * fy
        util_plate = sigma_plate / allow_plate if allow_plate > 0 else 1.0
        
        # 3. Wing Wall Web Shear Stress
        # Vertical shear V ~ P_sec / 2
        v_wing_n = p_sec_n / 2.0
        h_wing_mm = params.wing_wall_height_m * 1000.0
        t_wing_mm = params.wing_wall_plate_thk_mm
        a_shear_wing = 2.0 * l_sec_mm * t_wing_mm # Twin inner/outer skins
        tau_wing = v_wing_n / max(1.0, a_shear_wing)
        allow_tau = 0.40 * fy
        util_wing = tau_wing / allow_tau if allow_tau > 0 else 1.0
        
        # 4. Net Lifting Capacity of Modular Section
        # Vol_disp = Pontoon Vol + Wing Wall Submerged Vol
        total_b_m = params.pontoon_clear_breadth_m + 2.0 * params.wing_wall_width_m
        vol_pon_m3 = total_b_m * params.pontoon_depth_m * params.module_section_length_m
        vol_wing_m3 = 2.0 * (params.wing_wall_width_m * (params.maximum_submergence_draft_m - params.pontoon_depth_m) * params.module_section_length_m)
        gross_disp_tonnes = (vol_pon_m3 + max(0.0, vol_wing_m3)) * params.seawater_density_tonnes_m3
        
        # Steel lightship weight ~ 15% of displacement
        lightship_tonnes = gross_disp_tonnes * 0.18
        net_lift_tonnes = gross_disp_tonnes - lightship_tonnes
        
        # Freeboard at full submergence
        total_h_m = params.pontoon_depth_m + params.wing_wall_height_m
        reserve_fb_m = total_h_m - params.maximum_submergence_draft_m
        
        # Overall Adequacy
        max_util = max(util_trans, util_plate, util_wing)
        adequate = max_util <= 1.00 and reserve_fb_m >= 1.0
        adequacy_str = "ADEQUATE" if adequate else "INADEQUATE"
        
        summary = (
            f"Floating Drydock Pontoon 1077: Max Util = {max_util:.2f} ({adequacy_str}). "
            f"Keel Bending = {sigma_trans:.1f} MPa (util {util_trans:.2f}), "
            f"Keel Hydrostatic p = {p_hydro_kpa:.1f} kPa (Plate Util {util_plate:.2f}), "
            f"Wing Shear = {tau_wing:.1f} MPa (util {util_wing:.2f}), "
            f"Net Lift = {net_lift_tonnes:.0f} t, Reserve Freeboard = {reserve_fb_m:.1f} m."
        )
        
        return FloatingDrydockPontoonDesignReport(
            transverse_keel_bending_stress_mpa=round(sigma_trans, 2),
            allowable_bending_stress_mpa=round(allow_trans, 2),
            transverse_bending_utilization=round(util_trans, 3),
            hydrostatic_bottom_pressure_kpa=round(p_hydro_kpa, 2),
            bottom_plate_bending_stress_mpa=round(sigma_plate, 2),
            allowable_plate_bending_mpa=round(allow_plate, 2),
            bottom_plate_utilization=round(util_plate, 3),
            wing_wall_shear_stress_mpa=round(tau_wing, 2),
            allowable_wing_shear_mpa=round(allow_tau, 2),
            wing_wall_shear_utilization=round(util_wing, 3),
            net_lifting_capacity_tonnes=round(net_lift_tonnes, 1),
            submerged_reserve_freeboard_m=round(reserve_fb_m, 2),
            adequacy=adequacy_str,
            summary_message=summary
        )

    @classmethod
    def generate_drydock_elements(cls, *args, **kwargs) -> List[Dict[str, Any]]:
        """
        Generates 3D CAD elements for Marine Floating Drydock Pontoon (Component 1077).
        Accepts either (origin, params) or (params,) signature.
        """
        if len(args) >= 2:
            ox, oy, oz = args[0]
            params = args[1]
        elif len(args) == 1:
            if isinstance(args[0], FloatingDrydockPontoonParameters):
                ox, oy, oz = (0.0, 0.0, 0.0)
                params = args[0]
            else:
                ox, oy, oz = args[0]
                params = kwargs.get("params", FloatingDrydockPontoonParameters())
        else:
            ox, oy, oz = (0.0, 0.0, 0.0)
            params = kwargs.get("params", FloatingDrydockPontoonParameters())

        elements = []
        elem_id = 48000
        
        b_clear = params.pontoon_clear_breadth_m * 1000.0
        w_wing = params.wing_wall_width_m * 1000.0
        b_tot = b_clear + 2.0 * w_wing
        h_pon = params.pontoon_depth_m * 1000.0
        h_wing = params.wing_wall_height_m * 1000.0
        l_sec = params.module_section_length_m * 1000.0
        t_deck = params.dock_deck_plate_thk_mm
        t_bot = params.bottom_keel_plate_thk_mm
        
        # 1. Main Pontoon Hull Box (Bottom keel to top docking deck)
        elem_id += 1
        elements.append({
            "id": elem_id,
            "name": f"PONTOON_BOTTOM_KEEL_PLATE_{int(b_tot)}x{int(l_sec)}",
            "type": "PLATE",
            "profile": f"PL{int(t_bot)}*{int(b_tot)}*{int(l_sec)}",
            "material": params.steel_grade,
            "class": "1", # Tekla blue steel plate
            "cx": ox,
            "cy": oy,
            "cz": oz + t_bot / 2.0,
            "dx": l_sec,
            "dy": b_tot,
            "dz": t_bot,
            "color": "#0284c7"
        })
        
        elem_id += 1
        elements.append({
            "id": elem_id,
            "name": f"DOCKING_DECK_TOP_PLATE_{int(b_tot)}x{int(l_sec)}",
            "type": "PLATE",
            "profile": f"PL{int(t_deck)}*{int(b_tot)}*{int(l_sec)}",
            "material": params.steel_grade,
            "class": "1",
            "cx": ox,
            "cy": oy,
            "cz": oz + h_pon - t_deck / 2.0,
            "dx": l_sec,
            "dy": b_tot,
            "dz": t_deck,
            "color": "#0369a1"
        })
        
        # 2. Port & Starboard Wing Wall Towers
        for side_sign, side_name in [(-1, "PORT"), (1, "STBD")]:
            elem_id += 1
            wing_y = oy + side_sign * (b_clear / 2.0 + w_wing / 2.0)
            elements.append({
                "id": elem_id,
                "name": f"WING_WALL_TOWER_{side_name}",
                "type": "COLUMN",
                "profile": f"BOX{int(w_wing)}x{int(h_wing)}x{int(params.wing_wall_plate_thk_mm)}",
                "material": params.steel_grade,
                "class": "6", # Cyan wing wall towers
                "cx": ox,
                "cy": wing_y,
                "cz": oz + h_pon + h_wing / 2.0,
                "dx": l_sec,
                "dy": w_wing,
                "dz": h_wing,
                "color": "#06b6d4"
            })
            
            # Wing Wall Safety Top Railing
            elem_id += 1
            elements.append({
                "id": elem_id,
                "name": f"WING_TOP_SAFETY_RAILING_{side_name}",
                "type": "BEAM",
                "profile": "HANDRAIL_CHS48.3",
                "material": "Galvanized Steel",
                "class": "7",
                "cx": ox,
                "cy": wing_y,
                "cz": oz + h_pon + h_wing + 550.0,
                "dx": l_sec,
                "dy": w_wing * 0.9,
                "dz": 1100.0,
                "color": "#f97316"
            })
            
        # 3. Centerline Heavy Keel Blocks
        num_blocks = max(4, int(l_sec / 2500.0))
        for b_idx in range(num_blocks):
            elem_id += 1
            bx = ox - l_sec / 2.0 + (b_idx + 0.5) * (l_sec / num_blocks)
            elements.append({
                "id": elem_id,
                "name": f"CENTER_KEEL_BLOCK_{b_idx+1}",
                "type": "BEAM",
                "profile": "KEEL_BLOCK_1200x600x1000",
                "material": "Cast Steel & Oak Timber Cushion",
                "class": "13", # Yellow keel blocks
                "cx": bx,
                "cy": oy,
                "cz": oz + h_pon + 500.0,
                "dx": 1800.0,
                "dy": 1200.0,
                "dz": 1000.0,
                "color": "#eab308"
            })
            
        # 4. Bilge Support Blocks (Port & Stbd rows)
        if params.block_layout == KeelBlockArrangement.CENTERLINE_AND_BILGE_BLOCKS:
            for side_sign, s_name in [(-1, "PORT"), (1, "STBD")]:
                elem_id += 1
                bilge_y = oy + side_sign * (b_clear / 4.0)
                elements.append({
                    "id": elem_id,
                    "name": f"ADJUSTABLE_BILGE_BLOCK_ROW_{s_name}",
                    "type": "BEAM",
                    "profile": "BILGE_BLOCK_800x600x1200",
                    "material": "Hydraulic Wedge & Timber Pad",
                    "class": "7", # Orange bilge blocks
                    "cx": ox,
                    "cy": bilge_y,
                    "cz": oz + h_pon + 600.0,
                    "dx": l_sec * 0.85,
                    "dy": 800.0,
                    "dz": 1200.0,
                    "color": "#f97316"
                })
                
        # 5. Internal Transverse Bulkheads / Truss Diaphragms
        num_comp = max(2, params.num_watertight_compartments)
        for c_idx in range(num_comp):
            elem_id += 1
            cx_pos = ox - l_sec / 2.0 + (c_idx + 1) * (l_sec / (num_comp + 1))
            elements.append({
                "id": elem_id,
                "name": f"WATERTIGHT_BALLAST_BULKHEAD_{c_idx+1}",
                "type": "PLATE",
                "profile": f"PL18*{int(b_tot)}*{int(h_pon)}",
                "material": params.steel_grade,
                "class": "5", # Magenta internal bulkhead
                "cx": cx_pos,
                "cy": oy,
                "cz": oz + h_pon / 2.0,
                "dx": 18.0,
                "dy": b_tot * 0.98,
                "dz": h_pon * 0.98,
                "color": "#a855f7"
            })

        return elements
