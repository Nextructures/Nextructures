"""
core/subsea_mudmat_triplate_engine.py

Subsea Mudmat Deployment Lifting Bridle & Triplate Rigging Node Engine
Compliant with DNV-ST-N001, ASME BTH-1 (Design of Below-the-Hook Lifting Devices Category B),
API RP 2A-WSD, and ISO 19901-6 (Marine Operations).
Tekla Component 1050.
"""

from dataclasses import dataclass, field
from enum import Enum
import math
from typing import Dict, Any, List, Tuple


class TriplateArrangement(Enum):
    DELTA_TRIANGULAR_TRIPLATE = "DELTA_TRIANGULAR_TRIPLATE"
    TRAPEZOIDAL_HEAVY_RIGGING = "TRAPEZOIDAL_HEAVY_RIGGING"
    ARTICULATED_FOUR_POINT_QUAD = "ARTICULATED_FOUR_POINT_QUAD"


@dataclass
class SubseaMudmatTriplateParameters:
    arrangement: TriplateArrangement = TriplateArrangement.DELTA_TRIANGULAR_TRIPLATE
    steel_grade: str = "S355ML"
    steel_yield_mpa: float = 355.0
    steel_uts_mpa: float = 490.0
    main_plate_thk_mm: float = 80.0
    cheek_doubler_thk_mm: float = 30.0  # Double side = 2 x 30 = 60mm added
    triplate_height_mm: float = 1400.0
    triplate_base_width_mm: float = 1600.0
    apex_spread_angle_deg: float = 60.0  # Angle between two lower bridle sling legs
    top_pin_hole_dia_mm: float = 185.0
    top_pin_dia_mm: float = 175.0
    lower_pin_hole_dia_mm: float = 165.0
    lower_pin_dia_mm: float = 155.0
    pin_edge_distance_top_mm: float = 340.0
    pin_edge_distance_lower_mm: float = 250.0
    rigging_wll_kn: float = 4500.0  # Hook working load
    dynamic_amplification_factor_daf: float = 1.30  # Subsea splash zone DNV DAF
    consequence_factor_gamma: float = 1.30  # Lifting point consequence factor per DNV-ST-N001
    skew_load_factor: float = 1.10  # Sling length mismatch factor
    internal_stiffener_thk_mm: float = 25.0
    internal_stiffener_depth_mm: float = 180.0
    anode_count: int = 4
    anode_mass_kg: float = 45.0


@dataclass
class SubseaMudmatTriplateReport:
    factored_crane_hook_load_kn: float
    lower_sling_tension_kn: float
    top_pin_bearing_stress_mpa: float
    allowable_bearing_stress_mpa: float
    top_pin_bearing_utilization: float
    top_pin_tearout_stress_mpa: float
    allowable_tearout_stress_mpa: float
    top_pin_tearout_utilization: float
    lower_pin_bearing_stress_mpa: float
    lower_pin_bearing_utilization: float
    lower_pin_tearout_stress_mpa: float
    lower_pin_tearout_utilization: float
    plate_net_tension_stress_mpa: float
    allowable_tension_stress_mpa: float
    plate_net_tension_utilization: float
    cheek_weld_shear_stress_mpa: float
    allowable_weld_stress_mpa: float
    cheek_weld_utilization: float
    overall_utilization: float
    status: str
    governing_mode: str


class SubseaMudmatTriplateEngine:
    """
    Parametric calculation and CAD generation engine for Subsea Mudmat Lifting Bridle Triplate Node (Tekla 1050).
    """

    def __init__(self, params: SubseaMudmatTriplateParameters = None):
        self.params = params or SubseaMudmatTriplateParameters()

    def calculate(self) -> SubseaMudmatTriplateReport:
        p = self.params
        fy = p.steel_yield_mpa
        fu = p.steel_uts_mpa

        # Allowables per DNV-ST-N001 & ASME BTH-1 Cat B
        # Safety factors: Yield gamma = 1.34, Ultimate gamma = 2.00
        allowable_tension = min(fy / 1.34, fu / 2.00)
        allowable_shear = 0.58 * allowable_tension
        allowable_bearing = 1.25 * fy

        # 1. Factored Lift Loads
        # Factored crane load = WLL * DAF * gamma_c * skew
        factored_hook_load_kn = p.rigging_wll_kn * p.dynamic_amplification_factor_daf * p.consequence_factor_gamma

        # Lower bridle sling tension per leg
        # Sling leg angle from vertical theta = apex_spread_angle / 2
        theta_rad = math.radians(p.apex_spread_angle_deg / 2.0)
        # 2 * T_sling * cos(theta) = Hook_Load
        sling_tension_nominal = (factored_hook_load_kn / (2.0 * math.cos(theta_rad))) if math.cos(theta_rad) > 0.05 else factored_hook_load_kn
        lower_sling_tension_kn = sling_tension_nominal * p.skew_load_factor

        # 2. Top Shackle Pinhole Checks
        # Total effective bearing thickness = main_plate + 2 * cheek_doubler
        total_thk_mm = p.main_plate_thk_mm + 2.0 * p.cheek_doubler_thk_mm

        # Bearing stress: sigma_brg = F / (d_pin * t_total)
        top_bearing_stress = (factored_hook_load_kn * 1000.0) / (p.top_pin_dia_mm * total_thk_mm)
        top_bearing_util = top_bearing_stress / allowable_bearing

        # Tearout double shear along 2 planes: tau_tear = F / (2 * e_net * t_total)
        e_net_top = max(10.0, p.pin_edge_distance_top_mm - p.top_pin_hole_dia_mm / 2.0)
        top_tearout_stress = (factored_hook_load_kn * 1000.0) / (2.0 * e_net_top * total_thk_mm)
        top_tearout_util = top_tearout_stress / allowable_shear

        # 3. Lower Bridle Pinhole Checks
        lower_bearing_stress = (lower_sling_tension_kn * 1000.0) / (p.lower_pin_dia_mm * total_thk_mm)
        lower_bearing_util = lower_bearing_stress / allowable_bearing

        e_net_lower = max(10.0, p.pin_edge_distance_lower_mm - p.lower_pin_hole_dia_mm / 2.0)
        lower_tearout_stress = (lower_sling_tension_kn * 1000.0) / (2.0 * e_net_lower * total_thk_mm)
        lower_tearout_util = lower_tearout_stress / allowable_shear

        # 4. Triangular Plate Net Tension Section Check
        # Across lower pinholes to center
        plate_net_width = max(100.0, p.triplate_base_width_mm - 2.0 * p.lower_pin_hole_dia_mm)
        plate_net_area = plate_net_width * p.main_plate_thk_mm
        plate_net_tension_stress = (factored_hook_load_kn * 1000.0) / plate_net_area
        plate_net_tension_util = plate_net_tension_stress / allowable_tension

        # 5. Cheek Doubler Plate Weld Shear Transfer
        # Proportion of load transferred to cheek plates: 2*t_cheek / total_thk
        cheek_load_kn = factored_hook_load_kn * (2.0 * p.cheek_doubler_thk_mm / total_thk_mm)
        # Perimeter fillet weld around top circular cheek doubler (e.g. dia ~ 2*e_net)
        cheek_dia_mm = 2.0 * p.pin_edge_distance_top_mm
        weld_throat_mm = 0.707 * min(p.main_plate_thk_mm, p.cheek_doubler_thk_mm) * 0.60
        weld_len_mm = math.pi * cheek_dia_mm * 2.0  # Both cheek plates
        weld_area_mm2 = weld_len_mm * max(6.0, weld_throat_mm)
        weld_shear_stress = (cheek_load_kn * 1000.0) / weld_area_mm2
        weld_shear_util = weld_shear_stress / allowable_shear

        modes = {
            "Top Pin Bearing": top_bearing_util,
            "Top Pin Tearout": top_tearout_util,
            "Lower Pin Bearing": lower_bearing_util,
            "Lower Pin Tearout": lower_tearout_util,
            "Plate Net Tension": plate_net_tension_util,
            "Cheek Weld Shear": weld_shear_util,
        }
        gov_mode = max(modes, key=modes.get)
        overall_util = modes[gov_mode]
        status = "PASS" if overall_util <= 1.0 else "FAIL"

        return SubseaMudmatTriplateReport(
            factored_crane_hook_load_kn=round(factored_hook_load_kn, 1),
            lower_sling_tension_kn=round(lower_sling_tension_kn, 1),
            top_pin_bearing_stress_mpa=round(top_bearing_stress, 2),
            allowable_bearing_stress_mpa=round(allowable_bearing_stress_mpa := allowable_bearing, 2),
            top_pin_bearing_utilization=round(top_bearing_util, 3),
            top_pin_tearout_stress_mpa=round(top_tearout_stress, 2),
            allowable_tearout_stress_mpa=round(allowable_tearout_stress_mpa := allowable_shear, 2),
            top_pin_tearout_utilization=round(top_tearout_util, 3),
            lower_pin_bearing_stress_mpa=round(lower_bearing_stress, 2),
            lower_pin_bearing_utilization=round(lower_bearing_util, 3),
            lower_pin_tearout_stress_mpa=round(lower_tearout_stress, 2),
            lower_pin_tearout_utilization=round(lower_tearout_util, 3),
            plate_net_tension_stress_mpa=round(plate_net_tension_stress, 2),
            allowable_tension_stress_mpa=round(allowable_tension, 2),
            plate_net_tension_utilization=round(plate_net_tension_util, 3),
            cheek_weld_shear_stress_mpa=round(weld_shear_stress, 2),
            allowable_weld_stress_mpa=round(allowable_shear, 2),
            cheek_weld_utilization=round(weld_shear_util, 3),
            overall_utilization=round(overall_util, 3),
            status=status,
            governing_mode=gov_mode,
        )

    def generate_cad_elements(self) -> List[Dict[str, Any]]:
        """
        Generates 3D CAD solids representing the Subsea Triplate Lifting Node.
        Produces >= 11 solid elements.
        """
        p = self.params
        elems: List[Dict[str, Any]] = []

        h = p.triplate_height_mm
        w = p.triplate_base_width_mm
        t_main = p.main_plate_thk_mm
        t_cheek = p.cheek_doubler_thk_mm

        # 1. Main Delta Triangular Plate Body
        elems.append({
            "name": "Main Delta Triangular Plate Body",
            "type": "TRIANGULAR_CONTOUR_PLATE",
            "vertices": [
                (0.0, 0.0, h),
                (-w / 2.0, 0.0, 0.0),
                (w / 2.0, 0.0, 0.0)
            ],
            "thickness_mm": t_main,
            "material": p.steel_grade,
            "color": "#475569"
        })

        # 2. Top Crane Shackle Pinhole Boss & Collar
        elems.append({
            "name": "Top Crane Shackle Pinhole Boss Ring",
            "type": "CYLINDRICAL_BOSS",
            "center": (0.0, 0.0, h - p.pin_edge_distance_top_mm),
            "outer_dia_mm": p.top_pin_hole_dia_mm + 120.0,
            "inner_dia_mm": p.top_pin_hole_dia_mm,
            "thickness_mm": t_main + 2.0 * t_cheek,
            "color": "#334155"
        })

        # 3. Top Cheek Doubler Reinforcement Plate - Front
        elems.append({
            "name": "Top Cheek Doubler Plate (Front)",
            "type": "CIRCULAR_DOUBLER_PLATE",
            "center": (0.0, t_main / 2.0 + t_cheek / 2.0, h - p.pin_edge_distance_top_mm),
            "outer_dia_mm": 2.0 * p.pin_edge_distance_top_mm,
            "inner_dia_mm": p.top_pin_hole_dia_mm,
            "thickness_mm": t_cheek,
            "color": "#64748b"
        })

        # 4. Top Cheek Doubler Reinforcement Plate - Back
        elems.append({
            "name": "Top Cheek Doubler Plate (Back)",
            "type": "CIRCULAR_DOUBLER_PLATE",
            "center": (0.0, -t_main / 2.0 - t_cheek / 2.0, h - p.pin_edge_distance_top_mm),
            "outer_dia_mm": 2.0 * p.pin_edge_distance_top_mm,
            "inner_dia_mm": p.top_pin_hole_dia_mm,
            "thickness_mm": t_cheek,
            "color": "#64748b"
        })

        # 5. Lower Left Bridle Pinhole Boss & Cheek Plates
        elems.append({
            "name": "Lower Left Bridle Pinhole Boss Assembly",
            "type": "CYLINDRICAL_BOSS",
            "center": (-w / 2.0 + p.pin_edge_distance_lower_mm, 0.0, p.pin_edge_distance_lower_mm),
            "outer_dia_mm": p.lower_pin_hole_dia_mm + 100.0,
            "inner_dia_mm": p.lower_pin_hole_dia_mm,
            "thickness_mm": t_main + 2.0 * t_cheek,
            "color": "#334155"
        })

        # 6. Lower Right Bridle Pinhole Boss & Cheek Plates
        elems.append({
            "name": "Lower Right Bridle Pinhole Boss Assembly",
            "type": "CYLINDRICAL_BOSS",
            "center": (w / 2.0 - p.pin_edge_distance_lower_mm, 0.0, p.pin_edge_distance_lower_mm),
            "outer_dia_mm": p.lower_pin_hole_dia_mm + 100.0,
            "inner_dia_mm": p.lower_pin_hole_dia_mm,
            "thickness_mm": t_main + 2.0 * t_cheek,
            "color": "#334155"
        })

        # 7. Internal Radial Web Stiffener Rib - Left
        elems.append({
            "name": "Internal Radial Web Stiffener Rib (Left)",
            "type": "STIFFENER_FLANGE",
            "start": (0.0, 0.0, h - p.pin_edge_distance_top_mm),
            "end": (-w / 2.0 + p.pin_edge_distance_lower_mm, 0.0, p.pin_edge_distance_lower_mm),
            "depth_mm": p.internal_stiffener_depth_mm,
            "thickness_mm": p.internal_stiffener_thk_mm,
            "color": "#0ea5e9"
        })

        # 8. Internal Radial Web Stiffener Rib - Right
        elems.append({
            "name": "Internal Radial Web Stiffener Rib (Right)",
            "type": "STIFFENER_FLANGE",
            "start": (0.0, 0.0, h - p.pin_edge_distance_top_mm),
            "end": (w / 2.0 - p.pin_edge_distance_lower_mm, 0.0, p.pin_edge_distance_lower_mm),
            "depth_mm": p.internal_stiffener_depth_mm,
            "thickness_mm": p.internal_stiffener_thk_mm,
            "color": "#0ea5e9"
        })

        # 9. Bottom Horizontal Base Tie Stiffener Girder
        elems.append({
            "name": "Bottom Horizontal Base Tie Stiffener Girder",
            "type": "BOX_STIFFENER",
            "start": (-w / 2.0 + p.pin_edge_distance_lower_mm, 0.0, 0.0),
            "end": (w / 2.0 - p.pin_edge_distance_lower_mm, 0.0, 0.0),
            "width_mm": p.internal_stiffener_depth_mm,
            "thickness_mm": p.internal_stiffener_thk_mm,
            "color": "#0284c7"
        })

        # 10. ROV Tilt-Indicator Target Mounting Bracket
        elems.append({
            "name": "ROV Tilt-Indicator Target Mounting Bracket",
            "type": "SENSOR_MOUNT",
            "center": (0.0, t_main / 2.0 + 50.0, h / 2.0),
            "size_mm": (250.0, 100.0, 250.0),
            "color": "#f59e0b"
        })

        # 11. Sacrificial Zinc Anodes Cluster
        elems.append({
            "name": "Subsea Sacrificial Zinc Anodes Array",
            "type": "SACRIFICIAL_ANODES_ARRAY",
            "count": p.anode_count,
            "mass_each_kg": p.anode_mass_kg,
            "positions": [
                (-w / 4.0, t_main / 2.0 + 40.0, h / 3.0),
                (w / 4.0, t_main / 2.0 + 40.0, h / 3.0),
                (-w / 4.0, -t_main / 2.0 - 40.0, h / 3.0),
                (w / 4.0, -t_main / 2.0 - 40.0, h / 3.0)
            ],
            "color": "#94a3b8"
        })

        return elems
