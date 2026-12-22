"""
core/subsea_pipeline_gravity_anchor_engine.py

Design and 3D modeling engine for Subsea Pipeline Gravity Base Mudmat Anchor
& Swivel Yoke Assembly (Tekla Component 1069).
Compliant with DNV-ST-F101, ISO 13628-1, API RP 17A, API RP 1111, DNV-RP-F110, and DNV-RP-B401.
"""

import math
from dataclasses import dataclass
from enum import Enum
from typing import List, Dict, Any, Tuple, Optional


class AnchorConfigurationType(str, Enum):
    SWIVEL_YOKE_SINGLE_CLAMP = "SWIVEL_YOKE_SINGLE_CLAMP"   # Articulated twin yoke arms with forged pivot pin
    RIGID_BOX_DOUBLE_CLAMP = "RIGID_BOX_DOUBLE_CLAMP"       # Fixed dual clamp saddles for bidirectional anchor
    SKIRTED_GRAVITY_BALLAST = "SKIRTED_GRAVITY_BALLAST"     # High-ballast mudmat for soft clay deep seabed


@dataclass
class SubseaPipelineGravityAnchorParameters:
    """Design parameters for Subsea Pipeline Gravity Mudmat Anchor (Component 1069)."""
    config_type: AnchorConfigurationType = AnchorConfigurationType.SWIVEL_YOKE_SINGLE_CLAMP
    steel_grade: str = "S355ML (fy=355 MPa)"
    steel_yield_mpa: float = 355.0
    pin_material_grade: str = "Forged Alloy 42CrMo4 QT (fy=750 MPa)"
    pin_yield_mpa: float = 750.0

    # Mudmat & Ballast Compartments
    mudmat_length_mm: float = 10000.0                    # Longitudinal length of mudmat frame (mm)
    mudmat_width_mm: float = 7500.0                      # Transverse width of mudmat frame (mm)
    mudmat_height_mm: float = 1400.0                     # Height of ballast box side walls (mm)
    base_plate_thk_mm: float = 25.0                      # Bottom mudmat steel plate thickness (mm)
    ballast_mass_tonnes: float = 180.0                   # High-density baryte / iron ore ballast mass (t)
    skirt_depth_mm: float = 600.0                        # Perimeter seabed clay penetration skirt depth (mm)
    skirt_thk_mm: float = 14.0                           # Skirt plate thickness (mm)
    seabed_shear_strength_kpa: float = 25.0              # Undrained shear strength su of seabed clay (kPa)

    # Pipeline & Split Clamp Details
    pipeline_od_mm: float = 508.0                        # 20-inch subsea pipeline OD (mm)
    pipeline_wt_mm: float = 25.4                         # Pipeline nominal wall thickness (mm)
    clamp_length_mm: float = 1800.0                      # Pipeline collar clamp length (mm)
    clamp_shell_thk_mm: float = 40.0                     # Clamp cylindrical shell thickness (mm)
    clamp_bolt_count: int = 12                           # Number of high-tensile clamp stud bolts
    clamp_bolt_dia_mm: float = 42.0                      # Clamp stud bolt diameter (mm)
    friction_coefficient_lining: float = 0.45            # Polyurethane / serrated liner friction coeff

    # Swivel Yoke Arms & Forged Pivot Pin
    yoke_arm_length_mm: float = 2600.0                   # Swivel yoke arm length (mm)
    yoke_arm_width_mm: float = 350.0                     # Boxed yoke arm width (mm)
    yoke_arm_depth_mm: float = 500.0                     # Boxed yoke arm depth (mm)
    yoke_arm_thk_mm: float = 30.0                        # Yoke boxed plate thickness (mm)
    pivot_pin_dia_mm: float = 220.0                      # Forged alloy swivel pivot pin diameter (mm)
    pivot_pin_length_mm: float = 900.0                   # Total pivot pin length (mm)

    # Cathodic Protection (DNV-RP-B401)
    anode_count: int = 16                                # Sacrificial stand-off anode bars
    anode_weight_kg: float = 200.0                       # Single zinc/aluminum alloy anode mass (kg)
    design_life_years: float = 30.0                      # Operational subsea life (years)

    # Design Pipeline Walking & Thermal Loads (DNV-RP-F110)
    pipeline_walking_force_kn: float = 2200.0            # Factored axial walking / expansion pull load (kN)
    lateral_breakout_force_kn: float = 650.0             # Transverse pipeline breakout force (kN)
    submerged_weight_kn: float = 2200.0                  # In-situ submerged deadweight including ballast (kN)


@dataclass
class SubseaPipelineGravityAnchorReport:
    """Calculated engineering checks and capacity ratios for Component 1069."""
    pin_shear_stress_mpa: float
    allowable_pin_shear_mpa: float
    pin_shear_utilization: float

    pin_bearing_stress_mpa: float
    allowable_pin_bearing_mpa: float
    pin_bearing_utilization: float

    yoke_arm_stress_mpa: float
    allowable_yoke_stress_mpa: float
    yoke_arm_utilization: float

    clamp_grip_capacity_kn: float
    clamp_slip_utilization: float

    seabed_sliding_capacity_kn: float
    sliding_utilization: float

    overturning_ratio: float

    cathodic_anode_mass_provided_kg: float
    cathodic_protection_utilization: float

    is_adequate: bool
    status_summary: str


class SubseaPipelineGravityAnchorEngine:
    """
    Subsea Pipeline Gravity Base Mudmat Anchor & Swivel Yoke Assembly (Tekla Component 1069).
    Performs swivel pin double shear & bearing, yoke arm flexural tension, pipeline clamp friction grip,
    seabed clay sliding and overturning, and DNV-RP-B401 cathodic protection mass sizing.
    """

    def __init__(self, params: Optional[SubseaPipelineGravityAnchorParameters] = None):
        self.params = params or SubseaPipelineGravityAnchorParameters()

    def calculate(self, params: Optional[SubseaPipelineGravityAnchorParameters] = None) -> SubseaPipelineGravityAnchorReport:
        p = params or self.params
        f_walk_n = p.pipeline_walking_force_kn * 1000.0

        # 1. Swivel Yoke Pivot Pin Double Shear (DNV-ST-F101 / API RP 17A)
        a_pin_mm2 = (math.pi / 4.0) * (p.pivot_pin_dia_mm ** 2)
        # Double shear: 2 planes
        tau_pin_mpa = f_walk_n / (2.0 * a_pin_mm2)
        allow_pin_shear = (p.pin_yield_mpa / math.sqrt(3.0)) / 1.15
        pin_shear_util = tau_pin_mpa / max(allow_pin_shear, 1.0)

        # 2. Pin Eye Bearing Stress
        # Bearing length on yoke cheeks (estimated 2 cheeks x 80mm each)
        cheek_thk_mm = 80.0
        sigma_bearing_mpa = f_walk_n / (2.0 * p.pivot_pin_dia_mm * cheek_thk_mm)
        allow_bearing_mpa = (1.5 * p.steel_yield_mpa) / 1.15
        pin_bearing_util = sigma_bearing_mpa / max(allow_bearing_mpa, 1.0)

        # 3. Yoke Arm Combined Tension and Flexure
        # Total pull split across 2 yoke arms
        f_arm_n = f_walk_n * 0.5
        a_arm_mm2 = 2.0 * (p.yoke_arm_width_mm + p.yoke_arm_depth_mm) * p.yoke_arm_thk_mm
        sigma_tension_mpa = f_arm_n / max(a_arm_mm2, 1.0)
        # Lateral breakout creates lateral bending in yoke arms
        f_lat_arm_n = (p.lateral_breakout_force_kn * 1000.0) * 0.5
        m_arm_nmm = f_lat_arm_n * (p.yoke_arm_length_mm * 0.5)
        # Section modulus of boxed arm
        z_arm_mm3 = (p.yoke_arm_thk_mm * (p.yoke_arm_width_mm ** 2)) / 3.0 + (p.yoke_arm_depth_mm * p.yoke_arm_width_mm * p.yoke_arm_thk_mm)
        sigma_bend_mpa = m_arm_nmm / max(z_arm_mm3, 1.0)
        sigma_yoke_total = sigma_tension_mpa + sigma_bend_mpa
        allow_yoke_mpa = p.steel_yield_mpa / 1.10
        yoke_util = sigma_yoke_total / max(allow_yoke_mpa, 1.0)

        # 4. Pipeline Clamp Friction Grip Capacity (Anti-Slip)
        # Stud bolt preload: 70% of proof load (Grade 8.8 fy=640 MPa)
        a_bolt_mm2 = (math.pi / 4.0) * (p.clamp_bolt_dia_mm ** 2)
        bolt_preload_n = 0.70 * 640.0 * a_bolt_mm2
        total_normal_clamping_n = (p.clamp_bolt_count * 0.5) * bolt_preload_n * 2.0
        clamp_grip_kn = (total_normal_clamping_n * p.friction_coefficient_lining) / 1000.0
        clamp_util = p.pipeline_walking_force_kn / max(clamp_grip_kn, 1.0)

        # 5. Seabed Clay Mudmat Sliding Stability
        base_area_m2 = (p.mudmat_length_mm / 1000.0) * (p.mudmat_width_mm / 1000.0)
        perimeter_m = 2.0 * (p.mudmat_length_mm + p.mudmat_width_mm) / 1000.0
        skirt_area_m2 = perimeter_m * (p.skirt_depth_mm / 1000.0) * 2.0  # inner + outer
        h_skirt_kn = skirt_area_m2 * p.seabed_shear_strength_kpa
        h_base_kn = base_area_m2 * p.seabed_shear_strength_kpa
        friction_seabed_kn = p.submerged_weight_kn * 0.35
        h_sliding_cap_kn = max(h_skirt_kn + h_base_kn, friction_seabed_kn + h_skirt_kn)
        # Resultant horizontal force
        h_res_kn = math.sqrt(p.pipeline_walking_force_kn ** 2 + p.lateral_breakout_force_kn ** 2)
        sliding_util = h_res_kn / max(h_sliding_cap_kn, 1.0)

        # Overturning Stability Check
        lever_arm_m = (p.mudmat_height_mm + p.pipeline_od_mm * 0.5) / 1000.0
        overturn_m_knm = h_res_kn * lever_arm_m
        restoring_m_knm = p.submerged_weight_kn * (p.mudmat_width_mm * 0.5 / 1000.0)
        overturn_ratio = overturn_m_knm / max(restoring_m_knm, 1.0)

        # 6. Cathodic Protection Sizing (DNV-RP-B401)
        surf_area_m2 = (base_area_m2 * 2.0) + (perimeter_m * (p.mudmat_height_mm / 1000.0)) + 30.0
        current_density_a_m2 = 0.080  # 80 mA/m2 for deepwater
        i_mean_amps = surf_area_m2 * current_density_a_m2
        anode_capacity_ah_kg = 2000.0
        hours = p.design_life_years * 8760.0
        req_anode_mass_kg = (i_mean_amps * hours) / (anode_capacity_ah_kg * 0.85)
        prov_anode_mass_kg = p.anode_count * p.anode_weight_kg
        cp_util = req_anode_mass_kg / max(prov_anode_mass_kg, 1.0)

        is_adequate = (
            pin_shear_util <= 1.0 and
            pin_bearing_util <= 1.0 and
            yoke_util <= 1.0 and
            clamp_util <= 1.0 and
            sliding_util <= 1.0 and
            overturn_ratio <= 1.0 and
            cp_util <= 1.0
        )

        status = (
            f"Pipeline Anchor 1069 Status: Pin Shear={tau_pin_mpa:.1f}MPa (util={pin_shear_util:.2f}), "
            f"Yoke Stress={sigma_yoke_total:.1f}MPa (util={yoke_util:.2f}), Clamp Grip={clamp_grip_kn:.0f}kN (util={clamp_util:.2f}), "
            f"Sliding Cap={h_sliding_cap_kn:.0f}kN (util={sliding_util:.2f}) -> {'ADEQUATE' if is_adequate else 'REVIEW NEEDED'}"
        )

        return SubseaPipelineGravityAnchorReport(
            pin_shear_stress_mpa=round(tau_pin_mpa, 2),
            allowable_pin_shear_mpa=round(allow_pin_shear, 2),
            pin_shear_utilization=round(pin_shear_util, 3),
            pin_bearing_stress_mpa=round(sigma_bearing_mpa, 2),
            allowable_pin_bearing_mpa=round(allow_bearing_mpa, 2),
            pin_bearing_utilization=round(pin_bearing_util, 3),
            yoke_arm_stress_mpa=round(sigma_yoke_total, 2),
            allowable_yoke_stress_mpa=round(allow_yoke_mpa, 2),
            yoke_arm_utilization=round(yoke_util, 3),
            clamp_grip_capacity_kn=round(clamp_grip_kn, 1),
            clamp_slip_utilization=round(clamp_util, 3),
            seabed_sliding_capacity_kn=round(h_sliding_cap_kn, 1),
            sliding_utilization=round(sliding_util, 3),
            overturning_ratio=round(overturn_ratio, 3),
            cathodic_anode_mass_provided_kg=round(prov_anode_mass_kg, 1),
            cathodic_protection_utilization=round(cp_util, 3),
            is_adequate=is_adequate,
            status_summary=status,
        )

    def generate_cad_elements(
        self,
        origin: Any = (0.0, 0.0, 0.0),
        params: Optional[SubseaPipelineGravityAnchorParameters] = None
    ) -> List[Dict[str, Any]]:
        """Generates 3D CAD parametric geometry elements for the subsea pipeline gravity anchor."""
        if isinstance(origin, SubseaPipelineGravityAnchorParameters):
            params = origin
            origin = (0.0, 0.0, 0.0)
        p = params or self.params
        ox, oy, oz = origin
        elements: List[Dict[str, Any]] = []

        half_l = p.mudmat_length_mm * 0.5
        half_w = p.mudmat_width_mm * 0.5

        # 1. Mudmat Base Foundation Plate & Ballast Box Perimeter Walls
        elements.append({
            "name": "Mudmat Ballast Box Foundation",
            "type": "BALLAST_BOX",
            "origin": [ox - half_l, oy - half_w, oz],
            "dimensions": [p.mudmat_length_mm, p.mudmat_width_mm, p.mudmat_height_mm],
            "base_thickness": p.base_plate_thk_mm,
            "ballast_mass_tonnes": p.ballast_mass_tonnes,
            "material": "S355ML Heavy Ballast Compartment",
            "color": "#334155",  # Slate Charcoal Steel
            "description": f"Subsea ballast foundation box {p.mudmat_length_mm:.0f}x{p.mudmat_width_mm:.0f}x{p.mudmat_height_mm:.0f}mm ({p.ballast_mass_tonnes:.0f}t Baryte)",
        })

        # 2. Seabed Penetration Suction / Shear Skirts
        elements.append({
            "name": "Seabed Penetration Skirts",
            "type": "PENETRATION_SKIRTS",
            "origin": [ox - half_l, oy - half_w, oz - p.skirt_depth_mm],
            "dimensions": [p.mudmat_length_mm, p.mudmat_width_mm, p.skirt_depth_mm],
            "thickness": p.skirt_thk_mm,
            "material": "S355ML Penetration Skirts",
            "color": "#1e293b",  # Pitch Charcoal Skirts
            "description": f"Seabed clay penetration skirts d={p.skirt_depth_mm:.0f}mm t={p.skirt_thk_mm:.0f}mm",
        })

        # 3. Internal Ballast Compartment Divider Bulkheads
        elements.append({
            "name": "Internal Ballast Bulkheads",
            "type": "INTERNAL_BULKHEADS",
            "origin": [ox, oy - half_w, oz],
            "dimensions": [25.0, p.mudmat_width_mm, p.mudmat_height_mm],
            "material": p.steel_grade,
            "color": "#475569",
            "description": "Internal transverse dividing bulkheads securing high-density ballast",
        })

        # 4. Central Shear Socket Anchor Stand
        stand_h = p.mudmat_height_mm + 400.0
        elements.append({
            "name": "Central Shear Anchor Stand",
            "type": "SOCKET_STAND",
            "origin": [ox - 600.0, oy - 450.0, oz],
            "dimensions": [1200.0, 900.0, stand_h],
            "material": "Forged S420ML Anchor Stand",
            "color": "#0284c7",  # Structural Marine Blue
            "description": f"Central shear socket pedestal foundation H={stand_h:.0f}mm",
        })

        # 5. Articulated Swivel Yoke Arms (Twin Boxed Arms)
        yoke_spacing = 650.0
        yoke_origin_z = oz + stand_h
        elements.append({
            "name": "Articulated Swivel Yoke Arms",
            "type": "TWIN_YOKE_ARMS",
            "positions": [
                [ox, oy - yoke_spacing * 0.5, yoke_origin_z],
                [ox, oy + yoke_spacing * 0.5, yoke_origin_z],
            ],
            "length": p.yoke_arm_length_mm,
            "dimensions": [p.yoke_arm_width_mm, p.yoke_arm_thk_mm, p.yoke_arm_depth_mm],
            "material": p.steel_grade,
            "color": "#eab308",  # Amber Marine Yellow
            "description": f"Twin fabricated boxed swivel yoke arms L={p.yoke_arm_length_mm:.0f}mm",
        })

        # 6. Forged Alloy Swivel Pivot Pin
        pin_center = [ox, oy, yoke_origin_z]
        elements.append({
            "name": "Forged Alloy Swivel Pin",
            "type": "CYLINDER",
            "center": pin_center,
            "diameter": p.pivot_pin_dia_mm,
            "length": p.pivot_pin_length_mm,
            "axis": [0.0, 1.0, 0.0],
            "material": p.pin_material_grade,
            "color": "#ef4444",  # High-Strength Red Pin
            "description": f"Forged alloy swivel pivot pin \u00d8{p.pivot_pin_dia_mm:.0f}x{p.pivot_pin_length_mm:.0f}mm (fy={p.pin_yield_mpa:.0f}MPa)",
        })

        # 7. Pipeline Split Clamp Lower Half
        clamp_center_x = ox + p.yoke_arm_length_mm
        elements.append({
            "name": "Pipeline Collar Clamp Lower Half",
            "type": "SPLIT_CLAMP_HALF",
            "origin": [clamp_center_x - p.clamp_length_mm * 0.5, oy, yoke_origin_z],
            "pipeline_od": p.pipeline_od_mm,
            "length": p.clamp_length_mm,
            "thickness": p.clamp_shell_thk_mm,
            "material": "Forged S420ML Lower Clamp",
            "color": "#f59e0b",  # Amber Gold Clamp
            "description": f"Forged lower clamp saddle for \u00d8{p.pipeline_od_mm:.0f}mm pipeline",
        })

        # 8. Pipeline Split Clamp Upper Half
        elements.append({
            "name": "Pipeline Collar Clamp Upper Half",
            "type": "SPLIT_CLAMP_HALF",
            "origin": [clamp_center_x - p.clamp_length_mm * 0.5, oy, yoke_origin_z],
            "pipeline_od": p.pipeline_od_mm,
            "length": p.clamp_length_mm,
            "thickness": p.clamp_shell_thk_mm,
            "material": "Forged S420ML Upper Clamp",
            "color": "#d97706",  # Darker Gold Clamp
            "description": f"Bolted upper clamp cover with high-friction elastomeric liner (mu={p.friction_coefficient_lining:.2f})",
        })

        # 9. High-Tensile Clamp Stud Bolt Array
        elements.append({
            "name": "Clamp Stud Bolt Array",
            "type": "STUD_BOLTS_ARRAY",
            "origin": [clamp_center_x - p.clamp_length_mm * 0.5, oy, yoke_origin_z],
            "bolt_count": p.clamp_bolt_count,
            "diameter": p.clamp_bolt_dia_mm,
            "length": 350.0,
            "material": "Grade 8.8 / Super Duplex Fasteners",
            "color": "#64748b",  # Steel Bolts
            "description": f"{p.clamp_bolt_count}x M{p.clamp_bolt_dia_mm:.0f} high-tensile pretensioned clamping studs",
        })

        # 10. Cathodic Protection Sacrificial Stand-off Anodes (DNV-RP-B401)
        anode_positions = []
        for i in range(p.anode_count):
            angle = (2.0 * math.pi * i) / p.anode_count
            ax = ox + (half_l * 0.9) * math.cos(angle)
            ay = oy + (half_w * 0.9) * math.sin(angle)
            anode_positions.append([ax, ay, oz + p.mudmat_height_mm + 150.0])

        elements.append({
            "name": "Sacrificial Stand-off Anodes",
            "type": "ANODE_CLUSTER",
            "positions": anode_positions,
            "anode_count": len(anode_positions),
            "single_weight_kg": p.anode_weight_kg,
            "material": "Al-Zn-In Sacrificial Alloy",
            "color": "#94a3b8",  # Silver Zinc Anodes
            "description": f"{p.anode_count}x DNV-RP-B401 stand-off sacrificial anodes ({p.anode_weight_kg:.0f}kg each)",
        })

        return elements
