"""
core/stacker_luffing_hinge_engine.py

Parametric Radial Stacker & Reclaimer Boom Luffing Pivot Hinge & Slewing Bearing Engine
(Tekla Structures Component 1084 / DIN 22261 / AS 4324.1 / ISO 5049-1 Parity).

Compliant with:
  - DIN 22261: Continuous handling equipment for open cast mines
  - AS 4324.1: Mobile equipment for continuous handling of bulk materials
  - ISO 5049-1: Mobile equipment for continuous handling of bulk materials -- Rules for the design of structures
"""

from __future__ import annotations
import math
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Any, List, Optional, Tuple


class LuffingDriveType(Enum):
    HYDRAULIC_CYLINDERS = "Twin Hydraulic Luffing Cylinders"
    WIRE_ROPE_HOIST = "Winch Drum Wire Rope Luffing Hoist with Mast"
    BALL_SCREW_ACTUATOR = "Heavy Duty Mechanical Screw Jack Actuator"


class BushingType(Enum):
    SPHERICAL_PLAIN_BEARING = "Maintenance-Free Spherical Plain Bearing (Steel-on-PTFE Composite)"
    ALUMINUM_BRONZE_BUSHING = "Cast Aluminum Bronze Bushing with Solid Graphite Plugs"
    GREASE_LUBRICATED_BRONZE = "Centrifugally Cast Phosphor Bronze Bushing with Grease Grooves"


@dataclass
class StackerLuffingHingeParameters:
    """Parametric input parameters for stacker/reclaimer boom luffing pivot hinge."""
    name: str = "STACKER-HINGE-1084"

    # Boom Geometry & Outreach
    boom_length_m: float = 45.0                 # Total boom outreach radius (m)
    boom_width_at_pivot_mm: float = 3000.0      # Lateral spacing between twin luffing hinges (mm)
    luffing_drive: LuffingDriveType = LuffingDriveType.HYDRAULIC_CYLINDERS
    min_luffing_angle_deg: float = -12.0        # Max boom depression angle (deg)
    max_luffing_angle_deg: float = 18.0         # Max boom elevation angle (deg)

    # Luffing Hinge Alloy Pin Details
    pin_diameter_mm: float = 240.0              # Main pivot pin outer diameter (mm)
    pin_length_mm: float = 750.0                # Total pin length through clevis (mm)
    pin_material_grade: str = "42CrMo4-QT"      # High-tensile forged alloy steel (Q&T)
    pin_yield_strength_mpa: float = 750.0       # Yield strength Fy (MPa)
    pin_tensile_strength_mpa: float = 950.0     # Ultimate tensile strength Fu (MPa)

    # Clevis Lug Plates & Bushing (Double Shear)
    bushing_type: BushingType = BushingType.ALUMINUM_BRONZE_BUSHING
    clevis_ear_thk_mm: float = 65.0             # Thickness of outer fork clevis ears (mm)
    center_lug_thk_mm: float = 120.0            # Thickness of pylon center support lug (mm)
    lug_edge_distance_mm: float = 280.0         # Radial edge distance from pin hole center (mm)
    lug_steel_yield_mpa: float = 355.0          # Base structural steel yield Fy (MPa)

    # Mechanical Loads on Pivot Hinge (DIN 22261)
    boom_steel_dead_load_tonnes: float = 65.0   # Structural boom steel weight (tonnes)
    belt_and_machinery_load_tonnes: float = 28.0 # Conveyor, idlers, pulleys, chutes (tonnes)
    material_burden_tonnes: float = 35.0        # Live ore burden on boom belt (tonnes)
    counterweight_load_tonnes: float = 95.0     # Rear ballast / pylon counterweight (tonnes)
    dynamic_wind_moment_knm: float = 8500.0     # Extreme lateral wind overturning moment (kNm)

    # Slewing Ring Interface
    slewing_ring_dia_m: float = 4.20            # 3-row roller slewing ring pitch diameter (m)
    num_slewing_bolts: int = 72                 # Grade 10.9 preloaded slewing bolts
    slewing_bolt_dia_mm: float = 36.0           # M36 bolt diameter (mm)


@dataclass
class StackerLuffingHingeDesignReport:
    """Comprehensive DIN 22261 & AS 4324.1 pivot pin shear, bearing, and clevis tear-out report."""
    parameters: StackerLuffingHingeParameters

    # Factored Hinge Reactions (Double Shear)
    total_vertical_reaction_kn: float
    total_horizontal_reaction_kn: float
    resultant_radial_force_per_hinge_kn: float

    # Alloy Pin Bending & Double Shear Verification
    pin_shear_stress_mpa: float
    pin_allowable_shear_mpa: float
    pin_shear_ok: bool
    pin_bending_moment_knm: float
    pin_bending_stress_mpa: float
    pin_bending_ok: bool

    # Bushing Contact Bearing Stress Check
    bushing_contact_pressure_mpa: float
    bushing_allowable_pressure_mpa: float
    bushing_bearing_ok: bool

    # Clevis Ear Tear-Out & Net Tension
    clevis_tear_out_stress_mpa: float
    clevis_tear_out_allowable_mpa: float
    clevis_tear_out_ok: bool

    # Slewing Bearing Bolt Group Check
    slewing_overturning_moment_knm: float
    max_slewing_bolt_tension_kn: float
    slewing_bolt_capacity_kn: float
    slewing_bolts_ok: bool

    is_overall_ok: bool
    status_summary: str
    design_notes: List[str] = field(default_factory=list)


class StackerLuffingHingeEngine:
    """
    Parametric calculation and CAD primitive layout generator for Stacker/Reclaimer
    Boom Luffing Pivot Hinges & Slewing Rings (Tekla Component 1084 / DIN 22261 Parity).
    """

    def __init__(self, params: Optional[StackerLuffingHingeParameters] = None):
        self.params = params or StackerLuffingHingeParameters()
        self.calculate_design = lambda p=None: StackerLuffingHingeEngine._calc(p or self.params)
        self.generate_scene_elements = lambda p=None: StackerLuffingHingeEngine._scene(p or self.params)

    @classmethod
    def calculate_design(cls, params: StackerLuffingHingeParameters) -> StackerLuffingHingeDesignReport:
        return cls._calc(params)

    @classmethod
    def generate_scene_elements(cls, params: StackerLuffingHingeParameters) -> List[Dict[str, Any]]:
        return cls._scene(params)

    @classmethod
    def _calc(cls, params: StackerLuffingHingeParameters) -> StackerLuffingHingeDesignReport:
        notes: List[str] = []

        # 1. Pivot Reaction Forces (DIN 22261 Load Combination)
        # Total boom gravity = (boom + machinery + ore) * g
        w_boom_kn = (float(params.boom_steel_dead_load_tonnes) +
                     float(params.belt_and_machinery_load_tonnes) +
                     float(params.material_burden_tonnes)) * 9.81
        w_cw_kn = float(params.counterweight_load_tonnes) * 9.81

        # ULS load factor ~ 1.35
        f_vert_tot_kn = 1.35 * (w_boom_kn + w_cw_kn * 0.40)
        # Lateral wind reaction distributed across twin hinges
        m_wind = float(params.dynamic_wind_moment_knm)
        f_horiz_lat_kn = m_wind / max(1.0, float(params.boom_length_m) * 0.50)

        # Resultant radial load per hinge (2 twin hinges carry the load)
        f_vert_per_hinge = f_vert_tot_kn / 2.0
        f_lat_per_hinge = f_horiz_lat_kn / 2.0
        r_resultant_kn = round(math.sqrt(f_vert_per_hinge ** 2 + f_lat_per_hinge ** 2), 1)

        # 2. Alloy Pin Double Shear Check
        d_pin = max(50.0, float(params.pin_diameter_mm))
        a_pin_mm2 = (math.pi * (d_pin ** 2)) / 4.0
        # In double shear: 2 shear planes
        tau_pin_mpa = round((r_resultant_kn * 1000.0) / (2.0 * a_pin_mm2), 1)

        fy_pin = float(params.pin_yield_strength_mpa)
        tau_allow_mpa = round(0.58 * fy_pin / 1.10, 1)  # 0.58 * Fy / gamma_M0
        pin_shear_ok = tau_pin_mpa <= tau_allow_mpa

        if pin_shear_ok:
            notes.append(f"PASS: Pin double shear stress {tau_pin_mpa:.1f} MPa <= allowable {tau_allow_mpa:.1f} MPa")
        else:
            notes.append(f"WARNING: Pin double shear stress {tau_pin_mpa:.1f} MPa exceeds allowable {tau_allow_mpa:.1f} MPa")

        # 3. Alloy Pin Bending Check (Clevis gap loading)
        t_center = float(params.center_lug_thk_mm)
        t_ear = float(params.clevis_ear_thk_mm)
        # Bending lever arm arm = (t_center / 4.0) + (t_ear / 4.0) + 5.0 mm gap
        arm_mm = (t_center / 4.0) + (t_ear / 4.0) + 5.0
        # M_pin = (R / 2) * arm
        m_pin_knm = round((0.5 * r_resultant_kn * arm_mm) * 1e-3, 2)
        # Elastic section modulus W_pin = pi * d^3 / 32
        w_pin_mm3 = (math.pi * (d_pin ** 3)) / 32.0
        sigma_bend_mpa = round((m_pin_knm * 1e6) / w_pin_mm3, 1)

        sigma_bend_allow_mpa = round(0.90 * fy_pin, 1)
        pin_bending_ok = sigma_bend_mpa <= sigma_bend_allow_mpa

        if pin_bending_ok:
            notes.append(f"PASS: Pin flexural stress {sigma_bend_mpa:.1f} MPa <= allowable {sigma_bend_allow_mpa:.1f} MPa")
        else:
            notes.append(f"WARNING: Pin flexural stress {sigma_bend_mpa:.1f} MPa exceeds allowable {sigma_bend_allow_mpa:.1f} MPa")

        # 4. Bushing Projected Contact Bearing Check
        # Projected area A_proj = d_pin * t_center (bearing in center lug)
        a_proj_center_mm2 = d_pin * t_center
        p_bushing_mpa = round((r_resultant_kn * 1000.0) / a_proj_center_mm2, 1)

        # Allowable bearing pressure for aluminum bronze / spherical plain bearing: 85 - 110 MPa
        p_allow_mpa = 95.0
        bushing_bearing_ok = p_bushing_mpa <= p_allow_mpa

        if bushing_bearing_ok:
            notes.append(f"PASS: Bushing contact pressure {p_bushing_mpa:.1f} MPa <= allowable {p_allow_mpa:.1f} MPa")
        else:
            notes.append(f"WARNING: Bushing contact pressure {p_bushing_mpa:.1f} MPa exceeds allowable {p_allow_mpa:.1f} MPa")

        # 5. Clevis Ear Tear-Out Stress Check
        e_edge = max(d_pin, float(params.lug_edge_distance_mm))
        fy_lug = float(params.lug_steel_yield_mpa)
        # Net shear tear-out area for 2 outer ears: 2 * 2 * (e_edge - d_pin/2) * t_ear
        a_tear_mm2 = 4.0 * (e_edge - d_pin / 2.0) * t_ear
        tau_tear_mpa = round((r_resultant_kn * 1000.0) / max(100.0, a_tear_mm2), 1)
        tau_tear_allow_mpa = round(0.50 * fy_lug, 1)
        clevis_tear_out_ok = tau_tear_mpa <= tau_tear_allow_mpa

        if clevis_tear_out_ok:
            notes.append(f"PASS: Clevis tear-out stress {tau_tear_mpa:.1f} MPa <= allowable {tau_tear_allow_mpa:.1f} MPa")
        else:
            notes.append(f"WARNING: Clevis tear-out stress {tau_tear_mpa:.1f} MPa exceeds allowable {tau_tear_allow_mpa:.1f} MPa")

        # 6. Slewing Bearing Bolt Group Check
        # Overturning moment on slewing ring M_ot = W_boom * (L_boom/2) - W_cw * L_cw + M_wind
        m_ot_tot_knm = round(w_boom_kn * (float(params.boom_length_m) * 0.40) + m_wind, 1)
        d_slew = max(2.0, float(params.slewing_ring_dia_m))
        n_slew_bolts = max(12, int(params.num_slewing_bolts))
        # Max bolt tension T_bolt ~ (4 * M_ot) / (N * D_slew) - W_tot / N
        w_tot_grav_kn = w_boom_kn + w_cw_kn
        t_bolt_kn = round(max(0.0, (4.0 * m_ot_tot_knm) / (n_slew_bolts * d_slew) - (w_tot_grav_kn / n_slew_bolts)), 1)

        d_slew_bolt = float(params.slewing_bolt_dia_mm)
        as_bolt = 0.78 * (math.pi * (d_slew_bolt ** 2) / 4.0)
        phi_bolt_tension_kn = round((0.70 * 1000.0 * as_bolt) * 1e-3, 1)  # Grade 10.9 preloaded proof limit
        slewing_bolts_ok = t_bolt_kn <= phi_bolt_tension_kn

        if slewing_bolts_ok:
            notes.append(f"PASS: Slewing bolt tension {t_bolt_kn:.1f} kN <= capacity {phi_bolt_tension_kn:.1f} kN (Grade 10.9)")
        else:
            notes.append(f"WARNING: Slewing bolt tension {t_bolt_kn:.1f} kN exceeds capacity {phi_bolt_tension_kn:.1f} kN")

        is_overall_ok = pin_shear_ok and pin_bending_ok and bushing_bearing_ok and clevis_tear_out_ok and slewing_bolts_ok
        status_summary = "ADEQUATE (PASS)" if is_overall_ok else "REVISE (FAIL)"

        return StackerLuffingHingeDesignReport(
            parameters=params,
            total_vertical_reaction_kn=round(f_vert_tot_kn, 1),
            total_horizontal_reaction_kn=round(f_horiz_lat_kn, 1),
            resultant_radial_force_per_hinge_kn=r_resultant_kn,
            pin_shear_stress_mpa=tau_pin_mpa,
            pin_allowable_shear_mpa=tau_allow_mpa,
            pin_shear_ok=pin_shear_ok,
            pin_bending_moment_knm=m_pin_knm,
            pin_bending_stress_mpa=sigma_bend_mpa,
            pin_bending_ok=pin_bending_ok,
            bushing_contact_pressure_mpa=p_bushing_mpa,
            bushing_allowable_pressure_mpa=p_allow_mpa,
            bushing_bearing_ok=bushing_bearing_ok,
            clevis_tear_out_stress_mpa=tau_tear_mpa,
            clevis_tear_out_allowable_mpa=tau_tear_allow_mpa,
            clevis_tear_out_ok=clevis_tear_out_ok,
            slewing_overturning_moment_knm=m_ot_tot_knm,
            max_slewing_bolt_tension_kn=t_bolt_kn,
            slewing_bolt_capacity_kn=phi_bolt_tension_kn,
            slewing_bolts_ok=slewing_bolts_ok,
            is_overall_ok=is_overall_ok,
            status_summary=status_summary,
            design_notes=notes,
        )

    @classmethod
    def _scene(cls, params: StackerLuffingHingeParameters) -> List[Dict[str, Any]]:
        elements: List[Dict[str, Any]] = []

        spacing_hinges = float(params.boom_width_at_pivot_mm) * 1e-3
        y_left = -spacing_hinges / 2.0
        y_right = spacing_hinges / 2.0
        d_pin = float(params.pin_diameter_mm) * 1e-3
        l_pin = float(params.pin_length_mm) * 1e-3
        d_slew = float(params.slewing_ring_dia_m)

        # 1. Base Slewing Bearing Raceway & Pedestal
        elements.append({
            "part": "SLEWING_BEARING_RING",
            "type": "CircularSlewingRaceway",
            "diameter_m": d_slew,
            "height_m": 0.45,
            "position": (0.0, 0.0, 0.45),
            "bolt_count": params.num_slewing_bolts,
            "color": "#34495E",
        })
        elements.append({
            "part": "SLEWING_PEDESTAL_CYLINDER",
            "type": "CylinderPedestal",
            "diameter_m": d_slew * 1.05,
            "height_m": 1.20,
            "position": (0.0, 0.0, 0.0),
            "color": "#2C3E50",
        })

        # 2. Twin Luffing Hinge Assemblies (Left & Right)
        for side_name, py in [("LEFT", y_left), ("RIGHT", y_right)]:
            # Heavy Alloy Pin
            elements.append({
                "part": f"LUFFING_PIN_{side_name}",
                "type": "AlloyForgedPin",
                "diameter_mm": params.pin_diameter_mm,
                "length_mm": params.pin_length_mm,
                "position": (0.0, py, 2.80),
                "material": params.pin_material_grade,
                "color": "#E67E22",
            })

            # Center Pylon Lug Plate
            elements.append({
                "part": f"PYLON_CENTER_LUG_{side_name}",
                "type": "HeavyLugPlate",
                "thickness_mm": params.center_lug_thk_mm,
                "pin_hole_dia_mm": params.pin_diameter_mm,
                "position": (0.0, py, 2.80),
                "color": "#2980B9",
            })

            # Boom Clevis Fork Ears (Inner & Outer)
            elements.append({
                "part": f"BOOM_CLEVIS_EAR_INNER_{side_name}",
                "type": "ClevisForkEar",
                "thickness_mm": params.clevis_ear_thk_mm,
                "position": (0.0, py - 0.12, 2.80),
                "color": "#1F618D",
            })
            elements.append({
                "part": f"BOOM_CLEVIS_EAR_OUTER_{side_name}",
                "type": "ClevisForkEar",
                "thickness_mm": params.clevis_ear_thk_mm,
                "position": (0.0, py + 0.12, 2.80),
                "color": "#1F618D",
            })

            # Self-lubricating Bushing
            elements.append({
                "part": f"BRONZE_BUSHING_{side_name}",
                "type": "BushingSleeve",
                "inner_dia_mm": params.pin_diameter_mm,
                "position": (0.0, py, 2.80),
                "material": params.bushing_type.value,
                "color": "#F1C40F",
            })

        # 3. Luffing Hydraulic Cylinders / Actuator Anchor Points
        elements.append({
            "part": "HYDRAULIC_LUFFING_CYLINDER_LEFT",
            "type": "HydraulicCylinderBar",
            "start": (-1.80, y_left, 1.20),
            "end": (3.50, y_left, 3.80),
            "bore_dia_mm": 320.0,
            "color": "#C0392B",
        })
        elements.append({
            "part": "HYDRAULIC_LUFFING_CYLINDER_RIGHT",
            "type": "HydraulicCylinderBar",
            "start": (-1.80, y_right, 1.20),
            "end": (3.50, y_right, 3.80),
            "bore_dia_mm": 320.0,
            "color": "#C0392B",
        })

        return elements
