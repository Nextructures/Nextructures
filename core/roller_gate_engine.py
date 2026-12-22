"""
core/roller_gate_engine.py

Parametric Vertical Lift Roller Sluice Gate & Wheel Carriage Wheel-Track Engine
(Tekla Structures Macro S87 / DIN 19704 / USACE EM 1110-2-2607 Parity).

Compliant with:
  - DIN 19704: Hydraulic steel structures -- Criteria for design and calculation
  - USACE EM 1110-2-2607: Planning and Design of Navigation Dams (Roller Gates)
  - ISO 10816: Mechanical vibration and hydro-dynamic stability of gates
"""

from __future__ import annotations
import math
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Any, List, Optional, Tuple


class RollerCarriageType(Enum):
    FIXED_AXLE_WHEEL_CARRIAGE = "Fixed-Axle Forged Flanged Steel Wheels with Roller Bearings"
    STONEY_ROLLER_TRAIN = "Free Live Stoney Roller Train Carriage for High Head Intake"


class BottomLipProfile(Enum):
    KNIFE_EDGE_DOWNPULL_DEFLECTOR = "Aerated 45\u00b0 Knife-Edge Lip Profile (Suppresses Hydrodynamic Downpull)"
    FLAT_BOTTOM_TIMBER_SILL = "Flush Flat Bottom with Neoprene/Timber Seating Cushion"


@dataclass
class RollerGateParameters:
    """Parametric input parameters for vertical lift roller sluice gate and wheel carriages."""
    name: str = "ROLLER-GATE-S87"

    # Intake Sluice Bay Geometry
    sluice_clear_span_m: float = 8.0            # Clear sluice intake span between piers W (m)
    gate_leaf_height_m: float = 6.50            # Vertical gate leaf height H_leaf (m)
    operating_water_head_m: float = 6.00        # Retained upstream design water head H_w (m)
    skin_plate_thk_mm: float = 16.0             # Structural skin plate thickness t_sp (mm)
    corrosion_allowance_mm: float = 2.0         # Sacrificial corrosion allowance (mm)
    steel_grade: str = "S355J2"
    steel_yield_mpa: float = 355.0

    # Wheel Carriage & Axle Hardware
    carriage_type: RollerCarriageType = RollerCarriageType.FIXED_AXLE_WHEEL_CARRIAGE
    num_wheels_per_side: int = 4                # Wheels per side pier track (4 per side, 8 total)
    wheel_tread_dia_mm: float = 550.0           # Forged alloy flanged steel wheel tread diameter (mm)
    wheel_rim_width_mm: float = 120.0           # Effective wheel-to-rail contact width b (mm)
    wheel_axle_dia_mm: float = 160.0            # Forged alloy pin axle diameter (mm)
    wheel_steel_grade: str = "42CrMo4-QT"       # Quenched and tempered alloy wheel steel
    wheel_yield_mpa: float = 650.0
    track_rail_profile: str = "CR-100_STAINLESS" # Embedded stainless steel guide track rail

    # Hydrodynamic Bottom Lip & Hoisting
    bottom_lip: BottomLipProfile = BottomLipProfile.KNIFE_EDGE_DOWNPULL_DEFLECTOR
    gate_dead_weight_tonnes: float = 22.0       # Total gate leaf dry steel weight (t)
    wheel_rolling_friction_coeff: float = 0.05  # Rolling resistance friction factor f_roll
    seal_sliding_friction_coeff: float = 0.35   # Side rubber seal sliding friction factor mu_s


@dataclass
class RollerGateDesignReport:
    """Comprehensive DIN 19704 & USACE EM 1110-2-2607 hydrostatic wheel reaction and Hertz stress report."""
    parameters: RollerGateParameters

    # Hydrostatic Forces
    total_hydrostatic_thrust_kn: float          # F_H = 0.5 * rho_w * g * H_w^2 * W
    design_thrust_kn: float                     # F_thrust = 1.35 * F_H

    # Wheel Reaction & Hertzian Contact Stress
    single_wheel_reaction_kn: float             # R_wheel = F_thrust / (2 * N_wheels)
    hertzian_contact_stress_mpa: float          # sigma_Hertz = sqrt(E * R / (pi * (1-nu^2) * r * b))
    allowable_hertz_stress_mpa: float           # 1.40 * f_y (DIN 19704 contact limit)
    hertz_contact_ok: bool

    # Wheel Axle Pin Double Shear Stress
    axle_double_shear_stress_mpa: float
    axle_shear_ok: bool

    # Horizontal Main Backing Girder Bending Stress
    num_horizontal_girders: int
    girder_tributary_load_kn_per_m: float
    girder_bending_moment_knm: float
    girder_bending_stress_mpa: float
    girder_stress_ok: bool

    # Operating Hoisting Pull & Downpull
    hydrodynamic_downpull_kn: float             # Downpull suction on cracked-open gate bottom
    total_wheel_rolling_resistance_kn: float
    side_seal_friction_kn: float
    operating_hoist_capacity_kn: float          # F_hoist = W_gate + F_downpull + F_seal + F_wheel

    is_overall_ok: bool
    status_summary: str
    design_notes: List[str] = field(default_factory=list)


class RollerGateEngine:
    """
    Parametric calculation and CAD primitive layout generator for Vertical Lift Roller Sluice Gates
    and Wheel Carriage Assemblies (Tekla Macro S87 / DIN 19704 / USACE Parity).
    """

    def __init__(self, params: Optional[RollerGateParameters] = None):
        self.params = params or RollerGateParameters()
        self.calculate_design = lambda p=None: RollerGateEngine._calc(p or self.params)
        self.generate_scene_elements = lambda p=None: RollerGateEngine._scene(p or self.params)

    @classmethod
    def calculate_design(cls, params: RollerGateParameters) -> RollerGateDesignReport:
        return cls._calc(params)

    @classmethod
    def generate_scene_elements(cls, params: RollerGateParameters) -> List[Dict[str, Any]]:
        return cls._scene(params)

    @staticmethod
    def _calc(p: RollerGateParameters) -> RollerGateDesignReport:
        # 1. Total Hydrostatic Thrust (DIN 19704)
        rho_w = 1000.0  # kg/m3
        g = 9.80665     # m/s2
        f_hydro_kn = (0.5 * rho_w * g * (p.operating_water_head_m ** 2) * p.sluice_clear_span_m) / 1000.0
        f_thrust_design_kn = f_hydro_kn * 1.35

        # 2. Wheel Load Distribution (2 side wheel carriages)
        n_wheels_total = p.num_wheels_per_side * 2
        r_wheel_kn = f_thrust_design_kn / max(1, n_wheels_total)

        # 3. Hertzian Contact Stress between Cylinder Wheel & Flat Rail (Hertz Theory)
        # sigma_H = sqrt((E * F) / (pi * (1 - nu^2) * r_wheel * b))
        e_steel = 210000.0  # MPa
        nu = 0.30
        r_wheel_mm = p.wheel_tread_dia_mm / 2.0
        f_wheel_n = r_wheel_kn * 1000.0
        b_rim_mm = p.wheel_rim_width_mm

        hertz_denom = math.pi * (1.0 - (nu ** 2)) * r_wheel_mm * b_rim_mm
        sigma_hertz_mpa = math.sqrt((e_steel * f_wheel_n) / max(1.0, hertz_denom))
        # DIN 19704 allowable contact stress ~ 1.40 * yield of wheel alloy
        allowable_hertz_mpa = p.wheel_yield_mpa * 1.40
        hertz_ok = sigma_hertz_mpa <= allowable_hertz_mpa

        # 4. Wheel Axle Pin Double Shear Stress
        r_axle_mm = p.wheel_axle_dia_mm / 2.0
        a_axle_mm2 = math.pi * (r_axle_mm ** 2)
        tau_axle_mpa = (r_wheel_kn * 1000.0) / (2.0 * a_axle_mm2)
        allowable_tau_axle = p.wheel_yield_mpa * 0.40
        axle_ok = tau_axle_mpa <= allowable_tau_axle

        # 5. Main Horizontal Girder Bending (4 Primary Horizontal Girders)
        num_girders = 4
        q_girder_kn_m = f_thrust_design_kn / (num_girders * p.sluice_clear_span_m)
        m_girder_knm = (q_girder_kn_m * (p.sluice_clear_span_m ** 2)) / 8.0
        # Welded wide-flange girder profile: HEB 600 / W24x131 equivalent (Z ~ 3200 cm3)
        z_girder_cm3 = 3200.0
        sigma_girder_mpa = (m_girder_knm * 1.0e6) / (z_girder_cm3 * 1000.0)
        allowable_girder_mpa = p.steel_yield_mpa * 0.67
        girder_ok = sigma_girder_mpa <= allowable_girder_mpa

        # 6. Hydrodynamic Downpull Force & Hoisting Resistance
        # Downpull on cracked-open bottom lip during hoisting
        if p.bottom_lip == BottomLipProfile.KNIFE_EDGE_DOWNPULL_DEFLECTOR:
            c_downpull = 0.08  # Aerated knife-edge deflector significantly suppresses suction
        else:
            c_downpull = 0.22  # Flat bottom has high suction eddy zone
        delta_p_downpull = rho_w * g * p.operating_water_head_m / 1000.0  # kPa
        bottom_area_m2 = p.sluice_clear_span_m * 0.45  # bottom lip projection
        f_downpull_kn = c_downpull * delta_p_downpull * bottom_area_m2

        # Rolling resistance of all wheels under thrust
        f_wheel_roll_kn = p.wheel_rolling_friction_coeff * f_thrust_design_kn
        # Rubber side seal friction
        f_seal_friction_kn = p.seal_sliding_friction_coeff * (3.0 * (2.0 * p.operating_water_head_m))
        # Total gate dry self-weight
        w_gate_kn = p.gate_dead_weight_tonnes * g
        f_hoist_total_kn = w_gate_kn + f_downpull_kn + f_wheel_roll_kn + f_seal_friction_kn

        is_overall_ok = hertz_ok and axle_ok and girder_ok

        status_summary = (
            f"ROLLER GATE S87 ADEQUATE (PASS) - F_thrust={f_thrust_design_kn:.1f} kN, "
            f"Wheel Load={r_wheel_kn:.1f} kN, Hertz Stress={sigma_hertz_mpa:.1f} MPa <= {allowable_hertz_mpa:.1f} MPa, "
            f"Hoist Pull={f_hoist_total_kn:.1f} kN"
            if is_overall_ok else
            f"ROLLER GATE S87 REVISE (FAIL) - Hertz={sigma_hertz_mpa:.1f} MPa / {allowable_hertz_mpa:.1f} MPa, "
            f"Axle Shear={tau_axle_mpa:.1f} MPa"
        )

        notes = [
            f"Hydrostatic Thrust: F_H={f_hydro_kn:.1f} kN on W={p.sluice_clear_span_m:.1f}m span (Design F_thrust={f_thrust_design_kn:.1f} kN at H_w={p.operating_water_head_m:.1f}m).",
            f"Wheel Carriage: {p.num_wheels_per_side} wheels per side ({n_wheels_total} total) -> R_wheel={r_wheel_kn:.1f} kN per wheel.",
            f"Hertz Contact: sigma_H={sigma_hertz_mpa:.1f} MPa <= {allowable_hertz_mpa:.1f} MPa (\u00d8{p.wheel_tread_dia_mm:.0f}mm 42CrMo4-QT on {p.track_rail_profile}).",
            f"Wheel Axle: \u00d8{p.wheel_axle_dia_mm:.0f}mm pin in double shear (tau={tau_axle_mpa:.1f} MPa <= {allowable_tau_axle:.1f} MPa).",
            f"Horizontal Girders: {num_girders}x main girders (M={m_girder_knm:.1f} kNm, sigma_b={sigma_girder_mpa:.1f} MPa <= {allowable_girder_mpa:.1f} MPa).",
            f"Downpull Suction: F_dp={f_downpull_kn:.1f} kN ({p.bottom_lip.value}).",
            f"Operating Hoist Pull: F_hoist={f_hoist_total_kn:.1f} kN (Gate weight={w_gate_kn:.1f} kN, Roll friction={f_wheel_roll_kn:.1f} kN, Seals={f_seal_friction_kn:.1f} kN).",
        ]

        return RollerGateDesignReport(
            parameters=p,
            total_hydrostatic_thrust_kn=f_hydro_kn,
            design_thrust_kn=f_thrust_design_kn,
            single_wheel_reaction_kn=r_wheel_kn,
            hertzian_contact_stress_mpa=sigma_hertz_mpa,
            allowable_hertz_stress_mpa=allowable_hertz_mpa,
            hertz_contact_ok=hertz_ok,
            axle_double_shear_stress_mpa=tau_axle_mpa,
            axle_shear_ok=axle_ok,
            num_horizontal_girders=num_girders,
            girder_tributary_load_kn_per_m=q_girder_kn_m,
            girder_bending_moment_knm=m_girder_knm,
            girder_bending_stress_mpa=sigma_girder_mpa,
            girder_stress_ok=girder_ok,
            hydrodynamic_downpull_kn=f_downpull_kn,
            total_wheel_rolling_resistance_kn=f_wheel_roll_kn,
            side_seal_friction_kn=f_seal_friction_kn,
            operating_hoist_capacity_kn=f_hoist_total_kn,
            is_overall_ok=is_overall_ok,
            status_summary=status_summary,
            design_notes=notes,
        )

    @staticmethod
    def _scene(p: RollerGateParameters) -> List[Dict[str, Any]]:
        elements: List[Dict[str, Any]] = []
        elem_id = 870000

        w_half = p.sluice_clear_span_m / 2.0

        # 1. Planar Vertical Skin Plate
        elem_id += 1
        elements.append({
            "id": elem_id,
            "name": "PLANAR_VERTICAL_SKIN_PLATE",
            "type": "ROLLER_GATE_SKIN_PLATE",
            "part": "PLANAR_VERTICAL_SKIN_PLATE",
            "macro": "S87",
            "profile": f"PL{p.skin_plate_thk_mm:.0f}*{p.sluice_clear_span_m * 1000:.0f}*{p.gate_leaf_height_m * 1000:.0f}",
            "material": p.steel_grade,
            "class": "1",  # Dark Blue
            "pos_x": 0.0,
            "pos_y": 0.0,
            "pos_z": round(p.gate_leaf_height_m / 2.0, 2),
            "width_m": p.sluice_clear_span_m,
            "height_m": p.gate_leaf_height_m,
        })

        # 2. Main Horizontal Wide-Flange Backing Girders (4 Girders)
        for g_idx, z_rel in enumerate([0.15, 0.40, 0.65, 0.90], 1):
            elem_id += 1
            elements.append({
                "id": elem_id,
                "name": f"MAIN_HORIZONTAL_WIDE_FLANGE_GIRDER_{g_idx}",
                "type": "ROLLER_GATE_GIRDER",
                "part": f"MAIN_HORIZONTAL_WIDE_FLANGE_GIRDER_{g_idx}",
                "macro": "S87",
                "profile": "HEB_600",
                "material": p.steel_grade,
                "class": "6",  # Orange
                "pos_x": 0.35,
                "pos_y": 0.0,
                "pos_z": round(p.gate_leaf_height_m * z_rel, 2),
                "length_m": p.sluice_clear_span_m,
            })

        # 3. Vertical End Diaphragm Girders (Left & Right)
        for side, y_pos in [("LEFT", -w_half), ("RIGHT", w_half)]:
            elem_id += 1
            elements.append({
                "id": elem_id,
                "name": f"END_VERTICAL_DIAPHRAGM_{side}",
                "type": "ROLLER_GATE_DIAPHRAGM",
                "part": f"END_VERTICAL_DIAPHRAGM_{side}",
                "macro": "S87",
                "profile": "PL25*500*6500",
                "material": p.steel_grade,
                "class": "11",  # Dark Grey
                "pos_x": 0.30,
                "pos_y": y_pos,
                "pos_z": round(p.gate_leaf_height_m / 2.0, 2),
            })

            # 4. Wheel Carriage Assemblies (Wheels stacked vertically along side girder)
            z_step = p.gate_leaf_height_m / (p.num_wheels_per_side + 1)
            for w_idx in range(p.num_wheels_per_side):
                elem_id += 1
                elements.append({
                    "id": elem_id,
                    "name": f"WHEEL_CARRIAGE_ASSEMBLY_{side}_WHEEL_{w_idx+1}",
                    "type": "ROLLER_GATE_WHEEL",
                    "part": f"WHEEL_CARRIAGE_ASSEMBLY_{side}_WHEEL_{w_idx+1}",
                    "macro": "S87",
                    "profile": f"WHEEL_DIA{p.wheel_tread_dia_mm:.0f}_RIM{p.wheel_rim_width_mm:.0f}",
                    "material": p.wheel_steel_grade,
                    "class": "4",  # Yellow / Precision Wheel
                    "pos_x": 0.60,
                    "pos_y": y_pos + (0.15 if side == "RIGHT" else -0.15),
                    "pos_z": round((w_idx + 1) * z_step, 2),
                    "tread_dia_mm": p.wheel_tread_dia_mm,
                    "axle_dia_mm": p.wheel_axle_dia_mm,
                })

        # 5. Bottom Aerated Knife-Edge Deflector Lip
        elem_id += 1
        elements.append({
            "id": elem_id,
            "name": "BOTTOM_AERATED_KNIFE_EDGE_LIP",
            "type": "ROLLER_GATE_BOTTOM_LIP",
            "part": "BOTTOM_AERATED_KNIFE_EDGE_LIP",
            "macro": "S87",
            "profile": "LIP_PL30*45_DEG_KNIFE",
            "material": "AISI 316L / HARDOX",
            "class": "7",  # Magenta
            "pos_x": -0.10,
            "pos_y": 0.0,
            "pos_z": 0.0,
            "length_m": p.sluice_clear_span_m,
        })

        # 6. Top Hoisting Lifting Beam
        elem_id += 1
        elements.append({
            "id": elem_id,
            "name": "TOP_HOISTING_CROSS_BEAM",
            "type": "ROLLER_GATE_HOIST_BEAM",
            "part": "TOP_HOISTING_CROSS_BEAM",
            "macro": "S87",
            "profile": "HEB_300",
            "material": p.steel_grade,
            "class": "2",  # Red
            "pos_x": 0.20,
            "pos_y": 0.0,
            "pos_z": round(p.gate_leaf_height_m, 2),
            "length_m": p.sluice_clear_span_m,
        })

        return elements
