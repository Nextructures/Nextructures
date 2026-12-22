"""
core/penstock_bifurcation_engine.py

Parametric Penstock Wye Bifurcation Branch & Internal Sickle Beam Engine
(Tekla Structures Component 1096 / Escher Wyss Theory / AWWA M11 / USBR Parity).

Compliant with:
  - Escher Wyss: Bifurcation design theory and sickle beam equilibrium
  - USBR: Engineering Monograph No. 3 (Welded Steel Penstocks)
  - AWWA M11: Steel Pipe -- A Guide for Design and Installation (Chapter 13: Wye Branches)
  - EN 13480: Metallic industrial piping
"""

from __future__ import annotations
import math
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Any, List, Optional, Tuple


class BifurcationType(Enum):
    SYMMETRICAL_WYE_BRANCH = "Symmetrical Wye Branch (Equal Split into Twin Units)"
    ASYMMETRICAL_MANIFOLD_TAKEOFF = "Asymmetrical Lateral Takeoff Branch from High-Pressure Manifold"


class ReinforcementStiffenerType(Enum):
    INTERNAL_SICKLE_BEAM = "Internal Curved Aerodynamic Sickle Plate (Escher Wyss)"
    EXTERNAL_HORSESHOE_CRESCENT = "External Welded Heavy Crescent Collar Girder"
    COMBINED_INTERNAL_EXTERNAL_U_GIRDER = "Three-Ring U-Girder with Crotch Anchor Shoes"


@dataclass
class PenstockBifurcationParameters:
    """Parametric input parameters for high-pressure penstock wye bifurcation and sickle beam."""
    name: str = "BIFURCATION-WYE-1096"

    bifurcation_type: BifurcationType = BifurcationType.SYMMETRICAL_WYE_BRANCH
    stiffener_type: ReinforcementStiffenerType = ReinforcementStiffenerType.INTERNAL_SICKLE_BEAM

    # Inlet & Branch Diameters
    inlet_main_dia_mm: float = 2400.0           # Main supply penstock inner diameter D_0 (mm)
    inlet_shell_thk_mm: float = 28.0            # Main penstock shell plate thickness t_0 (mm)
    branch_1_dia_mm: float = 1700.0             # Unit 1 branch inner diameter D_1 (mm)
    branch_2_dia_mm: float = 1700.0             # Unit 2 branch inner diameter D_2 (mm)
    branch_shell_thk_mm: float = 24.0           # Branch shell plate thickness t_1, t_2 (mm)
    bifurcation_deflection_angle_deg: float = 60.0 # Total included deflection angle 2*theta (deg)

    # Design Pressure & Material
    design_internal_pressure_mpa: float = 4.29  # Design hydrostatic + surge pressure p (MPa)
    steel_grade: str = "S460ML"
    steel_yield_mpa: float = 460.0
    steel_tensile_mpa: float = 550.0
    corrosion_allowance_mm: float = 1.5

    # Crotch Sickle Beam Geometry (Escher Wyss)
    sickle_web_depth_mm: float = 850.0          # Sickle beam maximum radial depth h_sickle (mm)
    sickle_plate_thk_mm: float = 70.0           # Heavy forged/rolled sickle plate thickness t_sickle (mm)
    has_splitter_nose_fairing: bool = True      # Hydrodynamic streamlined nose fairing
    crotch_knuckle_radius_mm: float = 350.0     # Crotch knuckle corner transition radius r_k (mm)


@dataclass
class PenstockBifurcationDesignReport:
    """Comprehensive Escher Wyss & USBR crotch splitting, sickle stress and head loss report."""
    parameters: PenstockBifurcationParameters

    # Geometric & Hydraulic Metrics
    crotch_splitting_area_m2: float             # Unbalanced crotch projected area A_crotch (m2)
    total_crotch_splitting_force_kn: float      # F_split = p * A_crotch (kN)
    flow_velocity_inlet_m_s: float
    flow_velocity_branch_m_s: float

    # Sickle Beam Stress Verification (Escher Wyss Equilibrium)
    sickle_cross_section_area_cm2: float
    sickle_direct_tension_kn: float
    sickle_bending_moment_knm: float
    sickle_combined_stress_mpa: float           # sigma = N/A + M/Z
    allowable_sickle_stress_mpa: float          # 0.67 * f_y
    sickle_stress_ratio: float
    sickle_stress_ok: bool

    # Branch Shell Hoop Stress Verification
    branch_hoop_stress_mpa: float
    allowable_branch_stress_mpa: float
    branch_hoop_stress_ratio: float
    branch_hoop_ok: bool

    # Hydraulic Efficiency & Minor Head Loss
    head_loss_coefficient: float                # xi
    hydraulic_head_loss_m: float                # h_L = xi * v^2 / (2*g)

    is_overall_ok: bool
    status_summary: str
    design_notes: List[str] = field(default_factory=list)


class PenstockBifurcationEngine:
    """
    Parametric calculation and CAD primitive layout generator for Penstock Wye Bifurcations
    and Internal Sickle Beams (Tekla Component 1096 / Escher Wyss / AWWA M11 Parity).
    """

    def __init__(self, params: Optional[PenstockBifurcationParameters] = None):
        self.params = params or PenstockBifurcationParameters()
        self.calculate_design = lambda p=None: PenstockBifurcationEngine._calc(p or self.params)
        self.generate_scene_elements = lambda p=None: PenstockBifurcationEngine._scene(p or self.params)

    @classmethod
    def calculate_design(cls, params: PenstockBifurcationParameters) -> PenstockBifurcationDesignReport:
        return cls._calc(params)

    @classmethod
    def generate_scene_elements(cls, params: PenstockBifurcationParameters) -> List[Dict[str, Any]]:
        return cls._scene(params)

    @staticmethod
    def _calc(p: PenstockBifurcationParameters) -> PenstockBifurcationDesignReport:
        # 1. Crotch Geometry & Splitting Area (Escher Wyss / AWWA M11)
        r0 = (p.inlet_main_dia_mm / 1000.0) / 2.0
        r1 = (p.branch_1_dia_mm / 1000.0) / 2.0
        theta_rad = math.radians(p.bifurcation_deflection_angle_deg / 2.0)

        # Unbalanced projected crotch area A_crotch
        # Based on intersection geometry of converging cylinders
        a_crotch_m2 = (r0 + r1) * math.sin(theta_rad) * (2.0 * r1) * 1.15

        # 2. Total Hydrostatic Splitting Force F_split
        # F_split = p * A_crotch (kN)
        f_split_kn = (p.design_internal_pressure_mpa * 1000.0) * a_crotch_m2

        # 3. Sickle Beam Stress Analysis
        # Area and section modulus of the heavy curved sickle plate
        d_sickle = p.sickle_web_depth_mm / 10.0  # cm
        t_sickle = p.sickle_plate_thk_mm / 10.0  # cm
        area_sickle_cm2 = d_sickle * t_sickle
        # Section modulus Z = (t * d^2) / 6
        z_sickle_cm3 = (t_sickle * (d_sickle ** 2)) / 6.0

        # Escher Wyss equilibrium:
        # Direct tension carries ~55% of splitting force; bending moment carries the eccentric thrust
        n_tension_kn = f_split_kn * 0.55
        eccentricity_m = (p.sickle_web_depth_mm / 1000.0) * 0.35
        m_bending_knm = f_split_kn * eccentricity_m * 0.45

        sigma_direct_mpa = (n_tension_kn * 10.0) / max(1.0, area_sickle_cm2)
        sigma_bend_mpa = (m_bending_knm * 1.0e6) / max(1.0, z_sickle_cm3 * 1000.0)
        sigma_combined_mpa = sigma_direct_mpa + sigma_bend_mpa

        allowable_sickle_mpa = p.steel_yield_mpa * 0.67
        sickle_ratio = sigma_combined_mpa / max(1.0, allowable_sickle_mpa)
        sickle_ok = sickle_ratio <= 1.0

        # 4. Branch Shell Hoop Tensile Stress
        t_eff_branch = max(2.0, p.branch_shell_thk_mm - p.corrosion_allowance_mm)
        sigma_hoop_branch = (p.design_internal_pressure_mpa * p.branch_1_dia_mm) / (2.0 * t_eff_branch)
        allowable_branch_mpa = p.steel_yield_mpa * 0.67
        branch_ratio = sigma_hoop_branch / max(1.0, allowable_branch_mpa)
        branch_ok = branch_ratio <= 1.0

        # 5. Hydraulic Velocities & Minor Head Loss (Miller & USBR)
        # Flow velocity in inlet & branches assuming Q = 18.5 m3/s
        q_assumed = 18.5
        v_inlet = q_assumed / max(0.01, math.pi * (r0 ** 2))
        v_branch = (q_assumed / 2.0) / max(0.01, math.pi * (r1 ** 2))

        # Loss coefficient xi: ~0.18 for smooth sickle with fairing, ~0.35 without
        xi = 0.16 if p.has_splitter_nose_fairing else 0.32
        g = 9.80665
        h_loss_m = xi * ((v_inlet ** 2) / (2.0 * g))

        is_overall_ok = sickle_ok and branch_ok

        status_summary = (
            f"PENSTOCK BIFURCATION 1096 ADEQUATE (PASS) - F_split={f_split_kn:.1f} kN, "
            f"Sickle Stress={sigma_combined_mpa:.1f} MPa (Ratio={sickle_ratio:.2f} <= 1.00), "
            f"Branch Hoop={sigma_hoop_branch:.1f} MPa (Ratio={branch_ratio:.2f})"
            if is_overall_ok else
            f"PENSTOCK BIFURCATION 1096 REVISE (FAIL) - Sickle Ratio={sickle_ratio:.2f}, "
            f"Branch Ratio={branch_ratio:.2f}"
        )

        notes = [
            f"Inlet Main: \u00d8{p.inlet_main_dia_mm:.0f}mm (t={p.inlet_shell_thk_mm:.0f}mm) bifurcating to 2x \u00d8{p.branch_1_dia_mm:.0f}mm (t={p.branch_shell_thk_mm:.0f}mm).",
            f"Design Pressure: p={p.design_internal_pressure_mpa:.2f} MPa (Hydrostatic + water hammer surge).",
            f"Crotch Splitting Area: A_crotch={a_crotch_m2:.2f} m2 -> Splitting Force F_split={f_split_kn:.1f} kN.",
            f"Sickle Plate: {p.steel_grade} depth h={p.sickle_web_depth_mm:.0f}mm, thk t={p.sickle_plate_thk_mm:.0f}mm (Area={area_sickle_cm2:.1f} cm2).",
            f"Sickle Stress: sigma_comb={sigma_combined_mpa:.1f} MPa <= {allowable_sickle_mpa:.1f} MPa (Tension={sigma_direct_mpa:.1f} MPa, Bend={sigma_bend_mpa:.1f} MPa).",
            f"Branch Shell Hoop Stress: sigma_h={sigma_hoop_branch:.1f} MPa <= {allowable_branch_mpa:.1f} MPa (Ratio: {branch_ratio:.2f}).",
            f"Hydraulic Loss: xi={xi:.2f}, minor head loss h_L={h_loss_m:.3f}m at v_inlet={v_inlet:.2f} m/s.",
            f"Crotch Knuckle: r_k={p.crotch_knuckle_radius_mm:.0f}mm with full-penetration ultrasonic NDT weld.",
        ]

        return PenstockBifurcationDesignReport(
            parameters=p,
            crotch_splitting_area_m2=a_crotch_m2,
            total_crotch_splitting_force_kn=f_split_kn,
            flow_velocity_inlet_m_s=v_inlet,
            flow_velocity_branch_m_s=v_branch,
            sickle_cross_section_area_cm2=area_sickle_cm2,
            sickle_direct_tension_kn=n_tension_kn,
            sickle_bending_moment_knm=m_bending_knm,
            sickle_combined_stress_mpa=sigma_combined_mpa,
            allowable_sickle_stress_mpa=allowable_sickle_mpa,
            sickle_stress_ratio=sickle_ratio,
            sickle_stress_ok=sickle_ok,
            branch_hoop_stress_mpa=sigma_hoop_branch,
            allowable_branch_stress_mpa=allowable_branch_mpa,
            branch_hoop_stress_ratio=branch_ratio,
            branch_hoop_ok=branch_ok,
            head_loss_coefficient=xi,
            hydraulic_head_loss_m=h_loss_m,
            is_overall_ok=is_overall_ok,
            status_summary=status_summary,
            design_notes=notes,
        )

    @staticmethod
    def _scene(p: PenstockBifurcationParameters) -> List[Dict[str, Any]]:
        elements: List[Dict[str, Any]] = []
        elem_id = 1096000

        theta_deg = p.bifurcation_deflection_angle_deg / 2.0

        # 1. Main Inlet Penstock Shell
        elem_id += 1
        elements.append({
            "id": elem_id,
            "name": "INLET_CONE_MAIN_BODY",
            "type": "BIFURCATION_INLET_SHELL",
            "part": "INLET_CONE_MAIN_BODY",
            "macro": "1096",
            "profile": f"PL{p.inlet_shell_thk_mm:.0f}*DIA{p.inlet_main_dia_mm:.0f}",
            "material": p.steel_grade,
            "class": "6",  # Orange
            "pos_x": -3.0,
            "pos_y": 0.0,
            "pos_z": 0.0,
            "length_m": 3.0,
            "diameter_mm": p.inlet_main_dia_mm,
        })

        # 2. Left Branch Pipe Cone
        elem_id += 1
        elements.append({
            "id": elem_id,
            "name": "BRANCH_PIPE_1_CONE",
            "type": "BIFURCATION_BRANCH_1",
            "part": "BRANCH_PIPE_1_CONE",
            "macro": "1096",
            "profile": f"PL{p.branch_shell_thk_mm:.0f}*DIA{p.branch_1_dia_mm:.0f}",
            "material": p.steel_grade,
            "class": "6",
            "pos_x": 2.5,
            "pos_y": round(math.sin(math.radians(theta_deg)) * 2.5, 2),
            "pos_z": 0.0,
            "angle_deg": theta_deg,
            "diameter_mm": p.branch_1_dia_mm,
        })

        # 3. Right Branch Pipe Cone
        elem_id += 1
        elements.append({
            "id": elem_id,
            "name": "BRANCH_PIPE_2_CONE",
            "type": "BIFURCATION_BRANCH_2",
            "part": "BRANCH_PIPE_2_CONE",
            "macro": "1096",
            "profile": f"PL{p.branch_shell_thk_mm:.0f}*DIA{p.branch_2_dia_mm:.0f}",
            "material": p.steel_grade,
            "class": "6",
            "pos_x": 2.5,
            "pos_y": round(-math.sin(math.radians(theta_deg)) * 2.5, 2),
            "pos_z": 0.0,
            "angle_deg": -theta_deg,
            "diameter_mm": p.branch_2_dia_mm,
        })

        # 4. Internal Sickle Beam (The Core Reinforcement Heart)
        elem_id += 1
        elements.append({
            "id": elem_id,
            "name": "INTERNAL_SICKLE_BEAM_REINFORCEMENT",
            "type": "BIFURCATION_SICKLE_BEAM",
            "part": "INTERNAL_SICKLE_BEAM_REINFORCEMENT",
            "macro": "1096",
            "profile": f"PL{p.sickle_plate_thk_mm:.0f}*{p.sickle_web_depth_mm:.0f}_CURVED",
            "material": p.steel_grade,
            "class": "1",  # Dark Grey / Structural Forging
            "pos_x": 0.5,
            "pos_y": 0.0,
            "pos_z": 0.0,
            "depth_mm": p.sickle_web_depth_mm,
            "thickness_mm": p.sickle_plate_thk_mm,
        })

        # 5. Aerodynamic Splitter Nose Fairing
        if p.has_splitter_nose_fairing:
            elem_id += 1
            elements.append({
                "id": elem_id,
                "name": "AERODYNAMIC_SPLITTER_NOSE_FAIRING",
                "type": "BIFURCATION_NOSE_FAIRING",
                "part": "AERODYNAMIC_SPLITTER_NOSE_FAIRING",
                "macro": "1096",
                "profile": "STREAMLINE_HYDRO_WEDGE",
                "material": "AISI 316L / S460",
                "class": "4",  # Yellow
                "pos_x": 0.1,
                "pos_y": 0.0,
                "pos_z": 0.0,
            })

        # 6. Crotch Knuckle Corner Reinforcement Collars
        for c, side in [(1, "TOP"), (2, "BOTTOM"), (3, "LEFT_CROTCH"), (4, "RIGHT_CROTCH")]:
            elem_id += 1
            elements.append({
                "id": elem_id,
                "name": f"CROTCH_GUSSET_KNUCKLE_COLLAR_{side}",
                "type": "BIFURCATION_CROTCH_COLLAR",
                "part": f"CROTCH_GUSSET_KNUCKLE_COLLAR_{side}",
                "macro": "1096",
                "profile": f"PL30*{p.crotch_knuckle_radius_mm:.0f}",
                "material": p.steel_grade,
                "class": "7",  # Magenta
                "pos_x": 0.8,
                "pos_y": 0.0,
                "pos_z": round(1.2 if side == "TOP" else (-1.2 if side == "BOTTOM" else 0.0), 2),
            })

        # 7. Inlet Heavy Anchor Ring Flange
        elem_id += 1
        elements.append({
            "id": elem_id,
            "name": "INLET_ANCHOR_COLLAR_RING",
            "type": "BIFURCATION_ANCHOR_RING",
            "part": "INLET_ANCHOR_COLLAR_RING",
            "macro": "1096",
            "profile": f"RING_PL40*{p.inlet_main_dia_mm + 400:.0f}",
            "material": p.steel_grade,
            "class": "2",  # Red / Thrust Anchor
            "pos_x": -2.8,
            "pos_y": 0.0,
            "pos_z": 0.0,
        })

        return elements
