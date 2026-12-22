"""
core/subsea_rov_tooling_basket_engine.py

Design and 3D parametric modeling engine for Subsea ROV Tooling Deployment Basket
& Skid Frame (Tekla Component 1056).
Compliant with DNV-ST-E271, DNV-ST-E273, ISO 10855, and API 17D.
"""

import math
from dataclasses import dataclass
from enum import Enum
from typing import List, Dict, Any, Tuple, Optional


class RovBasketArrangement(str, Enum):
    RECTANGULAR_HEAVY_INTERVENTION = "RECTANGULAR_HEAVY_INTERVENTION" # Standard 4-leg heavy intervention skid
    EXTENDED_FLOWLINE_PULLIN_SKID = "EXTENDED_FLOWLINE_PULLIN_SKID"   # Extended length for pull-in winch modules
    COMPACT_FLYING_LEAD_CARRIER = "COMPACT_FLYING_LEAD_CARRIER"       # Lightweight flying lead / jumper deployment basket


@dataclass
class SubseaRovToolingBasketParameters:
    """Design parameters for Subsea ROV Tooling Basket & Skid (Component 1056)."""
    arrangement: RovBasketArrangement = RovBasketArrangement.RECTANGULAR_HEAVY_INTERVENTION
    steel_grade: str = "S355ML / NV-E36 (fy=355 MPa)"
    steel_yield_mpa: float = 355.0
    bolt_grade: str = "Grade 10.9 Preloaded (fyb=900 MPa)"
    bolt_yield_mpa: float = 900.0

    # Overall Structural Frame Envelope
    basket_length_mm: float = 3200.0                    # Overall outer frame length (mm)
    basket_width_mm: float = 2200.0                     # Overall outer frame width (mm)
    basket_height_mm: float = 1800.0                    # Overall outer frame height (mm)
    payload_capacity_kg: float = 5000.0                 # Certified maximum tooling payload (kg)
    tare_weight_kg: float = 1850.0                      # Basket structural dry tare weight (kg)

    # Dynamic Offshore Lifting Factors (DNV-ST-E271 / ISO 10855)
    dynamic_amplification_factor: float = 2.0           # Offshore snatch / heave DAF
    consequence_factor: float = 1.30                    # Subsea lifting consequence factor
    skew_load_factor: float = 1.10                      # Uneven sling bridle load distribution factor
    sling_angle_deg: float = 60.0                       # Sling leg bridle angle from horizontal (deg)

    # Outer Crash Frame Structural Hollow Section (RHS)
    frame_rhs_depth_mm: float = 150.0                   # RHS profile outer depth (mm)
    frame_rhs_width_mm: float = 100.0                   # RHS profile outer width (mm)
    frame_rhs_thk_mm: float = 10.0                      # RHS profile wall thickness (mm)

    # Corner Lifting Padeyes & Shackle Clearance
    padeye_main_thk_mm: float = 25.0                    # Center main padeye plate thickness (mm)
    padeye_cheek_thk_mm: float = 12.0                   # Welded cheek doubler plate thickness per side (mm)
    padeye_pin_dia_mm: float = 45.0                     # Shackle pin diameter (mm)
    padeye_hole_dia_mm: float = 48.0                    # Pin hole bore diameter (mm)
    padeye_radius_mm: float = 90.0                      # Padeye lobe outer radius (mm)

    # Internal Deck Grating & Tooling Rails
    grating_payload_kpa: float = 12.0                   # Non-slip FRP grating rated live load (kPa)
    grating_thk_mm: float = 38.0                        # Heavy molded vinyl ester grating thickness (mm)
    tooling_rail_count: int = 4                         # Longitudinal Unistrut / slide rails
    tooling_rail_spacing_mm: float = 500.0              # Transverse spacing between rails (mm)

    # ROV Docking & Interface Features
    docking_probe_dia_mm: float = 160.0                 # ROV hydraulic docking latch socket diameter (mm)
    docking_cone_angle_deg: float = 15.0                # Alignment entry guide cone angle (deg)
    hotstab_receptacle_count: int = 4                   # API 17D ROV dual-port hydraulic hot-stab ports

    # Soft-Landing Seabed Damper Pads
    damper_pad_thk_mm: float = 75.0                     # Polyurethane seabed bumper cushion thickness (mm)
    damper_pad_dia_mm: float = 250.0                    # Corner foot circular footprint diameter (mm)

    # Cathodic Protection
    anode_count: int = 8                                # Flush-mounted sacrificial aluminum anodes
    anode_mass_kg: float = 15.0                         # Mass of individual anode block (kg)


@dataclass
class SubseaRovToolingBasketReport:
    """Calculated engineering checks and capacity ratios for Component 1056."""
    gross_design_weight_kn: float
    total_factored_lift_force_kn: float
    corner_sling_load_kn: float

    padeye_bearing_stress_mpa: float
    allowable_bearing_stress_mpa: float
    padeye_bearing_utilization: float

    padeye_tearout_stress_mpa: float
    allowable_tearout_stress_mpa: float
    padeye_tearout_utilization: float

    bottom_beam_bending_stress_mpa: float
    allowable_beam_stress_mpa: float
    bottom_beam_utilization: float

    grating_bending_stress_mpa: float
    allowable_grating_stress_mpa: float
    grating_utilization: float

    damper_bearing_pressure_kpa: float
    allowable_damper_pressure_kpa: float
    damper_utilization: float

    overall_utilization: float
    status: str
    governing_mode: str


class SubseaRovToolingBasketEngine:
    """Parametric engineering analysis and 3D modeling engine for ROV Tooling Basket (1056)."""

    def __init__(self, params: Optional[SubseaRovToolingBasketParameters] = None):
        self.params = params or SubseaRovToolingBasketParameters()

    def calculate(self) -> SubseaRovToolingBasketReport:
        p = self.params

        # 1. Gross Weight & Factored Lift Force (DNV-ST-E271 / ISO 10855)
        total_mass_kg = p.tare_weight_kg + p.payload_capacity_kg
        w_gross_kn = (total_mass_kg * 9.80665) / 1000.0
        # Factored dynamic lift load: F_lift = W_gross * DAF * gamma_c
        f_lift_factored_kn = w_gross_kn * p.dynamic_amplification_factor * p.consequence_factor

        # 2. Corner Lifting Padeye Loading & Stress
        # 4-leg sling bridle with skew factor: F_leg = (F_lift / 4) / sin(theta) * SKL
        theta_rad = math.radians(max(30.0, p.sling_angle_deg))
        corner_sling_load_kn = ((f_lift_factored_kn / 4.0) / math.sin(theta_rad)) * p.skew_load_factor

        # Padeye Pin Bearing Stress
        # Total effective thickness = main + 2 * cheek
        t_padeye_eff = p.padeye_main_thk_mm + 2.0 * p.padeye_cheek_thk_mm
        a_bearing = p.padeye_pin_dia_mm * t_padeye_eff
        sigma_bearing = (corner_sling_load_kn * 1000.0) / max(1.0, a_bearing)
        allowable_bearing = p.steel_yield_mpa * 0.90
        bearing_util = sigma_bearing / max(1.0, allowable_bearing)

        # Padeye Tearout Shear Stress
        # Tearout area = 2 * (R_outer - D_hole/2) * t_eff
        edge_dist = max(10.0, p.padeye_radius_mm - (p.padeye_hole_dia_mm * 0.5))
        a_tearout = 2.0 * edge_dist * t_padeye_eff
        tau_tearout = (corner_sling_load_kn * 1000.0) / max(1.0, a_tearout)
        allowable_tearout = (p.steel_yield_mpa / math.sqrt(3.0)) * 0.85
        tearout_util = tau_tearout / max(1.0, allowable_tearout)

        # 3. Bottom Longitudinal RHS Beam Bending Under Payload
        # Payload distributed over bottom framing beams (2 longitudinal primary RHS)
        # q_beam = (Payload * g) / (2 * L_beam)
        q_beam_kn_m = ((p.payload_capacity_kg * 9.80665) / 1000.0) / max(0.5, (p.basket_length_mm / 1000.0) * 2.0)
        l_span_m = p.basket_length_mm / 1000.0
        m_beam_knm = (q_beam_kn_m * (l_span_m ** 2)) / 8.0
        # Section modulus RHS: W_el = (B * D^3 - b * d^3) / (6 * D)
        D = p.frame_rhs_depth_mm
        B = p.frame_rhs_width_mm
        t = p.frame_rhs_thk_mm
        d = max(1.0, D - 2.0 * t)
        b = max(1.0, B - 2.0 * t)
        w_el_mm3 = (B * (D ** 3) - b * (d ** 3)) / (6.0 * D)
        sigma_beam = (m_beam_knm * 1.0e6) / max(1.0, w_el_mm3)
        allowable_beam = p.steel_yield_mpa * 0.66
        beam_util = sigma_beam / max(1.0, allowable_beam)

        # 4. FRP Grating Bending Check
        span_grating_mm = p.tooling_rail_spacing_mm
        q_grating_mpa = (p.grating_payload_kpa * 1.5) / 1000.0
        m_grating_nmm = (q_grating_mpa * (span_grating_mm ** 2)) / 8.0 # Per mm width
        w_grating_mm3 = (1.0 * (p.grating_thk_mm ** 2)) / 6.0         # Per mm width
        sigma_grating = m_grating_nmm / max(1.0, w_grating_mm3)
        allowable_grating = 45.0                                       # Allowable vinyl ester tensile stress (MPa)
        grating_util = sigma_grating / max(1.0, allowable_grating)

        # 5. Soft-Landing Seabed Damper Foot Bearing Pressure
        foot_area_m2 = (math.pi * ((p.damper_pad_dia_mm * 0.5) ** 2) * 4.0) / 1.0e6
        damper_press_kpa = w_gross_kn / max(0.01, foot_area_m2)
        allowable_damper = 800.0 # Polyurethane 85 Shore A working compressive limit (kPa)
        damper_util = damper_press_kpa / max(1.0, allowable_damper)

        utils = {
            "Padeye Pin Bearing": bearing_util,
            "Padeye Shear Tearout": tearout_util,
            "Bottom RHS Beam Bending": beam_util,
            "FRP Grating Bending": grating_util,
            "Soft Landing Damper Pressure": damper_util,
        }
        governing_mode = max(utils, key=utils.get)
        max_util = utils[governing_mode]
        status = "PASS" if max_util <= 1.0 else "FAIL"

        return SubseaRovToolingBasketReport(
            gross_design_weight_kn=w_gross_kn,
            total_factored_lift_force_kn=f_lift_factored_kn,
            corner_sling_load_kn=corner_sling_load_kn,
            padeye_bearing_stress_mpa=sigma_bearing,
            allowable_bearing_stress_mpa=allowable_bearing,
            padeye_bearing_utilization=bearing_util,
            padeye_tearout_stress_mpa=tau_tearout,
            allowable_tearout_stress_mpa=allowable_tearout,
            padeye_tearout_utilization=tearout_util,
            bottom_beam_bending_stress_mpa=sigma_beam,
            allowable_beam_stress_mpa=allowable_beam,
            bottom_beam_utilization=beam_util,
            grating_bending_stress_mpa=sigma_grating,
            allowable_grating_stress_mpa=allowable_grating,
            grating_utilization=grating_util,
            damper_bearing_pressure_kpa=damper_press_kpa,
            allowable_damper_pressure_kpa=allowable_damper,
            damper_utilization=damper_util,
            overall_utilization=max_util,
            status=status,
            governing_mode=governing_mode,
        )

    def generate_cad_elements(
        self,
        origin: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        custom_params: Optional[SubseaRovToolingBasketParameters] = None
    ) -> List[Dict[str, Any]]:
        p = custom_params or self.params
        ox, oy, oz = origin
        elements: List[Dict[str, Any]] = []

        # 1. Outer Crash Frame RHS Longitudinal Beams (Top & Bottom)
        elements.append({
            "type": "OUTER_TUBULAR_CRASH_FRAME",
            "name": f"ROV Basket RHS Primary Crash Frame ({p.basket_length_mm:.0f}x{p.basket_width_mm:.0f}x{p.basket_height_mm:.0f}mm)",
            "material": p.steel_grade,
            "dimensions": {
                "length_mm": p.basket_length_mm,
                "width_mm": p.basket_width_mm,
                "height_mm": p.basket_height_mm,
                "rhs_profile": f"RHS {p.frame_rhs_depth_mm:.0f}x{p.frame_rhs_width_mm:.0f}x{p.frame_rhs_thk_mm:.0f}",
            },
            "position": (ox, oy, oz + p.basket_height_mm * 0.5),
            "color": "#eab308",
        })

        # 2. Heavy Molded Non-Slip FRP Drain Grating Floor
        elements.append({
            "type": "HEAVY_FRP_DRAIN_GRATING_FLOOR",
            "name": f"Heavy Vinyl-Ester FRP Grating Floor (t={p.grating_thk_mm:.0f}mm, {p.grating_payload_kpa:.0f}kPa Rating)",
            "material": "Molded Vinyl-Ester FRP Composite (Fire-Retardant)",
            "dimensions": {
                "length_mm": p.basket_length_mm - 200.0,
                "width_mm": p.basket_width_mm - 200.0,
                "thk_mm": p.grating_thk_mm,
            },
            "position": (ox, oy, oz + 120.0),
            "color": "#15803d",
        })

        # 3. Corner Certified Dynamic Lifting Padeyes with Doublers
        elements.append({
            "type": "CORNER_LIFTING_PADEYES",
            "name": f"DNV 2.7-1 Dynamic Lift Corner Padeyes (4x Pin \u00d8{p.padeye_pin_dia_mm:.0f}mm, t={p.padeye_main_thk_mm+2*p.padeye_cheek_thk_mm:.0f}mm)",
            "material": "NV-E36 High-Toughness Normalized Steel",
            "dimensions": {
                "count": 4,
                "pin_dia_mm": p.padeye_pin_dia_mm,
                "hole_dia_mm": p.padeye_hole_dia_mm,
                "radius_mm": p.padeye_radius_mm,
                "total_thk_mm": p.padeye_main_thk_mm + 2.0 * p.padeye_cheek_thk_mm,
            },
            "position": (ox, oy, oz + p.basket_height_mm + 80.0),
            "color": "#ef4444",
        })

        # 4. ISO Corner Castings for Flatbed / Deck Twistlock Transport
        elements.append({
            "type": "ISO_CORNER_TRANSPORT_CASTINGS",
            "name": "Standard ISO 1161 Corner Castings (4x Deck Twistlock Sockets)",
            "material": "Cast Steel SCW 480",
            "dimensions": {
                "length_mm": 178.0,
                "width_mm": 162.0,
                "height_mm": 118.0,
                "count": 4,
            },
            "position": (ox, oy, oz + 60.0),
            "color": "#475569",
        })

        # 5. Internal Unistrut / Slide Rails for Tooling Fixtures
        elements.append({
            "type": "ROV_TOOLING_UNISTRUT_MOUNTING_RAILS",
            "name": f"Adjustable ROV Tooling Slotted Slide Rails ({p.tooling_rail_count}x Arrays)",
            "material": "AISI 316L Marine Stainless Steel",
            "dimensions": {
                "rail_count": p.tooling_rail_count,
                "spacing_mm": p.tooling_rail_spacing_mm,
                "profile": "Channel P1000 41x41x2.5mm",
            },
            "position": (ox, oy, oz + 160.0),
            "color": "#94a3b8",
        })

        # 6. Hydraulic ROV Docking Latch Probe Receptacles
        elements.append({
            "type": "HYDRAULIC_DOCKING_LATCH_RECEPTACLES",
            "name": f"ROV Docking Latch Receiver Funnels (\u00d8{p.docking_probe_dia_mm:.0f}mm with {p.docking_cone_angle_deg:.0f}\u00b0 Entry Taper)",
            "material": "High-Strength Nitronic 50 / Alloy 42CrMo4",
            "dimensions": {
                "bore_dia_mm": p.docking_probe_dia_mm,
                "funnel_dia_mm": p.docking_probe_dia_mm + 120.0,
                "taper_deg": p.docking_cone_angle_deg,
            },
            "position": (ox - p.basket_length_mm * 0.45, oy, oz + p.basket_height_mm * 0.65),
            "color": "#0284c7",
        })

        # 7. Soft-Landing Polyurethane Seabed Damper Feet
        elements.append({
            "type": "POLYURETHANE_SEABED_DAMPER_FEET",
            "name": f"Soft-Landing Polyurethane Bumper Pads (4x \u00d8{p.damper_pad_dia_mm:.0f}mm, t={p.damper_pad_thk_mm:.0f}mm)",
            "material": "Cast Polyurethane Elastomer (85 Shore A)",
            "dimensions": {
                "diameter_mm": p.damper_pad_dia_mm,
                "thk_mm": p.damper_pad_thk_mm,
                "count": 4,
            },
            "position": (ox, oy, oz - p.damper_pad_thk_mm * 0.5),
            "color": "#06b6d4",
        })

        # 8. API 17D ROV Dual-Port Hot-Stab Manifold Panel
        elements.append({
            "type": "API_17D_HOTSTAB_HYDRAULIC_PANEL",
            "name": f"API 17D Class 4 ROV Hot-Stab Hydraulic Receptacle Panel ({p.hotstab_receptacle_count}x Ports)",
            "material": "316L Stainless Steel Faceplate with Viton HP Seals",
            "dimensions": {
                "width_mm": 450.0,
                "height_mm": 350.0,
                "port_count": p.hotstab_receptacle_count,
            },
            "position": (ox + p.basket_length_mm * 0.45, oy, oz + p.basket_height_mm * 0.50),
            "color": "#f97316",
        })

        # 9. Fold-Down Equipment Loading Access Ramp Door
        elements.append({
            "type": "FOLD_DOWN_LOADING_RAMP_DOOR",
            "name": "Side Loading Access Fold-Down Ramp Door with Spring Safety Latches",
            "material": p.steel_grade,
            "dimensions": {
                "width_mm": p.basket_width_mm - 400.0,
                "height_mm": 900.0,
                "hinge_pin_dia_mm": 30.0,
            },
            "position": (ox, oy - p.basket_width_mm * 0.50, oz + 450.0),
            "color": "#d97706",
        })

        # 10. Heavy Internal Cargo Tie-Down Forged D-Rings
        elements.append({
            "type": "EQUIPMENT_RETENTION_TIE_DOWN_D_RINGS",
            "name": "Heavy Forged Cargo Tie-Down D-Rings (8x 50kN Lashing Points)",
            "material": "Forged Alloy Steel Grade 80",
            "dimensions": {
                "ring_dia_mm": 22.0,
                "opening_w_mm": 80.0,
                "count": 8,
            },
            "position": (ox, oy, oz + 180.0),
            "color": "#a855f7",
        })

        # 11. Sacrificial Galvanic Aluminum Anode Blocks
        elements.append({
            "type": "SACRIFICIAL_ALUMINUM_ANODES",
            "name": f"Subsea Galvanic Cathodic Protection Ingot Anodes ({p.anode_count}x {p.anode_mass_kg:.0f}kg Al-Zn-In)",
            "material": "High-Efficiency Aluminum Alloy Al-Zn-In",
            "dimensions": {
                "count": p.anode_count,
                "unit_mass_kg": p.anode_mass_kg,
                "length_mm": 450.0,
                "width_mm": 100.0,
            },
            "position": (ox, oy, oz + 250.0),
            "color": "#e2e8f0",
        })

        return elements
