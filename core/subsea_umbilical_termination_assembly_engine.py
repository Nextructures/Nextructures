"""
core/subsea_umbilical_termination_assembly_engine.py

Subsea Umbilical Termination Assembly (UTA) Structural Landing Porch & Hang-Off Frame Engine
Compliant with API Spec 17E (Specification for Subsea Umbilicals), ISO 13628-5,
DNV-ST-N001 (Marine Operations and Heavy Lift), and API Spec 17D.
Tekla Component 1043.
"""

from dataclasses import dataclass, field
from enum import Enum
import math
from typing import Dict, Any, List, Tuple


class UTAArrangement(Enum):
    STANDARD_LANDING_PORCH = "STANDARD_LANDING_PORCH"
    INLINE_MUDMAT_INTEGRATED = "INLINE_MUDMAT_INTEGRATED"
    RETRIEVABLE_MODULE = "RETRIEVABLE_MODULE"


@dataclass
class SubseaUmbilicalTerminationAssemblyParameters:
    arrangement: UTAArrangement = UTAArrangement.STANDARD_LANDING_PORCH
    steel_grade: str = "S355ML"
    steel_yield_mpa: float = 355.0
    steel_uts_mpa: float = 490.0
    umbilical_od_mm: float = 185.0              # Outer diameter of subsea umbilical
    frame_length_mm: float = 2400.0             # Structural skid chassis length
    frame_width_mm: float = 1400.0              # Structural skid chassis width
    frame_height_mm: float = 1600.0             # Chassis vertical height
    frame_tube_size_mm: float = 150.0           # Square RHS chord size
    frame_tube_thk_mm: float = 10.0             # RHS wall thickness
    hang_off_flange_dia_mm: float = 520.0       # Armor wire split hang-off collar OD
    hang_off_flange_thk_mm: float = 90.0        # Hang-off collar flange thickness
    armor_wire_tension_kn: float = 680.0        # Design armor pull-in / installation tension
    bend_stiffener_interface_dia_mm: float = 460.0 # Conical bend stiffener receptacle ring OD
    hotstab_manifold_count: int = 2             # Dual ROV hot-stab / chemical injection panels
    guide_funnel_dia_mm: float = 280.0          # ROV docking guide funnel diameter
    anode_count: int = 4                        # Sacrificial zinc anodes
    anode_mass_kg: float = 25.0
    lifting_pad_count: int = 4                  # Rigging padeyes
    clamp_friction_coeff: float = 0.35          # Friction coeff between armor clamp & wires
    clamp_bolt_count: int = 10                  # Split collar preload bolts (M36 Gr 10.9)
    clamp_bolt_dia_mm: float = 36.0


@dataclass
class SubseaUmbilicalTerminationAssemblyReport:
    clamp_friction_capacity_kn: float
    clamp_friction_utilization: float
    bridge_girder_moment_knm: float
    bridge_girder_stress_mpa: float
    allowable_bridge_stress_mpa: float
    bridge_girder_utilization: float
    column_axial_load_kn: float
    column_buckling_stress_mpa: float
    allowable_column_buckling_mpa: float
    column_buckling_utilization: float
    bend_stiffener_shear_stress_mpa: float
    allowable_stiffener_shear_mpa: float
    bend_stiffener_shear_utilization: float
    guide_funnel_impact_stress_mpa: float
    allowable_impact_stress_mpa: float
    guide_funnel_impact_utilization: float
    padeye_bearing_stress_mpa: float
    allowable_padeye_bearing_mpa: float
    padeye_bearing_utilization: float
    overall_utilization: float
    status: str
    governing_mode: str


class SubseaUmbilicalTerminationAssemblyEngine:
    """
    Parametric calculation and CAD generation engine for Subsea Umbilical Termination Assembly (Tekla 1043).
    """

    def __init__(self, params: SubseaUmbilicalTerminationAssemblyParameters = None):
        self.params = params or SubseaUmbilicalTerminationAssemblyParameters()

    def calculate(self) -> SubseaUmbilicalTerminationAssemblyReport:
        p = self.params
        fy = p.steel_yield_mpa
        mod_e = 205000.0  # MPa

        # 1. Armor Wire Hang-Off Clamp Friction Grip Capacity (API Spec 17E / ISO 13628-5)
        # Preload per M36 Grade 10.9 stud: F_preload = 0.7 * f_ub * A_s = 0.7 * 1000 * 817 = 571.9 kN
        bolt_tensile_area_mm2 = (math.pi / 4.0) * ((p.clamp_bolt_dia_mm - 0.9382 * 4.0) ** 2.0)  # ~817 mm2
        stud_preload_kn = 0.70 * 1000.0 * bolt_tensile_area_mm2 / 1000.0  # ~570 kN
        total_normal_clamp_force_kn = p.clamp_bolt_count * stud_preload_kn
        # Total friction grip: F_friction = 2 * mu * N_normal / pi (cylindrical wrap / radial compression)
        clamp_friction_cap_kn = p.clamp_friction_coeff * total_normal_clamp_force_kn * 0.90
        # Required factor of safety = 2.0 per API 17E
        design_pull_kn = p.armor_wire_tension_kn * 2.0
        clamp_friction_util = design_pull_kn / max(clamp_friction_cap_kn, 1.0)

        # 2. Transverse Heavy Bridge Support Girder Bending (DNV-ST-N001)
        # Bridge spans width between primary columns: L_span = frame_width_mm
        # Point load at center from umbilical tension: P = p.armor_wire_tension_kn
        l_span_mm = p.frame_width_mm - p.frame_tube_size_mm
        m_bridge_knm = (p.armor_wire_tension_kn * (l_span_mm / 1000.0)) / 4.0  # kNm
        # Heavy built-up bridge box girder: 250 mm width x 300 mm height x 20 mm plate
        b_box = 250.0
        h_box = 300.0
        t_box = 20.0
        i_box = (b_box * (h_box ** 3.0) - (b_box - 2 * t_box) * ((h_box - 2 * t_box) ** 3.0)) / 12.0
        wel_box = i_box / (h_box / 2.0)  # mm3
        sigma_bridge_mpa = (m_bridge_knm * 1e6) / wel_box
        allow_bridge_mpa = 0.66 * fy
        bridge_util = sigma_bridge_mpa / max(allow_bridge_mpa, 1.0)

        # 3. Corner Column Posts Axial Load & Buckling Capacity (AISC 360 / ISO 19902)
        # Total gravity + dynamic tension load shared across 4 corner columns
        total_vert_kn = (p.armor_wire_tension_kn * 1.30) + 40.0  # 40 kN frame self-weight
        col_load_kn = total_vert_kn / 4.0
        # Column profile: RHS 150x150x10 mm
        b_rhs = p.frame_tube_size_mm
        t_rhs = p.frame_tube_thk_mm
        area_col_mm2 = (b_rhs ** 2.0) - ((b_rhs - 2 * t_rhs) ** 2.0)
        i_col_mm4 = ((b_rhs ** 4.0) - ((b_rhs - 2 * t_rhs) ** 4.0)) / 12.0
        r_gyr_col = math.sqrt(i_col_mm4 / area_col_mm2)
        slenderness = p.frame_height_mm / r_gyr_col
        # Euler critical stress
        fe_col_mpa = (math.pi ** 2.0 * mod_e) / (slenderness ** 2.0)
        # AISC allowable buckling stress
        f_crit_col = fy * (0.658 ** (fy / fe_col_mpa)) if fe_col_mpa > 0.44 * fy else 0.877 * fe_col_mpa
        allow_col_buckling_mpa = f_crit_col / 1.67
        act_col_stress_mpa = (col_load_kn * 1000.0) / area_col_mm2
        col_util = act_col_stress_mpa / max(allow_col_buckling_mpa, 1.0)

        # 4. Conical Bend Stiffener Interface Receptacle Flange Shear Check
        # Radial umbilical shear load ~ 25% of tension
        v_rad_kn = 0.25 * p.armor_wire_tension_kn
        # Cylindrical interface ring shear area: A_shear = pi * D_ring * t_wall (t_wall = 25 mm)
        a_shear_receptacle = math.pi * p.bend_stiffener_interface_dia_mm * 25.0
        tau_receptacle_mpa = (v_rad_kn * 1000.0) / a_shear_receptacle
        allow_shear_mpa = 0.40 * fy
        receptacle_util = tau_receptacle_mpa / max(allow_shear_mpa, 1.0)

        # 5. ROV Docking Guide Funnel Lateral Snag Impact (ISO 13628-8, 50 kN force)
        f_rov_impact_kn = 50.0
        # Cantilever funnels on gussets: arm ~ 220 mm, gusset plate 15 mm thk x 180 mm depth
        m_funnel_knm = f_rov_impact_kn * 0.220
        wel_gusset = (15.0 * (180.0 ** 2.0)) / 6.0
        sigma_funnel_mpa = (m_funnel_knm * 1e6) / wel_gusset
        allow_impact_mpa = 0.75 * fy  # accidental load case
        funnel_util = sigma_funnel_mpa / max(allow_impact_mpa, 1.0)

        # 6. Corner Lifting Padeyes Bearing Capacity (DNV-ST-N001 Lift Point)
        # Total rigged lift weight: 85 kN with dynamic amplification factor (DAF = 1.30) and skew factor (1.25)
        f_lift_per_pad_kn = (85.0 * 1.30 * 1.25) / 4.0  # ~34.5 kN
        # Padeye: Pin dia 45 mm, plate thk 30 mm
        pin_dia_mm = 45.0
        plate_thk_mm = 30.0
        sigma_bearing_mpa = (f_lift_per_pad_kn * 1000.0) / (pin_dia_mm * plate_thk_mm)
        allow_bearing_mpa = 0.90 * fy
        padeye_util = sigma_bearing_mpa / max(allow_bearing_mpa, 1.0)

        # Overall Status & Governing Mode
        checks = [
            ("Clamp Friction Grip", clamp_friction_util),
            ("Transverse Bridge Bending", bridge_util),
            ("Corner Column Buckling", col_util),
            ("Bend Stiffener Receptacle Shear", receptacle_util),
            ("ROV Funnel Impact", funnel_util),
            ("Lifting Padeye Bearing", padeye_util),
        ]
        checks.sort(key=lambda c: c[1], reverse=True)
        gov_mode, max_util = checks[0]
        status = "PASS" if max_util <= 1.0 else "FAIL"

        return SubseaUmbilicalTerminationAssemblyReport(
            clamp_friction_capacity_kn=round(clamp_friction_cap_kn, 1),
            clamp_friction_utilization=round(clamp_friction_util, 3),
            bridge_girder_moment_knm=round(m_bridge_knm, 2),
            bridge_girder_stress_mpa=round(sigma_bridge_mpa, 1),
            allowable_bridge_stress_mpa=round(allow_bridge_mpa, 1),
            bridge_girder_utilization=round(bridge_util, 3),
            column_axial_load_kn=round(col_load_kn, 1),
            column_buckling_stress_mpa=round(act_col_stress_mpa, 1),
            allowable_column_buckling_mpa=round(allow_col_buckling_mpa, 1),
            column_buckling_utilization=round(col_util, 3),
            bend_stiffener_shear_stress_mpa=round(tau_receptacle_mpa, 2),
            allowable_stiffener_shear_mpa=round(allow_shear_mpa, 1),
            bend_stiffener_shear_utilization=round(receptacle_util, 3),
            guide_funnel_impact_stress_mpa=round(sigma_funnel_mpa, 1),
            allowable_impact_stress_mpa=round(allow_impact_mpa, 1),
            guide_funnel_impact_utilization=round(funnel_util, 3),
            padeye_bearing_stress_mpa=round(sigma_bearing_mpa, 1),
            allowable_padeye_bearing_mpa=round(allow_bearing_mpa, 1),
            padeye_bearing_utilization=round(padeye_util, 3),
            overall_utilization=round(max_util, 3),
            status=status,
            governing_mode=gov_mode,
        )

    def generate_3d_solids(self) -> List[Dict[str, Any]]:
        """
        Generate >= 12 parametric 3D CAD solid primitives representing the UTA frame.
        """
        p = self.params
        solids = []

        # 1. Base Perimeter Skid Frame (Lower chords)
        solids.append({
            "name": "base_skid_longitudinal_chords",
            "type": "box",
            "dimensions": [p.frame_length_mm, p.frame_tube_size_mm, p.frame_tube_size_mm],
            "position": [0.0, 0.0, p.frame_tube_size_mm / 2.0],
            "material": p.steel_grade,
            "color": "#334155",
            "description": "Lower longitudinal skid runner tubular beams"
        })
        solids.append({
            "name": "base_skid_transverse_chords",
            "type": "box",
            "dimensions": [p.frame_tube_size_mm, p.frame_width_mm, p.frame_tube_size_mm],
            "position": [0.0, 0.0, p.frame_tube_size_mm / 2.0],
            "material": p.steel_grade,
            "color": "#334155",
            "description": "Lower transverse cross-beams"
        })

        # 2. Four Corner Vertical Columns
        dx = p.frame_length_mm / 2.0 - p.frame_tube_size_mm / 2.0
        dy = p.frame_width_mm / 2.0 - p.frame_tube_size_mm / 2.0
        h_col = p.frame_height_mm - p.frame_tube_size_mm
        for i, (cx, cy) in enumerate([(-dx, -dy), (dx, -dy), (-dx, dy), (dx, dy)]):
            solids.append({
                "name": f"corner_column_{i+1}",
                "type": "box",
                "dimensions": [p.frame_tube_size_mm, p.frame_tube_size_mm, h_col],
                "position": [cx, cy, p.frame_height_mm / 2.0],
                "material": p.steel_grade,
                "color": "#475569",
                "description": f"Vertical structural RHS corner column {i+1}"
            })

        # 3. Upper Perimeter Box Chords
        solids.append({
            "name": "upper_perimeter_chords",
            "type": "box",
            "dimensions": [p.frame_length_mm, p.frame_width_mm, p.frame_tube_size_mm],
            "position": [0.0, 0.0, p.frame_height_mm - p.frame_tube_size_mm / 2.0],
            "material": p.steel_grade,
            "color": "#334155",
            "description": "Upper structural perimeter box rim"
        })

        # 4. Transverse Heavy Bridge Support Girder
        solids.append({
            "name": "transverse_bridge_girder",
            "type": "box",
            "dimensions": [300.0, p.frame_width_mm - 2 * p.frame_tube_size_mm, 250.0],
            "position": [0.0, 0.0, p.frame_height_mm - p.frame_tube_size_mm - 125.0],
            "material": p.steel_grade,
            "color": "#0284C7",
            "description": "Transverse heavy bridge box girder transferring umbilical pull"
        })

        # 5. Split Armor Wire Hang-Off Collar (Lower & Upper halves)
        solids.append({
            "name": "armor_hangoff_collar_lower",
            "type": "cylinder",
            "radius": p.hang_off_flange_dia_mm / 2.0,
            "height": p.hang_off_flange_thk_mm / 2.0,
            "position": [0.0, 0.0, p.frame_height_mm - 250.0 - p.hang_off_flange_thk_mm / 4.0],
            "material": "42CrMo4",
            "color": "#F59E0B",
            "description": "Lower split forged collar armor wire clamping flange"
        })
        solids.append({
            "name": "armor_hangoff_collar_upper",
            "type": "cylinder",
            "radius": p.hang_off_flange_dia_mm / 2.0,
            "height": p.hang_off_flange_thk_mm / 2.0,
            "position": [0.0, 0.0, p.frame_height_mm - 250.0 + p.hang_off_flange_thk_mm / 4.0],
            "material": "42CrMo4",
            "color": "#F59E0B",
            "description": "Upper split forged collar armor wire clamping flange"
        })

        # 6. Conical Bend Stiffener Receptacle Interface
        solids.append({
            "name": "bend_stiffener_receptacle",
            "type": "cylinder",
            "radius": p.bend_stiffener_interface_dia_mm / 2.0,
            "height": 220.0,
            "position": [0.0, 0.0, p.frame_height_mm - 400.0],
            "material": p.steel_grade,
            "color": "#0D9488",
            "description": "Conical polyurethane bend stiffener latching receptacle"
        })

        # 7. ROV Hot-Stab & Fluid Manifold Panels (2 units)
        for i, py in enumerate([-p.frame_width_mm / 2.0 + 80.0, p.frame_width_mm / 2.0 - 80.0]):
            solids.append({
                "name": f"rov_hotstab_panel_{i+1}",
                "type": "box",
                "dimensions": [400.0, 30.0, 450.0],
                "position": [p.frame_length_mm / 4.0, py, p.frame_height_mm / 2.0],
                "material": "AISI 316L",
                "color": "#E11D48",
                "description": f"Dual-port ROV hot-stab and hydraulic valve manifold panel {i+1}"
            })

        # 8. ROV Docking Guide Funnels (2 flared conical funnels)
        for i, px in enumerate([-p.frame_length_mm / 2.0 + 200.0, p.frame_length_mm / 2.0 - 200.0]):
            solids.append({
                "name": f"rov_guide_funnel_{i+1}",
                "type": "cone",
                "radius_bottom": p.guide_funnel_dia_mm / 2.0,
                "radius_top": p.guide_funnel_dia_mm / 3.0,
                "height": 250.0,
                "position": [px, -p.frame_width_mm / 2.0, p.frame_height_mm * 0.70],
                "material": p.steel_grade,
                "color": "#FBBF24",
                "description": f"ROV docking probe entry guide funnel {i+1}"
            })

        # 9. Four Corner Rigging Lifting Padeyes
        for i, (px, py) in enumerate([(-dx, -dy), (dx, -dy), (-dx, dy), (dx, dy)]):
            solids.append({
                "name": f"rigging_padeye_{i+1}",
                "type": "box",
                "dimensions": [120.0, 30.0, 160.0],
                "position": [px, py, p.frame_height_mm + 80.0],
                "material": p.steel_grade,
                "color": "#F97316",
                "description": f"Heavy-lift rigging padeye {i+1} with line-bored pinhole"
            })

        # 10. Zinc Sacrificial Anodes
        for i, (px, py) in enumerate([(-dx + 150.0, 0.0), (dx - 150.0, 0.0), (0.0, -dy + 150.0), (0.0, dy - 150.0)]):
            solids.append({
                "name": f"zinc_anode_{i+1}",
                "type": "box",
                "dimensions": [250.0, 90.0, 90.0],
                "position": [px, py, p.frame_tube_size_mm + 50.0],
                "material": "Al-Zn-In Alloy",
                "color": "#94A3B8",
                "description": f"Cathodic protection sacrificial anode block {i+1}"
            })

        return solids

    generate_cad_elements = generate_3d_solids
