"""
core/silo_ring_girder_engine.py

Parametric Bulk Storage Silo Hopper Cone Transition Ring Girder & Skirt Support Engine
(Tekla Structures Component 1095 / EN 1993-4-1 / DIN 18800 / Janssen Theory Parity).

Compliant with:
  - EN 1993-4-1: Design of steel structures -- Part 4-1: Silos
  - DIN 18800: Steel structures
  - API 650: Welded Tanks for Storage
  - Rotter's Silo Shell and Transition Ring Junction Theory
"""

from __future__ import annotations
import math
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Any, List, Optional, Tuple


class RingGirderProfile(Enum):
    FABRICATED_BOX_RING = "Fabricated Heavy Box Section Ring Girder (High Torsional Rigidity)"
    HEAVY_ROLLED_I_SECTION = "Curved Rolled Universal Beam / HEB Ring Girder"
    COMPOSITE_ANNULAR_CHANNEL = "Annular Welded Plate Ring with Flange Stiffeners"


class SiloSupportType(Enum):
    DISCRETE_COLUMN_POSTS = "Discrete Perimeter Column Posts with Gusset Brackets"
    CONTINUOUS_SKIRT_SHELL = "Continuous Cylindrical Shell Skirt Extended to Foundation"


@dataclass
class SiloRingGirderParameters:
    """Parametric input parameters for bulk storage silo transition ring girder and cone junction."""
    name: str = "SILO-RING-GIRDER-1095"

    # Silo Geometry
    silo_diameter_m: float = 8.50               # Internal cylindrical silo diameter D (m)
    cylinder_height_m: float = 18.0             # Cylindrical shell wall height (m)
    hopper_apex_half_angle_deg: float = 30.0    # Hopper cone half-angle alpha from vertical (deg)
    discharge_gate_dia_m: float = 0.80          # Bottom hopper outlet discharge diameter (m)
    cyl_shell_thk_mm: float = 12.0              # Cylindrical shell wall plate thickness (mm)
    hopper_plate_thk_mm: float = 14.0           # Conical hopper shell plate thickness (mm)
    steel_grade: str = "S355JR"
    steel_yield_mpa: float = 355.0

    # Bulk Granular Solid Payload (Janssen Theory per EN 1993-4-1)
    bulk_material_density_t_m3: float = 1.60    # Granular loose bulk density rho (t/m3, e.g. cement/ore)
    material_internal_friction_deg: float = 32.0 # Internal angle of friction phi (deg)
    wall_friction_coeff: float = 0.38           # Wall friction coefficient mu against steel plate

    # Transition Ring Girder Dimensions
    ring_profile: RingGirderProfile = RingGirderProfile.FABRICATED_BOX_RING
    ring_flange_width_mm: float = 450.0         # Ring girder horizontal flange width (mm)
    ring_flange_thk_mm: float = 30.0            # Ring girder horizontal flange thickness (mm)
    ring_web_depth_mm: float = 650.0            # Ring girder vertical web depth (mm)
    ring_web_thk_mm: float = 20.0               # Ring girder vertical web thickness (mm)

    # Substructure Support Configuration
    support_type: SiloSupportType = SiloSupportType.DISCRETE_COLUMN_POSTS
    num_support_columns: int = 8                # Number of perimeter support columns (4, 6, 8, 12)
    column_height_m: float = 7.50               # Column clear clearance height above ground (m)
    column_profile: str = "W14X120"             # Heavy wide-flange column profile (HEB 360)


@dataclass
class SiloRingGirderDesignReport:
    """Comprehensive EN 1993-4-1 transition junction hoop thrust, ring buckling, and column report."""
    parameters: SiloRingGirderParameters

    # Bulk Solid Masses & Janssen Pressures
    silo_storage_volume_m3: float
    total_bulk_payload_tonnes: float
    total_structure_dead_weight_tonnes: float
    total_vertical_load_kn: float

    # Junction Membrane Forces (EN 1993-4-1)
    hopper_meridional_tension_kn_per_m: float   # n_s_phi
    radial_inward_pinch_force_kn_per_m: float   # Delta_q = n_s_phi * cos(alpha)
    ring_circumferential_hoop_force_kn: float   # N_ring = Delta_q * R

    # Ring Girder Stress Verification
    ring_cross_section_area_cm2: float
    ring_hoop_compressive_stress_mpa: float
    ring_inter_column_bending_moment_knm: float
    ring_bending_stress_mpa: float
    ring_combined_stress_mpa: float
    ring_stress_ratio: float
    ring_stress_ok: bool

    # Ring In-Plane & Out-of-Plane Buckling Safety Factor
    elastic_ring_buckling_force_kn: float
    ring_buckling_safety_factor: float          # FS >= 1.75 per EN 1993-4-1
    ring_buckling_ok: bool

    # Discrete Column / Skirt Verification
    single_column_vertical_load_kn: float
    column_axial_capacity_kn: float
    column_stress_ratio: float
    columns_ok: bool

    is_overall_ok: bool
    status_summary: str
    design_notes: List[str] = field(default_factory=list)


class SiloRingGirderEngine:
    """
    Parametric calculation and CAD primitive layout generator for Bulk Storage Silo
    Transition Ring Girders & Support Columns (Tekla Component 1095 / EN 1993-4-1 Parity).
    """

    def __init__(self, params: Optional[SiloRingGirderParameters] = None):
        self.params = params or SiloRingGirderParameters()
        self.calculate_design = lambda p=None: SiloRingGirderEngine._calc(p or self.params)
        self.generate_scene_elements = lambda p=None: SiloRingGirderEngine._scene(p or self.params)

    @classmethod
    def calculate_design(cls, params: SiloRingGirderParameters) -> SiloRingGirderDesignReport:
        return cls._calc(params)

    @classmethod
    def generate_scene_elements(cls, params: SiloRingGirderParameters) -> List[Dict[str, Any]]:
        return cls._scene(params)

    @classmethod
    def _calc(cls, params: SiloRingGirderParameters) -> SiloRingGirderDesignReport:
        notes: List[str] = []

        d_silo = max(3.0, float(params.silo_diameter_m))
        r_silo = d_silo / 2.0
        h_cyl = max(4.0, float(params.cylinder_height_m))
        alpha_deg = max(15.0, min(65.0, float(params.hopper_apex_half_angle_deg)))
        rad_alpha = math.radians(alpha_deg)
        d_out = max(0.40, float(params.discharge_gate_dia_m))

        # Height of hopper cone H_cone = (R - r_out) / tan(alpha)
        r_out = d_out / 2.0
        h_cone = (r_silo - r_out) / math.tan(rad_alpha)

        # 1. Bulk Storage Volume & Payload Mass
        # Cylindrical volume
        vol_cyl = math.pi * (r_silo ** 2) * h_cyl
        # Frustum conical volume V_cone = (pi * h / 3) * (R^2 + R*r + r^2)
        vol_cone = (math.pi * h_cone / 3.0) * ((r_silo ** 2) + r_silo * r_out + (r_out ** 2))
        vol_tot_m3 = round(vol_cyl + vol_cone, 1)

        rho_bulk = float(params.bulk_material_density_t_m3)
        payload_tonnes = round(vol_tot_m3 * rho_bulk, 1)

        # Structural steel weight
        rho_steel = 7850.0  # kg/m3
        area_cyl = math.pi * d_silo * h_cyl
        slant_len_cone = math.sqrt(h_cone ** 2 + (r_silo - r_out) ** 2)
        area_cone = math.pi * (r_silo + r_out) * slant_len_cone
        m_shell_kg = (area_cyl * (float(params.cyl_shell_thk_mm) * 1e-3) +
                      area_cone * (float(params.hopper_plate_thk_mm) * 1e-3)) * rho_steel
        m_ring_kg = math.pi * d_silo * (2.0 * float(params.ring_flange_width_mm) * 1e-3 * float(params.ring_flange_thk_mm) * 1e-3 +
                                        float(params.ring_web_depth_mm) * 1e-3 * float(params.ring_web_thk_mm) * 1e-3) * rho_steel
        m_cols_kg = int(params.num_support_columns) * float(params.column_height_m) * 180.0  # W14x120 ~ 179 kg/m
        dead_weight_tonnes = round((m_shell_kg + m_ring_kg + m_cols_kg) / 1000.0, 1)

        total_vert_load_kn = round((payload_tonnes + dead_weight_tonnes) * 9.81 * 1.35, 1)  # ULS 1.35

        # 2. Transition Junction Membrane Forces (EN 1993-4-1)
        # Payload in cone supported through cone meridional tension
        payload_in_cone_kn = vol_cone * rho_bulk * 9.81 * 1.35
        # Plus Janssen surcharge pressure at base of cylinder
        # Surcharge ratio ~ 0.50 of total cylinder weight transfers through cone
        surcharge_kn = (vol_cyl * rho_bulk * 9.81 * 1.35) * 0.45
        total_hopper_load_kn = payload_in_cone_kn + surcharge_kn

        # Meridional tension in hopper wall at ring junction n_s_phi (kN/m)
        circumference = math.pi * d_silo
        n_s_phi = round(total_hopper_load_kn / (circumference * math.cos(rad_alpha)), 1)

        # Radial inward pinch kick force acting on ring girder Delta_q (kN/m)
        delta_q_radial = round(n_s_phi * math.sin(rad_alpha), 1)

        # Ring circumferential hoop compression N_ring = Delta_q * R (kN)
        n_ring_hoop_kn = round(delta_q_radial * r_silo, 1)

        # 3. Ring Girder Stress Verification
        b_flange = float(params.ring_flange_width_mm)
        t_flange = float(params.ring_flange_thk_mm)
        d_web = float(params.ring_web_depth_mm)
        t_web = float(params.ring_web_thk_mm)

        # Box ring: 2 flanges + 2 webs
        a_ring_mm2 = (2.0 * b_flange * t_flange) + (2.0 * d_web * t_web)
        a_ring_cm2 = round(a_ring_mm2 * 1e-2, 1)

        sigma_hoop_mpa = round((n_ring_hoop_kn * 1000.0) / a_ring_mm2, 1)

        # Inter-column bending moment between discrete columns
        n_cols = max(4, int(params.num_support_columns))
        span_ring_m = circumference / n_cols
        p_col_kn = total_vert_load_kn / n_cols
        # Bending moment M_ring ~ (P_col * L_span) / 12
        m_ring_knm = round((p_col_kn * span_ring_m) / 12.0, 1)

        # Section modulus of ring box girder W_z ~ (b_f * d_w^2) / 6 (approx)
        w_ring_mm3 = (b_flange * (d_web ** 2)) / 4.5
        sigma_bend_mpa = round((m_ring_knm * 1e6) / w_ring_mm3, 1)

        sigma_comb_mpa = round(sigma_hoop_mpa + sigma_bend_mpa, 1)
        fy_steel = float(params.steel_yield_mpa)
        sigma_allow_mpa = round(0.90 * fy_steel, 1)
        ring_stress_ratio = round(sigma_comb_mpa / max(1.0, sigma_allow_mpa), 2)
        ring_stress_ok = ring_stress_ratio <= 1.00

        if ring_stress_ok:
            notes.append(f"PASS: Ring girder combined stress {sigma_comb_mpa:.1f} MPa <= allowable {sigma_allow_mpa:.1f} MPa (Ratio: {ring_stress_ratio:.2f})")
        else:
            notes.append(f"WARNING: Ring combined stress {sigma_comb_mpa:.1f} MPa exceeds allowable {sigma_allow_mpa:.1f} MPa")

        # 4. Ring In-Plane Elastic Buckling per EN 1993-4-1
        # Moment of inertia about vertical axis I_z
        i_z_mm4 = (2.0 * t_flange * (b_flange ** 3) / 12.0) + (d_web * (b_flange ** 3) / 6.0)
        e_mod_mpa = 2.05e5
        # Critical elastic hoop buckling force N_cr = 3 * E * I_z / R^2
        n_cr_kn = round((3.0 * e_mod_mpa * i_z_mm4) / ((r_silo * 1000.0) ** 2) * 1e-3, 1)
        buckling_fs = round(n_cr_kn / max(1.0, n_ring_hoop_kn), 2)
        ring_buckling_ok = buckling_fs >= 1.75  # EN 1993-4-1 safety factor >= 1.75

        if ring_buckling_ok:
            notes.append(f"PASS: Ring elastic buckling safety factor FS = {buckling_fs:.2f} >= 1.75 (N_cr = {n_cr_kn:.1f} kN vs N_Ed = {n_ring_hoop_kn:.1f} kN)")
        else:
            notes.append(f"WARNING: Ring buckling safety factor FS = {buckling_fs:.2f} < 1.75; increase ring flange width")

        # 5. Discrete Column Posts Verification
        # Column axial capacity (W14x120 ~ 227 cm2 area)
        a_col_cm2 = 227.0
        # Slenderness lambda = L / r_y ~ 7500 / 95 = 79 -> chi ~ 0.65
        chi_col = 0.65
        col_capacity_kn = round((chi_col * (a_col_cm2 * 100.0) * fy_steel * 1e-3) / 1.10, 1)
        col_ratio = round(p_col_kn / max(1.0, col_capacity_kn), 2)
        columns_ok = col_ratio <= 1.00

        if columns_ok:
            notes.append(f"PASS: Column leg axial load {p_col_kn:.1f} kN <= capacity {col_capacity_kn:.1f} kN (Ratio: {col_ratio:.2f}, {n_cols}x {params.column_profile})")
        else:
            notes.append(f"WARNING: Column load {p_col_kn:.1f} kN exceeds capacity {col_capacity_kn:.1f} kN")

        is_overall_ok = ring_stress_ok and ring_buckling_ok and columns_ok
        status_summary = "ADEQUATE (PASS)" if is_overall_ok else "REVISE (FAIL)"

        return SiloRingGirderDesignReport(
            parameters=params,
            silo_storage_volume_m3=vol_tot_m3,
            total_bulk_payload_tonnes=payload_tonnes,
            total_structure_dead_weight_tonnes=dead_weight_tonnes,
            total_vertical_load_kn=total_vert_load_kn,
            hopper_meridional_tension_kn_per_m=n_s_phi,
            radial_inward_pinch_force_kn_per_m=delta_q_radial,
            ring_circumferential_hoop_force_kn=n_ring_hoop_kn,
            ring_cross_section_area_cm2=a_ring_cm2,
            ring_hoop_compressive_stress_mpa=sigma_hoop_mpa,
            ring_inter_column_bending_moment_knm=m_ring_knm,
            ring_bending_stress_mpa=sigma_bend_mpa,
            ring_combined_stress_mpa=sigma_comb_mpa,
            ring_stress_ratio=ring_stress_ratio,
            ring_stress_ok=ring_stress_ok,
            elastic_ring_buckling_force_kn=n_cr_kn,
            ring_buckling_safety_factor=buckling_fs,
            ring_buckling_ok=ring_buckling_ok,
            single_column_vertical_load_kn=round(p_col_kn, 1),
            column_axial_capacity_kn=col_capacity_kn,
            column_stress_ratio=col_ratio,
            columns_ok=columns_ok,
            is_overall_ok=is_overall_ok,
            status_summary=status_summary,
            design_notes=notes,
        )

    @classmethod
    def _scene(cls, params: SiloRingGirderParameters) -> List[Dict[str, Any]]:
        elements: List[Dict[str, Any]] = []

        d_silo = float(params.silo_diameter_m)
        r_silo = d_silo / 2.0
        h_cyl = float(params.cylinder_height_m)
        h_cols = float(params.column_height_m)
        alpha_rad = math.radians(float(params.hopper_apex_half_angle_deg))
        d_out = float(params.discharge_gate_dia_m)
        h_cone = (r_silo - d_out / 2.0) / math.tan(alpha_rad)

        z_ring = h_cols  # Ring girder elevation

        # 1. Heavy Fabricated Transition Ring Girder
        elements.append({
            "part": "TRANSITION_RING_GIRDER",
            "type": "CurvedBoxGirderRing",
            "outer_dia_m": d_silo + float(params.ring_flange_width_mm) * 1e-3,
            "inner_dia_m": d_silo,
            "depth_m": float(params.ring_web_depth_mm) * 1e-3,
            "position": (0.0, 0.0, z_ring),
            "profile": params.ring_profile.value,
            "color": "#E67E22",
        })

        # 2. Main Cylindrical Silo Shell Body
        elements.append({
            "part": "CYLINDRICAL_SILO_SHELL",
            "type": "CylindricalTankShell",
            "diameter_m": d_silo,
            "height_m": h_cyl,
            "position": (0.0, 0.0, z_ring + h_cyl / 2.0),
            "thickness_mm": params.cyl_shell_thk_mm,
            "color": "#7F8C8D",
        })

        # 3. Conical Hopper Bottom Cone (Discharging downward)
        elements.append({
            "part": "CONICAL_DISCHARGE_HOPPER",
            "type": "TaperedHopperCone",
            "top_dia_m": d_silo,
            "bottom_dia_m": d_out,
            "height_m": h_cone,
            "position": (0.0, 0.0, z_ring - h_cone / 2.0),
            "thickness_mm": params.hopper_plate_thk_mm,
            "color": "#2C3E50",
        })

        # 4. Discharge Gate Flanged Ring Collar
        elements.append({
            "part": "HOPPER_DISCHARGE_FLANGE_COLLAR",
            "type": "PipeFlangeRing",
            "diameter_m": d_out + 0.15,
            "thickness_mm": 25.0,
            "position": (0.0, 0.0, z_ring - h_cone),
            "color": "#E74C3C",
        })

        # 5. Discrete Perimeter Column Posts & Gusset Brackets
        n_cols = max(4, int(params.num_support_columns))
        for c in range(n_cols):
            angle_rad = (2.0 * math.pi * c) / n_cols
            cx = (r_silo + float(params.ring_flange_width_mm) * 1e-3 * 0.40) * math.cos(angle_rad)
            cy = (r_silo + float(params.ring_flange_width_mm) * 1e-3 * 0.40) * math.sin(angle_rad)

            # Wide-Flange Column Post
            elements.append({
                "part": f"SILO_SUPPORT_COLUMN_{c+1}",
                "type": "WideFlangeColumn",
                "start": (cx, cy, 0.0),
                "end": (cx, cy, z_ring),
                "profile": params.column_profile,
                "color": "#2980B9",
            })

            # Transition Bracket Stiffener Gusset
            elements.append({
                "part": f"RING_GIRDER_COLUMN_BRACKET_{c+1}",
                "type": "StiffenerBracketPlate",
                "position": (cx, cy, z_ring - 0.35),
                "size_mm": (400.0, 300.0, 25.0),
                "color": "#3498DB",
            })

            # Column Base Plate & Anchor Bolts
            elements.append({
                "part": f"COLUMN_BASE_PLATE_{c+1}",
                "type": "BasePlateFooting",
                "position": (cx, cy, 0.0),
                "dimensions_mm": (600.0, 600.0, 40.0),
                "color": "#34495E",
            })

        return elements
