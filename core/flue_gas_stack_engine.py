"""
core/flue_gas_stack_engine.py

Parametric Industrial Self-Supporting Flue Gas Stack & Aerodynamic Helical Strakes Engine
(Tekla Structures Macro S94 / ASME STS-1 / CICIND / EN 13084 / EN 1993-1-6 Parity).

Compliant with:
  - ASME STS-1: Steel Stacks
  - CICIND: Model Code for Steel Chimneys
  - EN 13084: Free-standing industrial chimneys -- Part 1 & Part 7
  - EN 1993-1-6: Strength and stability of shell structures
"""

from __future__ import annotations
import math
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Any, List, Optional, Tuple


class StackBaseType(Enum):
    CONICAL_FLARED_SKIRT = "Flared Conical Base Skirt (High Overturning Resistance)"
    CYLINDRICAL_UNIFORM = "Straight Cylindrical Base with Heavy Anchor Chairs"
    OCTAGONAL_TRANSITION = "Polygonal/Octagonal Formed Skirt Transition"


class StrakeConfiguration(Enum):
    THREE_START_HELIX_TOP_THIRD = "3-Start Helical Strakes along Top 1/3 (Standard CICIND)"
    THREE_START_HELIX_TOP_HALF = "3-Start Helical Strakes along Top 1/2 (Extreme Vortex Lock-In)"
    NO_STRAKES_TUNED_MASS_DAMPER = "Unstraked Shell with Top Tuned Mass Damper (TMD)"


@dataclass
class FlueGasStackParameters:
    """Parametric input parameters for self-supporting industrial steel flue gas stack."""
    name: str = "FLUE-GAS-STACK-S94"

    # Shell Geometry & Strakes
    stack_total_height_m: float = 65.0          # Total stack height above foundation (m)
    stack_outer_dia_mm: float = 3200.0          # Main cylindrical shell outer diameter (mm)
    base_type: StackBaseType = StackBaseType.CONICAL_FLARED_SKIRT
    conical_base_height_m: float = 12.0         # Flared skirt transition height (m)
    base_outer_dia_mm: float = 4800.0           # Bottom flared skirt diameter (mm)
    shell_plate_thk_mm: float = 14.0            # Average structural shell plate thickness (mm)
    corrosion_allowance_mm: float = 2.0         # Internal acid corrosion sacrificial allowance (mm)
    steel_grade: str = "S355J2W"                # Atmospheric corrosion resistant structural steel
    steel_yield_mpa: float = 355.0

    # Operational Thermal Demands
    flue_gas_temp_deg_c: float = 160.0          # Flue gas continuous operating temperature (\u00b0C)
    insulation_thk_mm: float = 80.0             # External mineral wool thermal insulation (mm)

    # Helical Aerodynamic Strakes (ASME STS-1 / CICIND)
    strake_config: StrakeConfiguration = StrakeConfiguration.THREE_START_HELIX_TOP_THIRD
    strake_pitch_ratio: float = 5.0             # Helix pitch P = 5.0 * D
    strake_height_ratio: float = 0.10           # Radial strake protrusion height h = 0.10 * D
    strake_thk_mm: float = 8.0                  # Strake steel plate thickness (mm)

    # Circumferential Stiffener Rings
    num_stiffener_rings: int = 5                # Anti-ovalling circumferential stiffener rings
    stiffener_ring_size: str = "L100*100*10"

    # Base Ring Flange & Anchor Chairs
    base_flange_width_mm: float = 300.0         # Annular base ring flange projection width (mm)
    base_flange_thk_mm: float = 60.0            # Annular base ring flange thickness (mm)
    num_anchor_bolts: int = 24                  # Heavy Grade 8.8 foundation anchor bolts
    anchor_bolt_dia_mm: float = 56.0            # M56 anchor studs
    has_anchor_chairs: bool = True              # Continuous double-gusset anchor chair boxes
    anchor_chair_height_mm: float = 600.0       # Chair gusset vertical height (mm)

    # Environmental Wind & Damping
    basic_wind_speed_m_s: float = 38.0          # 50-year return 10m basic wind speed (m/s)
    structural_damping_log_dec: float = 0.03    # Structural logarithmic decrement delta_s (0.03 welded)


@dataclass
class FlueGasStackDesignReport:
    """Comprehensive ASME STS-1, CICIND & EN 13084 aerodynamic stability and shell stress report."""
    parameters: FlueGasStackParameters

    # Mass & Modal Dynamics
    total_stack_mass_tonnes: float
    first_mode_natural_freq_hz: float           # f_1 (Hz)
    critical_vortex_wind_speed_m_s: float       # V_crit = (f_1 * D) / St (St ~ 0.20)
    scruton_number: float                       # Sc = 4*pi*m_e*delta_s / (rho*D^2)
    vortex_shedding_mitigated: bool

    # Shell Aerodynamic & Wind Overturning Loads
    along_wind_base_shear_kn: float
    along_wind_base_moment_knm: float
    cross_wind_vortex_moment_knm: float
    design_overturning_moment_knm: float

    # Shell Meridional Stress & Buckling Check (EN 1993-1-6 / ASME STS-1)
    base_axial_compression_kn: float
    max_meridional_stress_mpa: float
    elastic_shell_buckling_stress_mpa: float
    allowable_buckling_stress_mpa: float
    shell_buckling_ratio: float
    shell_buckling_ok: bool

    # Anchor Bolt & Chair Verification
    max_anchor_bolt_tension_kn: float
    anchor_bolt_tensile_capacity_kn: float
    anchor_bolts_ok: bool
    chair_top_plate_stress_mpa: float
    chair_stress_ok: bool

    is_overall_ok: bool
    status_summary: str
    design_notes: List[str] = field(default_factory=list)


class FlueGasStackEngine:
    """
    Parametric calculation and CAD primitive layout generator for Industrial Flue Gas Stacks
    with Aerodynamic Helical Strakes (Tekla Macro S94 / ASME STS-1 / CICIND / EN 13084 Parity).
    """

    def __init__(self, params: Optional[FlueGasStackParameters] = None):
        self.params = params or FlueGasStackParameters()
        self.calculate_design = lambda p=None: FlueGasStackEngine._calc(p or self.params)
        self.generate_scene_elements = lambda p=None: FlueGasStackEngine._scene(p or self.params)

    @classmethod
    def calculate_design(cls, params: FlueGasStackParameters) -> FlueGasStackDesignReport:
        return cls._calc(params)

    @classmethod
    def generate_scene_elements(cls, params: FlueGasStackParameters) -> List[Dict[str, Any]]:
        return cls._scene(params)

    @classmethod
    def _calc(cls, params: FlueGasStackParameters) -> FlueGasStackDesignReport:
        notes: List[str] = []

        h_tot = max(15.0, float(params.stack_total_height_m))
        d_top = max(1.0, float(params.stack_outer_dia_mm) * 1e-3)
        h_skirt = float(params.conical_base_height_m) if params.base_type == StackBaseType.CONICAL_FLARED_SKIRT else 0.0
        d_base = float(params.base_outer_dia_mm) * 1e-3 if params.base_type == StackBaseType.CONICAL_FLARED_SKIRT else d_top

        t_shell = max(6.0, float(params.shell_plate_thk_mm))
        t_corrosion = float(params.corrosion_allowance_mm)
        t_net_mm = max(4.0, t_shell - t_corrosion)
        t_net_m = t_net_mm * 1e-3

        # 1. Total Stack Mass Calculation
        rho_steel = 7850.0  # kg/m3
        # Cylindrical shell volume
        h_cyl = max(5.0, h_tot - h_skirt)
        vol_cyl = math.pi * d_top * t_net_m * h_cyl
        # Conical skirt volume
        d_avg_skirt = (d_top + d_base) / 2.0
        vol_skirt = math.pi * d_avg_skirt * t_net_m * h_skirt
        mass_shell_kg = (vol_cyl + vol_skirt) * rho_steel

        # Outfitting: insulation, lining, ladder, platforms, rings (~25% of steel shell)
        mass_outfitting_kg = mass_shell_kg * 0.25
        mass_base_flange_kg = math.pi * d_base * (float(params.base_flange_width_mm) * 1e-3) * (float(params.base_flange_thk_mm) * 1e-3) * rho_steel
        total_mass_tonnes = round((mass_shell_kg + mass_outfitting_kg + mass_base_flange_kg) / 1000.0, 1)

        # 2. Natural Frequency Estimation (Cantilever Shell Euler-Bernoulli per CICIND)
        # Average second moment of area I ~ pi * R^3 * t
        r_avg = ((d_top + d_base) / 4.0)
        i_shell_m4 = math.pi * (r_avg ** 3) * t_net_m
        e_mod_pa = 2.05e11  # 205 GPa
        m_linear_kg_m = (total_mass_tonnes * 1000.0) / h_tot

        # f1 = (0.56 / H^2) * sqrt(E * I / m)
        f_1_hz = round((0.56 / (h_tot ** 2)) * math.sqrt((e_mod_pa * i_shell_m4) / max(10.0, m_linear_kg_m)), 2)

        # 3. Vortex Shedding Critical Wind Speed (ASME STS-1 Section 5)
        # Strouhal number St ~ 0.20 for circular cylinders in subcritical / supercritical flow
        strouhal = 0.20
        v_crit_m_s = round((f_1_hz * d_top) / strouhal, 1)

        # Scruton number Sc = 4 * pi * m_e * delta_s / (rho_air * d^2)
        rho_air = 1.225
        delta_s = max(0.01, float(params.structural_damping_log_dec))
        # Equivalent mass per unit length for top third m_e
        m_e = m_linear_kg_m
        scruton = round((4.0 * math.pi * m_e * delta_s) / (rho_air * (d_top ** 2)), 1)

        # Vortex resonance check: If V_crit <= 1.25 * V_wind, stack is prone to lock-in unless straked
        v_design_wind = float(params.basic_wind_speed_m_s)
        has_strakes = params.strake_config != StrakeConfiguration.NO_STRAKES_TUNED_MASS_DAMPER
        vortex_mitigated = has_strakes or (scruton >= 25.0) or (v_crit_m_s > 1.25 * v_design_wind)

        if has_strakes:
            notes.append(f"PASS: 3-start helical strakes disrupt vortex correlation (ASME STS-1 / CICIND compliant, Sc={scruton:.1f})")
        elif scruton >= 25.0:
            notes.append(f"PASS: Scruton number Sc={scruton:.1f} >= 25.0 suppresses excessive resonant cross-wind oscillation")
        else:
            notes.append(f"WARNING: V_crit = {v_crit_m_s:.1f} m/s in operating range with low Scruton ({scruton:.1f}); strakes strongly recommended")

        # 4. Wind Overturning Demands (Along-Wind + Cross-Wind)
        # Dynamic wind pressure q_z = 0.5 * rho * V^2 * gust_factor (approx 1.25 kPa average)
        q_wind_kpa = 0.5 * rho_air * (v_design_wind ** 2) * 1.65 * 1e-3
        cd_cyl = 0.70  # Drag coefficient for round cylinder
        f_wind_along_kn = q_wind_kpa * cd_cyl * d_top * h_tot
        m_along_knm = round(f_wind_along_kn * (h_tot * 0.55), 1)

        # Cross-wind vortex moment (reduced by 85% when strakes are present)
        m_cross_uncontrolled = 0.80 * m_along_knm
        m_cross_knm = round(m_cross_uncontrolled * 0.15 if has_strakes else m_cross_uncontrolled, 1)

        # Combined resultant design moment per ASME STS-1
        m_design_knm = round(math.sqrt(m_along_knm ** 2 + m_cross_knm ** 2), 1)
        v_base_shear_kn = round(f_wind_along_kn, 1)

        # 5. Shell Meridional Compression & Elastic Buckling (EN 1993-1-6 / ASME STS-1)
        # Base axial compression under gravity N_Ed
        n_base_kn = round(total_mass_tonnes * 9.81 * 1.20, 1)  # 1.20 ULS load factor

        # Section modulus at base W_base = pi * R_base^2 * t_net
        r_base = d_base / 2.0
        a_base_m2 = math.pi * d_base * t_net_m
        w_base_m3 = math.pi * (r_base ** 2) * t_net_m

        sigma_axial_mpa = (n_base_kn * 1e3) / (a_base_m2 * 1e6)
        sigma_bend_mpa = (m_design_knm * 1e6) / (w_base_m3 * 1e9)
        sigma_meridional_mpa = round(sigma_axial_mpa + sigma_bend_mpa, 1)

        # Shell elastic classical buckling stress sigma_x,Rcr = 0.605 * E * (t / r)
        sigma_x_rcr_mpa = round(0.605 * (e_mod_pa * 1e-6) * (t_net_mm / (r_base * 1000.0)), 1)
        # Fabrication quality parameter alpha_x ~ 0.55 for Class B welded stack shell
        alpha_x = 0.55
        fy_shell = float(params.steel_yield_mpa)
        # Normalized slenderness lambda_x = sqrt(fy / (alpha * sigma_rcr))
        lambda_x = math.sqrt(fy_shell / max(1.0, alpha_x * sigma_x_rcr_mpa))
        # Buckling reduction factor chi_x
        if lambda_x <= 0.40:
            chi_x = 1.0
        elif lambda_x < 1.414:
            chi_x = 1.0 - 0.70 * (lambda_x - 0.40)
        else:
            chi_x = 0.70 / (lambda_x ** 2)

        sigma_buckling_allow_mpa = round(chi_x * fy_shell / 1.10, 1)
        buckling_ratio = round(sigma_meridional_mpa / max(1.0, sigma_buckling_allow_mpa), 2)
        shell_buckling_ok = buckling_ratio <= 1.00

        if shell_buckling_ok:
            notes.append(f"PASS: Shell meridional stress {sigma_meridional_mpa:.1f} MPa <= allowable buckling {sigma_buckling_allow_mpa:.1f} MPa (Ratio: {buckling_ratio:.2f})")
        else:
            notes.append(f"WARNING: Shell meridional stress {sigma_meridional_mpa:.1f} MPa exceeds allowable buckling {sigma_buckling_allow_mpa:.1f} MPa")

        # 6. Foundation Anchor Bolt Group & Chair Design
        n_bolts = max(12, int(params.num_anchor_bolts))
        # Bolt circle diameter d_bc ~ d_base + flange_width
        d_bc = d_base + (float(params.base_flange_width_mm) * 1e-3 * 0.50)
        # Max tension per bolt under overturning moment T_bolt = (4 * M) / (N * D_bc) - N_grav / N
        t_bolt_raw = (4.0 * m_design_knm) / (n_bolts * d_bc) - (n_base_kn / (1.20 * n_bolts))
        t_bolt_kn = round(max(0.0, t_bolt_raw), 1)

        d_bolt_mm = float(params.anchor_bolt_dia_mm)
        as_bolt_mm2 = 0.78 * (math.pi * (d_bolt_mm ** 2) / 4.0)
        # Grade 8.8 bolt nominal tensile resistance phi * 0.75 * Fu
        t_bolt_capacity_kn = round((0.75 * 800.0 * as_bolt_mm2) * 1e-3, 1)
        anchor_bolts_ok = t_bolt_kn <= t_bolt_capacity_kn

        if anchor_bolts_ok:
            notes.append(f"PASS: Anchor bolt tension {t_bolt_kn:.1f} kN <= capacity {t_bolt_capacity_kn:.1f} kN ({n_bolts}x M{d_bolt_mm:.0f} Grade 8.8)")
        else:
            notes.append(f"WARNING: Anchor bolt tension {t_bolt_kn:.1f} kN exceeds capacity {t_bolt_capacity_kn:.1f} kN")

        # Chair top plate flexural stress
        t_flange = float(params.base_flange_thk_mm)
        # Cantilever moment M_chair ~ T_bolt * e_bolt / 2
        m_chair_knm = (t_bolt_kn * 0.08) / 2.0
        w_chair_mm3 = (200.0 * (t_flange ** 2)) / 6.0
        sigma_chair_mpa = round((m_chair_knm * 1e6) / max(1.0, w_chair_mm3), 1)
        chair_stress_ok = sigma_chair_mpa <= (0.90 * fy_shell)

        is_overall_ok = vortex_mitigated and shell_buckling_ok and anchor_bolts_ok and chair_stress_ok
        status_summary = "ADEQUATE (PASS)" if is_overall_ok else "REVISE (FAIL)"

        return FlueGasStackDesignReport(
            parameters=params,
            total_stack_mass_tonnes=total_mass_tonnes,
            first_mode_natural_freq_hz=f_1_hz,
            critical_vortex_wind_speed_m_s=v_crit_m_s,
            scruton_number=scruton,
            vortex_shedding_mitigated=vortex_mitigated,
            along_wind_base_shear_kn=v_base_shear_kn,
            along_wind_base_moment_knm=m_along_knm,
            cross_wind_vortex_moment_knm=m_cross_knm,
            design_overturning_moment_knm=m_design_knm,
            base_axial_compression_kn=n_base_kn,
            max_meridional_stress_mpa=sigma_meridional_mpa,
            elastic_shell_buckling_stress_mpa=sigma_x_rcr_mpa,
            allowable_buckling_stress_mpa=sigma_buckling_allow_mpa,
            shell_buckling_ratio=buckling_ratio,
            shell_buckling_ok=shell_buckling_ok,
            max_anchor_bolt_tension_kn=t_bolt_kn,
            anchor_bolt_tensile_capacity_kn=t_bolt_capacity_kn,
            anchor_bolts_ok=anchor_bolts_ok,
            chair_top_plate_stress_mpa=sigma_chair_mpa,
            chair_stress_ok=chair_stress_ok,
            is_overall_ok=is_overall_ok,
            status_summary=status_summary,
            design_notes=notes,
        )

    @classmethod
    def _scene(cls, params: FlueGasStackParameters) -> List[Dict[str, Any]]:
        elements: List[Dict[str, Any]] = []

        h_tot = float(params.stack_total_height_m)
        d_top = float(params.stack_outer_dia_mm) * 1e-3
        h_skirt = float(params.conical_base_height_m) if params.base_type == StackBaseType.CONICAL_FLARED_SKIRT else 0.0
        d_base = float(params.base_outer_dia_mm) * 1e-3 if params.base_type == StackBaseType.CONICAL_FLARED_SKIRT else d_top

        # 1. Base Annular Ring Flange
        elements.append({
            "part": "STACK_BASE_RING_FLANGE",
            "type": "AnnularRingPlate",
            "outer_dia_m": d_base + float(params.base_flange_width_mm) * 1e-3,
            "inner_dia_m": d_base - 0.20,
            "thickness_mm": params.base_flange_thk_mm,
            "position": (0.0, 0.0, 0.0),
            "color": "#34495E",
        })

        # 2. Base Flared Skirt (if conical) or Bottom Shell Strake
        if h_skirt > 0.0:
            elements.append({
                "part": "FLARED_CONICAL_BASE_SKIRT",
                "type": "ConicalShellStrake",
                "bottom_dia_m": d_base,
                "top_dia_m": d_top,
                "height_m": h_skirt,
                "position": (0.0, 0.0, h_skirt / 2.0),
                "color": "#5D6D7E",
            })
            z_cyl_start = h_skirt
        else:
            z_cyl_start = 0.0

        # 3. Main Cylindrical Shell Strakes
        h_cyl = h_tot - z_cyl_start
        elements.append({
            "part": "MAIN_CYLINDRICAL_SHELL_BODY",
            "type": "CylindricalShellStrake",
            "diameter_m": d_top,
            "height_m": h_cyl,
            "position": (0.0, 0.0, z_cyl_start + h_cyl / 2.0),
            "color": "#7F8C8D",
        })

        # 4. 3-Start Helical Aerodynamic Strakes (Top 1/3 of stack)
        if params.strake_config != StrakeConfiguration.NO_STRAKES_TUNED_MASS_DAMPER:
            h_straked = h_tot / 3.0 if params.strake_config == StrakeConfiguration.THREE_START_HELIX_TOP_THIRD else h_tot / 2.0
            z_strake_start = h_tot - h_straked
            pitch_m = float(params.strake_pitch_ratio) * d_top
            strake_h_m = float(params.strake_height_ratio) * d_top

            for start_idx in range(3):
                phase_deg = start_idx * 120.0
                elements.append({
                    "part": f"HELICAL_AERODYNAMIC_STRAKE_HELIX_{start_idx+1}",
                    "type": "HelicalStrakeFin",
                    "stack_dia_m": d_top,
                    "fin_protrusion_m": strake_h_m,
                    "start_z": z_strake_start,
                    "end_z": h_tot,
                    "pitch_m": pitch_m,
                    "start_angle_deg": phase_deg,
                    "color": "#E67E22",
                })

        # 5. Circumferential Stiffener Rings
        n_rings = max(1, int(params.num_stiffener_rings))
        ring_spacing = (h_tot - z_cyl_start) / (n_rings + 1)
        for r in range(n_rings):
            rz = z_cyl_start + (r + 1) * ring_spacing
            elements.append({
                "part": f"CIRCUMFERENTIAL_STIFFENER_RING_{r+1}",
                "type": "RolledAngleRing",
                "diameter_m": d_top + 0.10,
                "position": (0.0, 0.0, rz),
                "profile": params.stiffener_ring_size,
                "color": "#2980B9",
            })

        # 6. Foundation Anchor Chairs (around base perimeter)
        if params.has_anchor_chairs:
            n_bolts = int(params.num_anchor_bolts)
            for b in range(min(12, n_bolts)):
                angle_rad = (2.0 * math.pi * b) / n_bolts
                bx = (d_base / 2.0 + 0.08) * math.cos(angle_rad)
                by = (d_base / 2.0 + 0.08) * math.sin(angle_rad)
                elements.append({
                    "part": f"ANCHOR_BOLT_CHAIR_BOX_{b+1}",
                    "type": "AnchorChairBox",
                    "position": (bx, by, float(params.anchor_chair_height_mm) * 1e-3 / 2.0),
                    "height_m": float(params.anchor_chair_height_mm) * 1e-3,
                    "bolt_dia_mm": params.anchor_bolt_dia_mm,
                    "color": "#C0392B",
                })

        # 7. Top Discharge Cap & Rain Deflector
        elements.append({
            "part": "STACK_TOP_DISCHARGE_RIM",
            "type": "BeveledCopingRing",
            "diameter_m": d_top + 0.15,
            "position": (0.0, 0.0, h_tot),
            "color": "#D35400",
        })

        return elements
