"""
core/offshore_jacket_mudmat_flap_engine.py

Offshore Jacket Mudmat Corner Fold-Down Flap & Hinged Deployment Strut Engine
Compliant with ISO 19902 (Fixed Steel Offshore Structures), DNV-ST-N001 (Marine Operations),
API RP 2A-WSD, and ISO 19901-4 (Geotechnical and Foundation Design).
Tekla Macro S50.
"""

from dataclasses import dataclass, field
from enum import Enum
import math
from typing import Dict, Any, List, Tuple


class MudmatFlapArrangement(Enum):
    SINGLE_OUTBOARD_HINGED_WING = "SINGLE_OUTBOARD_HINGED_WING"
    DUAL_ORTHOGONAL_CORNER_WINGS = "DUAL_ORTHOGONAL_CORNER_WINGS"
    HYDRAULIC_TELESCOPIC_EXTENDER = "HYDRAULIC_TELESCOPIC_EXTENDER"


@dataclass
class OffshoreJacketMudmatFlapParameters:
    arrangement: MudmatFlapArrangement = MudmatFlapArrangement.SINGLE_OUTBOARD_HINGED_WING
    steel_grade: str = "S355ML"
    steel_yield_mpa: float = 355.0
    main_mat_length_mm: float = 8000.0
    main_mat_width_mm: float = 6000.0
    main_mat_plate_thk_mm: float = 20.0
    flap_length_mm: float = 3500.0  # Outboard extended length
    flap_width_mm: float = 6000.0
    flap_plate_thk_mm: float = 18.0
    skirt_depth_mm: float = 600.0
    skirt_thk_mm: float = 15.0
    soil_undrained_shear_su_kpa: float = 25.0  # Soft marine clay
    soil_bearing_capacity_allow_kpa: float = 120.0
    jacket_corner_dead_weight_kn: float = 4200.0  # Submerged self-weight on corner
    wave_current_overturning_moment_knm: float = 3500.0
    wave_horizontal_base_shear_kn: float = 650.0
    hinge_assembly_count: int = 4
    hinge_pin_dia_mm: float = 120.0
    hinge_pin_yield_mpa: float = 750.0  # 42CrMo4 QT alloy
    hinge_bracket_thk_mm: float = 40.0
    deployment_prop_strut_od_mm: float = 219.1
    deployment_prop_strut_thk_mm: float = 16.0
    deployment_prop_strut_length_mm: float = 4200.0
    deployment_prop_strut_count: int = 2
    flap_stiffener_spacing_mm: float = 1200.0
    flap_stiffener_depth_mm: float = 300.0
    flap_stiffener_flange_w_mm: float = 200.0
    flap_stiffener_flange_t_mm: float = 18.0
    flap_stiffener_web_t_mm: float = 12.0
    anode_count: int = 12
    anode_mass_kg: float = 65.0


@dataclass
class OffshoreJacketMudmatFlapReport:
    base_bearing_area_unfolded_m2: float
    total_bearing_area_with_flaps_m2: float
    area_expansion_ratio: float
    maximum_soil_bearing_pressure_kpa: float
    allowable_soil_bearing_pressure_kpa: float
    soil_bearing_utilization: float
    soil_sliding_resistance_kn: float
    sliding_resistance_utilization: float
    hinge_pin_double_shear_stress_mpa: float
    allowable_hinge_pin_shear_mpa: float
    hinge_pin_shear_utilization: float
    prop_strut_axial_compression_kn: float
    prop_strut_buckling_capacity_kn: float
    prop_strut_buckling_utilization: float
    flap_plate_bending_stress_mpa: float
    allowable_flap_bending_mpa: float
    flap_plate_bending_utilization: float
    overall_utilization: float
    status: str
    governing_mode: str


class OffshoreJacketMudmatFlapEngine:
    """
    Parametric calculation and CAD generation engine for Offshore Jacket Mudmat Fold-Down Flap (Tekla S50).
    """

    def __init__(self, params: OffshoreJacketMudmatFlapParameters = None):
        self.params = params or OffshoreJacketMudmatFlapParameters()

    def calculate(self) -> OffshoreJacketMudmatFlapReport:
        p = self.params
        fy = p.steel_yield_mpa
        allowable_flexure = 0.90 * fy
        allowable_pin_shear = 0.58 * (p.hinge_pin_yield_mpa / 1.34)

        # 1. Foundation Footprint & Soil Bearing Capacity Expansion
        a_main_m2 = (p.main_mat_length_mm / 1000.0) * (p.main_mat_width_mm / 1000.0)
        a_flap_m2 = (p.flap_length_mm / 1000.0) * (p.flap_width_mm / 1000.0)
        a_total_m2 = a_main_m2 + a_flap_m2
        expansion_ratio = a_total_m2 / max(1.0, a_main_m2)

        # Combined vertical load + moment: q_max = V / A + M / Z
        # Effective width B = width, Length L = main_len + flap_len
        l_eff_m = (p.main_mat_length_mm + p.flap_length_mm) / 1000.0
        w_eff_m = p.main_mat_width_mm / 1000.0
        z_mod_m3 = (w_eff_m * (l_eff_m ** 2)) / 6.0
        q_avg_kpa = p.jacket_corner_dead_weight_kn / a_total_m2
        q_moment_kpa = p.wave_current_overturning_moment_knm / max(0.1, z_mod_m3)
        q_max_kpa = q_avg_kpa + q_moment_kpa
        soil_bearing_util = q_max_kpa / p.soil_bearing_capacity_allow_kpa

        # 2. Seabed Lateral Sliding Resistance with Skirts
        # Resistance H_res = W * tan(delta) + A_skirt * su
        perimeter_m = 2.0 * (l_eff_m + w_eff_m)
        skirt_area_m2 = perimeter_m * (p.skirt_depth_mm / 1000.0)
        adhesion_res_kn = skirt_area_m2 * p.soil_undrained_shear_su_kpa
        friction_res_kn = p.jacket_corner_dead_weight_kn * 0.35
        total_sliding_res_kn = adhesion_res_kn + friction_res_kn
        sliding_util = p.wave_horizontal_base_shear_kn / max(1.0, total_sliding_res_kn)

        # 3. Hinge Knuckle Pin Double Shear Stress
        # Reaction load transmitted across flap hinge line
        flap_load_kn = q_max_kpa * a_flap_m2
        shear_per_hinge_kn = flap_load_kn / max(2, p.hinge_assembly_count)
        # Double shear on pin: tau = V / (2 * A_pin)
        a_pin_mm2 = math.pi * ((p.hinge_pin_dia_mm / 2.0) ** 2)
        pin_shear_stress = (shear_per_hinge_kn * 1000.0) / (2.0 * a_pin_mm2)
        pin_shear_util = pin_shear_stress / allowable_pin_shear

        # 4. Diagonal Deployment Prop Strut Euler Buckling
        # Strut inclined at ~ 45 deg, takes vertical flap reaction component
        strut_axial_kn = (flap_load_kn / max(1, p.deployment_prop_strut_count)) / math.sin(math.radians(45.0))
        d_strut = p.deployment_prop_strut_od_mm
        t_strut = p.deployment_prop_strut_thk_mm
        area_strut_mm2 = math.pi * (d_strut - t_strut) * t_strut
        i_strut_mm4 = (math.pi / 8.0) * ((d_strut - t_strut) ** 3) * t_strut
        e_modulus = 210000.0
        p_cr_strut_kn = (math.pi ** 2 * e_modulus * i_strut_mm4) / ((p.deployment_prop_strut_length_mm ** 2) * 1000.0)
        prop_buckling_cap_kn = 0.70 * p_cr_strut_kn
        prop_buckling_util = strut_axial_kn / max(1.0, prop_buckling_cap_kn)

        # 5. Flap Stiffened Plate Girder Flexural Bending Check per ISO 19902
        # Cantilever span L_flap between prop struts and free edge ~ flap_length / 2
        cant_span_m = (p.flap_length_mm / 2.0) / 1000.0
        s_m = p.flap_stiffener_spacing_mm / 1000.0
        m_stiff_knm = (q_max_kpa * s_m * (cant_span_m ** 2)) / 2.0

        # T-beam stiffener cross-section with effective plate flange
        h_stiff = p.flap_stiffener_depth_mm
        bf = p.flap_stiffener_flange_w_mm
        tf = p.flap_stiffener_flange_t_mm
        tw = p.flap_stiffener_web_t_mm
        tp = p.flap_plate_thk_mm
        beff = min(p.flap_stiffener_spacing_mm, 16.0 * tp + tw)

        # Areas and centroids from base plate bottom
        a_plate = beff * tp
        y_plate = tp / 2.0
        hw = max(10.0, h_stiff - tf)
        a_web = hw * tw
        y_web = tp + hw / 2.0
        a_flange = bf * tf
        y_flange = tp + hw + tf / 2.0

        a_total = a_plate + a_web + a_flange
        y_bar = (a_plate * y_plate + a_web * y_web + a_flange * y_flange) / a_total

        # Moment of inertia
        i_plate = (beff * (tp ** 3)) / 12.0 + a_plate * ((y_bar - y_plate) ** 2)
        i_web = (tw * (hw ** 3)) / 12.0 + a_web * ((y_bar - y_web) ** 2)
        i_flange = (bf * (tf ** 3)) / 12.0 + a_flange * ((y_flange - y_bar) ** 2)
        i_total = i_plate + i_web + i_flange

        c_max = max(y_bar, (tp + hw + tf) - y_bar)
        z_eff_mm3 = i_total / max(1.0, c_max)

        flap_stress_mpa = (m_stiff_knm * 1e6) / z_eff_mm3
        flap_bend_util = flap_stress_mpa / allowable_flexure

        modes = {
            "Seabed Soil Bearing Pressure": soil_bearing_util,
            "Seabed Lateral Sliding Resistance": sliding_util,
            "Hinge Pin Double Shear": pin_shear_util,
            "Prop Strut Buckling": prop_buckling_util,
            "Flap Plate Flexure": flap_bend_util,
        }
        gov_mode = max(modes, key=modes.get)
        overall_util = modes[gov_mode]
        status = "PASS" if overall_util <= 1.0 else "FAIL"

        return OffshoreJacketMudmatFlapReport(
            base_bearing_area_unfolded_m2=round(a_main_m2, 2),
            total_bearing_area_with_flaps_m2=round(a_total_m2, 2),
            area_expansion_ratio=round(expansion_ratio, 2),
            maximum_soil_bearing_pressure_kpa=round(q_max_kpa, 1),
            allowable_soil_bearing_pressure_kpa=round(p.soil_bearing_capacity_allow_kpa, 1),
            soil_bearing_utilization=round(soil_bearing_util, 3),
            soil_sliding_resistance_kn=round(total_sliding_res_kn, 1),
            sliding_resistance_utilization=round(sliding_util, 3),
            hinge_pin_double_shear_stress_mpa=round(pin_shear_stress, 2),
            allowable_hinge_pin_shear_mpa=round(allowable_pin_shear, 2),
            hinge_pin_shear_utilization=round(pin_shear_util, 3),
            prop_strut_axial_compression_kn=round(strut_axial_kn, 1),
            prop_strut_buckling_capacity_kn=round(prop_buckling_cap_kn, 1),
            prop_strut_buckling_utilization=round(prop_buckling_util, 3),
            flap_plate_bending_stress_mpa=round(flap_stress_mpa, 2),
            allowable_flap_bending_mpa=round(allowable_flexure, 2),
            flap_plate_bending_utilization=round(flap_bend_util, 3),
            overall_utilization=round(overall_util, 3),
            status=status,
            governing_mode=gov_mode,
        )

    def generate_cad_elements(self) -> List[Dict[str, Any]]:
        """
        Generates 3D CAD solids representing the Jacket Mudmat with Deployed Fold-Down Flap.
        Produces >= 11 solid elements.
        """
        p = self.params
        elems: List[Dict[str, Any]] = []

        l_main = p.main_mat_length_mm
        w_main = p.main_mat_width_mm
        t_main = p.main_mat_plate_thk_mm
        l_flap = p.flap_length_mm
        w_flap = p.flap_width_mm
        t_flap = p.flap_plate_thk_mm
        d_skirt = p.skirt_depth_mm

        # 1. Main Corner Mudmat Base Plate
        elems.append({
            "name": "Main Corner Mudmat Base Plate",
            "type": "RECTANGULAR_BASE_PLATE",
            "center": (l_main / 2.0, w_main / 2.0, 0.0),
            "dimensions_mm": (l_main, w_main, t_main),
            "material": p.steel_grade,
            "color": "#475569"
        })

        # 2. Articulated Outboard Fold-Down Flap Wing Plate
        elems.append({
            "name": "Articulated Outboard Fold-Down Flap Wing Plate",
            "type": "RECTANGULAR_FLAP_PLATE",
            "center": (l_main + l_flap / 2.0, w_flap / 2.0, 0.0),
            "dimensions_mm": (l_flap, w_flap, t_flap),
            "material": p.steel_grade,
            "color": "#64748b"
        })

        # 3. Main Mudmat Perimeter Penetration Skirts
        elems.append({
            "name": "Main Mudmat Perimeter Penetration Skirt Blades",
            "type": "PERIMETER_SKIRT_BLADES",
            "center": (l_main / 2.0, w_main / 2.0, -d_skirt / 2.0),
            "dimensions_mm": (l_main, w_main, d_skirt),
            "thickness_mm": p.skirt_thk_mm,
            "color": "#334155"
        })

        # 4. Outboard Flap Penetration Skirt Blades
        elems.append({
            "name": "Outboard Flap Penetration Skirt Blades",
            "type": "PERIMETER_SKIRT_BLADES",
            "center": (l_main + l_flap / 2.0, w_flap / 2.0, -d_skirt / 2.0),
            "dimensions_mm": (l_flap, w_flap, d_skirt),
            "thickness_mm": p.skirt_thk_mm,
            "color": "#334155"
        })

        # 5. Line-Bored Double-Shear Hinge Knuckle Assemblies (4x)
        elems.append({
            "name": "Line-Bored Double-Shear Hinge Knuckle Lugs Array",
            "type": "HINGE_KNUCKLE_ARRAY",
            "hinge_count": p.hinge_assembly_count,
            "x_coord": l_main,
            "spacing_mm": w_main / (p.hinge_assembly_count + 1),
            "pin_dia_mm": p.hinge_pin_dia_mm,
            "lug_thk_mm": p.hinge_bracket_thk_mm,
            "color": "#0ea5e9"
        })

        # 6. High-Strength Forged Alloy Hinge Pins (42CrMo4)
        elems.append({
            "name": "High-Strength Forged Alloy Hinge Pins (42CrMo4)",
            "type": "ALLOY_PINS_GROUP",
            "count": p.hinge_assembly_count,
            "pin_dia_mm": p.hinge_pin_dia_mm,
            "length_mm": p.hinge_bracket_thk_mm * 3.0 + 40.0,
            "color": "#f1f5f9"
        })

        # 7. Diagonal Deployment Locking Prop Strut 1
        elems.append({
            "name": "Diagonal Deployment Locking Prop Strut 1",
            "type": "TUBULAR_STRUT",
            "start": (l_main * 0.70, w_main * 0.25, 600.0),
            "end": (l_main + l_flap * 0.70, w_flap * 0.25, 0.0),
            "outer_dia_mm": p.deployment_prop_strut_od_mm,
            "wall_thk_mm": p.deployment_prop_strut_thk_mm,
            "color": "#0284c7"
        })

        # 8. Diagonal Deployment Locking Prop Strut 2
        elems.append({
            "name": "Diagonal Deployment Locking Prop Strut 2",
            "type": "TUBULAR_STRUT",
            "start": (l_main * 0.70, w_main * 0.75, 600.0),
            "end": (l_main + l_flap * 0.70, w_flap * 0.75, 0.0),
            "outer_dia_mm": p.deployment_prop_strut_od_mm,
            "wall_thk_mm": p.deployment_prop_strut_thk_mm,
            "color": "#0284c7"
        })

        # 9. Main Mudmat Internal Orthogonal Stiffener Grid Beams
        elems.append({
            "name": "Main Mudmat Internal Orthogonal Stiffener Grid",
            "type": "STIFFENER_GRID",
            "grid_spacing_mm": 1200.0,
            "web_height_mm": 400.0,
            "thickness_mm": 16.0,
            "color": "#0369a1"
        })

        # 10. ROV Release Trigger Latch Box & Hydraulic Deployment Mounting
        elems.append({
            "name": "ROV Release Trigger Latch & Cylinder Mount Box",
            "type": "ROV_LATCH_BOX",
            "center": (l_main, w_main / 2.0, 350.0),
            "dimensions_mm": (450.0, 350.0, 300.0),
            "color": "#f59e0b"
        })

        # 11. Subsea Sacrificial Zinc Anodes Array (12x)
        elems.append({
            "name": "Mudmat Subsea Sacrificial Zinc Anodes Array",
            "type": "SACRIFICIAL_ANODES_ARRAY",
            "count": p.anode_count,
            "mass_each_kg": p.anode_mass_kg,
            "positions": [
                (l_main * 0.25, w_main * 0.25, 80.0),
                (l_main * 0.75, w_main * 0.25, 80.0),
                (l_main * 0.25, w_main * 0.75, 80.0),
                (l_main * 0.75, w_main * 0.75, 80.0),
                (l_main + l_flap * 0.50, w_flap * 0.25, 80.0),
                (l_main + l_flap * 0.50, w_flap * 0.75, 80.0)
            ],
            "color": "#94a3b8"
        })

        return elems
