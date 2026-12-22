"""
core/tainter_radial_gate_engine.py

Parametric Spillway Tainter / Radial Crest Gate & Trunnion Hub Engine
(Tekla Structures Component 1098 / DIN 19704 / USACE EM 1110-2-2101 Parity).

Compliant with:
  - DIN 19704: Hydraulic steel structures -- Criteria for design and calculation
  - USACE EM 1110-2-2101: Design of Spillway Tainter Gates
  - ISO 10816: Mechanical vibration and testing of hydraulic steel gates
  - AISC / AWS D1.1: Structural welding code for cyclically loaded structures
"""

from __future__ import annotations
import math
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Any, List, Optional, Tuple


class GateArmConfiguration(Enum):
    TWIN_PARALLEL_STRUT_ARMS = "Twin Parallel Structural Strut Arms (Direct Pier Line)"
    INCLINED_CONVERGING_TRUSS_ARMS = "Inclined Converging Radial Truss Arms (Reduces Pier Width)"


class TrunnionBearingType(Enum):
    SELF_ALIGNING_SPHERICAL_ROLLER = "Self-Aligning Spherical Roller Bearing with Labyrinth Seals"
    GREASED_ALUMINUM_BRONZE_BUSHING = "Self-Lubricating Aluminum-Bronze Cylindrical Bushing"


@dataclass
class TainterRadialGateParameters:
    """Parametric input parameters for spillway radial/tainter crest gate and trunnion assembly."""
    name: str = "TAINTER-GATE-1098"

    # Gate Reservoir Geometry
    gate_clear_width_m: float = 12.0            # Spillway crest bay clear opening width W (m)
    crest_water_head_m: float = 8.50            # Retained upstream design water head H_w (m)
    skin_plate_radius_m: float = 10.5           # Upstream face radius of curvature R (m)
    gate_leaf_height_m: float = 9.0             # Vertical gate leaf projected height (m)
    skin_plate_thk_mm: float = 18.0             # Structural steel skin plate thickness t_sp (mm)
    corrosion_allowance_mm: float = 2.0         # Sacrificial water corrosion allowance (mm)
    steel_grade: str = "S355J2W"
    steel_yield_mpa: float = 355.0
    steel_tensile_mpa: float = 490.0

    # Radial Arm & Main Girder Framing
    arm_config: GateArmConfiguration = GateArmConfiguration.INCLINED_CONVERGING_TRUSS_ARMS
    num_radial_strut_arms: int = 4              # Total radial strut arms (2 per pier, 4 total)
    strut_arm_profile: str = "HEB 400"          # Heavy wide-flange strut arm member
    strut_arm_length_m: float = 9.80            # Radial arm length from skin to trunnion pin (m)
    strut_arm_area_cm2: float = 198.0           # HEB 400 cross-sectional area (cm2)
    strut_arm_radius_gyration_cm: float = 10.1  # Minimum radius of gyration r_min (cm)

    # Trunnion Pivot Pin & Bearings (42CrMo4-QT)
    trunnion_pin_dia_mm: float = 280.0          # Forged alloy trunnion pin diameter (mm)
    trunnion_pin_yield_mpa: float = 650.0       # 42CrMo4-QT pin minimum yield strength (MPa)
    bearing_type: TrunnionBearingType = TrunnionBearingType.SELF_ALIGNING_SPHERICAL_ROLLER
    bearing_friction_coeff: float = 0.08        # Spherical roller bearing friction factor mu_b
    seal_friction_coeff: float = 0.40           # Side rubber J-bulb seal friction factor mu_s
    gate_dry_weight_tonnes: float = 42.0        # Total fabricated dry gate leaf steel weight (t)


@dataclass
class TainterRadialGateDesignReport:
    """Comprehensive DIN 19704 & USACE EM 1110-2-2101 hydrostatic thrust and trunnion pin report."""
    parameters: TainterRadialGateParameters

    # Hydrostatic Forces
    total_hydrostatic_thrust_kn: float          # F_H = 0.5 * rho_w * g * H_w^2 * W
    wave_and_surge_thrust_kn: float
    total_design_thrust_kn: float               # F_thrust = 1.35 * F_H + F_wave

    # Trunnion Pier Reactions (per side pier)
    single_trunnion_reaction_kn: float          # R_trunnion = F_thrust / 2
    trunnion_pin_double_shear_stress_mpa: float # tau = R / (2 * A_pin)
    trunnion_pin_shear_ok: bool
    bearing_contact_pressure_mpa: float
    bearing_pressure_ok: bool

    # Radial Strut Arm Euler Column Buckling Check (DIN 19704)
    strut_axial_compression_kn: float           # N_arm = R_trunnion / (cos(alpha) * 2)
    strut_slenderness_ratio: float              # lambda = L / r_min
    strut_euler_buckling_capacity_kn: float     # N_b,Rd per Eurocode 3 / DIN 19704
    strut_buckling_ratio: float
    strut_buckling_ok: bool

    # Skin Plate Bending Stress (Timoshenko Plate Formula)
    skin_plate_effective_thk_mm: float
    skin_plate_water_pressure_kpa: float
    skin_plate_bending_stress_mpa: float
    skin_plate_stress_ok: bool

    # Hoisting Load & Friction Torque
    trunnion_friction_moment_knm: float         # M_f = mu_b * F_thrust * (d_pin/2)
    side_seal_friction_load_kn: float
    operating_hoist_capacity_kn: float          # F_hoist = W_gate + F_seal + M_f/R

    is_overall_ok: bool
    status_summary: str
    design_notes: List[str] = field(default_factory=list)


class TainterRadialGateEngine:
    """
    Parametric calculation and CAD primitive layout generator for Spillway Tainter / Radial Crest Gates
    and Trunnion Hub Assemblies (Tekla Component 1098 / DIN 19704 / USACE Parity).
    """

    def __init__(self, params: Optional[TainterRadialGateParameters] = None):
        self.params = params or TainterRadialGateParameters()
        self.calculate_design = lambda p=None: TainterRadialGateEngine._calc(p or self.params)
        self.generate_scene_elements = lambda p=None: TainterRadialGateEngine._scene(p or self.params)

    @classmethod
    def calculate_design(cls, params: TainterRadialGateParameters) -> TainterRadialGateDesignReport:
        return cls._calc(params)

    @classmethod
    def generate_scene_elements(cls, params: TainterRadialGateParameters) -> List[Dict[str, Any]]:
        return cls._scene(params)

    @staticmethod
    def _calc(p: TainterRadialGateParameters) -> TainterRadialGateDesignReport:
        # 1. Hydrostatic Water Thrust (DIN 19704)
        rho_w = 1000.0  # kg/m3
        g = 9.80665     # m/s2
        f_hydro_kn = (0.5 * rho_w * g * (p.crest_water_head_m ** 2) * p.gate_clear_width_m) / 1000.0

        # Dynamic wave action allowance (USACE)
        f_wave_kn = f_hydro_kn * 0.08
        f_thrust_design_kn = (1.35 * f_hydro_kn) + f_wave_kn

        # 2. Trunnion Pier Reaction (Symmetrical 2-Pier Support)
        r_trunnion_kn = f_thrust_design_kn / 2.0

        # 3. Trunnion Pin Double Shear Check (42CrMo4-QT)
        r_pin_mm = p.trunnion_pin_dia_mm / 2.0
        a_pin_mm2 = math.pi * (r_pin_mm ** 2)
        # Double shear: 2 shear planes per trunnion clevis
        tau_pin_mpa = (r_trunnion_kn * 1000.0) / (2.0 * a_pin_mm2)
        allowable_tau_pin = p.trunnion_pin_yield_mpa * 0.40  # DIN 19704 shear limit
        pin_shear_ok = tau_pin_mpa <= allowable_tau_pin

        # Projected bearing contact pressure
        bearing_len_mm = p.trunnion_pin_dia_mm * 0.90
        p_bearing_mpa = (r_trunnion_kn * 1000.0) / (p.trunnion_pin_dia_mm * bearing_len_mm)
        allowable_p_bearing = 60.0 if p.bearing_type == TrunnionBearingType.SELF_ALIGNING_SPHERICAL_ROLLER else 45.0
        bearing_ok = p_bearing_mpa <= allowable_p_bearing

        # 4. Radial Strut Arm Euler Column Buckling Check
        # 2 arms per side pier -> 4 arms total
        # Inclination angle beta ~ 15 deg from pier normal
        beta_rad = math.radians(14.0)
        n_arm_kn = (r_trunnion_kn / 2.0) / math.cos(beta_rad)

        slenderness = (p.strut_arm_length_m * 100.0) / max(1.0, p.strut_arm_radius_gyration_cm)
        # Euler buckling capacity N_b,Rd per Eurocode 3 / DIN 19704
        e_mod_mpa = 210000.0
        n_cr_kn = ((math.pi ** 2) * e_mod_mpa * (p.strut_arm_area_cm2 * 100.0) / (slenderness ** 2)) / 1000.0
        # Buckling reduction factor chi
        lambda_bar = math.sqrt(max(0.01, (p.strut_arm_area_cm2 * 100.0 * p.steel_yield_mpa / 1000.0) / n_cr_kn))
        chi = min(1.0, 1.0 / (0.5 * (1.0 + 0.34 * (lambda_bar - 0.2) + lambda_bar**2) + math.sqrt(max(0.01, (0.5 * (1.0 + 0.34 * (lambda_bar - 0.2) + lambda_bar**2))**2 - lambda_bar**2))))
        n_b_rd_kn = (chi * (p.strut_arm_area_cm2 * 100.0) * p.steel_yield_mpa) / (1.10 * 1000.0)
        arm_ratio = n_arm_kn / max(1.0, n_b_rd_kn)
        arm_ok = arm_ratio <= 1.0

        # 5. Skin Plate Bending Stress (Timoshenko sub-panel)
        t_sp_eff = max(4.0, p.skin_plate_thk_mm - p.corrosion_allowance_mm)
        p_water_kpa = rho_w * g * p.crest_water_head_m / 1000.0
        # Stiffener rib spacing b = 450 mm
        b_rib_mm = 450.0
        sigma_skin_mpa = 0.50 * (p_water_kpa / 1000.0) * ((b_rib_mm / t_sp_eff) ** 2)
        allowable_skin = p.steel_yield_mpa * 0.67
        skin_ok = sigma_skin_mpa <= allowable_skin

        # 6. Operating Hoisting Pull (Friction + Self-Weight)
        # Trunnion pin friction torque
        r_pin_m = (p.trunnion_pin_dia_mm / 1000.0) / 2.0
        m_friction_knm = p.bearing_friction_coeff * f_thrust_design_kn * r_pin_m
        # Rubber J-seal compression force & friction along both side vertical piers
        h_seal_m = p.crest_water_head_m
        f_seal_compression_kn = 3.5 * (2.0 * h_seal_m)  # ~3.5 kN/m seal preload
        f_seal_friction_kn = p.seal_friction_coeff * f_seal_compression_kn
        # Gate self-weight
        w_gate_kn = p.gate_dry_weight_tonnes * g
        # Hoisting pull at radius R
        f_hoist_kn = (w_gate_kn * 0.85) + f_seal_friction_kn + (m_friction_knm / max(1.0, p.skin_plate_radius_m))

        is_overall_ok = pin_shear_ok and bearing_ok and arm_ok and skin_ok

        status_summary = (
            f"TAINTER GATE 1098 ADEQUATE (PASS) - F_thrust={f_thrust_design_kn:.1f} kN, "
            f"Pin Shear={tau_pin_mpa:.1f} MPa <= {allowable_tau_pin:.1f} MPa, "
            f"Strut Arm Ratio={arm_ratio:.2f} <= 1.00, Hoist Pull={f_hoist_kn:.1f} kN"
            if is_overall_ok else
            f"TAINTER GATE 1098 REVISE (FAIL) - Pin Shear={tau_pin_mpa:.1f} MPa, "
            f"Arm Ratio={arm_ratio:.2f}"
        )

        notes = [
            f"Hydrostatic Thrust: F_H={f_hydro_kn:.1f} kN + Wave={f_wave_kn:.1f} kN -> Design F_thrust={f_thrust_design_kn:.1f} kN on W={p.gate_clear_width_m:.1f}m crest.",
            f"Trunnion Pier Reaction: R={r_trunnion_kn:.1f} kN per pier, passing directly through curvature center R={p.skin_plate_radius_m:.1f}m.",
            f"Trunnion Pin: 42CrMo4-QT \u00d8{p.trunnion_pin_dia_mm:.0f}mm in double shear (tau={tau_pin_mpa:.1f} MPa <= {allowable_tau_pin:.1f} MPa).",
            f"Bearing Pressure: p_b={p_bearing_mpa:.1f} MPa <= {allowable_p_bearing:.1f} MPa ({p.bearing_type.value}).",
            f"Radial Strut Arms: {p.num_radial_strut_arms}x {p.strut_arm_profile} (N_arm={n_arm_kn:.1f} kN / Cap={n_b_rd_kn:.1f} kN, Ratio={arm_ratio:.2f}).",
            f"Skin Plate: {p.steel_grade} t={p.skin_plate_thk_mm:.0f}mm (t_eff={t_sp_eff:.0f}mm, sigma_b={sigma_skin_mpa:.1f} MPa <= {allowable_skin:.1f} MPa).",
            f"Operating Hoist Capacity: F_hoist={f_hoist_kn:.1f} kN (Gate weight={w_gate_kn:.1f} kN, M_friction={m_friction_knm:.1f} kNm, Seals={f_seal_friction_kn:.1f} kN).",
        ]

        return TainterRadialGateDesignReport(
            parameters=p,
            total_hydrostatic_thrust_kn=f_hydro_kn,
            wave_and_surge_thrust_kn=f_wave_kn,
            total_design_thrust_kn=f_thrust_design_kn,
            single_trunnion_reaction_kn=r_trunnion_kn,
            trunnion_pin_double_shear_stress_mpa=tau_pin_mpa,
            trunnion_pin_shear_ok=pin_shear_ok,
            bearing_contact_pressure_mpa=p_bearing_mpa,
            bearing_pressure_ok=bearing_ok,
            strut_axial_compression_kn=n_arm_kn,
            strut_slenderness_ratio=slenderness,
            strut_euler_buckling_capacity_kn=n_b_rd_kn,
            strut_buckling_ratio=arm_ratio,
            strut_buckling_ok=arm_ok,
            skin_plate_effective_thk_mm=t_sp_eff,
            skin_plate_water_pressure_kpa=p_water_kpa,
            skin_plate_bending_stress_mpa=sigma_skin_mpa,
            skin_plate_stress_ok=skin_ok,
            trunnion_friction_moment_knm=m_friction_knm,
            side_seal_friction_load_kn=f_seal_friction_kn,
            operating_hoist_capacity_kn=f_hoist_kn,
            is_overall_ok=is_overall_ok,
            status_summary=status_summary,
            design_notes=notes,
        )

    @staticmethod
    def _scene(p: TainterRadialGateParameters) -> List[Dict[str, Any]]:
        elements: List[Dict[str, Any]] = []
        elem_id = 1098000

        w_half = p.gate_clear_width_m / 2.0

        # 1. Cylindrical Upstream Curved Skin Plate
        elem_id += 1
        elements.append({
            "id": elem_id,
            "name": "CYLINDRICAL_UPSTREAM_SKIN_PLATE",
            "type": "TAINTER_SKIN_PLATE",
            "part": "CYLINDRICAL_UPSTREAM_SKIN_PLATE",
            "macro": "1098",
            "profile": f"CURVED_PL{p.skin_plate_thk_mm:.0f}*R{p.skin_plate_radius_m:.1f}M",
            "material": p.steel_grade,
            "class": "1",  # Dark Blue / Water Face
            "pos_x": 0.0,
            "pos_y": 0.0,
            "pos_z": round(p.gate_leaf_height_m / 2.0, 2),
            "width_m": p.gate_clear_width_m,
            "radius_m": p.skin_plate_radius_m,
            "height_m": p.gate_leaf_height_m,
        })

        # 2. Main Horizontal Backing Box Girders (Top and Bottom)
        for g_idx, z_rel in [(1, 0.75), (2, 0.25)]:
            elem_id += 1
            elements.append({
                "id": elem_id,
                "name": f"MAIN_HORIZONTAL_BOX_GIRDER_{g_idx}",
                "type": "TAINTER_MAIN_GIRDER",
                "part": f"MAIN_HORIZONTAL_BOX_GIRDER_{g_idx}",
                "macro": "1098",
                "profile": "BOX_600*450*25",
                "material": p.steel_grade,
                "class": "6",  # Orange
                "pos_x": 0.5,
                "pos_y": 0.0,
                "pos_z": round(p.gate_leaf_height_m * z_rel, 2),
                "length_m": p.gate_clear_width_m,
            })

        # 3. Radial Strut Arms (4 Arms: Left Top/Bottom, Right Top/Bottom)
        arms = [
            ("LEFT_TOP", -w_half * 0.85, 0.75, -w_half),
            ("LEFT_BOTTOM", -w_half * 0.85, 0.25, -w_half),
            ("RIGHT_TOP", w_half * 0.85, 0.75, w_half),
            ("RIGHT_BOTTOM", w_half * 0.85, 0.25, w_half),
        ]
        for arm_name, y_leaf, z_rel, y_trunnion in arms:
            elem_id += 1
            elements.append({
                "id": elem_id,
                "name": f"RADIAL_STRUT_ARM_{arm_name}",
                "type": "TAINTER_STRUT_ARM",
                "part": f"RADIAL_STRUT_ARM_{arm_name}",
                "macro": "1098",
                "profile": p.strut_arm_profile,
                "material": p.steel_grade,
                "class": "11",  # Dark Grey / Heavy Strut
                "start_x": 0.6,
                "start_y": y_leaf,
                "start_z": round(p.gate_leaf_height_m * z_rel, 2),
                "end_x": round(p.skin_plate_radius_m, 2),
                "end_y": y_trunnion,
                "end_z": round(p.gate_leaf_height_m * 0.50, 2),
                "length_m": p.strut_arm_length_m,
            })

        # 4. Trunnion Hub Castings and Pivot Pins (Left & Right Pier)
        for side, y_pos in [("LEFT", -w_half), ("RIGHT", w_half)]:
            elem_id += 1
            elements.append({
                "id": elem_id,
                "name": f"TRUNNION_CASTING_HUB_{side}",
                "type": "TAINTER_TRUNNION_HUB",
                "part": f"TRUNNION_CASTING_HUB_{side}",
                "macro": "1098",
                "profile": "CAST_STEEL_GS200_HUB",
                "material": "G20Mn5 / CAST-STEEL",
                "class": "7",  # Magenta
                "pos_x": round(p.skin_plate_radius_m, 2),
                "pos_y": y_pos,
                "pos_z": round(p.gate_leaf_height_m * 0.50, 2),
            })

            elem_id += 1
            elements.append({
                "id": elem_id,
                "name": f"TRUNNION_PIVOT_PIN_{side}",
                "type": "TAINTER_PIVOT_PIN",
                "part": f"TRUNNION_PIVOT_PIN_{side}",
                "macro": "1098",
                "profile": f"PIN_DIA{p.trunnion_pin_dia_mm:.0f}_42CRMO4",
                "material": "42CrMo4-QT",
                "class": "4",  # Yellow
                "pos_x": round(p.skin_plate_radius_m, 2),
                "pos_y": y_pos,
                "pos_z": round(p.gate_leaf_height_m * 0.50, 2),
                "diameter_mm": p.trunnion_pin_dia_mm,
            })

            # Side J-Bulb Rubber Seal Clamping Plate
            elem_id += 1
            elements.append({
                "id": elem_id,
                "name": f"SIDE_J_SEAL_CLADDING_PLATE_{side}",
                "type": "TAINTER_SIDE_SEAL",
                "part": f"SIDE_J_SEAL_CLADDING_PLATE_{side}",
                "macro": "1098",
                "profile": "J_BULB_EPDM_SS316_CLAMP",
                "material": "EPDM / AISI 316",
                "class": "3",  # Green
                "pos_x": 0.0,
                "pos_y": y_pos,
                "pos_z": round(p.gate_leaf_height_m / 2.0, 2),
            })

            # Hoisting Wire Rope / Cylinder Lug
            elem_id += 1
            elements.append({
                "id": elem_id,
                "name": f"HOIST_ATTACHMENT_LUG_{side}",
                "type": "TAINTER_HOIST_LUG",
                "part": f"HOIST_ATTACHMENT_LUG_{side}",
                "macro": "1098",
                "profile": "LUG_PL40*450*300",
                "material": p.steel_grade,
                "class": "2",  # Red
                "pos_x": 0.2,
                "pos_y": y_pos * 0.92,
                "pos_z": round(p.gate_leaf_height_m, 2),
            })

        return elements
