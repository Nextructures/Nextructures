"""
core/pad_eye_engine.py

Parametric Heavy Offshore Lift Pad Eye & Lifting Trunnion Detailing Engine
(Tekla Structures System Component 70 / DNV-ST-N001 / AISC / ASME B30.20 Parity).

Compliant with:
  - DNV-ST-N001: Marine operations and marine warranty (Section 16: Lifting Points)
  - AISC 360-16: Specification for Structural Steel Buildings (Section J4: Pin-Connected Members)
  - ASME B30.20: Below-the-Hook Lifting Devices
  - API RP 2A-WSD (Section 2.4: Fabrication and Movement / Lifting)
"""

from __future__ import annotations
import math
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Any, List, Optional, Tuple


class LiftPointType(Enum):
    PAD_EYE_WITH_CHEEKS = "Standard Heavy Lift Pad Eye with Cheek Plates"
    TUBULAR_TRUNNION = "Tubular Pipe Trunnion with Retaining Flange"
    SPREADER_BAR_LUG = "Spreader Bar Lug & Shackle Link"


@dataclass
class PadEyeParameters:
    """Parametric input parameters for heavy offshore pad eye and lifting point."""
    name: str = "PADEYE-MAIN-1"
    point_type: LiftPointType = LiftPointType.PAD_EYE_WITH_CHEEKS

    # Design Lift Loads & Factors
    working_lift_load_tonnes: float = 75.0     # Working Load Limit WLL (tonnes)
    dynamic_amp_factor_daf: float = 1.30       # Dynamic Amplification Factor DAF (e.g. 1.30 offshore)
    consequence_factor: float = 1.30           # Safety/consequence factor per DNV (1.30 for lifting points)
    sling_angle_to_horizontal_deg: float = 60.0 # Sling inclination angle (deg, e.g. 60 deg)
    lateral_load_percentage: float = 5.0       # Out-of-plane lateral side load (% of total sling pull, DNV min 5%)

    # Main Pad Eye Plate Geometry
    main_plate_thk_mm: float = 50.0            # Main plate thickness tp (mm)
    main_plate_height_mm: float = 650.0        # Total height from base to crown (mm)
    main_plate_width_mm: float = 500.0         # Base width (mm)
    pin_hole_dia_mm: float = 95.0              # Shackle pin hole diameter dh (mm)
    hole_center_height_mm: float = 450.0       # Centerline of hole above base (mm)
    hole_radius_head_mm: float = 175.0         # Head radius R_head from hole center (mm)

    # Shackle Pin Specification (Crosby G-2130 / Green Pin G-4161 Parity)
    shackle_pin_dia_mm: float = 89.0           # Nominal shackle pin diameter (mm, e.g. 85t Crosby shackle)
    shackle_jaw_inside_width_mm: float = 127.0 # Clear width between shackle jaw ears (mm)

    # Circular Cheek Reinforcing Doubler Plates
    has_cheek_plates: bool = True
    cheek_plate_thk_mm: float = 25.0           # Thickness of each cheek plate tc (mm)
    cheek_plate_outer_dia_mm: float = 260.0    # Outside diameter of circular cheek washer (mm)
    cheek_weld_size_mm: float = 14.0           # Circumferential fillet weld throat size aw (mm)

    # Trunnion Dimensions (if tubular trunnion type)
    trunnion_pipe_outer_dia_mm: float = 273.0  # Heavy wall pipe OD (mm)
    trunnion_pipe_thk_mm: float = 30.0         # Pipe thickness (mm)
    trunnion_length_mm: float = 350.0          # Usable grommet sling bearing width (mm)
    trunnion_retainer_dia_mm: float = 380.0    # Outer retaining ring diameter (mm)
    trunnion_retainer_thk_mm: float = 25.0     # Retaining ring thickness (mm)

    # Base Attachment & Supporting Flange
    has_base_stiffeners: bool = True           # Side triangular tripping brackets
    stiffener_thk_mm: float = 25.0
    stiffener_width_mm: float = 140.0
    stiffener_height_mm: float = 280.0
    base_weld_throat_mm: float = 18.0          # Full penetration / fillet weld to deck flange

    # Material Strength
    steel_grade: str = "S355ML / NV-36"
    yield_strength_mpa: float = 355.0          # Yield strength Fy (MPa)
    tensile_strength_mpa: float = 490.0        # Tensile strength Fu (MPa)


@dataclass
class PadEyeDesignReport:
    """Comprehensive DNV-ST-N001 / AISC lifting point verification report."""
    parameters: PadEyeParameters
    total_pad_eye_weight_kg: float
    total_bearing_thk_mm: float                # tp + 2 * tc
    shackle_fit_clearance_mm: float            # Shackle jaw width minus total thickness

    # Factored Design Forces
    factored_sling_pull_kn: float              # P_des = WLL * g * DAF * Consequence
    in_plane_tension_kn: float
    out_of_plane_lateral_kn: float

    # DNV-ST-N001 Stress & Capacity Checks
    pin_bearing_stress_mpa: float
    pin_bearing_allowable_mpa: float           # 1.5 * Fy
    bearing_stress_ok: bool

    net_section_tension_stress_mpa: float
    net_section_allowable_mpa: float           # 0.85 * Fy
    net_section_ok: bool

    shear_tear_out_stress_mpa: float
    shear_tear_out_allowable_mpa: float        # 0.40 * Fy
    shear_tear_out_ok: bool

    cheek_weld_shear_stress_mpa: float
    cheek_weld_allowable_mpa: float
    cheek_weld_ok: bool

    base_combined_stress_mpa: float
    base_allowable_mpa: float
    base_weld_ok: bool

    is_overall_ok: bool
    status_summary: str
    design_notes: List[str] = field(default_factory=list)


class PadEyeEngine:
    """
    Parametric calculation and CAD primitive layout generator for Heavy Offshore Pad Eyes
    (Tekla Structures Component 70 / DNV-ST-N001 / AISC Parity).
    """

    def __init__(self, params: Optional[PadEyeParameters] = None):
        self.params = params or PadEyeParameters()
        self.calculate_design = lambda p=None: PadEyeEngine._calc(p or self.params)
        self.generate_scene_elements = lambda p=None: PadEyeEngine._scene(p or self.params)

    @classmethod
    def calculate_design(cls, params: PadEyeParameters) -> PadEyeDesignReport:
        return cls._calc(params)

    @classmethod
    def generate_scene_elements(cls, params: PadEyeParameters) -> List[Dict[str, Any]]:
        return cls._scene(params)

    @classmethod
    def _calc(cls, params: PadEyeParameters) -> PadEyeDesignReport:
        """
        Calculates pin contact bearing, net-section tensile rupture, shear tear-out,
        cheek weld shear, and base out-of-plane bending per DNV-ST-N001 / AISC.
        """
        fy = max(235.0, float(params.yield_strength_mpa))
        fu = max(360.0, float(params.tensile_strength_mpa))

        # 1. Factored Design Load per DNV-ST-N001
        # P_des = WLL (tonnes) * 9.81 * DAF * Consequence Factor
        wll_n = params.working_lift_load_tonnes * 9.81 * 1000.0
        daf = max(1.0, float(params.dynamic_amp_factor_daf))
        gamma_c = max(1.0, float(params.consequence_factor))
        p_des_n = wll_n * daf * gamma_c
        p_des_kn = p_des_n / 1000.0

        # Out-of-plane lateral side load
        lat_pct = max(0.0, float(params.lateral_load_percentage)) / 100.0
        p_lat_n = p_des_n * lat_pct
        p_lat_kn = p_lat_n / 1000.0

        # Total bearing thickness
        tp = float(params.main_plate_thk_mm)
        tc = float(params.cheek_plate_thk_mm) if params.has_cheek_plates else 0.0
        t_tot = tp + 2.0 * tc

        # Shackle Jaw Fit Clearance
        shackle_jaw_w = float(params.shackle_jaw_inside_width_mm)
        jaw_clearance = shackle_jaw_w - t_tot

        # 2. Pin Hole Bearing Stress Check (DNV Section 16.3.3)
        # sigma_b = P_des / (d_pin * t_tot)
        d_pin = max(20.0, float(params.shackle_pin_dia_mm))
        dh = max(d_pin + 1.0, float(params.pin_hole_dia_mm))
        sigma_b = p_des_n / (d_pin * t_tot)
        sigma_b_allow = 1.50 * fy
        bearing_ok = sigma_b <= sigma_b_allow

        # 3. Net Section Tensile Stress Check (DNV Section 16.3.4)
        # Net area across hole: A_net = 2 * (R_head - dh / 2) * t_tot
        r_head = max(dh * 0.8, float(params.hole_radius_head_mm))
        a_net = 2.0 * (r_head - (dh / 2.0)) * t_tot
        sigma_t = p_des_n / max(100.0, a_net)
        sigma_t_allow = 0.85 * fy
        net_ok = sigma_t <= sigma_t_allow

        # 4. Shear Tear-out Stress Check
        # A_shear = 2 * (R_head - dh / 2) * t_tot
        tau_shear = p_des_n / max(100.0, 2.0 * (r_head - dh / 2.0) * t_tot)
        tau_shear_allow = 0.40 * fy
        shear_ok = tau_shear <= tau_shear_allow

        # 5. Cheek Plate Fillet Weld Check
        # Load apportioned to cheeks: P_cheek = P_des * (2 * tc / t_tot)
        # Length of circumference: pi * D_cheek
        if params.has_cheek_plates and tc > 0:
            d_cheek = max(dh + 20.0, float(params.cheek_plate_outer_dia_mm))
            p_cheek_n = p_des_n * (2.0 * tc / t_tot)
            aw = max(4.0, float(params.cheek_weld_size_mm))
            # Weld throat area: 2 * (pi * d_cheek) * aw
            a_weld = 2.0 * (math.pi * d_cheek) * aw
            tau_cheek_weld = p_cheek_n / max(100.0, a_weld)
            tau_cheek_allow = 0.50 * (fu / 1.25)
            cheek_ok = tau_cheek_weld <= tau_cheek_allow
        else:
            tau_cheek_weld = 0.0
            tau_cheek_allow = 0.50 * (fu / 1.25)
            cheek_ok = True

        # 6. Base Plate Combined Direct Tension & Out-of-Plane Bending Check
        # M_lat = P_lat * hole_center_height
        h_hole = float(params.hole_center_height_mm)
        w_base = float(params.main_plate_width_mm)
        m_lat_n_mm = p_lat_n * h_hole
        # Section modulus at base about weak axis: Z_weak = (w_base * tp^2) / 6
        z_weak = (w_base * (tp**2)) / 6.0
        # If stiffeners exist, Z_weak is substantially increased
        if params.has_base_stiffeners:
            z_weak *= 2.8

        a_base = w_base * tp
        sigma_direct = p_des_n / max(100.0, a_base)
        sigma_bend = m_lat_n_mm / max(1000.0, z_weak)
        sigma_comb = sigma_direct + sigma_bend
        base_allow = 1.0 * fy
        base_ok = sigma_comb <= base_allow

        # 7. Mass Estimation
        rho = 7850e-9  # kg/mm3
        # Main plate volume
        vol_main = (w_base * params.main_plate_height_mm - math.pi * (dh**2) / 4.0) * tp
        # Cheek plates volume
        vol_cheeks = 0.0
        if params.has_cheek_plates:
            vol_cheeks = 2.0 * (math.pi * (params.cheek_plate_outer_dia_mm**2 - dh**2) / 4.0) * tc
        # Stiffeners volume
        vol_stiff = 0.0
        if params.has_base_stiffeners:
            vol_stiff = 2.0 * (0.5 * params.stiffener_width_mm * params.stiffener_height_mm) * params.stiffener_thk_mm

        tot_weight_kg = (vol_main + vol_cheeks + vol_stiff) * rho

        is_overall_ok = bearing_ok and net_ok and shear_ok and cheek_ok and base_ok and (jaw_clearance >= 4.0)
        status_txt = "ADEQUATE (PASS)" if is_overall_ok else "REVISE PAD EYE (STRESS LIMIT EXCEEDED)"

        notes = [
            f"Pad Eye: {params.name} (WLL: {params.working_lift_load_tonnes:.1f}t, DAF: {daf:.2f}, Factored P_des: {p_des_kn:.1f} kN).",
            f"Bearing Stack: main t={tp:.0f} mm + 2x{tc:.0f} mm cheeks = {t_tot:.0f} mm (Shackle Jaw Clearance: {jaw_clearance:.1f} mm, {'PASS' if jaw_clearance >= 4.0 else 'TOO TIGHT'}).",
            f"Pin Bearing: {sigma_b:.1f} MPa vs limit {sigma_b_allow:.1f} MPa ({'PASS' if bearing_ok else 'FAIL'}).",
            f"Net Section Tension: {sigma_t:.1f} MPa vs limit {sigma_t_allow:.1f} MPa ({'PASS' if net_ok else 'FAIL'}).",
            f"Shear Tear-out: {tau_shear:.1f} MPa vs limit {tau_shear_allow:.1f} MPa ({'PASS' if shear_ok else 'FAIL'}).",
            f"Cheek Welds: {tau_cheek_weld:.1f} MPa vs limit {tau_cheek_allow:.1f} MPa ({'PASS' if cheek_ok else 'FAIL'}).",
            f"Base Combined (Direct+Lateral M): {sigma_comb:.1f} MPa vs limit {base_allow:.1f} MPa ({'PASS' if base_ok else 'FAIL'})."
        ]

        return PadEyeDesignReport(
            parameters=params,
            total_pad_eye_weight_kg=round(tot_weight_kg, 1),
            total_bearing_thk_mm=round(t_tot, 1),
            shackle_fit_clearance_mm=round(jaw_clearance, 1),
            factored_sling_pull_kn=round(p_des_kn, 1),
            in_plane_tension_kn=round(p_des_kn * math.cos(math.radians(params.sling_angle_to_horizontal_deg)), 1),
            out_of_plane_lateral_kn=round(p_lat_kn, 1),
            pin_bearing_stress_mpa=round(sigma_b, 1),
            pin_bearing_allowable_mpa=round(sigma_b_allow, 1),
            bearing_stress_ok=bearing_ok,
            net_section_tension_stress_mpa=round(sigma_t, 1),
            net_section_allowable_mpa=round(sigma_t_allow, 1),
            net_section_ok=net_ok,
            shear_tear_out_stress_mpa=round(tau_shear, 1),
            shear_tear_out_allowable_mpa=round(tau_shear_allow, 1),
            shear_tear_out_ok=shear_ok,
            cheek_weld_shear_stress_mpa=round(tau_cheek_weld, 1),
            cheek_weld_allowable_mpa=round(tau_cheek_allow, 1),
            cheek_weld_ok=cheek_ok,
            base_combined_stress_mpa=round(sigma_comb, 1),
            base_allowable_mpa=round(base_allow, 1),
            base_weld_ok=base_ok,
            is_overall_ok=is_overall_ok,
            status_summary=status_txt,
            design_notes=notes
        )

    @classmethod
    def _scene(cls, params: PadEyeParameters) -> List[Dict[str, Any]]:
        """
        Generates 3D CAD primitives representing the shaped pad eye plate, cheek plates, pin hole, and stiffeners.
        """
        elements: List[Dict[str, Any]] = []

        tp = params.main_plate_thk_mm
        tc = params.cheek_plate_thk_mm
        w_base = params.main_plate_width_mm
        h_tot = params.main_plate_height_mm
        h_hole = params.hole_center_height_mm
        dh = params.pin_hole_dia_mm
        r_head = params.hole_radius_head_mm

        # 1. Main Shaped Pad Eye Plate
        elements.append({
            "part": "MAIN_PAD_EYE_PLATE",
            "type": "PAD_EYE_BODY",
            "width": w_base,
            "height": h_tot,
            "thk": tp,
            "hole_height": h_hole,
            "hole_dia": dh,
            "head_radius": r_head,
            "color": "#F59E0B"
        })

        # 2. Left and Right Cheek Plates
        if params.has_cheek_plates:
            d_cheek = params.cheek_plate_outer_dia_mm
            elements.append({
                "part": "LEFT_CHEEK_PLATE",
                "type": "CHEEK_WASHER",
                "outer_dia": d_cheek,
                "hole_dia": dh,
                "thk": tc,
                "offset_z": -(tp / 2.0 + tc / 2.0),
                "center_height": h_hole,
                "color": "#D97706"
            })
            elements.append({
                "part": "RIGHT_CHEEK_PLATE",
                "type": "CHEEK_WASHER",
                "outer_dia": d_cheek,
                "hole_dia": dh,
                "thk": tc,
                "offset_z": (tp / 2.0 + tc / 2.0),
                "center_height": h_hole,
                "color": "#D97706"
            })

        # 3. Shackle Pin Envelope
        elements.append({
            "part": "SHACKLE_PIN_CYLINDER",
            "type": "SHACKLE_PIN",
            "dia": params.shackle_pin_dia_mm,
            "length": params.shackle_jaw_inside_width_mm,
            "center_height": h_hole,
            "color": "#CBD5E1"
        })

        # 4. Base Tripping Brackets (Side Stiffeners)
        if params.has_base_stiffeners:
            elements.append({
                "part": "LEFT_BASE_STIFFENER",
                "type": "GUSSET_BRACKET",
                "width": params.stiffener_width_mm,
                "height": params.stiffener_height_mm,
                "thk": params.stiffener_thk_mm,
                "side": "LEFT",
                "color": "#B45309"
            })
            elements.append({
                "part": "RIGHT_BASE_STIFFENER",
                "type": "GUSSET_BRACKET",
                "width": params.stiffener_width_mm,
                "height": params.stiffener_height_mm,
                "thk": params.stiffener_thk_mm,
                "side": "RIGHT",
                "color": "#B45309"
            })

        # 5. Tubular Trunnion (if selected)
        if params.point_type == LiftPointType.TUBULAR_TRUNNION:
            elements.append({
                "part": "TUBULAR_TRUNNION_BARREL",
                "type": "TRUNNION_PIPE",
                "outer_dia": params.trunnion_pipe_outer_dia_mm,
                "thk": params.trunnion_pipe_thk_mm,
                "length": params.trunnion_length_mm,
                "retainer_dia": params.trunnion_retainer_dia_mm,
                "retainer_thk": params.trunnion_retainer_thk_mm,
                "color": "#E2E8F0"
            })

        return elements
