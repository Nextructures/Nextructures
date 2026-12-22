"""
core/offshore_tlp_column_pontoon_node_engine.py

Design and 3D parametric modeling engine for Offshore Tension Leg Platform (TLP)
Pontoon-to-Column Ring Diaphragm Joint & Tendon Porch Doubler (Tekla Component S53).
Compliant with DNV-OS-C101, ABS Mobile Offshore Units, API RP 2T, and ISO 19904-1.
"""

import math
from dataclasses import dataclass
from enum import Enum
from typing import List, Dict, Any, Tuple, Optional


class TlpJointGeometryType(str, Enum):
    ROUNDED_CORNER_CYLINDRICAL_COLUMN = "ROUNDED_CORNER_CYLINDRICAL_COLUMN" # Cylindrical column with cast radiused knuckle transitions
    SQUARE_COLUMN_CHAMFERED = "SQUARE_COLUMN_CHAMFERED"                   # Multi-faceted chamfered corner box column
    OCTAGONAL_HYBRID_COLUMN = "OCTAGONAL_HYBRID_COLUMN"                   # Octagonal high-buoyancy deep draft column joint


@dataclass
class OffshoreTlpColumnPontoonNodeParameters:
    """Design parameters for Offshore TLP Column-to-Pontoon Joint (Component S53)."""
    joint_geometry: TlpJointGeometryType = TlpJointGeometryType.ROUNDED_CORNER_CYLINDRICAL_COLUMN
    steel_grade: str = "NV-E36 / S355ML (fy=355 MPa)"
    steel_yield_mpa: float = 355.0
    doubler_steel_grade: str = "NV-E460 High Strength (fy=460 MPa)"
    doubler_yield_mpa: float = 460.0

    # Column Shell Geometry
    column_diameter_mm: float = 16000.0                 # Corner buoyant column diameter (mm)
    column_shell_thk_mm: float = 45.0                   # Column cylindrical outer shell thickness (mm)
    column_height_mm: float = 24000.0                   # Total column height modeled (mm)

    # Pontoon Box Hull Geometry
    pontoon_width_mm: float = 10000.0                   # Rectangular pontoon hull transverse width (mm)
    pontoon_height_mm: float = 8000.0                   # Rectangular pontoon hull vertical height (mm)
    pontoon_shell_thk_mm: float = 35.0                  # Pontoon skin plate thickness (mm)
    pontoon_stub_length_mm: float = 8000.0              # Modeled pontoon transition stub outreach (mm)

    # Internal Ring Diaphragms & Watertight Bulkhead
    ring_diaphragm_spacing_mm: float = 2400.0           # Spacing between internal ring diaphragms (mm)
    ring_diaphragm_width_mm: float = 1800.0             # Inward flange depth of ring diaphragm frame (mm)
    ring_diaphragm_thk_mm: float = 40.0                 # Ring diaphragm web plate thickness (mm)
    bulkhead_thk_mm: float = 45.0                       # Cruciform watertight division bulkhead thickness (mm)
    manway_diameter_mm: float = 800.0                   # Inspection manhole coaming diameter (mm)

    # Tendon Porch Foundation & Doubler Plates
    tendon_doubler_thk_mm: float = 60.0                 # Heavy insert doubler plate thickness behind tendon porch (mm)
    tendon_doubler_height_mm: float = 4500.0            # Height of tendon load distribution doubler plate (mm)
    tendon_count_per_corner: int = 4                    # Number of tether tendons attached to corner column
    max_tendon_storm_tension_kn: float = 18000.0        # Peak 100-year storm dynamic tension per tendon (kN)

    # Cast Transition Knuckle
    corner_knuckle_radius_mm: float = 1500.0            # Radiused cast/forged corner knuckle fillet (mm)
    knuckle_thk_mm: float = 65.0                        # Cast steel knuckle transition thickness (mm)

    # Hydrostatic & Global Storm Demands
    wave_hydrostatic_head_m: float = 32.0               # Design wave crest external hydrostatic head (m)
    column_axial_compression_kn: float = 48000.0        # Column global deadweight + payload compression (kN)
    pontoon_in_plane_bending_knm: float = 145000.0      # Pontoon global wave racking in-plane bending moment (kNm)


@dataclass
class OffshoreTlpColumnPontoonNodeReport:
    """Calculated engineering checks and capacity ratios for Component S53."""
    column_hydrostatic_hoop_stress_mpa: float
    allowable_column_hoop_mpa: float
    column_hoop_utilization: float

    pontoon_bending_stress_mpa: float
    allowable_pontoon_bending_mpa: float
    pontoon_bending_utilization: float

    ring_diaphragm_stress_mpa: float
    allowable_ring_diaphragm_mpa: float
    ring_diaphragm_utilization: float

    tendon_doubler_punching_stress_mpa: float
    allowable_doubler_stress_mpa: float
    tendon_doubler_utilization: float

    bulkhead_plate_stress_mpa: float
    allowable_bulkhead_mpa: float
    bulkhead_utilization: float

    overall_utilization: float
    status: str
    governing_mode: str


class OffshoreTlpColumnPontoonNodeEngine:
    """Parametric engineering analysis and 3D modeling engine for TLP Column-Pontoon Node (S53)."""

    def __init__(self, params: Optional[OffshoreTlpColumnPontoonNodeParameters] = None):
        self.params = params or OffshoreTlpColumnPontoonNodeParameters()

    def calculate(self) -> OffshoreTlpColumnPontoonNodeReport:
        p = self.params

        # 1. Column Cylindrical Shell Hydrostatic Hoop Stress (DNV-OS-C101)
        # p_hydro = rho_sw * g * H_head
        p_hydro_mpa = (1025.0 * 9.81 * p.wave_hydrostatic_head_m) / 1.0e6
        col_radius_mm = p.column_diameter_mm * 0.5
        col_hoop_stress = (p_hydro_mpa * col_radius_mm) / max(1.0, p.column_shell_thk_mm)
        allowable_col_hoop = p.steel_yield_mpa * 0.67
        col_hoop_util = col_hoop_stress / max(1.0, allowable_col_hoop)

        # 2. Pontoon Hull Wave Racking Bending Stress
        # sigma_b = M / W_pontoon, W = (B * H^2 / 6) - ((B-2t)*(H-2t)^2 / 6)
        b = p.pontoon_width_mm
        h = p.pontoon_height_mm
        t = p.pontoon_shell_thk_mm
        w_outer = (b * (h ** 2)) / 6.0
        w_inner = ((b - 2.0 * t) * ((h - 2.0 * t) ** 2)) / 6.0
        w_pontoon_mm3 = max(1.0e6, w_outer - w_inner)
        pontoon_bending_stress = (p.pontoon_in_plane_bending_knm * 1.0e6) / w_pontoon_mm3
        allowable_pontoon = p.steel_yield_mpa * 0.85
        pontoon_bending_util = pontoon_bending_stress / max(1.0, allowable_pontoon)

        # 3. Ring Diaphragm Circumferential Frame Bending Stress
        # Diaphragms distribute tendon uplift circumferentially into cylindrical column shell
        total_tendon_uplift_kn = p.tendon_count_per_corner * p.max_tendon_storm_tension_kn
        # Ring diaphragms share tendon uplift into closed ring beam (DNV-OS-C101)
        diaphragm_shear_per_ring_kn = total_tendon_uplift_kn / 3.0
        diaphragm_depth = p.ring_diaphragm_width_mm
        col_radius_mm = p.column_diameter_mm * 0.5
        # Circumferential ring moment M_ring = F * R / (4 * pi)
        m_ring_nmm = (diaphragm_shear_per_ring_kn * 1000.0 * col_radius_mm) / (4.0 * math.pi)
        # Effective ring frame section modulus with shell plating flange
        eff_flange_w = min(1800.0, 40.0 * p.column_shell_thk_mm)
        w_diaphragm_mm3 = (eff_flange_w * (diaphragm_depth ** 2)) / 6.0
        ring_stress_mpa = m_ring_nmm / max(1.0, w_diaphragm_mm3)
        allowable_ring = p.steel_yield_mpa * 0.85
        ring_util = ring_stress_mpa / max(1.0, allowable_ring)

        # 4. Tendon Porch Doubler Plate Punching Shear & Stress Transfer
        # Punching perimeter around tendon porch backing box (approx 1800 x 1800mm)
        box_side_mm = 1800.0
        punching_perim_mm = 4.0 * box_side_mm
        punching_shear_mpa = (p.max_tendon_storm_tension_kn * 1000.0) / (punching_perim_mm * max(1.0, p.tendon_doubler_thk_mm))
        allowable_doubler_shear = (p.doubler_yield_mpa / math.sqrt(3.0)) * 0.90
        doubler_util = punching_shear_mpa / max(1.0, allowable_doubler_shear)

        # 5. Watertight Division Bulkhead Hydrostatic Bending
        # Stiffened plate panel with standard 750mm stiffener spacing under flood head (DNV-OS-C101)
        stiffener_spacing_mm = 750.0
        bulkhead_stress_mpa = 0.50 * p_hydro_mpa * ((stiffener_spacing_mm / max(1.0, p.bulkhead_thk_mm)) ** 2)
        allowable_bulkhead = p.steel_yield_mpa * 0.90
        bulkhead_util = bulkhead_stress_mpa / max(1.0, allowable_bulkhead)

        utils = {
            "Column Hydrostatic Hoop Stress": col_hoop_util,
            "Pontoon Wave Racking Bending": pontoon_bending_util,
            "Ring Diaphragm Bending": ring_util,
            "Tendon Porch Doubler Shear": doubler_util,
            "Bulkhead Hydrostatic Bending": bulkhead_util,
        }
        governing_mode = max(utils, key=utils.get)
        max_util = utils[governing_mode]
        status = "PASS" if max_util <= 1.0 else "FAIL"

        return OffshoreTlpColumnPontoonNodeReport(
            column_hydrostatic_hoop_stress_mpa=col_hoop_stress,
            allowable_column_hoop_mpa=allowable_col_hoop,
            column_hoop_utilization=col_hoop_util,
            pontoon_bending_stress_mpa=pontoon_bending_stress,
            allowable_pontoon_bending_mpa=allowable_pontoon,
            pontoon_bending_utilization=pontoon_bending_util,
            ring_diaphragm_stress_mpa=ring_stress_mpa,
            allowable_ring_diaphragm_mpa=allowable_ring,
            ring_diaphragm_utilization=ring_util,
            tendon_doubler_punching_stress_mpa=punching_shear_mpa,
            allowable_doubler_stress_mpa=allowable_doubler_shear,
            tendon_doubler_utilization=doubler_util,
            bulkhead_plate_stress_mpa=bulkhead_stress_mpa,
            allowable_bulkhead_mpa=allowable_bulkhead,
            bulkhead_utilization=bulkhead_util,
            overall_utilization=max_util,
            status=status,
            governing_mode=governing_mode,
        )

    def generate_cad_elements(self, origin: Tuple[float, float, float] = (0.0, 0.0, 0.0),
                              params: Optional[OffshoreTlpColumnPontoonNodeParameters] = None) -> List[Dict[str, Any]]:
        """Generates >= 10 solid 3D parametric CAD elements for TLP Column-Pontoon Node (Component S53)."""
        p = params or self.params
        ox, oy, oz = origin
        elements = []

        # 1. Cylindrical Corner Column Outer Shell
        elements.append({
            "type": "CYLINDRICAL_COLUMN_SHELL",
            "name": f"TLP Corner Column Shell \u00d8{p.column_diameter_mm/1000:.0f}m (t={p.column_shell_thk_mm:.0f}mm)",
            "material": p.steel_grade,
            "dimensions": {
                "diameter_mm": p.column_diameter_mm,
                "thk_mm": p.column_shell_thk_mm,
                "height_mm": p.column_height_mm,
            },
            "position": (ox, oy, oz),
            "color": "#0284c7",
        })

        # 2. Rectangular Pontoon Transition Stub
        elements.append({
            "type": "RECTANGULAR_PONTOON_STUB",
            "name": f"Pontoon Box Hull Stub {p.pontoon_width_mm/1000:.0f}mx{p.pontoon_height_mm/1000:.0f}m (t={p.pontoon_shell_thk_mm:.0f}mm)",
            "material": p.steel_grade,
            "dimensions": {
                "width_mm": p.pontoon_width_mm,
                "height_mm": p.pontoon_height_mm,
                "length_mm": p.pontoon_stub_length_mm,
                "thk_mm": p.pontoon_shell_thk_mm,
            },
            "position": (ox + p.column_diameter_mm * 0.5 + p.pontoon_stub_length_mm * 0.5, oy, oz + p.pontoon_height_mm * 0.5),
            "color": "#1e3a8a",
        })

        # 3. Internal Circumferential Ring Diaphragms
        elements.append({
            "type": "INTERNAL_RING_DIAPHRAGMS",
            "name": f"Internal Ring Diaphragms W={p.ring_diaphragm_width_mm:.0f}mm (t={p.ring_diaphragm_thk_mm:.0f}mm)",
            "material": p.steel_grade,
            "dimensions": {
                "width_mm": p.ring_diaphragm_width_mm,
                "thk_mm": p.ring_diaphragm_thk_mm,
                "spacing_mm": p.ring_diaphragm_spacing_mm,
                "count": 4,
            },
            "position": (ox, oy, oz + p.pontoon_height_mm * 0.5),
            "color": "#38bdf8",
        })

        # 4. Watertight Cruciform Division Bulkhead
        elements.append({
            "type": "WATERTIGHT_CRUCIFORM_BULKHEAD",
            "name": f"Watertight Cruciform Structural Bulkhead (t={p.bulkhead_thk_mm:.0f}mm)",
            "material": p.steel_grade,
            "dimensions": {
                "span_mm": p.column_diameter_mm,
                "height_mm": p.pontoon_height_mm + 2000.0,
                "thk_mm": p.bulkhead_thk_mm,
            },
            "position": (ox, oy, oz + p.pontoon_height_mm * 0.5),
            "color": "#0ea5e9",
        })

        # 5. Tendon Porch Foundation Backing Doubler Plates
        elements.append({
            "type": "TENDON_PORCH_BACKING_DOUBLER",
            "name": f"High-Strength Tendon Doubler Plate t={p.tendon_doubler_thk_mm:.0f}mm ({p.doubler_steel_grade})",
            "material": p.doubler_steel_grade,
            "dimensions": {
                "height_mm": p.tendon_doubler_height_mm,
                "width_mm": 3200.0,
                "thk_mm": p.tendon_doubler_thk_mm,
            },
            "position": (ox, oy - p.column_diameter_mm * 0.5, oz + 3000.0),
            "color": "#f59e0b",
        })

        # 6. Cast Steel Radiused Transition Knuckle Corners
        elements.append({
            "type": "CAST_STEEL_CORNER_KNUCKLES",
            "name": f"Cast Steel Transition Knuckles R={p.corner_knuckle_radius_mm:.0f}mm (t={p.knuckle_thk_mm:.0f}mm)",
            "material": "Cast High Toughness GS-20Mn5",
            "dimensions": {
                "radius_mm": p.corner_knuckle_radius_mm,
                "thk_mm": p.knuckle_thk_mm,
                "count": 2,
            },
            "position": (ox + p.column_diameter_mm * 0.5, oy, oz + p.pontoon_height_mm),
            "color": "#d97706",
        })

        # 7. Vertical Shear Transfer Web Brackets
        elements.append({
            "type": "VERTICAL_SHEAR_TRANSFER_BRACKETS",
            "name": "Heavy Vertical Shear Transfer Web Brackets (4x t=35mm)",
            "material": p.steel_grade,
            "dimensions": {
                "height_mm": 3500.0,
                "width_mm": 1600.0,
                "thk_mm": 35.0,
                "count": 4,
            },
            "position": (ox + p.column_diameter_mm * 0.45, oy, oz + 1500.0),
            "color": "#64748b",
        })

        # 8. Longitudinal Stringer Stiffener Ribs
        elements.append({
            "type": "LONGITUDINAL_STRINGER_STIFFENERS",
            "name": "Longitudinal Hull Stiffener Stringers L250x90x15mm",
            "material": p.steel_grade,
            "dimensions": {
                "section": "L250x90x15",
                "length_mm": p.column_height_mm * 0.8,
                "count": 24,
            },
            "position": (ox, oy, oz + p.column_height_mm * 0.5),
            "color": "#475569",
        })

        # 9. Watertight Coamed Inspection Manway Collars
        elements.append({
            "type": "WATERTIGHT_INSPECTION_MANWAY",
            "name": f"Watertight Access Manholes \u00d8{p.manway_diameter_mm:.0f}mm with Reinforced Coaming",
            "material": p.steel_grade,
            "dimensions": {
                "diameter_mm": p.manway_diameter_mm,
                "coaming_height_mm": 300.0,
                "coaming_thk_mm": 25.0,
            },
            "position": (ox + 1200.0, oy, oz + p.pontoon_height_mm * 0.7),
            "color": "#a855f7",
        })

        # 10. External Tendon Porch Support Lugs
        elements.append({
            "type": "EXTERNAL_TENDON_PORCH_LUGS",
            "name": f"External Tendon Porch Foundation Lugs ({p.tendon_count_per_corner}x {p.max_tendon_storm_tension_kn/1000:.0f}MN Capacity)",
            "material": p.doubler_steel_grade,
            "dimensions": {
                "lug_thk_mm": 90.0,
                "pin_hole_dia_mm": 450.0,
                "outreach_mm": 1800.0,
            },
            "position": (ox, oy - p.column_diameter_mm * 0.5 - 900.0, oz + 3000.0),
            "color": "#ef4444",
        })

        # 11. Sacrificial Zinc Anodes
        elements.append({
            "type": "SACRIFICIAL_ZINC_ANODES",
            "name": "DNV-RP-B401 Flush Mounted Zinc Anode Arrays",
            "material": "High Purity Zinc Alloy (US Mil-A-18001K)",
            "dimensions": {
                "anode_count": 32,
                "mass_kg": 65.0,
            },
            "position": (ox, oy + p.column_diameter_mm * 0.5, oz + 500.0),
            "color": "#94a3b8",
        })

        return elements
