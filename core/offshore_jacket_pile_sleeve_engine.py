"""
core/offshore_jacket_pile_sleeve_engine.py

Offshore Wind Jacket Pile Sleeve & Grout Annulus Connection Engine
Compliant with DNV-ST-0126, ISO 19902, API RP 2A-WSD, and NORSOK N-004.
Tekla Macro S44.
"""

from dataclasses import dataclass, field
from enum import Enum
import math
from typing import Dict, Any, List, Tuple


class PileSleeveArrangement(Enum):
    CORNER_SINGLE_BATTERED_SLEEVE = "CORNER_SINGLE_BATTERED_SLEEVE"
    TWIN_CLUSTER_PIN_SLEEVES = "TWIN_CLUSTER_PIN_SLEEVES"
    SKIRT_FOUR_PILE_TEMPLATE_SLEEVE = "SKIRT_FOUR_PILE_TEMPLATE_SLEEVE"


@dataclass
class OffshoreJacketPileSleeveParameters:
    arrangement: PileSleeveArrangement = PileSleeveArrangement.CORNER_SINGLE_BATTERED_SLEEVE
    steel_grade: str = "S355ML"
    steel_yield_mpa: float = 355.0
    grout_grade: str = "Ducorit_D4"
    grout_fck_mpa: float = 130.0
    grout_elastic_modulus_gpa: float = 55.0
    pile_outer_dia_mm: float = 2400.0
    pile_wall_thk_mm: float = 50.0
    sleeve_outer_dia_mm: float = 2800.0
    sleeve_wall_thk_mm: float = 45.0
    sleeve_length_mm: float = 14000.0
    shear_key_height_mm: float = 12.0
    shear_key_width_mm: float = 20.0
    shear_key_spacing_mm: float = 250.0
    jacket_leg_dia_mm: float = 2000.0
    jacket_leg_thk_mm: float = 40.0
    connecting_diaphragm_plate_thk_mm: float = 40.0
    connecting_diaphragm_height_mm: float = 1800.0
    packer_seal_test_pressure_mpa: float = 2.5
    extreme_pile_axial_load_kn: float = 35000.0
    extreme_pile_moment_knm: float = 28000.0
    batter_angle_deg: float = 6.0
    anode_count: int = 16
    anode_mass_kg: float = 150.0


@dataclass
class OffshoreJacketPileSleeveReport:
    grout_annulus_gap_mm: float
    grout_bond_shear_stress_mpa: float
    allowable_grout_bond_mpa: float
    grout_bond_utilization: float
    pile_steel_axial_stress_mpa: float
    pile_steel_bending_stress_mpa: float
    pile_combined_stress_mpa: float
    allowable_pile_stress_mpa: float
    pile_steel_utilization: float
    sleeve_hoop_stress_mpa: float
    allowable_sleeve_stress_mpa: float
    sleeve_hoop_utilization: float
    connecting_diaphragm_shear_mpa: float
    allowable_diaphragm_shear_mpa: float
    diaphragm_shear_utilization: float
    overall_utilization: float
    status: str
    governing_mode: str


class OffshoreJacketPileSleeveEngine:
    """
    Parametric calculation and CAD generation engine for Offshore Jacket Pile Sleeve & Grout Connection (Tekla S44).
    """

    def __init__(self, params: OffshoreJacketPileSleeveParameters = None):
        self.params = params or OffshoreJacketPileSleeveParameters()

    def calculate(self) -> OffshoreJacketPileSleeveReport:
        p = self.params
        fy = p.steel_yield_mpa
        allowable_flexure = 0.90 * fy
        allowable_shear = 0.58 * fy

        # 1. Grout Annulus Geometry & Bond Strength per DNV-ST-0126
        sleeve_id = p.sleeve_outer_dia_mm - 2.0 * p.sleeve_wall_thk_mm
        grout_gap_mm = (sleeve_id - p.pile_outer_dia_mm) / 2.0

        # Length factor C_L
        len_ratio = max(1.0, p.sleeve_length_mm / p.pile_outer_dia_mm)
        c_l = (len_ratio) ** (-0.2)

        # Shear key ratio h / s
        hs_ratio = p.shear_key_height_mm / max(1.0, p.shear_key_spacing_mm)
        stiffness_ratio = p.sleeve_wall_thk_mm / p.pile_outer_dia_mm

        # Characteristic bond strength f_bk per DNV-ST-0126
        # f_bk = C_L * [9.0 * (t_s / D_p) + 1.4 * (h / s)] * (f_ck)^0.5 + 0.005 * (h / s) * E_g
        e_g_mpa = p.grout_elastic_modulus_gpa * 1000.0
        term_geom = 9.0 * stiffness_ratio + 1.4 * hs_ratio
        f_bk_mpa = c_l * term_geom * math.sqrt(p.grout_fck_mpa) + 0.005 * hs_ratio * e_g_mpa
        # Design allowable bond with material safety factor gamma_m = 1.35
        allowable_grout_bond = f_bk_mpa / 1.35

        # Applied shear stresses in grout
        # Surface area on pile
        a_grout_surf_mm2 = math.pi * p.pile_outer_dia_mm * p.sleeve_length_mm
        tau_axial = (p.extreme_pile_axial_load_kn * 1000.0) / max(1.0, a_grout_surf_mm2)

        # Torsional / Moment transfer shear stress
        tau_moment = (4.0 * p.extreme_pile_moment_knm * 1e6) / (math.pi * (p.pile_outer_dia_mm ** 2) * p.sleeve_length_mm)
        tau_total_grout = tau_axial + tau_moment
        grout_util = tau_total_grout / max(0.1, allowable_grout_bond)

        # 2. Pin Pile Steel Combined Axial + Bending Stress
        pile_r_out = p.pile_outer_dia_mm / 2.0
        pile_r_in = pile_r_out - p.pile_wall_thk_mm
        a_pile_steel = math.pi * (pile_r_out ** 2 - pile_r_in ** 2)
        i_pile_steel = (math.pi / 4.0) * (pile_r_out ** 4 - pile_r_in ** 4)
        z_pile_steel = i_pile_steel / max(1.0, pile_r_out)

        sigma_pile_axial = (p.extreme_pile_axial_load_kn * 1000.0) / max(1.0, a_pile_steel)
        sigma_pile_bend = (p.extreme_pile_moment_knm * 1e6) / max(1.0, z_pile_steel)
        sigma_pile_comb = sigma_pile_axial + sigma_pile_bend
        pile_util = sigma_pile_comb / allowable_flexure

        # 3. Pile Sleeve Hoop Stress under Grout Packer Test Pressure
        # Radial test pressure P = 2.5 MPa
        sigma_sleeve_hoop = (p.packer_seal_test_pressure_mpa * sleeve_id) / (2.0 * p.sleeve_wall_thk_mm)
        sleeve_util = sigma_sleeve_hoop / allowable_flexure

        # 4. Connecting Diaphragm Plate Shear Stress to Jacket Leg
        # Transfer of lateral battered shear force
        batter_rad = math.radians(p.batter_angle_deg)
        f_shear_lateral_n = (p.extreme_pile_axial_load_kn * 1000.0) * math.sin(batter_rad)
        # 2 heavy shear plates connecting sleeve to leg
        a_diaph_shear = 2.0 * p.connecting_diaphragm_plate_thk_mm * p.connecting_diaphragm_height_mm
        tau_diaph = f_shear_lateral_n / max(1.0, a_diaph_shear)
        diaph_util = tau_diaph / allowable_shear

        utils = {
            "Grout Bond Shear": grout_util,
            "Pile Combined Stress": pile_util,
            "Sleeve Hoop Stress": sleeve_util,
            "Diaphragm Plate Shear": diaph_util,
        }
        gov_mode = max(utils, key=utils.get)
        max_util = utils[gov_mode]
        status = "PASS" if max_util <= 1.0 else "FAIL"

        return OffshoreJacketPileSleeveReport(
            grout_annulus_gap_mm=round(grout_gap_mm, 1),
            grout_bond_shear_stress_mpa=round(tau_total_grout, 3),
            allowable_grout_bond_mpa=round(allowable_grout_bond, 3),
            grout_bond_utilization=round(grout_util, 3),
            pile_steel_axial_stress_mpa=round(sigma_pile_axial, 1),
            pile_steel_bending_stress_mpa=round(sigma_pile_bend, 1),
            pile_combined_stress_mpa=round(sigma_pile_comb, 1),
            allowable_pile_stress_mpa=round(allowable_flexure, 1),
            pile_steel_utilization=round(pile_util, 3),
            sleeve_hoop_stress_mpa=round(sigma_sleeve_hoop, 1),
            allowable_sleeve_stress_mpa=round(allowable_flexure, 1),
            sleeve_hoop_utilization=round(sleeve_util, 3),
            connecting_diaphragm_shear_mpa=round(tau_diaph, 1),
            allowable_diaphragm_shear_mpa=round(allowable_shear, 1),
            diaphragm_shear_utilization=round(diaph_util, 3),
            overall_utilization=round(max_util, 3),
            status=status,
            governing_mode=gov_mode,
        )

    def generate_cad_elements(self, origin: Tuple[float, float, float] = (0.0, 0.0, 0.0), params: OffshoreJacketPileSleeveParameters = None) -> List[Dict[str, Any]]:
        p = params or self.params
        ox, oy, oz = origin
        elems = []

        # 1. Main Pile Sleeve Barrel
        elems.append({
            "type": "CYLINDER",
            "name": "Jacket_Pile_Sleeve_Barrel",
            "material": p.steel_grade,
            "dimensions": {"outer_diameter": p.sleeve_outer_dia_mm, "wall_thickness": p.sleeve_wall_thk_mm, "length": p.sleeve_length_mm},
            "position": (ox, oy, oz),
            "color": "#334155"
        })

        # 2. Driven Pin Pile Stub (Inner)
        elems.append({
            "type": "CYLINDER",
            "name": "Driven_Steel_Pin_Pile_Stub",
            "material": "S355ML",
            "dimensions": {"outer_diameter": p.pile_outer_dia_mm, "wall_thickness": p.pile_wall_thk_mm, "length": p.sleeve_length_mm + 2000.0},
            "position": (ox, oy, oz - 1000.0),
            "color": "#64748b"
        })

        # 3. High-Strength Offshore Grout Annulus Layer
        elems.append({
            "type": "CYLINDER",
            "name": "High_Strength_Grout_Annulus_Ducorit",
            "material": p.grout_grade,
            "dimensions": {"outer_diameter": p.sleeve_outer_dia_mm - 2.0 * p.sleeve_wall_thk_mm, "inner_diameter": p.pile_outer_dia_mm, "length": p.sleeve_length_mm - 800.0},
            "position": (ox, oy, oz + 400.0),
            "color": "#cbd5e1"
        })

        # 4. Bottom Inflatable Rubber Grout Packer Seal Collar
        elems.append({
            "type": "CYLINDER",
            "name": "Bottom_Elastomeric_Grout_Packer_Seal",
            "material": "Chloroprene_Rubber_80ShA",
            "dimensions": {"outer_diameter": p.sleeve_outer_dia_mm + 80.0, "height": 600.0, "wall_thickness": 60.0},
            "position": (ox, oy, oz + 100.0),
            "color": "#1e293b"
        })

        # 5. Internal Shear Key Rings Array (Both Sleeve ID & Pile OD)
        elems.append({
            "type": "ARRAY",
            "name": "Welded_Shear_Key_Rings_Array",
            "material": "S355ML",
            "dimensions": {"key_height": p.shear_key_height_mm, "key_width": p.shear_key_width_mm, "spacing": p.shear_key_spacing_mm, "count": int(p.sleeve_length_mm / p.shear_key_spacing_mm)},
            "position": (ox, oy, oz + 500.0),
            "color": "#f59e0b"
        })

        # 6. Connecting Diaphragm Shear Plates (Pair connecting to leg)
        elems.append({
            "type": "PLATE_PAIR",
            "name": "Connecting_Shear_Diaphragm_Plates",
            "material": p.steel_grade,
            "dimensions": {"thickness": p.connecting_diaphragm_plate_thk_mm, "height": p.connecting_diaphragm_height_mm, "span": 1200.0},
            "position": (ox + p.sleeve_outer_dia_mm * 0.45, oy, oz + p.sleeve_length_mm * 0.5),
            "color": "#475569"
        })

        # 7. Jacket Battered Corner Leg Stub
        leg_offset_x = p.sleeve_outer_dia_mm * 0.5 + 1200.0
        elems.append({
            "type": "CYLINDER",
            "name": "Jacket_Corner_Leg_Stub",
            "material": p.steel_grade,
            "dimensions": {"outer_diameter": p.jacket_leg_dia_mm, "wall_thickness": p.jacket_leg_thk_mm, "length": p.sleeve_length_mm * 0.8},
            "position": (ox + leg_offset_x, oy, oz + p.sleeve_length_mm * 0.1),
            "color": "#1e40af"
        })

        # 8. Top Mechanical Pile Gripper Collar & Wedge Teeth
        elems.append({
            "type": "CYLINDER",
            "name": "Top_Emergency_Pile_Gripper_Collar",
            "material": "Cast_Steel_GS20Mn5",
            "dimensions": {"outer_diameter": p.sleeve_outer_dia_mm + 120.0, "height": 800.0, "teeth_count": 12},
            "position": (ox, oy, oz + p.sleeve_length_mm - 800.0),
            "color": "#ea580c"
        })

        # 9. Grout Injection Piping Stabs & Non-Return Valves
        elems.append({
            "type": "PIPE_NETWORK",
            "name": "Grout_Injection_Piping_System",
            "material": "Duplex_SS",
            "dimensions": {"outer_diameter": 114.3, "wall_thickness": 8.8, "length": 4500.0},
            "position": (ox - p.sleeve_outer_dia_mm * 0.5, oy, oz + 800.0),
            "color": "#0284c7"
        })

        # 10. Overflow Vent Monitoring Nozzles
        elems.append({
            "type": "NOZZLE_PAIR",
            "name": "Grout_Overflow_Tell_Tale_Vents",
            "material": "Duplex_SS",
            "dimensions": {"outer_diameter": 88.9, "length": 500.0},
            "position": (ox, oy, oz + p.sleeve_length_mm - 200.0),
            "color": "#10b981"
        })

        # 11. Sacrificial Zinc Anodes Bracelet Cluster
        elems.append({
            "type": "ARRAY",
            "name": "Sacrificial_Zinc_Bracelet_Anodes",
            "material": "Zinc_US_Mil_A_18001K",
            "dimensions": {"count": p.anode_count, "mass_kg": p.anode_mass_kg, "length": 500.0, "width": 150.0},
            "position": (ox, oy, oz + p.sleeve_length_mm * 0.3),
            "color": "#94a3b8"
        })

        return elems
