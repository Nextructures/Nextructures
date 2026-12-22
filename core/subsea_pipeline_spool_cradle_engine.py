"""
core/subsea_pipeline_spool_cradle_engine.py

Subsea Pipeline Tie-In Rigid Spool / Jumper Saddle Clamp & Alignment Cradle Engine
Compliant with API Spec 17D (Subsea Wellhead and Tree Equipment), ISO 13628-4,
ASME B31.8, and DNV-ST-F101 (Submarine Pipeline Systems).
Tekla Component 1041.
"""

from dataclasses import dataclass, field
from enum import Enum
import math
from typing import Dict, Any, List, Tuple


class SpoolCradleType(Enum):
    SLIDING_EXPANSION_CRADLE = "SLIDING_EXPANSION_CRADLE"
    FIXED_CLAMP_ANCHOR = "FIXED_CLAMP_ANCHOR"
    VERTICAL_JACKING_SUPPORT = "VERTICAL_JACKING_SUPPORT"


@dataclass
class SubseaPipelineSpoolCradleParameters:
    cradle_type: SpoolCradleType = SpoolCradleType.SLIDING_EXPANSION_CRADLE
    steel_grade: str = "S355ML"
    steel_yield_mpa: float = 355.0
    steel_uts_mpa: float = 490.0
    pipe_od_mm: float = 323.9                  # 12" NB flowline / jumper spool OD
    pipe_wall_thk_mm: float = 21.4             # Pipe wall thickness
    cradle_length_mm: float = 1400.0           # Saddle support length
    cradle_width_mm: float = 650.0             # Saddle arch width
    polyurethane_liner_thk_mm: float = 25.0    # Elastomeric PU cushion liner
    base_plate_length_mm: float = 1600.0       # Mudmat landing baseplate length
    base_plate_width_mm: float = 1200.0        # Mudmat landing baseplate width
    base_plate_thk_mm: float = 40.0            # Baseplate thickness
    jack_screw_dia_mm: float = 90.0            # Height-adjustment screw stanchion
    jack_screw_count: int = 4                  # 4-post leveling screws
    ptfe_slide_pad_thk_mm: float = 15.0        # Low-friction sliding PTFE pad
    pipe_submerged_weight_kn: float = 85.0     # Flooded submerged deadweight
    thermal_expansion_stroke_mm: float = 120.0 # Axial slide stroke (+/- 120 mm)
    lateral_hydrodynamic_drag_kn: float = 45.0 # Lateral current drag load
    vertical_lift_force_kn: float = 25.0       # Hydrodynamic upward wave lift
    soil_bearing_capacity_kpa: float = 120.0    # Allowable mudline bearing capacity
    guide_prong_height_mm: float = 450.0       # ROV lead-in guide prong horn height
    anode_count: int = 4                       # Sacrificial zinc anodes
    anode_mass_kg: float = 25.0


@dataclass
class SubseaPipelineSpoolCradleReport:
    pu_contact_stress_mpa: float
    allowable_pu_contact_mpa: float
    pu_contact_utilization: float
    jack_screw_axial_load_kn: float
    jack_screw_stress_mpa: float
    allowable_jack_screw_mpa: float
    jack_screw_utilization: float
    soil_bearing_pressure_kpa: float
    allowable_soil_bearing_kpa: float
    soil_bearing_utilization: float
    ptfe_friction_force_kn: float
    allowable_ptfe_shear_kn: float
    ptfe_sliding_utilization: float
    guide_prong_bending_stress_mpa: float
    allowable_guide_prong_mpa: float
    guide_prong_utilization: float
    clamp_bolt_tension_kn: float
    allowable_bolt_tension_kn: float
    clamp_bolt_utilization: float
    overall_utilization: float
    status: str
    governing_mode: str


class SubseaPipelineSpoolCradleEngine:
    """
    Parametric calculation and CAD generation engine for Subsea Pipeline Spool Cradle (Tekla 1041).
    """

    def __init__(self, params: SubseaPipelineSpoolCradleParameters = None):
        self.params = params or SubseaPipelineSpoolCradleParameters()

    def calculate(self) -> SubseaPipelineSpoolCradleReport:
        p = self.params
        fy = p.steel_yield_mpa
        mod_e = 205000.0  # MPa

        # 1. Polyurethane Cushion Bearing Contact Stress (DNV-ST-F101)
        # Projected contact area = pipe_od * cradle_length
        proj_area_mm2 = p.pipe_od_mm * p.cradle_length_mm
        sigma_pu_mpa = (p.pipe_submerged_weight_kn * 1000.0) / max(proj_area_mm2, 1.0)
        allow_pu_contact_mpa = 15.0  # High-density polyurethane allowable compressive stress
        pu_contact_util = sigma_pu_mpa / allow_pu_contact_mpa

        # 2. Jack Screw Stanchion Axial Compression & Buckling (AISC 360)
        # Total gravity load includes pipe deadweight + cradle self-weight (~15 kN)
        total_vert_load_kn = (p.pipe_submerged_weight_kn * 1.35) + 15.0
        p_screw_kn = total_vert_load_kn / max(p.jack_screw_count, 1)
        # Solid screw root core area
        screw_core_dia = p.jack_screw_dia_mm * 0.85
        area_screw_mm2 = (math.pi / 4.0) * (screw_core_dia ** 2.0)
        sigma_screw_mpa = (p_screw_kn * 1000.0) / area_screw_mm2
        # Jack screw unsupported length ~ 350 mm
        l_unsupported = 350.0
        r_gyr_screw = screw_core_dia / 4.0
        slenderness = l_unsupported / r_gyr_screw
        fe_screw = (math.pi ** 2.0 * mod_e) / (slenderness ** 2.0)
        crit_screw = fy * (0.658 ** (fy / fe_screw)) if fe_screw > 0.44 * fy else 0.877 * fe_screw
        allow_screw_mpa = crit_screw / 1.67
        screw_util = sigma_screw_mpa / max(allow_screw_mpa, 1.0)

        # 3. Seabed Mudline Soil Bearing Pressure
        base_area_m2 = (p.base_plate_length_mm * p.base_plate_width_mm) / 1e6  # ~1.92 m^2
        q_soil_kpa = total_vert_load_kn / base_area_m2
        soil_util = q_soil_kpa / max(p.soil_bearing_capacity_kpa, 1.0)

        # 4. Thermal Expansion PTFE Low-Friction Sliding Resistance
        # PTFE friction coefficient mu = 0.08
        mu_ptfe = 0.08
        f_friction_kn = mu_ptfe * p.pipe_submerged_weight_kn  # ~6.8 kN
        # Sliding guide keeper shear resistance (twin stop lugs 20 mm thk x 80 mm wide)
        a_keeper_shear = 2.0 * (20.0 * 80.0)
        allow_ptfe_shear_kn = (0.40 * fy * a_keeper_shear) / 1000.0  # ~454 kN
        ptfe_util = f_friction_kn / max(allow_ptfe_shear_kn, 1.0)

        # 5. ROV Lead-In Guide Prong Bending Under Hydrodynamic Drag
        # Drag transferred to side prongs: arm = guide_prong_height_mm
        m_prong_knm = (p.lateral_hydrodynamic_drag_kn * (p.guide_prong_height_mm / 1000.0)) / 2.0  # 2 prongs
        # Prong cross section: 25 mm thk x 120 mm wide tapered horn
        wel_prong = (25.0 * (120.0 ** 2.0)) / 6.0  # mm3
        sigma_prong_mpa = (m_prong_knm * 1e6) / wel_prong
        allow_prong_mpa = 0.66 * fy
        prong_util = sigma_prong_mpa / max(allow_prong_mpa, 1.0)

        # 6. Upper Clamp Strap Bolt Tension Under Hydrodynamic Wave Lift
        # Lift force resisted by 4 clamp studs (M36 Gr 10.9)
        t_per_bolt_kn = (p.vertical_lift_force_kn * 1.50) / 4.0  # ~9.4 kN
        # M36 tensile stress area ~ 817 mm2
        t_allow_bolt_kn = (0.70 * 1000.0 * 817.0) / 1000.0  # ~571 kN
        bolt_util = t_per_bolt_kn / max(t_allow_bolt_kn, 1.0)

        # Overall Status & Governing Mode
        checks = [
            ("Polyurethane Cushion Contact", pu_contact_util),
            ("Jack Screw Buckling", screw_util),
            ("Seabed Soil Bearing", soil_util),
            ("PTFE Sliding Guide Shear", ptfe_util),
            ("ROV Guide Prong Bending", prong_util),
            ("Clamp Bolt Tension", bolt_util),
        ]
        checks.sort(key=lambda c: c[1], reverse=True)
        gov_mode, max_util = checks[0]
        status = "PASS" if max_util <= 1.0 else "FAIL"

        return SubseaPipelineSpoolCradleReport(
            pu_contact_stress_mpa=round(sigma_pu_mpa, 3),
            allowable_pu_contact_mpa=round(allow_pu_contact_mpa, 1),
            pu_contact_utilization=round(pu_contact_util, 3),
            jack_screw_axial_load_kn=round(p_screw_kn, 1),
            jack_screw_stress_mpa=round(sigma_screw_mpa, 1),
            allowable_jack_screw_mpa=round(allow_screw_mpa, 1),
            jack_screw_utilization=round(screw_util, 3),
            soil_bearing_pressure_kpa=round(q_soil_kpa, 1),
            allowable_soil_bearing_kpa=round(p.soil_bearing_capacity_kpa, 1),
            soil_bearing_utilization=round(soil_util, 3),
            ptfe_friction_force_kn=round(f_friction_kn, 2),
            allowable_ptfe_shear_kn=round(allow_ptfe_shear_kn, 1),
            ptfe_sliding_utilization=round(ptfe_util, 3),
            guide_prong_bending_stress_mpa=round(sigma_prong_mpa, 1),
            allowable_guide_prong_mpa=round(allow_prong_mpa, 1),
            guide_prong_utilization=round(prong_util, 3),
            clamp_bolt_tension_kn=round(t_per_bolt_kn, 2),
            allowable_bolt_tension_kn=round(t_allow_bolt_kn, 1),
            clamp_bolt_utilization=round(bolt_util, 3),
            overall_utilization=round(max_util, 3),
            status=status,
            governing_mode=gov_mode,
        )

    def generate_3d_solids(self) -> List[Dict[str, Any]]:
        """
        Generate >= 12 parametric 3D CAD solid primitives representing the spool cradle assembly.
        """
        p = self.params
        solids = []

        # 1. Mudmat Landing Baseplate
        solids.append({
            "name": "mudmat_foundation_baseplate",
            "type": "box",
            "dimensions": [p.base_plate_length_mm, p.base_plate_width_mm, p.base_plate_thk_mm],
            "position": [0.0, 0.0, p.base_plate_thk_mm / 2.0],
            "material": p.steel_grade,
            "color": "#334155",
            "description": "Mudmat structural steel baseplate landing on seabed"
        })

        # 2. Mudmat Perimeter Penetration Skirt Blades
        skirt_depth = 250.0
        solids.append({
            "name": "mudmat_perimeter_skirt_longitudinal",
            "type": "box",
            "dimensions": [p.base_plate_length_mm, 20.0, skirt_depth],
            "position": [0.0, p.base_plate_width_mm / 2.0 - 10.0, -skirt_depth / 2.0],
            "material": p.steel_grade,
            "color": "#1e293b",
            "description": "Seabed penetration mudmat skirt blade"
        })

        # 3. Four Jack Screw Stanchion Guide Pedestals
        dx = p.base_plate_length_mm / 2.0 - 250.0
        dy = p.base_plate_width_mm / 2.0 - 200.0
        for i, (px, py) in enumerate([(-dx, -dy), (dx, -dy), (-dx, dy), (dx, dy)]):
            solids.append({
                "name": f"jack_pedestal_sleeve_{i+1}",
                "type": "cylinder",
                "radius": 80.0,
                "height": 280.0,
                "position": [px, py, p.base_plate_thk_mm + 140.0],
                "material": p.steel_grade,
                "color": "#475569",
                "description": f"Jack screw guide pedestal sleeve {i+1}"
            })
            solids.append({
                "name": f"jack_leveling_screw_{i+1}",
                "type": "cylinder",
                "radius": p.jack_screw_dia_mm / 2.0,
                "height": 380.0,
                "position": [px, py, p.base_plate_thk_mm + 260.0],
                "material": "42CrMo4",
                "color": "#F59E0B",
                "description": f"Heavy Acme thread leveling jack screw shaft {i+1}"
            })

        # 4. Transverse Slide Carriage Bed Plate with Low-Friction PTFE Lining
        solids.append({
            "name": "sliding_carriage_bedplate",
            "type": "box",
            "dimensions": [p.cradle_length_mm + 100.0, p.cradle_width_mm, 35.0],
            "position": [0.0, 0.0, 480.0],
            "material": p.steel_grade,
            "color": "#0284C7",
            "description": "Transverse sliding carriage bedplate"
        })
        solids.append({
            "name": "ptfe_low_friction_slide_pad",
            "type": "box",
            "dimensions": [p.cradle_length_mm, p.cradle_width_mm - 40.0, p.ptfe_slide_pad_thk_mm],
            "position": [0.0, 0.0, 505.0],
            "material": "PTFE Virgin",
            "color": "#E2E8F0",
            "description": "Low-friction PTFE sliding sheet accommodating thermal stroke"
        })

        # 5. Lower Curved Steel Saddle Cradle Arch
        solids.append({
            "name": "lower_saddle_steel_cradle_arch",
            "type": "cylinder",
            "radius": (p.pipe_od_mm / 2.0) + p.polyurethane_liner_thk_mm + 25.0,
            "height": p.cradle_length_mm,
            "position": [0.0, 0.0, 520.0 + (p.pipe_od_mm / 2.0)],
            "material": p.steel_grade,
            "color": "#334155",
            "description": "Curved semi-cylindrical lower saddle steel support arch"
        })

        # 6. Lower Polyurethane Protective Cushion Liner
        solids.append({
            "name": "lower_polyurethane_cushion_liner",
            "type": "cylinder",
            "radius": (p.pipe_od_mm / 2.0) + p.polyurethane_liner_thk_mm,
            "height": p.cradle_length_mm,
            "position": [0.0, 0.0, 520.0 + (p.pipe_od_mm / 2.0)],
            "material": "Polyurethane 95 Shore A",
            "color": "#EAB308",
            "description": "Molded elastomer cushion liner protecting flowline coating"
        })

        # 7. Upper Split Clamp Strap Arch & PU Liner
        solids.append({
            "name": "upper_clamp_strap_arch",
            "type": "cylinder",
            "radius": (p.pipe_od_mm / 2.0) + p.polyurethane_liner_thk_mm + 20.0,
            "height": 300.0,
            "position": [0.0, 0.0, 520.0 + (p.pipe_od_mm / 2.0) + 15.0],
            "material": p.steel_grade,
            "color": "#F97316",
            "description": "Upper split clamp retaining strap arch"
        })

        # 8. Dual ROV Lead-In Alignment Guide Prongs
        for i, py in enumerate([-p.cradle_width_mm / 2.0 - 40.0, p.cradle_width_mm / 2.0 + 40.0]):
            solids.append({
                "name": f"rov_guide_prong_horn_{i+1}",
                "type": "cone",
                "radius_bottom": 50.0,
                "radius_top": 15.0,
                "height": p.guide_prong_height_mm,
                "position": [0.0, py, 520.0 + p.guide_prong_height_mm / 2.0],
                "material": p.steel_grade,
                "color": "#FBBF24",
                "description": f"Flared ROV lead-in guide prong horn {i+1}"
            })

        # 9. Sacrificial Zinc Anodes
        for i, (px, py) in enumerate([(-dx + 120.0, 0.0), (dx - 120.0, 0.0), (0.0, -dy + 100.0), (0.0, dy - 100.0)]):
            solids.append({
                "name": f"zinc_anode_block_{i+1}",
                "type": "box",
                "dimensions": [250.0, 80.0, 80.0],
                "position": [px, py, p.base_plate_thk_mm + 40.0],
                "material": "Al-Zn-In Alloy",
                "color": "#94A3B8",
                "description": f"Cathodic protection sacrificial zinc anode {i+1}"
            })

        return solids

    generate_cad_elements = generate_3d_solids
