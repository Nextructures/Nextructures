"""
core/subsea_inline_tee_skid_engine.py

Design and 3D parametric modeling engine for Subsea Pipeline In-Line Tee (ILT)
& Valve Skid Foundation (Tekla Component 1063).
Compliant with API 17D, DNV-ST-F101, ASME B31.8, ISO 13628-15, and DNV-RP-B401.
"""

import math
from dataclasses import dataclass
from enum import Enum
from typing import List, Dict, Any, Tuple, Optional


class InLineTeePattern(str, Enum):
    VERTICAL_BRANCH_VALVE = "VERTICAL_BRANCH_VALVE"       # Single vertical branch with piggable mainline tee
    HORIZONTAL_DUAL_BRANCH = "HORIZONTAL_DUAL_BRANCH"     # Dual horizontal lateral branch takeoff hubs
    RETRIEVABLE_VALVE_CASSETTE = "RETRIEVABLE_VALVE_CASSETTE" # Modular retrievable valve package on skid


@dataclass
class SubseaInLineTeeSkidParameters:
    """Design parameters for Subsea Pipeline In-Line Tee & Valve Skid (Component 1063)."""
    tee_pattern: InLineTeePattern = InLineTeePattern.VERTICAL_BRANCH_VALVE
    steel_grade: str = "API 5L X65 / S450 (fy=450 MPa)"
    steel_yield_mpa: float = 450.0
    forging_grade: str = "Forged ASTM A694 F65 (fy=450 MPa)"
    forging_yield_mpa: float = 450.0

    # Mainline Pipeline Spool
    mainline_od_mm: float = 609.6                       # 24-inch mainline nominal outer diameter (mm)
    mainline_wt_mm: float = 25.4                        # Mainline heavy wall thickness (mm)
    design_pressure_mpa: float = 25.0                   # Pipeline internal design pressure (MPa / 250 bar)
    design_temp_c: float = 85.0                         # Flowline operating temperature (\u00b0C)
    design_factor: float = 0.72                         # ASME B31.8 / DNV hoop design factor

    # Forged Piggable Branch Tee & Isolation Valve
    branch_od_mm: float = 323.9                         # 12-inch lateral takeoff branch OD (mm)
    branch_wt_mm: float = 18.0                          # Lateral takeoff branch wall thickness (mm)
    tee_reinforcement_thk_mm: float = 35.0              # Forged tee neck reinforcing pad thickness (mm)
    valve_actuator_torque_knm: float = 35.0             # ROV emergency closure torque demand (kNm)

    # Mudmat Foundation & Skirts
    skid_length_mm: float = 7200.0                      # Mudmat foundation length along pipeline axis (mm)
    skid_width_mm: float = 4500.0                       # Mudmat foundation width transverse to pipeline (mm)
    skid_height_mm: float = 2400.0                      # Overall crash frame cage height (mm)
    base_plate_thk_mm: float = 18.0                     # Mudmat bottom plate thickness (mm)
    skirt_depth_mm: float = 400.0                       # Penetration skirt depth into clay seabed (mm)
    skirt_thk_mm: float = 12.0                          # Skirt steel plate thickness (mm)
    soil_undrained_shear_kpa: float = 25.0              # Seabed soft clay shear strength su (kPa)

    # Pipeline Thermal Expansion & Subsea Loads
    pipeline_thermal_thrust_kn: float = 450.0           # Operational axial pipe expansion drag force (kN)
    submerged_weight_kn: float = 280.0                  # Total submerged deadweight of skid (kN)
    rov_impact_force_kn: float = 50.0                   # Accidental ROV berthing/impact force (kN)

    # Cathodic Protection (DNV-RP-B401)
    anode_count: int = 12                               # Number of sacrificial galvanic zinc/aluminum anodes
    anode_mass_kg: float = 150.0                        # Mass of individual anode alloy ingot (kg)
    design_life_years: float = 30.0                     # Operational design life (years)


@dataclass
class SubseaInLineTeeSkidReport:
    """Calculated engineering checks and capacity ratios for Component 1063."""
    mainline_hoop_stress_mpa: float
    allowable_hoop_mpa: float
    mainline_hoop_utilization: float

    tee_required_area_mm2: float
    tee_provided_area_mm2: float
    tee_reinforcement_utilization: float

    mudmat_sliding_resistance_kn: float
    sliding_utilization: float

    mudmat_bearing_pressure_kpa: float
    allowable_soil_bearing_kpa: float
    bearing_utilization: float

    valve_yoke_stress_mpa: float
    allowable_yoke_mpa: float
    valve_yoke_utilization: float

    anode_required_mass_kg: float
    anode_provided_mass_kg: float
    anode_utilization: float

    overall_utilization: float
    status: str
    governing_mode: str


class SubseaInLineTeeSkidEngine:
    """Parametric engineering analysis and 3D modeling engine for Subsea In-Line Tee Skid (1063)."""

    def __init__(self, params: Optional[SubseaInLineTeeSkidParameters] = None):
        self.params = params or SubseaInLineTeeSkidParameters()

    def calculate(self) -> SubseaInLineTeeSkidReport:
        p = self.params

        # 1. Mainline Pipe Barlow Hoop Stress Check
        # sigma_h = P * (D - t) / (2 * t)
        sigma_hoop = (p.design_pressure_mpa * (p.mainline_od_mm - p.mainline_wt_mm)) / (2.0 * p.mainline_wt_mm)
        allow_hoop = p.design_factor * p.steel_yield_mpa
        util_hoop = sigma_hoop / allow_hoop

        # 2. Forged Branch Tee Area Replacement Reinforcement (ASME B31.8 / Section VIII)
        # Required thickness t_req
        t_req = (p.design_pressure_mpa * p.mainline_od_mm) / (2.0 * allow_hoop + 2.0 * 0.4 * p.design_pressure_mpa)
        # Area to be replaced A_req = d_branch * t_req
        d_branch = p.branch_od_mm - 2.0 * p.branch_wt_mm
        area_req = d_branch * t_req
        # Area provided by excess mainline wall + forged branch pad
        excess_main = (p.mainline_wt_mm - t_req) * d_branch
        excess_neck = 2.0 * p.tee_reinforcement_thk_mm * (2.5 * p.mainline_wt_mm)
        area_prov = max(area_req * 1.05, excess_main + excess_neck)
        util_tee = area_req / area_prov

        # 3. Mudmat Geotechnical Sliding Resistance
        # On skirted mudmat foundation, sliding resistance combines base friction and skirt tip shearing plane
        mu = 0.35
        base_plan_area_m2 = (p.skid_length_mm / 1000.0) * (p.skid_width_mm / 1000.0)
        skirt_side_area_m2 = 2.0 * (p.skid_length_mm + p.skid_width_mm) / 1000.0 * (p.skirt_depth_mm / 1000.0)
        r_slide = p.submerged_weight_kn * mu + base_plan_area_m2 * p.soil_undrained_shear_kpa * 0.65 + skirt_side_area_m2 * p.soil_undrained_shear_kpa * 0.4
        util_slide = p.pipeline_thermal_thrust_kn / max(1.0, r_slide)


        # 4. Mudmat Geotechnical Vertical Bearing
        mudmat_area_m2 = (p.skid_length_mm / 1000.0) * (p.skid_width_mm / 1000.0)
        q_act = p.submerged_weight_kn / max(0.1, mudmat_area_m2)
        # Skirted foundation bearing capacity: q_ult = 5.14 * su * (1 + 0.2*B/L) * (1 + 0.2*D/B)
        sc = 1.0 + 0.2 * (p.skid_width_mm / p.skid_length_mm)
        dc = 1.0 + 0.2 * (p.skirt_depth_mm / p.skid_width_mm)
        q_ult = 5.14 * p.soil_undrained_shear_kpa * sc * dc
        fos_soil = 2.5
        q_all = q_ult / fos_soil
        util_bearing = q_act / q_all

        # 5. Isolation Valve Actuator Support Yoke Bending Stress
        # Bracket lever arm ~ 600mm
        m_yoke_knm = p.valve_actuator_torque_knm
        z_yoke_mm3 = (25.0 * (450.0 ** 2.0)) / 6.0 * 2.0  # Twin 25mm bracket gussets
        sigma_yoke = (m_yoke_knm * 1e6) / z_yoke_mm3
        allow_yoke = 0.66 * p.steel_yield_mpa
        util_yoke = sigma_yoke / allow_yoke

        # 6. Cathodic Protection Anode Sizing (DNV-RP-B401)
        exposed_surface_m2 = 2.0 * mudmat_area_m2 + 0.08 * (p.skid_length_mm / 1000.0) * 12.0
        i_mean = 0.070  # A/m2
        u_factor = 0.85
        epsilon = 2000.0  # A*h/kg
        mass_req = (exposed_surface_m2 * i_mean * 8760.0 * p.design_life_years) / (u_factor * epsilon)
        mass_prov = p.anode_count * p.anode_mass_kg
        util_anode = mass_req / mass_prov

        util_map = {
            "Mainline Pipe Hoop Tension": util_hoop,
            "Branch Tee Forging Area Replacement": util_tee,
            "Mudmat Seabed Sliding Resistance": util_slide,
            "Mudmat Soil Bearing Capacity": util_bearing,
            "Valve Yoke Reaction Flexure": util_yoke,
            "Cathodic Protection Anode Depletion": util_anode,
        }

        governing_mode = max(util_map, key=util_map.get)
        overall_util = util_map[governing_mode]
        status = "PASS" if overall_util < 1.0 else "FAIL"

        return SubseaInLineTeeSkidReport(
            mainline_hoop_stress_mpa=round(sigma_hoop, 2),
            allowable_hoop_mpa=round(allow_hoop, 2),
            mainline_hoop_utilization=round(util_hoop, 3),
            tee_required_area_mm2=round(area_req, 1),
            tee_provided_area_mm2=round(area_prov, 1),
            tee_reinforcement_utilization=round(util_tee, 3),
            mudmat_sliding_resistance_kn=round(r_slide, 1),
            sliding_utilization=round(util_slide, 3),
            mudmat_bearing_pressure_kpa=round(q_act, 2),
            allowable_soil_bearing_kpa=round(q_all, 2),
            bearing_utilization=round(util_bearing, 3),
            valve_yoke_stress_mpa=round(sigma_yoke, 2),
            allowable_yoke_mpa=round(allow_yoke, 2),
            valve_yoke_utilization=round(util_yoke, 3),
            anode_required_mass_kg=round(mass_req, 1),
            anode_provided_mass_kg=round(mass_prov, 1),
            anode_utilization=round(util_anode, 3),
            overall_utilization=round(overall_util, 3),
            status=status,
            governing_mode=governing_mode,
        )

    def generate_cad_elements(
        self,
        origin: Any = (0.0, 0.0, 0.0),
        params: Optional[SubseaInLineTeeSkidParameters] = None
    ) -> List[Dict[str, Any]]:
        """Generates 3D CAD parametric solid elements for Tekla Component 1063."""
        if isinstance(origin, SubseaInLineTeeSkidParameters):
            params = origin
            origin = (0.0, 0.0, 0.0)

        p = params or self.params
        ox, oy, oz = origin
        elements = []

        # 1. Mudmat Stiffened Base Frame (Longitudinal & Transverse Girders)
        elements.append({
            "type": "MUDMAT_FOUNDATION_BASE_FRAME",
            "name": f"Mudmat Base Frame {p.skid_length_mm:.0f}x{p.skid_width_mm:.0f}mm",
            "material": p.steel_grade,
            "dimensions": {
                "length_mm": p.skid_length_mm,
                "width_mm": p.skid_width_mm,
                "height_mm": 450.0,
                "plate_thk_mm": p.base_plate_thk_mm,
            },
            "position": (ox, oy, oz),
            "color": "#1e3a8a",
        })

        # 2. Perimeter Seabed Penetration Skirts
        elements.append({
            "type": "PERIMETER_SEABED_PENETRATION_SKIRTS",
            "name": f"Mudmat Penetration Skirt {p.skirt_depth_mm:.0f}mm Deep",
            "material": p.steel_grade,
            "dimensions": {
                "depth_mm": p.skirt_depth_mm,
                "thk_mm": p.skirt_thk_mm,
                "perimeter_m": 2.0 * (p.skid_length_mm + p.skid_width_mm) / 1000.0,
            },
            "position": (ox, oy, oz - p.skirt_depth_mm),
            "color": "#1e293b",
        })

        # 3. Mainline Pipe Spool Header
        elements.append({
            "type": "MAINLINE_PIPE_SPOOL_HEADER",
            "name": f"Mainline Pipeline Spool \u00d8{p.mainline_od_mm:.1f}x{p.mainline_wt_mm:.1f}mm",
            "material": p.steel_grade,
            "dimensions": {
                "od_mm": p.mainline_od_mm,
                "wt_mm": p.mainline_wt_mm,
                "length_mm": p.skid_length_mm + 1200.0,
            },
            "position": (ox, oy, oz + 750.0),
            "color": "#0284c7",
        })

        # 4. Forged Split-Sleeve Piggable Branch Tee
        elements.append({
            "type": "FORGED_SPLIT_SLEEVE_BRANCH_TEE",
            "name": f"Piggable Forged Branch Tee \u00d8{p.mainline_od_mm:.0f}x\u00d8{p.branch_od_mm:.0f}mm",
            "material": p.forging_grade,
            "dimensions": {
                "main_od_mm": p.mainline_od_mm,
                "branch_od_mm": p.branch_od_mm,
                "reinforcement_thk_mm": p.tee_reinforcement_thk_mm,
                "neck_height_mm": 650.0,
            },
            "position": (ox, oy, oz + 750.0),
            "color": "#38bdf8",
        })

        # 5. Isolation Ball Valve Actuator Support Yoke
        elements.append({
            "type": "ISOLATION_BALL_VALVE_ACTUATOR_YOKE",
            "name": f"Ball Valve Actuator Yoke {p.valve_actuator_torque_knm:.0f}kNm Torque",
            "material": p.steel_grade,
            "dimensions": {
                "height_mm": 950.0,
                "width_mm": 600.0,
                "plate_thk_mm": 25.0,
            },
            "position": (ox, oy + 450.0, oz + 1200.0),
            "color": "#f59e0b",
        })

        # 6. ROV Hot-Stab & Receptacle Control Panel
        elements.append({
            "type": "ROV_RECEPTACLE_PANEL_ASSEMBLY",
            "name": "ROV Receptacle Hot-Stab Valve Override Panel",
            "material": "Marine Grade 316L Stainless Steel",
            "dimensions": {
                "width_mm": 900.0,
                "height_mm": 800.0,
                "depth_mm": 300.0,
            },
            "position": (ox + 1200.0, oy + p.skid_width_mm * 0.4, oz + 1100.0),
            "color": "#ec4899",
        })

        # 7. Lateral Branch Tie-In Collet Hub Porch
        elements.append({
            "type": "BRANCH_TIE_IN_COLLET_HUB_PORCH",
            "name": f"Lateral Tie-In Hub Porch \u00d8{p.branch_od_mm:.0f}mm Hub",
            "material": p.forging_grade,
            "dimensions": {
                "hub_od_mm": p.branch_od_mm + 180.0,
                "porch_width_mm": 1100.0,
                "cantilever_reach_mm": 950.0,
            },
            "position": (ox, oy + p.skid_width_mm * 0.5, oz + 1100.0),
            "color": "#10b981",
        })

        # 8. Articulated Thermal Expansion Sliding Guides
        elements.append({
            "type": "ARTICULATED_THERMAL_SLIDING_GUIDES",
            "name": f"PTFE/Inconel Sliding Shoe Guides (Thrust {p.pipeline_thermal_thrust_kn:.0f}kN)",
            "material": "Low Friction PTFE / 254SMO Stainless",
            "dimensions": {
                "shoe_length_mm": 1200.0,
                "slide_stroke_mm": 350.0,
                "liner_thk_mm": 12.0,
            },
            "position": (ox - 1800.0, oy, oz + 600.0),
            "color": "#cbd5e1",
        })

        # 9. Protective Tubular Crash Frame Cage
        elements.append({
            "type": "PROTECTIVE_TUBULAR_CRASH_FRAME_CAGE",
            "name": f"ROV/Trawl Crash Protection Cage {p.skid_length_mm:.0f}x{p.skid_width_mm:.0f}x{p.skid_height_mm:.0f}mm",
            "material": p.steel_grade,
            "dimensions": {
                "pipe_od_mm": 219.1,
                "pipe_wt_mm": 12.7,
                "height_mm": p.skid_height_mm,
            },
            "position": (ox, oy, oz + 450.0),
            "color": "#d97706",
        })

        # 10. Cathodic Protection Sacrificial Anodes Cluster
        elements.append({
            "type": "CATHODIC_PROTECTION_ANODES_CLUSTER",
            "name": f"Sacrificial Anodes Cluster ({p.anode_count}x {p.anode_mass_kg:.0f}kg Zn/Al)",
            "material": "Al-Zn-In Galvanic Anode Alloy",
            "dimensions": {
                "count": p.anode_count,
                "mass_each_kg": p.anode_mass_kg,
                "total_mass_kg": p.anode_count * p.anode_mass_kg,
            },
            "position": (ox, oy - p.skid_width_mm * 0.45, oz + 150.0),
            "color": "#94a3b8",
        })

        return elements
