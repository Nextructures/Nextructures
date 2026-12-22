"""
core/shear_stud_engine.py

Parametric Composite Steel-Concrete Headed Shear Stud Layout & Design Engine
(Tekla Structures System Component 1010 / 1020 / AISC 360-16 / EN 1994-1-1 Parity).

Compliant with:
  - AISC 360-16 Specification for Structural Steel Buildings (Chapter I: Composite Members)
  - AWS D1.1 / AWS D1.5: Structural Welding Code - Stud Welding (Type B Headed Studs)
  - EN 1994-1-1: Eurocode 4 - Design of Composite Steel and Concrete Structures
  - ISO 13918: Welding - Studs and ceramic ferrules for arc stud welding (SD1 headed shear connectors)
"""

from __future__ import annotations
import math
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Any, List, Optional, Tuple


class DeckOrientation(Enum):
    SOLID_SLAB = "Solid Concrete Slab (No Metal Deck)"
    PERPENDICULAR = "Deck Ribs Perpendicular to Steel Beam"
    PARALLEL = "Deck Ribs Parallel to Steel Beam"


class StudDiameterStandard(Enum):
    D16 = ("M16 (5/8 in)", 15.88, 31.75, 7.9)
    D19 = ("M19 (3/4 in)", 19.05, 31.75, 9.5)
    D22 = ("M22 (7/8 in)", 22.22, 34.93, 9.5)
    D25 = ("M25 (1 in)", 25.40, 41.28, 12.7)

    def __init__(self, label: str, shank_dia: float, head_dia: float, head_depth: float):
        self.label = label
        self.shank_dia = shank_dia
        self.head_dia = head_dia
        self.head_depth = head_depth


@dataclass
class ShearStudParameters:
    """Parametric configuration for headed stud shear connectors."""
    name: str = "STUD-GRP-1"
    
    # Beam Geometry
    beam_span_length_mm: float = 9000.0       # Center-to-center span length (mm)
    beam_flange_width_mm: float = 200.0       # Top flange width bf (mm)
    beam_flange_thk_mm: float = 15.0          # Top flange thickness tf (mm)
    beam_section_area_mm2: float = 11500.0    # Steel beam area As (mm2, e.g. W24x68 or UB 457x191)
    beam_yield_strength_mpa: float = 355.0    # Steel beam yield strength Fy (MPa)
    
    # Concrete Slab & Metal Deck Configuration
    deck_orientation: DeckOrientation = DeckOrientation.PERPENDICULAR
    slab_total_thickness_mm: float = 130.0    # Total slab thickness ht (mm)
    deck_rib_height_mm: float = 51.0          # Metal deck profile height hr (mm)
    deck_rib_average_width_mm: float = 150.0  # Metal deck average rib trough width wr (mm)
    deck_rib_pitch_mm: float = 300.0          # Longitudinal pitch of deck corrugations (mm)
    concrete_fck_mpa: float = 30.0            # Concrete cylinder strength f'c (MPa)
    concrete_density_kg_m3: float = 2400.0    # Normal weight concrete (2400 kg/m3) or lightweight (1850)
    effective_slab_width_mm: float = 2250.0   # Effective compressive slab flange width beff (mm, span/4)

    # Shear Stud Detailing & Dimensions
    stud_shank_dia_mm: float = 19.05          # Nominal shank diameter d_sc (mm, e.g. 19mm / 3/4")
    stud_head_dia_mm: float = 31.75           # Head diameter d_head (mm)
    stud_head_thk_mm: float = 9.5             # Head thickness (mm)
    stud_length_after_weld_mm: float = 100.0  # Nominal length after burn-off L_sc (mm)
    stud_tensile_strength_mpa: float = 450.0  # Specified minimum Fu (MPa, 450 for AWS Type B)
    stud_weld_burn_off_mm: float = 4.5        # Arc welding melt-off loss (mm)

    # Stud Pattern Layout on Flange
    studs_per_row: int = 2                    # Number of studs across flange (1, 2, or 3)
    transverse_gauge_mm: float = 75.0         # Center-to-center transverse spacing gt (mm)
    longitudinal_pitch_mm: float = 300.0      # Center-to-center longitudinal spacing s (mm)
    end_offset_start_mm: float = 150.0        # Setback from beam start support (mm)
    end_offset_end_mm: float = 150.0          # Setback from beam end support (mm)

    # Applied Loading & Composite Demand
    factored_shear_force_kn: float = 280.0    # Applied ULS vertical shear force V_Ed (kN)
    desired_composite_action_pct: float = 85.0 # Target percentage composite action (e.g. 100% full, 50% partial)


@dataclass
class ShearStudDesignReport:
    """Comprehensive composite shear connector design check report."""
    parameters: ShearStudParameters
    total_stud_count: int
    rows_count: int
    stud_spacing_long_mm: float
    total_stud_weight_kg: float

    # Nominal Single Stud Shear Capacity Q_n
    single_stud_capacity_kn: float
    capacity_governing_mode: str              # "Concrete Crushing" or "Stud Steel Rupture"
    deck_reduction_factor_rp: float
    deck_reduction_factor_rg: float

    # Longitudinal Shear Capacity & Demand
    total_provided_shear_capacity_kn: float   # Half-span connector capacity sum(Q_n)
    full_composite_demand_kn: float           # V_h = min(As*Fy, 0.85*f'c*Ac)
    composite_action_ratio: float             # Actual degree of shear connection eta
    minimum_composite_action_limit: float     # Code minimum for partial composite (e.g. 0.25 to 0.50)
    composite_action_adequate: bool

    # Geometric & Spacing Code Rules (AISC 360-16 / EN 1994-1-1)
    min_stud_height_over_rib_mm: float        # Minimum extension above deck crest (>= 38 mm)
    actual_stud_height_over_rib_mm: float
    height_over_rib_ok: bool
    min_longitudinal_pitch_mm: float          # Minimum pitch (6d or rib pitch)
    max_longitudinal_pitch_mm: float          # Maximum pitch (min(8*ht, 900mm) or 36 in)
    longitudinal_pitch_ok: bool
    min_edge_distance_mm: float               # Minimum clear edge distance (>= 25mm per AISC)
    actual_edge_distance_mm: float
    edge_distance_ok: bool

    is_overall_ok: bool
    status_summary: str
    design_notes: List[str] = field(default_factory=list)


class ShearStudEngine:
    """
    Parametric calculation and CAD primitive layout generator for Headed Shear Studs
    (Tekla Structures System Component 1010 / 1020 / AISC 360-16 / EN 1994-1-1 Parity).
    """

    @classmethod
    def calculate_design(cls, params: ShearStudParameters) -> ShearStudDesignReport:
        """
        Calculates nominal shear capacity per stud Q_n, longitudinal shear force V_h,
        degree of shear connection eta, and verifies detailing limits.
        """
        dsc = max(12.0, float(params.stud_shank_dia_mm))
        asc_mm2 = math.pi * (dsc**2) / 4.0
        fu = max(400.0, float(params.stud_tensile_strength_mpa))
        fck = max(20.0, float(params.concrete_fck_mpa))
        
        # Concrete Modulus of Elasticity Ec (MPa per AISC / ACI 318)
        # Ec = 0.043 * w^1.5 * sqrt(f'c) in MPa
        w = max(1600.0, min(2600.0, float(params.concrete_density_kg_m3)))
        ec_mpa = 0.043 * (w**1.5) * math.sqrt(fck)

        # 1. Single Stud Nominal Strength in Solid Concrete
        # Q_n_solid = 0.5 * Asc * sqrt(f'c * Ec) <= Asc * Fu per AISC 360-16 Eq. I8-1
        q_conc_kn = (0.5 * asc_mm2 * math.sqrt(fck * ec_mpa)) / 1000.0
        q_steel_kn = (asc_mm2 * fu) / 1000.0

        # 2. Deck Reduction Factors Rg and Rp (AISC Table I3.1)
        # If solid slab, Rg = 1.0, Rp = 1.0
        # If ribs perpendicular:
        #   Rg = 1.0 (1 stud per rib) or 0.85 (2 studs per rib) or 0.70 (3 studs per rib)
        #   Rp = 0.60 (weak stud position / standard) or 0.75 (strong stud position)
        # If ribs parallel:
        #   Rg = 1.0
        #   Rp = 0.75
        hr = max(0.0, float(params.deck_rib_height_mm))
        wr = max(50.0, float(params.deck_rib_average_width_mm))
        hsc = max(40.0, float(params.stud_length_after_weld_mm))

        if params.deck_orientation == DeckOrientation.SOLID_SLAB or hr < 5.0:
            rg = 1.0
            rp = 1.0
            kt = 1.0
        elif params.deck_orientation == DeckOrientation.PERPENDICULAR:
            if params.studs_per_row == 1:
                rg = 1.0
            elif params.studs_per_row == 2:
                rg = 0.85
            else:
                rg = 0.70
            rp = 0.60  # AWS / AISC standard nominal weak-to-mid position

            # Eurocode 4 reduction factor kt check:
            # kt = (0.7 / sqrt(Nr)) * (wr / hr) * (hsc / hr - 1.0) <= 1.0
            nr = max(1, params.studs_per_row)
            if hr > 0:
                kt = (0.7 / math.sqrt(nr)) * (wr / hr) * max(0.1, (hsc / hr - 1.0))
                kt = min(1.0, max(0.2, kt))
            else:
                kt = 1.0
        else:  # PARALLEL
            rg = 1.0
            rp = 0.75
            if hr > 0:
                kl = 0.6 * (wr / hr) * max(0.1, (hsc / hr - 1.0))
                kt = min(1.0, max(0.3, kl))
            else:
                kt = 1.0

        # Nominal stud shear strength Qn = Rg * Rp * Asc * Fu or 0.5*Asc*sqrt(f'c*Ec)*kt
        q_conc_reduced_kn = q_conc_kn * kt
        q_steel_reduced_kn = q_steel_kn * (rg * rp)
        
        if q_conc_reduced_kn < q_steel_reduced_kn:
            q_n_kn = q_conc_reduced_kn
            gov_mode = "Concrete Crushing"
        else:
            q_n_kn = q_steel_reduced_kn
            gov_mode = "Stud Steel Rupture"

        # 3. Stud Layout Geometry & Count
        l_span = max(1000.0, float(params.beam_span_length_mm))
        start_off = max(50.0, float(params.end_offset_start_mm))
        end_off = max(50.0, float(params.end_offset_end_mm))
        net_len = max(500.0, l_span - start_off - end_off)

        # Longitudinal pitch s
        s_pitch = max(100.0, float(params.longitudinal_pitch_mm))
        num_rows = int(net_len / s_pitch) + 1
        num_studs = num_rows * params.studs_per_row

        # Studs on half span (between support and maximum moment at midspan)
        studs_half_span = num_studs / 2.0
        v_provided_half_span_kn = studs_half_span * q_n_kn

        # 4. Full Composite Demand Vh
        # AISC 360-16 Section I3.2d: Vh = min( As * Fy, 0.85 * f'c * Ac )
        # Steel tensile yield capacity:
        as_mm2 = max(1000.0, float(params.beam_section_area_mm2))
        fy = max(200.0, float(params.beam_yield_strength_mpa))
        p_steel_kn = (as_mm2 * fy) / 1000.0

        # Concrete slab compressive capacity:
        # Effective slab thickness above deck ht - hr
        t_slab_solid = max(25.0, params.slab_total_thickness_mm - hr)
        ac_mm2 = max(500.0, params.effective_slab_width_mm) * t_slab_solid
        p_conc_kn = (0.85 * fck * ac_mm2) / 1000.0

        vh_full_kn = min(p_steel_kn, p_conc_kn)

        # Degree of shear connection eta = V_provided / V_full
        eta = v_provided_half_span_kn / max(1.0, vh_full_kn)
        
        # Minimum degree of composite connection per AISC / EN 1994 (typically 0.25 to 0.40 depending on span)
        eta_min = 0.25 if l_span <= 9000.0 else max(0.25, 0.40 - 0.000015 * (l_span - 9000.0))
        comp_ok = eta >= eta_min

        # 5. Detailing Code Checks
        # Stud projection above metal deck: hsc - hr >= 38 mm per AISC I3.2c(1)
        actual_proj_mm = hsc - hr if params.deck_orientation != DeckOrientation.SOLID_SLAB else hsc
        proj_min_mm = 38.0 if params.deck_orientation != DeckOrientation.SOLID_SLAB else 40.0
        proj_ok = actual_proj_mm >= proj_min_mm

        # Minimum pitch: 6 * dsc along beam per AISC (or deck pitch for perpendicular)
        min_pitch_mm = max(6.0 * dsc, params.deck_rib_pitch_mm if params.deck_orientation == DeckOrientation.PERPENDICULAR else 6.0 * dsc)
        max_pitch_mm = min(8.0 * params.slab_total_thickness_mm, 900.0)
        pitch_ok = (s_pitch >= (6.0 * dsc - 5.0)) and (s_pitch <= max_pitch_mm + 1.0)

        # Edge distance on top flange: (bf - (n-1)*gauge)/2 >= 25 mm per AISC I3.2c(6)
        bf = max(100.0, float(params.beam_flange_width_mm))
        gt = float(params.transverse_gauge_mm) if params.studs_per_row > 1 else 0.0
        total_gauge_width = (params.studs_per_row - 1) * gt
        actual_edge_dist_mm = (bf - total_gauge_width) / 2.0
        min_edge_dist_mm = max(25.0, dsc + 5.0)
        edge_ok = actual_edge_dist_mm >= min_edge_dist_mm

        # Weight calculation: approx 7850 kg/m3 for steel
        vol_stud_mm3 = (asc_mm2 * hsc) + (math.pi * (params.stud_head_dia_mm**2) / 4.0 * params.stud_head_thk_mm)
        single_weight_kg = (vol_stud_mm3 * 7.85e-6)
        tot_weight_kg = single_weight_kg * num_studs

        is_overall_ok = comp_ok and proj_ok and pitch_ok and edge_ok
        status_txt = "ADEQUATE (PASS)" if is_overall_ok else "REVISE STUD LAYOUT / CAPACITY EXCEEDED"

        notes = [
            f"Studs: {num_studs}x dia {dsc:.1f} mm x {hsc:.0f} mm (AWS D1.1 Type B, Fu = {fu:.0f} MPa).",
            f"Pattern: {num_rows} rows x {params.studs_per_row} studs/row @ {s_pitch:.0f} mm pitch, transverse gauge = {gt:.0f} mm.",
            f"Single stud nominal capacity Q_n = {q_n_kn:.1f} kN (governed by {gov_mode}, Rg={rg:.2f}, Rp={rp:.2f}).",
            f"Half-span shear capacity: {v_provided_half_span_kn:.1f} kN vs Full composite demand V_h = {vh_full_kn:.1f} kN.",
            f"Degree of shear connection: eta = {eta*100:.1f}% (Code min: {eta_min*100:.1f}%, {'PASS' if comp_ok else 'FAIL'}).",
            f"Extension above deck ribs: {actual_proj_mm:.1f} mm (Min req: {proj_min_mm:.1f} mm, {'PASS' if proj_ok else 'FAIL'}).",
            f"Longitudinal pitch: {s_pitch:.0f} mm (Code range: {6*dsc:.0f} - {max_pitch_mm:.0f} mm, {'PASS' if pitch_ok else 'FAIL'}).",
            f"Flange edge distance: {actual_edge_dist_mm:.1f} mm (Min req: {min_edge_dist_mm:.1f} mm, {'PASS' if edge_ok else 'FAIL'})."
        ]

        return ShearStudDesignReport(
            parameters=params,
            total_stud_count=num_studs,
            rows_count=num_rows,
            stud_spacing_long_mm=round(s_pitch, 1),
            total_stud_weight_kg=round(tot_weight_kg, 1),
            single_stud_capacity_kn=round(q_n_kn, 2),
            capacity_governing_mode=gov_mode,
            deck_reduction_factor_rp=round(rp, 2),
            deck_reduction_factor_rg=round(rg, 2),
            total_provided_shear_capacity_kn=round(v_provided_half_span_kn, 1),
            full_composite_demand_kn=round(vh_full_kn, 1),
            composite_action_ratio=round(eta, 3),
            minimum_composite_action_limit=round(eta_min, 3),
            composite_action_adequate=comp_ok,
            min_stud_height_over_rib_mm=round(proj_min_mm, 1),
            actual_stud_height_over_rib_mm=round(actual_proj_mm, 1),
            height_over_rib_ok=proj_ok,
            min_longitudinal_pitch_mm=round(6.0 * dsc, 1),
            max_longitudinal_pitch_mm=round(max_pitch_mm, 1),
            longitudinal_pitch_ok=pitch_ok,
            min_edge_distance_mm=round(min_edge_dist_mm, 1),
            actual_edge_distance_mm=round(actual_edge_dist_mm, 1),
            edge_distance_ok=edge_ok,
            is_overall_ok=is_overall_ok,
            status_summary=status_txt,
            design_notes=notes
        )

    @classmethod
    def generate_scene_elements(cls, params: ShearStudParameters) -> List[Dict[str, Any]]:
        """
        Generates 3D CAD primitives representing the steel top flange, headed stud connectors,
        ceramic ferrules, deck rib outlines, and concrete slab bounding envelope.
        """
        elements: List[Dict[str, Any]] = []

        l_span = params.beam_span_length_mm
        bf = params.beam_flange_width_mm
        tf = params.beam_flange_thk_mm
        dsc = params.stud_shank_dia_mm
        d_head = params.stud_head_dia_mm
        t_head = params.stud_head_thk_mm
        hsc = params.stud_length_after_weld_mm
        gt = params.transverse_gauge_mm if params.studs_per_row > 1 else 0.0

        # 1. Top Flange Solid Steel Bed
        elements.append({
            "part": "BEAM_TOP_FLANGE",
            "type": "FLANGE_SOLID",
            "length": l_span,
            "width": bf,
            "thickness": tf,
            "start_pt": (0.0, 0.0, 0.0),
            "end_pt": (l_span, 0.0, 0.0),
            "color": "#334155"
        })

        # 2. Metal Decking / Rib Envelopes
        if params.deck_orientation != DeckOrientation.SOLID_SLAB:
            elements.append({
                "part": "METAL_DECK_CORRUGATION",
                "type": "CORRUGATED_DECK",
                "orientation": params.deck_orientation.value,
                "rib_height": params.deck_rib_height_mm,
                "rib_pitch": params.deck_rib_pitch_mm,
                "rib_width": params.deck_rib_average_width_mm,
                "color": "#94A3B8"
            })

        # 3. Individual Headed Studs & Ceramic Weld Collars
        start_x = params.end_offset_start_mm
        end_x = l_span - params.end_offset_end_mm
        s_pitch = params.longitudinal_pitch_mm
        
        stud_coords: List[Tuple[float, float, float]] = []
        cur_x = start_x
        while cur_x <= end_x + 1.0:
            if params.studs_per_row == 1:
                y_offsets = [0.0]
            elif params.studs_per_row == 2:
                y_offsets = [-gt / 2.0, gt / 2.0]
            elif params.studs_per_row == 3:
                y_offsets = [-gt, 0.0, gt]
            else:
                y_offsets = [-1.5 * gt, -0.5 * gt, 0.5 * gt, 1.5 * gt]

            for y_off in y_offsets:
                stud_coords.append((round(cur_x, 1), round(y_off, 1), round(tf, 1)))

            cur_x += s_pitch

        elements.append({
            "part": "HEADED_SHEAR_STUDS",
            "type": "STUD_ARRAY",
            "shank_dia": dsc,
            "head_dia": d_head,
            "head_thk": t_head,
            "length": hsc,
            "count": len(stud_coords),
            "coordinates": stud_coords,
            "weld_collar_dia": round(dsc * 1.35, 1),
            "weld_collar_height": 5.0,
            "color": "#F59E0B"
        })

        # 4. Concrete Slab Envelope
        elements.append({
            "part": "COMPOSITE_CONCRETE_SLAB",
            "type": "SLAB_VOLUME",
            "total_thickness": params.slab_total_thickness_mm,
            "effective_width": params.effective_slab_width_mm,
            "span_length": l_span,
            "deck_height": params.deck_rib_height_mm if params.deck_orientation != DeckOrientation.SOLID_SLAB else 0.0,
            "color": "#CBD5E1"
        })

        return elements
