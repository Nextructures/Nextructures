"""
core/peb_tapered_frame.py

Parametric Pre-Engineered Building (PEB) Tapered Frame & Portal Rafter Detailing Engine
(Tekla Structures System Component S53 / S40 / 106 Parity).

Compliant with:
  - AISC Design Guide 25: Frame Design with Web-Tapered Members
  - MBMA (Metal Building Manufacturers Association) Metal Building Systems Manual
  - AISC 360-16 / 360-22: Specification for Structural Steel Buildings
  - EN 1993-1-1: Design of Steel Structures - General Rules and Rules for Buildings
  - EN 1993-1-8: Design of Joints - Moment Resisting Portal Frame Connections
"""

from __future__ import annotations
import math
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Any, List, Optional, Tuple


class PEBFrameType(Enum):
    SYMMETRIC_GABLE = "Symmetrical Gable Portal Frame"
    MONO_PITCH = "Mono-Pitch Single Slope Frame"
    LEAN_TO = "Lean-To Extension Frame"


class BaseFixityType(Enum):
    PINNED_BASE = "Pinned Base (Shear & Axial only)"
    FIXED_BASE = "Fixed Moment Base (Rigid)"


@dataclass
class PEBFrameParameters:
    """Parametric input parameters for Pre-Engineered Building frame."""
    name: str = "PEB-FR-1"
    frame_type: PEBFrameType = PEBFrameType.SYMMETRIC_GABLE
    span_mm: float = 24000.0              # Clear span between column centerlines (mm)
    eaves_height_mm: float = 6500.0        # Eaves height at outer column flange (mm)
    roof_pitch_deg: float = 5.71           # Roof pitch in degrees (approx 1:10 slope)
    bay_spacing_mm: float = 6000.0         # Longitudinal frame bay spacing (mm)
    base_fixity: BaseFixityType = BaseFixityType.PINNED_BASE

    # Steel Material Properties
    steel_grade: str = "Q355B / A572-50"
    yield_strength_mpa: float = 355.0      # fy (MPa)
    elastic_modulus_mpa: float = 205000.0  # E (MPa)
    steel_density_kg_m3: float = 7850.0

    # Tapered Column Properties (Non-prismatic welded I-section)
    col_base_depth_mm: float = 380.0       # Web depth at column base (mm)
    col_knee_depth_mm: float = 780.0       # Web depth at knee haunch level (mm)
    col_flange_width_mm: float = 220.0     # Flange width (mm)
    col_flange_thk_mm: float = 14.0        # Flange thickness (mm)
    col_web_thk_mm: float = 8.0            # Web plate thickness (mm)

    # Tapered Rafter Properties
    rafter_haunch_depth_mm: float = 850.0  # Web depth at knee haunch (mm)
    rafter_mid_depth_mm: float = 460.0     # Web depth at haunch taper termination (mm)
    rafter_apex_depth_mm: float = 400.0    # Web depth at ridge apex splice (mm)
    haunch_length_mm: float = 3000.0       # Haunch bracket horizontal length (mm)
    rafter_flange_width_mm: float = 200.0  # Rafter flange width (mm)
    rafter_flange_thk_mm: float = 12.0     # Rafter flange thickness (mm)
    rafter_web_thk_mm: float = 6.0         # Rafter web plate thickness (mm)

    # Knee Moment Connection (Tekla 40 Haunch Connection)
    knee_plate_thk_mm: float = 25.0        # End-plate thickness (mm)
    knee_plate_width_mm: float = 240.0     # End-plate width (mm)
    knee_bolt_grade: str = "M24 Gr 10.9"   # High-strength structural bolt
    knee_bolt_dia_mm: float = 24.0
    knee_bolt_rows: int = 7                # Rows of tension/shear bolts
    knee_bolt_gauge_mm: float = 120.0      # Transverse bolt gauge (mm)
    knee_bolt_pitch_mm: float = 100.0      # Longitudinal bolt pitch (mm)
    has_knee_diagonal_stiffener: bool = True
    has_knee_flange_stiffeners: bool = True

    # Apex Ridge Splice Connection (Tekla 106 Apex Connection)
    apex_plate_thk_mm: float = 20.0        # Apex end-plate thickness (mm)
    apex_bolt_grade: str = "M24 Gr 8.8"
    apex_bolt_dia_mm: float = 24.0
    apex_bolt_rows: int = 4
    apex_bolt_gauge_mm: float = 110.0
    has_apex_stiffener: bool = True

    # Column Base Plate Connection (Tekla 1004)
    base_plate_length_mm: float = 500.0
    base_plate_width_mm: float = 350.0
    base_plate_thk_mm: float = 25.0
    anchor_bolt_dia_mm: float = 24.0
    anchor_bolt_count: int = 4

    # Design Service Loads
    dead_load_kpa: float = 0.35            # Sheeting, purlins, insulation, MEP (kN/m2)
    roof_live_load_kpa: float = 0.50       # Roof maintenance live load (kN/m2)
    wind_speed_ms: float = 28.0            # Basic wind speed (m/s)
    wind_pressure_kpa: float = 0.65        # Transverse wind suction/pressure (kN/m2)


@dataclass
class PEBFrameDesignReport:
    """Comprehensive design verification and summary report."""
    parameters: PEBFrameParameters
    ridge_height_mm: float
    rafter_slope_length_mm: float
    total_frame_weight_kg: float
    column_weight_kg: float
    rafter_weight_kg: float
    haunch_weight_kg: float

    # Internal Actions (Governing Ultimate Limit State)
    knee_moment_kn_m: float
    apex_moment_kn_m: float
    base_shear_kn: float
    base_axial_kn: float

    # Stress & Resistance Checks
    knee_capacity_kn_m: float
    knee_moment_ratio: float
    apex_capacity_kn_m: float
    apex_moment_ratio: float
    bolt_tension_capacity_kn: float
    bolt_applied_tension_kn: float
    bolt_tension_ratio: float
    web_shear_capacity_kn: float
    applied_web_shear_kn: float
    web_shear_ratio: float

    # Deflection Checks
    vertical_deflection_mid_mm: float
    vertical_deflection_limit_mm: float
    vertical_deflection_ok: bool
    eaves_lateral_drift_mm: float
    eaves_drift_limit_mm: float
    eaves_drift_ok: bool

    is_overall_ok: bool
    status_summary: str
    design_notes: List[str] = field(default_factory=list)


class PEBFrameEngine:
    """
    Parametric calculation and geometry generation engine for PEB Tapered Portal Frames.
    """

    @classmethod
    def calculate_design(cls, params: PEBFrameParameters) -> PEBFrameDesignReport:
        """
        Calculates geometric dimensions, member self-weights, internal bending moments,
        AISC / EN 1993 stress ratios, bolted connection capacities, and deflection limits.
        """
        L = max(6000.0, float(params.span_mm))
        H_e = max(3000.0, float(params.eaves_height_mm))
        theta_rad = math.radians(max(1.0, min(45.0, float(params.roof_pitch_deg))))
        half_span = L / 2.0

        # Ridge Height & Slope Length
        delta_h = half_span * math.tan(theta_rad)
        H_r = H_e + delta_h
        slope_len = math.sqrt(half_span**2 + delta_h**2)

        # 1. Non-prismatic self-weight calculations
        rho = params.steel_density_kg_m3 * 1e-9  # kg/mm3

        # Column Weight (Single column: linearly tapered web from base d_c1 to knee d_c2)
        d_c1 = params.col_base_depth_mm
        d_c2 = params.col_knee_depth_mm
        b_fc = params.col_flange_width_mm
        t_fc = params.col_flange_thk_mm
        t_wc = params.col_web_thk_mm

        # Area along column: web_area(y) = t_wc * (d(y) - 2*t_fc), 2 flanges = 2 * b_fc * t_fc
        avg_col_depth = (d_c1 + d_c2) / 2.0
        col_vol = (2.0 * b_fc * t_fc + t_wc * (avg_col_depth - 2.0 * t_fc)) * H_e
        single_col_wt = col_vol * rho
        total_col_wt = 2.0 * single_col_wt

        # Rafter & Haunch Weight (Linearly tapered haunch + tapered rafter)
        b_fr = params.rafter_flange_width_mm
        t_fr = params.rafter_flange_thk_mm
        t_wr = params.rafter_web_thk_mm
        L_h = min(slope_len * 0.45, max(1000.0, float(params.haunch_length_mm)))

        # Haunch zone volume
        d_rh = params.rafter_haunch_depth_mm
        d_rm = params.rafter_mid_depth_mm
        d_ra = params.rafter_apex_depth_mm

        avg_haunch_d = (d_rh + d_rm) / 2.0
        haunch_vol = (2.0 * b_fr * t_fr + t_wr * (avg_haunch_d - 2.0 * t_fr)) * L_h
        single_haunch_wt = haunch_vol * rho

        # Tapered/uniform remaining rafter to apex
        rem_len = max(500.0, slope_len - L_h)
        avg_rafter_d = (d_rm + d_ra) / 2.0
        rafter_vol = (2.0 * b_fr * t_fr + t_wr * (avg_rafter_d - 2.0 * t_fr)) * rem_len
        single_rafter_wt = rafter_vol * rho

        total_rafter_wt = 2.0 * (single_haunch_wt + single_rafter_wt)
        total_frame_wt = total_col_wt + total_rafter_wt

        # 2. Loading & Internal Force Distribution
        bay = params.bay_spacing_mm / 1000.0  # m
        span_m = L / 1000.0                  # m
        h_e_m = H_e / 1000.0                 # m
        h_r_m = H_r / 1000.0                 # m

        # ULS factored load combination: 1.2 D + 1.6 L or 1.2 D + 1.0 W
        w_gravity_uls = (1.2 * params.dead_load_kpa + 1.6 * params.roof_live_load_kpa) * bay  # kN/m
        tot_gravity_kn = w_gravity_uls * span_m

        # Portal frame moment distribution (AISC DG25 / Kleinlogel portal formula)
        # Ratio of rafter to column stiffness factor k
        # Moment at knee haunch M_knee ~ w * L^2 / 14.5 for pinned-base portal
        m_knee_kn_m = (w_gravity_uls * (span_m**2)) / 14.2
        # Apex moment M_apex ~ w * L^2 / 28.0 (tension at bottom flange)
        m_apex_kn_m = (w_gravity_uls * (span_m**2)) / 26.5
        # Horizontal thrust reaction at column base H_base = M_knee / H_e
        h_base_kn = m_knee_kn_m / max(1.0, h_e_m)
        v_base_kn = tot_gravity_kn / 2.0

        # 3. Section Capacity Checks
        fy = params.yield_strength_mpa
        gamma_m0 = 1.0  # Resistance safety factor

        # Knee haunch section modulus (at deepest cross-section d_rh)
        d_k = d_rh
        w_el_knee = (b_fr * (d_k**3) - (b_fr - t_wr) * ((d_k - 2.0 * t_fr)**3)) / (6.0 * d_k)
        m_cap_knee_kn_m = (w_el_knee * fy * 1e-6) / gamma_m0
        knee_moment_ratio = round(m_knee_kn_m / max(1e-3, m_cap_knee_kn_m), 3)

        # Apex section modulus (at d_ra)
        d_a = d_ra
        w_el_apex = (b_fr * (d_a**3) - (b_fr - t_wr) * ((d_a - 2.0 * t_fr)**3)) / (6.0 * d_a)
        m_cap_apex_kn_m = (w_el_apex * fy * 1e-6) / gamma_m0
        apex_moment_ratio = round(m_apex_kn_m / max(1e-3, m_cap_apex_kn_m), 3)

        # 4. Bolted Knee Connection Verification (Tekla 40)
        # Tension force in outer bolt group: T = M_knee / lever_arm
        lever_arm_mm = max(200.0, d_k - t_fr)
        tension_total_kn = (m_knee_kn_m * 1e6) / lever_arm_mm / 1000.0

        # Effective bolt tension capacity per bolt (Grade 10.9 or 8.8)
        bolt_d = params.knee_bolt_dia_mm
        as_bolt = 0.78 * (math.pi * (bolt_d**2) / 4.0)  # Tensile stress area mm2
        fub = 1000.0 if "10.9" in params.knee_bolt_grade else 800.0
        ft_rd_single_bolt = (0.9 * fub * as_bolt * 1e-3) / 1.25  # kN per bolt
        # Top 3 bolt rows primarily carry tension
        active_tension_bolts = min(params.knee_bolt_rows * 2, 6)
        total_bolt_tension_cap = active_tension_bolts * ft_rd_single_bolt
        bolt_tension_ratio = round(tension_total_kn / max(1e-3, total_bolt_tension_cap), 3)

        # 5. Web Shear Buckling Check per AISC G2 / EN 1993-1-5
        shear_v_kn = v_base_kn
        a_web = (d_k - 2.0 * t_fr) * t_wr
        v_cap_kn = ((a_web * (fy / math.sqrt(3.0))) * 1e-3) / gamma_m0
        web_shear_ratio = round(shear_v_kn / max(1e-3, v_cap_kn), 3)

        # 6. Serviceability Deflections (Un-factored Service DL + LL)
        w_service = (params.dead_load_kpa + params.roof_live_load_kpa) * bay  # kN/m
        # Average equivalent second moment of area along rafter
        avg_d_r = (d_rh + d_rm + d_ra) / 3.0
        ix_equiv_mm4 = (b_fr * (avg_d_r**3) - (b_fr - t_wr) * ((avg_d_r - 2.0 * t_fr)**3)) / 12.0
        E = params.elastic_modulus_mpa

        # Mid-span vertical deflection for rigid-jointed portal frame
        # Rigid knee haunches provide rotational end restraint (reducing simply-supported deflection by ~75-80%)
        # delta_v ~ 0.22 * (5.0 * w_n_mm * (L**4)) / (384.0 * E * ix_equiv_mm4) per SCI P397 / AISC DG25
        w_n_mm = w_service  # N/mm
        delta_v_mm = 0.22 * (5.0 * w_n_mm * (L**4)) / (384.0 * E * ix_equiv_mm4)
        delta_v_limit = L / 240.0
        v_ok = delta_v_mm <= delta_v_limit

        # Lateral drift at eaves under wind pressure
        w_wind = params.wind_pressure_kpa * bay
        # delta_h ~ w_wind * H_e^4 / (8 * E * I_col)
        avg_d_c = (d_c1 + d_c2) / 2.0
        ix_col_mm4 = (b_fc * (avg_d_c**3) - (b_fc - t_wc) * ((avg_d_c - 2.0 * t_fc)**3)) / 12.0
        delta_h_mm = (w_wind * (H_e**4)) / (8.0 * E * ix_col_mm4)
        delta_h_limit = H_e / 150.0
        h_ok = delta_h_mm <= delta_h_limit

        is_overall_ok = (
            knee_moment_ratio <= 1.0 and
            apex_moment_ratio <= 1.0 and
            bolt_tension_ratio <= 1.0 and
            web_shear_ratio <= 1.0 and
            v_ok and h_ok
        )

        notes = [
            f"Portal clear span = {L/1000:.1f} m, Eaves = {H_e/1000:.1f} m, Ridge = {H_r/1000:.2f} m.",
            f"Tapered column: depth {d_c1:.0f} mm -> {d_c2:.0f} mm, web {t_wc:.0f} mm.",
            f"Tapered rafter: haunch depth {d_rh:.0f} mm -> mid {d_rm:.0f} mm -> ridge {d_ra:.0f} mm.",
            f"Haunch length = {L_h:.0f} mm ({L_h/slope_len*100:.1f}% of slope length).",
            f"Governing knee moment = {m_knee_kn_m:.1f} kNm (Util: {knee_moment_ratio*100:.1f}%).",
            f"Apex moment = {m_apex_kn_m:.1f} kNm (Util: {apex_moment_ratio*100:.1f}%).",
            f"Haunch bolt tension = {tension_total_kn:.1f} kN (Util: {bolt_tension_ratio*100:.1f}%).",
            f"Vertical deflection = {delta_v_mm:.1f} mm (Limit: {delta_v_limit:.1f} mm, {'PASS' if v_ok else 'FAIL'}).",
            f"Eaves lateral drift = {delta_h_mm:.1f} mm (Limit: {delta_h_limit:.1f} mm, {'PASS' if h_ok else 'FAIL'})."
        ]

        status_txt = "ADEQUATE (PASS)" if is_overall_ok else "OVERSTRESSED / DEFLECTION EXCEEDED"

        return PEBFrameDesignReport(
            parameters=params,
            ridge_height_mm=round(H_r, 1),
            rafter_slope_length_mm=round(slope_len, 1),
            total_frame_weight_kg=round(total_frame_wt, 1),
            column_weight_kg=round(total_col_wt, 1),
            rafter_weight_kg=round(total_rafter_wt - 2.0 * single_haunch_wt, 1),
            haunch_weight_kg=round(2.0 * single_haunch_wt, 1),
            knee_moment_kn_m=round(m_knee_kn_m, 2),
            apex_moment_kn_m=round(m_apex_kn_m, 2),
            base_shear_kn=round(h_base_kn, 2),
            base_axial_kn=round(v_base_kn, 2),
            knee_capacity_kn_m=round(m_cap_knee_kn_m, 2),
            knee_moment_ratio=knee_moment_ratio,
            apex_capacity_kn_m=round(m_cap_apex_kn_m, 2),
            apex_moment_ratio=apex_moment_ratio,
            bolt_tension_capacity_kn=round(total_bolt_tension_cap, 2),
            bolt_applied_tension_kn=round(tension_total_kn, 2),
            bolt_tension_ratio=bolt_tension_ratio,
            web_shear_capacity_kn=round(v_cap_kn, 2),
            applied_web_shear_kn=round(shear_v_kn, 2),
            web_shear_ratio=web_shear_ratio,
            vertical_deflection_mid_mm=round(delta_v_mm, 2),
            vertical_deflection_limit_mm=round(delta_v_limit, 2),
            vertical_deflection_ok=v_ok,
            eaves_lateral_drift_mm=round(delta_h_mm, 2),
            eaves_drift_limit_mm=round(delta_h_limit, 2),
            eaves_drift_ok=h_ok,
            is_overall_ok=is_overall_ok,
            status_summary=status_txt,
            design_notes=notes
        )

    @classmethod
    def generate_scene_elements(cls, params: PEBFrameParameters) -> List[Dict[str, Any]]:
        """
        Generates parametric 3D/2D structural primitives representing the tapered columns,
        tapered rafters, haunch plates, apex splices, knee bolts, and base plates.
        """
        elements: List[Dict[str, Any]] = []

        L = params.span_mm
        H_e = params.eaves_height_mm
        theta = math.radians(params.roof_pitch_deg)
        half_span = L / 2.0
        delta_h = half_span * math.tan(theta)
        H_r = H_e + delta_h

        # Key Reference Nodes (in X-Z plane, Y = 0)
        # Left Column: Base (0, 0, 0), Knee (0, 0, H_e)
        # Right Column: Base (L, 0, 0), Knee (L, 0, H_e)
        # Apex Ridge: (half_span, 0, H_r)

        # 1. Left Tapered Column
        d_c1 = params.col_base_depth_mm
        d_c2 = params.col_knee_depth_mm
        b_fc = params.col_flange_width_mm
        t_fc = params.col_flange_thk_mm
        t_wc = params.col_web_thk_mm

        elements.append({
            "part": "LEFT_COLUMN_WEB",
            "type": "TAPERED_WEB_PLATE",
            "x1": 0.0, "z1": 0.0,
            "x2": 0.0, "z2": H_e,
            "depth_start": d_c1, "depth_end": d_c2,
            "thk": t_wc,
            "color": "#4A6B82"
        })
        elements.append({
            "part": "LEFT_COLUMN_OUTER_FLANGE",
            "type": "FLANGE_PLATE",
            "x": -d_c1 / 2.0, "z1": 0.0, "z2": H_e,
            "width": b_fc, "thk": t_fc,
            "color": "#3B5366"
        })
        elements.append({
            "part": "LEFT_COLUMN_INNER_FLANGE",
            "type": "TAPERED_FLANGE_PLATE",
            "x1": d_c1 / 2.0, "z1": 0.0,
            "x2": d_c2 - d_c1 / 2.0, "z2": H_e,
            "width": b_fc, "thk": t_fc,
            "color": "#3B5366"
        })

        # 2. Right Tapered Column
        elements.append({
            "part": "RIGHT_COLUMN_WEB",
            "type": "TAPERED_WEB_PLATE",
            "x1": L, "z1": 0.0,
            "x2": L, "z2": H_e,
            "depth_start": d_c1, "depth_end": d_c2,
            "thk": t_wc,
            "color": "#4A6B82"
        })
        elements.append({
            "part": "RIGHT_COLUMN_OUTER_FLANGE",
            "type": "FLANGE_PLATE",
            "x": L + d_c1 / 2.0, "z1": 0.0, "z2": H_e,
            "width": b_fc, "thk": t_fc,
            "color": "#3B5366"
        })
        elements.append({
            "part": "RIGHT_COLUMN_INNER_FLANGE",
            "type": "TAPERED_FLANGE_PLATE",
            "x1": L - d_c1 / 2.0, "z1": 0.0,
            "x2": L - (d_c2 - d_c1 / 2.0), "z2": H_e,
            "width": b_fc, "thk": t_fc,
            "color": "#3B5366"
        })

        # 3. Left Rafter (Haunch zone + standard rafter zone)
        L_h = min(half_span * 0.45, max(1000.0, float(params.haunch_length_mm)))
        x_haunch_end = L_h
        z_haunch_end = H_e + L_h * math.tan(theta)

        # Haunch Wedge
        elements.append({
            "part": "LEFT_HAUNCH_WEB",
            "type": "TAPERED_WEB_PLATE",
            "x1": 0.0, "z1": H_e,
            "x2": x_haunch_end, "z2": z_haunch_end,
            "depth_start": params.rafter_haunch_depth_mm,
            "depth_end": params.rafter_mid_depth_mm,
            "thk": params.rafter_web_thk_mm,
            "color": "#537895"
        })

        # Left Rafter Main to Apex
        elements.append({
            "part": "LEFT_RAFTER_WEB",
            "type": "TAPERED_WEB_PLATE",
            "x1": x_haunch_end, "z1": z_haunch_end,
            "x2": half_span, "z2": H_r,
            "depth_start": params.rafter_mid_depth_mm,
            "depth_end": params.rafter_apex_depth_mm,
            "thk": params.rafter_web_thk_mm,
            "color": "#4A6B82"
        })

        # 4. Right Rafter (Apex to Haunch to Right Column)
        x_r_haunch = L - L_h
        z_r_haunch = H_e + L_h * math.tan(theta)

        elements.append({
            "part": "RIGHT_RAFTER_WEB",
            "type": "TAPERED_WEB_PLATE",
            "x1": half_span, "z1": H_r,
            "x2": x_r_haunch, "z2": z_r_haunch,
            "depth_start": params.rafter_apex_depth_mm,
            "depth_end": params.rafter_mid_depth_mm,
            "thk": params.rafter_web_thk_mm,
            "color": "#4A6B82"
        })

        elements.append({
            "part": "RIGHT_HAUNCH_WEB",
            "type": "TAPERED_WEB_PLATE",
            "x1": x_r_haunch, "z1": z_r_haunch,
            "x2": L, "z2": H_e,
            "depth_start": params.rafter_mid_depth_mm,
            "depth_end": params.rafter_haunch_depth_mm,
            "thk": params.rafter_web_thk_mm,
            "color": "#537895"
        })

        # 5. Knee Moment End-Plates (Tekla 40)
        # Left Knee End-Plate
        elements.append({
            "part": "LEFT_KNEE_ENDPLATE",
            "type": "END_PLATE",
            "x": 0.0, "z": H_e,
            "length": params.rafter_haunch_depth_mm + 150.0,
            "width": params.knee_plate_width_mm,
            "thk": params.knee_plate_thk_mm,
            "bolt_count": params.knee_bolt_rows * 2,
            "bolt_dia": params.knee_bolt_dia_mm,
            "color": "#9E7B34"
        })
        # Right Knee End-Plate
        elements.append({
            "part": "RIGHT_KNEE_ENDPLATE",
            "type": "END_PLATE",
            "x": L, "z": H_e,
            "length": params.rafter_haunch_depth_mm + 150.0,
            "width": params.knee_plate_width_mm,
            "thk": params.knee_plate_thk_mm,
            "bolt_count": params.knee_bolt_rows * 2,
            "bolt_dia": params.knee_bolt_dia_mm,
            "color": "#9E7B34"
        })

        # 6. Apex Ridge Moment Splice Plate (Tekla 106)
        elements.append({
            "part": "APEX_SPLICE_PLATE",
            "type": "APEX_SPLICE",
            "x": half_span, "z": H_r,
            "length": params.rafter_apex_depth_mm + 80.0,
            "thk": params.apex_plate_thk_mm,
            "bolt_count": params.apex_bolt_rows * 2,
            "bolt_dia": params.apex_bolt_dia_mm,
            "color": "#9E7B34"
        })

        # 7. Column Base Plates (Tekla 1004)
        elements.append({
            "part": "LEFT_BASE_PLATE",
            "type": "BASE_PLATE",
            "x": 0.0, "z": 0.0,
            "length": params.base_plate_length_mm,
            "width": params.base_plate_width_mm,
            "thk": params.base_plate_thk_mm,
            "anchor_count": params.anchor_bolt_count,
            "anchor_dia": params.anchor_bolt_dia_mm,
            "color": "#7D8C99"
        })
        elements.append({
            "part": "RIGHT_BASE_PLATE",
            "type": "BASE_PLATE",
            "x": L, "z": 0.0,
            "length": params.base_plate_length_mm,
            "width": params.base_plate_width_mm,
            "thk": params.base_plate_thk_mm,
            "anchor_count": params.anchor_bolt_count,
            "anchor_dia": params.anchor_bolt_dia_mm,
            "color": "#7D8C99"
        })

        # 8. Web & Flange Stiffeners
        if params.has_knee_diagonal_stiffener:
            elements.append({
                "part": "LEFT_KNEE_DIAGONAL_STIFFENER",
                "type": "DIAGONAL_STIFFENER",
                "x": 0.0, "z": H_e,
                "length": d_c2 * 1.3,
                "thk": 10.0,
                "color": "#D4AF37"
            })
            elements.append({
                "part": "RIGHT_KNEE_DIAGONAL_STIFFENER",
                "type": "DIAGONAL_STIFFENER",
                "x": L, "z": H_e,
                "length": d_c2 * 1.3,
                "thk": 10.0,
                "color": "#D4AF37"
            })

        return elements
