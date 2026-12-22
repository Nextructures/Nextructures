"""
core/conveyor_gallery_engine.py

Parametric Overland & Plant Belt Conveyor Truss Gallery & Bents Engine
(Tekla Structures Macro S95 / CEMA / ISO 5048 / DIN 22101 Parity).

Compliant with:
  - CEMA: Belt Conveyors for Bulk Materials (7th Edition)
  - ISO 5048: Continuous mechanical handling equipment -- Belt conveyors
  - DIN 22101: Continuous conveyors -- Belt conveyors for bulk materials
  - AS 4324.1: Mobile equipment for continuous handling of bulk materials
"""

from __future__ import annotations
import math
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Any, List, Optional, Tuple


class GalleryCrossSectionType(Enum):
    ENCLOSED_BOX_TRUSS = "Enclosed Four-Chord Box Truss Gallery"
    TRIANGULAR_THREE_CHORD = "Triangular Three-Chord Space Truss"
    OPEN_U_FRAME = "Open-Top U-Frame Gallery with Dog-House Hood"


class BentSupportType(Enum):
    TWO_LEGGED_A_BENT = "Two-Legged A-Frame Trestle Bent"
    FOUR_LEGGED_TOWER = "Four-Legged Fixed Tower Bent"
    SINGLE_COLUMN_T_BENT = "Single Column T-Bent Cantilever"


@dataclass
class ConveyorGalleryParameters:
    """Parametric input parameters for belt conveyor truss gallery and support bents."""
    name: str = "CONVEYOR-GALLERY-S95"

    # Gallery Spatial Dimensions
    gallery_cross_section: GalleryCrossSectionType = GalleryCrossSectionType.ENCLOSED_BOX_TRUSS
    gallery_span_m: float = 36.0               # Clear span between support bents (m)
    gallery_width_m: float = 3.20              # Center-to-center width between chord trusses (m)
    gallery_height_m: float = 2.80             # Center-to-center height between chord trusses (m)
    bay_panel_length_m: float = 3.00           # Length of individual Warren/Pratt truss panel (m)

    # Support Bent / Trestle Tower
    bent_type: BentSupportType = BentSupportType.TWO_LEGGED_A_BENT
    bent_height_m: float = 12.0                # Clear height of support bent from footing (m)
    bent_base_spread_m: float = 4.50           # Transverse spread of bent legs at base (m)

    # Conveyor Belt & Bulk Material Parameters (CEMA)
    belt_width_mm: float = 1200.0              # Nominal conveyor belt width (mm)
    idler_trough_angle_deg: float = 35.0       # Troughing roll angle (deg)
    conveyor_capacity_tph: float = 2500.0      # Rated mass throughput Q (tonnes/hour)
    bulk_material_density_t_m3: float = 1.80   # Material loose bulk density (t/m3, e.g. iron ore)
    belt_speed_m_s: float = 3.80               # Nominal linear belt velocity (m/s)

    # Mechanical & Outfitting Options
    has_dual_walkways: bool = True             # Two-side maintenance walkways (left + right)
    walkway_width_m: float = 0.80              # Walkway clear width (m)
    has_roof_and_wall_cladding: bool = True    # Fully enclosed profile sheeting
    walkway_live_load_kpa: float = 2.50        # Personnel/maintenance live load (kPa)
    basic_wind_speed_m_s: float = 38.0         # Basic 3-sec gust wind velocity (m/s)

    # Structural Sections & Steel Specification
    chord_section: str = "HSS-250x250x12"      # Main 4 longitudinal box chords
    chord_area_cm2: float = 108.0              # Gross area per chord (cm2)
    post_diagonal_section: str = "L100x100x10" # Web vertical posts and diagonal braces
    steel_grade: str = "S355JR"
    steel_yield_mpa: float = 355.0


@dataclass
class ConveyorGalleryDesignReport:
    """Comprehensive CEMA & ISO 5048 structural load, deflection, and bent stability report."""
    parameters: ConveyorGalleryParameters

    # Linear Distributed Loads (kN/m)
    material_linear_load_kn_per_m: float       # Bulk ore burden on carrying idlers
    belt_and_idlers_load_kn_per_m: float       # Belt self-weight + idler roll sets
    walkway_dead_and_live_kn_per_m: float      # Grating, stringers + maintenance live load
    gallery_steel_dead_load_kn_per_m: float    # Trusses, lacing, purlins, cladding
    total_factored_vertical_load_kn_per_m: float # 1.25D + 1.5L ULS combination
    lateral_wind_load_kn_per_m: float          # Transverse wind on enclosed gallery

    # Gallery Box Truss Bending & Deflection (CEMA L/600 Parity)
    gallery_max_moment_knm: float              # M_ed = q * L^2 / 8
    chord_axial_force_kn: float                # N_chord = M_ed / (2 * H)
    chord_capacity_kn: float                   # N_rd = A * Fy
    chord_stress_ratio: float
    chord_stress_ok: bool
    midspan_deflection_mm: float               # Delta = 5 * q * L^4 / (384 * E * I)
    allowable_deflection_mm: float             # Delta_all = L / 600 (prevents belt mistracking)
    deflection_ok: bool

    # Support Bent Column Capacity Check
    bent_axial_compression_kn: float           # Overturning + gravity per bent leg
    bent_column_capacity_kn: float             # Buckling resistance N_b,rd
    bent_stress_ratio: float
    bent_stability_ok: bool

    is_overall_ok: bool
    status_summary: str
    design_notes: List[str] = field(default_factory=list)


class ConveyorGalleryEngine:
    """
    Parametric calculation and CAD primitive layout generator for Overland & Plant
    Conveyor Truss Galleries & Bents (Tekla Macro S95 / CEMA / ISO 5048 Parity).
    """

    def __init__(self, params: Optional[ConveyorGalleryParameters] = None):
        self.params = params or ConveyorGalleryParameters()
        self.calculate_design = lambda p=None: ConveyorGalleryEngine._calc(p or self.params)
        self.generate_scene_elements = lambda p=None: ConveyorGalleryEngine._scene(p or self.params)

    @classmethod
    def calculate_design(cls, params: ConveyorGalleryParameters) -> ConveyorGalleryDesignReport:
        return cls._calc(params)

    @classmethod
    def generate_scene_elements(cls, params: ConveyorGalleryParameters) -> List[Dict[str, Any]]:
        return cls._scene(params)

    @classmethod
    def _calc(cls, params: ConveyorGalleryParameters) -> ConveyorGalleryDesignReport:
        notes: List[str] = []

        span = max(6.0, float(params.gallery_span_m))
        span_mm = span * 1000.0
        w_gal = max(1.8, float(params.gallery_width_m))
        h_gal = max(1.8, float(params.gallery_height_m))
        h_gal_mm = h_gal * 1000.0

        # 1. CEMA Material Burden Distributed Load
        # q_mat = Q_tph * g / (3600 * V_belt) in kN/m
        q_tph = max(100.0, float(params.conveyor_capacity_tph))
        v_belt = max(0.5, float(params.belt_speed_m_s))
        q_material_kn_m = round((q_tph * 9.81) / (3600.0 * v_belt), 2)

        # 2. Belt & Idler Mechanical Dead Loads
        b_belt_m = float(params.belt_width_mm) * 1e-3
        # Heavy steel cord belt weight ~ 25 to 40 kg/m + idler sets every 1.2m ~ 35 kg each
        q_belt_mech_kn_m = round((35.0 + 35.0 / 1.20) * 9.81 * 1e-3, 2)  # ~0.63 kN/m

        # 3. Walkways Grating & Maintenance Live Load
        n_walkways = 2 if params.has_dual_walkways else 1
        w_walk = float(params.walkway_width_m)
        q_walk_live_kpa = float(params.walkway_live_load_kpa)
        q_walkway_tot_kn_m = round(n_walkways * w_walk * (0.35 + q_walk_live_kpa), 2)  # 0.35 kPa steel grating

        # 4. Gallery Structural Steel Self-Weight & Cladding
        # Chords, web lacing, purlins, stringers ~ 180 to 280 kg/m
        clad_factor = 1.30 if params.has_roof_and_wall_cladding else 1.0
        q_steel_dead_kn_m = round((220.0 * clad_factor) * 9.81 * 1e-3, 2)  # ~2.80 kN/m

        # Total Factored Vertical ULS Load q_uls: 1.25 D + 1.50 L
        # Live loads = material + walkway live load
        q_dead = q_belt_mech_kn_m + q_steel_dead_kn_m + (n_walkways * w_walk * 0.35)
        q_live = q_material_kn_m + (n_walkways * w_walk * q_walk_live_kpa)
        q_uls_vert_kn_m = round(1.25 * q_dead + 1.50 * q_live, 2)
        q_serv_vert_kn_m = round(q_dead + q_live, 2)

        # 5. Lateral Wind Load on Enclosed Gallery
        v_wind = float(params.basic_wind_speed_m_s)
        p_wind_kpa = 0.5 * 1.225 * (v_wind ** 2) * 1e-3  # kPa
        cd_gallery = 1.35 if params.has_roof_and_wall_cladding else 0.70
        q_wind_lat_kn_m = round(p_wind_kpa * cd_gallery * h_gal, 2)

        # 6. Gallery Box Truss Flexural Capacity (ULS)
        m_ed_knm = round((q_uls_vert_kn_m * (span ** 2)) / 8.0, 1)

        # 4 longitudinal chords: tension flange has 2 bottom chords, compression flange has 2 top chords
        # N_chord = M_ed / (2 * H_gal)
        n_chord_kn = round(m_ed_knm / (2.0 * max(0.5, h_gal)), 1)

        # Chord cross-section capacity
        a_chord_cm2 = float(params.chord_area_cm2)
        a_chord_mm2 = a_chord_cm2 * 100.0
        fy = float(params.steel_yield_mpa)
        n_rd_chord_kn = round((a_chord_mm2 * fy) * 1e-3, 1)

        chord_ratio = round(n_chord_kn / max(1.0, n_rd_chord_kn), 2)
        chord_ok = chord_ratio <= 1.0

        if chord_ok:
            notes.append(f"PASS: Gallery chord axial stress ratio {chord_ratio:.2f} <= 1.00 (N_ed = {n_chord_kn:.1f} kN <= N_rd = {n_rd_chord_kn:.1f} kN)")
        else:
            notes.append(f"WARNING: Gallery chord axial stress ratio {chord_ratio:.2f} exceeds 1.00")

        # 7. Serviceability Vertical Deflection (CEMA L/600 Limit)
        # For a 4-chord box truss, moment of inertia I_x ~ 4 * A_chord * (H/2)^2 = A_chord * H^2
        # Tension chords at bottom (+H/2), compression at top (-H/2)
        # I_x = 2 * A_chord * (H/2)^2 + 2 * A_chord * (H/2)^2 = A_chord * H^2
        i_box_mm4 = (2.0 * a_chord_mm2) * ((h_gal_mm / 2.0) ** 2) * 2.0  # mm4
        e_steel = 205000.0  # MPa
        w_serv_n_mm = q_serv_vert_kn_m  # N/mm
        delta_vert_mm = round((5.0 * w_serv_n_mm * (span_mm ** 4)) / (384.0 * e_steel * max(1e6, i_box_mm4)), 1)

        # CEMA / ISO 5048 allowable deflection is L / 600 to prevent belt drift & conveyor spill
        delta_all_mm = round(span_mm / 600.0, 1)
        deflection_ok = delta_vert_mm <= delta_all_mm

        if deflection_ok:
            notes.append(f"PASS: Midspan vertical deflection {delta_vert_mm:.1f} mm <= CEMA limit {delta_all_mm:.1f} mm (L/600)")
        else:
            notes.append(f"WARNING: Midspan deflection {delta_vert_mm:.1f} mm exceeds CEMA limit {delta_all_mm:.1f} mm")

        # 8. Support Bent Column Leg Stability Check
        # Bent supports two adjacent half-spans = 1 full span vertical load
        r_vert_bent_kn = q_uls_vert_kn_m * span
        r_lat_bent_kn = q_wind_lat_kn_m * span
        h_bent = float(params.bent_height_m)
        spread_bent = max(1.5, float(params.bent_base_spread_m))

        # Overturning moment M_ot = R_lat * (H_bent + H_gal / 2)
        m_ot_bent_knm = r_lat_bent_kn * (h_bent + h_gal / 2.0)
        # For a 2-legged A-bent, leg push-pull axial compression:
        # N_leg = R_vert / 2 + M_ot / spread_bent
        n_bent_leg_kn = round((r_vert_bent_kn / 2.0) + (m_ot_bent_knm / spread_bent), 1)

        # Bent leg capacity (assumed heavy CHS/HSS 300x12)
        a_bent_mm2 = 13500.0  # mm2
        slenderness_bent = (0.85 * h_bent * 1000.0) / 110.0  # lambda ~ 90
        chi_bent = max(0.35, min(0.85, 1.0 - 0.0055 * slenderness_bent))
        n_rd_bent_kn = round((chi_bent * a_bent_mm2 * fy) * 1e-3, 1)

        bent_ratio = round(n_bent_leg_kn / max(1.0, n_rd_bent_kn), 2)
        bent_ok = bent_ratio <= 1.0

        if bent_ok:
            notes.append(f"PASS: Support bent leg buckling ratio {bent_ratio:.2f} <= 1.00 (N_ed = {n_bent_leg_kn:.1f} kN <= N_rd = {n_rd_bent_kn:.1f} kN)")
        else:
            notes.append(f"WARNING: Support bent leg buckling ratio {bent_ratio:.2f} exceeds 1.00")

        is_overall_ok = chord_ok and deflection_ok and bent_ok
        status_summary = "ADEQUATE (PASS)" if is_overall_ok else "REVISE (FAIL)"

        return ConveyorGalleryDesignReport(
            parameters=params,
            material_linear_load_kn_per_m=q_material_kn_m,
            belt_and_idlers_load_kn_per_m=q_belt_mech_kn_m,
            walkway_dead_and_live_kn_per_m=q_walkway_tot_kn_m,
            gallery_steel_dead_load_kn_per_m=q_steel_dead_kn_m,
            total_factored_vertical_load_kn_per_m=q_uls_vert_kn_m,
            lateral_wind_load_kn_per_m=q_wind_lat_kn_m,
            gallery_max_moment_knm=m_ed_knm,
            chord_axial_force_kn=n_chord_kn,
            chord_capacity_kn=n_rd_chord_kn,
            chord_stress_ratio=chord_ratio,
            chord_stress_ok=chord_ok,
            midspan_deflection_mm=delta_vert_mm,
            allowable_deflection_mm=delta_all_mm,
            deflection_ok=deflection_ok,
            bent_axial_compression_kn=n_bent_leg_kn,
            bent_column_capacity_kn=n_rd_bent_kn,
            bent_stress_ratio=bent_ratio,
            bent_stability_ok=bent_ok,
            is_overall_ok=is_overall_ok,
            status_summary=status_summary,
            design_notes=notes,
        )

    @classmethod
    def _scene(cls, params: ConveyorGalleryParameters) -> List[Dict[str, Any]]:
        elements: List[Dict[str, Any]] = []

        span = float(params.gallery_span_m)
        w_gal = float(params.gallery_width_m)
        h_gal = float(params.gallery_height_m)
        h_bent = float(params.bent_height_m)
        spread_bent = float(params.bent_base_spread_m)

        x_start = -span / 2.0
        x_end = span / 2.0
        y_left = -w_gal / 2.0
        y_right = w_gal / 2.0
        z_bot = h_bent
        z_top = h_bent + h_gal

        # 1. Four Main Longitudinal Box Chords
        elements.append({
            "part": "GALLERY_CHORD_BOTTOM_LEFT",
            "type": "LongitudinalBoxChord",
            "start": (x_start, y_left, z_bot),
            "end": (x_end, y_left, z_bot),
            "section": params.chord_section,
            "color": "#2980B9",
        })
        elements.append({
            "part": "GALLERY_CHORD_BOTTOM_RIGHT",
            "type": "LongitudinalBoxChord",
            "start": (x_start, y_right, z_bot),
            "end": (x_end, y_right, z_bot),
            "section": params.chord_section,
            "color": "#2980B9",
        })
        elements.append({
            "part": "GALLERY_CHORD_TOP_LEFT",
            "type": "LongitudinalBoxChord",
            "start": (x_start, y_left, z_top),
            "end": (x_end, y_left, z_top),
            "section": params.chord_section,
            "color": "#1F618D",
        })
        elements.append({
            "part": "GALLERY_CHORD_TOP_RIGHT",
            "type": "LongitudinalBoxChord",
            "start": (x_start, y_right, z_top),
            "end": (x_end, y_right, z_top),
            "section": params.chord_section,
            "color": "#1F618D",
        })

        # 2. Vertical Posts and Diagonal Lacing (Warren Truss Panels)
        panel_len = max(1.5, float(params.bay_panel_length_m))
        n_panels = max(2, int(span / panel_len))
        act_panel_len = span / n_panels

        for i in range(n_panels + 1):
            px = x_start + i * act_panel_len
            # Left & Right vertical posts
            elements.append({
                "part": f"GALLERY_POST_LEFT_{i+1}",
                "type": "VerticalPost",
                "start": (px, y_left, z_bot),
                "end": (px, y_left, z_top),
                "color": "#7F8C8D",
            })
            elements.append({
                "part": f"GALLERY_POST_RIGHT_{i+1}",
                "type": "VerticalPost",
                "start": (px, y_right, z_bot),
                "end": (px, y_right, z_top),
                "color": "#7F8C8D",
            })

            # Diagonal lacing between panels
            if i < n_panels:
                next_px = px + act_panel_len
                elements.append({
                    "part": f"GALLERY_DIAGONAL_LEFT_{i+1}",
                    "type": "TrussDiagonal",
                    "start": (px, y_left, z_bot),
                    "end": (next_px, y_left, z_top),
                    "color": "#95A5A6",
                })
                elements.append({
                    "part": f"GALLERY_DIAGONAL_RIGHT_{i+1}",
                    "type": "TrussDiagonal",
                    "start": (px, y_right, z_bot),
                    "end": (next_px, y_right, z_top),
                    "color": "#95A5A6",
                })

        # 3. Conveyor Belt Bed & Troughing Idlers
        elements.append({
            "part": "CONVEYOR_BELT_STRINGER",
            "type": "BeltBedFrame",
            "start": (x_start, 0.0, z_bot + 0.45),
            "end": (x_end, 0.0, z_bot + 0.45),
            "belt_width_mm": params.belt_width_mm,
            "trough_angle_deg": params.idler_trough_angle_deg,
            "color": "#2C3E50",
        })

        # 4. Maintenance Walkways with Handrails
        if params.has_dual_walkways:
            elements.append({
                "part": "MAINTENANCE_WALKWAY_LEFT",
                "type": "GalvanizedGrating",
                "start": (x_start, y_left + 0.40, z_bot + 0.05),
                "end": (x_end, y_left + 0.40, z_bot + 0.05),
                "width_m": params.walkway_width_m,
                "color": "#BDC3C7",
            })
            elements.append({
                "part": "MAINTENANCE_WALKWAY_RIGHT",
                "type": "GalvanizedGrating",
                "start": (x_start, y_right - 0.40, z_bot + 0.05),
                "end": (x_end, y_right - 0.40, z_bot + 0.05),
                "width_m": params.walkway_width_m,
                "color": "#BDC3C7",
            })

        # 5. Support Bents (Left and Right ends)
        for bent_name, bx in [("BENT_A_FRAME_START", x_start), ("BENT_A_FRAME_END", x_end)]:
            elements.append({
                "part": f"{bent_name}_LEG_1",
                "type": "BentColumnLeg",
                "start": (bx, -spread_bent / 2.0, 0.0),
                "end": (bx, y_left, z_bot),
                "color": "#34495E",
            })
            elements.append({
                "part": f"{bent_name}_LEG_2",
                "type": "BentColumnLeg",
                "start": (bx, spread_bent / 2.0, 0.0),
                "end": (bx, y_right, z_bot),
                "color": "#34495E",
            })

        # 6. Roof & Wall Cladding Enclosure
        if params.has_roof_and_wall_cladding:
            elements.append({
                "part": "GALLERY_ROOF_SHEETING",
                "type": "CorrugatedSheeting",
                "start": (x_start, 0.0, z_top + 0.08),
                "end": (x_end, 0.0, z_top + 0.08),
                "width_m": w_gal + 0.20,
                "color": "#3498DB",
            })

        return elements
