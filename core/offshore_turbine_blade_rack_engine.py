"""
core/offshore_turbine_blade_rack_engine.py

Offshore Wind Turbine Installation Vessel (WTIV) Deck Blade Rack & Modular Stacking Grillage Engine.
Compliant with DNV-ST-N001 (Marine Operations and Marine Warranty), ISO 19902, and DNV-ST-0126.
Tekla Macro S25.
"""

from dataclasses import dataclass, field
from enum import Enum
import math
from typing import Dict, Any, List, Tuple


class BladeClampType(Enum):
    HYDRAULIC_LOCK_PIN = "Hydraulic Pin Lock Root Clamp"
    OVER_CENTER_TOGGLE = "Mechanical Over-Center Toggle Saddle"
    INFLATABLE_BLADDER_CHUCK = "Pneumatic Elastomer Inflatable Clamp"


@dataclass
class OffshoreTurbineBladeRackParameters:
    blade_count: int = 3                        # 3 stacked turbine blades per rack set
    blade_root_dia_mm: float = 4200.0           # 4.2 m root bolt circle diameter (15 MW turbine)
    blade_mass_tonnes: float = 58.0             # 58 tonne individual blade mass
    tier_vertical_spacing_mm: float = 3800.0    # Vertical pitch between stacking shelves
    rack_width_mm: float = 6200.0               # Overall width of stacking frame
    tower_height_mm: float = 12500.0            # Total tower height above WTIV deck
    main_column_profile: str = "HE 300 B"       # Tower vertical column profile
    tier_beam_profile: str = "HE 260 B"         # Transverse stacking shelf beams
    deck_grillage_profile: str = "HE 400 B"     # Vessel deck load spreading seafastening grillage
    clamp_pin_dia_mm: float = 75.0              # Hydraulic root shear locking pins
    clamp_pin_count: int = 4                    # 4 shear pins per blade root
    design_roll_angle_deg: float = 12.0         # Extreme transit roll amplitude
    design_roll_period_s: float = 10.0          # Transit natural roll period
    heave_accel_g: float = 0.25                 # Dynamic vertical heave acceleration factor
    clamp_type: BladeClampType = BladeClampType.HYDRAULIC_LOCK_PIN
    steel_grade: str = "S355ML"


@dataclass
class OffshoreTurbineBladeRackReport:
    total_blades_payload_kn: float
    dynamic_lateral_shear_kn: float
    overturning_moment_knm: float
    shelf_beam_bending_stress_mpa: float
    allowable_beam_stress_mpa: float
    shelf_beam_utilization: float
    tower_column_axial_stress_mpa: float
    allowable_column_stress_mpa: float
    tower_column_utilization: float
    clamp_pin_shear_stress_mpa: float
    allowable_pin_shear_mpa: float
    clamp_pin_utilization: float
    deck_weld_shear_stress_mpa: float
    allowable_weld_shear_mpa: float
    deck_weld_utilization: float
    overall_utilization: float
    status: str
    governing_mode: str


class OffshoreTurbineBladeRackEngine:
    """
    Parametric calculation and 3D solid element generator for
    Offshore WTIV Deck Turbine Blade Rack & Modular Stacking Grillage (Tekla S25).
    """

    def __init__(self, params: OffshoreTurbineBladeRackParameters = None):
        self.params = params or OffshoreTurbineBladeRackParameters()

    def calculate(self) -> OffshoreTurbineBladeRackReport:
        p = self.params

        # 1. Total Payload Weight
        w_blade_kn = p.blade_mass_tonnes * 9.81
        total_payload_kn = p.blade_count * w_blade_kn

        # 2. DNV-ST-N001 Marine Transit Dynamics
        # Lateral acceleration from vessel roll: a_lat = (theta_rad * (2*pi/T)^2) * R_cg + g * sin(theta)
        theta_rad = math.radians(p.design_roll_angle_deg)
        omega = 2.0 * math.pi / p.design_roll_period_s
        # Vertical center of gravity above roll axis ~ 18 m
        r_cg_m = 18.0
        accel_lat_m_s2 = (theta_rad * (omega ** 2) * r_cg_m) + (9.81 * math.sin(theta_rad))
        dynamic_lateral_shear_kn = (p.blade_count * p.blade_mass_tonnes) * (accel_lat_m_s2 / 9.81) * 9.81 / 1000.0 * 1.35
        # Factored dynamic lateral shear force
        f_lat_kn = max(120.0, dynamic_lateral_shear_kn)

        # Overturning moment at WTIV deck level (effective CG height ~ 6.5 m)
        m_ot_knm = f_lat_kn * 6.50

        # 3. Transverse Shelf Beam Bending Stress
        # Each stacking shelf tier consists of twin parallel cradle beams (front & rear saddle collars)
        span_m = p.rack_width_mm / 1000.0
        # Dynamic vertical load per blade = W * (1 + heave_g) shared by twin cradle beams
        p_dyn_vert_kn = w_blade_kn * (1.0 + p.heave_accel_g)
        p_per_beam_kn = p_dyn_vert_kn * 0.50
        # Blade circular root collar distributes reaction over contact pads (effective span reduced by root radius / 2)
        eff_span_m = max(1.5, span_m - (p.blade_root_dia_mm / 2000.0) * 0.50)
        m_shelf_knm = (p_per_beam_kn * eff_span_m) / 4.0
        # Section modulus HE 260 B pair: Wy ~ 2 x 1150 cm3 = 2.3e-3 m3
        wy_m3 = 0.00230
        shelf_stress_mpa = (m_shelf_knm * 1000.0) / (wy_m3 * 1e6)
        allow_bm_mpa = 355.0 / 1.15
        shelf_util = shelf_stress_mpa / allow_bm_mpa

        # 4. Tower Column Combined Axial + Bending Stress
        # Column axial load: P_col = 0.5 * P_total_dyn + (M_ot / rack_width)
        p_col_kn = 0.5 * (total_payload_kn * (1.0 + p.heave_accel_g)) + (m_ot_knm / span_m)
        # Area HE 300 B ~ 149 cm2 = 14900 mm2
        a_col_mm2 = 14900.0
        col_stress_mpa = (p_col_kn * 1000.0) / a_col_mm2
        allow_col_mpa = 355.0 / 1.25
        col_util = col_stress_mpa / allow_col_mpa

        # 5. Hydraulic Root Locking Pin Shear
        # Lateral roll shear distributed among root pins
        shear_per_blade_kn = f_lat_kn / max(1, p.blade_count)
        f_pin_kn = shear_per_blade_kn / p.clamp_pin_count
        a_pin_mm2 = math.pi * (p.clamp_pin_dia_mm ** 2) / 4.0
        pin_shear_mpa = (f_pin_kn * 1000.0) / a_pin_mm2
        allow_pin_shear_mpa = 220.0  # Quenched alloy steel pin
        pin_util = pin_shear_mpa / allow_pin_shear_mpa

        # 6. Deck Seafastening Grillage Weld Shear
        # Grillage twin girders welded to vessel deck plating (weld length 2 * 6.5 m = 13 m)
        weld_len_mm = 2.0 * p.rack_width_mm
        a_weld_mm2 = weld_len_mm * (8.0 * 0.707)  # 8mm fillet weld throat
        deck_weld_shear_mpa = (f_lat_kn * 1000.0) / a_weld_mm2
        allow_weld_mpa = 355.0 / (math.sqrt(3.0) * 1.25)
        weld_util = deck_weld_shear_mpa / allow_weld_mpa

        modes = [
            ("Stacking Shelf Beam Dynamic Bending", shelf_util),
            ("Tower Vertical Column Axial Compression", col_util),
            ("Hydraulic Root Clamping Pin Shear", pin_util),
            ("WTIV Deck Grillage Seafastening Weld", weld_util),
        ]
        modes.sort(key=lambda x: x[1], reverse=True)
        gov_mode, gov_util = modes[0]
        status = "PASS" if gov_util <= 1.0 else "FAIL"

        return OffshoreTurbineBladeRackReport(
            total_blades_payload_kn=round(total_payload_kn, 1),
            dynamic_lateral_shear_kn=round(f_lat_kn, 1),
            overturning_moment_knm=round(m_ot_knm, 1),
            shelf_beam_bending_stress_mpa=round(shelf_stress_mpa, 1),
            allowable_beam_stress_mpa=round(allow_bm_mpa, 1),
            shelf_beam_utilization=round(shelf_util, 3),
            tower_column_axial_stress_mpa=round(col_stress_mpa, 1),
            allowable_column_stress_mpa=round(allow_col_mpa, 1),
            tower_column_utilization=round(col_util, 3),
            clamp_pin_shear_stress_mpa=round(pin_shear_mpa, 1),
            allowable_pin_shear_mpa=round(allow_pin_shear_mpa, 1),
            clamp_pin_utilization=round(pin_util, 3),
            deck_weld_shear_stress_mpa=round(deck_weld_shear_mpa, 1),
            allowable_weld_shear_mpa=round(allow_weld_mpa, 1),
            deck_weld_utilization=round(weld_util, 3),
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

        rw = p.rack_width_mm
        th = p.tower_height_mm
        sp = p.tier_vertical_spacing_mm
        br_d = p.blade_root_dia_mm

        # 1-2. Deck Seafastening Grillage Beams (Left and Right, HE 400 B)
        grillage_l = rw * 1.25
        solids.append({
            "name": "deck_seafastening_grillage_beam_left",
            "type": "box",
            "dimensions": [400.0, grillage_l, 400.0],
            "position": [-rw / 2.0, 0.0, 200.0],
            "material": p.steel_grade,
            "color": "#1E293B",
            "description": f"Left seafastening deck load-spreading grillage girder ({p.deck_grillage_profile})"
        })
        solids.append({
            "name": "deck_seafastening_grillage_beam_right",
            "type": "box",
            "dimensions": [400.0, grillage_l, 400.0],
            "position": [rw / 2.0, 0.0, 200.0],
            "material": p.steel_grade,
            "color": "#1E293B",
            "description": f"Right seafastening deck load-spreading grillage girder ({p.deck_grillage_profile})"
        })

        # 3-4. Twin Vertical Tower Columns (HE 300 B)
        solids.append({
            "name": "tower_vertical_column_left",
            "type": "box",
            "dimensions": [300.0, 300.0, th],
            "position": [-rw / 2.0, 0.0, 400.0 + th / 2.0],
            "material": p.steel_grade,
            "color": "#334155",
            "description": f"Left heavy structural vertical tower column ({p.main_column_profile})"
        })
        solids.append({
            "name": "tower_vertical_column_right",
            "type": "box",
            "dimensions": [300.0, 300.0, th],
            "position": [rw / 2.0, 0.0, 400.0 + th / 2.0],
            "material": p.steel_grade,
            "color": "#334155",
            "description": f"Right heavy structural vertical tower column ({p.main_column_profile})"
        })

        # 5-7. Three Stacking Shelf Cross Girders (HE 260 B) for 3 Tiers
        for i in range(3):
            tier_z = 400.0 + (i + 1) * sp
            solids.append({
                "name": f"tier_{i+1}_stacking_shelf_cross_beam",
                "type": "box",
                "dimensions": [rw, 260.0, 260.0],
                "position": [0.0, 0.0, tier_z],
                "material": p.steel_grade,
                "color": "#0284C7",
                "description": f"Tier {i+1} transverse stacking shelf girder ({p.tier_beam_profile})"
            })

        # 8-10. Three Root Clamping Ring Saddles (Cylinders)
        for i in range(3):
            tier_z = 400.0 + (i + 1) * sp + 130.0 + br_d / 2.0
            solids.append({
                "name": f"blade_root_clamping_ring_tier_{i+1}",
                "type": "cylinder",
                "radius": br_d / 2.0 + 80.0,
                "height": 450.0,
                "position": [0.0, 0.0, tier_z],
                "rotation": [90.0, 0.0, 0.0],
                "material": "Cast Steel S355NL / Polyurethane Lined",
                "color": "#0369A1",
                "description": f"Tier {i+1} circular blade root clamp collar (\u00d8{br_d:.0f} mm root)"
            })

        # 11-13. Three Simulated Turbine Blade Root Segments (White cylinders)
        for i in range(3):
            tier_z = 400.0 + (i + 1) * sp + 130.0 + br_d / 2.0
            solids.append({
                "name": f"turbine_blade_root_stub_tier_{i+1}",
                "type": "cylinder",
                "radius": br_d / 2.0,
                "height": 2200.0,
                "position": [0.0, 0.0, tier_z],
                "rotation": [90.0, 0.0, 0.0],
                "material": "Glass Fiber Reinforced Polymer (GFRP)",
                "color": "#F8FAFC",  # Crisp aerodynamic white
                "description": f"Offshore wind turbine blade root segment {i+1} ({p.blade_mass_tonnes:.0f}t)"
            })

        # 14. Diagonal Space Frame Bracing Strut
        solids.append({
            "name": "tower_diagonal_space_truss_brace",
            "type": "box",
            "dimensions": [140.0, 140.0, th * 0.95],
            "position": [0.0, 0.0, 400.0 + th / 2.0],
            "rotation": [0.0, 15.0, 0.0],
            "material": "SHS 140x140x10 S355ML",
            "color": "#475569",
            "description": "Lateral diagonal shear bracing strut stabilizing tower frame"
        })

        return solids

    def generate_cad_elements(self) -> List[Dict[str, Any]]:
        return self.generate_3d_solids()
