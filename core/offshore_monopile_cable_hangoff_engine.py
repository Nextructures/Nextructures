"""
core/offshore_monopile_cable_hangoff_engine.py

Design and 3D parametric modeling engine for Offshore Wind Turbine Monopile Internal
Cable Hang-Off Deck Node & Air Seal Collar (Tekla Component S47).
Compliant with DNV-ST-0126, IEC 61400-3-1, DNV-ST-0145, and ISO 19902.
"""

import math
from dataclasses import dataclass
from enum import Enum
from typing import List, Dict, Any, Tuple, Optional


class CableHangoffArrangement(str, Enum):
    SPLIT_CONE_ARMOR_COLLET = "SPLIT_CONE_ARMOR_COLLET" # Split cone wedge collet mechanically anchoring armor wires
    RESIN_POTTED_SOCKET = "RESIN_POTTED_SOCKET"         # Chemical resin potted socket for dynamic fiber-reinforced armor
    FRICTION_BAND_CHUCK = "FRICTION_BAND_CHUCK"         # Segmented dual-band friction clamp assembly


@dataclass
class OffshoreMonopileCableHangoffParameters:
    """Design parameters for Monopile Cable Hang-Off Deck Node (Component S47)."""
    arrangement: CableHangoffArrangement = CableHangoffArrangement.SPLIT_CONE_ARMOR_COLLET
    steel_grade: str = "S355ML / NV-E36 (fy=355 MPa)"
    steel_yield_mpa: float = 355.0
    hangoff_flange_grade: str = "Forged ASTM A694 F65 / S450 (fy=450 MPa)"
    hangoff_flange_yield_mpa: float = 450.0

    # Suspended Internal Platform Deck Geometry
    monopile_id_mm: float = 7200.0                      # Monopile / TP internal diameter at deck elevation (mm)
    deck_plate_thk_mm: float = 18.0                     # Structural steel platform plate thickness (mm)
    deck_live_load_kpa: float = 5.0                     # Platform maintenance live load (kPa)

    # Radial Floor Beam Framing (HEB 280)
    radial_beam_count: int = 8                          # Number of radial support beams
    radial_beam_section: str = "HEB 280"                # Standard profile designation
    radial_beam_depth_mm: float = 280.0                 # Beam section height (mm)
    radial_beam_flange_w_mm: float = 280.0              # Flange width (mm)
    radial_beam_web_t_mm: float = 10.5                  # Web thickness (mm)
    radial_beam_flange_t_mm: float = 18.0               # Flange thickness (mm)

    # Submarine Power Cable & Hang-Off Body (HOB) Flange
    cable_od_mm: float = 180.0                          # Three-core export submarine power cable outer diameter (mm)
    cable_hangoff_flange_dia_mm: float = 800.0          # Heavy Cable Hang-Off Body mounting flange diameter (mm)
    cable_hangoff_flange_thk_mm: float = 45.0           # HOB forged flange collar thickness (mm)
    cable_design_tension_kn: float = 250.0              # Maximum vertical deadweight + wave heave pull-out tension (kN)

    # Cable Armor Wire Wedge Gripper Collet
    cable_armor_wire_count: int = 42                    # Number of galvanized steel armor wires
    armor_wire_dia_mm: float = 6.0                      # Individual armor wire diameter (mm)
    armor_grip_friction_coeff: float = 0.35             # Mechanical cone wedge friction coefficient
    wedge_taper_angle_deg: float = 8.0                  # Standard self-energizing armor cone wedge angle (deg)

    # Airtight Gas & Environmental Seal Collar
    gas_seal_pressure_kpa: float = 150.0                # Internal monopile gas seal test pressure (kPa)
    gas_seal_radial_thk_mm: float = 35.0                # Viton/EPDM elastomeric seal sleeve thickness (mm)
    gas_seal_height_mm: float = 120.0                   # Seal contact height (mm)

    # Perimeter Wall Welded Corbel Support Ring
    corbel_support_width_mm: float = 300.0              # Cantilevered wall shelf bracket width (mm)
    corbel_plate_thk_mm: float = 25.0                   # Corbel stiffener plate thickness (mm)

    # High-Strength Flange Tie-Down Studs
    bolt_count: int = 12                                # Number of Grade 10.9 foundation studs
    bolt_dia_mm: float = 36.0                           # M36 stud bolt diameter (mm)
    bolt_preload_kn: float = 350.0                      # Specified pre-tensioning bolt tension (kN)


@dataclass
class OffshoreMonopileCableHangoffReport:
    """Calculated engineering checks and capacity ratios for Component S47."""
    hangoff_flange_bending_stress_mpa: float
    allowable_flange_stress_mpa: float
    flange_bending_utilization: float

    armor_collet_slip_capacity_kn: float
    applied_cable_tension_kn: float
    armor_clamp_utilization: float

    deck_radial_beam_bending_stress_mpa: float
    allowable_beam_stress_mpa: float
    deck_beam_utilization: float

    deck_plate_stress_mpa: float
    allowable_plate_stress_mpa: float
    deck_plate_utilization: float

    gas_seal_contact_pressure_mpa: float
    required_seal_pressure_mpa: float
    seal_utilization: float

    overall_utilization: float
    status: str
    governing_mode: str


class OffshoreMonopileCableHangoffEngine:
    """Parametric engineering analysis and 3D modeling engine for Cable Hang-Off Deck Node (S47)."""

    def __init__(self, params: Optional[OffshoreMonopileCableHangoffParameters] = None):
        self.params = params or OffshoreMonopileCableHangoffParameters()

    def calculate(self) -> OffshoreMonopileCableHangoffReport:
        p = self.params

        # 1. Cable Hang-Off Body (HOB) Flange Bending Stress (DNV-ST-0126)
        # Ring plate under concentrated central circular load F_cable
        # Roark flat ring plate: sigma_f = (3 * F_cable) / (2 * pi * t^2) * (1 - r0/R)
        r0 = p.cable_od_mm * 0.5
        r_flange = p.cable_hangoff_flange_dia_mm * 0.5
        f_cable_n = p.cable_design_tension_kn * 1000.0
        sigma_flange = ((3.0 * f_cable_n) / (2.0 * math.pi * (p.cable_hangoff_flange_thk_mm ** 2))) * (1.0 - (r0 / max(1.0, r_flange)))
        allowable_flange = p.hangoff_flange_yield_mpa * 0.75
        flange_util = sigma_flange / max(1.0, allowable_flange)

        # 2. Armor Wire Wedge Gripping Collet Slip Resistance (DNV-ST-0145 / IEC 61400-3)
        # Normal force generated by self-locking cone wedge under cable tension
        wedge_angle_rad = math.radians(max(5.0, p.wedge_taper_angle_deg))
        # Total wedge clamping normal reaction: N = F_tension / tan(wedge_angle)
        f_normal_wedge_kn = p.cable_design_tension_kn / max(0.1, math.tan(wedge_angle_rad))
        armor_slip_cap_kn = f_normal_wedge_kn * p.armor_grip_friction_coeff
        # Safety factor 1.50 required against cable slipping under wave pull (DNV-ST-0145)
        required_slip_resistance_kn = p.cable_design_tension_kn * 1.50
        armor_util = required_slip_resistance_kn / max(1.0, armor_slip_cap_kn)

        # 3. Radial Floor Beam Bending Stress (HEB 280)
        # Tributary sector area per radial beam: A_trib = pi * (R_deck)^2 / N_beams
        r_deck_m = (p.monopile_id_mm * 0.5) / 1000.0
        sector_area_m2 = (math.pi * (r_deck_m ** 2)) / max(1, p.radial_beam_count)
        # Uniform live load + deadweight: q_beam = (A_trib * q_live) / R_deck
        q_beam_kn_m = (sector_area_m2 * (p.deck_live_load_kpa + 1.5)) / max(0.1, r_deck_m)
        # Cantilever/propped span moment: M = q * L^2 / 8 + (F_cable / N_beams) * (L / 4)
        l_span_mm = p.monopile_id_mm * 0.5
        m_dist_nmm = (q_beam_kn_m * ((l_span_mm / 1000.0) ** 2) / 8.0) * 1.0e6
        m_cable_nmm = ((f_cable_n / max(1, p.radial_beam_count)) * (l_span_mm * 0.25))
        m_total_beam_nmm = m_dist_nmm + m_cable_nmm
        # Section modulus HEB 280: W_el approx 1380 cm3 = 1.38e6 mm3
        # Direct calculation from dimensions
        d = p.radial_beam_depth_mm
        bf = p.radial_beam_flange_w_mm
        tf = p.radial_beam_flange_t_mm
        tw = p.radial_beam_web_t_mm
        i_xx = (bf * (d ** 3) - (bf - tw) * ((d - 2.0 * tf) ** 3)) / 12.0
        w_beam_mm3 = i_xx / (d * 0.5)
        sigma_beam = m_total_beam_nmm / max(1.0, w_beam_mm3)
        allowable_beam = p.steel_yield_mpa * 0.85
        beam_util = sigma_beam / max(1.0, allowable_beam)

        # 4. Deck Plating Flat Panel Bending Under Live Load
        # Triangular plate sector span s = 2 * pi * R / N_beams approx 2.8m
        # Plate bending sigma = 0.5 * q * (s / t)^2 * alpha
        span_plate_mm = (math.pi * p.monopile_id_mm) / max(1, p.radial_beam_count)
        p_live_mpa = (p.deck_live_load_kpa + 1.5) / 1000.0
        sigma_plate = 0.50 * p_live_mpa * ((span_plate_mm / max(1.0, p.deck_plate_thk_mm)) ** 2) * 0.08  # Stiffened plate reduction
        allowable_plate = p.steel_yield_mpa * 0.75
        plate_util = sigma_plate / max(1.0, allowable_plate)

        # 5. Airtight Gas Seal Contact Pressure
        # Bolt preload provides contact stress across seal face
        a_seal_face_mm2 = math.pi * ((p.cable_hangoff_flange_dia_mm * 0.5) ** 2 - ((p.cable_od_mm * 0.5) ** 2))
        total_seal_preload_kn = p.bolt_count * p.bolt_preload_kn
        seal_contact_mpa = (total_seal_preload_kn * 1000.0) / max(1.0, a_seal_face_mm2)
        required_seal_mpa = (p.gas_seal_pressure_kpa / 1000.0) * 1.50
        seal_util = required_seal_mpa / max(0.1, seal_contact_mpa)

        utils = {
            "Hang-Off Flange Bending": flange_util,
            "Armor Wedge Collet Slip Resistance": armor_util,
            "Radial Floor Beam Bending": beam_util,
            "Deck Plating Bending": plate_util,
            "Airtight Gas Seal Pressure": seal_util,
        }
        governing_mode = max(utils, key=utils.get)
        max_util = utils[governing_mode]
        status = "PASS" if max_util <= 1.0 else "FAIL"

        return OffshoreMonopileCableHangoffReport(
            hangoff_flange_bending_stress_mpa=sigma_flange,
            allowable_flange_stress_mpa=allowable_flange,
            flange_bending_utilization=flange_util,
            armor_collet_slip_capacity_kn=armor_slip_cap_kn,
            applied_cable_tension_kn=p.cable_design_tension_kn,
            armor_clamp_utilization=armor_util,
            deck_radial_beam_bending_stress_mpa=sigma_beam,
            allowable_beam_stress_mpa=allowable_beam,
            deck_beam_utilization=beam_util,
            deck_plate_stress_mpa=sigma_plate,
            allowable_plate_stress_mpa=allowable_plate,
            deck_plate_utilization=plate_util,
            gas_seal_contact_pressure_mpa=seal_contact_mpa,
            required_seal_pressure_mpa=required_seal_mpa,
            seal_utilization=seal_util,
            overall_utilization=max_util,
            status=status,
            governing_mode=governing_mode,
        )

    def generate_cad_elements(
        self,
        origin: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        custom_params: Optional[OffshoreMonopileCableHangoffParameters] = None
    ) -> List[Dict[str, Any]]:
        p = custom_params or self.params
        ox, oy, oz = origin
        elements: List[Dict[str, Any]] = []

        # 1. Circular Suspended Platform Deck Plate
        elements.append({
            "type": "CIRCULAR_DECK_PLATE",
            "name": f"Monopile Airtight Platform Deck \u00d8{p.monopile_id_mm/1000:.1f}m (t={p.deck_plate_thk_mm:.0f}mm)",
            "material": p.steel_grade,
            "dimensions": {
                "diameter_mm": p.monopile_id_mm,
                "thk_mm": p.deck_plate_thk_mm,
            },
            "position": (ox, oy, oz),
            "color": "#0284c7",
        })

        # 2. Radial Floor Beam Framing Layout (HEB 280)
        elements.append({
            "type": "RADIAL_FLOOR_BEAMS",
            "name": f"Radial Floor Support Beams ({p.radial_beam_count}x {p.radial_beam_section} Radial Array)",
            "material": p.steel_grade,
            "dimensions": {
                "depth_mm": p.radial_beam_depth_mm,
                "flange_w_mm": p.radial_beam_flange_w_mm,
                "length_mm": p.monopile_id_mm * 0.45,
                "count": p.radial_beam_count,
            },
            "position": (ox, oy, oz - p.radial_beam_depth_mm * 0.5),
            "color": "#0369a1",
        })

        # 3. Perimeter Monopile Wall Welded Support Corbel Ring
        elements.append({
            "type": "PERIMETER_CORBEL_RING",
            "name": f"Monopile Wall Support Corbel Shelf Ring (W={p.corbel_support_width_mm:.0f}mm, t={p.corbel_plate_thk_mm:.0f}mm)",
            "material": p.steel_grade,
            "dimensions": {
                "outer_dia_mm": p.monopile_id_mm,
                "width_mm": p.corbel_support_width_mm,
                "thk_mm": p.corbel_plate_thk_mm,
            },
            "position": (ox, oy, oz - 150.0),
            "color": "#1e3a8a",
        })

        # 4. Cast Steel Cable Hang-Off Body (HOB) Foundation Flange
        elements.append({
            "type": "CABLE_HANGOFF_BODY_FLANGE",
            "name": f"Forged Cable Hang-Off Body Flange \u00d8{p.cable_hangoff_flange_dia_mm:.0f}mm (t={p.cable_hangoff_flange_thk_mm:.0f}mm)",
            "material": p.hangoff_flange_grade,
            "dimensions": {
                "outer_dia_mm": p.cable_hangoff_flange_dia_mm,
                "inner_dia_mm": p.cable_od_mm,
                "thk_mm": p.cable_hangoff_flange_thk_mm,
            },
            "position": (ox + 1200.0, oy, oz + p.cable_hangoff_flange_thk_mm * 0.5),
            "color": "#f59e0b",
        })

        # 5. Armor Wire Wedge Gripping Cone Collet Clamp
        elements.append({
            "type": "ARMOR_WEDGE_COLLET_CLAMP",
            "name": f"Armor Wire Split-Cone Wedge Gripper Collet ({p.cable_armor_wire_count}x Wires \u00d8{p.armor_wire_dia_mm:.0f}mm)",
            "material": "High-Strength Alloy 42CrMo4 (45 HRC)",
            "dimensions": {
                "outer_dia_mm": p.cable_od_mm + 120.0,
                "taper_deg": p.wedge_taper_angle_deg,
                "height_mm": 280.0,
            },
            "position": (ox + 1200.0, oy, oz + 150.0),
            "color": "#e11d48",
        })

        # 6. Airtight Elastomeric Compression Gas Seal Collar
        elements.append({
            "type": "AIRTIGHT_GAS_SEAL_COLLAR",
            "name": f"Airtight Viton/EPDM Environmental Gas Seal Sleeve ({p.gas_seal_pressure_kpa:.0f}kPa Test Rating)",
            "material": "Viton/EPDM Fluoropolymer Marine Elastomer",
            "dimensions": {
                "outer_dia_mm": p.cable_od_mm + 80.0,
                "thk_mm": p.gas_seal_radial_thk_mm,
                "height_mm": p.gas_seal_height_mm,
            },
            "position": (ox + 1200.0, oy, oz - 80.0),
            "color": "#10b981",
        })

        # 7. Underdeck Submarine Cable Bellmouth Entry Trumpet Guide
        elements.append({
            "type": "UNDERDECK_BELLMOUTH_GUIDE",
            "name": f"Underdeck Cable Bend Entry Trumpet Guide (R={1800.0:.0f}mm MBR)",
            "material": p.steel_grade,
            "dimensions": {
                "flare_dia_mm": 450.0,
                "radius_mm": 1800.0,
                "length_mm": 650.0,
            },
            "position": (ox + 1200.0, oy, oz - 450.0),
            "color": "#64748b",
        })

        # 8. High-Conductivity Copper Earthing Bonding Busbars
        elements.append({
            "type": "COPPER_EARTHING_BUSBARS",
            "name": "High-Conductivity Copper Lightning & Surge Earthing Busbars (50kA Rated)",
            "material": "C10100 Oxygen-Free Electronic Copper",
            "dimensions": {
                "width_mm": 60.0,
                "thk_mm": 8.0,
                "length_mm": 1400.0,
            },
            "position": (ox + 1200.0, oy - 200.0, oz + 80.0),
            "color": "#f97316",
        })

        # 9. Raised Airtight Access Coaming Manhole Hatch
        elements.append({
            "type": "RAISED_MANHOLE_HATCH",
            "name": "Airtight Access Manhole Hatch 800x800mm with Quick-Action Dog Latches",
            "material": p.steel_grade,
            "dimensions": {
                "width_mm": 800.0,
                "length_mm": 800.0,
                "coaming_height_mm": 300.0,
            },
            "position": (ox - 1500.0, oy + 800.0, oz + 150.0),
            "color": "#a855f7",
        })

        # 10. Access Ladder Guide Brackets & Fall-Arrest Post
        elements.append({
            "type": "LADDER_SAFETY_BRACKETS",
            "name": "Internal Access Ladder Brackets & Fall-Arrest Safety Anchor Post",
            "material": "Galvanized High-Tensile Steel S355",
            "dimensions": {
                "post_height_mm": 1100.0,
                "bracket_outreach_mm": 350.0,
            },
            "position": (ox - 1500.0, oy + 1300.0, oz + 550.0),
            "color": "#e2e8f0",
        })

        # 11. Heavy Grade 10.9 Foundation Tie-Down Studs
        elements.append({
            "type": "FOUNDATION_TIEDOWN_STUDS",
            "name": f"Heavy Foundation Tie-Down Stud Bolts ({p.bolt_count}x M{p.bolt_dia_mm:.0f} Grade 10.9)",
            "material": "Grade 10.9 Preloaded Alloy Steel",
            "dimensions": {
                "dia_mm": p.bolt_dia_mm,
                "count": p.bolt_count,
                "preload_kn": p.bolt_preload_kn,
            },
            "position": (ox + 1200.0, oy, oz + p.cable_hangoff_flange_thk_mm + 50.0),
            "color": "#cbd5e1",
        })

        return elements
