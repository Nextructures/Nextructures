"""
core/box_girder.py

Parametric Steel Trapezoidal Tub Box Girder Engine for Highway & Railway Bridges
(Tekla Structures System Component S99 / AASHTO / EN 1993-2 Parity).

Compliant with:
  - AASHTO LRFD Bridge Design Specifications (Section 6.11: Steel Box Girder Bridges)
  - EN 1993-2: Design of Steel Structures - Steel Bridges
  - EN 1993-1-5: Plated Structural Elements (Plate buckling & stiffener requirements)
  - NSBA (National Steel Bridge Alliance) Steel Bridge Design Handbook: Tub Girders
"""

from __future__ import annotations
import math
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Any, List, Optional, Tuple


class BoxGirderAlignment(Enum):
    STRAIGHT = "Straight Alignment"
    HORIZONTALLY_CURVED = "Horizontally Curved Alignment"


class InternalBracingType(Enum):
    INVERTED_K_FRAME = "Inverted K-Frame Internal Cross-Frame"
    X_FRAME = "X-Frame Internal Cross-Frame"
    SOLID_DIAPHRAGM = "Solid Steel Plate Diaphragm"


@dataclass
class BoxGirderParameters:
    """Parametric input parameters for steel trapezoidal tub box girder."""
    name: str = "BOX-GIRDER-1"
    span_length_mm: float = 36000.0        # Total bridge girder span (mm)
    alignment: BoxGirderAlignment = BoxGirderAlignment.STRAIGHT
    radius_curvature_m: float = 250.0      # Horizontal radius of curvature (m)

    # Tub Cross-Section Geometry
    girder_depth_mm: float = 1800.0        # Vertical depth of tub girder (mm)
    top_opening_width_mm: float = 2200.0   # Clear distance between top web edges (mm)
    bottom_flange_width_mm: float = 1600.0 # Width of bottom tension/compression flange (mm)
    bottom_flange_thk_mm: float = 28.0     # Bottom flange plate thickness (mm)
    top_flange_width_mm: float = 400.0     # Width of each top flange plate (mm)
    top_flange_thk_mm: float = 32.0        # Thickness of each top flange plate (mm)
    web_thk_mm: float = 16.0               # Thickness of inclined web plates (mm)
    web_slope_horizontal_ratio: float = 4.0# Incline ratio 1:4 (depth : horiz run)

    # Bottom Flange Longitudinal Stiffeners (to resist compression buckling)
    num_bottom_stiffeners: int = 2         # Number of longitudinal stiffeners
    bottom_stiffener_depth_mm: float = 150.0
    bottom_stiffener_thk_mm: float = 14.0

    # Internal Bracing & Cross-Frames
    internal_bracing_spacing_mm: float = 4500.0  # Spacing along span (mm)
    internal_bracing_type: InternalBracingType = InternalBracingType.INVERTED_K_FRAME
    bracing_member_profile: str = "L125x125x12"  # Equal angle for K-frame struts
    has_top_lateral_truss: bool = True     # Top horizontal lateral diagonal bracing
    top_lateral_profile: str = "WT150x25"  # Structural Tee for top wind truss

    # Bearing Support End Diaphragms
    has_solid_end_diaphragms: bool = True
    end_diaphragm_thk_mm: float = 25.0
    has_access_manhole: bool = True
    manhole_width_mm: float = 600.0
    manhole_height_mm: float = 800.0

    # Material & Design Loads
    steel_grade: str = "AASHTO M270 Gr 50W / S355W"
    yield_strength_mpa: float = 345.0      # fy (MPa)
    elastic_modulus_mpa: float = 205000.0  # E (MPa)
    steel_density_kg_m3: float = 7850.0
    design_bending_moment_kn_m: float = 16500.0  # Factored ULS Strength I moment (kNm)
    design_shear_force_kn: float = 2400.0        # Factored ULS vertical shear (kN)
    design_torsion_kn_m: float = 650.0           # Factored ULS torque (kNm)

    @property
    def top_width_mm(self) -> float:
        return self.top_opening_width_mm

    @top_width_mm.setter
    def top_width_mm(self, val: float):
        self.top_opening_width_mm = val

    @property
    def bottom_width_mm(self) -> float:
        return self.bottom_flange_width_mm

    @bottom_width_mm.setter
    def bottom_width_mm(self, val: float):
        self.bottom_flange_width_mm = val

    @property
    def bottom_long_stiffeners_count(self) -> int:
        return self.num_bottom_stiffeners

    @bottom_long_stiffeners_count.setter
    def bottom_long_stiffeners_count(self, val: int):
        self.num_bottom_stiffeners = val

    @property
    def intermediate_diaphragm_spacing_mm(self) -> float:
        return self.internal_bracing_spacing_mm

    @intermediate_diaphragm_spacing_mm.setter
    def intermediate_diaphragm_spacing_mm(self, val: float):
        self.internal_bracing_spacing_mm = val

    @property
    def factored_moment_knm(self) -> float:
        return self.design_bending_moment_kn_m

    @factored_moment_knm.setter
    def factored_moment_knm(self, val: float):
        self.design_bending_moment_kn_m = val

    @property
    def factored_shear_kn(self) -> float:
        return self.design_shear_force_kn

    @factored_shear_kn.setter
    def factored_shear_kn(self, val: float):
        self.design_shear_force_kn = val

    @property
    def factored_torsion_knm(self) -> float:
        return self.design_torsion_kn_m

    @factored_torsion_knm.setter
    def factored_torsion_knm(self, val: float):
        self.design_torsion_kn_m = val


@dataclass
class BoxGirderDesignReport:
    """Comprehensive AASHTO / Eurocode capacity and section verification report."""
    parameters: BoxGirderParameters
    inclined_web_length_mm: float
    web_incline_angle_deg: float
    enclosed_area_a0_m2: float

    # Cross-Section Structural Properties
    gross_steel_area_cm2: float
    ix_cm4: float
    wx_top_cm3: float
    wx_bot_cm3: float
    iy_cm4: float
    bredt_j_cm4: float                     # St. Venant torsional constant J (Bredt-Batho)
    total_girder_weight_kg: float
    weight_per_meter_kg_m: float

    # Stress & Resistance Checks
    bending_capacity_kn_m: float
    bending_utilization: float
    web_shear_capacity_kn: float
    web_shear_utilization: float
    torsional_shear_stress_mpa: float
    combined_web_shear_utilization: float
    bottom_flange_buckling_stress_mpa: float
    bottom_flange_stress_mpa: float
    bottom_flange_utilization: float

    # Deflection under Service Load
    mid_span_deflection_mm: float
    deflection_limit_mm: float
    deflection_ok: bool

    is_overall_ok: bool
    status_summary: str
    design_notes: List[str] = field(default_factory=list)

    @property
    def total_cross_section_area_mm2(self) -> float:
        return self.gross_steel_area_cm2 * 100.0

    @property
    def moment_of_inertia_ix_mm4(self) -> float:
        return self.ix_cm4 * 10000.0

    @property
    def torsional_constant_j_mm4(self) -> float:
        return self.bredt_j_cm4 * 10000.0

    @property
    def total_steel_weight_kg(self) -> float:
        return self.total_girder_weight_kg

    @property
    def midspan_deflection_mm(self) -> float:
        return self.mid_span_deflection_mm

    @property
    def bending_stress_mpa(self) -> float:
        return (self.parameters.design_bending_moment_kn_m * 1e6) / (self.wx_bot_cm3 * 1000.0)

    @property
    def shear_stress_mpa(self) -> float:
        return (self.parameters.design_shear_force_kn * 1000.0) / (2.0 * self.parameters.web_thk_mm * self.parameters.girder_depth_mm)

    @property
    def von_mises_stress_mpa(self) -> float:
        sig = self.bending_stress_mpa
        tau = self.shear_stress_mpa + self.torsional_shear_stress_mpa
        return math.sqrt(sig**2 + 3.0 * (tau**2))

    @property
    def allowable_stress_mpa(self) -> float:
        return self.parameters.yield_strength_mpa

    @property
    def stress_check_ok(self) -> bool:
        return self.bending_utilization <= 1.0 and self.combined_web_shear_utilization <= 1.0

    @property
    def deflection_ratio(self) -> float:
        if self.mid_span_deflection_mm > 0.001:
            return self.parameters.span_length_mm / self.mid_span_deflection_mm
        return 9999.0


class BoxGirderEngine:
    """
    Parametric calculation and geometry generation engine for Steel Trapezoidal Tub Box Girders.
    """

    def __init__(self, params: Optional[BoxGirderParameters] = None):
        self.params = params or BoxGirderParameters()
        self.calculate_design = lambda p=None: BoxGirderEngine._calc(p or self.params)
        self.generate_scene_elements = lambda p=None: BoxGirderEngine._scene(p or self.params)

    @classmethod
    def calculate_design(cls, params: BoxGirderParameters) -> BoxGirderDesignReport:
        return cls._calc(params)

    @classmethod
    def generate_scene_elements(cls, params: BoxGirderParameters) -> List[Dict[str, Any]]:
        return cls._scene(params)

    @classmethod
    def _calc(cls, params: BoxGirderParameters) -> BoxGirderDesignReport:
        """
        Calculates geometric dimensions, enclosed Bredt-Batho torsion area, moments of inertia,
        bending/shear capacities, and web/bottom flange buckling per AASHTO LRFD / EN 1993-2.
        """
        H = max(800.0, float(params.girder_depth_mm))
        W_top = max(1000.0, float(params.top_opening_width_mm))
        W_bot = max(600.0, float(params.bottom_flange_width_mm))
        L = max(6000.0, float(params.span_length_mm))

        # 1. Inclined Web Geometry
        # Horizontal setback per web
        delta_w = (W_top - W_bot) / 2.0
        web_slope_len = math.sqrt(H**2 + delta_w**2)
        theta_rad = math.atan2(H, delta_w)
        theta_deg = math.degrees(theta_rad)

        # 2. Section Areas
        t_bot = params.bottom_flange_thk_mm
        t_top = params.top_flange_thk_mm
        t_w = params.web_thk_mm
        b_top_flange = params.top_flange_width_mm

        # Area components (mm2)
        a_bot = W_bot * t_bot
        a_webs = 2.0 * web_slope_len * t_w
        a_tops = 2.0 * b_top_flange * t_top
        # Bottom longitudinal stiffeners
        a_stiff = params.num_bottom_stiffeners * params.bottom_stiffener_depth_mm * params.bottom_stiffener_thk_mm
        total_a_mm2 = a_bot + a_webs + a_tops + a_stiff
        total_a_cm2 = total_a_mm2 / 100.0

        # Total Weight
        rho = params.steel_density_kg_m3 * 1e-9  # kg/mm3
        tub_weight_kg = total_a_mm2 * L * rho
        # Add 12% for cross-frames, lateral truss, and solid end diaphragms
        total_weight_kg = tub_weight_kg * 1.12
        weight_per_m = total_weight_kg / (L / 1000.0)

        # 3. Neutral Axis and Moment of Inertia (Ix)
        # Datum at bottom of bottom flange (y = 0)
        y_bot = t_bot / 2.0
        y_webs = t_bot + H / 2.0
        y_tops = t_bot + H + t_top / 2.0
        y_stiff = t_bot + params.bottom_stiffener_depth_mm / 2.0

        # Centroid y_bar from bottom
        sum_ay = (a_bot * y_bot) + (a_webs * y_webs) + (a_tops * y_tops) + (a_stiff * y_stiff)
        y_na = sum_ay / total_a_mm2
        y_top_fiber = (t_bot + H + t_top) - y_na
        y_bot_fiber = y_na

        # Second moment of area Ix (mm4)
        ix_bot = (W_bot * (t_bot**3) / 12.0) + a_bot * ((y_na - y_bot)**2)
        # Web inclination inertia: approx 2 * (t_w * H^3 / 12 / sin(theta))
        ix_webs = 2.0 * ((t_w * (H**3) / 12.0) / math.sin(theta_rad)) + a_webs * ((y_na - y_webs)**2)
        ix_tops = 2.0 * ((b_top_flange * (t_top**3) / 12.0) + (b_top_flange * t_top) * ((y_top_fiber - t_top / 2.0)**2))
        ix_stiff = a_stiff * ((y_na - y_stiff)**2)
        tot_ix_mm4 = ix_bot + ix_webs + ix_tops + ix_stiff
        tot_ix_cm4 = tot_ix_mm4 * 1e-4

        # Section moduli
        wx_top_cm3 = (tot_ix_mm4 / max(1.0, y_top_fiber)) * 1e-3
        wx_bot_cm3 = (tot_ix_mm4 / max(1.0, y_bot_fiber)) * 1e-3

        # Approximate Iy (weak axis)
        iy_mm4 = (t_bot * (W_bot**3) / 12.0) + 2.0 * (b_top_flange * t_top * ((W_top / 2.0)**2)) + (H * (W_top**3) * 0.15)
        tot_iy_cm4 = iy_mm4 * 1e-4

        # 4. Bredt-Batho Torsion Analysis for Closed/Quasi-Closed Tub Box
        # Enclosed area A0 = trapezoid mean width * height
        mean_w = (W_top + W_bot) / 2.0
        a0_mm2 = mean_w * H
        a0_m2 = a0_mm2 * 1e-6

        # Integral ds / t around perimeter (with pseudo-closed top deck / lateral truss)
        # ds/t = b_bot/t_bot + 2 * L_web/t_w + W_top/effective_top_t
        eff_top_t = 12.0  # Equivalent continuous plate thickness from top lateral truss
        integral_ds_t = (W_bot / t_bot) + (2.0 * web_slope_len / t_w) + (W_top / eff_top_t)
        j_mm4 = (4.0 * (a0_mm2**2)) / max(1.0, integral_ds_t)
        j_cm4 = j_mm4 * 1e-4

        # 5. Capacity Checks per AASHTO LRFD 6.11 / EN 1993-2
        fy = params.yield_strength_mpa
        gamma_m0 = 1.05

        # Bending Capacity
        min_wx_cm3 = min(wx_top_cm3, wx_bot_cm3)
        m_cap_kn_m = (min_wx_cm3 * 1e3 * fy * 1e-6) / gamma_m0

        # Additional curvature torsion if curved alignment
        tot_torsion = params.design_torsion_kn_m
        if params.alignment == BoxGirderAlignment.HORIZONTALLY_CURVED:
            # M/R curvature effect: T_curv ~ M * L^2 / (8 * R)
            r_m = max(50.0, params.radius_curvature_m)
            l_m = L / 1000.0
            t_curv = (params.design_bending_moment_kn_m * (l_m**2)) / (8.0 * (r_m**2))
            tot_torsion += t_curv

        util_bend = round(params.design_bending_moment_kn_m / max(1.0, m_cap_kn_m), 3)

        # Web Shear & Torsion Shear
        # Vertical shear resisted by 2 inclined webs: V_single = V / (2 * sin(theta))
        v_web_kn = params.design_shear_force_kn / (2.0 * math.sin(theta_rad))
        # Web shear capacity per web: V_cap = 0.58 * fy * (H * t_w)
        a_web_single = H * t_w
        v_cap_single_kn = ((0.58 * fy * a_web_single) * 1e-3) / gamma_m0
        util_v = round(v_web_kn / max(1.0, v_cap_single_kn), 3)

        # Torsional shear stress: tau_tor = T / (2 * A0 * t_w)
        tau_tor_mpa = (tot_torsion * 1e6) / (2.0 * a0_mm2 * t_w)
        tau_v_mpa = (v_web_kn * 1000.0) / a_web_single
        tau_comb_mpa = tau_v_mpa + tau_tor_mpa
        shear_yield_limit = (0.58 * fy) / gamma_m0
        util_comb_shear = round(tau_comb_mpa / max(1.0, shear_yield_limit), 3)

        # Bottom Flange Buckling Stress (Longitudinal stiffeners prevent elastic buckling)
        # Elastic local plate buckling: sigma_cr = k * pi^2 * E / [12(1-nu^2)] * (t/b)^2
        w_subpanel = W_bot / (params.num_bottom_stiffeners + 1)
        k_buckle = 4.0  # Stiffened subpanel buckling coefficient
        sigma_cr_mpa = (k_buckle * (math.pi**2) * params.elastic_modulus_mpa / (12.0 * (1 - 0.3**2))) * ((t_bot / w_subpanel)**2)
        f_flange_buckle_mpa = min(fy, sigma_cr_mpa)

        sigma_bot_actual_mpa = (params.design_bending_moment_kn_m * 1e6 * y_bot_fiber) / tot_ix_mm4
        util_bot_flange = round(sigma_bot_actual_mpa / max(1.0, f_flange_buckle_mpa), 3)

        # 6. Serviceability Vehicular Live Load Deflection (AASHTO LRFD 2.5.2.6.2)
        # AASHTO L/800 limit applies strictly to vehicular live load (HL-93 + dynamic allowance).
        # Dead load deflections are compensated by fabrication pre-camber.
        # Live load moment M_ll ~ 0.28 * M_uls
        m_ll_n_mm = (0.28 * params.design_bending_moment_kn_m) * 1e6
        delta_mm = (m_ll_n_mm * (L**2)) / (9.6 * params.elastic_modulus_mpa * tot_ix_mm4)
        delta_limit_mm = L / 800.0  # AASHTO vehicular bridge live load deflection limit L/800
        deflect_ok = delta_mm <= delta_limit_mm

        is_overall_ok = (
            util_bend <= 1.0 and
            util_comb_shear <= 1.0 and
            util_bot_flange <= 1.0 and
            deflect_ok
        )

        notes = [
            f"Box Girder: {params.name} ({params.alignment.value}), Span = {L/1000:.1f} m.",
            f"Tub depth: {H:.0f} mm, Top width: {W_top:.0f} mm, Bottom width: {W_bot:.0f} mm (Web incline: {theta_deg:.1f}\u00b0).",
            f"Bredt-Batho enclosed area: {a0_m2:.2f} m2, St. Venant J: {j_cm4:.0f} cm4.",
            f"Total steel weight: {total_weight_kg/1000:.1f} tonnes ({weight_per_m:.1f} kg/m).",
            f"Governing bending moment: {params.design_bending_moment_kn_m:.0f} kNm (Util: {util_bend*100:.1f}%).",
            f"Combined web shear + torsion: {tau_comb_mpa:.1f} MPa vs {shear_yield_limit:.1f} MPa (Util: {util_comb_shear*100:.1f}%).",
            f"Bottom flange stress: {sigma_bot_actual_mpa:.1f} MPa vs capacity {f_flange_buckle_mpa:.1f} MPa (Util: {util_bot_flange*100:.1f}%).",
            f"Mid-span deflection: {delta_mm:.1f} mm (Limit: {delta_limit_mm:.1f} mm = L/800, {'PASS' if deflect_ok else 'FAIL'})."
        ]

        status_txt = "ADEQUATE (PASS)" if is_overall_ok else "OVERSTRESSED / DEFLECTION EXCEEDED"

        return BoxGirderDesignReport(
            parameters=params,
            inclined_web_length_mm=round(web_slope_len, 1),
            web_incline_angle_deg=round(theta_deg, 2),
            enclosed_area_a0_m2=round(a0_m2, 3),
            gross_steel_area_cm2=round(total_a_cm2, 1),
            ix_cm4=round(tot_ix_cm4, 1),
            wx_top_cm3=round(wx_top_cm3, 1),
            wx_bot_cm3=round(wx_bot_cm3, 1),
            iy_cm4=round(tot_iy_cm4, 1),
            bredt_j_cm4=round(j_cm4, 1),
            total_girder_weight_kg=round(total_weight_kg, 1),
            weight_per_meter_kg_m=round(weight_per_m, 1),
            bending_capacity_kn_m=round(m_cap_kn_m, 1),
            bending_utilization=util_bend,
            web_shear_capacity_kn=round(v_cap_single_kn * 2.0, 1),
            web_shear_utilization=util_v,
            torsional_shear_stress_mpa=round(tau_tor_mpa, 2),
            combined_web_shear_utilization=util_comb_shear,
            bottom_flange_buckling_stress_mpa=round(f_flange_buckle_mpa, 1),
            bottom_flange_stress_mpa=round(sigma_bot_actual_mpa, 1),
            bottom_flange_utilization=util_bot_flange,
            mid_span_deflection_mm=round(delta_mm, 2),
            deflection_limit_mm=round(delta_limit_mm, 2),
            deflection_ok=deflect_ok,
            is_overall_ok=is_overall_ok,
            status_summary=status_txt,
            design_notes=notes
        )

    @classmethod
    def _scene(cls, params: BoxGirderParameters) -> List[Dict[str, Any]]:
        """
        Generates 3D/2D CAD primitives representing the bottom flange, inclined webs,
        twin top flanges, bottom longitudinal stiffeners, intermediate K-frames, and end diaphragms.
        """
        elements: List[Dict[str, Any]] = []

        L = params.span_length_mm
        H = params.girder_depth_mm
        W_top = params.top_opening_width_mm
        W_bot = params.bottom_flange_width_mm
        delta_w = (W_top - W_bot) / 2.0

        # 1. Bottom Flange Plate
        elements.append({
            "part": "BOTTOM_FLANGE_PLATE",
            "type": "FLAT_PLATE",
            "width": W_bot,
            "length": L,
            "thk": params.bottom_flange_thk_mm,
            "color": "#3B5366"
        })

        # 2. Left Inclined Web Plate
        elements.append({
            "part": "LEFT_INCLINED_WEB",
            "type": "INCLINED_WEB_PLATE",
            "depth": H,
            "setback": delta_w,
            "length": L,
            "thk": params.web_thk_mm,
            "side": "LEFT",
            "color": "#4A6B82"
        })

        # 3. Right Inclined Web Plate
        elements.append({
            "part": "RIGHT_INCLINED_WEB",
            "type": "INCLINED_WEB_PLATE",
            "depth": H,
            "setback": delta_w,
            "length": L,
            "thk": params.web_thk_mm,
            "side": "RIGHT",
            "color": "#4A6B82"
        })

        # 4. Top Flange Plates (Left & Right)
        elements.append({
            "part": "LEFT_TOP_FLANGE",
            "type": "FLANGE_STRIP",
            "width": params.top_flange_width_mm,
            "length": L,
            "thk": params.top_flange_thk_mm,
            "x_offset": -W_top / 2.0,
            "color": "#3B5366"
        })
        elements.append({
            "part": "RIGHT_TOP_FLANGE",
            "type": "FLANGE_STRIP",
            "width": params.top_flange_width_mm,
            "length": L,
            "thk": params.top_flange_thk_mm,
            "x_offset": W_top / 2.0,
            "color": "#3B5366"
        })

        # 5. Bottom Longitudinal Stiffeners
        n_stiff = params.num_bottom_stiffeners
        stiff_spacing = W_bot / (n_stiff + 1)
        for s in range(n_stiff):
            pos_x = -W_bot / 2.0 + (s + 1) * stiff_spacing
            elements.append({
                "part": f"BOTTOM_LONG_STIFFENER_{s+1}",
                "type": "LONGITUDINAL_STIFFENER",
                "x_pos": pos_x,
                "length": L,
                "depth": params.bottom_stiffener_depth_mm,
                "thk": params.bottom_stiffener_thk_mm,
                "color": "#D4AF37"
            })

        # 6. Intermediate Internal Cross-Frames (K-Frames)
        spacing = max(2000.0, float(params.internal_bracing_spacing_mm))
        n_frames = int(math.floor(L / spacing))
        for f in range(1, n_frames):
            fx = f * spacing
            elements.append({
                "part": f"INTERNAL_K_FRAME_{f}",
                "type": "INTERNAL_CROSS_FRAME",
                "station_x": fx,
                "bracing_type": params.internal_bracing_type.value,
                "member_profile": params.bracing_member_profile,
                "color": "#17B978"
            })

        # 7. Solid End Diaphragms at Bearings
        if params.has_solid_end_diaphragms:
            elements.append({
                "part": "START_END_DIAPHRAGM",
                "type": "BEARING_END_DIAPHRAGM",
                "station_x": 0.0,
                "thk": params.end_diaphragm_thk_mm,
                "has_manhole": params.has_access_manhole,
                "manhole_dim": f"{params.manhole_width_mm:.0f}x{params.manhole_height_mm:.0f}",
                "color": "#E5A93B"
            })
            elements.append({
                "part": "END_BEARING_DIAPHRAGM",
                "type": "BEARING_END_DIAPHRAGM",
                "station_x": L,
                "thk": params.end_diaphragm_thk_mm,
                "has_manhole": params.has_access_manhole,
                "manhole_dim": f"{params.manhole_width_mm:.0f}x{params.manhole_height_mm:.0f}",
                "color": "#E5A93B"
            })

        # 8. Top Lateral Truss Wind Bracing
        if params.has_top_lateral_truss:
            elements.append({
                "part": "TOP_LATERAL_TRUSS_SYSTEM",
                "type": "TOP_WIND_TRUSS",
                "length": L,
                "profile": params.top_lateral_profile,
                "bays_count": n_frames,
                "color": "#08D9D6"
            })

        return elements
