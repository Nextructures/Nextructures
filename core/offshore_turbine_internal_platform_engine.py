"""
core/offshore_turbine_internal_platform_engine.py

Offshore Wind Turbine Monopile Internal Cable Deck & Access Air-Tight Platform Engine
Compliant with DNV-ST-0126 (Support structures for wind turbines), DNV-ST-0145 (Offshore substations),
ISO 19902 (Fixed Steel Offshore Structures), and EN ISO 14122.
Tekla Macro S49.
"""

from dataclasses import dataclass, field
from enum import Enum
import math
from typing import Dict, Any, List, Tuple


class InternalPlatformType(Enum):
    AIRTIGHT_AIRLOCK_DECK = "AIRTIGHT_AIRLOCK_DECK"
    OPEN_GRATING_CABLE_DECK = "OPEN_GRATING_CABLE_DECK"
    TRANSITION_PIECE_HANG_OFF = "TRANSITION_PIECE_HANG_OFF"


@dataclass
class OffshoreTurbineInternalPlatformParameters:
    platform_type: InternalPlatformType = InternalPlatformType.AIRTIGHT_AIRLOCK_DECK
    steel_grade: str = "S355ML"
    steel_yield_mpa: float = 355.0
    steel_uts_mpa: float = 490.0
    monopile_internal_dia_mm: float = 7200.0    # Monopile ID at internal deck level
    ring_girder_depth_mm: float = 450.0         # Welded perimeter ring projection inward
    ring_girder_thk_mm: float = 35.0            # Perimeter ring flange plate thickness
    spoke_beam_count: int = 8                   # Number of radial spoke girders
    spoke_beam_profile: str = "HE 300 B"        # Profile for radial beams
    spoke_beam_depth_mm: float = 300.0
    spoke_beam_width_mm: float = 300.0
    spoke_beam_tf_mm: float = 19.0
    spoke_beam_tw_mm: float = 11.0
    membrane_plate_thk_mm: float = 12.0         # Continuous airtight deck steel skin
    cable_hangoff_aperture_count: int = 3       # Array power cable pull-in apertures
    cable_aperture_dia_mm: float = 355.0        # Penetration conduit tube OD
    winch_pull_load_kn: float = 350.0           # Dynamic cable pull-in winch rated pull
    deck_live_load_kpa: float = 5.0             # General pedestrian/maintenance live load
    internal_pressure_differential_kpa: float = 15.0 # Positive/negative air seal differential
    access_hatch_size_mm: float = 1000.0        # Square airtight personnel hatch
    central_hub_dia_mm: float = 800.0           # Central connection hub node diameter


@dataclass
class OffshoreTurbineInternalPlatformReport:
    spoke_bending_moment_knm: float
    spoke_bending_stress_mpa: float
    allowable_spoke_bending_mpa: float
    spoke_bending_utilization: float
    spoke_shear_stress_mpa: float
    allowable_spoke_shear_mpa: float
    spoke_shear_utilization: float
    membrane_pressure_stress_mpa: float
    allowable_membrane_stress_mpa: float
    membrane_pressure_utilization: float
    ring_girder_weld_stress_mpa: float
    allowable_ring_weld_mpa: float
    ring_girder_weld_utilization: float
    winch_skid_crippling_stress_mpa: float
    allowable_winch_crippling_mpa: float
    winch_skid_crippling_utilization: float
    hatch_coaming_stress_mpa: float
    allowable_hatch_stress_mpa: float
    hatch_coaming_utilization: float
    overall_utilization: float
    status: str
    governing_mode: str


class OffshoreTurbineInternalPlatformEngine:
    """
    Parametric calculation and CAD generation engine for Offshore Turbine Internal Platform (Tekla S49).
    """

    def __init__(self, params: OffshoreTurbineInternalPlatformParameters = None):
        self.params = params or OffshoreTurbineInternalPlatformParameters()

    def calculate(self) -> OffshoreTurbineInternalPlatformReport:
        p = self.params
        fy = p.steel_yield_mpa
        mod_e = 205000.0  # MPa

        # Geometry
        radius_deck_m = (p.monopile_internal_dia_mm / 2.0) / 1000.0  # 3.6 m
        r_hub_m = (p.central_hub_dia_mm / 2.0) / 1000.0  # 0.4 m
        spoke_span_m = radius_deck_m - r_hub_m  # 3.2 m

        # 1. Radial Spoke Girder Bending (DNV-ST-0126 / ISO 19902)
        # Tributary sector area per spoke
        area_total_m2 = math.pi * (radius_deck_m ** 2.0)
        area_sector_m2 = area_total_m2 / p.spoke_beam_count
        # Factored uniform distributed load on sector: dead load (1.2 kPa) + live load (5.0 kPa)
        w_area_kpa = 1.20 * 1.50 + 1.50 * p.deck_live_load_kpa  # ~9.3 kPa
        w_total_sector_kn = w_area_kpa * area_sector_m2
        # Distributed load along spoke (approx triangular / trapezoidal, equivalent uniform)
        w_equiv_kn_m = w_total_sector_kn / spoke_span_m
        m_dist_knm = (w_equiv_kn_m * (spoke_span_m ** 2.0)) / 8.0

        # Concentrated dynamic winch pull-in load: winch placed at midspan of 2 primary spokes
        # Factored winch load: 1.35 DAF * 350 kN / 2 spokes = 236.25 kN
        p_winch_kn = (1.35 * p.winch_pull_load_kn) / 2.0
        m_winch_knm = (p_winch_kn * spoke_span_m) / 4.0
        m_spoke_knm = m_dist_knm + m_winch_knm

        # Section modulus of HE 300 B
        # h = 300, b = 300, tf = 19, tw = 11
        h = p.spoke_beam_depth_mm
        b = p.spoke_beam_width_mm
        tf = p.spoke_beam_tf_mm
        tw = p.spoke_beam_tw_mm
        i_x = (b * (h ** 3.0) - (b - tw) * ((h - 2 * tf) ** 3.0)) / 12.0
        wel_x = i_x / (h / 2.0)  # mm3
        sigma_spoke_mpa = (m_spoke_knm * 1e6) / wel_x
        allow_spoke_mpa = 0.66 * fy
        spoke_bending_util = sigma_spoke_mpa / max(allow_spoke_mpa, 1.0)

        # 2. Spoke Girder Web Shear
        v_spoke_kn = (w_equiv_kn_m * spoke_span_m / 2.0) + (p_winch_kn / 2.0)
        area_web_mm2 = h * tw
        tau_spoke_mpa = (v_spoke_kn * 1000.0) / area_web_mm2
        allow_shear_mpa = 0.40 * fy
        spoke_shear_util = tau_spoke_mpa / max(allow_shear_mpa, 1.0)

        # 3. Airtight Deck Membrane Plate Bending under Internal Pressure (15 kPa)
        # Sector plate spanning between spokes: chord spacing at perimeter c = 2 * R * sin(pi / N)
        theta_rad = (2.0 * math.pi) / p.spoke_beam_count
        span_chord_mm = 2.0 * (radius_deck_m * 1000.0) * math.sin(theta_rad / 2.0)  # ~2755 mm
        # With radial and intermediate stiffeners, effective plate panel aspect ratio ~ 1.5, span ~ 900 mm
        b_panel_mm = span_chord_mm / 3.0  # ~918 mm
        p_diff_mpa = p.internal_pressure_differential_kpa / 1000.0  # 0.015 MPa
        # Bending stress for plate fixed along ribs: sigma = beta * p * (b / t)^2, beta ~ 0.50
        sigma_membrane_mpa = 0.50 * p_diff_mpa * ((b_panel_mm / p.membrane_plate_thk_mm) ** 2.0)
        allow_membrane_mpa = 0.75 * fy
        membrane_util = sigma_membrane_mpa / max(allow_membrane_mpa, 1.0)

        # 4. Monopile Perimeter Ring Girder Weld Shear
        # Total platform vertical reaction on ring girder
        total_platform_vert_kn = (w_area_kpa * area_total_m2) + (1.35 * p.winch_pull_load_kn)
        circ_ring_mm = math.pi * p.monopile_internal_dia_mm
        # Continuous double fillet weld 10 mm throat
        a_weld_mm = 10.0
        weld_shear_area_mm2 = circ_ring_mm * a_weld_mm * 2.0
        tau_ring_weld_mpa = (total_platform_vert_kn * 1000.0) / weld_shear_area_mm2
        allow_ring_weld_mpa = 0.45 * fy
        ring_weld_util = tau_ring_weld_mpa / max(allow_ring_weld_mpa, 1.0)

        # 5. Winch Skid Mounting Grillage Web Crippling (AISC 360)
        # Bearing length N = 250 mm, k = tf + r = 19 + 27 = 46 mm
        n_bearing = 250.0
        k_dist = 46.0
        # Web crippling capacity: P_w = 0.80 * tw^2 * [1 + 3 * (N / d) * (tw / tf)^1.5] * sqrt(E * fy * tf / tw)
        p_crip_kn = 0.80 * (tw ** 2.0) * (1.0 + 3.0 * (n_bearing / h) * ((tw / tf) ** 1.5)) * math.sqrt(mod_e * fy * tf / tw) / 1000.0
        winch_crip_util = p_winch_kn / max(p_crip_kn, 1.0)
        sigma_crip_mpa = (p_winch_kn * 1000.0) / (tw * (n_bearing + 2.0 * k_dist))
        allow_crip_mpa = 0.75 * fy

        # 6. Airtight Access Hatch Coaming Stiffener Check
        # Personnel impact load 5.0 kN on hatch edge curb (1000 mm span)
        m_hatch_knm = (5.0 * (p.access_hatch_size_mm / 1000.0)) / 4.0  # 1.25 kNm
        # Coaming curb plate: 150 mm high x 12 mm thick
        wel_hatch = (12.0 * (150.0 ** 2.0)) / 6.0  # mm3
        sigma_hatch_mpa = (m_hatch_knm * 1e6) / wel_hatch
        allow_hatch_mpa = 0.66 * fy
        hatch_util = sigma_hatch_mpa / max(allow_hatch_mpa, 1.0)

        # Overall Status & Governing Mode
        checks = [
            ("Radial Spoke Bending", spoke_bending_util),
            ("Radial Spoke Web Shear", spoke_shear_util),
            ("Membrane Plate Pressure Bending", membrane_util),
            ("Ring Girder Weld Shear", ring_weld_util),
            ("Winch Skid Web Crippling", winch_crip_util),
            ("Access Hatch Coaming Bending", hatch_util),
        ]
        checks.sort(key=lambda c: c[1], reverse=True)
        gov_mode, max_util = checks[0]
        status = "PASS" if max_util <= 1.0 else "FAIL"

        return OffshoreTurbineInternalPlatformReport(
            spoke_bending_moment_knm=round(m_spoke_knm, 1),
            spoke_bending_stress_mpa=round(sigma_spoke_mpa, 1),
            allowable_spoke_bending_mpa=round(allow_spoke_mpa, 1),
            spoke_bending_utilization=round(spoke_bending_util, 3),
            spoke_shear_stress_mpa=round(tau_spoke_mpa, 2),
            allowable_spoke_shear_mpa=round(allow_shear_mpa, 1),
            spoke_shear_utilization=round(spoke_shear_util, 3),
            membrane_pressure_stress_mpa=round(sigma_membrane_mpa, 1),
            allowable_membrane_stress_mpa=round(allow_membrane_mpa, 1),
            membrane_pressure_utilization=round(membrane_util, 3),
            ring_girder_weld_stress_mpa=round(tau_ring_weld_mpa, 2),
            allowable_ring_weld_mpa=round(allow_ring_weld_mpa, 1),
            ring_girder_weld_utilization=round(ring_weld_util, 3),
            winch_skid_crippling_stress_mpa=round(sigma_crip_mpa, 1),
            allowable_winch_crippling_mpa=round(allow_crip_mpa, 1),
            winch_skid_crippling_utilization=round(winch_crip_util, 3),
            hatch_coaming_stress_mpa=round(sigma_hatch_mpa, 1),
            allowable_hatch_stress_mpa=round(allow_hatch_mpa, 1),
            hatch_coaming_utilization=round(hatch_util, 3),
            overall_utilization=round(max_util, 3),
            status=status,
            governing_mode=gov_mode,
        )

    def generate_3d_solids(self) -> List[Dict[str, Any]]:
        """
        Generate >= 12 parametric 3D CAD solid primitives representing the internal platform.
        """
        p = self.params
        solids = []

        # 1. Monopile Internal Perimeter Ring Girder Flange
        solids.append({
            "name": "perimeter_ring_girder_flange",
            "type": "ring",
            "outer_radius": p.monopile_internal_dia_mm / 2.0,
            "inner_radius": (p.monopile_internal_dia_mm / 2.0) - p.ring_girder_depth_mm,
            "height": p.ring_girder_thk_mm,
            "position": [0.0, 0.0, -p.ring_girder_thk_mm / 2.0],
            "material": p.steel_grade,
            "color": "#334155",
            "description": "Perimeter ring girder welded to monopile interior"
        })

        # 2. Central Hub Cylindrical Drum Node
        solids.append({
            "name": "central_hub_drum_node",
            "type": "cylinder",
            "radius": p.central_hub_dia_mm / 2.0,
            "height": p.spoke_beam_depth_mm,
            "position": [0.0, 0.0, -p.spoke_beam_depth_mm / 2.0],
            "material": p.steel_grade,
            "color": "#0284C7",
            "description": "Central structural radial hub node drum"
        })

        # 3. Radial Spoke Girders (8 radial HE 300 B beams)
        r_outer = (p.monopile_internal_dia_mm / 2.0) - p.ring_girder_depth_mm / 2.0
        r_inner = p.central_hub_dia_mm / 2.0
        spoke_length = r_outer - r_inner
        mid_r = (r_outer + r_inner) / 2.0

        for i in range(p.spoke_beam_count):
            angle_rad = (2.0 * math.pi * i) / p.spoke_beam_count
            cx = mid_r * math.cos(angle_rad)
            cy = mid_r * math.sin(angle_rad)
            angle_deg = math.degrees(angle_rad)
            solids.append({
                "name": f"radial_spoke_girder_{i+1}",
                "type": "box",
                "dimensions": [spoke_length, p.spoke_beam_width_mm, p.spoke_beam_depth_mm],
                "position": [cx, cy, -p.spoke_beam_depth_mm / 2.0],
                "rotation": [0.0, 0.0, angle_deg],
                "material": p.steel_grade,
                "color": "#475569",
                "description": f"Radial structural HE 300 B spoke girder {i+1}"
            })

        # 4. Continuous Airtight Deck Plating
        solids.append({
            "name": "airtight_membrane_deck_plate",
            "type": "cylinder",
            "radius": (p.monopile_internal_dia_mm / 2.0) - 20.0,
            "height": p.membrane_plate_thk_mm,
            "position": [0.0, 0.0, p.membrane_plate_thk_mm / 2.0],
            "material": p.steel_grade,
            "color": "#64748B",
            "description": "Welded airtight gas seal steel membrane deck plate"
        })

        # 5. Array Cable Hang-Off Conduits (3 units)
        for i in range(p.cable_hangoff_aperture_count):
            angle_rad = math.radians(60.0 + i * 40.0)
            dist_r = (p.monopile_internal_dia_mm / 2.0) * 0.65
            px = dist_r * math.cos(angle_rad)
            py = dist_r * math.sin(angle_rad)
            solids.append({
                "name": f"cable_conduit_sleeve_{i+1}",
                "type": "cylinder",
                "radius": p.cable_aperture_dia_mm / 2.0,
                "height": 600.0,
                "position": [px, py, 0.0],
                "material": "S355ML",
                "color": "#0D9488",
                "description": f"Submarine array cable penetration conduit sleeve {i+1}"
            })
            solids.append({
                "name": f"cable_split_clamp_collar_{i+1}",
                "type": "cylinder",
                "radius": (p.cable_aperture_dia_mm / 2.0) + 40.0,
                "height": 80.0,
                "position": [px, py, 260.0],
                "material": "42CrMo4",
                "color": "#F59E0B",
                "description": f"Upper hang-off split clamp collar for cable {i+1}"
            })

        # 6. Winch Mounting Foundation Skid Grillage Beams
        solids.append({
            "name": "winch_skid_longitudinal_beam_1",
            "type": "box",
            "dimensions": [1400.0, 180.0, 200.0],
            "position": [-900.0, 400.0, 100.0 + p.membrane_plate_thk_mm],
            "material": p.steel_grade,
            "color": "#DC2626",
            "description": "Dynamic cable pull-in winch mounting foundation beam 1"
        })
        solids.append({
            "name": "winch_skid_longitudinal_beam_2",
            "type": "box",
            "dimensions": [1400.0, 180.0, 200.0],
            "position": [-900.0, -400.0, 100.0 + p.membrane_plate_thk_mm],
            "material": p.steel_grade,
            "color": "#DC2626",
            "description": "Dynamic cable pull-in winch mounting foundation beam 2"
        })

        # 7. Airtight Personnel Access Hatch Coaming & Lid
        hatch_x = 900.0
        hatch_y = -900.0
        solids.append({
            "name": "airtight_hatch_coaming_curb",
            "type": "box",
            "dimensions": [p.access_hatch_size_mm, p.access_hatch_size_mm, 200.0],
            "position": [hatch_x, hatch_y, 100.0 + p.membrane_plate_thk_mm],
            "material": p.steel_grade,
            "color": "#EAB308",
            "description": "Square raised coaming curb for airtight personnel hatch"
        })
        solids.append({
            "name": "airtight_hatch_hinged_lid",
            "type": "box",
            "dimensions": [p.access_hatch_size_mm + 40.0, p.access_hatch_size_mm + 40.0, 25.0],
            "position": [hatch_x, hatch_y, 212.5 + p.membrane_plate_thk_mm],
            "material": "Al-Marine",
            "color": "#F97316",
            "description": "Hinged gas-tight access hatch door cover with rubber gasket"
        })

        # 8. Copper Equipotential Lightning Earthing Busbar
        solids.append({
            "name": "copper_earthing_busbar_ring",
            "type": "ring",
            "outer_radius": (p.monopile_internal_dia_mm / 2.0) - p.ring_girder_depth_mm - 50.0,
            "inner_radius": (p.monopile_internal_dia_mm / 2.0) - p.ring_girder_depth_mm - 110.0,
            "height": 10.0,
            "position": [0.0, 0.0, 5.0 + p.membrane_plate_thk_mm],
            "material": "Electrolytic Copper",
            "color": "#D97706",
            "description": "Equipotential copper grounding ring busbar for lightning and cathodic bonding"
        })

        return solids

    generate_cad_elements = generate_3d_solids
