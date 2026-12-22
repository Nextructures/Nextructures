"""
core/blast_cladding_engine.py

Parametric Blast-Resistant & Explosion-Proof Industrial Wall & Roof Cladding System Engine
(Tekla Structures Macro S84 / ASCE 59-11 / PIP STC01015 / API RP 752 Parity).

Compliant with:
  - ASCE 59-11: Blast Protection of Buildings
  - PIP STC01015: Structural Design Criteria for Blast Resistant Buildings
  - API RP 752: Management of Hazards Associated with Locations of Process Plant Buildings
  - USACE UFC 3-340-02: Structures to Resist the Effects of Accidental Explosions
"""

from __future__ import annotations
import math
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Any, List, Optional, Tuple


class BlastPanelType(Enum):
    CORRUGATED_STEEL_SHEET = "Heavy Corrugated Steel Blast Sheeting (16-18 Ga)"
    COMPOSITE_SANDWICH_PANEL = "Insulated Blast-Resistant Metal Sandwich Panel"
    PRECAST_BLAST_SLAB = "Precast Reinforced Concrete Blast Panel"


class BlastProtectionLevel(Enum):
    LOW_DAMAGE = "Low Response / Superficial Damage (Reusable, mu <= 2.0, theta <= 1.2\u00b0)"
    MEDIUM_DAMAGE = "Medium Response / Moderate Damage (Repairable, mu <= 3.0, theta <= 2.0\u00b0)"
    HIGH_DAMAGE = "High Response / Heavy Damage (Collapse Prevention, mu <= 10.0, theta <= 4.0\u00b0)"


@dataclass
class BlastCladdingParameters:
    """Parametric input parameters for blast-resistant cladding and rebound support girts."""
    name: str = "BLAST-WALL-S84"

    # Wall & Structural Bay Dimensions
    bay_width_m: float = 5.0                   # Structural column bay width (span of girt beams, m)
    wall_height_m: float = 8.0                 # Total wall height (m)
    girt_spacing_m: float = 1.40               # Vertical spacing between horizontal girts (m)

    # Cladding Panel Specification
    panel_type: BlastPanelType = BlastPanelType.CORRUGATED_STEEL_SHEET
    sheet_thk_mm: float = 1.50                 # Heavy sheet thickness (16 gauge = ~1.5mm)
    corrugation_depth_mm: float = 75.0         # Rib profile depth (mm)
    panel_yield_strength_mpa: float = 345.0    # Base steel yield strength Fy (MPa)
    dynamic_increase_factor_dif: float = 1.21  # Dynamic Increase Factor DIF (1.21 for A36/Gr50 steel)
    strength_increase_factor_sif: float = 1.10 # Strength Increase Factor SIF (1.10 expected yield)

    # Blast Threat & Dynamic Pressure Parameters (ASCE 59-11)
    peak_reflected_pressure_kpa: float = 35.0  # Peak reflected overpressure P_r (kPa) ~5 psi
    positive_phase_duration_ms: float = 20.0   # Positive phase duration t_d (ms)
    rebound_pressure_factor: float = 0.50      # Rebound suction factor (typically 0.30 - 0.50 of peak)

    # Horizontal Girt Beam Properties (e.g. W8x28 or heavy cold-formed box)
    girt_profile: str = "W8X28"
    girt_yield_strength_mpa: float = 345.0     # Girt steel yield Fy (MPa)
    girt_section_modulus_cm3: float = 400.0    # Plastic section modulus Zx (cm3)
    girt_inertia_cm4: float = 4100.0           # Moment of inertia Ix (cm4)

    # Allowable Response Criteria (ASCE 59-11 Level of Protection)
    protection_level: BlastProtectionLevel = BlastProtectionLevel.MEDIUM_DAMAGE
    allowable_ductility_ratio: float = 3.0     # Maximum allowable ductility ratio mu_all
    allowable_support_rotation_deg: float = 2.0 # Maximum allowable support rotation theta_all (deg)

    # Rebound Hardware & Connection
    has_rebound_slotted_clips: bool = True     # Slotted energy-absorbing clips for inward/rebound cycles
    rebound_bolt_dia_mm: float = 20.0          # M20 bolt diameter (mm)
    num_bolts_per_connection: int = 4          # Bolts per girt-to-column connection clip


@dataclass
class BlastCladdingDesignReport:
    """Comprehensive ASCE 59-11 SDOF blast response and connection capacity report."""
    parameters: BlastCladdingParameters

    # Blast Impulse & Dynamic Action
    reflected_impulse_kpa_ms: float            # i_r = 0.5 * P_r * t_d
    dynamic_design_yield_stress_mpa: float     # F_dy = Fy * DIF * SIF
    dynamic_regime_classification: str         # Impulsive, Dynamic, or Quasi-Static

    # SDOF Cladding Response
    cladding_natural_period_ms: float
    cladding_elastic_limit_deflection_mm: float
    cladding_max_dynamic_deflection_mm: float
    cladding_actual_ductility_ratio: float
    cladding_support_rotation_deg: float
    cladding_ductility_ok: bool
    cladding_rotation_ok: bool

    # Girt Beam Structural Response
    girt_tributary_load_kn_per_m: float
    girt_dynamic_moment_capacity_knm: float
    girt_actual_midspan_deflection_mm: float
    girt_ductility_ratio: float
    girt_support_rotation_deg: float
    girt_response_ok: bool

    # Rebound Connection Check
    rebound_tension_demand_kn: float
    connection_shear_capacity_kn: float
    connection_rebound_ok: bool

    is_overall_ok: bool
    status_summary: str
    design_notes: List[str] = field(default_factory=list)


class BlastCladdingEngine:
    """
    Parametric calculation and CAD primitive layout generator for Blast-Resistant Wall &
    Roof Cladding Systems (Tekla Macro S84 / ASCE 59-11 / PIP STC01015 Parity).
    """

    def __init__(self, params: Optional[BlastCladdingParameters] = None):
        self.params = params or BlastCladdingParameters()
        self.calculate_design = lambda p=None: BlastCladdingEngine._calc(p or self.params)
        self.generate_scene_elements = lambda p=None: BlastCladdingEngine._scene(p or self.params)

    @classmethod
    def calculate_design(cls, params: BlastCladdingParameters) -> BlastCladdingDesignReport:
        return cls._calc(params)

    @classmethod
    def generate_scene_elements(cls, params: BlastCladdingParameters) -> List[Dict[str, Any]]:
        return cls._scene(params)

    @classmethod
    def _calc(cls, params: BlastCladdingParameters) -> BlastCladdingDesignReport:
        notes: List[str] = []

        # 1. Blast Pressure & Impulse
        pr = max(1.0, float(params.peak_reflected_pressure_kpa))  # kPa = kN/m2
        td = max(1.0, float(params.positive_phase_duration_ms))   # ms
        ir = 0.5 * pr * td  # kPa-ms

        # Dynamic Yield Stress F_dy = Fy * DIF * SIF
        fy_panel = max(200.0, float(params.panel_yield_strength_mpa))
        dif = max(1.0, float(params.dynamic_increase_factor_dif))
        sif = max(1.0, float(params.strength_increase_factor_sif))
        f_dy_panel = fy_panel * dif * sif

        # 2. Cladding Panel SDOF Dynamic Response
        # Cladding spans vertically between girts
        l_span_m = max(0.5, float(params.girt_spacing_m))
        l_span_mm = l_span_m * 1000.0
        t_s = float(params.sheet_thk_mm)
        d_rib = float(params.corrugation_depth_mm)

        # Standard 75mm (3-in) rib, 1.5mm (16 ga) corrugated steel blast sheeting:
        # Z_clad ~ 35,000 mm3/m (35 cm3/m) and I_clad ~ 1.35e6 mm4/m
        rib_factor = (d_rib / 75.0) * (t_s / 1.5)
        z_clad_per_m = 35000.0 * rib_factor  # mm3/m
        m_p_clad = (z_clad_per_m * f_dy_panel) * 1e-6  # kNm/m

        # Ultimate plastic resistance R_u per m2: R_u = 8 * M_p / L^2
        r_u_clad = (8.0 * m_p_clad) / (l_span_m ** 2)  # kN/m2

        # Effective mass per m2 (sheet + ribs + fasteners ~ 18 kg/m2)
        m_eff_kg = 18.0
        i_clad_mm4_per_m = 1.35e6 * rib_factor  # mm4/m
        # Elastic stiffness k for 1m strip:
        # w = R_u (kN/m2) = R_u (N/mm) on 1000mm strip
        w_strip = r_u_clad  # N/mm
        e_steel = 205000.0  # MPa = N/mm2
        x_e_mm = (5.0 * w_strip * (l_span_mm ** 4)) / (384.0 * e_steel * i_clad_mm4_per_m)
        x_e_mm = max(2.0, min(25.0, x_e_mm))

        # Equivalent stiffness k (N/m per m2): k = R_u (N/m2) / (x_e_mm * 1e-3 m)
        k_clad_nm = (r_u_clad * 1e3) / (x_e_mm * 1e-3)
        t_n_s = 2.0 * math.pi * math.sqrt(m_eff_kg / max(1000.0, k_clad_nm))
        t_n_ms = t_n_s * 1000.0

        # Classification
        ratio_td_tn = td / max(0.1, t_n_ms)
        if ratio_td_tn < 0.30:
            regime = "Impulsive Regime (td/Tn < 0.3)"
        elif ratio_td_tn <= 3.0:
            regime = "Dynamic SDOF Regime (0.3 <= td/Tn <= 3.0)"
        else:
            regime = "Quasi-Static Pressure Regime (td/Tn > 3.0)"

        # Max dynamic deflection x_max from Biggs SDOF work-energy response
        load_resistance_ratio = pr / max(1.0, r_u_clad)
        if load_resistance_ratio <= 1.0:
            mu_clad = max(1.0, 1.0 + 0.35 * (load_resistance_ratio ** 1.5))
        else:
            mu_clad = 1.0 + 0.65 * (load_resistance_ratio ** 1.6)
        mu_clad = round(min(10.0, max(1.0, mu_clad)), 2)

        x_max_clad_mm = x_e_mm * mu_clad
        # Support rotation theta = atan(x_max / (L / 2)) in degrees
        theta_clad_deg = round(math.degrees(math.atan(x_max_clad_mm / (l_span_mm / 2.0))), 2)

        mu_allow = float(params.allowable_ductility_ratio)
        theta_allow = float(params.allowable_support_rotation_deg)

        clad_ductility_ok = mu_clad <= mu_allow
        clad_rotation_ok = theta_clad_deg <= theta_allow

        if not (clad_ductility_ok and clad_rotation_ok):
            notes.append(f"WARNING: Cladding ductility mu={mu_clad:.2f} (limit {mu_allow:.2f}) or rotation theta={theta_clad_deg:.2f}\u00b0 (limit {theta_allow:.2f}\u00b0)")
        else:
            notes.append(f"PASS: Cladding response acceptable (mu={mu_clad:.2f} <= {mu_allow:.2f}, theta={theta_clad_deg:.2f}\u00b0 <= {theta_allow:.2f}\u00b0)")

        # 3. Horizontal Girt Beam Response
        # Girt spans bay width W_bay
        w_bay_m = max(2.0, float(params.bay_width_m))
        w_bay_mm = w_bay_m * 1000.0
        trib_width_m = l_span_m

        # Dynamic girt tributary load
        q_girt_kn_m = pr * trib_width_m  # kN/m
        fy_girt = float(params.girt_yield_strength_mpa)
        f_dy_girt = fy_girt * dif * sif

        # Girt dynamic moment capacity
        zx_girt = float(params.girt_section_modulus_cm3) * 1e3  # mm3
        m_p_girt = (zx_girt * f_dy_girt) * 1e-6  # kNm

        # Plastic resistance R_u of girt: R_u = 8 * M_p / L^2
        r_u_girt = (8.0 * m_p_girt) / (w_bay_m ** 2)  # kN/m
        girt_ratio = q_girt_kn_m / max(1.0, r_u_girt)

        # Girt deflection and ductility
        ix_girt = float(params.girt_inertia_cm4) * 1e4  # mm4
        w_girt_n_mm = r_u_girt  # N/mm
        delta_elastic_girt = (5.0 * w_girt_n_mm * (w_bay_mm ** 4)) / (384.0 * e_steel * ix_girt)
        delta_elastic_girt = max(4.0, min(35.0, delta_elastic_girt))

        if girt_ratio <= 1.0:
            mu_girt = max(1.0, 1.0 + 0.35 * girt_ratio)
        else:
            mu_girt = 1.0 + 0.60 * (girt_ratio ** 1.5)
        mu_girt = round(min(8.0, max(1.0, mu_girt)), 2)

        delta_max_girt = delta_elastic_girt * mu_girt
        theta_girt_deg = round(math.degrees(math.atan(delta_max_girt / (w_bay_mm / 2.0))), 2)

        girt_response_ok = (mu_girt <= mu_allow) and (theta_girt_deg <= theta_allow)
        if not girt_response_ok:
            notes.append(f"WARNING: Girt response mu={mu_girt:.2f}, theta={theta_girt_deg:.2f}\u00b0 exceeds allowable limits")
        else:
            notes.append(f"PASS: Girt beam dynamic response adequate (mu={mu_girt:.2f}, theta={theta_girt_deg:.2f}\u00b0)")

        # 4. Rebound Connection Check
        # Rebound suction pull-off force = rebound_factor * peak reaction
        rebound_factor = max(0.20, float(params.rebound_pressure_factor))
        reaction_peak_kn = 0.5 * q_girt_kn_m * w_bay_m
        rebound_tension_kn = reaction_peak_kn * rebound_factor

        # Bolt capacity in shear/tension (Grade 8.8)
        n_bolts = max(2, int(params.num_bolts_per_connection))
        d_bolt = max(12.0, float(params.rebound_bolt_dia_mm))
        as_bolt = 0.78 * (math.pi * (d_bolt ** 2) / 4.0)
        phi_shear_per_bolt = (0.75 * 0.62 * 800.0 * as_bolt) / 1000.0  # kN
        total_conn_cap_kn = n_bolts * phi_shear_per_bolt

        connection_rebound_ok = rebound_tension_kn <= total_conn_cap_kn
        if not connection_rebound_ok:
            notes.append(f"WARNING: Rebound tension {rebound_tension_kn:.1f} kN exceeds connection capacity {total_conn_cap_kn:.1f} kN")
        else:
            notes.append(f"PASS: Rebound connection capacity {total_conn_cap_kn:.1f} kN adequate for rebound pull {rebound_tension_kn:.1f} kN")

        is_overall_ok = clad_ductility_ok and clad_rotation_ok and girt_response_ok and connection_rebound_ok
        status_summary = "ADEQUATE (PASS)" if is_overall_ok else "REVISE (FAIL)"

        return BlastCladdingDesignReport(
            parameters=params,
            reflected_impulse_kpa_ms=round(ir, 1),
            dynamic_design_yield_stress_mpa=round(f_dy_panel, 1),
            dynamic_regime_classification=regime,
            cladding_natural_period_ms=round(t_n_ms, 2),
            cladding_elastic_limit_deflection_mm=round(x_e_mm, 1),
            cladding_max_dynamic_deflection_mm=round(x_max_clad_mm, 1),
            cladding_actual_ductility_ratio=mu_clad,
            cladding_support_rotation_deg=theta_clad_deg,
            cladding_ductility_ok=clad_ductility_ok,
            cladding_rotation_ok=clad_rotation_ok,
            girt_tributary_load_kn_per_m=round(q_girt_kn_m, 1),
            girt_dynamic_moment_capacity_knm=round(m_p_girt, 1),
            girt_actual_midspan_deflection_mm=round(delta_max_girt, 1),
            girt_ductility_ratio=mu_girt,
            girt_support_rotation_deg=theta_girt_deg,
            girt_response_ok=girt_response_ok,
            rebound_tension_demand_kn=round(rebound_tension_kn, 1),
            connection_shear_capacity_kn=round(total_conn_cap_kn, 1),
            connection_rebound_ok=connection_rebound_ok,
            is_overall_ok=is_overall_ok,
            status_summary=status_summary,
            design_notes=notes,
        )

    @classmethod
    def _scene(cls, params: BlastCladdingParameters) -> List[Dict[str, Any]]:
        """Generates 3D CAD primitives for blast-resistant cladding wall, girts, and clips."""
        elements: List[Dict[str, Any]] = []

        w_bay = params.bay_width_m * 1000.0
        h_wall = params.wall_height_m * 1000.0
        sp_girt = params.girt_spacing_m * 1000.0

        # 1. Structural Steel Boundary Columns (Left & Right)
        col_depth = 300.0
        elements.append({
            "part": "LEFT_BOUNDARY_COLUMN",
            "type": "STRUCTURAL_COLUMN",
            "center": [-w_bay / 2.0, 0.0, h_wall / 2.0],
            "dimensions": [col_depth, col_depth, h_wall],
            "color": "#334155",
        })
        elements.append({
            "part": "RIGHT_BOUNDARY_COLUMN",
            "type": "STRUCTURAL_COLUMN",
            "center": [w_bay / 2.0, 0.0, h_wall / 2.0],
            "dimensions": [col_depth, col_depth, h_wall],
            "color": "#334155",
        })

        # 2. Horizontal Heavy Blast Girts
        n_girts = max(2, int(h_wall / sp_girt))
        for g in range(n_girts + 1):
            gz = min(h_wall, g * sp_girt)
            elements.append({
                "part": f"BLAST_GIRT_BEAM_{g+1}",
                "type": "HORIZONTAL_GIRT",
                "center": [0.0, 0.0, gz],
                "span": w_bay,
                "profile": params.girt_profile,
                "color": "#0284C7",
            })

            # Rebound Slotted Clips at ends
            if params.has_rebound_slotted_clips:
                elements.append({
                    "part": f"REBOUND_CLIP_LEFT_{g+1}",
                    "type": "SLOTTED_REBOUND_CLIP",
                    "position": [-w_bay / 2.0 + 80.0, 0.0, gz],
                    "bolts": params.num_bolts_per_connection,
                    "bolt_dia": params.rebound_bolt_dia_mm,
                    "color": "#F59E0B",
                })
                elements.append({
                    "part": f"REBOUND_CLIP_RIGHT_{g+1}",
                    "type": "SLOTTED_REBOUND_CLIP",
                    "position": [w_bay / 2.0 - 80.0, 0.0, gz],
                    "bolts": params.num_bolts_per_connection,
                    "bolt_dia": params.rebound_bolt_dia_mm,
                    "color": "#F59E0B",
                })

        # 3. Corrugated Blast Sheeting Facade
        elements.append({
            "part": "CORRUGATED_BLAST_FACADE",
            "type": "BLAST_SHEETING_SURFACE",
            "width": w_bay,
            "height": h_wall,
            "rib_depth": params.corrugation_depth_mm,
            "sheet_thk": params.sheet_thk_mm,
            "panel_type": params.panel_type.value,
            "color": "#64748B",
        })

        return elements
