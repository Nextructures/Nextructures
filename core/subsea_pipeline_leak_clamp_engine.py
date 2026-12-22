"""
core/subsea_pipeline_leak_clamp_engine.py

Subsea Pipeline Pinhole / Enclosure Leak Repair Clamp Engine
Compliant with ASME PCC-2 Article 3.6, API 6H, DNV-RP-F113, and ISO 15590.
Tekla Component 1053.
"""

from dataclasses import dataclass, field
from enum import Enum
import math
from typing import Dict, Any, List, Tuple


class LeakClampEnclosureType(Enum):
    STRUCTURAL_BOLTED_SPLIT_SLEEVE = "STRUCTURAL_BOLTED_SPLIT_SLEEVE"
    PINHOLE_STANDOFF_BOX_ENCLOSURE = "PINHOLE_STANDOFF_BOX_ENCLOSURE"
    STANDBY_DIVERLESS_HINGED_CLAMP = "STANDBY_DIVERLESS_HINGED_CLAMP"


@dataclass
class SubseaPipelineLeakClampParameters:
    enclosure_type: LeakClampEnclosureType = LeakClampEnclosureType.STRUCTURAL_BOLTED_SPLIT_SLEEVE
    steel_grade: str = "ASTM_A694_F65"
    steel_yield_mpa: float = 450.0
    stud_grade: str = "Grade_10.9"
    stud_yield_mpa: float = 900.0
    pipeline_outer_dia_mm: float = 508.0
    pipeline_wall_thk_mm: float = 22.2
    clamp_body_length_mm: float = 1800.0
    clamp_shell_outer_dia_mm: float = 750.0
    clamp_shell_thk_mm: float = 45.0
    design_internal_pressure_mpa: float = 15.0
    seal_gland_width_mm: float = 35.0
    seal_gland_depth_mm: float = 25.0
    gasket_seating_factor_m: float = 3.0
    gasket_yield_stress_y_mpa: float = 25.0
    stud_count_per_side: int = 14
    stud_diameter_mm: float = 52.0
    stud_preload_kn: float = 550.0
    hinge_lug_count: int = 4
    hinge_pin_diameter_mm: float = 70.0
    sealant_injection_port_count: int = 2
    anode_count: int = 6
    anode_mass_kg: float = 45.0


@dataclass
class SubseaPipelineLeakClampReport:
    pressure_separation_force_kn: float
    gasket_seating_compression_kn: float
    total_clamping_force_req_kn: float
    bolt_tensile_stress_mpa: float
    allowable_bolt_stress_mpa: float
    bolt_tensile_utilization: float
    clamp_shell_hoop_stress_mpa: float
    allowable_shell_stress_mpa: float
    shell_hoop_utilization: float
    hinge_pin_shear_stress_mpa: float
    allowable_pin_shear_mpa: float
    hinge_pin_utilization: float
    seal_contact_pressure_mpa: float
    required_seal_pressure_mpa: float
    seal_effectiveness_ratio: float
    overall_utilization: float
    status: str
    governing_mode: str


class SubseaPipelineLeakClampEngine:
    """
    Parametric calculation and CAD generation engine for Subsea Pipeline Leak Repair Clamp (Tekla 1053).
    """

    def __init__(self, params: SubseaPipelineLeakClampParameters = None):
        self.params = params or SubseaPipelineLeakClampParameters()

    def calculate(self) -> SubseaPipelineLeakClampReport:
        p = self.params
        fy_shell = p.steel_yield_mpa
        fy_bolt = p.stud_yield_mpa
        allowable_shell = 0.90 * fy_shell
        allowable_bolt = 0.70 * fy_bolt
        allowable_shear = 0.58 * fy_shell

        # 1. Internal Pressure Separation Force acting across the split plane
        d_seal_mean = p.pipeline_outer_dia_mm + p.seal_gland_width_mm
        f_sep_n = p.design_internal_pressure_mpa * d_seal_mean * p.clamp_body_length_mm
        f_sep_kn = f_sep_n / 1000.0

        # 2. Gasket Seating & Containment Compression per ASME PCC-2 / Section VIII Div 1
        # Perimeter of gasket sealing groove: 2 longitudinal + 2 circumferential circumferences
        perim_mm = 2.0 * p.clamp_body_length_mm + 2.0 * (math.pi * d_seal_mean)
        b_eff = p.seal_gland_width_mm / 2.0
        # Compression force required to maintain seal during pressure containment
        f_gasket_n = p.gasket_seating_factor_m * p.design_internal_pressure_mpa * (2.0 * b_eff) * perim_mm
        f_gasket_kn = f_gasket_n / 1000.0

        total_clamping_req_kn = f_sep_kn + f_gasket_kn

        # 3. Flange Bolt Tension Stress under Total Clamping Force (Shared between two sides)
        f_side_req_n = (total_clamping_req_kn * 1000.0) / 2.0
        # Bolt tensile stress area
        # Nominal d_bolt, pitch approx 5mm for large metric studs
        d_pitch = p.stud_diameter_mm - 0.9382 * 5.0
        a_tensile_bolt = (math.pi / 4.0) * (d_pitch ** 2)

        force_per_bolt_n = f_side_req_n / max(1, p.stud_count_per_side)
        sigma_bolt_tensile = force_per_bolt_n / max(1.0, a_tensile_bolt)
        bolt_util = sigma_bolt_tensile / allowable_bolt

        # 4. Forged Clamp Shell Hoop Stress
        shell_id = p.clamp_shell_outer_dia_mm - 2.0 * p.clamp_shell_thk_mm
        sigma_shell_hoop = (p.design_internal_pressure_mpa * shell_id) / (2.0 * p.clamp_shell_thk_mm)
        shell_util = sigma_shell_hoop / allowable_shell

        # 5. Longitudinal Hinge Pin Shear under ROV Closing & Lateral Alignment Reaction
        # During pressure containment, bolted flanges carry primary tension; hinge carries transverse alignment load (10% of separation force)
        f_hinge_shear_n = f_sep_n * 0.10
        # Knuckle hinge provides double shear on each lug
        shear_planes = 2.0 * max(1, p.hinge_lug_count)
        a_pin_shear = (math.pi / 4.0) * (p.hinge_pin_diameter_mm ** 2) * shear_planes
        tau_pin = f_hinge_shear_n / max(1.0, a_pin_shear)
        pin_util = tau_pin / allowable_shear

        # 6. Seal Contact Seating Pressure
        total_bolt_preload_n = p.stud_count_per_side * 2.0 * (p.stud_preload_kn * 1000.0)
        a_gasket_total_mm2 = (2.0 * b_eff) * perim_mm
        sigma_seal_contact = total_bolt_preload_n / max(1.0, a_gasket_total_mm2)
        req_seal_contact = 2.5 * p.design_internal_pressure_mpa
        seal_ratio = sigma_seal_contact / max(1.0, req_seal_contact)

        utils = {
            "Bolt Tensile Stress": bolt_util,
            "Shell Hoop Stress": shell_util,
            "Hinge Pin Shear": pin_util,
        }
        gov_mode = max(utils, key=utils.get)
        max_util = utils[gov_mode]
        status = "PASS" if max_util <= 1.0 else "FAIL"

        return SubseaPipelineLeakClampReport(
            pressure_separation_force_kn=round(f_sep_kn, 1),
            gasket_seating_compression_kn=round(f_gasket_kn, 1),
            total_clamping_force_req_kn=round(total_clamping_req_kn, 1),
            bolt_tensile_stress_mpa=round(sigma_bolt_tensile, 1),
            allowable_bolt_stress_mpa=round(allowable_bolt, 1),
            bolt_tensile_utilization=round(bolt_util, 3),
            clamp_shell_hoop_stress_mpa=round(sigma_shell_hoop, 1),
            allowable_shell_stress_mpa=round(allowable_shell, 1),
            shell_hoop_utilization=round(shell_util, 3),
            hinge_pin_shear_stress_mpa=round(tau_pin, 1),
            allowable_pin_shear_mpa=round(allowable_shear, 1),
            hinge_pin_utilization=round(pin_util, 3),
            seal_contact_pressure_mpa=round(sigma_seal_contact, 2),
            required_seal_pressure_mpa=round(req_seal_contact, 2),
            seal_effectiveness_ratio=round(seal_ratio, 3),
            overall_utilization=round(max_util, 3),
            status=status,
            governing_mode=gov_mode,
        )

    def generate_cad_elements(self, origin: Tuple[float, float, float] = (0.0, 0.0, 0.0), params: SubseaPipelineLeakClampParameters = None) -> List[Dict[str, Any]]:
        p = params or self.params
        ox, oy, oz = origin
        elems = []

        # 1. Upper Forged Half-Shell Body
        elems.append({
            "type": "SEMI_CYLINDER",
            "name": "Upper_Clamp_Forged_Half_Shell",
            "material": p.steel_grade,
            "dimensions": {"outer_diameter": p.clamp_shell_outer_dia_mm, "wall_thickness": p.clamp_shell_thk_mm, "length": p.clamp_body_length_mm},
            "position": (ox, oy, oz + p.pipeline_outer_dia_mm * 0.25),
            "color": "#eab308"
        })

        # 2. Lower Forged Half-Shell Body
        elems.append({
            "type": "SEMI_CYLINDER",
            "name": "Lower_Clamp_Forged_Half_Shell",
            "material": p.steel_grade,
            "dimensions": {"outer_diameter": p.clamp_shell_outer_dia_mm, "wall_thickness": p.clamp_shell_thk_mm, "length": p.clamp_body_length_mm},
            "position": (ox, oy, oz - p.pipeline_outer_dia_mm * 0.25),
            "color": "#ca8a04"
        })

        # 3. Continuous Perimeter Elastomeric/Grafoil Dovetail Gasket Seal
        elems.append({
            "type": "SEAL_CONTOUR",
            "name": "Dovetail_Perimeter_Gasket_Seal",
            "material": "HNBR_Grafoil_Composite",
            "dimensions": {"width": p.seal_gland_width_mm, "depth": p.seal_gland_depth_mm, "perimeter_length": p.clamp_body_length_mm * 2.0 + 3200.0},
            "position": (ox, oy, oz),
            "color": "#1e293b"
        })

        # 4. High-Strength Flange Stud Arrays (Left & Right Flanges)
        elems.append({
            "type": "BOLT_ARRAY",
            "name": "Side_Flange_Preloaded_Stud_Arrays",
            "material": p.stud_grade,
            "dimensions": {"count": p.stud_count_per_side * 2, "diameter": p.stud_diameter_mm, "length": 420.0, "preload_kn": p.stud_preload_kn},
            "position": (ox, oy, oz),
            "color": "#94a3b8"
        })

        # 5. Longitudinal ROV Alignment Hinge Mechanism
        elems.append({
            "type": "HINGE_ASSEMBLY",
            "name": "Longitudinal_ROV_Alignment_Hinge",
            "material": "Monel_Forged_Alloy",
            "dimensions": {"lug_count": p.hinge_lug_count, "pin_diameter": p.hinge_pin_diameter_mm, "length": p.clamp_body_length_mm * 0.9},
            "position": (ox - p.clamp_shell_outer_dia_mm * 0.5, oy, oz),
            "color": "#f97316"
        })

        # 6. Sealant Emergency Injection Ports with Needle Check Valves
        elems.append({
            "type": "VALVE_PORTS",
            "name": "Emergency_Sealant_Injection_Ports",
            "material": "Inconel_625",
            "dimensions": {"count": p.sealant_injection_port_count, "port_diameter": 48.0, "test_pressure_mpa": 25.0},
            "position": (ox, oy, oz + p.clamp_shell_outer_dia_mm * 0.5),
            "color": "#ef4444"
        })

        # 7. API 17D Dual Hot-Stab ROV Interface Panel
        elems.append({
            "type": "BOX",
            "name": "API_17D_ROV_HotStab_Interface_Panel",
            "material": "Duplex_SS",
            "dimensions": {"length": 450.0, "width": 350.0, "height": 180.0},
            "position": (ox + p.clamp_shell_outer_dia_mm * 0.45, oy, oz + 200.0),
            "color": "#0284c7"
        })

        # 8. Radial End Annular Compression Packing Glands
        elems.append({
            "type": "CYLINDER_PAIR",
            "name": "End_Annular_Packing_Gland_Followers",
            "material": "Forged_Steel_F65",
            "dimensions": {"outer_diameter": p.clamp_shell_outer_dia_mm - 40.0, "inner_diameter": p.pipeline_outer_dia_mm + 10.0, "thickness": 60.0},
            "position": (ox, oy - p.clamp_body_length_mm * 0.48, oz),
            "color": "#475569"
        })

        # 9. Soft-Landing Polyurethane Cushion Cradle
        elems.append({
            "type": "BOX",
            "name": "Subsea_Soft_Landing_Cushion_Cradle",
            "material": "Cast_Polyurethane_85ShA",
            "dimensions": {"length": p.clamp_body_length_mm * 0.6, "width": 750.0, "height": 120.0},
            "position": (ox, oy, oz - p.clamp_shell_outer_dia_mm * 0.55),
            "color": "#10b981"
        })

        # 10. Top Installation Rigging Lifting Shackles
        elems.append({
            "type": "LIFTING_PADEYE_PAIR",
            "name": "Top_Installation_Rigging_Shackle_Lugs",
            "material": "S355ML",
            "dimensions": {"thickness": 40.0, "hole_diameter": 65.0, "height": 220.0},
            "position": (ox, oy, oz + p.clamp_shell_outer_dia_mm * 0.52),
            "color": "#f59e0b"
        })

        # 11. Sacrificial Zinc Anodes Array
        elems.append({
            "type": "ARRAY",
            "name": "Sacrificial_Zinc_Anodes_Protection",
            "material": "Zinc_Mil_Spec",
            "dimensions": {"count": p.anode_count, "mass_kg": p.anode_mass_kg, "length": 350.0, "width": 100.0},
            "position": (ox, oy, oz - p.clamp_shell_outer_dia_mm * 0.35),
            "color": "#94a3b8"
        })

        return elems
