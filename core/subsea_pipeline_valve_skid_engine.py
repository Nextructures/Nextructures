"""
core/subsea_pipeline_valve_skid_engine.py

Subsea ROV-Operated Pipeline Isolation Valve Skid & Actuator Protection Cage Engine
Compliant with API Spec 6D SS (Subsea Pipeline Valves), ISO 13628-15,
DNV-ST-F101, ASME B31.8, and API Spec 17D.
Tekla Component 1039.
"""

from dataclasses import dataclass, field
from enum import Enum
import math
from typing import Dict, Any, List, Tuple


class SubseaValveType(Enum):
    BALL_VALVE_FAIL_SAFE_CLOSE = "BALL_VALVE_FAIL_SAFE_CLOSE"
    GATE_VALVE_DOUBLE_BLOCK = "GATE_VALVE_DOUBLE_BLOCK"
    CHECK_VALVE_NON_RETURN = "CHECK_VALVE_NON_RETURN"


@dataclass
class SubseaPipelineValveSkidParameters:
    valve_type: SubseaValveType = SubseaValveType.BALL_VALVE_FAIL_SAFE_CLOSE
    steel_grade: str = "S355ML"
    steel_yield_mpa: float = 355.0
    steel_uts_mpa: float = 490.0
    valve_body_material: str = "F65 / 316L Clad"
    valve_body_yield_mpa: float = 450.0
    nominal_pipe_size_inch: float = 16.0       # 16" NB
    pipeline_od_mm: float = 406.4              # 406.4 mm
    design_pressure_mpa: float = 25.0          # 250 bar (25 MPa)
    chassis_length_mm: float = 2400.0          # Protective cage skid length
    chassis_width_mm: float = 1800.0           # Protective cage skid width
    chassis_height_mm: float = 1700.0          # Protective cage skid height
    chassis_tube_size_mm: float = 120.0        # RHS 120x120x10 tubular frame
    chassis_tube_thk_mm: float = 10.0
    valve_body_od_mm: float = 780.0            # Forged valve body OD
    valve_wall_thk_mm: float = 55.0            # Pressure containment wall
    actuator_count: int = 2                    # Dual spring-return hydraulic actuators
    actuator_dia_mm: float = 420.0             # Actuator barrel OD
    rov_bucket_standard: str = "API 17D Class 4"
    rov_torque_limit_nm: float = 2700.0        # Operating torque limit
    rov_snag_load_kn: float = 50.0             # Accidental snagging load
    lifting_lug_count: int = 4                 # 4-point rigging padeyes
    skid_dry_weight_kn: float = 115.0          # Assembly dry weight
    anode_count: int = 6                       # Sacrificial zinc anodes
    anode_mass_kg: float = 35.0


@dataclass
class SubseaPipelineValveSkidReport:
    valve_hoop_stress_mpa: float
    allowable_valve_hoop_mpa: float
    valve_hoop_utilization: float
    cage_snag_bending_moment_knm: float
    cage_snag_stress_mpa: float
    allowable_cage_stress_mpa: float
    cage_snag_utilization: float
    chassis_lift_bending_moment_knm: float
    chassis_lift_stress_mpa: float
    allowable_chassis_stress_mpa: float
    chassis_lift_utilization: float
    rov_stem_torsion_stress_mpa: float
    allowable_stem_torsion_mpa: float
    rov_stem_torsion_utilization: float
    actuator_bracket_shear_mpa: float
    allowable_bracket_shear_mpa: float
    actuator_bracket_utilization: float
    padeye_bearing_stress_mpa: float
    allowable_padeye_bearing_mpa: float
    padeye_bearing_utilization: float
    overall_utilization: float
    status: str
    governing_mode: str


class SubseaPipelineValveSkidEngine:
    """
    Parametric calculation and CAD generation engine for Subsea Pipeline Valve Skid (Tekla 1039).
    """

    def __init__(self, params: SubseaPipelineValveSkidParameters = None):
        self.params = params or SubseaPipelineValveSkidParameters()

    def calculate(self) -> SubseaPipelineValveSkidReport:
        p = self.params
        fy = p.steel_yield_mpa
        fy_valve = p.valve_body_yield_mpa

        # 1. Valve Body Pressure Containment Hoop Stress (ASME B31.8 / API 6D SS)
        # Thick wall cylinder Lam\u00e9 hoop stress: sigma_h = P * (D_out^2 + D_in^2) / (D_out^2 - D_in^2)
        d_out = p.valve_body_od_mm
        d_in = d_out - 2.0 * p.valve_wall_thk_mm
        sigma_hoop_mpa = p.design_pressure_mpa * ((d_out ** 2.0 + d_in ** 2.0) / (d_out ** 2.0 - d_in ** 2.0))
        allow_hoop_mpa = 0.60 * fy_valve  # 0.60 * 450 = 270 MPa
        valve_hoop_util = sigma_hoop_mpa / max(allow_hoop_mpa, 1.0)

        # 2. Protective Tubular Cage Rail Snag Impact (ISO 13628-8, 50 kN load)
        # Snag at midspan of outer longitudinal rail: L_span = chassis_length_mm
        m_snag_knm = (p.rov_snag_load_kn * (p.chassis_length_mm / 1000.0)) / 4.0  # ~30 kNm
        # RHS 120x120x8: b=120, h=120, t=8
        b_rhs = p.chassis_tube_size_mm
        t_rhs = p.chassis_tube_thk_mm
        i_rhs = (b_rhs ** 4.0 - (b_rhs - 2 * t_rhs) ** 4.0) / 12.0
        wel_rhs = i_rhs / (b_rhs / 2.0)  # mm3 (~120,000 mm3)
        sigma_snag_mpa = (m_snag_knm * 1e6) / wel_rhs
        allow_snag_mpa = 0.75 * fy  # Accidental snagging limit
        cage_snag_util = sigma_snag_mpa / max(allow_snag_mpa, 1.0)

        # 3. Base Skid Chassis Beam Flexure During Rigged Lift (DNV-ST-N001)
        # Lift load: 1.30 DAF * 115 kN = 149.5 kN shared between two longitudinal runners
        w_runner_kn = (1.30 * p.skid_dry_weight_kn) / 2.0
        m_lift_knm = (w_runner_kn * (p.chassis_length_mm / 1000.0)) / 8.0  # kNm
        sigma_lift_mpa = (m_lift_knm * 1e6) / wel_rhs
        allow_lift_mpa = 0.66 * fy
        chassis_lift_util = sigma_lift_mpa / max(allow_lift_mpa, 1.0)

        # 4. ROV Operating Stem Keyway Torsional Shear (API 17D Class 4)
        # Operating torque: T = 2700 Nm, stem diameter d = 65 mm (17-4PH stainless, yield 750 MPa)
        d_stem_mm = 65.0
        w_p_stem = (math.pi / 16.0) * (d_stem_mm ** 3.0)  # mm3
        tau_stem_mpa = (p.rov_torque_limit_nm * 1000.0) / w_p_stem
        allow_stem_mpa = 0.50 * 750.0  # 375 MPa
        rov_stem_util = tau_stem_mpa / max(allow_stem_mpa, 1.0)

        # 5. Actuator Mounting Trunnion Bracket Shear
        # Heavy bracket plates (2x 25 mm thk x 160 mm depth)
        a_bracket_shear = 2.0 * (25.0 * 160.0)
        # Actuator dynamic thrust ~ 80 kN
        f_actuator_kn = 80.0
        tau_bracket_mpa = (f_actuator_kn * 1000.0) / a_bracket_shear
        allow_bracket_shear_mpa = 0.40 * fy
        bracket_util = tau_bracket_mpa / max(allow_bracket_shear_mpa, 1.0)

        # 6. Rigging Padeye Bearing Under Lift
        # Lift load per padeye: (149.5 kN * 1.25 skew) / 4 = 46.7 kN
        f_pad_kn = (1.30 * 1.25 * p.skid_dry_weight_kn) / 4.0
        # Padeye: pin dia 40 mm, plate thk 25 mm
        sigma_pad_mpa = (f_pad_kn * 1000.0) / (40.0 * 25.0)
        allow_pad_mpa = 0.90 * fy
        padeye_util = sigma_pad_mpa / max(allow_pad_mpa, 1.0)

        # Overall Status & Governing Mode
        checks = [
            ("Valve Pressure Hoop Stress", valve_hoop_util),
            ("Cage Snag Bending", cage_snag_util),
            ("Chassis Lift Bending", chassis_lift_util),
            ("ROV Stem Torsion", rov_stem_util),
            ("Actuator Bracket Shear", bracket_util),
            ("Lifting Padeye Bearing", padeye_util),
        ]
        checks.sort(key=lambda c: c[1], reverse=True)
        gov_mode, max_util = checks[0]
        status = "PASS" if max_util <= 1.0 else "FAIL"

        return SubseaPipelineValveSkidReport(
            valve_hoop_stress_mpa=round(sigma_hoop_mpa, 1),
            allowable_valve_hoop_mpa=round(allow_hoop_mpa, 1),
            valve_hoop_utilization=round(valve_hoop_util, 3),
            cage_snag_bending_moment_knm=round(m_snag_knm, 2),
            cage_snag_stress_mpa=round(sigma_snag_mpa, 1),
            allowable_cage_stress_mpa=round(allow_snag_mpa, 1),
            cage_snag_utilization=round(cage_snag_util, 3),
            chassis_lift_bending_moment_knm=round(m_lift_knm, 2),
            chassis_lift_stress_mpa=round(sigma_lift_mpa, 1),
            allowable_chassis_stress_mpa=round(allow_lift_mpa, 1),
            chassis_lift_utilization=round(chassis_lift_util, 3),
            rov_stem_torsion_stress_mpa=round(tau_stem_mpa, 1),
            allowable_stem_torsion_mpa=round(allow_stem_mpa, 1),
            rov_stem_torsion_utilization=round(rov_stem_util, 3),
            actuator_bracket_shear_mpa=round(tau_bracket_mpa, 2),
            allowable_bracket_shear_mpa=round(allow_bracket_shear_mpa, 1),
            actuator_bracket_utilization=round(bracket_util, 3),
            padeye_bearing_stress_mpa=round(sigma_pad_mpa, 1),
            allowable_padeye_bearing_mpa=round(allow_pad_mpa, 1),
            padeye_bearing_utilization=round(padeye_util, 3),
            overall_utilization=round(max_util, 3),
            status=status,
            governing_mode=gov_mode,
        )

    def generate_3d_solids(self) -> List[Dict[str, Any]]:
        """
        Generate >= 12 parametric 3D CAD solid primitives representing the valve skid.
        """
        p = self.params
        solids = []

        # 1. Base Skid Longitudinal Runner Chords (RHS 120x120x8)
        solids.append({
            "name": "base_skid_runner_left",
            "type": "box",
            "dimensions": [p.chassis_length_mm, p.chassis_tube_size_mm, p.chassis_tube_size_mm],
            "position": [0.0, -p.chassis_width_mm / 2.0 + p.chassis_tube_size_mm / 2.0, p.chassis_tube_size_mm / 2.0],
            "material": p.steel_grade,
            "color": "#334155",
            "description": "Lower longitudinal skid runner beam left"
        })
        solids.append({
            "name": "base_skid_runner_right",
            "type": "box",
            "dimensions": [p.chassis_length_mm, p.chassis_tube_size_mm, p.chassis_tube_size_mm],
            "position": [0.0, p.chassis_width_mm / 2.0 - p.chassis_tube_size_mm / 2.0, p.chassis_tube_size_mm / 2.0],
            "material": p.steel_grade,
            "color": "#334155",
            "description": "Lower longitudinal skid runner beam right"
        })

        # 2. Four Vertical Corner Protection Posts
        dx = p.chassis_length_mm / 2.0 - p.chassis_tube_size_mm / 2.0
        dy = p.chassis_width_mm / 2.0 - p.chassis_tube_size_mm / 2.0
        h_post = p.chassis_height_mm - p.chassis_tube_size_mm
        for i, (cx, cy) in enumerate([(-dx, -dy), (dx, -dy), (-dx, dy), (dx, dy)]):
            solids.append({
                "name": f"corner_protection_post_{i+1}",
                "type": "box",
                "dimensions": [p.chassis_tube_size_mm, p.chassis_tube_size_mm, h_post],
                "position": [cx, cy, p.chassis_height_mm / 2.0],
                "material": p.steel_grade,
                "color": "#475569",
                "description": f"Vertical tubular corner protection post {i+1}"
            })

        # 3. Upper Perimeter Protection Roof Rim Chords
        solids.append({
            "name": "upper_roof_perimeter_rim",
            "type": "box",
            "dimensions": [p.chassis_length_mm, p.chassis_width_mm, p.chassis_tube_size_mm],
            "position": [0.0, 0.0, p.chassis_height_mm - p.chassis_tube_size_mm / 2.0],
            "material": p.steel_grade,
            "color": "#334155",
            "description": "Upper protective roll-cage roof framing rim"
        })

        # 4. Central Forged Subsea Ball Valve Body
        solids.append({
            "name": "forged_valve_body_shell",
            "type": "sphere",
            "radius": p.valve_body_od_mm / 2.0,
            "position": [0.0, 0.0, p.chassis_height_mm * 0.42],
            "material": p.valve_body_material,
            "color": "#0284C7",
            "description": "Heavy forged high-pressure subsea valve body sphere"
        })

        # 5. Inflow and Outflow Pipeline Tie-In Hub Necks
        neck_len = (p.chassis_length_mm - p.valve_body_od_mm) / 2.0 + 100.0
        for i, sign in enumerate([-1.0, 1.0]):
            solids.append({
                "name": f"pipeline_tie_in_neck_{i+1}",
                "type": "cylinder",
                "radius": p.pipeline_od_mm / 2.0,
                "height": neck_len,
                "position": [sign * (p.valve_body_od_mm / 2.0 + neck_len / 2.0), 0.0, p.chassis_height_mm * 0.42],
                "rotation": [0.0, 90.0, 0.0],
                "material": p.valve_body_material,
                "color": "#0D9488",
                "description": f"Welded neck tie-in hub flange pipe {i+1}"
            })

        # 6. Dual Spring-Return Hydraulic Actuators (Left & Right)
        for i, sign in enumerate([-1.0, 1.0]):
            solids.append({
                "name": f"hydraulic_actuator_cylinder_{i+1}",
                "type": "cylinder",
                "radius": p.actuator_dia_mm / 2.0,
                "height": 550.0,
                "position": [0.0, sign * (p.valve_body_od_mm / 2.0 + 180.0), p.chassis_height_mm * 0.42],
                "rotation": [90.0, 0.0, 0.0],
                "material": "Duplex 22Cr",
                "color": "#DC2626",
                "description": f"Spring-return fail-safe hydraulic actuator barrel {i+1}"
            })

        # 7. ROV Torque Tool Receptacle Bucket (Top)
        solids.append({
            "name": "rov_torque_bucket_receptacle",
            "type": "cone",
            "radius_bottom": 130.0,
            "radius_top": 90.0,
            "height": 220.0,
            "position": [0.0, 0.0, p.chassis_height_mm * 0.42 + p.valve_body_od_mm / 2.0 + 110.0],
            "material": "AISI 316L",
            "color": "#FBBF24",
            "description": "API 17D Class 4 ROV torque tool docking receptacle bucket"
        })

        # 8. Rigging Lifting Padeyes (4 units)
        for i, (cx, cy) in enumerate([(-dx, -dy), (dx, -dy), (-dx, dy), (dx, dy)]):
            solids.append({
                "name": f"skid_lifting_padeye_{i+1}",
                "type": "box",
                "dimensions": [100.0, 25.0, 130.0],
                "position": [cx, cy, p.chassis_height_mm + 65.0],
                "material": p.steel_grade,
                "color": "#F97316",
                "description": f"4-point rigging lifting padeye {i+1}"
            })

        # 9. Sacrificial Zinc Anodes
        for i, (px, py) in enumerate([(-dx + 100.0, 0.0), (dx - 100.0, 0.0), (0.0, -dy + 80.0), (0.0, dy - 80.0)]):
            solids.append({
                "name": f"zinc_anode_block_{i+1}",
                "type": "box",
                "dimensions": [250.0, 90.0, 90.0],
                "position": [px, py, p.chassis_tube_size_mm + 50.0],
                "material": "Al-Zn-In Alloy",
                "color": "#94A3B8",
                "description": f"Cathodic protection zinc anode block {i+1}"
            })

        return solids

    generate_cad_elements = generate_3d_solids
