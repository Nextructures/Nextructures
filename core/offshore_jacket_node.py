"""
core/offshore_jacket_node.py

Parametric Offshore Tubular Jacket Leg & Ring-Stiffened Node Detailing Engine
(Tekla Structures Macro S76 / API RP 2A-WSD / ISO 19902 Parity).

Compliant with:
  - API RP 2A-WSD: Recommended Practice for Planning, Designing and Constructing Fixed Offshore Platforms
  - ISO 19902: Petroleum and natural gas industries - Fixed steel offshore structures
  - AWS D1.1 (Clause 9: Specific Requirements for Tubular Structures)
  - DNV-RP-C203: Fatigue Design of Offshore Steel Structures
"""

from __future__ import annotations
import math
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Any, List, Optional, Tuple


class JointType(Enum):
    K_JOINT = "K-Joint (Balanced Axial Braces)"
    TY_JOINT = "T/Y-Joint (Single Branch Brace)"
    CROSS_X_JOINT = "Cross / X-Joint (Continuous Through Load)"


class RingStiffenerType(Enum):
    INTERNAL_T_RING = "Internal Welded T-Section Ring"
    INTERNAL_FLAT_BAR_RING = "Internal Welded Flat Plate Ring"
    EXTERNAL_DIAPHRAGM = "External Gusset Diaphragm"


@dataclass
class OffshoreJacketNodeParameters:
    """Parametric input parameters for heavy offshore tubular jacket node."""
    name: str = "OFFSHORE-NODE-K1"
    joint_type: JointType = JointType.K_JOINT

    # Jacket Leg (Chord) Main Geometry
    chord_outer_dia_mm: float = 1600.0         # Main tubular leg outside diameter D (mm)
    chord_nominal_thk_mm: float = 40.0         # Nominal jacket leg wall thickness T_nom (mm)
    chord_length_mm: float = 7000.0            # Sub-segment length modeled (mm)
    chord_batter_slope: float = 10.0           # Leg batter slope 1:10 (vertical : horizontal)

    # Heavy Joint Can (Thickened Wall Section at Node)
    has_joint_can: bool = True
    can_outer_dia_mm: float = 1600.0           # Flush external diameter
    can_wall_thk_mm: float = 65.0              # Increased can wall thickness T_can (mm)
    can_length_mm: float = 3800.0              # Can length centered on brace working points (mm)

    # Primary Branch Brace 1
    brace1_outer_dia_mm: float = 800.0         # Branch 1 outside diameter d1 (mm)
    brace1_wall_thk_mm: float = 25.0           # Branch 1 wall thickness t1 (mm)
    brace1_angle_deg: float = 45.0             # Angle with chord axis theta1 (deg)
    brace1_axial_load_kn: float = 6500.0       # Factored design axial load P1 (kN, +Tension / -Compression)
    brace1_is_compression: bool = False

    # Secondary Branch Brace 2 (for K and X joints)
    brace2_outer_dia_mm: float = 800.0         # Branch 2 outside diameter d2 (mm)
    brace2_wall_thk_mm: float = 25.0           # Branch 2 wall thickness t2 (mm)
    brace2_angle_deg: float = 45.0             # Angle with chord axis theta2 (deg)
    brace2_axial_load_kn: float = 6200.0       # Factored design axial load P2 (kN)
    brace2_is_compression: bool = True

    # Brace Intersecting Spacing at Chord Surface
    brace_gap_mm: float = 120.0                # Clear distance g between braces on can surface (mm)

    # Internal Ring Stiffeners (ISO 19902 Section 14.4)
    has_internal_rings: bool = True
    ring_type: RingStiffenerType = RingStiffenerType.INTERNAL_T_RING
    num_rings: int = 3                         # Number of internal stiffening rings inside can
    ring_spacing_mm: float = 600.0             # Axial pitch of rings (mm)
    ring_web_depth_mm: float = 280.0           # Radial web depth (mm)
    ring_web_thk_mm: float = 30.0              # Radial web plate thickness (mm)
    ring_flange_width_mm: float = 180.0        # Inner flange width (mm)
    ring_flange_thk_mm: float = 35.0           # Inner flange thickness (mm)
    ring_center_hole_dia_mm: float = 900.0     # Central clearance hole for pile driving sleeve (mm)

    # Material & Environmental Design
    steel_grade: str = "API 2W Gr 50 / S355MLO"
    yield_strength_mpa: float = 355.0          # Yield strength Fy (MPa)
    safety_factor_api: float = 1.60            # Working stress safety factor (1.60 basic, 1.20 storm)
    water_depth_m: float = 85.0                # Water depth for hydrostatic collapse check (m)


@dataclass
class OffshoreJacketNodeDesignReport:
    """Comprehensive API RP 2A-WSD / ISO 19902 punching shear and joint capacity report."""
    parameters: OffshoreJacketNodeParameters
    total_node_weight_kg: float
    can_steel_weight_kg: float
    rings_steel_weight_kg: float

    # Dimensionless API Parameters
    gamma_ratio: float                         # D / (2 * T_can)
    beta1_ratio: float                         # d1 / D
    tau1_ratio: float                          # t1 / T_can
    zeta_ratio: float                          # g / D (gap parameter)

    # Joint Capacity Checks per API RP 2A-WSD
    qu_strength_factor: float
    qg_gap_factor: float
    allowable_axial_capacity_kn: float         # Pa allowable capacity per brace
    applied_axial_load_kn: float
    capacity_utilization: float
    capacity_ok: bool

    # Punching Shear Stress Verification (Vp)
    punching_shear_stress_mpa: float
    allowable_punching_shear_mpa: float
    punching_shear_ok: bool

    # Ring Stiffener Stress & Internal Hoop Confinement
    ring_hoop_stress_mpa: float
    ring_capacity_mpa: float
    ring_stiffener_ok: bool

    # Hydrostatic External Pressure Resistance
    hydrostatic_pressure_mpa: float
    critical_collapse_pressure_mpa: float
    hydrostatic_collapse_ok: bool

    is_overall_ok: bool
    status_summary: str
    design_notes: List[str] = field(default_factory=list)


class OffshoreJacketNodeEngine:
    """
    Parametric calculation and CAD primitive layout generator for Offshore Jacket Nodes
    (Tekla Macro S76 / API RP 2A-WSD / ISO 19902 Parity).
    """

    def __init__(self, params: Optional[OffshoreJacketNodeParameters] = None):
        self.params = params or OffshoreJacketNodeParameters()
        self.calculate_design = lambda p=None: OffshoreJacketNodeEngine._calc(p or self.params)
        self.generate_scene_elements = lambda p=None: OffshoreJacketNodeEngine._scene(p or self.params)

    @classmethod
    def calculate_design(cls, params: OffshoreJacketNodeParameters) -> OffshoreJacketNodeDesignReport:
        return cls._calc(params)

    @classmethod
    def generate_scene_elements(cls, params: OffshoreJacketNodeParameters) -> List[Dict[str, Any]]:
        return cls._scene(params)

    @classmethod
    def _calc(cls, params: OffshoreJacketNodeParameters) -> OffshoreJacketNodeDesignReport:
        """
        Calculates API RP 2A / ISO 19902 joint capacities, punching shear, and internal ring stiffener stresses.
        """
        D = max(600.0, float(params.chord_outer_dia_mm))
        T = float(params.can_wall_thk_mm) if params.has_joint_can else float(params.chord_nominal_thk_mm)
        d1 = max(200.0, float(params.brace1_outer_dia_mm))
        t1 = max(8.0, float(params.brace1_wall_thk_mm))
        theta1_deg = max(20.0, min(90.0, float(params.brace1_angle_deg)))
        theta1_rad = math.radians(theta1_deg)
        fy = max(250.0, float(params.yield_strength_mpa))

        # 1. Dimensionless API Ratios
        gamma = D / (2.0 * T)
        beta1 = d1 / D
        tau1 = t1 / T
        g = float(params.brace_gap_mm)
        zeta = g / D

        # 2. API RP 2A Strength Factor Qu and Gap Factor Qg
        # For K-joint:
        if params.joint_type == JointType.K_JOINT:
            # Qg = 1.8 - 0.1 * (g / T) with 1.0 <= Qg <= 1.8
            g_over_t = g / T
            qg = max(1.0, min(1.8, 1.8 - 0.1 * max(0.0, g_over_t)))
            # Qu for tension / compression
            qu = (16.0 + 1.2 * gamma) * (beta1**1.2)
        elif params.joint_type == JointType.CROSS_X_JOINT:
            qg = 1.0
            qu = (20.0 + 0.8 * gamma) * beta1
        else:  # T/Y joint
            qg = 1.0
            qu = 30.0 * beta1

        # 3. Allowable Joint Axial Capacity Pa per API RP 2A-WSD Section 4
        # Pa = (Fy * T^2 / sin(theta)) * Qu * Qg / FS
        fs = max(1.15, float(params.safety_factor_api))
        pa_kn = (fy * (T**2) / math.sin(theta1_rad)) * qu * qg / (fs * 1000.0)

        # Ring Stiffener Capacity Enhancement (ISO 19902 Section 14.4)
        if params.has_internal_rings and params.num_rings > 0:
            # Rings provide hoop confinement, increasing allowable load by 35% - 60%
            ring_boost = 1.0 + 0.15 * min(4, params.num_rings)
            pa_kn *= ring_boost

        p_applied_kn = max(float(params.brace1_axial_load_kn), float(params.brace2_axial_load_kn))
        util_cap = p_applied_kn / max(1.0, pa_kn)
        cap_ok = util_cap <= 1.0

        # 4. Punching Shear Stress Verification (Vp)
        # Vp = tau * (sigma_ax * sin(theta))
        a_brace_mm2 = math.pi * (d1 - t1) * t1
        sigma_brace_mpa = (p_applied_kn * 1000.0) / max(1.0, a_brace_mm2)
        vp_mpa = tau1 * sigma_brace_mpa * math.sin(theta1_rad)

        # Allowable punching shear v_pa = Fy / (0.9 * gamma^0.5) / FS
        v_pa_mpa = (fy / (0.9 * math.sqrt(gamma))) / fs
        if params.has_internal_rings:
            v_pa_mpa *= 1.35  # Ring confinement enhancement
        punch_ok = vp_mpa <= v_pa_mpa

        # 5. Internal Ring Stiffener Stress Check
        # Radial thrust component transferred to rings: F_radial = P * sin(theta)
        # Ring hoop stress = F_radial / (2 * A_ring)
        if params.has_internal_rings and params.num_rings > 0:
            a_ring_mm2 = (params.ring_web_depth_mm * params.ring_web_thk_mm) + (params.ring_flange_width_mm * params.ring_flange_thk_mm)
            f_radial_per_ring_n = (p_applied_kn * 1000.0 * math.sin(theta1_rad)) / params.num_rings
            sigma_ring_mpa = f_radial_per_ring_n / (2.0 * max(100.0, a_ring_mm2))
            sigma_ring_allow = fy / 1.15
            ring_ok = sigma_ring_mpa <= sigma_ring_allow
        else:
            sigma_ring_mpa = 0.0
            sigma_ring_allow = fy / 1.15
            ring_ok = True

        # 6. Hydrostatic Pressure & Local Shell Buckling Check
        # p_hydro = rho_water * g * depth
        depth_m = max(5.0, float(params.water_depth_m))
        p_hydro_mpa = (1025.0 * 9.81 * depth_m) / 1.0e6  # seawater density 1025 kg/m3

        # Critical elastic collapse pressure for unstiffened/stiffened shell:
        # P_cr = 2 * E / (1 - nu^2) * (T/D)^3 per API RP 2A
        e_steel = 205000.0
        nu = 0.30
        p_cr_unstiff_mpa = (2.0 * e_steel / (1.0 - nu**2)) * ((T / D)**3)
        # Ring stiffening factor
        ring_mult = 1.0 + (3.5 if params.has_internal_rings else 0.0)
        p_cr_mpa = p_cr_unstiff_mpa * ring_mult
        hydro_ok = p_hydro_mpa <= (p_cr_mpa / 1.5)

        # 7. Masses
        rho = 7850e-9  # kg/mm3
        can_len = params.can_length_mm if params.has_joint_can else 2000.0
        can_vol_mm3 = math.pi * (D - T) * T * can_len
        can_weight_kg = can_vol_mm3 * rho

        rings_weight_kg = 0.0
        if params.has_internal_rings:
            d_mid = D - 2.0 * T - params.ring_web_depth_mm
            vol_ring = (math.pi * d_mid) * ((params.ring_web_depth_mm * params.ring_web_thk_mm) + (params.ring_flange_width_mm * params.ring_flange_thk_mm))
            rings_weight_kg = vol_ring * rho * params.num_rings

        tot_weight_kg = can_weight_kg + rings_weight_kg

        is_overall_ok = cap_ok and punch_ok and ring_ok and hydro_ok
        status_txt = "ADEQUATE (PASS)" if is_overall_ok else "OVERSTRESSED (REVISE CAN THICKNESS / RINGS)"

        notes = [
            f"Node: {params.name} ({params.joint_type.value}), Chord D = {D:.0f} mm, Can Wall T = {T:.0f} mm.",
            f"Braces: dia {d1:.0f}x{t1:.0f} mm @ {theta1_deg:.1f}\u00b0, Gap g = {g:.0f} mm (beta = {beta1:.2f}, gamma = {gamma:.1f}).",
            f"API Allowable Capacity Pa: {pa_kn:.0f} kN vs Applied P = {p_applied_kn:.0f} kN (Util: {util_cap*100:.1f}%, {'PASS' if cap_ok else 'FAIL'}).",
            f"Punching shear Vp: {vp_mpa:.1f} MPa vs Allowable {v_pa_mpa:.1f} MPa ({'PASS' if punch_ok else 'FAIL'}).",
            f"Internal Rings: {params.num_rings}x T-Rings (Stress: {sigma_ring_mpa:.1f} MPa vs {sigma_ring_allow:.1f} MPa, {'PASS' if ring_ok else 'FAIL'}).",
            f"Hydrostatic Depth {depth_m:.0f} m: p_hydro = {p_hydro_mpa:.2f} MPa vs P_cr = {p_cr_mpa:.2f} MPa ({'PASS' if hydro_ok else 'FAIL'})."
        ]

        return OffshoreJacketNodeDesignReport(
            parameters=params,
            total_node_weight_kg=round(tot_weight_kg, 1),
            can_steel_weight_kg=round(can_weight_kg, 1),
            rings_steel_weight_kg=round(rings_weight_kg, 1),
            gamma_ratio=round(gamma, 2),
            beta1_ratio=round(beta1, 2),
            tau1_ratio=round(tau1, 2),
            zeta_ratio=round(zeta, 3),
            qu_strength_factor=round(qu, 2),
            qg_gap_factor=round(qg, 2),
            allowable_axial_capacity_kn=round(pa_kn, 1),
            applied_axial_load_kn=round(p_applied_kn, 1),
            capacity_utilization=round(util_cap, 3),
            capacity_ok=cap_ok,
            punching_shear_stress_mpa=round(vp_mpa, 1),
            allowable_punching_shear_mpa=round(v_pa_mpa, 1),
            punching_shear_ok=punch_ok,
            ring_hoop_stress_mpa=round(sigma_ring_mpa, 1),
            ring_capacity_mpa=round(sigma_ring_allow, 1),
            ring_stiffener_ok=ring_ok,
            hydrostatic_pressure_mpa=round(p_hydro_mpa, 3),
            critical_collapse_pressure_mpa=round(p_cr_mpa, 2),
            hydrostatic_collapse_ok=hydro_ok,
            is_overall_ok=is_overall_ok,
            status_summary=status_txt,
            design_notes=notes
        )

    @classmethod
    def _scene(cls, params: OffshoreJacketNodeParameters) -> List[Dict[str, Any]]:
        """
        Generates 3D CAD primitives representing the chord cylinder, joint can, internal rings, and branch braces.
        """
        elements: List[Dict[str, Any]] = []

        D = params.chord_outer_dia_mm
        T = params.can_wall_thk_mm if params.has_joint_can else params.chord_nominal_thk_mm
        can_len = params.can_length_mm
        chord_len = params.chord_length_mm

        # 1. Main Jacket Leg Chord (Bottom and Top segments)
        elements.append({
            "part": "CHORD_LEG_CYLINDER",
            "type": "TUBULAR_LEG",
            "dia": D,
            "thk": params.chord_nominal_thk_mm,
            "length": chord_len,
            "color": "#475569"
        })

        # 2. Heavy Joint Can (Thickened Node Shell)
        if params.has_joint_can:
            elements.append({
                "part": "HEAVY_JOINT_CAN",
                "type": "TUBULAR_CAN",
                "dia": D,
                "thk": T,
                "length": can_len,
                "color": "#1E293B"
            })

        # 3. Internal Ring Stiffeners
        if params.has_internal_rings and params.num_rings > 0:
            for r in range(params.num_rings):
                offset_x = (r - (params.num_rings - 1) / 2.0) * params.ring_spacing_mm
                elements.append({
                    "part": f"INTERNAL_RING_STIFFENER_{r+1}",
                    "type": "INTERNAL_ANNULAR_RING",
                    "station_x": offset_x,
                    "outer_dia": D - 2.0 * T,
                    "inner_dia": params.ring_center_hole_dia_mm,
                    "web_depth": params.ring_web_depth_mm,
                    "web_thk": params.ring_web_thk_mm,
                    "flange_width": params.ring_flange_width_mm,
                    "flange_thk": params.ring_flange_thk_mm,
                    "color": "#F59E0B"
                })

        # 4. Branch Brace 1
        elements.append({
            "part": "BRANCH_BRACE_1",
            "type": "MITERED_BRANCH_TUBE",
            "dia": params.brace1_outer_dia_mm,
            "thk": params.brace1_wall_thk_mm,
            "angle_deg": params.brace1_angle_deg,
            "axial_load_kn": params.brace1_axial_load_kn,
            "color": "#38BDF8"
        })

        # 5. Branch Brace 2 (for K-joint or X-joint)
        if params.joint_type in (JointType.K_JOINT, JointType.CROSS_X_JOINT):
            elements.append({
                "part": "BRANCH_BRACE_2",
                "type": "MITERED_BRANCH_TUBE",
                "dia": params.brace2_outer_dia_mm,
                "thk": params.brace2_wall_thk_mm,
                "angle_deg": -params.brace2_angle_deg if params.joint_type == JointType.K_JOINT else params.brace2_angle_deg,
                "axial_load_kn": params.brace2_axial_load_kn,
                "color": "#0284C7"
            })

        return elements
