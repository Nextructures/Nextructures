"""
OpenBIM - Tension Leg Platform (TLP) Tendon Porch & Top Tie-Off Connector Engine (Tekla Component 1075)
Compliant with API RP 2T / DNVGL-RP-0043 / ABS TLP Rules.
"""

from __future__ import annotations
import math
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Any, Tuple


class TendonConnectorType(str, Enum):
    SPLIT_COLLET_LOCKDOWN = "SPLIT_COLLET_LOCKDOWN"   # Segmented forged alloy split-ring collet
    THREADED_NUT_LOCKDOWN = "THREADED_NUT_LOCKDOWN"   # Heavy buttress-threaded lockdown ring collar


class FlexJointType(str, Enum):
    SPHERICAL_ELASTOMERIC_FLEX = "SPHERICAL_ELASTOMERIC_FLEX" # Laminated spherical nitrile/steel flex element
    MECHANICAL_GIMBAL_UNIVERSAL = "MECHANICAL_GIMBAL_UNIVERSAL" # Dual-axis trunnion gimbal assembly


@dataclass
class TlpTendonPorchParameters:
    """Design parameters for TLP Tendon Porch & Top Tie-Off Connector (Component 1075)."""
    # Connector & Flex Joint
    connector_type: TendonConnectorType = TendonConnectorType.SPLIT_COLLET_LOCKDOWN
    flex_joint_type: FlexJointType = FlexJointType.SPHERICAL_ELASTOMERIC_FLEX
    
    # Tendon Pipe Geometry
    tendon_pipe_outer_dia_mm: float = 812.8        # 32" OD heavy tubular tendon pipe (mm)
    tendon_pipe_wall_thk_mm: float = 38.1          # Tendon wall thickness (mm)
    water_depth_m: float = 1200.0                  # Deepwater TLP water depth (m)
    
    # Tendon Tension Loads (API RP 2T)
    extreme_maximum_tension_kn: float = 24500.0    # 100-year storm maximum tendon tension (kN)
    minimum_pretension_kn: float = 8500.0          # Calm water installation pretension (kN)
    flex_joint_rotation_angle_deg: float = 3.5     # Maximum dynamic pitch/roll rotational angle (deg)
    
    # Porch Structural Geometry
    porch_cantilever_m: float = 2.6                # Radial extension from column shell (m)
    porch_shelf_width_m: float = 2.8               # Horizontal porch shelf width (m)
    porch_shelf_thk_mm: float = 80.0               # Machined landing top shelf plate thickness (mm)
    num_radial_gusset_webs: int = 4                # Number of vertical radial shear transfer gusset webs
    radial_gusset_thk_mm: float = 50.0             # Radial gusset web plate thickness (mm)
    entry_slot_width_mm: float = 950.0             # Side-entry pull-in installation slot width (mm)
    flex_bearing_seat_dia_mm: float = 1400.0       # Machined spherical landing seat diameter (mm)
    
    # TLP Column Hull Interface
    column_shell_dia_m: float = 18.0               # Corner column cylindrical outer diameter (m)
    column_shell_thk_mm: float = 35.0              # Hull column outer shell thickness (mm)
    column_wrapper_thk_mm: float = 40.0            # External cylindrical wrapper doubler plate (mm)
    
    # Material Specification
    steel_grade: str = "S460ML / High-Strength Offshore"
    yield_strength_mpa: float = 460.0              # Structural steel yield strength fy (MPa)


@dataclass
class TlpTendonPorchDesignReport:
    """Engineering verification report for TLP Tendon Porch & Top Tie-Off Connector."""
    extreme_tension_kn: float
    landing_seat_bearing_stress_mpa: float
    allowable_seat_bearing_mpa: float
    seat_bearing_utilization: float
    
    porch_shelf_bending_stress_mpa: float
    allowable_shelf_bending_mpa: float
    shelf_bending_utilization: float
    
    radial_gusset_shear_stress_mpa: float
    allowable_gusset_shear_mpa: float
    radial_gusset_shear_utilization: float
    
    column_hull_punching_stress_mpa: float
    allowable_column_punching_mpa: float
    column_punching_utilization: float
    
    flex_joint_strain_utilization: float
    
    adequacy: str
    summary_message: str


class TlpTendonPorchEngine:
    """
    Design and 3D modeling engine for TLP Tendon Porch & Top Tie-Off Connector (Tekla Component 1075).
    """

    @staticmethod
    def calculate_design(params: TlpTendonPorchParameters) -> TlpTendonPorchDesignReport:
        T_ext_kn = params.extreme_maximum_tension_kn
        
        # 1. Machined Spherical Landing Seat Bearing Stress
        # Annular contact seat area between flex bearing housing and porch top shelf
        d_outer_seat_mm = params.flex_bearing_seat_dia_mm
        d_inner_seat_mm = params.entry_slot_width_mm
        A_seat_mm2 = (math.pi / 4.0) * (d_outer_seat_mm ** 2 - d_inner_seat_mm ** 2)
        # Deduct side entry slot sector (~ 75 degrees)
        slot_factor = (360.0 - 75.0) / 360.0
        A_seat_eff_mm2 = A_seat_mm2 * slot_factor
        
        sigma_seat_mpa = (T_ext_kn * 1000.0) / max(1.0, A_seat_eff_mm2)
        # Bearing allowable under confined machined shoulder per API RP 2T: 1.50 * fy
        allowable_seat_mpa = 1.50 * params.yield_strength_mpa
        seat_util = sigma_seat_mpa / allowable_seat_mpa
        
        # 2. Porch Box Girder Cantilever Bending (Top Shelf Tension / Bottom Shelf Compression Couple)
        # Eccentricity from column face to tendon center
        e_cant_m = params.porch_cantilever_m * 0.70
        M_porch_knm = T_ext_kn * e_cant_m
        h_porch_m = 2.8 # Porch vertical bracket depth between top and bottom shelves (m)
        
        # Primary cantilever tension force in top shelf: F = M / h
        F_shelf_kn = M_porch_knm / max(0.5, h_porch_m)
        w_shelf_mm = params.porch_shelf_width_m * 1000.0
        t_shelf_mm = params.porch_shelf_thk_mm
        A_shelf_mm2 = w_shelf_mm * t_shelf_mm
        sigma_membrane_mpa = (F_shelf_kn * 1000.0) / max(1.0, A_shelf_mm2)
        
        # Local plate bending between radial gusset webs (reinforced by machined forged seat collar)
        s_gusset_mm = (w_shelf_mm - 200.0) / max(1, params.num_radial_gusset_webs - 1)
        p_gusset_kn = T_ext_kn / max(1, params.num_radial_gusset_webs)
        M_local_knm = (p_gusset_kn * (s_gusset_mm / 1000.0)) / 12.0 # Fixed-end moment across radial gussets
        t_eff_shelf_mm = params.porch_shelf_thk_mm + 70.0 # Effective thickness with forged landing collar
        b_eff_mm = min(w_shelf_mm, 1800.0)
        Z_local_mm3 = (b_eff_mm * (t_eff_shelf_mm ** 2)) / 6.0
        sigma_local_mpa = (M_local_knm * 1e6) / max(1.0, Z_local_mm3)
        
        sigma_shelf_mpa = sigma_membrane_mpa + sigma_local_mpa
        allowable_shelf_mpa = 0.66 * params.yield_strength_mpa
        shelf_util = sigma_shelf_mpa / allowable_shelf_mpa
        
        # 3. Radial Gusset Vertical Shear Transfer
        # Vertical load distributed into N radial gussets
        h_gusset_mm = 2200.0
        t_gusset_mm = params.radial_gusset_thk_mm
        A_gusset_shear_mm2 = params.num_radial_gusset_webs * (h_gusset_mm * t_gusset_mm)
        tau_gusset_mpa = (T_ext_kn * 1000.0) / max(1.0, A_gusset_shear_mm2)
        allowable_gusset_shear_mpa = 0.40 * params.yield_strength_mpa
        gusset_util = tau_gusset_mpa / allowable_gusset_shear_mpa
        
        # 4. TLP Column Hull Shell Punching Shear
        # Upward force reacted into column cylindrical shell + wrapper doubler plate
        t_shell_tot_mm = params.column_shell_thk_mm + params.column_wrapper_thk_mm
        perimeter_contact_mm = 2.0 * (w_shelf_mm + h_gusset_mm)
        tau_hull_mpa = (T_ext_kn * 1000.0) / max(1.0, perimeter_contact_mm * t_shell_tot_mm)
        allowable_hull_shear_mpa = 0.40 * params.yield_strength_mpa
        hull_punching_util = tau_hull_mpa / allowable_hull_shear_mpa
        
        # 5. Elastomeric Flex Joint Angular Rotation Shear Strain
        # Nitrile elastomer pads rated for 4.5 deg dynamic rotation
        allowable_rot_deg = 4.5
        flex_strain_util = params.flex_joint_rotation_angle_deg / allowable_rot_deg
        
        max_util = max(seat_util, shelf_util, gusset_util, hull_punching_util, flex_strain_util)
        adequacy = "ADEQUATE" if max_util <= 1.0 else "REVISE"
        
        summary = (
            f"TLP Tendon Porch (1075): Status = {adequacy} (Max Util = {max_util:.2f}). "
            f"Extreme Tension = {T_ext_kn:.0f} kN, Shoulder Bearing = {sigma_seat_mpa:.1f} MPa ({seat_util:.2f}), "
            f"Shelf Bending = {sigma_shelf_mpa:.1f} MPa ({shelf_util:.2f}), Gusset Shear = {tau_gusset_mpa:.1f} MPa ({gusset_util:.2f}), "
            f"Hull Punching = {tau_hull_mpa:.1f} MPa ({hull_punching_util:.2f}), Flex Rot Util = {flex_strain_util:.2f}."
        )

        return TlpTendonPorchDesignReport(
            extreme_tension_kn=round(T_ext_kn, 1),
            landing_seat_bearing_stress_mpa=round(sigma_seat_mpa, 1),
            allowable_seat_bearing_mpa=round(allowable_seat_mpa, 1),
            seat_bearing_utilization=round(seat_util, 3),
            porch_shelf_bending_stress_mpa=round(sigma_shelf_mpa, 1),
            allowable_shelf_bending_mpa=round(allowable_shelf_mpa, 1),
            shelf_bending_utilization=round(shelf_util, 3),
            radial_gusset_shear_stress_mpa=round(tau_gusset_mpa, 1),
            allowable_gusset_shear_mpa=round(allowable_gusset_shear_mpa, 1),
            radial_gusset_shear_utilization=round(gusset_util, 3),
            column_hull_punching_stress_mpa=round(tau_hull_mpa, 1),
            allowable_column_punching_mpa=round(allowable_hull_shear_mpa, 1),
            column_punching_utilization=round(hull_punching_util, 3),
            flex_joint_strain_utilization=round(flex_strain_util, 3),
            adequacy=adequacy,
            summary_message=summary
        )

    @staticmethod
    def generate_tendon_porch_elements(
        origin: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        params: TlpTendonPorchParameters = None
    ) -> List[Dict[str, Any]]:
        """
        Generates 3D CAD elements for TLP Tendon Porch & Top Tie-Off Connector (Tekla Component 1075).
        """
        if isinstance(origin, TlpTendonPorchParameters):
            params = origin
            origin = (0.0, 0.0, 0.0)
        elif params is None:
            params = TlpTendonPorchParameters()

        ox, oy, oz = origin
        L_cant = params.porch_cantilever_m * 1000.0   # mm
        w_shelf = params.porch_shelf_width_m * 1000.0 # mm
        t_shelf = params.porch_shelf_thk_mm           # mm
        t_wrap = params.column_wrapper_thk_mm         # mm
        tendon_od = params.tendon_pipe_outer_dia_mm   # mm
        seat_d = params.flex_bearing_seat_dia_mm       # mm
        slot_w = params.entry_slot_width_mm           # mm

        elements: List[Dict[str, Any]] = []
        elem_id = 75000

        # 1. Column Cylindrical Shell Wrapper Doubler Plate
        elem_id += 1
        h_porch = 2800.0
        elements.append({
            "id": elem_id,
            "name": f"COLUMN_WRAPPER_DOUBLER_PLATE_PL{int(t_wrap)}",
            "type": "PLATE",
            "profile": f"PL{int(t_wrap)}*{int(w_shelf + 800.0)}*{int(h_porch)}",
            "material": params.steel_grade,
            "class": "5", # Purple reinforcement
            "cx": ox - t_wrap / 2.0,
            "cy": oy,
            "cz": oz,
            "dx": t_wrap,
            "dy": w_shelf + 800.0,
            "dz": h_porch,
            "color": "#9333ea"
        })

        # 2. Porch Top Landing Shelf Ring Girder Plate
        elem_id += 1
        shelf_top_z = oz + h_porch / 2.0 - t_shelf / 2.0
        elements.append({
            "id": elem_id,
            "name": f"PORCH_TOP_LANDING_SHELF_PL{int(t_shelf)}",
            "type": "PLATE",
            "profile": f"PL{int(t_shelf)}*{int(L_cant)}*{int(w_shelf)}",
            "material": params.steel_grade,
            "class": "1",
            "cx": ox + L_cant / 2.0,
            "cy": oy,
            "cz": shelf_top_z,
            "dx": L_cant,
            "dy": w_shelf,
            "dz": t_shelf,
            "color": "#475569"
        })

        # 3. Porch Bottom Horizontal Shelf Plate
        elem_id += 1
        shelf_bot_z = oz - h_porch / 2.0 + 25.0
        elements.append({
            "id": elem_id,
            "name": "PORCH_BOTTOM_SHELF_PL50",
            "type": "PLATE",
            "profile": f"PL50*{int(L_cant)}*{int(w_shelf)}",
            "material": params.steel_grade,
            "class": "1",
            "cx": ox + L_cant / 2.0,
            "cy": oy,
            "cz": shelf_bot_z,
            "dx": L_cant,
            "dy": w_shelf,
            "dz": 50.0,
            "color": "#334155"
        })

        # 4. Vertical Radial Shear Gusset Web Plates
        n_gussets = params.num_radial_gusset_webs
        t_gusset = params.radial_gusset_thk_mm
        spacing_y = (w_shelf - 200.0) / max(1, n_gussets - 1)
        h_gus = h_porch - t_shelf - 50.0
        for i in range(n_gussets):
            elem_id += 1
            gy = oy - (w_shelf - 200.0) / 2.0 + i * spacing_y
            elements.append({
                "id": elem_id,
                "name": f"RADIAL_SHEAR_GUSSET_WEB_{i+1}",
                "type": "PLATE",
                "profile": f"PL{int(t_gusset)}*{int(L_cant - 200.0)}*{int(h_gus)}",
                "material": params.steel_grade,
                "class": "2",
                "cx": ox + (L_cant - 200.0) / 2.0,
                "cy": gy,
                "cz": oz,
                "dx": L_cant - 200.0,
                "dy": t_gusset,
                "dz": h_gus,
                "color": "#64748b"
            })

        # 5. Tendon Installation Entry Slot Guide Horns (Chamfered pull-in mouth)
        for side, y_sign in [("Port", -1), ("Starboard", 1)]:
            elem_id += 1
            guide_y = oy + y_sign * (slot_w / 2.0 + 40.0)
            elements.append({
                "id": elem_id,
                "name": f"PULL_IN_GUIDE_HORN_{side.upper()}",
                "type": "PLATE",
                "profile": "PL40*600*1200",
                "material": params.steel_grade,
                "class": "7", # Orange guide horns
                "cx": ox + L_cant + 150.0,
                "cy": guide_y,
                "cz": shelf_top_z + 400.0,
                "dx": 400.0,
                "dy": 40.0,
                "dz": 800.0,
                "color": "#f97316"
            })

        # 6. Spherical Elastomeric Flex Joint Bearing Housing
        elem_id += 1
        tendon_cx = ox + L_cant * 0.70
        elements.append({
            "id": elem_id,
            "name": f"SPHERICAL_FLEX_JOINT_HOUSING_DIA{int(seat_d)}",
            "type": "BEAM",
            "profile": f"FLEX_JOINT_DIA{int(seat_d)}x900",
            "material": "Forged Alloy & Nitrile Elastomer",
            "class": "6", # Cyan flex joint
            "cx": tendon_cx,
            "cy": oy,
            "cz": shelf_top_z + 450.0,
            "dx": seat_d,
            "dy": seat_d,
            "dz": 900.0,
            "color": "#06b6d4"
        })

        # 7. Forged Split-Ring Lockdown Collet Collar
        elem_id += 1
        collet_d = seat_d * 0.85
        elements.append({
            "id": elem_id,
            "name": f"LOCKDOWN_COLLET_COLLAR_{params.connector_type.name}",
            "type": "BEAM",
            "profile": f"LOCKDOWN_COLLET_{int(collet_d)}x400",
            "material": "High-Strength Forged Alloy 4340",
            "class": "13", # Gold/Yellow collar
            "cx": tendon_cx,
            "cy": oy,
            "cz": shelf_top_z + 1050.0,
            "dx": collet_d,
            "dy": collet_d,
            "dz": 400.0,
            "color": "#eab308"
        })

        # 8. Main Tubular Tether Tendon Pipe (Extending downward into deepwater ocean)
        elem_id += 1
        tendon_len = 5000.0
        elements.append({
            "id": elem_id,
            "name": f"TLP_TETHER_TENDON_PIPE_CHS{int(tendon_od)}x{int(params.tendon_pipe_wall_thk_mm)}",
            "type": "COLUMN",
            "profile": f"CHS{int(tendon_od)}x{int(params.tendon_pipe_wall_thk_mm)}",
            "material": "Grade X70 / S460 TLP Tendon Steel",
            "class": "7",
            "cx": tendon_cx,
            "cy": oy,
            "cz": shelf_top_z - tendon_len / 2.0,
            "dx": tendon_od,
            "dy": tendon_od,
            "dz": tendon_len,
            "color": "#f59e0b"
        })

        return elements
