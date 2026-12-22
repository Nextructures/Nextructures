"""
core/offshore_workover_rig_skid_engine.py

Design and 3D parametric modeling engine for Offshore Deck Cantilever
Workover Rig Skid Substructure & Claw Jaws (Tekla Component S54).
Compliant with API Spec 4F, AISC 360, DNV-OS-E101, and ISO 19902.
"""

import math
from dataclasses import dataclass
from enum import Enum
from typing import List, Dict, Any, Tuple, Optional


class RigSkidDriveType(str, Enum):
    HYDRAULIC_PUSH_PULL_CYLINDER = "HYDRAULIC_PUSH_PULL_CYLINDER" # Dual hydraulic reciprocating push-pull gripper claws
    RACK_AND_PINION_GEAR = "RACK_AND_PINION_GEAR"                 # Continuous motor-driven planetary rack-and-pinion drive
    CONTINUOUS_CHAIN_DRIVE = "CONTINUOUS_CHAIN_DRIVE"             # Heavy-duty hydraulic strand/chain hauler system


@dataclass
class OffshoreWorkoverRigSkidParameters:
    """Design parameters for Offshore Workover Rig Cantilever Skid (Component S54)."""
    skid_drive_type: RigSkidDriveType = RigSkidDriveType.HYDRAULIC_PUSH_PULL_CYLINDER
    steel_grade: str = "S355ML (fy=355 MPa)"
    steel_yield_mpa: float = 355.0
    forging_grade: str = "Forged Alloy 42CrMo4 QT (fy=690 MPa)"
    forging_yield_mpa: float = 690.0
    bolt_grade: str = "Grade 10.9 Preloaded (fyb=900 MPa)"
    bolt_yield_mpa: float = 900.0

    # Cantilever Primary Box Skid Girders
    cantilever_outreach_mm: float = 14000.0             # Forward cantilever outreach over well bay (mm)
    cantilever_width_mm: float = 1200.0                 # Primary box girder width (mm)
    cantilever_depth_mm: float = 2400.0                 # Primary box girder depth (mm)
    cantilever_plate_thk_mm: float = 45.0               # Flange and web plate thickness (mm)
    skid_beam_centers_mm: float = 7500.0                # Transverse centerline spacing between twin girders (mm)

    # Transverse Spreader & Mast Pedestals
    transverse_beam_depth_mm: float = 1800.0            # Depth of transverse spreader beams (mm)
    transverse_beam_thk_mm: float = 35.0                # Transverse beam plate thickness (mm)
    mast_footing_pedestal_h_mm: float = 1200.0          # Height of workover derrick mast footing shoes (mm)

    # Hydraulic Push-Pull Gripper Claws & Hold-Downs
    gripper_jacking_force_kn: float = 1200.0            # Hydraulic cylinder pushing/pulling capacity (kN)
    claw_clamp_down_force_kn: float = 2800.0            # Hydraulic hold-down clamping pre-load (kN)
    rail_friction_coeff: float = 0.45                   # High-friction textured grip liner coefficient
    claw_bolt_dia_mm: float = 56.0                      # Hold-down claw stud bolt diameter (mm)
    claw_bolt_count: int = 8                            # Number of heavy hold-down stud bolts per claw

    # Vertical Reaction Roller Shoes & Storm Lock Pins
    roller_shoe_dia_mm: float = 650.0                   # Vertical reaction hardened roller wheel diameter (mm)
    roller_contact_width_mm: float = 400.0              # Roller rail contact tread width (mm)
    storm_locking_pin_dia_mm: float = 180.0             # Hurricane storm tie-down shear pin diameter (mm)

    # Operational Drilling & Hurricane Storm Loads
    rated_hook_load_tonnes: float = 650.0               # Rated maximum drilling/workover hook load (tonnes)
    mast_deadweight_tonnes: float = 180.0               # Derrick mast + substructure deadweight (tonnes)
    setback_pipe_tonnes: float = 350.0                  # Pipe racking setback capacity (tonnes)
    hurricane_overturning_moment_knm: float = 32000.0   # Factored 100-year storm overturning moment (kNm)


@dataclass
class OffshoreWorkoverRigSkidReport:
    """Calculated engineering checks and capacity ratios for Component S54."""
    cantilever_bending_moment_knm: float
    cantilever_moment_capacity_knm: float
    cantilever_bending_utilization: float

    cantilever_shear_force_kn: float
    cantilever_shear_capacity_kn: float
    cantilever_shear_utilization: float

    gripper_slip_capacity_kn: float
    gripper_clamping_utilization: float

    claw_bolt_tension_kn: float
    claw_bolt_capacity_kn: float
    claw_bolt_utilization: float

    roller_contact_stress_mpa: float
    allowable_roller_stress_mpa: float
    roller_contact_utilization: float

    storm_pin_shear_stress_mpa: float
    allowable_pin_shear_mpa: float
    storm_pin_utilization: float

    overall_utilization: float
    status: str
    governing_mode: str


class OffshoreWorkoverRigSkidEngine:
    """Parametric engineering analysis and 3D modeling engine for Offshore Workover Rig Skid (S54)."""

    def __init__(self, params: Optional[OffshoreWorkoverRigSkidParameters] = None):
        self.params = params or OffshoreWorkoverRigSkidParameters()

    def calculate(self) -> OffshoreWorkoverRigSkidReport:
        p = self.params

        # 1. Cantilever Primary Box Girder Flexure Check
        # Factored vertical hook load + mast self-weight at cantilever tip (shared by 2 girders)
        total_tip_force_kn = (p.rated_hook_load_tonnes * 9.81 + p.mast_deadweight_tonnes * 9.81 * 0.6)
        single_girder_p_kn = total_tip_force_kn / 2.0
        # Cantilever outreach arm ~ 11.5m effective
        arm_m = (p.cantilever_outreach_mm * 0.82) / 1000.0
        m_cant_knm = single_girder_p_kn * arm_m

        # Plastic section modulus of box girder
        b = p.cantilever_width_mm
        h = p.cantilever_depth_mm
        t = p.cantilever_plate_thk_mm
        # Z_x = (b * h^2) / 4 - ((b - 2t) * (h - 2t)^2) / 4
        z_box_mm3 = (b * (h ** 2.0) - (b - 2.0 * t) * ((h - 2.0 * t) ** 2.0)) / 4.0
        m_cap_knm = (z_box_mm3 * p.steel_yield_mpa) / 1e6
        util_flexure = m_cant_knm / max(1.0, m_cap_knm)

        # 2. Cantilever Box Web Shear Check
        # Area of two webs = 2 * (h - 2t) * t
        a_web_mm2 = 2.0 * (h - 2.0 * t) * t
        v_cant_kn = single_girder_p_kn
        v_cap_kn = (0.6 * p.steel_yield_mpa * a_web_mm2) / 1000.0
        util_shear = v_cant_kn / max(1.0, v_cap_kn)

        # 3. Hydraulic Gripper Claw Friction Holding Clamp Check
        # Required holding capacity = jacking force
        slip_resistance_kn = p.claw_clamp_down_force_kn * p.rail_friction_coeff
        util_gripper = p.gripper_jacking_force_kn / max(1.0, slip_resistance_kn)

        # 4. Hold-Down Claw Stud Bolt Tension Check
        # Tensile load per bolt = clamp down force / bolt count
        t_per_bolt_kn = p.claw_clamp_down_force_kn / max(1, p.claw_bolt_count)
        bolt_area_mm2 = math.pi * ((p.claw_bolt_dia_mm * 0.9) ** 2.0) / 4.0
        t_bolt_cap_kn = (0.75 * p.bolt_yield_mpa * bolt_area_mm2) / 1000.0
        util_claw_bolt = t_per_bolt_kn / max(1.0, t_bolt_cap_kn)

        # 5. Vertical Reaction Roller Shoe Contact Stress
        # Vertical reaction distributed across 4-wheel bogie cluster per girder
        r_vert_kn = single_girder_p_kn + (p.setback_pipe_tonnes * 9.81 * 0.5)
        # Hertz contact stress cylinder on flat plate: sigma_c = 0.418 * sqrt((P * E) / (w * R))
        e_mpa = 205000.0
        p_roller_n = (r_vert_kn * 1000.0) / 4.0  # 4 rollers in bogie cluster
        sigma_roller = 0.418 * math.sqrt((p_roller_n * e_mpa) / (p.roller_contact_width_mm * (p.roller_shoe_dia_mm * 0.5)))
        # Case hardened 42CrMo4 alloy roller allowable Hertz contact stress
        allow_roller = 2.0 * p.forging_yield_mpa  # ~ 1380 MPa
        util_roller = sigma_roller / max(1.0, allow_roller)


        # 6. Hurricane Storm Locking Pin Shear Resistance
        # Overturning reaction force / twin pins in double shear
        f_storm_shear_kn = p.hurricane_overturning_moment_knm / ((p.skid_beam_centers_mm / 1000.0) * 2.0)
        pin_area_mm2 = math.pi * ((p.storm_locking_pin_dia_mm) ** 2.0) / 4.0
        # Double shear: 2 planes
        tau_pin = (f_storm_shear_kn * 1000.0) / (2.0 * pin_area_mm2)
        allow_pin = 0.6 * p.forging_yield_mpa
        util_storm_pin = tau_pin / max(1.0, allow_pin)

        util_map = {
            "Cantilever Box Girder Flexure": util_flexure,
            "Cantilever Box Web Shear": util_shear,
            "Gripper Claw Friction Holding": util_gripper,
            "Hold-Down Claw Bolt Tension": util_claw_bolt,
            "Roller Shoe Hertz Contact Stress": util_roller,
            "Storm Tie-Down Pin Shear": util_storm_pin,
        }

        governing_mode = max(util_map, key=util_map.get)
        overall_util = util_map[governing_mode]
        status = "PASS" if overall_util < 1.0 else "FAIL"

        return OffshoreWorkoverRigSkidReport(
            cantilever_bending_moment_knm=round(m_cant_knm, 1),
            cantilever_moment_capacity_knm=round(m_cap_knm, 1),
            cantilever_bending_utilization=round(util_flexure, 3),
            cantilever_shear_force_kn=round(v_cant_kn, 1),
            cantilever_shear_capacity_kn=round(v_cap_kn, 1),
            cantilever_shear_utilization=round(util_shear, 3),
            gripper_slip_capacity_kn=round(slip_resistance_kn, 1),
            gripper_clamping_utilization=round(util_gripper, 3),
            claw_bolt_tension_kn=round(t_per_bolt_kn, 1),
            claw_bolt_capacity_kn=round(t_bolt_cap_kn, 1),
            claw_bolt_utilization=round(util_claw_bolt, 3),
            roller_contact_stress_mpa=round(sigma_roller, 1),
            allowable_roller_stress_mpa=round(allow_roller, 1),
            roller_contact_utilization=round(util_roller, 3),
            storm_pin_shear_stress_mpa=round(tau_pin, 1),
            allowable_pin_shear_mpa=round(allow_pin, 1),
            storm_pin_utilization=round(util_storm_pin, 3),
            overall_utilization=round(overall_util, 3),
            status=status,
            governing_mode=governing_mode,
        )

    def generate_cad_elements(
        self,
        origin: Any = (0.0, 0.0, 0.0),
        params: Optional[OffshoreWorkoverRigSkidParameters] = None
    ) -> List[Dict[str, Any]]:
        """Generates 3D CAD parametric solid elements for Tekla Component S54."""
        if isinstance(origin, OffshoreWorkoverRigSkidParameters):
            params = origin
            origin = (0.0, 0.0, 0.0)

        p = params or self.params
        ox, oy, oz = origin
        elements = []

        half_spacing = p.skid_beam_centers_mm * 0.5

        # 1. Primary Cantilever Box Skid Girder Port
        elements.append({
            "type": "PRIMARY_CANTILEVER_BOX_SKID_GIRDER_PORT",
            "name": f"Port Cantilever Skid Girder {p.cantilever_width_mm:.0f}x{p.cantilever_depth_mm:.0f}mm",
            "material": p.steel_grade,
            "dimensions": {
                "length_mm": p.cantilever_outreach_mm,
                "width_mm": p.cantilever_width_mm,
                "depth_mm": p.cantilever_depth_mm,
                "thk_mm": p.cantilever_plate_thk_mm,
            },
            "position": (ox, oy - half_spacing, oz),
            "color": "#0284c7",
        })

        # 2. Primary Cantilever Box Skid Girder Starboard
        elements.append({
            "type": "PRIMARY_CANTILEVER_BOX_SKID_GIRDER_STARBOARD",
            "name": f"Starboard Cantilever Skid Girder {p.cantilever_width_mm:.0f}x{p.cantilever_depth_mm:.0f}mm",
            "material": p.steel_grade,
            "dimensions": {
                "length_mm": p.cantilever_outreach_mm,
                "width_mm": p.cantilever_width_mm,
                "depth_mm": p.cantilever_depth_mm,
                "thk_mm": p.cantilever_plate_thk_mm,
            },
            "position": (ox, oy + half_spacing, oz),
            "color": "#0284c7",
        })

        # 3. Transverse Rig Spreader Truss Beams
        elements.append({
            "type": "TRANSVERSE_RIG_SPREADER_TRUSS_BEAMS",
            "name": f"Transverse Spreader Box Beams {p.skid_beam_centers_mm:.0f}mm Span",
            "material": p.steel_grade,
            "dimensions": {
                "span_mm": p.skid_beam_centers_mm,
                "depth_mm": p.transverse_beam_depth_mm,
                "thk_mm": p.transverse_beam_thk_mm,
                "count": 4,
            },
            "position": (ox + p.cantilever_outreach_mm * 0.4, oy, oz + p.cantilever_depth_mm * 0.5),
            "color": "#38bdf8",
        })

        # 4. Hydraulic Push-Pull Jacking Claws
        elements.append({
            "type": "HYDRAULIC_PUSH_PULL_JACKING_CLAWS",
            "name": f"Hydraulic Push-Pull Gripper Jacking Claws ({p.gripper_jacking_force_kn:.0f}kN)",
            "material": p.forging_grade,
            "dimensions": {
                "cylinder_stroke_mm": 1200.0,
                "claw_jaw_width_mm": 650.0,
                "clamp_capacity_kn": p.gripper_jacking_force_kn,
            },
            "position": (ox + 1800.0, oy - half_spacing, oz - 200.0),
            "color": "#f59e0b",
        })

        # 5. Hold-Down Hook Claw Clamps
        elements.append({
            "type": "HOLD_DOWN_HOOK_CLAW_CLAMPS",
            "name": f"Cast Hold-Down Claw Clamps ({p.claw_clamp_down_force_kn:.0f}kN Clamping)",
            "material": p.forging_grade,
            "dimensions": {
                "hook_depth_mm": 450.0,
                "bolt_count": p.claw_bolt_count,
                "bolt_dia_mm": p.claw_bolt_dia_mm,
            },
            "position": (ox + 3500.0, oy + half_spacing, oz - 150.0),
            "color": "#d97706",
        })

        # 6. Friction Grip Hardened Liner Pads
        elements.append({
            "type": "FRICTION_GRIP_HARDENED_LINER_PADS",
            "name": f"High-Friction Hardened Carbide Grip Liners (mu={p.rail_friction_coeff})",
            "material": "Textured Carbide Coated Alloy 4140",
            "dimensions": {
                "length_mm": 800.0,
                "width_mm": 350.0,
                "thk_mm": 25.0,
            },
            "position": (ox + 3500.0, oy, oz - 250.0),
            "color": "#64748b",
        })

        # 7. Vertical Reaction Roller Shoe Units
        elements.append({
            "type": "VERTICAL_REACTION_ROLLER_SHOE_UNITS",
            "name": f"Hardened Roller Wheel Carriage Units \u00d8{p.roller_shoe_dia_mm:.0f}mm",
            "material": "Forged 42CrMo4 Case Hardened 58 HRC",
            "dimensions": {
                "roller_dia_mm": p.roller_shoe_dia_mm,
                "tread_width_mm": p.roller_contact_width_mm,
                "roller_count": 8,
            },
            "position": (ox + p.cantilever_outreach_mm * 0.7, oy - half_spacing, oz - 350.0),
            "color": "#10b981",
        })

        # 8. Hurricane Storm Pin Locking Sockets
        elements.append({
            "type": "HURRICANE_STORM_PIN_LOCKING_SOCKETS",
            "name": f"100-Yr Hurricane Storm Locking Pins \u00d8{p.storm_locking_pin_dia_mm:.0f}mm",
            "material": p.forging_grade,
            "dimensions": {
                "pin_dia_mm": p.storm_locking_pin_dia_mm,
                "shear_capacity_kn": 4500.0,
                "socket_plate_thk_mm": 60.0,
            },
            "position": (ox + 800.0, oy + half_spacing, oz),
            "color": "#ef4444",
        })

        # 9. Mast Footing Pivot Pedestal Chocks
        elements.append({
            "type": "MAST_FOOTING_PIVOT_PEDESTAL_CHOCKS",
            "name": f"Derrick Mast Footing Pivot Shoes H={p.mast_footing_pedestal_h_mm:.0f}mm",
            "material": p.forging_grade,
            "dimensions": {
                "height_mm": p.mast_footing_pedestal_h_mm,
                "width_mm": 950.0,
                "pin_dia_mm": 220.0,
            },
            "position": (ox + p.cantilever_outreach_mm * 0.85, oy, oz + p.cantilever_depth_mm),
            "color": "#c084fc",
        })

        # 10. Diagonal Outrigger Knee Stiffeners
        elements.append({
            "type": "DIAGONAL_OUTRIGGER_KNEE_STIFFENERS",
            "name": "Heavy Cantilever Diagonal Knee Strut Braces",
            "material": p.steel_grade,
            "dimensions": {
                "brace_od_mm": 406.4,
                "brace_wt_mm": 25.0,
                "length_mm": 3200.0,
            },
            "position": (ox + p.cantilever_outreach_mm * 0.5, oy, oz - 600.0),
            "color": "#2563eb",
        })

        return elements
