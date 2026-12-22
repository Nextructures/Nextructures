"""
core/subsea_mudmat_retractable_skirt_engine.py

Subsea Mudmat Retractable Mud Skirt & Geotechnical Suction Relief Port Engine.
Compliant with ISO 19901-4 (Subsea Geotechnical and Foundation Design),
DNV-RP-C212 (Foundation Design for Offshore Structures), and API RP 2GEO.
Tekla Component 1035.
"""

from dataclasses import dataclass, field
from enum import Enum
import math
from typing import Dict, Any, List, Tuple


class MudmatSkirtArrangement(Enum):
    CRUCIFORM_4_CELL = "4-Compartment Cruciform Grid"
    PERIMETER_ONLY = "Open Perimeter Single Cell"
    MULTI_CELL_6_GRID = "6-Compartment Rectangular Grid"


@dataclass
class SubseaMudmatRetractableSkirtParameters:
    mudmat_length_mm: float = 3600.0             # Mudmat foundation length
    mudmat_width_mm: float = 3000.0              # Mudmat foundation width
    top_plate_thk_mm: float = 25.0               # Foundation baseplate thickness
    skirt_depth_mm: float = 1200.0               # Penetration blade skirt depth
    skirt_thk_mm: float = 16.0                   # Blade skirt plate thickness
    compartment_arrangement: MudmatSkirtArrangement = MudmatSkirtArrangement.CRUCIFORM_4_CELL
    vent_port_count: int = 4                     # 4 top venting relief apertures
    vent_port_dia_mm: float = 250.0              # 10" venting flange opening
    soil_undrained_shear_su_kpa: float = 24.0    # Seabed soft clay shear strength su (kPa)
    ballast_submerged_weight_kn: float = 650.0   # Installation ballast submerged gravity weight
    penetration_velocity_mm_s: float = 15.0      # Target installation penetration rate
    rov_valve_type: str = "Quarter-Turn Butterfly API 17D"
    anode_count: int = 4                         # 4 sacrificial zinc anode blocks
    steel_grade: str = "S355ML"


@dataclass
class SubseaMudmatRetractableSkirtReport:
    total_skirt_tip_area_m2: float
    total_skirt_side_area_m2: float
    skirt_tip_resistance_kn: float
    skirt_side_friction_kn: float
    total_penetration_resistance_kn: float
    penetration_weight_ratio: float
    penetration_utilization: float
    vent_water_flow_rate_m3_s: float
    vent_flow_velocity_m_s: float
    vent_differential_head_kpa: float
    vent_pressure_utilization: float
    top_plate_bending_stress_mpa: float
    allowable_plate_bending_mpa: float
    plate_bending_utilization: float
    overall_utilization: float
    status: str
    governing_mode: str


class SubseaMudmatRetractableSkirtEngine:
    """
    Parametric calculation and CAD solid generation engine for Subsea Mudmat
    Retractable Mud Skirt & Geotechnical Suction Relief Port (Tekla Component 1035).
    """

    def __init__(self, params: SubseaMudmatRetractableSkirtParameters):
        self.params = params

    def calculate(self) -> SubseaMudmatRetractableSkirtReport:
        p = self.params

        l_m = p.mudmat_length_mm / 1000.0
        w_m = p.mudmat_width_mm / 1000.0
        d_skirt_m = p.skirt_depth_mm / 1000.0
        t_skirt_m = p.skirt_thk_mm / 1000.0

        # 1. Total Skirt Linear Length (Perimeter + Internal Cruciform Bulkheads)
        perimeter_m = 2.0 * (l_m + w_m)
        internal_m = (l_m + w_m) if p.compartment_arrangement != MudmatSkirtArrangement.PERIMETER_ONLY else 0.0
        total_skirt_len_m = perimeter_m + internal_m

        # Tip bearing area & side surface friction area
        a_tip_m2 = total_skirt_len_m * t_skirt_m
        a_side_m2 = 2.0 * total_skirt_len_m * d_skirt_m  # Inside and outside contact faces

        # 2. Geotechnical Seabed Penetration Resistance per ISO 19901-4 / DNV-RP-C212
        # Tip end bearing: Nc * su * Atip (Nc = 7.5 for deep blade strip in clay)
        nc = 7.5
        q_tip_kn = nc * p.soil_undrained_shear_su_kpa * a_tip_m2

        # Side wall remolded adhesion friction: alpha * su * Aside (alpha = 0.40 for penetration)
        alpha = 0.40
        q_side_kn = alpha * p.soil_undrained_shear_su_kpa * a_side_m2
        q_total_pen_kn = q_tip_kn + q_side_kn

        # Penetration utilization against submerged ballast weight
        # Ballast weight must overcome total penetration resistance (Q_pen <= W_ballast)
        util_pen = q_total_pen_kn / p.ballast_submerged_weight_kn if p.ballast_submerged_weight_kn > 0 else 1.0
        pen_weight_ratio = p.ballast_submerged_weight_kn / q_total_pen_kn if q_total_pen_kn > 0 else 1.0

        # 3. Suction Relief Vent Flow Hydraulics
        # Displaced seabed water volume rate during penetration
        area_mudmat_m2 = l_m * w_m
        v_pen_m_s = p.penetration_velocity_mm_s / 1000.0
        q_flow_m3_s = area_mudmat_m2 * v_pen_m_s

        # Vent port total area
        d_vent_m = p.vent_port_dia_mm / 1000.0
        a_vent_single_m2 = (math.pi / 4.0) * (d_vent_m ** 2)
        a_vent_total_m2 = p.vent_port_count * a_vent_single_m2
        v_vent_m_s = q_flow_m3_s / a_vent_total_m2 if a_vent_total_m2 > 0 else 99.0

        # Vent differential pressure head: Delta_P = 0.5 * rho * v^2 * xi (xi = 1.8 head loss factor)
        rho_sw = 1025.0
        delta_p_pa = 0.5 * rho_sw * (v_vent_m_s ** 2) * 1.8
        delta_p_kpa = delta_p_pa / 1000.0
        allowable_delta_p_kpa = 10.0  # Max 10 kPa allowable suction differential
        util_vent = delta_p_kpa / allowable_delta_p_kpa if allowable_delta_p_kpa > 0 else 1.0

        # 4. Top Plate Bending Between Compartment Stiffeners
        # Span between cruciform dividers s = min(l, w) / 2
        s_span_m = min(l_m, w_m) / 2.0
        q_plate_kpa = p.soil_undrained_shear_su_kpa * 2.5
        m_plate_knm_m = (q_plate_kpa * (s_span_m ** 2)) / 10.0
        # Elastic modulus per meter: W = (1000 * t^2) / 6
        w_plate_mm3 = (1000.0 * (p.top_plate_thk_mm ** 2)) / 6.0
        sigma_plate_mpa = (m_plate_knm_m * 1e6) / w_plate_mm3 if w_plate_mm3 > 0 else 999.0
        allowable_plate_mpa = 0.66 * 355.0  # S355ML
        util_plate = sigma_plate_mpa / allowable_plate_mpa if allowable_plate_mpa > 0 else 1.0

        # 5. Governing Utilization & Mode
        utils = [
            (util_pen, "Self-Weight Penetration Resistance"),
            (util_vent, "Vent Port Suction Differential Pressure"),
            (util_plate, "Base Deck Plate Compartment Flexure")
        ]
        gov_util, gov_mode = max(utils, key=lambda x: x[0])
        status = "PASS" if gov_util <= 1.0 else "FAIL"

        return SubseaMudmatRetractableSkirtReport(
            total_skirt_tip_area_m2=round(a_tip_m2, 3),
            total_skirt_side_area_m2=round(a_side_m2, 2),
            skirt_tip_resistance_kn=round(q_tip_kn, 1),
            skirt_side_friction_kn=round(q_side_kn, 1),
            total_penetration_resistance_kn=round(q_total_pen_kn, 1),
            penetration_weight_ratio=round(pen_weight_ratio, 2),
            penetration_utilization=round(util_pen, 3),
            vent_water_flow_rate_m3_s=round(q_flow_m3_s, 4),
            vent_flow_velocity_m_s=round(v_vent_m_s, 2),
            vent_differential_head_kpa=round(delta_p_kpa, 2),
            vent_pressure_utilization=round(util_vent, 3),
            top_plate_bending_stress_mpa=round(sigma_plate_mpa, 1),
            allowable_plate_bending_mpa=round(allowable_plate_mpa, 1),
            plate_bending_utilization=round(util_plate, 3),
            overall_utilization=round(gov_util, 3),
            status=status,
            governing_mode=gov_mode
        )

    def generate_3d_solids(self) -> List[Dict[str, Any]]:
        """Generates detailed 3D CAD solid primitives (>= 12 solids)."""
        p = self.params
        solids: List[Dict[str, Any]] = []

        lx = p.mudmat_length_mm
        ly = p.mudmat_width_mm
        tp_thk = p.top_plate_thk_mm
        sk_d = p.skirt_depth_mm
        sk_t = p.skirt_thk_mm

        # 1. Main Mudmat Base Deck Plate
        solids.append({
            "name": "mudmat_main_top_deck_plate",
            "type": "box",
            "dimensions": [lx, ly, tp_thk],
            "position": [0.0, 0.0, tp_thk / 2.0],
            "material": p.steel_grade,
            "color": "#334155",
            "description": f"Subsea template foundation mudmat structural baseplate ({lx:.0f}x{ly:.0f}x{tp_thk:.0f} mm)"
        })

        # 2-5. Four Perimeter Penetration Blade Skirts
        solids.append({
            "name": "perimeter_skirt_longitudinal_front",
            "type": "box",
            "dimensions": [lx, sk_t, sk_d],
            "position": [0.0, -ly / 2.0 + sk_t / 2.0, -sk_d / 2.0],
            "material": p.steel_grade,
            "color": "#0284C7",
            "description": "Front longitudinal perimeter penetration blade skirt with beveled cutting edge"
        })
        solids.append({
            "name": "perimeter_skirt_longitudinal_rear",
            "type": "box",
            "dimensions": [lx, sk_t, sk_d],
            "position": [0.0, ly / 2.0 - sk_t / 2.0, -sk_d / 2.0],
            "material": p.steel_grade,
            "color": "#0284C7",
            "description": "Rear longitudinal perimeter penetration blade skirt with beveled cutting edge"
        })
        solids.append({
            "name": "perimeter_skirt_transverse_left",
            "type": "box",
            "dimensions": [sk_t, ly - 2.0 * sk_t, sk_d],
            "position": [-lx / 2.0 + sk_t / 2.0, 0.0, -sk_d / 2.0],
            "material": p.steel_grade,
            "color": "#0284C7",
            "description": "Left transverse perimeter penetration blade skirt"
        })
        solids.append({
            "name": "perimeter_skirt_transverse_right",
            "type": "box",
            "dimensions": [sk_t, ly - 2.0 * sk_t, sk_d],
            "position": [lx / 2.0 - sk_t / 2.0, 0.0, -sk_d / 2.0],
            "material": p.steel_grade,
            "color": "#0284C7",
            "description": "Right transverse perimeter penetration blade skirt"
        })

        # 6-7. Internal Cruciform Divider Skirts
        solids.append({
            "name": "internal_divider_skirt_longitudinal",
            "type": "box",
            "dimensions": [lx - 2.0 * sk_t, sk_t, sk_d],
            "position": [0.0, 0.0, -sk_d / 2.0],
            "material": p.steel_grade,
            "color": "#0369A1",
            "description": "Internal longitudinal suction bulkhead dividing mudmat into independent sealed cells"
        })
        solids.append({
            "name": "internal_divider_skirt_transverse",
            "type": "box",
            "dimensions": [sk_t, ly - 2.0 * sk_t, sk_d],
            "position": [0.0, 0.0, -sk_d / 2.0],
            "material": p.steel_grade,
            "color": "#0369A1",
            "description": "Internal transverse suction bulkhead dividing mudmat into independent sealed cells"
        })

        # 8-11. Four Top Venting Relief Flanges and ROV Butterfly Valves
        v_rad = p.vent_port_dia_mm / 2.0
        qx = lx * 0.25
        qy = ly * 0.25
        for i, (vx, vy) in enumerate([(-qx, -qy), (qx, -qy), (-qx, qy), (qx, qy)]):
            solids.append({
                "name": f"suction_relief_vent_flange_{i+1}",
                "type": "cylinder",
                "radius": v_rad,
                "height": 180.0,
                "position": [vx, vy, tp_thk + 90.0],
                "rotation": [0.0, 0.0, 0.0],
                "material": "Forged Carbon Steel F355",
                "color": "#475569",
                "description": f"Seabed water displacement venting relief nozzle port {i+1} (\u00d8{p.vent_port_dia_mm:.0f} mm)"
            })
            solids.append({
                "name": f"rov_butterfly_valve_actuator_{i+1}",
                "type": "box",
                "dimensions": [120.0, 120.0, 220.0],
                "position": [vx, vy, tp_thk + 200.0],
                "material": "AISI 316L / Super Duplex",
                "color": "#EAB308",  # High-visibility yellow ROV handle
                "description": f"ROV operated quarter-turn butterfly valve suction relief actuator {i+1} with API 17D paddle"
            })

        # 12. Heavy Rigging Corner Padeye
        solids.append({
            "name": "rigging_lifting_padeye_corner",
            "type": "box",
            "dimensions": [40.0, 180.0, 240.0],
            "position": [-lx * 0.44, -ly * 0.44, tp_thk + 120.0],
            "material": p.steel_grade,
            "color": "#0284C7",
            "description": "Heavy marine rigging lifting padeye bracket with machined pin hole"
        })

        # 13. Sacrificial Zinc Anode Block
        solids.append({
            "name": "sacrificial_zinc_anode_block",
            "type": "box",
            "dimensions": [140.0, 180.0, 80.0],
            "position": [lx * 0.42, 0.0, tp_thk + 40.0],
            "material": "US Mil-A-18001K Zinc Alloy",
            "color": "#E2E8F0",
            "description": "Sacrificial zinc anode block providing cathodic corrosion protection to mudmat steel"
        })

        return solids

    def generate_cad_elements(self) -> List[Dict[str, Any]]:
        return self.generate_3d_solids()
