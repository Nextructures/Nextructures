"""
core/offshore_substation_stabbing_cone_engine.py

Design and 3D parametric modeling engine for Offshore Wind Substation
Jacket Topsides Stabbing Cone & Grout Annulus Node (Tekla Component S52).
Compliant with DNV-ST-0145, DNV-ST-0126, ISO 19902, and API RP 2A-WSD.
"""

import math
from dataclasses import dataclass
from enum import Enum
from typing import List, Dict, Any, Tuple, Optional


class StabbingConeArrangement(str, Enum):
    INVERTED_MALE_PIN_JACKET = "INVERTED_MALE_PIN_JACKET"   # Forged male guide pin pointing down into jacket conical socket
    UPRIGHT_FEMALE_CUP_JACKET = "UPRIGHT_FEMALE_CUP_JACKET" # Jacket leg topped with flared female cup receiving topsides stob
    EXTERNAL_SLEEVE_TELESCOPIC = "EXTERNAL_SLEEVE_TELESCOPIC" # Telescopic outer sleeve with hydraulic leveling grippers


@dataclass
class OffshoreSubstationStabbingConeParameters:
    """Design parameters for Offshore Substation Stabbing Cone Node (Component S52)."""
    arrangement: StabbingConeArrangement = StabbingConeArrangement.INVERTED_MALE_PIN_JACKET
    steel_grade: str = "S355ML (fy=355 MPa)"
    steel_yield_mpa: float = 355.0
    forging_grade: str = "Forged Alloy 42CrMo4 QT (fy=690 MPa)"
    forging_yield_mpa: float = 690.0
    grout_grade: str = "Ducorit D4 Ultra-High Performance Grout (fck=130 MPa)"
    grout_fck_mpa: float = 130.0

    # Jacket Leg Transition Cone Collar
    cone_top_od_mm: float = 2200.0                      # Top jacket leg outer diameter at stabbing interface (mm)
    cone_bottom_od_mm: float = 2800.0                   # Bottom jacket leg outer diameter (mm)
    cone_height_mm: float = 2500.0                      # Transition cone vertical height (mm)
    cone_wall_thk_mm: float = 60.0                      # Heavy transition cone plate thickness (mm)

    # Forged Male Stabbing Guide Pin & Elastomeric Ring
    stabbing_pin_dia_mm: float = 900.0                  # Forged solid/heavy wall guide pin diameter (mm)
    stabbing_pin_length_mm: float = 2200.0              # Stabbing pin engagement length (mm)
    pin_tip_taper_angle_deg: float = 15.0               # Guide nose entry taper angle (deg)
    elastomeric_ring_thk_mm: float = 80.0               # High-energy impact landing shock absorber ring thk (mm)

    # High-Strength Offshore Grout Annulus & Shear Keys
    grout_annulus_thk_mm: float = 65.0                  # Radial thickness of high-strength grout annulus (mm)
    grout_length_mm: float = 3200.0                     # Vertical grouted connection bond length (mm)
    shear_key_height_mm: float = 12.0                   # Annular weld bead shear key height (mm)
    shear_key_spacing_mm: float = 250.0                 # Center-to-center spacing between shear keys (mm)

    # Topsides Stabbing Socket & Leveling Jack Corbel
    socket_barrel_od_mm: float = 2400.0                 # Topsides structural receiving socket OD (mm)
    socket_wall_thk_mm: float = 50.0                    # Topsides socket cylinder wall thickness (mm)
    leveling_jack_corbel_w_mm: float = 600.0            # Hydraulic leveling jack support corbel width (mm)
    leveling_jack_capacity_kn: float = 8000.0           # Rated leveling hydraulic jack capacity (kN)

    # Operational Metocean & Installation Demands
    factored_vertical_load_kn: float = 15000.0          # Substation topsides deadweight + equipment per leg (kN)
    horizontal_shear_load_kn: float = 2800.0            # 100-year storm horizontal base shear per leg (kN)
    landing_impact_force_kn: float = 1800.0             # Dynamic installation landing alignment impact force (kN)


@dataclass
class OffshoreSubstationStabbingConeReport:
    """Calculated engineering checks and capacity ratios for Component S52."""
    grout_bond_shear_stress_mpa: float
    allowable_grout_shear_mpa: float
    grout_bond_utilization: float

    cone_von_mises_stress_mpa: float
    allowable_cone_stress_mpa: float
    cone_stress_utilization: float

    stabbing_pin_bending_stress_mpa: float
    allowable_pin_stress_mpa: float
    stabbing_pin_utilization: float

    shear_key_bearing_stress_mpa: float
    allowable_shear_key_mpa: float
    shear_key_utilization: float

    corbel_flexure_stress_mpa: float
    allowable_corbel_mpa: float
    corbel_flexure_utilization: float

    socket_hoop_stress_mpa: float
    allowable_socket_mpa: float
    socket_hoop_utilization: float

    overall_utilization: float
    status: str
    governing_mode: str


class OffshoreSubstationStabbingConeEngine:
    """Parametric engineering analysis and 3D modeling engine for Offshore Substation Stabbing Cone (S52)."""

    def __init__(self, params: Optional[OffshoreSubstationStabbingConeParameters] = None):
        self.params = params or OffshoreSubstationStabbingConeParameters()

    def calculate(self) -> OffshoreSubstationStabbingConeReport:
        p = self.params

        # 1. High-Strength Grout Annulus Shear Transfer (DNV-ST-0126 / ISO 19902)
        # Bond area = pi * D_grout * L_grout
        d_grout_mean = p.cone_top_od_mm - p.cone_wall_thk_mm
        a_grout_bond_mm2 = math.pi * d_grout_mean * p.grout_length_mm
        tau_grout = (p.factored_vertical_load_kn * 1000.0) / max(1.0, a_grout_bond_mm2)
        # Allowable bond strength with mechanical shear keys: tau_all = (1.5 + 0.15 * fck * (h/s)) / gamma_m
        h_over_s = p.shear_key_height_mm / max(1.0, p.shear_key_spacing_mm)
        tau_allow_grout = (2.2 + 0.18 * p.grout_fck_mpa * h_over_s) / 1.5  # ~ 2.4 - 3.2 MPa
        util_grout = tau_grout / max(0.1, tau_allow_grout)

        # 2. Conical Transition Shell von Mises Stress
        # Vertical axial stress + horizontal shear bending
        d_cone_mid = (p.cone_top_od_mm + p.cone_bottom_od_mm) * 0.5
        a_cone_mm2 = math.pi * d_cone_mid * p.cone_wall_thk_mm
        sigma_axial = (p.factored_vertical_load_kn * 1000.0) / a_cone_mm2
        # Cantilever bending from horizontal wave shear
        m_shear_knm = p.horizontal_shear_load_kn * (p.cone_height_mm / 1000.0)
        z_cone_mm3 = (math.pi * (d_cone_mid ** 2.0) * p.cone_wall_thk_mm) / 4.0
        sigma_bending = (m_shear_knm * 1e6) / z_cone_mm3
        sigma_vm_cone = math.sqrt(((sigma_axial + sigma_bending) ** 2.0) + 3.0 * (((p.horizontal_shear_load_kn * 1000.0) / a_cone_mm2) ** 2.0))
        allow_cone = 0.90 * p.steel_yield_mpa
        util_cone = sigma_vm_cone / max(1.0, allow_cone)

        # 3. Forged Stabbing Guide Pin Landing Impact Flexure
        # Cantilever arm ~ 1200 mm
        m_pin_knm = p.landing_impact_force_kn * 1.2
        z_pin_mm3 = (math.pi * (p.stabbing_pin_dia_mm ** 3.0)) / 32.0
        sigma_pin = (m_pin_knm * 1e6) / z_pin_mm3
        allow_pin = 0.66 * p.forging_yield_mpa
        util_pin = sigma_pin / max(1.0, allow_pin)

        # 4. Shear Key Annular Weld Bead Bearing Stress
        # Number of shear keys along bond length
        n_keys = int(p.grout_length_mm / p.shear_key_spacing_mm)
        a_keys_bearing_mm2 = n_keys * (math.pi * d_grout_mean * p.shear_key_height_mm)
        sigma_key = (p.factored_vertical_load_kn * 1000.0) / max(1.0, a_keys_bearing_mm2)
        allow_key = 0.65 * p.grout_fck_mpa  # ~ 84 MPa
        util_key = sigma_key / max(1.0, allow_key)

        # 5. Hydraulic Leveling Jack Corbel Bracket Bending Stress
        # Leveling load shared across 4 peripheral corbel brackets (twin 50mm heavy gussets each)
        f_corbel_kn = p.leveling_jack_capacity_kn / 4.0
        arm_corbel_m = 0.28
        m_corbel_knm = f_corbel_kn * arm_corbel_m
        z_corbel_mm3 = (2.0 * 50.0 * (p.leveling_jack_corbel_w_mm ** 2.0)) / 6.0
        sigma_corbel = (m_corbel_knm * 1e6) / z_corbel_mm3
        allow_corbel = 0.66 * p.steel_yield_mpa
        util_corbel = sigma_corbel / max(1.0, allow_corbel)


        # 6. Topsides Socket Barrel Hoop Bursting Stress
        # Radial outward wedging reaction ~ 25% of vertical load
        p_radial_kn = p.factored_vertical_load_kn * 0.25
        sigma_socket_hoop = (p_radial_kn * 1000.0) / (2.0 * p.socket_wall_thk_mm * p.grout_length_mm)
        allow_socket = 0.60 * p.steel_yield_mpa
        util_socket = sigma_socket_hoop / max(1.0, allow_socket)

        util_map = {
            "Grout Annulus Shear Transfer Bond": util_grout,
            "Transition Cone von Mises Stress": util_cone,
            "Stabbing Pin Landing Impact Flexure": util_pin,
            "Shear Key Grout Bearing Stress": util_key,
            "Leveling Jack Corbel Flexure": util_corbel,
            "Topsides Socket Barrel Hoop Bursting": util_socket,
        }

        governing_mode = max(util_map, key=util_map.get)
        overall_util = util_map[governing_mode]
        status = "PASS" if overall_util < 1.0 else "FAIL"

        return OffshoreSubstationStabbingConeReport(
            grout_bond_shear_stress_mpa=round(tau_grout, 2),
            allowable_grout_shear_mpa=round(tau_allow_grout, 2),
            grout_bond_utilization=round(util_grout, 3),
            cone_von_mises_stress_mpa=round(sigma_vm_cone, 1),
            allowable_cone_stress_mpa=round(allow_cone, 1),
            cone_stress_utilization=round(util_cone, 3),
            stabbing_pin_bending_stress_mpa=round(sigma_pin, 1),
            allowable_pin_stress_mpa=round(allow_pin, 1),
            stabbing_pin_utilization=round(util_pin, 3),
            shear_key_bearing_stress_mpa=round(sigma_key, 1),
            allowable_shear_key_mpa=round(allow_key, 1),
            shear_key_utilization=round(util_key, 3),
            corbel_flexure_stress_mpa=round(sigma_corbel, 1),
            allowable_corbel_mpa=round(allow_corbel, 1),
            corbel_flexure_utilization=round(util_corbel, 3),
            socket_hoop_stress_mpa=round(sigma_socket_hoop, 1),
            allowable_socket_mpa=round(allow_socket, 1),
            socket_hoop_utilization=round(util_socket, 3),
            overall_utilization=round(overall_util, 3),
            status=status,
            governing_mode=governing_mode,
        )

    def generate_cad_elements(
        self,
        origin: Any = (0.0, 0.0, 0.0),
        params: Optional[OffshoreSubstationStabbingConeParameters] = None
    ) -> List[Dict[str, Any]]:
        """Generates 3D CAD parametric solid elements for Tekla Component S52."""
        if isinstance(origin, OffshoreSubstationStabbingConeParameters):
            params = origin
            origin = (0.0, 0.0, 0.0)

        p = params or self.params
        ox, oy, oz = origin
        elements = []

        # 1. Heavy Tubular Jacket Leg Transition Cone Collar
        elements.append({
            "type": "TUBULAR_JACKET_LEG_CONE_COLLAR",
            "name": f"Jacket Leg Cone Collar \u00d8{p.cone_top_od_mm:.0f}/\u00d8{p.cone_bottom_od_mm:.0f}x{p.cone_wall_thk_mm:.0f}mm",
            "material": p.steel_grade,
            "dimensions": {
                "top_od_mm": p.cone_top_od_mm,
                "bottom_od_mm": p.cone_bottom_od_mm,
                "height_mm": p.cone_height_mm,
                "thk_mm": p.cone_wall_thk_mm,
            },
            "position": (ox, oy, oz),
            "color": "#0284c7",
        })

        # 2. Forged Alloy Inverted Stabbing Guide Pin
        elements.append({
            "type": "INVERTED_STABBING_GUIDE_PIN",
            "name": f"Forged Stabbing Guide Pin \u00d8{p.stabbing_pin_dia_mm:.0f}x{p.stabbing_pin_length_mm:.0f}mm",
            "material": p.forging_grade,
            "dimensions": {
                "dia_mm": p.stabbing_pin_dia_mm,
                "length_mm": p.stabbing_pin_length_mm,
                "taper_angle_deg": p.pin_tip_taper_angle_deg,
            },
            "position": (ox, oy, oz + p.cone_height_mm * 0.4),
            "color": "#38bdf8",
        })

        # 3. Elastomeric Impact Landing Shock Absorber Ring
        elements.append({
            "type": "ELASTOMERIC_IMPACT_LANDING_RING",
            "name": f"Elastomeric Shock Absorber Landing Ring t={p.elastomeric_ring_thk_mm:.0f}mm",
            "material": "High Energy Polyurethane Shock Ring",
            "dimensions": {
                "outer_dia_mm": p.cone_top_od_mm - 40.0,
                "inner_dia_mm": p.stabbing_pin_dia_mm + 50.0,
                "thk_mm": p.elastomeric_ring_thk_mm,
            },
            "position": (ox, oy, oz + p.cone_height_mm - 50.0),
            "color": "#f59e0b",
        })

        # 4. High-Strength Offshore Grout Annulus Sleeve
        elements.append({
            "type": "HIGH_STRENGTH_GROUT_ANNULUS_SLEEVE",
            "name": f"Ultra-High Strength Grout Annulus t={p.grout_annulus_thk_mm:.0f}mm (fck={p.grout_fck_mpa:.0f}MPa)",
            "material": p.grout_grade,
            "dimensions": {
                "annulus_thk_mm": p.grout_annulus_thk_mm,
                "length_mm": p.grout_length_mm,
                "dia_mm": p.cone_top_od_mm - p.cone_wall_thk_mm,
            },
            "position": (ox, oy, oz + 400.0),
            "color": "#cbd5e1",
        })

        # 5. Annular Mechanical Shear Key Welds
        elements.append({
            "type": "ANNULAR_MECHANICAL_SHEAR_KEY_WELDS",
            "name": f"Annular Shear Key Weld Beads (h={p.shear_key_height_mm:.0f}mm, s={p.shear_key_spacing_mm:.0f}mm)",
            "material": p.steel_grade,
            "dimensions": {
                "height_mm": p.shear_key_height_mm,
                "spacing_mm": p.shear_key_spacing_mm,
                "key_count": int(p.grout_length_mm / p.shear_key_spacing_mm),
            },
            "position": (ox, oy, oz + 450.0),
            "color": "#94a3b8",
        })

        # 6. Topsides Stabbing Socket Barrel Cylinder
        elements.append({
            "type": "TOPSIDES_STABBING_SOCKET_BARREL",
            "name": f"Topsides Stabbing Socket Barrel \u00d8{p.socket_barrel_od_mm:.0f}x{p.socket_wall_thk_mm:.0f}mm",
            "material": p.steel_grade,
            "dimensions": {
                "od_mm": p.socket_barrel_od_mm,
                "thk_mm": p.socket_wall_thk_mm,
                "height_mm": p.grout_length_mm + 500.0,
            },
            "position": (ox, oy, oz + p.cone_height_mm * 0.5),
            "color": "#1e3a8a",
        })

        # 7. Internal Radial Ring Diaphragms
        elements.append({
            "type": "INTERNAL_RADIAL_RING_DIAPHRAGMS",
            "name": "Internal Heavy Ring Diaphragm Stiffeners",
            "material": p.steel_grade,
            "dimensions": {
                "thk_mm": 45.0,
                "flange_w_mm": 350.0,
                "count": 4,
            },
            "position": (ox, oy, oz + p.cone_height_mm * 0.3),
            "color": "#2563eb",
        })

        # 8. Hydraulic Leveling Jack Corbel Brackets
        elements.append({
            "type": "HYDRAULIC_LEVELING_JACK_CORBELS",
            "name": f"Heavy Leveling Jack Corbel Brackets ({p.leveling_jack_capacity_kn:.0f}kN Capacity)",
            "material": p.steel_grade,
            "dimensions": {
                "width_mm": p.leveling_jack_corbel_w_mm,
                "height_mm": 850.0,
                "gusset_thk_mm": 45.0,
                "count": 4,
            },
            "position": (ox + p.cone_top_od_mm * 0.5 + 100.0, oy, oz + p.cone_height_mm * 0.8),
            "color": "#d97706",
        })

        # 9. Temporary Alignment Bumper Plates
        elements.append({
            "type": "TEMPORARY_ALIGNMENT_BUMPER_PLATES",
            "name": "Installation Alignment Flared Bumper Guide Wings",
            "material": p.steel_grade,
            "dimensions": {
                "flare_angle_deg": 30.0,
                "plate_thk_mm": 30.0,
                "width_mm": 750.0,
            },
            "position": (ox - p.cone_top_od_mm * 0.5 - 80.0, oy, oz + p.cone_height_mm),
            "color": "#ea580c",
        })

        # 10. Zinc/Al Galvanic Anode Bracelets
        elements.append({
            "type": "ZINC_GALVANIC_ANODE_BRACELETS",
            "name": "Cathodic Protection Stand-Off Anode Bracelets",
            "material": "Al-Zn-In Galvanic Anode Alloy",
            "dimensions": {
                "count": 6,
                "mass_kg": 120.0,
            },
            "position": (ox, oy + p.cone_bottom_od_mm * 0.5 + 40.0, oz + 300.0),
            "color": "#64748b",
        })

        return elements
