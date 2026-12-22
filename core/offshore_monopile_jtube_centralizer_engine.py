"""
core/offshore_monopile_jtube_centralizer_engine.py

Offshore Monopile Internal J-Tube Centralizer Clamp & Elastomeric Guide Engine
Compliant with DNV-ST-0126 (Support structures for wind turbines),
DNV-ST-0145 (Offshore substations), IEC 61400-3-1, and ISO 19902.
Tekla Macro S41.
"""

from dataclasses import dataclass, field
from enum import Enum
import math
from typing import Dict, Any, List, Tuple


class CentralizerArrangement(Enum):
    THREE_ARM_RADIAL_TRIPOD = "THREE_ARM_RADIAL_TRIPOD"
    FOUR_ARM_CRUCIFORM = "FOUR_ARM_CRUCIFORM"
    ADJUSTABLE_TELESCOPIC_STRUT = "ADJUSTABLE_TELESCOPIC_STRUT"


@dataclass
class OffshoreMonopileJTubeCentralizerParameters:
    arrangement: CentralizerArrangement = CentralizerArrangement.THREE_ARM_RADIAL_TRIPOD
    steel_grade: str = "S355ML"
    steel_yield_mpa: float = 355.0
    jtube_outer_dia_mm: float = 610.0  # 24" nominal subsea cable conduit
    jtube_wall_thk_mm: float = 25.0
    clamp_collar_width_mm: float = 650.0
    clamp_collar_thk_mm: float = 35.0
    elastomer_liner_thk_mm: float = 25.0  # Chloroprene damping liner
    elastomer_friction_coeff: float = 0.35
    elastomer_allowable_comp_mpa: float = 12.0
    bolt_count: int = 8  # M36 Grade 10.9 clamp studs
    bolt_dia_mm: float = 36.0
    bolt_grade_uts_mpa: float = 1000.0
    bolt_preload_kn: float = 480.0
    standoff_arm_count: int = 3  # Tripod 120 deg
    standoff_arm_length_mm: float = 1200.0  # Distance from J-tube center to monopile wall
    standoff_rhs_width_mm: float = 200.0
    standoff_rhs_height_mm: float = 150.0
    standoff_rhs_thk_mm: float = 12.0
    monopile_inner_dia_mm: float = 7500.0
    monopile_backing_plate_thk_mm: float = 30.0
    monopile_backing_plate_w_mm: float = 450.0
    monopile_backing_plate_h_mm: float = 600.0
    hydrodynamic_transverse_drag_kn: float = 180.0
    vertical_vibration_slip_load_kn: float = 350.0
    anode_count: int = 6
    anode_mass_kg: float = 35.0


@dataclass
class OffshoreMonopileJTubeCentralizerReport:
    total_clamping_normal_force_kn: float
    frictional_axial_holding_capacity_kn: float
    axial_slip_resistance_utilization: float
    elastomer_contact_pressure_mpa: float
    elastomer_pressure_utilization: float
    clamp_bolt_tension_stress_mpa: float
    allowable_bolt_tension_mpa: float
    clamp_bolt_tension_utilization: float
    standoff_strut_axial_load_kn: float
    standoff_strut_buckling_capacity_kn: float
    standoff_strut_buckling_utilization: float
    monopile_hull_doubler_shear_stress_mpa: float
    allowable_doubler_shear_mpa: float
    monopile_hull_shear_utilization: float
    overall_utilization: float
    status: str
    governing_mode: str


class OffshoreMonopileJTubeCentralizerEngine:
    """
    Parametric calculation and CAD generation engine for Offshore Monopile Internal J-Tube Centralizer (Tekla S41).
    """

    def __init__(self, params: OffshoreMonopileJTubeCentralizerParameters = None):
        self.params = params or OffshoreMonopileJTubeCentralizerParameters()

    def calculate(self) -> OffshoreMonopileJTubeCentralizerReport:
        p = self.params
        fy = p.steel_yield_mpa
        allowable_shear = 0.58 * fy

        # 1. Clamping Force & Normal Contact Pressure
        # Total normal clamping force developed by pretensioned studs (half on each side)
        bolts_per_side = p.bolt_count / 2.0
        total_bolt_preload_per_side = bolts_per_side * p.bolt_preload_kn
        # Total normal radial clamping force F_norm ~ 2 * F_bolt_side
        total_clamping_normal_force_kn = 2.0 * total_bolt_preload_per_side

        # 2. Frictional Axial Holding Capacity against Vertical Slip
        # Slip capacity = mu * total_clamping_normal_force
        frictional_holding_cap_kn = p.elastomer_friction_coeff * total_clamping_normal_force_kn
        axial_slip_util = p.vertical_vibration_slip_load_kn / max(1.0, frictional_holding_cap_kn)

        # 3. Elastomeric Liner Compression Pressure
        # Contact area over semicircular projected area = D_jtube * Width
        contact_area_mm2 = p.jtube_outer_dia_mm * p.clamp_collar_width_mm
        elastomer_pressure_mpa = (total_clamping_normal_force_kn * 1000.0) / contact_area_mm2
        elastomer_press_util = elastomer_pressure_mpa / p.elastomer_allowable_comp_mpa

        # 4. Clamp Stud Bolt Tension Stress Check
        # Nominal tensile stress area A_s ~ 0.78 * d^2
        a_bolt_mm2 = 0.7854 * (p.bolt_dia_mm - 0.9382 * 4.0) ** 2  # M36 pitch 4.0
        bolt_stress_mpa = (p.bolt_preload_kn * 1000.0) / a_bolt_mm2
        allowable_bolt_tension = 0.70 * p.bolt_grade_uts_mpa
        bolt_tension_util = bolt_stress_mpa / allowable_bolt_tension

        # 5. Standoff Strut Column Buckling per DNV-ST-0126 / ISO 19902
        # Arm axial reaction under lateral drag load
        angle_spread = 2.0 * math.pi / max(3, p.standoff_arm_count)
        strut_axial_load_kn = p.hydrodynamic_transverse_drag_kn / (math.cos(angle_spread / 2.0) if math.cos(angle_spread / 2.0) > 0.1 else 1.0)

        # RHS cross-section properties
        b = p.standoff_rhs_width_mm
        h = p.standoff_rhs_height_mm
        t = p.standoff_rhs_thk_mm
        area_rhs_mm2 = 2.0 * t * (b + h - 2.0 * t)
        # Moment of inertia about minor axis (height h = 150)
        i_minor = (b * (h ** 3) - (b - 2.0 * t) * ((h - 2.0 * t) ** 3)) / 12.0
        r_gyration = math.sqrt(i_minor / area_rhs_mm2)
        slenderness = p.standoff_arm_length_mm / r_gyration

        # Euler critical buckling capacity P_cr = pi^2 * E * I / L^2
        e_modulus = 210000.0  # MPa
        p_euler_kn = (math.pi ** 2 * e_modulus * i_minor) / (p.standoff_arm_length_mm ** 2 * 1000.0)
        # Factored capacity with Johnson-Euler column curve
        chi = 1.0 / (1.0 + (slenderness / 85.0) ** 2)
        strut_buckling_cap_kn = min(p_euler_kn * 0.70, chi * (area_rhs_mm2 * fy / 1000.0))
        strut_buckling_util = strut_axial_load_kn / max(1.0, strut_buckling_cap_kn)

        # 6. Monopile Hull Doubler Backing Plate Shear Stress
        weld_len_doubler = 2.0 * (p.monopile_backing_plate_w_mm + p.monopile_backing_plate_h_mm)
        weld_throat = 0.707 * min(15.0, p.monopile_backing_plate_thk_mm)
        shear_area_weld = weld_len_doubler * weld_throat
        doubler_shear_stress = (strut_axial_load_kn * 1000.0) / max(100.0, shear_area_weld)
        doubler_shear_util = doubler_shear_stress / allowable_shear

        modes = {
            "Axial Slip Resistance": axial_slip_util,
            "Elastomer Compression Pressure": elastomer_press_util,
            "Clamp Stud Bolt Tension": bolt_tension_util,
            "Standoff Strut Buckling": strut_buckling_util,
            "Monopile Doubler Shear": doubler_shear_util,
        }
        gov_mode = max(modes, key=modes.get)
        overall_util = modes[gov_mode]
        status = "PASS" if overall_util <= 1.0 else "FAIL"

        return OffshoreMonopileJTubeCentralizerReport(
            total_clamping_normal_force_kn=round(total_clamping_normal_force_kn, 1),
            frictional_axial_holding_capacity_kn=round(frictional_holding_cap_kn, 1),
            axial_slip_resistance_utilization=round(axial_slip_util, 3),
            elastomer_contact_pressure_mpa=round(elastomer_pressure_mpa, 2),
            elastomer_pressure_utilization=round(elastomer_press_util, 3),
            clamp_bolt_tension_stress_mpa=round(bolt_stress_mpa, 2),
            allowable_bolt_tension_mpa=round(allowable_bolt_tension, 2),
            clamp_bolt_tension_utilization=round(bolt_tension_util, 3),
            standoff_strut_axial_load_kn=round(strut_axial_load_kn, 1),
            standoff_strut_buckling_capacity_kn=round(strut_buckling_cap_kn, 1),
            standoff_strut_buckling_utilization=round(strut_buckling_util, 3),
            monopile_hull_doubler_shear_stress_mpa=round(doubler_shear_stress, 2),
            allowable_doubler_shear_mpa=round(allowable_shear, 2),
            monopile_hull_shear_utilization=round(doubler_shear_util, 3),
            overall_utilization=round(overall_util, 3),
            status=status,
            governing_mode=gov_mode,
        )

    def generate_cad_elements(self) -> List[Dict[str, Any]]:
        """
        Generates 3D CAD solids representing the Monopile J-Tube Centralizer Guide Clamp.
        Produces >= 11 solid elements.
        """
        p = self.params
        elems: List[Dict[str, Any]] = []

        d_pipe = p.jtube_outer_dia_mm
        w_collar = p.clamp_collar_width_mm
        t_collar = p.clamp_collar_thk_mm
        t_el = p.elastomer_liner_thk_mm

        # 1. Upper Semicircular Clamp Body Half-Shell
        elems.append({
            "name": "Upper Semicircular Clamp Half-Shell",
            "type": "CYLINDRICAL_SHELL_HALF",
            "center": (0.0, 0.0, 0.0),
            "inner_dia_mm": d_pipe + 2.0 * t_el,
            "outer_dia_mm": d_pipe + 2.0 * t_el + 2.0 * t_collar,
            "width_mm": w_collar,
            "material": p.steel_grade,
            "color": "#0284c7"
        })

        # 2. Lower Semicircular Clamp Body Half-Shell
        elems.append({
            "name": "Lower Semicircular Clamp Half-Shell",
            "type": "CYLINDRICAL_SHELL_HALF",
            "center": (0.0, 0.0, 0.0),
            "inner_dia_mm": d_pipe + 2.0 * t_el,
            "outer_dia_mm": d_pipe + 2.0 * t_el + 2.0 * t_collar,
            "width_mm": w_collar,
            "rotation_deg": 180.0,
            "material": p.steel_grade,
            "color": "#0284c7"
        })

        # 3. Continuous Internal Chloroprene Elastomer Damping Liner
        elems.append({
            "name": "Chloroprene Elastomer Damping Liner Sleeve",
            "type": "CYLINDRICAL_LINER",
            "inner_dia_mm": d_pipe,
            "outer_dia_mm": d_pipe + 2.0 * t_el,
            "width_mm": w_collar,
            "material": "Chloroprene_Neoprene_60ShA",
            "color": "#1e293b"
        })

        # 4. Longitudinal Split Clamp Bolting Flange - Left
        elems.append({
            "name": "Longitudinal Split Bolting Flange (Left)",
            "type": "RECTANGULAR_BOLT_FLANGE",
            "center": (-(d_pipe / 2.0 + t_el + t_collar + 60.0), 0.0, 0.0),
            "dimensions_mm": (120.0, 80.0, w_collar),
            "color": "#38bdf8"
        })

        # 5. Longitudinal Split Clamp Bolting Flange - Right
        elems.append({
            "name": "Longitudinal Split Bolting Flange (Right)",
            "type": "RECTANGULAR_BOLT_FLANGE",
            "center": (d_pipe / 2.0 + t_el + t_collar + 60.0, 0.0, 0.0),
            "dimensions_mm": (120.0, 80.0, w_collar),
            "color": "#38bdf8"
        })

        # 6. High-Tensile Clamp Stud Bolt Array (M36 Grade 10.9)
        elems.append({
            "name": "High-Tensile Stud Bolt Array (M36 Gr 10.9)",
            "type": "STUD_BOLT_GROUP",
            "bolt_count": p.bolt_count,
            "bolt_dia_mm": p.bolt_dia_mm,
            "positions": [
                (-(d_pipe / 2.0 + 80.0), 0.0, -w_collar / 3.0),
                (-(d_pipe / 2.0 + 80.0), 0.0, 0.0),
                (-(d_pipe / 2.0 + 80.0), 0.0, w_collar / 3.0),
                (d_pipe / 2.0 + 80.0, 0.0, -w_collar / 3.0),
                (d_pipe / 2.0 + 80.0, 0.0, 0.0),
                (d_pipe / 2.0 + 80.0, 0.0, w_collar / 3.0)
            ],
            "color": "#f1f5f9"
        })

        # 7. Standoff Radial Box Strut Arm 1 (0 deg)
        elems.append({
            "name": "Radial Standoff Box Strut Arm 1 (0 deg)",
            "type": "RHS_STRUT_ARM",
            "start": (d_pipe / 2.0 + t_el + t_collar, 0.0, 0.0),
            "end": (d_pipe / 2.0 + t_el + t_collar + p.standoff_arm_length_mm, 0.0, 0.0),
            "profile": f"RHS_{p.standoff_rhs_width_mm}x{p.standoff_rhs_height_mm}x{p.standoff_rhs_thk_mm}",
            "color": "#0369a1"
        })

        # 8. Standoff Radial Box Strut Arm 2 (120 deg)
        ang2 = math.radians(120.0)
        r_start = d_pipe / 2.0 + t_el + t_collar
        r_end = r_start + p.standoff_arm_length_mm
        elems.append({
            "name": "Radial Standoff Box Strut Arm 2 (120 deg)",
            "type": "RHS_STRUT_ARM",
            "start": (r_start * math.cos(ang2), r_start * math.sin(ang2), 0.0),
            "end": (r_end * math.cos(ang2), r_end * math.sin(ang2), 0.0),
            "profile": f"RHS_{p.standoff_rhs_width_mm}x{p.standoff_rhs_height_mm}x{p.standoff_rhs_thk_mm}",
            "color": "#0369a1"
        })

        # 9. Standoff Radial Box Strut Arm 3 (240 deg)
        ang3 = math.radians(240.0)
        elems.append({
            "name": "Radial Standoff Box Strut Arm 3 (240 deg)",
            "type": "RHS_STRUT_ARM",
            "start": (r_start * math.cos(ang3), r_start * math.sin(ang3), 0.0),
            "end": (r_end * math.cos(ang3), r_end * math.sin(ang3), 0.0),
            "profile": f"RHS_{p.standoff_rhs_width_mm}x{p.standoff_rhs_height_mm}x{p.standoff_rhs_thk_mm}",
            "color": "#0369a1"
        })

        # 10. Monopile Curved Hull Backing Doubler Footing Plates
        elems.append({
            "name": "Monopile Curved Hull Backing Doubler Footplates",
            "type": "CURVED_BACKING_PLATE_ARRAY",
            "count": p.standoff_arm_count,
            "thickness_mm": p.monopile_backing_plate_thk_mm,
            "width_mm": p.monopile_backing_plate_w_mm,
            "height_mm": p.monopile_backing_plate_h_mm,
            "radius_mm": p.monopile_inner_dia_mm / 2.0,
            "color": "#475569"
        })

        # 11. Copper Electrical Bonding Grounding Jump Strap & Sacrificial Anodes
        elems.append({
            "name": "Copper Grounding Strap & Sacrificial Anodes Assembly",
            "type": "BONDING_AND_ANODES",
            "bonding_material": "Tinned_Copper_50kA",
            "anode_count": p.anode_count,
            "anode_mass_kg": p.anode_mass_kg,
            "color": "#f59e0b"
        })

        return elems
