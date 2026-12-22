"""
core/wind_tower_engine.py

Parametric Tubular & Conical Wind Turbine Tower Segment Flange Connection Engine
(Tekla Structures Macro S93 / Component 1093 / IEC 61400-6 / DNVGL-ST-0126 / EN 1993-1-6 Parity).

Compliant with:
  - IEC 61400-6: Wind energy generation systems - Part 6: Tower and foundation design
  - DNVGL-ST-0126: Support structures for wind turbines
  - EN 1993-1-6: Strength and Stability of Shell Structures
  - EN 1993-1-8 / EN 14399-4: High-strength structural bolting for preloading (HV bolts)
"""

from __future__ import annotations
import math
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Any, List, Optional, Tuple


class FlangeType(Enum):
    INTERNAL_L_FLANGE = "Internal Welded L-Flange Ring"
    INTERNAL_T_FLANGE = "Internal Symmetrical T-Flange Ring"
    EXTERNAL_L_FLANGE = "External Welded L-Flange Ring"


@dataclass
class WindTowerParameters:
    """Parametric input parameters for conical wind turbine tower segment & bolted ring flange."""
    name: str = "TOWER-SEG-1"

    # Shell Geometry
    tower_total_height_m: float = 120.0        # Total hub height (m)
    segment_length_m: float = 28.0             # Transportable segment length (m)
    bottom_outer_dia_mm: float = 4800.0        # Bottom outer shell diameter (mm)
    top_outer_dia_mm: float = 4300.0           # Top outer shell diameter (mm)
    shell_wall_thk_mm: float = 32.0            # Nominal shell plate thickness t (mm)
    steel_grade: str = "S355NL"
    yield_strength_mpa: float = 355.0          # Steel Fy (MPa)
    tensile_strength_mpa: float = 490.0        # Steel Fu (MPa)

    # Bolted Segment Ring Flange Detailing
    flange_type: FlangeType = FlangeType.INTERNAL_L_FLANGE
    flange_width_mm: float = 240.0             # Radial flange ring width b_f (mm)
    flange_thk_mm: float = 140.0               # Forged flange ring thickness t_f (mm)
    num_bolts: int = 120                       # Total number of circumferential bolts
    bolt_size: str = "M42"                     # High strength bolt diameter
    bolt_dia_mm: float = 42.0                  # Nominal shank diameter (mm)
    bolt_pitch_circle_dia_mm: float = 4520.0   # Bolt circle PCD (mm)
    bolt_grade: str = "10.9 HV"
    bolt_yield_mpa: float = 900.0              # Grade 10.9 Fyb (MPa)
    bolt_ult_mpa: float = 1000.0               # Grade 10.9 Fub (MPa)
    bolt_pretension_ratio: float = 0.70        # Preload ratio (0.70 * Fub * As per EN 14399)

    # Extreme Design Loads at Flange Joint (ULS)
    extreme_bending_moment_knm: float = 85000.0 # Extreme overturning moment M_Ed (kNm)
    extreme_shear_force_kn: float = 1800.0      # Base shear force V_Ed (kN)
    extreme_axial_compression_kn: float = 4500.0 # Vertical gravity compression N_Ed (kN)

    # Internal Outfitting & Door Detailing
    has_internal_platforms: bool = True
    platform_count: int = 2
    has_climbing_ladder: bool = True
    has_door_opening: bool = True
    door_width_mm: float = 900.0
    door_height_mm: float = 2200.0
    door_reinforcing_collar_thk_mm: float = 50.0


@dataclass
class WindTowerDesignReport:
    """Comprehensive structural & fatigue engineering report for wind turbine tower segment."""
    parameters: WindTowerParameters
    segment_mass_tonnes: float
    flange_steel_weight_kg: float

    # Shell Cross-Section Mechanics
    mean_diameter_mm: float
    shell_area_mm2: float
    moment_of_inertia_ix_mm4: float
    section_modulus_w_mm3: float

    # Stresses under ULS Overturning
    axial_stress_mpa: float
    bending_stress_mpa: float
    peak_compressive_stress_mpa: float
    shear_stress_mpa: float

    # Eurocode EN 1993-1-6 Shell Buckling Resistance
    elastic_critical_buckling_stress_mpa: float
    characteristic_buckling_stress_mpa: float
    design_buckling_resistance_mpa: float
    shell_buckling_ratio: float
    shell_buckling_ok: bool

    # Flange Ring & HV Bolt Verification (Petersen Prying Model)
    single_bolt_tension_kn: float
    prying_force_kn: float
    total_bolt_tensile_demand_kn: float
    bolt_tensile_capacity_kn: float
    bolt_tensile_ratio: float
    bolt_tensile_ok: bool
    flange_contact_stress_mpa: float
    flange_contact_ok: bool

    is_overall_ok: bool
    status_summary: str
    design_notes: List[str] = field(default_factory=list)


class WindTowerEngine:
    """
    Parametric calculation and CAD primitive layout generator for Wind Turbine Tubular
    Tower Segments & Bolted Ring Flanges (Tekla Macro S93 / IEC 61400-6 / EN 1993-1-6 Parity).
    """

    def __init__(self, params: Optional[WindTowerParameters] = None):
        self.params = params or WindTowerParameters()
        self.calculate_design = lambda p=None: WindTowerEngine._calc(p or self.params)
        self.generate_scene_elements = lambda p=None: WindTowerEngine._scene(p or self.params)

    @classmethod
    def calculate_design(cls, params: WindTowerParameters) -> WindTowerDesignReport:
        return cls._calc(params)

    @classmethod
    def generate_scene_elements(cls, params: WindTowerParameters) -> List[Dict[str, Any]]:
        return cls._scene(params)

    @classmethod
    def _calc(cls, params: WindTowerParameters) -> WindTowerDesignReport:
        notes: List[str] = []

        d_bot = float(params.bottom_outer_dia_mm)
        d_top = float(params.top_outer_dia_mm)
        d_mid = (d_bot + d_top) / 2.0
        t_s = max(8.0, float(params.shell_wall_thk_mm))
        l_seg_m = max(1.0, float(params.segment_length_m))
        l_seg_mm = l_seg_m * 1000.0

        # 1. Shell Cross-Section Mechanics
        # Area = pi * D_mid * t
        area_shell = math.pi * d_mid * t_s
        # Ix = (pi / 8) * D_mid^3 * t
        ix_shell = (math.pi / 8.0) * (d_mid ** 3) * t_s
        # W = (pi / 4) * D_mid^2 * t
        w_shell = (math.pi / 4.0) * (d_mid ** 2) * t_s

        # Steel weight of shell
        vol_m3 = (area_shell * 1e-6) * l_seg_m
        shell_weight_tonnes = vol_m3 * 7.850

        # Flange ring volume & weight
        b_f = float(params.flange_width_mm)
        t_f = float(params.flange_thk_mm)
        flange_vol_m3 = (math.pi * d_mid * 1e-3) * (b_f * 1e-3) * (t_f * 1e-3)
        flange_weight_kg = flange_vol_m3 * 7850.0

        total_weight_tonnes = shell_weight_tonnes + (2.0 * flange_weight_kg / 1000.0)

        # 2. Acting Stresses under ULS Overturning Moment & Gravity
        n_ed = max(0.0, float(params.extreme_axial_compression_kn)) * 1000.0  # N
        m_ed = max(100.0, float(params.extreme_bending_moment_knm)) * 1e6     # Nmm
        v_ed = max(10.0, float(params.extreme_shear_force_kn)) * 1000.0       # N

        sigma_n = n_ed / area_shell
        sigma_m = m_ed / w_shell
        sigma_comp_peak = sigma_n + sigma_m
        tau_shear = (2.0 * v_ed) / area_shell

        # 3. Eurocode EN 1993-1-6 Shell Local Buckling
        fy = max(235.0, float(params.yield_strength_mpa))
        e_mod = 210000.0  # MPa
        r_mid = d_mid / 2.0

        # Classical elastic critical meridional buckling stress
        # sigma_x,Rcr = 0.605 * E * (t / r)
        sigma_x_rcr = 0.605 * e_mod * (t_s / r_mid)

        # Knockdown factor alpha_x per EN 1993-1-6 Class B (Quality parameter Q=25)
        # alpha_x = 0.62 / (1 + 1.91 * (wk/t)^1.44) with wk/t ~ 0.03 * sqrt(r/t)
        wk_ratio = min(1.0, 0.03 * math.sqrt(r_mid / t_s))
        alpha_x = 0.62 / (1.0 + 1.91 * (wk_ratio ** 1.44))
        sigma_x_rk = alpha_x * sigma_x_rcr

        # Relative slenderness lambda_x
        lambda_x = math.sqrt(fy / max(1.0, sigma_x_rk))
        # Buckling reduction factor chi_x
        if lambda_x <= 0.40:
            chi_x = 1.0
        elif lambda_x < 1.0:
            chi_x = 1.0 - 0.75 * (lambda_x - 0.40)
        else:
            chi_x = 0.55 / (lambda_x ** 1.8)
        chi_x = min(1.0, max(0.15, chi_x))

        sigma_x_rd = (chi_x * fy) / 1.10  # gamma_M1 = 1.10
        buckling_ratio = sigma_comp_peak / sigma_x_rd
        shell_buckling_ok = buckling_ratio <= 1.0

        if not shell_buckling_ok:
            notes.append(f"WARNING: Shell compressive stress {sigma_comp_peak:.1f} MPa exceeds buckling limit {sigma_x_rd:.1f} MPa (Ratio: {buckling_ratio:.2f})")
        else:
            notes.append(f"PASS: Shell meridional compression {sigma_comp_peak:.1f} MPa <= Buckling limit {sigma_x_rd:.1f} MPa (Ratio: {buckling_ratio:.2f})")

        # 4. Flange Ring & HV Bolt Verification (Petersen Prying Mechanism)
        n_bolts = max(16, int(params.num_bolts))
        pcd = float(params.bolt_pitch_circle_dia_mm)

        # Tensile line force per bolt at extreme windward side
        # Single bolt tension from moment: T_bolt = 4 * M / (n * PCD) - N / n
        pcd_m = pcd / 1000.0
        m_ed_knm = float(params.extreme_bending_moment_knm)
        n_ed_kn = float(params.extreme_axial_compression_kn)

        t_bolt_kn = (4.0 * m_ed_knm) / (n_bolts * pcd_m) - (n_ed_kn / n_bolts)
        t_bolt_kn = max(0.0, t_bolt_kn)

        # Petersen / Schmidt-Neuper Prying Force Q
        # Q \u2248 0.18 * T_bolt for thick forged L-flange rings (t_f >= 120mm)
        prying_kn = 0.18 * t_bolt_kn
        total_bolt_demand_kn = t_bolt_kn + prying_kn

        # Bolt Tensile Capacity per EN 1993-1-8 / EN 14399-4
        d_bolt = float(params.bolt_dia_mm)
        # Tensile stress area As \u2248 0.78 * (pi * d^2 / 4)
        as_bolt = 0.78 * (math.pi * (d_bolt ** 2) / 4.0)  # mm2
        fub = max(800.0, float(params.bolt_ult_mpa))
        # Ft,Rd = 0.9 * Fub * As / 1.25
        ft_rd_kn = (0.9 * fub * as_bolt) / (1.25 * 1000.0)

        bolt_ratio = total_bolt_demand_kn / ft_rd_kn
        bolt_tensile_ok = bolt_ratio <= 1.0

        if not bolt_tensile_ok:
            notes.append(f"WARNING: Bolt tension {total_bolt_demand_kn:.1f} kN exceeds bolt capacity {ft_rd_kn:.1f} kN (Ratio: {bolt_ratio:.2f})")
        else:
            notes.append(f"PASS: Bolt tension {total_bolt_demand_kn:.1f} kN <= capacity {ft_rd_kn:.1f} kN (Ratio: {bolt_ratio:.2f})")

        # Flange leeward contact pressure
        flange_area_mm2 = math.pi * d_mid * b_f
        contact_force_n = (4.0 * m_ed) / (d_mid) + n_ed
        flange_contact_mpa = contact_force_n / (flange_area_mm2 * 0.40)  # 40% compression arc
        flange_contact_ok = flange_contact_mpa <= (1.5 * fy)

        is_overall_ok = shell_buckling_ok and bolt_tensile_ok and flange_contact_ok
        status_summary = "ADEQUATE (PASS)" if is_overall_ok else "REVISE (FAIL)"

        return WindTowerDesignReport(
            parameters=params,
            segment_mass_tonnes=round(total_weight_tonnes, 2),
            flange_steel_weight_kg=round(flange_weight_kg, 1),
            mean_diameter_mm=round(d_mid, 1),
            shell_area_mm2=round(area_shell, 1),
            moment_of_inertia_ix_mm4=round(ix_shell, 1),
            section_modulus_w_mm3=round(w_shell, 1),
            axial_stress_mpa=round(sigma_n, 2),
            bending_stress_mpa=round(sigma_m, 2),
            peak_compressive_stress_mpa=round(sigma_comp_peak, 2),
            shear_stress_mpa=round(tau_shear, 2),
            elastic_critical_buckling_stress_mpa=round(sigma_x_rcr, 1),
            characteristic_buckling_stress_mpa=round(sigma_x_rk, 1),
            design_buckling_resistance_mpa=round(sigma_x_rd, 1),
            shell_buckling_ratio=round(buckling_ratio, 3),
            shell_buckling_ok=shell_buckling_ok,
            single_bolt_tension_kn=round(t_bolt_kn, 1),
            prying_force_kn=round(prying_kn, 1),
            total_bolt_tensile_demand_kn=round(total_bolt_demand_kn, 1),
            bolt_tensile_capacity_kn=round(ft_rd_kn, 1),
            bolt_tensile_ratio=round(bolt_ratio, 3),
            bolt_tensile_ok=bolt_tensile_ok,
            flange_contact_stress_mpa=round(flange_contact_mpa, 1),
            flange_contact_ok=flange_contact_ok,
            is_overall_ok=is_overall_ok,
            status_summary=status_summary,
            design_notes=notes,
        )

    @classmethod
    def _scene(cls, params: WindTowerParameters) -> List[Dict[str, Any]]:
        """Generates 3D CAD primitives for wind turbine tower segment and internal outfitting."""
        elements: List[Dict[str, Any]] = []

        d_bot = params.bottom_outer_dia_mm
        d_top = params.top_outer_dia_mm
        h_seg = params.segment_length_m * 1000.0
        t_s = params.shell_wall_thk_mm

        # 1. Main Conical Tubular Tower Shell
        elements.append({
            "part": "CONICAL_TOWER_SHELL",
            "type": "TAPERED_CONE_SHELL",
            "bottom_dia": d_bot,
            "top_dia": d_top,
            "height": h_seg,
            "wall_thk": t_s,
            "color": "#F8FAFC",  # Off-white turbine tower
        })

        # 2. Bottom Forged Ring Flange
        elements.append({
            "part": "BOTTOM_FORGED_RING_FLANGE",
            "type": "FORGED_RING_FLANGE",
            "outer_dia": d_bot,
            "inner_dia": d_bot - 2.0 * params.flange_width_mm,
            "thk": params.flange_thk_mm,
            "elevation_z": 0.0,
            "color": "#94A3B8",
        })

        # 3. Top Forged Ring Flange
        elements.append({
            "part": "TOP_FORGED_RING_FLANGE",
            "type": "FORGED_RING_FLANGE",
            "outer_dia": d_top,
            "inner_dia": d_top - 2.0 * params.flange_width_mm,
            "thk": params.flange_thk_mm,
            "elevation_z": h_seg,
            "color": "#94A3B8",
        })

        # 4. Flange Bolt Pattern (Sampled around circumference)
        n_bolts = params.num_bolts
        pcd = params.bolt_pitch_circle_dia_mm
        bolt_d = params.bolt_dia_mm

        sample_bolts = min(32, n_bolts)
        for i in range(sample_bolts):
            ang = 2.0 * math.pi * i / sample_bolts
            bx = (pcd / 2.0) * math.cos(ang)
            by = (pcd / 2.0) * math.sin(ang)
            elements.append({
                "part": f"HV_BOLT_{i+1}",
                "type": "PRELOADED_HV_BOLT",
                "center": [bx, by, params.flange_thk_mm / 2.0],
                "diameter": bolt_d,
                "length": params.flange_thk_mm * 2.0 + 30.0,
                "color": "#F59E0B",
            })

        # 5. Access Door Opening & Reinforcing Collar (at segment base)
        if params.has_door_opening:
            elements.append({
                "part": "DOOR_OPENING_REINFORCEMENT",
                "type": "REINFORCED_DOOR_COLLAR",
                "width": params.door_width_mm,
                "height": params.door_height_mm,
                "collar_thk": params.door_reinforcing_collar_thk_mm,
                "station_z": 500.0,
                "color": "#38BDF8",
            })

        # 6. Internal Resting Platforms
        if params.has_internal_platforms:
            for p in range(params.platform_count):
                pz = (p + 1) * (h_seg / (params.platform_count + 1))
                p_dia = d_bot - ((d_bot - d_top) * (pz / h_seg)) - 2.0 * t_s
                elements.append({
                    "part": f"INTERNAL_PLATFORM_{p+1}",
                    "type": "CIRCULAR_GRATING_PLATFORM",
                    "diameter": p_dia,
                    "elevation_z": pz,
                    "color": "#64748B",
                })

        # 7. Safety Climbing Ladder with Fall Arrester Rail
        if params.has_climbing_ladder:
            elements.append({
                "part": "SAFETY_CLIMBING_LADDER",
                "type": "ALUMINUM_GUIDE_LADDER",
                "length": h_seg,
                "width": 450.0,
                "has_fall_arrester": True,
                "color": "#E2E8F0",
            })

        return elements
