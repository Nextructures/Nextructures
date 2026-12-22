"""
core/subsea_pipeline_pig_catcher_engine.py

Subsea Pipeline Pig Catcher Trap Basket & Perforated Strainer Barrel Engine
Compliant with ASME B31.8 (Gas Transmission and Distribution Piping Systems),
API 17D (Subsea Wellhead and Tree Equipment), DNV-ST-F101 (Submarine Pipeline Systems),
and ISO 13628-15 (Subsea Structures and Manifolds).
Tekla Component 1049.
"""

from dataclasses import dataclass, field
from enum import Enum
import math
from typing import Dict, Any, List, Tuple


class PigCatcherArrangement(Enum):
    CYLINDRICAL_PERFORATED_BASKET = "CYLINDRICAL_PERFORATED_BASKET"
    SLOTTED_HEAVY_IMPACT_SLEEVE = "SLOTTED_HEAVY_IMPACT_SLEEVE"
    DUAL_STAGE_DEBRIS_STRAINER = "DUAL_STAGE_DEBRIS_STRAINER"


@dataclass
class SubseaPipelinePigCatcherParameters:
    arrangement: PigCatcherArrangement = PigCatcherArrangement.CYLINDRICAL_PERFORATED_BASKET
    outer_barrel_grade: str = "ASTM_A694_F65"
    outer_barrel_yield_mpa: float = 450.0
    basket_grade: str = "UNS_S31803_22Cr_Duplex"
    basket_yield_mpa: float = 450.0
    pipeline_nominal_dia_inch: float = 20.0
    pipeline_id_mm: float = 460.0
    strainer_basket_od_mm: float = 550.0
    strainer_basket_wall_thk_mm: float = 16.0
    strainer_basket_length_mm: float = 2400.0
    perforation_hole_dia_mm: float = 25.0
    perforation_pitch_mm: float = 38.0
    perforation_open_area_ratio: float = 0.40  # 40% open area for fluid bypass
    internal_guide_runner_count: int = 4
    internal_guide_runner_size_mm: float = 25.0
    buffer_stop_plate_thk_mm: float = 35.0
    polyurethane_cushion_thk_mm: float = 60.0
    polyurethane_durometer_sh_a: float = 85.0
    polyurethane_allowable_comp_mpa: float = 25.0
    outer_pressure_housing_od_mm: float = 700.0
    outer_pressure_housing_thk_mm: float = 32.0
    design_internal_pressure_mpa: float = 20.0  # 200 bar subsea design pressure
    water_depth_m: float = 1500.0
    pig_mass_kg: float = 450.0
    pig_arrival_velocity_m_s: float = 3.5  # Arrival velocity into catcher
    kicker_bypass_nozzle_dia_mm: float = 219.1  # 8" bypass line
    dp_sensor_tapping_dia_mm: float = 50.8  # 2" instrument ports
    flange_bolt_count: int = 16  # M42 stud bolts
    flange_bolt_dia_mm: float = 42.0
    anode_count: int = 6
    anode_mass_kg: float = 40.0


@dataclass
class SubseaPipelinePigCatcherReport:
    pig_impact_kinetic_energy_joules: float
    cushion_deceleration_force_kn: float
    polyurethane_cushion_stress_mpa: float
    cushion_stress_utilization: float
    basket_burst_stress_mpa: float
    allowable_basket_stress_mpa: float
    basket_differential_pressure_utilization: float
    outer_housing_hoop_stress_mpa: float
    allowable_housing_hoop_mpa: float
    outer_housing_hoop_utilization: float
    flange_bolting_preload_stress_mpa: float
    flange_bolting_utilization: float
    fluid_bypass_open_area_m2: float
    bypass_flow_ratio: float
    overall_utilization: float
    status: str
    governing_mode: str


class SubseaPipelinePigCatcherEngine:
    """
    Parametric calculation and CAD generation engine for Subsea Pipeline Pig Catcher Basket (Tekla 1049).
    """

    def __init__(self, params: SubseaPipelinePigCatcherParameters = None):
        self.params = params or SubseaPipelinePigCatcherParameters()

    def calculate(self) -> SubseaPipelinePigCatcherReport:
        p = self.params
        fy_housing = p.outer_barrel_yield_mpa
        fy_basket = p.basket_yield_mpa

        # Allowables per ASME B31.8 / API 17D
        allowable_housing_hoop = 0.72 * fy_housing
        allowable_basket = 0.67 * fy_basket

        # 1. Pig Impact Dynamic Energy Mechanics
        # Kinetic energy E_k = 0.5 * m * v^2
        energy_j = 0.5 * p.pig_mass_kg * (p.pig_arrival_velocity_m_s ** 2)

        # Deceleration stroke across polyurethane cushion: stroke ~ 40% of cushion thickness
        stroke_mm = max(10.0, 0.40 * p.polyurethane_cushion_thk_mm)
        stroke_m = stroke_mm / 1000.0
        # Average impact force: F = E_k / stroke
        impact_force_n = energy_j / stroke_m
        impact_force_kn = impact_force_n / 1000.0

        # Buffer cushion compressive stress
        # Contact face area = circular buffer disc of pipeline ID
        contact_area_mm2 = math.pi * ((p.pipeline_id_mm / 2.0) ** 2)
        cushion_comp_stress = (impact_force_n) / max(100.0, contact_area_mm2)
        cushion_comp_util = cushion_comp_stress / p.polyurethane_allowable_comp_mpa

        # 2. Perforated Strainer Basket Differential Pressure Capacity
        # Flow surge differential pressure across clogged basket: delta_P ~ 3.5 MPa
        delta_p_surge_mpa = 3.5
        # Effective wall thickness reduced by perforation open area: t_eff = t * (1 - open_area)
        t_eff_basket = p.strainer_basket_wall_thk_mm * (1.0 - p.perforation_open_area_ratio)
        r_basket = p.strainer_basket_od_mm / 2.0
        basket_hoop_stress = (delta_p_surge_mpa * r_basket) / max(1.0, t_eff_basket)
        basket_util = basket_hoop_stress / allowable_basket

        # 3. Outer Pressure Housing Barrel Hoop Stress (Internal Design Pressure)
        # External hydrostatic net pressure relief at 1500m: P_ext = rho * g * h ~ 15 MPa
        # Conservative internal design pressure containment without external support
        p_int_net = p.design_internal_pressure_mpa
        r_inner_housing = (p.outer_pressure_housing_od_mm / 2.0) - p.outer_pressure_housing_thk_mm
        housing_hoop_stress = (p_int_net * r_inner_housing) / p.outer_pressure_housing_thk_mm
        housing_hoop_util = housing_hoop_stress / allowable_housing_hoop

        # 4. Flange Bolting Preload & Pressure End-Cap Capacity
        # End cap gross pressure thrust F_thrust = P * pi * R^2
        thrust_kn = (p_int_net * math.pi * (r_inner_housing ** 2)) / 1000.0
        # Tension per stud bolt (with 1.5x gasket seating seating margin)
        bolt_thrust_kn = (1.5 * thrust_kn) / max(4, p.flange_bolt_count)
        a_bolt_mm2 = 0.7854 * (p.flange_bolt_dia_mm - 0.9382 * 4.5) ** 2  # M42
        bolt_stress_mpa = (bolt_thrust_kn * 1000.0) / a_bolt_mm2
        allowable_bolt_stress = 0.70 * 1000.0  # Grade 10.9
        bolt_util = bolt_stress_mpa / allowable_bolt_stress

        # 5. Fluid Bypass Open Flow Area Verification
        # Open area along perforated cylinder: A_open = pi * D * L * ratio
        cyl_area_m2 = (math.pi * (p.strainer_basket_od_mm / 1000.0) * (p.strainer_basket_length_mm / 1000.0))
        open_area_m2 = cyl_area_m2 * p.perforation_open_area_ratio
        pipe_cross_area_m2 = math.pi * ((p.pipeline_id_mm / 2000.0) ** 2)
        bypass_flow_ratio = open_area_m2 / max(0.01, pipe_cross_area_m2)

        modes = {
            "Polyurethane Cushion Impact Stress": cushion_comp_util,
            "Basket Differential Surge Hoop": basket_util,
            "Outer Housing Hoop Stress": housing_hoop_util,
            "Flange Bolting Tension Stress": bolt_util,
        }
        gov_mode = max(modes, key=modes.get)
        overall_util = modes[gov_mode]
        status = "PASS" if overall_util <= 1.0 else "FAIL"

        return SubseaPipelinePigCatcherReport(
            pig_impact_kinetic_energy_joules=round(energy_j, 1),
            cushion_deceleration_force_kn=round(impact_force_kn, 1),
            polyurethane_cushion_stress_mpa=round(cushion_comp_stress, 2),
            cushion_stress_utilization=round(cushion_comp_util, 3),
            basket_burst_stress_mpa=round(basket_hoop_stress, 2),
            allowable_basket_stress_mpa=round(allowable_basket, 2),
            basket_differential_pressure_utilization=round(basket_util, 3),
            outer_housing_hoop_stress_mpa=round(housing_hoop_stress, 2),
            allowable_housing_hoop_mpa=round(allowable_housing_hoop, 2),
            outer_housing_hoop_utilization=round(housing_hoop_util, 3),
            flange_bolting_preload_stress_mpa=round(bolt_stress_mpa, 2),
            flange_bolting_utilization=round(bolt_util, 3),
            fluid_bypass_open_area_m2=round(open_area_m2, 2),
            bypass_flow_ratio=round(bypass_flow_ratio, 2),
            overall_utilization=round(overall_util, 3),
            status=status,
            governing_mode=gov_mode,
        )

    def generate_cad_elements(self) -> List[Dict[str, Any]]:
        """
        Generates 3D CAD solids representing the Subsea Pig Catcher Trap Basket & Strainer Assembly.
        Produces >= 11 solid elements.
        """
        p = self.params
        elems: List[Dict[str, Any]] = []

        l_basket = p.strainer_basket_length_mm
        od_basket = p.strainer_basket_od_mm
        od_housing = p.outer_pressure_housing_od_mm
        t_housing = p.outer_pressure_housing_thk_mm

        # 1. Outer Heavy Forged Pressure Housing Barrel
        elems.append({
            "name": "Outer Pressure Housing Barrel Shell",
            "type": "CYLINDRICAL_PRESSURE_VESSEL",
            "center": (0.0, 0.0, 0.0),
            "outer_dia_mm": od_housing,
            "wall_thk_mm": t_housing,
            "length_mm": l_basket + 600.0,
            "material": p.outer_barrel_grade,
            "color": "#334155"
        })

        # 2. Main Tie-In Flanged Hub Neck
        elems.append({
            "name": "Main Tie-In Bolted Flanged Hub",
            "type": "FLANGED_HUB",
            "center": (0.0, 0.0, -(l_basket + 600.0) / 2.0),
            "flange_od_mm": od_housing + 250.0,
            "bore_id_mm": p.pipeline_id_mm,
            "thickness_mm": 140.0,
            "color": "#475569"
        })

        # 3. High-Strength Flange Stud Bolt Array (M42 Gr 10.9)
        elems.append({
            "name": "Flange Bolting Stud Array (16x M42)",
            "type": "PCD_BOLT_ARRAY",
            "bolt_count": p.flange_bolt_count,
            "bolt_dia_mm": p.flange_bolt_dia_mm,
            "pcd_mm": od_housing + 120.0,
            "color": "#f1f5f9"
        })

        # 4. Internal Perforated Duplex Strainer Basket Barrel
        elems.append({
            "name": "Internal 22Cr Duplex Perforated Strainer Basket",
            "type": "PERFORATED_CYLINDER",
            "center": (0.0, 0.0, 0.0),
            "outer_dia_mm": od_basket,
            "wall_thk_mm": p.strainer_basket_wall_thk_mm,
            "length_mm": l_basket,
            "perforation_ratio": p.perforation_open_area_ratio,
            "material": p.basket_grade,
            "color": "#e2e8f0"
        })

        # 5. Longitudinal Internal Pig Guide Rails (4x 90 deg array)
        elems.append({
            "name": "Internal Longitudinal Pig Guide Runner Rails",
            "type": "LONGITUDINAL_GUIDE_RAILS",
            "rail_count": p.internal_guide_runner_count,
            "rail_size_mm": p.internal_guide_runner_size_mm,
            "length_mm": l_basket,
            "pitch_radius_mm": (od_basket / 2.0) - p.strainer_basket_wall_thk_mm,
            "color": "#94a3b8"
        })

        # 6. Heavy Slotted Impact Buffer Stop Endplate
        elems.append({
            "name": "Slotted Steel Impact Buffer Stop Endplate",
            "type": "SLOTTED_BUFFER_PLATE",
            "center": (0.0, 0.0, l_basket / 2.0 - p.buffer_stop_plate_thk_mm / 2.0),
            "outer_dia_mm": od_basket,
            "thickness_mm": p.buffer_stop_plate_thk_mm,
            "material": p.basket_grade,
            "color": "#cbd5e1"
        })

        # 7. Polyurethane Shock Absorption Landing Cushion Pad
        elems.append({
            "name": "Polyurethane Shock Absorption Landing Cushion",
            "type": "ELASTOMER_PAD",
            "center": (0.0, 0.0, l_basket / 2.0 - p.buffer_stop_plate_thk_mm - p.polyurethane_cushion_thk_mm / 2.0),
            "diameter_mm": p.pipeline_id_mm,
            "thickness_mm": p.polyurethane_cushion_thk_mm,
            "material": "Polyurethane_85ShA",
            "color": "#f59e0b"
        })

        # 8. Fluid Bypass Kicker Line Branch Nozzle (8" NB)
        elems.append({
            "name": "Fluid Bypass Kicker Line Branch Nozzle",
            "type": "PIPE_BRANCH_NOZZLE",
            "center": (od_housing / 2.0 + 120.0, 0.0, l_basket / 3.0),
            "outer_dia_mm": p.kicker_bypass_nozzle_dia_mm,
            "length_mm": 280.0,
            "color": "#0ea5e9"
        })

        # 9. Differential Pressure Transmitter Tapping Ports (2x)
        elems.append({
            "name": "Dual Differential Pressure Sensor Tapping Stubs",
            "type": "INSTRUMENT_BOSS_ARRAY",
            "nozzle_dia_mm": p.dp_sensor_tapping_dia_mm,
            "positions": [
                (0.0, od_housing / 2.0 + 80.0, -l_basket / 3.0),
                (0.0, od_housing / 2.0 + 80.0, l_basket / 3.0)
            ],
            "color": "#10b981"
        })

        # 10. Twin Base Cradle Foundation Support Saddles
        elems.append({
            "name": "Twin Base Cradle Foundation Support Saddles",
            "type": "VESSEL_SUPPORT_SADDLES",
            "positions": [
                (0.0, -(od_housing / 2.0 + 100.0), -l_basket / 3.0),
                (0.0, -(od_housing / 2.0 + 100.0), l_basket / 3.0)
            ],
            "dimensions_mm": (od_housing + 200.0, 200.0, 160.0),
            "color": "#64748b"
        })

        # 11. Subsea Sacrificial Zinc Anodes Array
        elems.append({
            "name": "Subsea Sacrificial Zinc Anodes Array",
            "type": "SACRIFICIAL_ANODES_ARRAY",
            "count": p.anode_count,
            "mass_each_kg": p.anode_mass_kg,
            "positions": [
                (-(od_housing / 2.0 + 50.0), 0.0, -l_basket / 4.0),
                ((od_housing / 2.0 + 50.0), 0.0, -l_basket / 4.0),
                (-(od_housing / 2.0 + 50.0), 0.0, l_basket / 4.0),
                ((od_housing / 2.0 + 50.0), 0.0, l_basket / 4.0)
            ],
            "color": "#94a3b8"
        })

        return elems
