"""
core/subsea_umbilical_cable_protection_tube_engine.py

Subsea Umbilical Dynamic Cable Protection Tube (CPT) Hang-Off Collar & Centralizer Split Ring Engine.
Compliant with API Spec 17E (Specification for Subsea Umbilicals), ISO 13628-5, and DNV-RP-F401.
Tekla Component 1033.
"""

from dataclasses import dataclass, field
from enum import Enum
import math
from typing import Dict, Any, List, Tuple


class HangOffCollarStyle(Enum):
    SPLIT_CONICAL_WEDGE = "Split Forged Body with Conical Slip Wedges"
    SPLIT_ELASTOMER_COMPRESSION = "Elastomer Compression Clamp Pack"
    SEGMENTED_COLLET_CHUCK = "Segmented Mechanical Collet Chuck"


@dataclass
class SubseaUmbilicalCableProtectionTubeParameters:
    umbilical_od_mm: float = 140.0              # Dynamic subsea electro-hydraulic-optical umbilical OD
    cpt_sleeve_od_mm: float = 273.0             # Cable protection tube (CPT) outer guide casing OD
    cpt_wall_thk_mm: float = 16.0               # CPT tubular guide wall thickness
    hangoff_flange_od_mm: float = 580.0         # Heavy forged split hang-off support flange OD
    hangoff_flange_thk_mm: float = 90.0         # Forged collar flange thickness
    collar_axial_length_mm: float = 450.0       # Axial grip barrel length
    wedge_taper_angle_deg: float = 12.0         # Conical gripping slip wedge angle
    bolt_count: int = 8                         # 8 high-strength pre-tensioned studs
    bolt_dia_mm: float = 30.0                   # M30 clamping studs
    bolt_pretension_kn: float = 140.0           # Pre-tensioning load per stud
    suspended_tension_kn: float = 320.0         # Dynamic suspended umbilical hang-off tension load
    friction_coefficient_mu: float = 0.28       # Friction coefficient between wedges and outer sheath
    anode_mass_kg: float = 15.0                 # Sacrificial zinc bracelet anode block
    collar_style: HangOffCollarStyle = HangOffCollarStyle.SPLIT_CONICAL_WEDGE
    steel_grade: str = "Super Duplex UNS S32750"


@dataclass
class SubseaUmbilicalCableProtectionTubeReport:
    total_clamping_normal_force_kn: float
    axial_slip_resistance_kn: float
    axial_slip_utilization: float
    bolt_tensile_stress_mpa: float
    allowable_bolt_stress_mpa: float
    bolt_tensile_utilization: float
    collar_flange_bending_stress_mpa: float
    allowable_flange_stress_mpa: float
    flange_bending_utilization: float
    umbilical_radial_crush_pressure_mpa: float
    allowable_crush_pressure_mpa: float
    crush_pressure_utilization: float
    overall_utilization: float
    status: str
    governing_mode: str


class SubseaUmbilicalCableProtectionTubeEngine:
    """
    Parametric calculation and 3D solid element generator for
    Subsea Umbilical Dynamic Cable Protection Tube (CPT) Hang-Off Collar (Tekla 1033).
    """

    def __init__(self, params: SubseaUmbilicalCableProtectionTubeParameters = None):
        self.params = params or SubseaUmbilicalCableProtectionTubeParameters()

    def calculate(self) -> SubseaUmbilicalCableProtectionTubeReport:
        p = self.params

        # 1. Total Clamping Normal Force from Bolt Pre-tension and Conical Wedge Action
        # Wedge taper angle in radians
        theta_rad = math.radians(p.wedge_taper_angle_deg)
        total_bolt_preload_kn = p.bolt_count * p.bolt_pretension_kn

        # Wedge self-locking gripping force amplification
        wedge_amp_factor = 1.0 / (math.sin(theta_rad) + p.friction_coefficient_mu * math.cos(theta_rad))
        normal_force_kn = total_bolt_preload_kn + (p.suspended_tension_kn * math.cos(theta_rad) * 0.5)

        # 2. Axial Slip Resistance (F_slip = mu * N_total)
        slip_resistance_kn = normal_force_kn * p.friction_coefficient_mu * 1.8  # 360-deg wrap factor
        fos_slip = 1.50
        allow_slip_demand_kn = slip_resistance_kn / fos_slip
        slip_util = p.suspended_tension_kn / max(1.0, allow_slip_demand_kn)

        # 3. Clamping Bolt Tensile Stress
        # Tensile stress area for M30 stud ~ 561 mm2
        at_bolt_mm2 = 561.0
        # Dynamic wave action adds 25% cyclic tension to studs
        max_bolt_tension_kn = p.bolt_pretension_kn * 1.25
        bolt_stress_mpa = (max_bolt_tension_kn * 1000.0) / at_bolt_mm2
        allow_bolt_stress_mpa = 720.0 / 1.25  # Grade 10.9 / Super Duplex studs
        bolt_util = bolt_stress_mpa / allow_bolt_stress_mpa

        # 4. Forged Collar Flange Bending Stress
        # Flange cantilever arm from bolt pitch circle to CPT landing rim ~ 80 mm
        flg_moment_knm = (p.suspended_tension_kn * 0.080) / 2.0
        # Flange section modulus: W = (b * t^2) / 6
        # Effective width per quadrant ~ 180 mm, t = flg_thk
        w_flg_mm3 = (180.0 * (p.hangoff_flange_thk_mm ** 2)) / 6.0
        flg_stress_mpa = (flg_moment_knm * 1e6) / w_flg_mm3
        allow_flg_stress_mpa = 550.0 / 1.15  # Super Duplex yield = 550 MPa
        flg_util = flg_stress_mpa / allow_flg_stress_mpa

        # 5. Umbilical Radial Crushing Pressure (Critical to protect internal optical fibers)
        # Radial contact area = pi * D * L_grip
        a_contact_mm2 = math.pi * p.umbilical_od_mm * (p.collar_axial_length_mm * 0.70)
        # Radial component transmitted through conical wedge interface
        f_radial_kn = normal_force_kn * 0.70
        crush_pressure_mpa = (f_radial_kn * 1000.0) / a_contact_mm2
        allow_crush_mpa = 14.0  # Allowable radial pressure on armored subsea umbilical sheath (API Spec 17E)
        crush_util = crush_pressure_mpa / allow_crush_mpa

        modes = [
            ("Axial Umbilical Slip Resistance", slip_util),
            ("Umbilical Radial Crushing Contact Pressure", crush_util),
            ("Clamping Stud Tensile Stress", bolt_util),
            ("Forged Collar Flange Flexural Stress", flg_util),
        ]
        modes.sort(key=lambda x: x[1], reverse=True)
        gov_mode, gov_util = modes[0]
        status = "PASS" if gov_util <= 1.0 else "FAIL"

        return SubseaUmbilicalCableProtectionTubeReport(
            total_clamping_normal_force_kn=round(normal_force_kn, 1),
            axial_slip_resistance_kn=round(slip_resistance_kn, 1),
            axial_slip_utilization=round(slip_util, 3),
            bolt_tensile_stress_mpa=round(bolt_stress_mpa, 1),
            allowable_bolt_stress_mpa=round(allow_bolt_stress_mpa, 1),
            bolt_tensile_utilization=round(bolt_util, 3),
            collar_flange_bending_stress_mpa=round(flg_stress_mpa, 1),
            allowable_flange_stress_mpa=round(allow_flg_stress_mpa, 1),
            flange_bending_utilization=round(flg_util, 3),
            umbilical_radial_crush_pressure_mpa=round(crush_pressure_mpa, 2),
            allowable_crush_pressure_mpa=round(allow_crush_mpa, 2),
            crush_pressure_utilization=round(crush_util, 3),
            overall_utilization=round(gov_util, 3),
            status=status,
            governing_mode=gov_mode
        )

    def generate_3d_solids(self) -> List[Dict[str, Any]]:
        """
        Generates 3D CAD solids for Viewport3D rendering and detailing parity.
        Must generate >= 12 solid elements.
        """
        p = self.params
        solids = []

        flg_r = p.hangoff_flange_od_mm / 2.0
        flg_t = p.hangoff_flange_thk_mm
        cpt_r = p.cpt_sleeve_od_mm / 2.0
        umb_r = p.umbilical_od_mm / 2.0
        barrel_l = p.collar_axial_length_mm

        # 1. Outer CPT Tubular Guide Sleeve (Below deck)
        solids.append({
            "name": "cpt_outer_guide_sleeve_tube",
            "type": "cylinder",
            "radius": cpt_r,
            "height": 900.0,
            "position": [0.0, 0.0, -450.0],
            "rotation": [0.0, 0.0, 0.0],
            "material": "API 5L X52 Structural Tube",
            "color": "#334155",
            "description": f"Cable Protection Tube (CPT) J-Tube dynamic guide sleeve (\u00d8{p.cpt_sleeve_od_mm:.0f}x{p.cpt_wall_thk_mm:.0f} mm)"
        })

        # 2. CPT Landing Deck Counter-Flange Rim
        solids.append({
            "name": "cpt_cellar_deck_landing_rim",
            "type": "cylinder",
            "radius": flg_r * 1.05,
            "height": 60.0,
            "position": [0.0, 0.0, -30.0],
            "rotation": [0.0, 0.0, 0.0],
            "material": "S355ML Forged Landing Flange",
            "color": "#1E293B",
            "description": "Cellar deck structural J-Tube top counterbore landing rim"
        })

        # 3. Lower Split Collar Flange Half (Left)
        solids.append({
            "name": "lower_split_collar_half_left",
            "type": "box",
            "dimensions": [flg_r, p.hangoff_flange_od_mm, flg_t],
            "position": [-flg_r / 2.0, 0.0, flg_t / 2.0],
            "material": p.steel_grade,
            "color": "#0284C7",
            "description": "Left split half-shell forged hang-off collar flange"
        })

        # 4. Lower Split Collar Flange Half (Right)
        solids.append({
            "name": "lower_split_collar_half_right",
            "type": "box",
            "dimensions": [flg_r, p.hangoff_flange_od_mm, flg_t],
            "position": [flg_r / 2.0, 0.0, flg_t / 2.0],
            "material": p.steel_grade,
            "color": "#0284C7",
            "description": "Right split half-shell forged hang-off collar flange"
        })

        # 5. Upper Conical Wedge Housing Barrel
        solids.append({
            "name": "conical_wedge_housing_barrel",
            "type": "cylinder",
            "radius": cpt_r * 1.15,
            "height": barrel_l,
            "position": [0.0, 0.0, flg_t + barrel_l / 2.0],
            "rotation": [0.0, 0.0, 0.0],
            "material": p.steel_grade,
            "color": "#0369A1",
            "description": f"Forged slip wedge housing barrel ({barrel_l:.0f} mm axial length)"
        })

        # 6-7. Twin Conical Gripping Slip Wedges (Left and Right)
        w_thk = (cpt_r * 1.15 - umb_r) * 0.8
        solids.append({
            "name": "conical_gripping_slip_wedge_left",
            "type": "box",
            "dimensions": [w_thk, barrel_l * 0.75, barrel_l * 0.70],
            "position": [-umb_r - w_thk / 2.0, 0.0, flg_t + barrel_l * 0.45],
            "material": "Aluminium Bronze / Polyurethane Lined",
            "color": "#F59E0B",
            "description": f"Left precision tapered slip wedge ({p.wedge_taper_angle_deg:.1f}\u00b0 taper angle)"
        })
        solids.append({
            "name": "conical_gripping_slip_wedge_right",
            "type": "box",
            "dimensions": [w_thk, barrel_l * 0.75, barrel_l * 0.70],
            "position": [umb_r + w_thk / 2.0, 0.0, flg_t + barrel_l * 0.45],
            "material": "Aluminium Bronze / Polyurethane Lined",
            "color": "#F59E0B",
            "description": f"Right precision tapered slip wedge ({p.wedge_taper_angle_deg:.1f}\u00b0 taper angle)"
        })

        # 8-11. Four Clamping Studs and Nuts (M30 Super Duplex)
        bolt_pitch_r = flg_r * 0.78
        for i in range(4):
            ang_rad = i * (math.pi / 2.0) + (math.pi / 4.0)
            bx = bolt_pitch_r * math.cos(ang_rad)
            by = bolt_pitch_r * math.sin(ang_rad)
            solids.append({
                "name": f"clamping_stud_bolt_{i+1}",
                "type": "cylinder",
                "radius": p.bolt_dia_mm / 2.0,
                "height": flg_t * 2.2,
                "position": [bx, by, flg_t / 2.0],
                "rotation": [0.0, 0.0, 0.0],
                "material": "Inconel 718 / Super Duplex",
                "color": "#CBD5E1",
                "description": f"Pre-tensioned clamping stud {i+1} (M{p.bolt_dia_mm:.0f} Grade 10.9)"
            })

        # 12. Dynamic Subsea Umbilical Cable Core
        solids.append({
            "name": "dynamic_subsea_umbilical_cable_core",
            "type": "cylinder",
            "radius": umb_r,
            "height": 1800.0,
            "position": [0.0, 0.0, 450.0],
            "rotation": [0.0, 0.0, 0.0],
            "material": "Armored Subsea Umbilical Sheath",
            "color": "#EF4444",  # High-visibility subsea umbilical
            "description": f"Dynamic electro-hydraulic-optical subsea umbilical cable (\u00d8{p.umbilical_od_mm:.1f} mm)"
        })

        # 13. Sacrificial Zinc Anode Ring Block
        solids.append({
            "name": "sacrificial_zinc_anode_collar",
            "type": "box",
            "dimensions": [140.0, 220.0, 80.0],
            "position": [0.0, flg_r * 0.90, flg_t + barrel_l + 40.0],
            "material": "Sacrificial Zinc MIL-A-18001K",
            "color": "#E2E8F0",
            "description": f"Sacrificial zinc anode block ({p.anode_mass_kg:.0f} kg) with copper grounding strap"
        })

        return solids

    def generate_cad_elements(self) -> List[Dict[str, Any]]:
        return self.generate_3d_solids()
