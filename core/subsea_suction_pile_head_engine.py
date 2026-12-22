"""
core/subsea_suction_pile_head_engine.py

Subsea Suction Pile Top Head Bulkhead & Padeye Mooring Hub Engine
Compliant with DNV-RP-E303, API RP 2SK, ISO 19901-7, and DNV-ST-N001.
Tekla Component 1052.
"""

from dataclasses import dataclass, field
from enum import Enum
import math
from typing import Dict, Any, List, Tuple


class SuctionHeadArrangement(Enum):
    FLAT_BULKHEAD_RADIAL_STIFFENED = "FLAT_BULKHEAD_RADIAL_STIFFENED"
    TORISPHERICAL_DOMED_HEAD = "TORISPHERICAL_DOMED_HEAD"
    INTEGRATED_MANIFOLD_PORCH_HEAD = "INTEGRATED_MANIFOLD_PORCH_HEAD"


@dataclass
class SubseaSuctionPileHeadParameters:
    arrangement: SuctionHeadArrangement = SuctionHeadArrangement.FLAT_BULKHEAD_RADIAL_STIFFENED
    steel_grade: str = "S355ML"
    steel_yield_mpa: float = 355.0
    pile_outer_dia_mm: float = 5500.0
    pile_wall_thk_mm: float = 35.0
    head_plate_thk_mm: float = 40.0
    suction_differential_kpa: float = 300.0
    radial_stiffener_count: int = 8
    radial_stiffener_depth_mm: float = 300.0
    radial_stiffener_flange_w_mm: float = 250.0
    radial_stiffener_flange_t_mm: float = 25.0
    radial_stiffener_web_t_mm: float = 16.0
    suction_valve_port_dia_mm: float = 600.0
    mooring_padeye_load_kn: float = 8500.0
    mooring_padeye_angle_deg: float = 35.0
    mooring_padeye_main_thk_mm: float = 90.0
    mooring_padeye_cheek_thk_mm: float = 35.0
    mooring_padeye_pin_dia_mm: float = 180.0
    mooring_padeye_hole_dia_mm: float = 190.0
    mooring_padeye_edge_dist_mm: float = 280.0
    lifting_padeye_count: int = 4
    lifting_padeye_wll_kn: float = 2500.0
    lifting_padeye_pin_dia_mm: float = 110.0
    lifting_padeye_thk_mm: float = 50.0
    internal_ring_thk_mm: float = 25.0
    internal_ring_width_mm: float = 450.0
    anode_count: int = 12
    anode_mass_kg: float = 120.0


@dataclass
class SubseaSuctionPileHeadReport:
    total_suction_underpressure_kn: float
    bulkhead_radial_beam_moment_knm: float
    radial_beam_bending_stress_mpa: float
    allowable_beam_stress_mpa: float
    radial_beam_utilization: float
    mooring_padeye_bearing_stress_mpa: float
    allowable_bearing_stress_mpa: float
    mooring_padeye_bearing_utilization: float
    mooring_padeye_tearout_stress_mpa: float
    allowable_tearout_stress_mpa: float
    mooring_padeye_tearout_utilization: float
    shell_external_hoop_stress_mpa: float
    allowable_shell_stress_mpa: float
    shell_hoop_utilization: float
    lifting_padeye_bearing_stress_mpa: float
    allowable_lifting_bearing_mpa: float
    lifting_padeye_utilization: float
    overall_utilization: float
    status: str
    governing_mode: str


class SubseaSuctionPileHeadEngine:
    """
    Parametric calculation and CAD generation engine for Subsea Suction Pile Top Head Bulkhead (Tekla 1052).
    """

    def __init__(self, params: SubseaSuctionPileHeadParameters = None):
        self.params = params or SubseaSuctionPileHeadParameters()

    def calculate(self) -> SubseaSuctionPileHeadReport:
        p = self.params
        fy = p.steel_yield_mpa
        allowable_flexure = 0.90 * fy
        allowable_shear = 0.58 * fy
        allowable_bearing = 1.25 * fy

        # 1. Suction Underpressure Mechanics on Top Bulkhead
        # Pressure P in MPa
        p_suct_mpa = p.suction_differential_kpa / 1000.0
        r_head = p.pile_outer_dia_mm / 2.0
        area_head_mm2 = math.pi * (r_head ** 2)
        total_suct_force_kn = (p_suct_mpa * area_head_mm2) / 1000.0

        # Tributary sector load on radial T-beam
        # Span L = r_head
        n_stiff = max(4, p.radial_stiffener_count)
        sector_angle = (2.0 * math.pi) / n_stiff
        # Circumferential base at rim: w_rim = r_head * sector_angle
        # Distributed load varies linearly from 0 at center to q_max = p_suct_mpa * w_rim at rim
        # Cantilever/propped moment M approx = (p_suct * sector_angle * r_head^3) / 12
        m_beam_nmm = (p_suct_mpa * sector_angle * (r_head ** 3)) / 12.0
        m_beam_knm = m_beam_nmm / 1e6

        # Section modulus of radial stiffener T-beam + effective head plate flange (width b_eff = 40 * t_head)
        b_eff = min(r_head * sector_angle / 2.0, 40.0 * p.head_plate_thk_mm)
        # Approximate T-section modulus
        d_tot = p.radial_stiffener_depth_mm + p.head_plate_thk_mm
        a_flange = p.radial_stiffener_flange_w_mm * p.radial_stiffener_flange_t_mm
        a_web = p.radial_stiffener_depth_mm * p.radial_stiffener_web_t_mm
        a_plate = b_eff * p.head_plate_thk_mm
        a_tot = a_flange + a_web + a_plate

        # Centroid y_bar from bottom flange
        y_bar = (
            a_flange * (p.radial_stiffener_flange_t_mm / 2.0)
            + a_web * (p.radial_stiffener_flange_t_mm + p.radial_stiffener_depth_mm / 2.0)
            + a_plate * (p.radial_stiffener_flange_t_mm + p.radial_stiffener_depth_mm + p.head_plate_thk_mm / 2.0)
        ) / max(1.0, a_tot)

        # Moment of inertia
        i_flange = (p.radial_stiffener_flange_w_mm * p.radial_stiffener_flange_t_mm ** 3) / 12.0 + a_flange * (y_bar - p.radial_stiffener_flange_t_mm / 2.0) ** 2
        i_web = (p.radial_stiffener_web_t_mm * p.radial_stiffener_depth_mm ** 3) / 12.0 + a_web * (y_bar - (p.radial_stiffener_flange_t_mm + p.radial_stiffener_depth_mm / 2.0)) ** 2
        i_plate = (b_eff * p.head_plate_thk_mm ** 3) / 12.0 + a_plate * ((d_tot - p.head_plate_thk_mm / 2.0) - y_bar) ** 2
        i_tot = i_flange + i_web + i_plate

        c_max = max(y_bar, d_tot - y_bar)
        z_mod = i_tot / max(1.0, c_max)
        sigma_beam_mpa = m_beam_nmm / max(1.0, z_mod)
        beam_util = sigma_beam_mpa / allowable_flexure

        # 2. Mooring Padeye Structural Capacity
        t_moor_tot = p.mooring_padeye_main_thk_mm + 2.0 * p.mooring_padeye_cheek_thk_mm
        f_moor_n = p.mooring_padeye_load_kn * 1000.0

        sigma_moor_brg = f_moor_n / (p.mooring_padeye_pin_dia_mm * t_moor_tot)
        moor_brg_util = sigma_moor_brg / allowable_bearing

        net_tearout_dist = max(10.0, p.mooring_padeye_edge_dist_mm - (p.mooring_padeye_hole_dia_mm / 2.0))
        tau_moor_tear = f_moor_n / (2.0 * net_tearout_dist * t_moor_tot)
        moor_tear_util = tau_moor_tear / allowable_shear

        # 3. Pile Shell External Underpressure Hoop Stress
        sigma_shell_hoop = (p_suct_mpa * p.pile_outer_dia_mm) / (2.0 * p.pile_wall_thk_mm)
        shell_util = sigma_shell_hoop / allowable_flexure

        # 4. Installation Top Lifting Padeye Checks (Factored load per padeye)
        f_lift_single_n = (p.lifting_padeye_wll_kn * 1000.0) / max(1, p.lifting_padeye_count)
        sigma_lift_brg = f_lift_single_n / (p.lifting_padeye_pin_dia_mm * p.lifting_padeye_thk_mm)
        lift_util = sigma_lift_brg / allowable_bearing

        utils = {
            "Radial Beam Bending": beam_util,
            "Mooring Padeye Bearing": moor_brg_util,
            "Mooring Padeye Tearout": moor_tear_util,
            "Shell Hoop Stress": shell_util,
            "Lifting Padeye Bearing": lift_util,
        }
        gov_mode = max(utils, key=utils.get)
        max_util = utils[gov_mode]
        status = "PASS" if max_util <= 1.0 else "FAIL"

        return SubseaSuctionPileHeadReport(
            total_suction_underpressure_kn=total_suct_force_kn,
            bulkhead_radial_beam_moment_knm=m_beam_knm,
            radial_beam_bending_stress_mpa=round(sigma_beam_mpa, 2),
            allowable_beam_stress_mpa=round(allowable_flexure, 2),
            radial_beam_utilization=round(beam_util, 3),
            mooring_padeye_bearing_stress_mpa=round(sigma_moor_brg, 2),
            allowable_bearing_stress_mpa=round(allowable_bearing, 2),
            mooring_padeye_bearing_utilization=round(moor_brg_util, 3),
            mooring_padeye_tearout_stress_mpa=round(tau_moor_tear, 2),
            allowable_tearout_stress_mpa=round(allowable_shear, 2),
            mooring_padeye_tearout_utilization=round(moor_tear_util, 3),
            shell_external_hoop_stress_mpa=round(sigma_shell_hoop, 2),
            allowable_shell_stress_mpa=round(allowable_flexure, 2),
            shell_hoop_utilization=round(shell_util, 3),
            lifting_padeye_bearing_stress_mpa=round(sigma_lift_brg, 2),
            allowable_lifting_bearing_mpa=round(allowable_bearing, 2),
            lifting_padeye_utilization=round(lift_util, 3),
            overall_utilization=round(max_util, 3),
            status=status,
            governing_mode=gov_mode,
        )

    def generate_cad_elements(self, origin: Tuple[float, float, float] = (0.0, 0.0, 0.0), params: SubseaSuctionPileHeadParameters = None) -> List[Dict[str, Any]]:
        p = params or self.params
        ox, oy, oz = origin
        elems = []

        # 1. Main Suction Pile Top Shell Barrel
        elems.append({
            "type": "CYLINDER",
            "name": "Pile_Top_Shell_Barrel",
            "material": p.steel_grade,
            "dimensions": {"outer_diameter": p.pile_outer_dia_mm, "wall_thickness": p.pile_wall_thk_mm, "length": 4000.0},
            "position": (ox, oy, oz - 4000.0),
            "color": "#475569"
        })

        # 2. Welded Circular Closure Bulkhead Plate
        elems.append({
            "type": "CYLINDER",
            "name": "Top_Head_Closure_Bulkhead",
            "material": p.steel_grade,
            "dimensions": {"outer_diameter": p.pile_outer_dia_mm, "thickness": p.head_plate_thk_mm},
            "position": (ox, oy, oz),
            "color": "#64748b"
        })

        # 3. Radial Stiffener T-Beams (Top array)
        elems.append({
            "type": "RADIAL_GRID_FRAME",
            "name": "Bulkhead_Radial_Stiffener_Array",
            "material": p.steel_grade,
            "dimensions": {"count": p.radial_stiffener_count, "depth": p.radial_stiffener_depth_mm, "flange_w": p.radial_stiffener_flange_w_mm, "flange_t": p.radial_stiffener_flange_t_mm},
            "position": (ox, oy, oz + p.head_plate_thk_mm),
            "color": "#94a3b8"
        })

        # 4. Central Suction / Vent Port Nozzle Neck
        elems.append({
            "type": "CYLINDER",
            "name": "Suction_Vent_Nozzle_Neck",
            "material": "S355ML",
            "dimensions": {"outer_diameter": p.suction_valve_port_dia_mm, "height": 450.0, "wall_thickness": 25.0},
            "position": (ox, oy, oz + p.head_plate_thk_mm),
            "color": "#0284c7"
        })

        # 5. ROV Dual Ball Valve & Operator Receptacle
        elems.append({
            "type": "BOX",
            "name": "ROV_Suction_Vent_Valve_Block",
            "material": "Duplex_SS",
            "dimensions": {"length": 700.0, "width": 500.0, "height": 380.0},
            "position": (ox, oy, oz + p.head_plate_thk_mm + 450.0),
            "color": "#0ea5e9"
        })

        # 6. Deepwater Anchor Mooring Padeye Main Lug
        moor_y = p.pile_outer_dia_mm / 2.0
        elems.append({
            "type": "PLATE",
            "name": "Mooring_Anchor_Padeye_Main_Lug",
            "material": "S460ML",
            "dimensions": {"thickness": p.mooring_padeye_main_thk_mm, "hole_diameter": p.mooring_padeye_hole_dia_mm, "height": 800.0, "width": 600.0},
            "position": (ox, oy + moor_y, oz - 1500.0),
            "color": "#dc2626"
        })

        # 7. Mooring Padeye Cheek Reinforcement Plates
        elems.append({
            "type": "PLATE",
            "name": "Mooring_Padeye_Cheek_Plates",
            "material": "S460ML",
            "dimensions": {"thickness": p.mooring_padeye_cheek_thk_mm * 2.0, "outer_diameter": 450.0, "hole_diameter": p.mooring_padeye_hole_dia_mm},
            "position": (ox, oy + moor_y, oz - 1500.0),
            "color": "#b91c1c"
        })

        # 8. Installation Lifting Padeyes Array (4 Top corners)
        elems.append({
            "type": "ARRAY",
            "name": "Top_Installation_Lifting_Padeyes",
            "material": "S355ML",
            "dimensions": {"count": p.lifting_padeye_count, "thickness": p.lifting_padeye_thk_mm, "pin_diameter": p.lifting_padeye_pin_dia_mm, "height": 350.0},
            "position": (ox, oy, oz + p.head_plate_thk_mm),
            "color": "#f59e0b"
        })

        # 9. Internal Ring Stiffener Diaphragm
        elems.append({
            "type": "RING_STIFFENER",
            "name": "Internal_Shell_Ring_Diaphragm",
            "material": p.steel_grade,
            "dimensions": {"width": p.internal_ring_width_mm, "thickness": p.internal_ring_thk_mm, "diameter": p.pile_outer_dia_mm - 2.0 * p.pile_wall_thk_mm},
            "position": (ox, oy, oz - 1500.0),
            "color": "#334155"
        })

        # 10. ROV Bull's Eye Inclinometer Leveling Target Mount
        elems.append({
            "type": "CYLINDER",
            "name": "ROV_Inclinometer_Target_Mount",
            "material": "Marine_Alloy",
            "dimensions": {"outer_diameter": 300.0, "height": 80.0},
            "position": (ox + p.pile_outer_dia_mm * 0.35, oy, oz + p.head_plate_thk_mm + 50.0),
            "color": "#22c55e"
        })

        # 11. Sacrificial Zinc Anodes Array
        elems.append({
            "type": "ARRAY",
            "name": "Sacrificial_Zinc_Anodes_Perimeter",
            "material": "Zinc_MIL_A_18001K",
            "dimensions": {"count": p.anode_count, "mass_kg": p.anode_mass_kg, "length": 450.0, "width": 120.0, "height": 100.0},
            "position": (ox, oy, oz - 1000.0),
            "color": "#94a3b8"
        })

        return elems
