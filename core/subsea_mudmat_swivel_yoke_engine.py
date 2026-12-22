"""
core/subsea_mudmat_swivel_yoke_engine.py

Subsea Mudmat Deployment Swivel Yoke & Articulated Bridle Hinge Engine
Compliant with DNV-ST-N001 (Marine Operations), ASME BTH-1 (Design of Below-the-Hook
Lifting Devices Category B, Service Class 2), API RP 2A-WSD, and ISO 19901-6.
Tekla Component 1048.
"""

from dataclasses import dataclass, field
from enum import Enum
import math
from typing import Dict, Any, List, Tuple


class YokeArticulationType(Enum):
    SINGLE_AXIS_HIGH_CAPACITY = "SINGLE_AXIS_HIGH_CAPACITY"
    DUAL_AXIS_GIMBAL_SWIVEL = "DUAL_AXIS_GIMBAL_SWIVEL"
    SPHERICAL_BALL_SOCKET = "SPHERICAL_BALL_SOCKET"


@dataclass
class SubseaMudmatSwivelYokeParameters:
    articulation_type: YokeArticulationType = YokeArticulationType.SINGLE_AXIS_HIGH_CAPACITY
    steel_grade: str = "S355ML"
    steel_yield_mpa: float = 355.0
    steel_uts_mpa: float = 490.0
    pin_steel_grade: str = "42CrMo4"
    pin_yield_mpa: float = 750.0
    yoke_width_mm: float = 700.0
    yoke_height_mm: float = 950.0
    flange_thk_mm: float = 60.0          # Dual vertical cheek plates
    web_thk_mm: float = 45.0             # Rear box spine
    pin_dia_mm: float = 150.0            # Main forged alloy hinge pin
    pin_hole_dia_mm: float = 154.0       # Line bored pinhole
    boss_outer_dia_mm: float = 270.0     # Pin boss bearing collar OD
    boss_length_mm: float = 240.0        # Pin boss bearing engagement length
    thrust_washer_thk_mm: float = 20.0   # Self-lubricating bronze thrust washer
    base_plate_length_mm: float = 1000.0 # Mudmat corner girder mounting pad length
    base_plate_width_mm: float = 800.0   # Mounting pad width
    base_plate_thk_mm: float = 80.0      # Base pad thickness
    sling_tension_kn: float = 1400.0     # Static sling load
    sling_angle_deg: float = 60.0        # Rigging bridle angle from horizontal
    dynamic_amp_factor: float = 1.30     # DNV subsea splash zone DAF
    consequence_factor: float = 1.30     # Lifting point consequence factor per DNV-ST-N001
    anode_count: int = 4
    anode_mass_kg: float = 40.0


@dataclass
class SubseaMudmatSwivelYokeReport:
    factored_design_load_kn: float
    pin_shear_stress_mpa: float
    allowable_pin_shear_mpa: float
    pin_shear_utilization: float
    pin_bending_stress_mpa: float
    allowable_pin_bending_mpa: float
    pin_bending_utilization: float
    boss_bearing_stress_mpa: float
    allowable_bearing_stress_mpa: float
    boss_bearing_utilization: float
    cheek_tension_stress_mpa: float
    allowable_cheek_tension_mpa: float
    cheek_tension_utilization: float
    cheek_tearout_stress_mpa: float
    allowable_cheek_tearout_mpa: float
    cheek_tearout_utilization: float
    base_bending_stress_mpa: float
    allowable_base_bending_mpa: float
    base_bending_utilization: float
    overall_utilization: float
    status: str
    governing_mode: str


class SubseaMudmatSwivelYokeEngine:
    """
    Parametric calculation and CAD generation engine for Subsea Mudmat Swivel Yoke (Tekla 1048).
    """

    def __init__(self, params: SubseaMudmatSwivelYokeParameters = None):
        self.params = params or SubseaMudmatSwivelYokeParameters()

    def calculate(self) -> SubseaMudmatSwivelYokeReport:
        p = self.params
        fy = p.steel_yield_mpa
        fu = p.steel_uts_mpa
        fy_pin = p.pin_yield_mpa

        # Design factored load under subsea splash zone & lift consequence
        f_design = p.sling_tension_kn * p.dynamic_amp_factor * p.consequence_factor
        f_design_n = f_design * 1000.0

        # 1. Pin Double Shear Stress (ASME BTH-1 Category B)
        area_pin = math.pi * (p.pin_dia_mm ** 2.0) / 4.0
        pin_shear_stress = f_design_n / (2.0 * area_pin)
        allowable_pin_shear = 0.40 * fy_pin
        pin_shear_util = pin_shear_stress / allowable_pin_shear

        # 2. Pin Bending Stress
        # Moment arm: distance between cheek centers and bridle center
        lever_arm = (p.boss_length_mm / 4.0) + (p.flange_thk_mm / 2.0)
        moment_pin = (f_design_n / 2.0) * lever_arm  # N*mm
        z_pin = math.pi * (p.pin_dia_mm ** 3.0) / 32.0
        pin_bending_stress = moment_pin / z_pin
        allowable_pin_bending = 0.66 * fy_pin
        pin_bending_util = pin_bending_stress / allowable_pin_bending

        # 3. Boss Bearing Stress
        bearing_area = p.pin_dia_mm * p.boss_length_mm
        boss_bearing_stress = f_design_n / bearing_area
        allowable_bearing = 0.90 * fy
        boss_bearing_util = boss_bearing_stress / allowable_bearing

        # 4. Cheek Plate Net Tension
        # Two cheeks resisting the total pull
        cheek_width = p.yoke_width_mm / 2.0
        net_width = max(cheek_width - p.pin_hole_dia_mm, 50.0)
        net_tension_area = 2.0 * net_width * p.flange_thk_mm
        cheek_tension_stress = f_design_n / net_tension_area
        allowable_tension = min(fy / 1.34, fu / 2.00)
        cheek_tension_util = cheek_tension_stress / allowable_tension

        # 5. Cheek Hole Tearout Shear
        edge_distance = (p.boss_outer_dia_mm - p.pin_hole_dia_mm) / 2.0 + 50.0
        tearout_area = 4.0 * edge_distance * p.flange_thk_mm
        cheek_tearout_stress = f_design_n / tearout_area
        allowable_tearout = 0.40 * fy
        cheek_tearout_util = cheek_tearout_stress / allowable_tearout

        # 6. Base Plate Bending
        # Cantilever overhang of base pad
        overhang = (p.base_plate_length_mm - p.yoke_width_mm) / 2.0
        base_moment = (f_design_n * math.sin(math.radians(p.sling_angle_deg)) / 2.0) * overhang
        z_base = (p.base_plate_width_mm * (p.base_plate_thk_mm ** 2.0)) / 6.0
        base_bending_stress = base_moment / z_base
        allowable_base_bending = 0.66 * fy
        base_bending_util = base_bending_stress / allowable_base_bending

        utils = {
            "Pin Shear": pin_shear_util,
            "Pin Bending": pin_bending_util,
            "Boss Bearing": boss_bearing_util,
            "Cheek Net Tension": cheek_tension_util,
            "Cheek Tearout": cheek_tearout_util,
            "Base Plate Bending": base_bending_util
        }

        overall_util = max(utils.values())
        governing = max(utils, key=utils.get)
        status = "PASS" if overall_util <= 1.0 else "FAIL"

        return SubseaMudmatSwivelYokeReport(
            factored_design_load_kn=round(f_design, 1),
            pin_shear_stress_mpa=round(pin_shear_stress, 2),
            allowable_pin_shear_mpa=round(allowable_pin_shear, 2),
            pin_shear_utilization=round(pin_shear_util, 3),
            pin_bending_stress_mpa=round(pin_bending_stress, 2),
            allowable_pin_bending_mpa=round(allowable_pin_bending, 2),
            pin_bending_utilization=round(pin_bending_util, 3),
            boss_bearing_stress_mpa=round(boss_bearing_stress, 2),
            allowable_bearing_stress_mpa=round(allowable_bearing, 2),
            boss_bearing_utilization=round(boss_bearing_util, 3),
            cheek_tension_stress_mpa=round(cheek_tension_stress, 2),
            allowable_cheek_tension_mpa=round(allowable_tension, 2),
            cheek_tension_utilization=round(cheek_tension_util, 3),
            cheek_tearout_stress_mpa=round(cheek_tearout_stress, 2),
            allowable_cheek_tearout_mpa=round(allowable_tearout, 2),
            cheek_tearout_utilization=round(cheek_tearout_util, 3),
            base_bending_stress_mpa=round(base_bending_stress, 2),
            allowable_base_bending_mpa=round(allowable_base_bending, 2),
            base_bending_utilization=round(base_bending_util, 3),
            overall_utilization=round(overall_util, 3),
            status=status,
            governing_mode=governing
        )

    def generate_3d_solids(self) -> List[Dict[str, Any]]:
        p = self.params
        solids = []

        w = p.yoke_width_mm
        h = p.yoke_height_mm
        tf = p.flange_thk_mm
        tw = p.web_thk_mm
        l_base = p.base_plate_length_mm
        w_base = p.base_plate_width_mm
        t_base = p.base_plate_thk_mm

        # 1. Base Mounting Pad Plate
        solids.append({
            "name": "Base Mounting Pad Plate",
            "type": "RECTANGULAR_PLATE",
            "center": (0.0, 0.0, t_base / 2.0),
            "dimensions_mm": (l_base, w_base, t_base),
            "color": "#1e293b"
        })

        # 2. Yoke Left Cheek Plate
        solids.append({
            "name": "Yoke Left Cheek Plate",
            "type": "VERTICAL_PLATE",
            "center": (-w / 2.0 + tf / 2.0, 0.0, t_base + h / 2.0),
            "dimensions_mm": (tf, w_base * 0.7, h),
            "color": "#334155"
        })

        # 3. Yoke Right Cheek Plate
        solids.append({
            "name": "Yoke Right Cheek Plate",
            "type": "VERTICAL_PLATE",
            "center": (w / 2.0 - tf / 2.0, 0.0, t_base + h / 2.0),
            "dimensions_mm": (tf, w_base * 0.7, h),
            "color": "#334155"
        })

        # 4. Yoke Back Spine Web Plate
        solids.append({
            "name": "Yoke Back Spine Web Plate",
            "type": "VERTICAL_SPINE",
            "center": (0.0, -w_base * 0.35 + tw / 2.0, t_base + h / 2.0),
            "dimensions_mm": (w - 2.0 * tf, tw, h),
            "color": "#475569"
        })

        # 5. Pin Boss Collar Left
        pin_z = t_base + h - p.boss_outer_dia_mm / 2.0 - 20.0
        solids.append({
            "name": "Pin Boss Collar Left",
            "type": "CYLINDRICAL_BOSS",
            "center": (-w / 2.0 + tf / 2.0, 0.0, pin_z),
            "outer_dia_mm": p.boss_outer_dia_mm,
            "inner_dia_mm": p.pin_hole_dia_mm,
            "length_mm": tf + 30.0,
            "color": "#0284c7"
        })

        # 6. Pin Boss Collar Right
        solids.append({
            "name": "Pin Boss Collar Right",
            "type": "CYLINDRICAL_BOSS",
            "center": (w / 2.0 - tf / 2.0, 0.0, pin_z),
            "outer_dia_mm": p.boss_outer_dia_mm,
            "inner_dia_mm": p.pin_hole_dia_mm,
            "length_mm": tf + 30.0,
            "color": "#0284c7"
        })

        # 7. Main Forged Alloy Hinge Pin
        solids.append({
            "name": "Main Forged Alloy Hinge Pin",
            "type": "SOLID_CYLINDER",
            "start": (-w / 2.0 - 40.0, 0.0, pin_z),
            "end": (w / 2.0 + 40.0, 0.0, pin_z),
            "diameter_mm": p.pin_dia_mm,
            "color": "#e2e8f0"
        })

        # 8. Bridle Swivel Head Shackle Bracket
        solids.append({
            "name": "Bridle Swivel Head Shackle Bracket",
            "type": "SWIVEL_EYE_BLOCK",
            "center": (0.0, 0.0, pin_z + 180.0),
            "dimensions_mm": (w * 0.45, 120.0, 320.0),
            "color": "#0369a1"
        })

        # 9. Bronze Thrust Washer Disc Left
        solids.append({
            "name": "Bronze Thrust Washer Disc Left",
            "type": "CIRCULAR_WASHER",
            "center": (-w * 0.225 - p.thrust_washer_thk_mm / 2.0, 0.0, pin_z),
            "outer_dia_mm": p.boss_outer_dia_mm * 0.85,
            "inner_dia_mm": p.pin_dia_mm + 2.0,
            "thickness_mm": p.thrust_washer_thk_mm,
            "color": "#d97706"
        })

        # 10. Bronze Thrust Washer Disc Right
        solids.append({
            "name": "Bronze Thrust Washer Disc Right",
            "type": "CIRCULAR_WASHER",
            "center": (w * 0.225 + p.thrust_washer_thk_mm / 2.0, 0.0, pin_z),
            "outer_dia_mm": p.boss_outer_dia_mm * 0.85,
            "inner_dia_mm": p.pin_dia_mm + 2.0,
            "thickness_mm": p.thrust_washer_thk_mm,
            "color": "#d97706"
        })

        # 11. Bolted Pin Keeper Retaining Plate
        solids.append({
            "name": "Bolted Pin Keeper Retaining Plate",
            "type": "END_CAP_RETAINER",
            "center": (w / 2.0 + 45.0, 0.0, pin_z),
            "diameter_mm": p.boss_outer_dia_mm * 0.8,
            "thickness_mm": 25.0,
            "color": "#64748b"
        })

        # 12. Sacrificial Zinc Anodes Array
        solids.append({
            "name": "Subsea Sacrificial Zinc Anodes Array",
            "type": "SACRIFICIAL_ANODES_ARRAY",
            "count": p.anode_count,
            "mass_each_kg": p.anode_mass_kg,
            "positions": [
                (-l_base * 0.38, w_base * 0.35, t_base + 35.0),
                (l_base * 0.38, w_base * 0.35, t_base + 35.0),
                (-l_base * 0.38, -w_base * 0.35, t_base + 35.0),
                (l_base * 0.38, -w_base * 0.35, t_base + 35.0)
            ],
            "color": "#94a3b8"
        })

        return solids

    generate_cad_elements = generate_3d_solids
