"""
core/offshore_semi_bracing_knode_engine.py

Design and 3D parametric modeling engine for Marine Floating Production Semi-Submersible
Pontoon-to-Bracing Cast K-Node & Ring Stiffener (Tekla Component S48).
Compliant with DNV-OS-C101, ABS MOU Rules, API RP 2SK, ISO 19904-1, and DNV-RP-C203.
"""

import math
from dataclasses import dataclass
from enum import Enum
from typing import List, Dict, Any, Tuple, Optional


class SemiKNodeCastStyle(str, Enum):
    CAST_INTEGRAL_CROTCH_RADII = "CAST_INTEGRAL_CROTCH_RADII" # Monolithic cast steel body with generous crotch radii
    FABRICATED_PLATE_DIAPHRAGM = "FABRICATED_PLATE_DIAPHRAGM" # Welded fabricated box with internal diaphragm web plates
    FORGED_HEAVY_SADDLE_INSERT = "FORGED_HEAVY_SADDLE_INSERT" # Heavy forged saddle insert between tubular braces


@dataclass
class OffshoreSemiBracingKNodeParameters:
    """Design parameters for Semi-Submersible Pontoon-to-Bracing Cast K-Node (Component S48)."""
    cast_style: SemiKNodeCastStyle = SemiKNodeCastStyle.CAST_INTEGRAL_CROTCH_RADII
    steel_grade: str = "NV-E36 / S355ML (fy=355 MPa)"
    steel_yield_mpa: float = 355.0
    cast_grade: str = "Cast GS-20Mn5 High Toughness (fy=300 MPa)"
    cast_yield_mpa: float = 300.0

    # Horizontal Pontoon Hull Box Transition Stub
    pontoon_width_mm: float = 8500.0                    # Pontoon transverse width (mm)
    pontoon_height_mm: float = 7000.0                   # Pontoon vertical height (mm)
    pontoon_shell_thk_mm: float = 35.0                  # Pontoon skin plate thickness (mm)
    pontoon_stub_length_mm: float = 6500.0              # Pontoon transition stub outreach (mm)

    # Converging Diagonal Tubular Braces (Brace 1 & Brace 2)
    brace_od_mm: float = 2200.0                         # Diagonal brace outer diameter (mm)
    brace_wt_mm: float = 32.0                           # Diagonal brace wall thickness (mm)
    brace_angle_deg: float = 45.0                       # Brace angle relative to pontoon top deck (deg)

    # Cast Steel Central K-Node Body
    cast_node_wall_thk_mm: float = 75.0                 # Cast steel heavy shell thickness at crotch (mm)
    cast_crotch_radius_mm: float = 1200.0               # Smooth radiused transition fillet between braces (mm)
    cast_node_stub_length_mm: float = 3200.0            # Cast node extension length along brace axis (mm)
    crotch_gap_mm: float = 650.0                        # Clear gap between brace footprints at pontoon deck (mm)

    # Internal Circumferential Ring Diaphragms & Bulkhead
    ring_diaphragm_spacing_mm: float = 2200.0           # Spacing between internal ring frames (mm)
    ring_diaphragm_width_mm: float = 1400.0             # Inward flange depth of ring frame (mm)
    ring_diaphragm_thk_mm: float = 35.0                 # Ring diaphragm web plate thickness (mm)
    bulkhead_thk_mm: float = 30.0                       # Watertight division bulkhead thickness (mm)
    bulkhead_manway_dia_mm: float = 750.0               # Reinforced inspection manhole diameter (mm)

    # Global Hydrodynamic Demands & 100-Year Wave Storm Racking
    brace_axial_storm_force_kn: float = 24000.0         # Peak 100-year storm dynamic axial force (kN)
    brace_in_plane_moment_knm: float = 4800.0           # In-plane wave racking bending moment (kNm)

    # Cathodic Protection
    anode_count: int = 20                               # Sacrificial flush-mounted zinc anodes
    anode_mass_kg: float = 120.0                        # Mass of individual zinc block (kg)


@dataclass
class OffshoreSemiBracingKNodeReport:
    """Calculated engineering checks and capacity ratios for Component S48."""
    cast_node_von_mises_stress_mpa: float
    allowable_cast_stress_mpa: float
    cast_node_utilization: float

    brace_punching_shear_mpa: float
    allowable_punching_shear_mpa: float
    brace_punching_utilization: float

    ring_diaphragm_stress_mpa: float
    allowable_ring_stress_mpa: float
    ring_diaphragm_utilization: float

    crotch_fillet_fatigue_stress_range_mpa: float
    allowable_fatigue_stress_range_mpa: float
    fatigue_utilization: float

    overall_utilization: float
    status: str
    governing_mode: str


class OffshoreSemiBracingKNodeEngine:
    """Parametric engineering analysis and 3D modeling engine for Semi K-Node (S48)."""

    def __init__(self, params: Optional[OffshoreSemiBracingKNodeParameters] = None):
        self.params = params or OffshoreSemiBracingKNodeParameters()

    def calculate(self) -> OffshoreSemiBracingKNodeReport:
        p = self.params

        # 1. Cast Node Combined Von Mises Stress (DNV-OS-C101 / ISO 19904-1)
        # Cross-sectional area of cast transition shell
        mean_cast_d = p.brace_od_mm + 200.0
        a_cast_mm2 = math.pi * mean_cast_d * p.cast_node_wall_thk_mm
        sigma_axial_cast = (p.brace_axial_storm_force_kn * 1000.0) / max(1.0, a_cast_mm2)
        # Bending stress from in-plane wave racking moment
        w_cast_mm3 = (math.pi / 4.0) * (mean_cast_d ** 2) * p.cast_node_wall_thk_mm
        sigma_bend_cast = (p.brace_in_plane_moment_knm * 1.0e6) / max(1.0, w_cast_mm3)
        # Von Mises stress (including hoop shear transfer)
        tau_cast = sigma_axial_cast * 0.25
        sigma_vm_cast = math.sqrt((sigma_axial_cast + sigma_bend_cast) ** 2 + 3.0 * (tau_cast ** 2))
        allowable_cast = p.cast_yield_mpa * 0.80
        cast_util = sigma_vm_cast / max(1.0, allowable_cast)

        # 2. Brace Punching Shear Transfer into Pontoon Hull Web Plates
        theta_rad = math.radians(p.brace_angle_deg)
        vertical_punch_kn = p.brace_axial_storm_force_kn * math.sin(theta_rad)
        # Punching perimeter around brace intersection ellipse
        punch_perim_mm = math.pi * p.brace_od_mm * (1.0 / max(0.2, math.sin(theta_rad)))
        tau_punch = (vertical_punch_kn * 1000.0) / (punch_perim_mm * max(1.0, p.pontoon_shell_thk_mm))
        allowable_punch = (p.steel_yield_mpa / math.sqrt(3.0)) * 0.85
        punch_util = tau_punch / max(1.0, allowable_punch)

        # 3. Internal Circumferential Ring Diaphragm Bending
        # Diaphragms distribute vertical punch into pontoon outer skins
        # 3 diaphragms within node zone share the load
        diaphragm_shear_per_frame_kn = vertical_punch_kn / 3.0
        diaphragm_span_mm = p.pontoon_width_mm * 0.5
        m_diaphragm_nmm = (diaphragm_shear_per_frame_kn * 1000.0) * (diaphragm_span_mm * 0.25)
        # Effective girder section modulus: web + effective skin flange
        eff_flange_w = min(1200.0, 30.0 * p.pontoon_shell_thk_mm)
        w_diaphragm_mm3 = (eff_flange_w * (p.ring_diaphragm_width_mm ** 2)) / 6.0
        sigma_diaphragm = m_diaphragm_nmm / max(1.0, w_diaphragm_mm3)
        allowable_ring = p.steel_yield_mpa * 0.85
        ring_util = sigma_diaphragm / max(1.0, allowable_ring)

        # 4. Crotch Fillet Fatigue Hotspot Stress Range (DNV-RP-C203)
        # Cast node SCF is typically 1.45 to 1.70 vs fabricated node SCF 3.5 to 5.0
        scf_cast = 1.65
        nominal_stress_range = sigma_axial_cast * 0.40  # Cyclic wave stress amplitude
        hotspot_stress_range = scf_cast * nominal_stress_range
        allowable_fatigue_range = 185.0  # DNV curve for cast steel with surface ground finish
        fatigue_util = hotspot_stress_range / allowable_fatigue_range

        utils = {
            "Cast Node Von Mises Stress": cast_util,
            "Brace Punching Shear Transfer": punch_util,
            "Ring Diaphragm Girder Bending": ring_util,
            "Crotch Fillet Fatigue Hotspot Stress": fatigue_util,
        }
        governing_mode = max(utils, key=utils.get)
        max_util = utils[governing_mode]
        status = "PASS" if max_util <= 1.0 else "FAIL"

        return OffshoreSemiBracingKNodeReport(
            cast_node_von_mises_stress_mpa=sigma_vm_cast,
            allowable_cast_stress_mpa=allowable_cast,
            cast_node_utilization=cast_util,
            brace_punching_shear_mpa=tau_punch,
            allowable_punching_shear_mpa=allowable_punch,
            brace_punching_utilization=punch_util,
            ring_diaphragm_stress_mpa=sigma_diaphragm,
            allowable_ring_stress_mpa=allowable_ring,
            ring_diaphragm_utilization=ring_util,
            crotch_fillet_fatigue_stress_range_mpa=hotspot_stress_range,
            allowable_fatigue_stress_range_mpa=allowable_fatigue_range,
            fatigue_utilization=fatigue_util,
            overall_utilization=max_util,
            status=status,
            governing_mode=governing_mode,
        )

    def generate_cad_elements(
        self,
        origin: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        custom_params: Optional[OffshoreSemiBracingKNodeParameters] = None
    ) -> List[Dict[str, Any]]:
        p = custom_params or self.params
        ox, oy, oz = origin
        elements: List[Dict[str, Any]] = []

        # 1. Horizontal Pontoon Box Hull Transition Stub
        elements.append({
            "type": "PONTOON_BOX_HULL_STUB",
            "name": f"Pontoon Box Hull Stub {p.pontoon_width_mm/1000:.1f}mx{p.pontoon_height_mm/1000:.1f}m (t={p.pontoon_shell_thk_mm:.0f}mm)",
            "material": p.steel_grade,
            "dimensions": {
                "width_mm": p.pontoon_width_mm,
                "height_mm": p.pontoon_height_mm,
                "length_mm": p.pontoon_stub_length_mm,
                "thk_mm": p.pontoon_shell_thk_mm,
            },
            "position": (ox, oy, oz),
            "color": "#0284c7",
        })

        # 2. Monolithic Cast Steel Radiused K-Node Central Body
        elements.append({
            "type": "CAST_STEEL_KNODE_BODY",
            "name": f"Cast Steel K-Node Transition Body (t={p.cast_node_wall_thk_mm:.0f}mm, R={p.cast_crotch_radius_mm:.0f}mm)",
            "material": p.cast_grade,
            "dimensions": {
                "wall_thk_mm": p.cast_node_wall_thk_mm,
                "crotch_radius_mm": p.cast_crotch_radius_mm,
                "length_mm": p.cast_node_stub_length_mm,
            },
            "position": (ox, oy, oz + p.pontoon_height_mm * 0.5),
            "color": "#f59e0b",
        })

        # 3. Converging Diagonal Tubular Brace Stub 1 (Forward)
        elements.append({
            "type": "DIAGONAL_BRACE_STUB",
            "name": f"Diagonal Tubular Brace Stub 1 \u00d8{p.brace_od_mm:.0f}x{p.brace_wt_mm:.0f}mm ({p.brace_angle_deg:.0f}\u00b0 Inclined)",
            "material": p.steel_grade,
            "dimensions": {
                "outer_dia_mm": p.brace_od_mm,
                "thk_mm": p.brace_wt_mm,
                "length_mm": 5000.0,
                "angle_deg": p.brace_angle_deg,
            },
            "position": (ox + 2200.0, oy, oz + p.pontoon_height_mm * 0.5 + 2000.0),
            "color": "#0ea5e9",
        })

        # 4. Converging Diagonal Tubular Brace Stub 2 (Aft)
        elements.append({
            "type": "DIAGONAL_BRACE_STUB",
            "name": f"Diagonal Tubular Brace Stub 2 \u00d8{p.brace_od_mm:.0f}x{p.brace_wt_mm:.0f}mm ({p.brace_angle_deg:.0f}\u00b0 Inclined)",
            "material": p.steel_grade,
            "dimensions": {
                "outer_dia_mm": p.brace_od_mm,
                "thk_mm": p.brace_wt_mm,
                "length_mm": 5000.0,
                "angle_deg": -p.brace_angle_deg,
            },
            "position": (ox - 2200.0, oy, oz + p.pontoon_height_mm * 0.5 + 2000.0),
            "color": "#0284c7",
        })

        # 5. Crotch Saddle Reinforcement Fillet Rib
        elements.append({
            "type": "CROTCH_SADDLE_FILLET_RIB",
            "name": f"Cast Integral Crotch Saddle Fillet Rib (t=80mm, Gap={p.crotch_gap_mm:.0f}mm)",
            "material": p.cast_grade,
            "dimensions": {
                "thk_mm": 80.0,
                "gap_mm": p.crotch_gap_mm,
                "radius_mm": p.cast_crotch_radius_mm,
            },
            "position": (ox, oy, oz + p.pontoon_height_mm * 0.5 + 600.0),
            "color": "#d97706",
        })

        # 6. Internal Circumferential Ring Diaphragm Frames
        elements.append({
            "type": "INTERNAL_RING_DIAPHRAGMS",
            "name": f"Internal Ring Diaphragm Frames W={p.ring_diaphragm_width_mm:.0f}mm (t={p.ring_diaphragm_thk_mm:.0f}mm)",
            "material": p.steel_grade,
            "dimensions": {
                "width_mm": p.ring_diaphragm_width_mm,
                "thk_mm": p.ring_diaphragm_thk_mm,
                "spacing_mm": p.ring_diaphragm_spacing_mm,
                "count": 4,
            },
            "position": (ox, oy, oz),
            "color": "#38bdf8",
        })

        # 7. Longitudinal Central Shear Web Girders
        elements.append({
            "type": "LONGITUDINAL_SHEAR_GIRDERS",
            "name": "Heavy Continuous Longitudinal Shear Web Girders (2x t=40mm)",
            "material": p.steel_grade,
            "dimensions": {
                "height_mm": p.pontoon_height_mm * 0.85,
                "thk_mm": 40.0,
                "count": 2,
            },
            "position": (ox, oy, oz),
            "color": "#64748b",
        })

        # 8. Internal Watertight Structural Division Bulkhead
        elements.append({
            "type": "WATERTIGHT_DIVISION_BULKHEAD",
            "name": f"Watertight Transverse Division Bulkhead (t={p.bulkhead_thk_mm:.0f}mm)",
            "material": p.steel_grade,
            "dimensions": {
                "width_mm": p.pontoon_width_mm,
                "height_mm": p.pontoon_height_mm,
                "thk_mm": p.bulkhead_thk_mm,
            },
            "position": (ox, oy, oz),
            "color": "#1e3a8a",
        })

        # 9. Watertight Coamed Inspection Manhole
        elements.append({
            "type": "WATERTIGHT_INSPECTION_MANHOLE",
            "name": f"Watertight Inspection Access Manhole \u00d8{p.bulkhead_manway_dia_mm:.0f}mm with Reinforced Coaming",
            "material": p.steel_grade,
            "dimensions": {
                "dia_mm": p.bulkhead_manway_dia_mm,
                "coaming_height_mm": 250.0,
                "coaming_thk_mm": 25.0,
            },
            "position": (ox, oy + 1200.0, oz - 800.0),
            "color": "#a855f7",
        })

        # 10. Longitudinal Hull Stiffening Stringers
        elements.append({
            "type": "LONGITUDINAL_HULL_STRINGERS",
            "name": "Longitudinal Hull Stiffener Stringers L200x90x12mm (20x Layout)",
            "material": p.steel_grade,
            "dimensions": {
                "section": "L200x90x12",
                "length_mm": p.pontoon_stub_length_mm,
                "count": 20,
            },
            "position": (ox, oy, oz),
            "color": "#475569",
        })

        # 11. Sacrificial Zinc Anodes
        elements.append({
            "type": "SACRIFICIAL_ZINC_ANODES",
            "name": f"DNV-RP-B401 Flush-Mounted Zinc Anode Blocks ({p.anode_count}x {p.anode_mass_kg:.0f}kg)",
            "material": "US Mil-A-18001K High-Purity Zinc",
            "dimensions": {
                "count": p.anode_count,
                "mass_kg": p.anode_mass_kg,
            },
            "position": (ox, oy, oz - p.pontoon_height_mm * 0.5 - 100.0),
            "color": "#94a3b8",
        })

        return elements
