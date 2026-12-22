"""
core/offshore_internal_turret_mooring_engine.py

Design and 3D parametric modeling engine for FPSO Internal Turret Mooring
Bearing Collar & Support Ring Girder (Tekla Component 1065).
Compliant with ABS Rules for Floating Production Installations, DNV-RU-SHIP Pt.3 Ch.3,
API RP 2SK, ISO 19904-1, and DNV-RP-B401.
"""

import math
from dataclasses import dataclass
from enum import Enum
from typing import List, Dict, Any, Tuple, Optional


class TurretMooringPattern(str, Enum):
    BOGIE_ROLLER_BEARING = "BOGIE_ROLLER_BEARING"       # Multi-wheel articulated bogie roller bearing track
    SEGMENTED_SLIDE_PAD = "SEGMENTED_SLIDE_PAD"         # Self-lubricating bronze/elastomeric slide pad bearing
    HYBRID_ROLLER_PAD = "HYBRID_ROLLER_PAD"             # Combined upper axial roller + lower radial slide collar


@dataclass
class OffshoreInternalTurretMooringParameters:
    """Design parameters for FPSO Internal Turret Mooring Collar (Component 1065)."""
    turret_pattern: TurretMooringPattern = TurretMooringPattern.BOGIE_ROLLER_BEARING
    steel_grade: str = "S355ML (fy=355 MPa)"
    steel_yield_mpa: float = 355.0
    forging_grade: str = "Forged Alloy 42CrMo4 QT (fy=690 MPa)"
    forging_yield_mpa: float = 690.0

    # Moonpool Turret Well Cylinder
    moonpool_diameter_mm: float = 14000.0               # Internal clear diameter of moonpool well (mm)
    moonpool_height_mm: float = 18000.0                 # Hull depth from keel to forecastle deck (mm)
    moonpool_wall_thk_mm: float = 50.0                  # Moonpool heavy cylindrical shell thickness (mm)

    # Upper Bogie Bearing Support Ring Box Girder
    upper_ring_width_mm: float = 2200.0                 # Width of ring box girder (mm)
    upper_ring_height_mm: float = 2500.0                # Depth of ring box girder (mm)
    upper_ring_thk_mm: float = 60.0                     # Flange/web plate thickness of ring girder (mm)
    bogie_track_radius_mm: float = 7800.0               # Centerline radius of bogie bearing track (mm)

    # Bearing Units (Bogie Rollers / Slide Pads)
    bogie_bearing_count: int = 12                       # Number of circumferential bogie bearing units
    bogie_roller_width_mm: float = 500.0                # Roller track contact width (mm)
    bogie_roller_dia_mm: float = 900.0                  # Bogie wheel diameter (mm)
    lower_slide_bearing_h_mm: float = 1600.0            # Height of lower radial slide bearing collar (mm)

    # Structural Radial Diaphragms & Hawse Pipes
    radial_diaphragm_count: int = 24                    # Number of radial vertical web diaphragms (every 15\u00b0)
    radial_diaphragm_thk_mm: float = 35.0               # Radial diaphragm plate thickness (mm)
    chain_hawse_pipe_od_mm: float = 750.0               # 9-leg / 12-leg mooring chain hawse pipe OD (mm)
    chain_hawse_wt_mm: float = 32.0                     # Hawse pipe wall thickness (mm)
    chain_hawse_count: int = 9                          # Total mooring legs (e.g. 3 bundles of 3)
    umbilical_i_tube_dia_mm: float = 450.0              # Dynamic riser / umbilical I-tube sleeve dia (mm)
    umbilical_i_tube_count: int = 6                     # Number of production & control umbilical guides

    # 100-Year Extreme Storm Metocean Mooring Loads
    horizontal_storm_mooring_kn: float = 22000.0        # Factored peak horizontal mooring storm pull (kN)
    vertical_mooring_down_kn: float = 15000.0           # Factored vertical downward pretension + ballast (kN)
    design_life_years: float = 25.0                     # Operational design life (years)


@dataclass
class OffshoreInternalTurretMooringReport:
    """Calculated engineering checks and capacity ratios for Component 1065."""
    bogie_radial_load_kn: float
    bogie_hertz_stress_mpa: float
    allowable_hertz_mpa: float
    bogie_hertz_utilization: float

    ring_bending_moment_knm: float
    ring_moment_capacity_knm: float
    ring_bending_utilization: float

    moonpool_shear_stress_mpa: float
    allowable_shear_mpa: float
    moonpool_shear_utilization: float

    diaphragm_crushing_stress_mpa: float
    allowable_diaphragm_mpa: float
    diaphragm_utilization: float

    hawse_tensile_stress_mpa: float
    allowable_hawse_mpa: float
    hawse_utilization: float

    overall_utilization: float
    status: str
    governing_mode: str


class OffshoreInternalTurretMooringEngine:
    """Engineering calculation and 3D solid element generator for Turret Mooring Collar (1065)."""

    def __init__(self, params: Optional[OffshoreInternalTurretMooringParameters] = None):
        self.params = params or OffshoreInternalTurretMooringParameters()

    def calculate(self, params: Optional[OffshoreInternalTurretMooringParameters] = None) -> OffshoreInternalTurretMooringReport:
        """Evaluates bogie contact stress, ring box flexure, moonpool shear, and diaphragm web buckling."""
        p = params or self.params

        # 1. Upper Bogie Bearing Radial Load & Hertzian Contact Stress (ABS / ISO 19904-1)
        # Cosine load distribution around circumference: peak unit load = 2 * H_total / N_units
        bogie_load_kn = (2.0 * p.horizontal_storm_mooring_kn) / max(1, p.bogie_bearing_count)
        bogie_load_n = bogie_load_kn * 1000.0
        # Hertz line contact stress formula for cylinder on flat track
        r_roller_mm = p.bogie_roller_dia_mm * 0.5
        l_contact_mm = p.bogie_roller_width_mm
        e_modulus_mpa = 205000.0  # Steel Young's Modulus
        # Peak Hertzian pressure: p_0 = sqrt( (F * E) / (pi * (1 - nu^2) * R * L) )
        hertz_stress_mpa = 0.418 * math.sqrt((bogie_load_n * e_modulus_mpa) / (r_roller_mm * l_contact_mm))
        allowable_hertz_mpa = 1.35 * p.forging_yield_mpa  # High-strength forged alloy allowable contact stress
        u_bogie = hertz_stress_mpa / max(1.0, allowable_hertz_mpa)

        # 2. Ring Box Girder Circumferential Bending & Torsion (Timoshenko Ring Theory)
        r_ring_m = p.bogie_track_radius_mm / 1000.0
        ring_moment_knm = (p.horizontal_storm_mooring_kn * r_ring_m) / (4.0 * math.pi)
        bw = p.upper_ring_width_mm
        bh = p.upper_ring_height_mm
        t_box = p.upper_ring_thk_mm
        bw_in = max(10.0, bw - 2.0 * t_box)
        bh_in = max(10.0, bh - 2.0 * t_box)
        w_pl_mm3 = (bw * (bh ** 2) / 4.0) - (bw_in * (bh_in ** 2) / 4.0)
        ring_capacity_knm = (w_pl_mm3 * p.steel_yield_mpa / 1.05) / 1.0e6
        u_ring = ring_moment_knm / max(1.0, ring_capacity_knm)

        # 3. Moonpool Turret Well Shell Transverse Shear (API RP 2A / DNV-RU-SHIP)
        r_shell_mm = p.moonpool_diameter_mm * 0.5
        area_shear_mm2 = math.pi * r_shell_mm * p.moonpool_wall_thk_mm
        moonpool_shear_mpa = (p.horizontal_storm_mooring_kn * 1000.0) / max(1.0, area_shear_mm2)
        allowable_shear_mpa = p.steel_yield_mpa / (math.sqrt(3.0) * 1.15)
        u_shear = moonpool_shear_mpa / max(1.0, allowable_shear_mpa)

        # 4. Radial Diaphragm Web Crushing / Buckling under Bogie Support
        b_eff_mm = 1200.0
        diaphragm_stress_mpa = (bogie_load_n) / max(1.0, (b_eff_mm * p.radial_diaphragm_thk_mm))
        chi_buckle = 0.85
        allowable_diaphragm_mpa = (chi_buckle * p.steel_yield_mpa) / 1.10
        u_diaphragm = diaphragm_stress_mpa / max(1.0, allowable_diaphragm_mpa)

        # 5. Chain Hawse Pipe Conduits Local Tension (API RP 2SK)
        line_pull_kn = p.horizontal_storm_mooring_kn / max(1, p.chain_hawse_count)
        hawse_area_mm2 = math.pi * (p.chain_hawse_pipe_od_mm - p.chain_hawse_wt_mm) * p.chain_hawse_wt_mm
        hawse_stress_mpa = (line_pull_kn * 1000.0) / max(1.0, hawse_area_mm2)
        allowable_hawse_mpa = p.steel_yield_mpa / 1.10
        u_hawse = hawse_stress_mpa / max(1.0, allowable_hawse_mpa)

        utils = {
            "Upper Bogie Contact Hertzian Stress": u_bogie,
            "Ring Box Girder Circumferential Flexure": u_ring,
            "Moonpool Shell Transverse Shear": u_shear,
            "Radial Diaphragm Web Crushing": u_diaphragm,
            "Chain Hawse Pipe Conduits Tension": u_hawse,
        }
        gov_mode = max(utils, key=utils.get)
        ov_util = utils[gov_mode]
        status = "PASS" if ov_util <= 1.00 else "FAIL"

        return OffshoreInternalTurretMooringReport(
            bogie_radial_load_kn=bogie_load_kn,
            bogie_hertz_stress_mpa=hertz_stress_mpa,
            allowable_hertz_mpa=allowable_hertz_mpa,
            bogie_hertz_utilization=u_bogie,
            ring_bending_moment_knm=ring_moment_knm,
            ring_moment_capacity_knm=ring_capacity_knm,
            ring_bending_utilization=u_ring,
            moonpool_shear_stress_mpa=moonpool_shear_mpa,
            allowable_shear_mpa=allowable_shear_mpa,
            moonpool_shear_utilization=u_shear,
            diaphragm_crushing_stress_mpa=diaphragm_stress_mpa,
            allowable_diaphragm_mpa=allowable_diaphragm_mpa,
            diaphragm_utilization=u_diaphragm,
            hawse_tensile_stress_mpa=hawse_stress_mpa,
            allowable_hawse_mpa=allowable_hawse_mpa,
            hawse_utilization=u_hawse,
            overall_utilization=ov_util,
            status=status,
            governing_mode=gov_mode,
        )

    def generate_cad_elements(
        self,
        origin: Any = (0.0, 0.0, 0.0),
        params: Optional[OffshoreInternalTurretMooringParameters] = None
    ) -> List[Dict[str, Any]]:
        """Generates 3D CAD parametric geometry elements for the Turret Mooring Collar (Component 1065)."""
        if isinstance(origin, OffshoreInternalTurretMooringParameters):
            params = origin
            origin = (0.0, 0.0, 0.0)
        p = params or self.params
        ox, oy, oz = origin
        elements: List[Dict[str, Any]] = []

        # 1. Moonpool Cylindrical Turret Shell
        elements.append({
            "name": "Moonpool Cylindrical Turret Shell",
            "type": "MOONPOOL_CYLINDRICAL_TURRET_SHELL",
            "origin": [ox, oy, oz],
            "diameter": p.moonpool_diameter_mm,
            "height": p.moonpool_height_mm,
            "wall_thickness": p.moonpool_wall_thk_mm,
            "material": p.steel_grade,
            "color": "#1e3a8a",  # Deep Marine Blue
            "description": f"Moonpool cylindrical structural shell dia={p.moonpool_diameter_mm:.0f}mm H={p.moonpool_height_mm:.0f}mm t={p.moonpool_wall_thk_mm:.0f}mm",
        })

        # 2. Upper Bearing Ring Box Girder
        elements.append({
            "name": "Upper Bearing Ring Box Girder",
            "type": "UPPER_BEARING_RING_BOX_GIRDER",
            "origin": [ox, oy, oz + p.moonpool_height_mm - p.upper_ring_height_mm],
            "track_radius": p.bogie_track_radius_mm,
            "width": p.upper_ring_width_mm,
            "height": p.upper_ring_height_mm,
            "thickness": p.upper_ring_thk_mm,
            "material": p.steel_grade,
            "color": "#0284c7",  # Structural Ocean Cyan
            "description": f"Upper turret bearing ring box girder W={p.upper_ring_width_mm:.0f} H={p.upper_ring_height_mm:.0f} t={p.upper_ring_thk_mm:.0f}mm",
        })

        # 3. Lower Radial Slide Bearing Ring Collar
        elements.append({
            "name": "Lower Radial Slide Bearing Collar",
            "type": "LOWER_RADIAL_SLIDE_BEARING_RING",
            "origin": [ox, oy, oz + 2000.0],
            "diameter": p.moonpool_diameter_mm + 400.0,
            "height": p.lower_slide_bearing_h_mm,
            "material": "Low-Friction Bronze / Elastomeric Chocks",
            "color": "#b45309",  # Bronze Amber
            "description": f"Lower radial slide bearing pedestal ring collar H={p.lower_slide_bearing_h_mm:.0f}mm",
        })

        # 4. Cast Steel Bogie Chock Blocks Group
        elements.append({
            "name": "Cast Steel Bogie Chock Blocks Group",
            "type": "CAST_STEEL_BOGIE_CHOCK_BLOCKS_GROUP",
            "origin": [ox, oy, oz + p.moonpool_height_mm],
            "bogie_count": p.bogie_bearing_count,
            "roller_dia": p.bogie_roller_dia_mm,
            "roller_width": p.bogie_roller_width_mm,
            "material": p.forging_grade,
            "color": "#f59e0b",  # Forged Gold Alloy
            "description": f"{p.bogie_bearing_count}x Articulated bogie roller bearing units on forged track R={p.bogie_track_radius_mm:.0f}mm",
        })

        # 5. Radial Web Diaphragm Stiffeners
        elements.append({
            "name": "Radial Web Diaphragm Stiffeners",
            "type": "RADIAL_WEB_DIAPHRAGM_STIFFENERS",
            "origin": [ox, oy, oz],
            "diaphragm_count": p.radial_diaphragm_count,
            "thickness": p.radial_diaphragm_thk_mm,
            "material": p.steel_grade,
            "color": "#334155",  # Slate Diaphragms
            "description": f"{p.radial_diaphragm_count}x Internal radial web diaphragms spaced every 15\u00b0 transferring mooring thrust",
        })

        # 6. Mooring Chain Hawse Pipe Conduits Array
        elements.append({
            "name": "Mooring Chain Hawse Pipe Conduits Array",
            "type": "CHAIN_HAWSE_PIPE_CONDUITS_ARRAY",
            "origin": [ox, oy, oz + 1000.0],
            "hawse_count": p.chain_hawse_count,
            "pipe_od": p.chain_hawse_pipe_od_mm,
            "pipe_wt": p.chain_hawse_wt_mm,
            "material": "High-Strength Cast Pipe",
            "color": "#dc2626",  # Red Mooring Conduits
            "description": f"{p.chain_hawse_count}x Chain hawse pipe conduits OD={p.chain_hawse_pipe_od_mm:.0f}mm for 100-year storm anchor legs",
        })

        # 7. Dynamic Umbilical / Riser I-Tube Guides
        elements.append({
            "name": "Dynamic Umbilical I-Tube Guides",
            "type": "DYNAMIC_UMBILICAL_I_TUBE_GUIDES",
            "origin": [ox, oy, oz + 1500.0],
            "tube_count": p.umbilical_i_tube_count,
            "tube_dia": p.umbilical_i_tube_dia_mm,
            "material": p.steel_grade,
            "color": "#16a34a",  # Green I-Tubes
            "description": f"{p.umbilical_i_tube_count}x Production and control umbilical I-tube guide slots dia={p.umbilical_i_tube_dia_mm:.0f}mm",
        })

        # 8. Bottom Hydrodynamic Baffle Ring
        elements.append({
            "name": "Bottom Hydrodynamic Baffle Ring",
            "type": "BOTTOM_HYDRODYNAMIC_BAFFLE_RING",
            "origin": [ox, oy, oz],
            "diameter": p.moonpool_diameter_mm,
            "width": 1200.0,
            "thickness": 40.0,
            "material": p.steel_grade,
            "color": "#0369a1",  # Deep Sky Blue
            "description": "Perimeter hydrodynamic bottom sloshing baffle ring mitigating water slamming",
        })

        # 9. Hydraulic Jack Leveling Brackets
        elements.append({
            "name": "Hydraulic Jack Leveling Brackets",
            "type": "HYDRAULIC_JACK_LEVELING_BRACKETS",
            "origin": [ox, oy, oz + p.moonpool_height_mm - 800.0],
            "bracket_count": 8,
            "material": p.steel_grade,
            "color": "#ea580c",  # Orange Jack Brackets
            "description": "8x Heavy hydraulic jacking corbels for bearing maintenance and elevation alignment",
        })

        # 10. Sacrificial Anode Bracelet Array
        elements.append({
            "name": "Sacrificial Anode Bracelet Array",
            "type": "SACRIFICIAL_ANODE_BRACELET_ARRAY",
            "origin": [ox, oy, oz + 3000.0],
            "anode_count": 36,
            "material": "Al-Zn-In Flush Galvanic Alloy",
            "color": "#cbd5e1",  # Zinc Metallic Silver
            "description": "36x Flush-mounted galvanic sacrificial anode blocks providing 25-year cathodic protection",
        })

        return elements
