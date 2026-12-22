"""
core/offshore_fowt_tether_tensioner_engine.py

Design and 3D parametric modeling engine for Floating Offshore Wind Turbine (FOWT)
Substructure Tether Tensioner Porch & Fairlead Stopper Assembly (Tekla Component 1054).
Compliant with DNV-ST-0119, IEC 61400-3-2, ABS FOWI, and ISO 19904-1.
"""

import math
from dataclasses import dataclass
from enum import Enum
from typing import List, Dict, Any, Tuple, Optional


class FowtTetherType(str, Enum):
    TAUT_SYNTHETIC_POLYESTER = "TAUT_SYNTHETIC_POLYESTER"         # Taut mooring with synthetic polyester fiber rope
    SEMI_TAUT_STEEL_WIRE_ROPE = "SEMI_TAUT_STEEL_WIRE_ROPE"       # Semi-taut spiral strand / locked coil steel wire rope
    CATENARY_STUDLESS_CHAIN = "CATENARY_STUDLESS_CHAIN"           # High-grade R4/R5 studless offshore mooring chain


@dataclass
class OffshoreFowtTetherTensionerParameters:
    """Design parameters for FOWT Tether Tensioner Porch (Component 1054)."""
    tether_type: FowtTetherType = FowtTetherType.TAUT_SYNTHETIC_POLYESTER
    steel_grade: str = "S460ML / NV-E460 High-Strength (fy=460 MPa)"
    steel_yield_mpa: float = 460.0
    cast_grade: str = "Cast GS-20Mn5 QT (fy=300 MPa)"
    cast_yield_mpa: float = 300.0
    pin_grade: str = "Forged Alloy 34CrNiMo6 QT (fy=800 MPa)"
    pin_yield_mpa: float = 800.0

    # FOWT Column Hull Interface
    fowt_column_od_mm: float = 12000.0                  # Floating wind column hull outer diameter (mm)
    hull_shell_thk_mm: float = 35.0                     # Hull outer plating thickness (mm)
    backing_doubler_thk_mm: float = 60.0                # Curved hull backing doubler wrapper plate thk (mm)
    backing_doubler_height_mm: float = 4200.0           # Backing doubler axial contact height (mm)

    # Cantilevered Porch Box Girder Geometry
    porch_length_mm: float = 3600.0                     # Outward cantilever outreach from column wall (mm)
    porch_width_mm: float = 2400.0                      # Transverse porch width (mm)
    porch_height_mm: float = 1600.0                     # Porch box girder vertical height (mm)
    porch_flange_thk_mm: float = 50.0                   # Top and bottom heavy flange plate thickness (mm)
    porch_web_thk_mm: float = 35.0                      # Side web plate thickness (mm)

    # Design Mooring Loads & Dynamic Heave
    mooring_design_tension_kn: float = 8500.0           # Maximum 50-year storm dynamic line tension (kN)
    tether_inclination_deg: float = 35.0                # Mooring line downward angle from horizontal (deg)
    dynamic_fatigue_factor: float = 1.35                # Cyclic wave fatigue amplification factor

    # Fairlead Sheave / Hawse Wheel Housing & Trunnion Pin
    fairlead_wheel_dia_mm: float = 900.0                # Fairlead turning sheave wheel diameter (mm)
    trunnion_pin_dia_mm: float = 240.0                  # Fairlead articulated trunnion pin diameter (mm)
    gimbal_flex_bearing_angle_deg: float = 8.0          # Spherical elastomeric flex-bearing swivel angle (deg)

    # Internal Vertical Shear Transfer Diaphragms
    diaphragm_plate_count: int = 4                      # Internal vertical stiffening diaphragm plates
    diaphragm_plate_thk_mm: float = 35.0                # Internal diaphragm plate thickness (mm)

    # Anti-Torque Shear Keys & Foundation Blocks
    shear_key_width_mm: float = 150.0                   # Welded hull shear key width (mm)
    shear_key_thk_mm: float = 40.0                      # Shear key plate thickness (mm)

    # Cathodic Protection
    anode_count: int = 18                               # Sacrificial galvanic zinc/aluminum anode blocks
    anode_mass_kg: float = 50.0                         # Individual anode ingot mass (kg)


@dataclass
class OffshoreFowtTetherTensionerReport:
    """Calculated engineering checks and capacity ratios for Component 1054."""
    factored_line_tension_kn: float

    porch_flange_bending_stress_mpa: float
    allowable_flange_stress_mpa: float
    porch_bending_utilization: float

    porch_web_shear_stress_mpa: float
    allowable_web_shear_mpa: float
    porch_shear_utilization: float

    trunnion_pin_shear_stress_mpa: float
    allowable_pin_shear_mpa: float
    trunnion_pin_utilization: float

    hull_backing_doubler_stress_mpa: float
    allowable_hull_stress_mpa: float
    hull_doubler_utilization: float

    shear_key_bearing_stress_mpa: float
    allowable_shear_key_bearing_mpa: float
    shear_key_utilization: float

    overall_utilization: float
    status: str
    governing_mode: str


class OffshoreFowtTetherTensionerEngine:
    """Parametric engineering analysis and 3D modeling engine for FOWT Tether Tensioner (1054)."""

    def __init__(self, params: Optional[OffshoreFowtTetherTensionerParameters] = None):
        self.params = params or OffshoreFowtTetherTensionerParameters()

    def calculate(self) -> OffshoreFowtTetherTensionerReport:
        p = self.params

        # 1. Factored Storm Dynamic Tension (DNV-ST-0119 / IEC 61400-3-2)
        f_tension_kn = p.mooring_design_tension_kn * p.dynamic_fatigue_factor
        theta_rad = math.radians(max(15.0, p.tether_inclination_deg))
        # Component forces: F_v = F * sin(theta), F_h = F * cos(theta)
        f_v_kn = f_tension_kn * math.sin(theta_rad)
        f_h_kn = f_tension_kn * math.cos(theta_rad)

        # 2. Cantilevered Porch Box Girder Bending Under Vertical + Pull Load
        # Moment at hull face: M = F_v * L_porch + F_h * (H_porch / 2)
        l_cant_m = p.porch_length_mm / 1000.0
        h_cant_m = p.porch_height_mm / 1000.0
        m_root_knm = (f_v_kn * l_cant_m) + (f_h_kn * (h_cant_m * 0.5))

        # Box girder section modulus: W_el = (B * H^3 - b * h^3) / (6 * H)
        B = p.porch_width_mm
        H = p.porch_height_mm
        tf = p.porch_flange_thk_mm
        tw = p.porch_web_thk_mm
        b = max(1.0, B - 2.0 * tw)
        h = max(1.0, H - 2.0 * tf)
        w_box_mm3 = (B * (H ** 3) - b * (h ** 3)) / (6.0 * H)
        sigma_porch = (m_root_knm * 1.0e6) / max(1.0, w_box_mm3)
        allowable_flange = p.steel_yield_mpa * 0.85
        bending_util = sigma_porch / max(1.0, allowable_flange)

        # 3. Porch Web Shear Stress
        a_webs_mm2 = 2.0 * p.porch_height_mm * p.porch_web_thk_mm
        tau_porch = (f_v_kn * 1000.0) / max(1.0, a_webs_mm2)
        allowable_web = (p.steel_yield_mpa / math.sqrt(3.0)) * 0.80
        shear_util = tau_porch / max(1.0, allowable_web)

        # 4. Trunnion Hinge Pin Double Shear Stress
        # 2 shear planes: A_pin = 2 * (pi * D_pin^2 / 4)
        a_pin_mm2 = 2.0 * (math.pi * (p.trunnion_pin_dia_mm ** 2) / 4.0)
        tau_pin = (f_tension_kn * 1000.0) / max(1.0, a_pin_mm2)
        allowable_pin = (p.pin_yield_mpa / math.sqrt(3.0)) * 0.75
        pin_util = tau_pin / max(1.0, allowable_pin)

        # 5. Column Shell & Backing Doubler Wrapper Stress
        # Concentrated pull distributed over doubler height: A_eff = H_doubler * (t_hull + t_doubler)
        t_total_doubler = p.hull_shell_thk_mm + p.backing_doubler_thk_mm
        a_doubler_mm2 = p.backing_doubler_height_mm * t_total_doubler
        sigma_doubler = (f_tension_kn * 1000.0) / max(1.0, a_doubler_mm2)
        allowable_doubler = p.steel_yield_mpa * 0.75
        doubler_util = sigma_doubler / max(1.0, allowable_doubler)

        # 6. Anti-Torque Shear Key Bearing Stress
        # Total shear key bearing area
        a_keys_mm2 = (p.shear_key_width_mm * p.shear_key_thk_mm) * 4.0
        sigma_keys = (f_h_kn * 1000.0) / max(1.0, a_keys_mm2)
        allowable_keys = p.steel_yield_mpa * 0.90
        keys_util = sigma_keys / max(1.0, allowable_keys)

        utils = {
            "Porch Box Girder Bending": bending_util,
            "Porch Side Web Shear": shear_util,
            "Trunnion Pin Double Shear": pin_util,
            "Hull Backing Doubler Tension": doubler_util,
            "Shear Key Lateral Bearing": keys_util,
        }
        governing_mode = max(utils, key=utils.get)
        max_util = utils[governing_mode]
        status = "PASS" if max_util <= 1.0 else "FAIL"

        return OffshoreFowtTetherTensionerReport(
            factored_line_tension_kn=f_tension_kn,
            porch_flange_bending_stress_mpa=sigma_porch,
            allowable_flange_stress_mpa=allowable_flange,
            porch_bending_utilization=bending_util,
            porch_web_shear_stress_mpa=tau_porch,
            allowable_web_shear_mpa=allowable_web,
            porch_shear_utilization=shear_util,
            trunnion_pin_shear_stress_mpa=tau_pin,
            allowable_pin_shear_mpa=allowable_pin,
            trunnion_pin_utilization=pin_util,
            hull_backing_doubler_stress_mpa=sigma_doubler,
            allowable_hull_stress_mpa=allowable_doubler,
            hull_doubler_utilization=doubler_util,
            shear_key_bearing_stress_mpa=sigma_keys,
            allowable_shear_key_bearing_mpa=allowable_keys,
            shear_key_utilization=keys_util,
            overall_utilization=max_util,
            status=status,
            governing_mode=governing_mode,
        )

    def generate_cad_elements(
        self,
        origin: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        custom_params: Optional[OffshoreFowtTetherTensionerParameters] = None
    ) -> List[Dict[str, Any]]:
        p = custom_params or self.params
        ox, oy, oz = origin
        elements: List[Dict[str, Any]] = []

        # 1. Cantilevered Heavy Porch Box Girder
        elements.append({
            "type": "CANTILEVERED_PORCH_BOX_GIRDER",
            "name": f"FOWT Tensioner Porch Box Girder ({p.porch_length_mm:.0f}x{p.porch_width_mm:.0f}x{p.porch_height_mm:.0f}mm, t={p.porch_flange_thk_mm:.0f}mm)",
            "material": p.steel_grade,
            "dimensions": {
                "length_mm": p.porch_length_mm,
                "width_mm": p.porch_width_mm,
                "height_mm": p.porch_height_mm,
                "flange_thk_mm": p.porch_flange_thk_mm,
                "web_thk_mm": p.porch_web_thk_mm,
            },
            "position": (ox + p.porch_length_mm * 0.5, oy, oz),
            "color": "#0284c7",
        })

        # 2. Curved Hull Shell Backing Doubler Wrapper Plate
        elements.append({
            "type": "CURVED_HULL_BACKING_DOUBLER",
            "name": f"Column Shell Curved Doubler Wrapper Plate (t={p.backing_doubler_thk_mm:.0f}mm NV-E460, H={p.backing_doubler_height_mm:.0f}mm)",
            "material": p.steel_grade,
            "dimensions": {
                "outer_dia_mm": p.fowt_column_od_mm,
                "thk_mm": p.backing_doubler_thk_mm,
                "height_mm": p.backing_doubler_height_mm,
                "arc_width_mm": p.porch_width_mm + 1200.0,
            },
            "position": (ox, oy, oz),
            "color": "#1e3a8a",
        })

        # 3. Fairlead Turning Hawse Wheel / Sheave Housing
        elements.append({
            "type": "FAIRLEAD_TURNING_WHEEL_HOUSING",
            "name": f"Pivoting Fairlead Sheave Wheel \u00d8{p.fairlead_wheel_dia_mm:.0f}mm (Pin \u00d8{p.trunnion_pin_dia_mm:.0f}mm 34CrNiMo6)",
            "material": p.cast_grade,
            "dimensions": {
                "wheel_dia_mm": p.fairlead_wheel_dia_mm,
                "pin_dia_mm": p.trunnion_pin_dia_mm,
                "housing_width_mm": p.porch_width_mm * 0.70,
            },
            "position": (ox + p.porch_length_mm, oy, oz),
            "color": "#f59e0b",
        })

        # 4. Forged Alloy Articulated Trunnion Hinge Pin
        elements.append({
            "type": "ALLOY_TRUNNION_HINGE_PIN",
            "name": f"Heavy Forged Alloy Trunnion Pin \u00d8{p.trunnion_pin_dia_mm:.0f}mm (Double Shear)",
            "material": p.pin_grade,
            "dimensions": {
                "diameter_mm": p.trunnion_pin_dia_mm,
                "length_mm": p.porch_width_mm * 0.85,
            },
            "position": (ox + p.porch_length_mm, oy, oz),
            "color": "#64748b",
        })

        # 5. Cast Steel Load Spreader Collar Flange
        elements.append({
            "type": "LOAD_SPREADER_COLLAR_FLANGE",
            "name": "Cast Steel Mooring Load Spreader Collar Transition Hub",
            "material": p.cast_grade,
            "dimensions": {
                "outer_width_mm": p.porch_width_mm * 0.80,
                "thk_mm": 75.0,
            },
            "position": (ox + p.porch_length_mm * 0.85, oy, oz),
            "color": "#ef4444",
        })

        # 6. Spherical Elastomeric Gimbal Swivel Flex-Bearing Seat
        elements.append({
            "type": "SPHERICAL_GIMBAL_FLEX_BEARING",
            "name": f"Spherical Elastomeric Flex-Bearing Gimbal Seat (\u00b1{p.gimbal_flex_bearing_angle_deg:.0f}\u00b0 Articulation)",
            "material": "Laminated Neoprene & Stainless Shims (60 Shore A)",
            "dimensions": {
                "diameter_mm": 650.0,
                "swivel_deg": p.gimbal_flex_bearing_angle_deg,
                "height_mm": 220.0,
            },
            "position": (ox + p.porch_length_mm * 0.70, oy, oz),
            "color": "#10b981",
        })

        # 7. Internal Vertical Shear Transfer Diaphragm Plates
        elements.append({
            "type": "INTERNAL_VERTICAL_SHEAR_DIAPHRAGMS",
            "name": f"Internal Vertical Shear Stiffening Diaphragms ({p.diaphragm_plate_count}x Webs t={p.diaphragm_plate_thk_mm:.0f}mm)",
            "material": p.steel_grade,
            "dimensions": {
                "count": p.diaphragm_plate_count,
                "thk_mm": p.diaphragm_plate_thk_mm,
                "height_mm": p.porch_height_mm - 100.0,
            },
            "position": (ox + p.porch_length_mm * 0.45, oy, oz),
            "color": "#0369a1",
        })

        # 8. Welded Anti-Torque Hull Shear Keys & Reaction Blocks
        elements.append({
            "type": "WELDED_ANTI_TORQUE_SHEAR_KEYS",
            "name": f"Heavy Anti-Torque Foundation Shear Keys (4x {p.shear_key_width_mm:.0f}x{p.shear_key_width_mm:.0f}x{p.shear_key_thk_mm:.0f}mm)",
            "material": p.steel_grade,
            "dimensions": {
                "width_mm": p.shear_key_width_mm,
                "thk_mm": p.shear_key_thk_mm,
                "count": 4,
            },
            "position": (ox + 50.0, oy, oz + p.porch_height_mm * 0.40),
            "color": "#ea580c",
        })

        # 9. Subsea Acoustic Tension Sensor Instrumentation Brackets
        elements.append({
            "type": "ACOUSTIC_TENSION_SENSOR_BRACKETS",
            "name": "Subsea Acoustic Mooring Tension Load Cell Sensor Mounting Brackets",
            "material": "Super Duplex Stainless UNS S32750",
            "dimensions": {
                "bracket_length_mm": 400.0,
                "sensor_dia_mm": 120.0,
            },
            "position": (ox + p.porch_length_mm * 0.95, oy - 450.0, oz + 200.0),
            "color": "#a855f7",
        })

        # 10. Hydraulic Pull-In Jacking Guide Shroud Frame
        elements.append({
            "type": "HYDRAULIC_PULLIN_JACKING_SHROUD",
            "name": "Hydraulic Pull-In Jacking Wire Guide Shroud & Stop Collar",
            "material": p.steel_grade,
            "dimensions": {
                "width_mm": 800.0,
                "length_mm": 1200.0,
                "height_mm": 600.0,
            },
            "position": (ox + p.porch_length_mm * 0.50, oy, oz + p.porch_height_mm * 0.50 + 200.0),
            "color": "#eab308",
        })

        # 11. Sacrificial Zinc Anode Ingot Block Clusters
        elements.append({
            "type": "SACRIFICIAL_ZINC_ANODE_CLUSTERS",
            "name": f"Cathodic Protection Sacrificial Zinc Anode Cluster ({p.anode_count}x {p.anode_mass_kg:.0f}kg Blocks)",
            "material": "High-Purity Zinc Mil-A-18001K",
            "dimensions": {
                "count": p.anode_count,
                "unit_mass_kg": p.anode_mass_kg,
                "length_mm": 500.0,
            },
            "position": (ox + p.porch_length_mm * 0.25, oy, oz - p.porch_height_mm * 0.50 - 150.0),
            "color": "#e2e8f0",
        })

        return elements
