"""
core/post_tension_tendon.py

Parametric Precast Segmental Match-Cast Box Girder & Post-Tensioning Tendon Engine
(Tekla Structures Macro S98 / fib Model Code / AASHTO LRFD / PTI Parity).

Compliant with:
  - AASHTO LRFD Bridge Design Specifications (Section 5.9: Prestressing & Post-Tensioning)
  - fib Model Code for Concrete Structures (Chapter 6: Post-Tensioning Systems)
  - PTI Guide Specification for Grouted Post-Tensioning
  - ISO 15630-3: Steel for the reinforcement and prestressing of concrete
"""

from __future__ import annotations
import math
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Any, List, Optional, Tuple


class TendonDuctType(Enum):
    CORRUGATED_HDPE = "Corrugated Plastic HDPE Duct (fib Level 3)"
    CORRUGATED_STEEL = "Galvanized Corrugated Steel Duct"
    SMOOTH_STEEL_PIPE = "Heavy Smooth Wall Steel External Pipe"


class AnchorSystemType(Enum):
    MULTI_STRAND_TRUMPET = "Cast Iron Bearing Trumpet with Wedge Plate"
    FLAT_SLAB_ANCHOR = "Flat Monostrand / 4-Strand Slab Anchor"
    COUPLER_SPLICE = "Threaded Tendon Coupler Joint"


@dataclass
class PostTensionParameters:
    """Parametric input parameters for segmental box girder and draped post-tensioning tendons."""
    name: str = "TENDON-GRP-1"
    
    # Bridge Span & Segment Geometry
    total_span_length_mm: float = 36000.0      # Total bridge span between piers (mm)
    segment_length_mm: float = 3000.0          # Individual match-cast segment length (mm)
    segment_height_mm: float = 2200.0          # Box girder segment depth (mm)
    segment_top_width_mm: float = 4000.0       # Top roadway slab width (mm)
    segment_bot_width_mm: float = 2400.0       # Bottom soffit slab width (mm)
    web_thickness_mm: float = 400.0            # Box girder web thickness housing ducts (mm)

    # Match-Cast Joint Shear Keys
    has_shear_keys: bool = True
    num_shear_keys_per_web: int = 4            # Number of multi-tooth shear keys per joint
    shear_key_depth_mm: float = 45.0           # Protrusion depth into matching segment (mm)
    shear_key_height_mm: float = 160.0         # Height of each key (mm)

    # Post-Tensioning Strand Specification
    num_strands_per_tendon: int = 19           # e.g. 19T15 system (19 strands of 15.7mm)
    strand_dia_mm: float = 15.7                # 0.62 in strand (mm)
    strand_area_mm2: float = 150.0             # Area per strand (mm2)
    strand_fpu_mpa: float = 1860.0             # Ultimate tensile strength f_pu (MPa)
    modulus_gpa: float = 195.0                 # Prestressing steel modulus Ep (GPa)
    jacking_stress_ratio: float = 0.75         # Jacking stress as fraction of f_pu (0.75 * 1860 = 1395 MPa)

    # Duct Dimensions & Trajectory Draping
    duct_type: TendonDuctType = TendonDuctType.CORRUGATED_HDPE
    duct_outer_dia_mm: float = 95.0            # External duct diameter (mm)
    duct_inner_dia_mm: float = 85.0            # Internal duct diameter (mm)
    anchor_type: AnchorSystemType = AnchorSystemType.MULTI_STRAND_TRUMPET

    # Parabolic Profile Coordinates (measured from bottom of segment)
    anchor_height_end_mm: float = 1800.0       # Profile height at pier end anchor (mm)
    midspan_low_point_height_mm: float = 300.0 # Lowest sag point of tendon at midspan (mm)
    concrete_cover_to_duct_mm: float = 75.0    # Clear bottom/top cover to duct (mm)

    # Friction & Wobble Parameters (AASHTO Table 5.9.5.2.2b-1)
    curvature_friction_mu: float = 0.20        # Curvature coefficient mu (1/rad)
    wobble_coeff_k_per_m: float = 0.0007       # Wobble friction factor k (1/m)
    anchor_draw_in_slip_mm: float = 6.0        # Wedge seating slippage draw-in (mm)
    long_term_loss_pct: float = 15.0           # Creep, shrinkage, steel relaxation allowance (%)


@dataclass
class PostTensionDesignReport:
    """Comprehensive AASHTO / fib post-tensioning force distribution and loss report."""
    parameters: PostTensionParameters
    num_segments: int
    tendon_total_length_m: float
    total_prestressing_steel_area_mm2: float
    total_tendon_weight_kg: float

    # Jacking and Prestress Forces
    initial_jacking_force_kn: float            # P_jack at active anchor
    friction_loss_at_midspan_kn: float         # Force drop due to friction
    wedge_slip_loss_kn: float                  # Force drop near anchor due to seating
    midspan_prestress_force_kn: float          # P at midspan after short-term losses
    effective_long_term_force_kn: float        # P_eff after creep/shrinkage

    # Geometry & Code Verification (AASHTO / fib)
    tendon_drape_sag_mm: float                 # Drape magnitude f = y_end - y_mid
    min_radius_of_curvature_m: float           # R_min at vertex of parabola
    code_min_radius_m: float                   # Minimum permissible radius (30 * duct_dia)
    radius_ok: bool
    cover_ok: bool

    is_overall_ok: bool
    status_summary: str
    design_notes: List[str] = field(default_factory=list)


class PostTensionEngine:
    """
    Parametric calculation and CAD primitive layout generator for Match-Cast Precast
    Segmental Box Girders & Draped Post-Tensioning Tendons
    (Tekla Macro S98 / fib Model Code / AASHTO Parity).
    """

    def __init__(self, params: Optional[PostTensionParameters] = None):
        self.params = params or PostTensionParameters()
        self.calculate_design = lambda p=None: PostTensionEngine._calc(p or self.params)
        self.generate_scene_elements = lambda p=None: PostTensionEngine._scene(p or self.params)

    @classmethod
    def calculate_design(cls, params: PostTensionParameters) -> PostTensionDesignReport:
        return cls._calc(params)

    @classmethod
    def generate_scene_elements(cls, params: PostTensionParameters) -> List[Dict[str, Any]]:
        return cls._scene(params)

    @classmethod
    def _calc(cls, params: PostTensionParameters) -> PostTensionDesignReport:
        """
        Calculates 3D parabolic tendon geometry, friction losses, wedge draw-in, and AASHTO detailing limits.
        """
        L = max(6000.0, float(params.total_span_length_mm))
        l_m = L / 1000.0
        n_strands = max(1, params.num_strands_per_tendon)
        a_strand = max(50.0, float(params.strand_area_mm2))
        ap_tot_mm2 = n_strands * a_strand
        fpu = max(1500.0, float(params.strand_fpu_mpa))
        ep_mpa = max(150000.0, float(params.modulus_gpa) * 1000.0)

        # 1. Jacking Force
        sigma_pj = params.jacking_stress_ratio * fpu
        p_jack_n = ap_tot_mm2 * sigma_pj
        p_jack_kn = p_jack_n / 1000.0

        # 2. Parabolic Tendon Trajectory & Radii
        # y(x) = y_mid + 4 * f * (x - L/2)^2 / L^2
        y_end = float(params.anchor_height_end_mm)
        y_mid = float(params.midspan_low_point_height_mm)
        f_drape_mm = y_end - y_mid
        f_drape_m = f_drape_mm / 1000.0

        # Tangent at end x = 0: theta_0 = 4 * f / L
        theta_end_rad = (4.0 * f_drape_m) / l_m
        theta_total_rad = 2.0 * theta_end_rad  # Angular change from end to end

        # Radius of curvature at midspan vertex: R = L^2 / (8 * f)
        r_mid_m = (l_m**2) / (8.0 * max(0.01, f_drape_m))

        # AASHTO / fib minimum radius requirement: R >= 30 * D_duct (or 2.5m minimum)
        r_min_code_m = max(2.5, 30.0 * (params.duct_outer_dia_mm / 1000.0))
        radius_ok = r_mid_m >= r_min_code_m

        # 3. Friction & Wobble Losses (AASHTO Eq 5.9.5.2.2b-1)
        # At midspan (x = L / 2):
        # P_mid = P_jack * exp( -(mu * alpha + k * x) )
        mu = float(params.curvature_friction_mu)
        k = float(params.wobble_coeff_k_per_m)
        alpha_mid = theta_end_rad  # half of total angle
        x_mid_m = l_m / 2.0
        exponent_mid = (mu * alpha_mid) + (k * x_mid_m)
        p_mid_friction_kn = p_jack_kn * math.exp(-exponent_mid)
        loss_friction_kn = p_jack_kn - p_mid_friction_kn

        # 4. Anchorage Seating Wedge Draw-in Slip Loss
        # delta_slip = 6mm typically
        delta_slip_m = float(params.anchor_draw_in_slip_mm) / 1000.0
        # Friction rate per meter near anchor: p' = P_jack * (mu * theta_end + k * L/2) / (L/2) in N/m
        p_rate_n_m = (p_jack_n * exponent_mid) / max(1.0, x_mid_m)
        # Influence length of seating draw-in: l_slip = sqrt(delta_slip * Ep * Ap / p_rate)
        if p_rate_n_m > 0:
            l_slip_m = math.sqrt((delta_slip_m * ep_mpa * ap_tot_mm2) / p_rate_n_m)
            l_slip_m = min(l_slip_m, x_mid_m)
            delta_p_slip_kn = (2.0 * p_rate_n_m * l_slip_m) / 1000.0
        else:
            l_slip_m = 0.0
            delta_p_slip_kn = 0.0

        # Short-term effective force at midspan
        p_short_term_mid_kn = p_mid_friction_kn

        # 5. Long-term Losses (Creep, shrinkage, relaxation ~ 15%)
        loss_lt_pct = float(params.long_term_loss_pct) / 100.0
        p_eff_lt_kn = p_short_term_mid_kn * (1.0 - loss_lt_pct)

        # 6. Concrete Cover Check
        cover_ok = (y_mid >= params.concrete_cover_to_duct_mm) and \
                   ((params.segment_height_mm - y_end) >= params.concrete_cover_to_duct_mm)

        # 7. Mass Estimation
        rho_steel = 7850e-9  # kg/mm3
        # True arc length of parabola: L_arc ~ L * (1 + 8/3 * (f/L)^2)
        l_arc_mm = L * (1.0 + (8.0 / 3.0) * ((f_drape_mm / L)**2))
        tendon_mass_kg = ap_tot_mm2 * l_arc_mm * rho_steel

        n_segs = max(2, int(round(L / max(500.0, params.segment_length_mm))))

        is_overall_ok = radius_ok and cover_ok and (p_eff_lt_kn > 0.5 * p_jack_kn)
        status_txt = "ADEQUATE (PASS)" if is_overall_ok else "REVISE TENDON PROFILE / DUCT LIMIT EXCEEDED"

        notes = [
            f"Tendon: {params.name} ({n_strands}x dia {params.strand_dia_mm:.1f} mm strands, System {n_strands}T15).",
            f"Span: {l_m:.1f} m divided into {n_segs} match-cast segments of {params.segment_length_mm:.0f} mm.",
            f"Initial Jacking Force: {p_jack_kn:.0f} kN (0.75 f_pu = {sigma_pj:.0f} MPa).",
            f"Midspan Friction Loss: {loss_friction_kn:.0f} kN (Curvature mu={mu:.2f}, Wobble k={k:.4f}).",
            f"Wedge Draw-In Slip: {params.anchor_draw_in_slip_mm:.1f} mm (Seating loss: {delta_p_slip_kn:.0f} kN, Length: {l_slip_m:.1f} m).",
            f"Effective Final Prestress Force at Midspan: {p_eff_lt_kn:.0f} kN (after {loss_lt_pct*100:.0f}% long-term losses).",
            f"Parabolic Radius of Curvature: R = {r_mid_m:.1f} m vs code min {r_min_code_m:.1f} m ({'PASS' if radius_ok else 'FAIL'}).",
            f"Duct Concrete Cover: {params.concrete_cover_to_duct_mm:.0f} mm min cover maintained ({'PASS' if cover_ok else 'FAIL'})."
        ]

        return PostTensionDesignReport(
            parameters=params,
            num_segments=n_segs,
            tendon_total_length_m=round(l_arc_mm / 1000.0, 2),
            total_prestressing_steel_area_mm2=round(ap_tot_mm2, 1),
            total_tendon_weight_kg=round(tendon_mass_kg, 1),
            initial_jacking_force_kn=round(p_jack_kn, 1),
            friction_loss_at_midspan_kn=round(loss_friction_kn, 1),
            wedge_slip_loss_kn=round(delta_p_slip_kn, 1),
            midspan_prestress_force_kn=round(p_short_term_mid_kn, 1),
            effective_long_term_force_kn=round(p_eff_lt_kn, 1),
            tendon_drape_sag_mm=round(f_drape_mm, 1),
            min_radius_of_curvature_m=round(r_mid_m, 2),
            code_min_radius_m=round(r_min_code_m, 2),
            radius_ok=radius_ok,
            cover_ok=cover_ok,
            is_overall_ok=is_overall_ok,
            status_summary=status_txt,
            design_notes=notes
        )

    @classmethod
    def _scene(cls, params: PostTensionParameters) -> List[Dict[str, Any]]:
        """
        Generates 3D CAD primitives representing the precast segments, shear keys, and curved tendon duct spline.
        """
        elements: List[Dict[str, Any]] = []

        L = params.total_span_length_mm
        n_segs = max(2, int(round(L / max(500.0, params.segment_length_mm))))
        seg_len = L / n_segs

        # 1. Match-Cast Segments
        for i in range(n_segs):
            x_start = i * seg_len
            x_end = (i + 1) * seg_len
            elements.append({
                "part": f"PRECAST_SEGMENT_{i+1}",
                "type": "CONCRETE_BOX_SEGMENT",
                "station_start": x_start,
                "station_end": x_end,
                "length": seg_len,
                "height": params.segment_height_mm,
                "top_width": params.segment_top_width_mm,
                "bottom_width": params.segment_bot_width_mm,
                "web_thickness": params.web_thickness_mm,
                "color": "#64748B" if i % 2 == 0 else "#475569"
            })

            # Joint Shear Keys (on segment match interface)
            if params.has_shear_keys and i < n_segs - 1:
                elements.append({
                    "part": f"SHEAR_KEYS_JOINT_{i+1}",
                    "type": "MATCH_CAST_SHEAR_KEYS",
                    "station_x": x_end,
                    "num_keys": params.num_shear_keys_per_web,
                    "key_depth": params.shear_key_depth_mm,
                    "key_height": params.shear_key_height_mm,
                    "color": "#94A3B8"
                })

        # 2. 3D Draped Tendon Duct Polyline (sampled along parabola)
        pts: List[Tuple[float, float, float]] = []
        n_samples = 36
        y_end = params.anchor_height_end_mm
        y_mid = params.midspan_low_point_height_mm
        f_drape = y_end - y_mid

        for s in range(n_samples + 1):
            sx = (s / float(n_samples)) * L
            # Parabolic equation: y = y_mid + 4 * f * (x - L/2)^2 / L^2
            sy = y_mid + 4.0 * f_drape * (((sx - L / 2.0) / L)**2)
            pts.append((round(sx, 1), 0.0, round(sy, 1)))

        elements.append({
            "part": "POST_TENSION_TENDON_DUCT",
            "type": "CURVED_TENDON_SPLINE",
            "duct_type": params.duct_type.value,
            "outer_dia": params.duct_outer_dia_mm,
            "inner_dia": params.duct_inner_dia_mm,
            "spline_points": pts,
            "color": "#F59E0B"
        })

        # 3. Left and Right Anchor Trumpets
        elements.append({
            "part": "START_ANCHOR_HEAD_TRUMPET",
            "type": "BEARING_ANCHOR_HEAD",
            "station_x": 0.0,
            "height": y_end,
            "strands_count": params.num_strands_per_tendon,
            "color": "#E11D48"
        })
        elements.append({
            "part": "END_ANCHOR_HEAD_TRUMPET",
            "type": "BEARING_ANCHOR_HEAD",
            "station_x": L,
            "height": y_end,
            "strands_count": params.num_strands_per_tendon,
            "color": "#E11D48"
        })

        return elements
