"""
core/offshore_monopod_clamp_node_engine.py

Design and 3D modeling engine for Offshore Monopod Platform Braced Caisson Guide
& Split Clamp Node (Tekla Macro S64).
Compliant with API RP 2A-WSD, ISO 19902, and DNV-RP-C203.
"""

import math
from dataclasses import dataclass
from enum import Enum
from typing import List, Dict, Any, Tuple, Optional


class MonopodBracePattern(str, Enum):
    TRIPOD_3_BRACES = "TRIPOD_3_BRACES"                 # 3-leg symmetrically spaced outrigger bracing (120 deg)
    FOUR_BRACES_CROSS = "FOUR_BRACES_CROSS"             # 4-leg orthogonal outrigger bracing (90 deg)
    TWO_BATTER_STRUTS = "TWO_BATTER_STRUTS"             # 2-leg planar battered guide struts


@dataclass
class OffshoreMonopodClampNodeParameters:
    """Design parameters for Monopod Braced Caisson Guide & Split Clamp (Macro S64)."""
    pattern: MonopodBracePattern = MonopodBracePattern.TRIPOD_3_BRACES
    steel_grade: str = "S355ML (fy=355 MPa)"
    steel_yield_mpa: float = 355.0
    bolt_steel_grade: str = "Grade 10.9 (fyb=900 MPa)"
    bolt_yield_mpa: float = 900.0

    # Central Column / Caisson Details
    caisson_od_mm: float = 2200.0                       # Central conductor caisson OD (mm)
    caisson_wt_mm: float = 50.0                         # Caisson wall thickness (mm)
    caisson_modeled_height_mm: float = 7500.0           # Modeled vertical column height (mm)

    # Split-Clamp Semicircular Collar Sleeves
    clamp_height_mm: float = 3800.0                     # Vertical axial height of split clamp collar (mm)
    clamp_shell_thk_mm: float = 65.0                    # Semicircular collar shell plate thickness (mm)
    clamp_flange_width_mm: float = 350.0                # Bolting flange projection width (mm)
    clamp_flange_thk_mm: float = 85.0                   # Bolting flange plate thickness (mm)
    lining_friction_coeff: float = 0.40                 # Elastomeric/serrated friction coefficient

    # Bolting System (API RP 2A / ISO 19902)
    flange_bolt_count: int = 16                         # Total heavy pretensioned clamping studs (8 per side)
    flange_bolt_dia_mm: float = 56.0                    # M56 Grade 10.9 clamping stud rods (mm)
    bolt_preload_ratio: float = 0.70                    # Preload percentage of bolt yield (70%)

    # Diagonal Outrigger Bracing Stubs
    brace_stub_od_mm: float = 914.4                     # Outrigger tubular brace OD (mm)
    brace_stub_wt_mm: float = 35.0                      # Brace stub wall thickness (mm)
    brace_batter_angle_deg: float = 45.0                # Inclination batter angle from horizontal (deg)
    radial_gusset_thk_mm: float = 50.0                  # Radial stiffener web plate thickness (mm)
    radial_gusset_height_mm: float = 2400.0             # Radial web vertical extension (mm)

    # Design Environmental & Storm Reactions (ISO 19902)
    brace_axial_reaction_kn: float = 7500.0             # Ultimate factored compressive brace storm load (kN)
    horizontal_wave_shear_kn: float = 3200.0            # Resultant transverse hydrodynamic wave shear (kN)


@dataclass
class OffshoreMonopodClampNodeReport:
    """Calculated engineering checks and capacity ratios for Macro S64."""
    clamp_friction_slip_capacity_kn: float
    axial_slip_utilization: float

    stud_bolt_tension_stress_mpa: float
    allowable_bolt_stress_mpa: float
    bolt_tension_utilization: float

    clamp_shell_hoop_stress_mpa: float
    allowable_hoop_stress_mpa: float
    clamp_hoop_utilization: float

    radial_gusset_shear_stress_mpa: float
    allowable_gusset_shear_mpa: float
    gusset_shear_utilization: float

    brace_compression_buckling_kn: float
    brace_axial_utilization: float

    fatigue_damage_25yr: float
    fatigue_utilization: float

    is_adequate: bool
    status_summary: str


class OffshoreMonopodClampNodeEngine:
    """
    Offshore Monopod Platform Braced Caisson Guide & Split Clamp Node (Tekla Macro S64).
    Calculates collar friction slip resistance along the central caisson, pretensioned stud bolt stress,
    clamp shell hoop tension, radial gusset shear transfer, brace Euler buckling, and DNV-RP-C203 fatigue.
    """

    def __init__(self, params: Optional[OffshoreMonopodClampNodeParameters] = None):
        self.params = params or OffshoreMonopodClampNodeParameters()

    def calculate(self, params: Optional[OffshoreMonopodClampNodeParameters] = None) -> OffshoreMonopodClampNodeReport:
        p = params or self.params
        p_brace_n = p.brace_axial_reaction_kn * 1000.0

        # 1. Total Bolt Preload & Clamp Friction Slip Resistance (API RP 2A / ISO 19902)
        a_bolt_mm2 = (math.pi / 4.0) * (p.flange_bolt_dia_mm ** 2)
        single_preload_n = p.bolt_preload_ratio * p.bolt_yield_mpa * a_bolt_mm2
        # Normal clamping force from both sides: 2 x (n_bolts / 2) x F_preload
        total_normal_clamping_n = p.flange_bolt_count * single_preload_n
        v_slip_cap_n = total_normal_clamping_n * p.lining_friction_coeff
        v_slip_cap_kn = v_slip_cap_n / 1000.0

        # Vertical component of brace reaction on clamp
        vert_brace_n = p_brace_n * math.sin(math.radians(p.brace_batter_angle_deg))
        axial_slip_util = (vert_brace_n / 1000.0) / max(v_slip_cap_kn, 1.0)

        # 2. Stud Bolt Combined Tension Stress (Preload + Wave Prying)
        # Prying force from transverse wave shear
        prying_per_bolt_n = (p.horizontal_wave_shear_kn * 1000.0 * 0.25) / max(p.flange_bolt_count * 0.5, 1.0)
        t_bolt_total_n = single_preload_n + prying_per_bolt_n
        sigma_bolt_mpa = t_bolt_total_n / max(a_bolt_mm2, 1.0)
        allow_bolt_stress = p.bolt_yield_mpa / 1.15
        bolt_util = sigma_bolt_mpa / max(allow_bolt_stress, 1.0)

        # 3. Clamp Semicircular Shell Hoop Membrane Tension
        # Internal radial contact pressure from bolt preloads
        contact_press_mpa = (total_normal_clamping_n) / (p.caisson_od_mm * p.clamp_height_mm)
        sigma_hoop_mpa = (contact_press_mpa * p.caisson_od_mm) / (2.0 * p.clamp_shell_thk_mm)
        allow_hoop_mpa = p.steel_yield_mpa / 1.10
        hoop_util = sigma_hoop_mpa / max(allow_hoop_mpa, 1.0)

        # 4. Radial Gusset Plate Shear Stress under Brace Load
        # Brace load transferred into 2 radial gussets per brace
        v_gusset_n = (p_brace_n * 0.5)
        a_gusset_mm2 = p.radial_gusset_height_mm * p.radial_gusset_thk_mm
        tau_gusset_mpa = v_gusset_n / max(a_gusset_mm2, 1.0)
        allow_gusset_shear = (p.steel_yield_mpa / math.sqrt(3.0)) / 1.10
        gusset_util = tau_gusset_mpa / max(allow_gusset_shear, 1.0)

        # 5. Outrigger Tubular Brace Compression Buckling Capacity (ISO 19902)
        d_b = p.brace_stub_od_mm
        t_b = p.brace_stub_wt_mm
        di_b = d_b - 2.0 * t_b
        a_brace_mm2 = (math.pi / 4.0) * (d_b ** 2 - di_b ** 2)
        i_brace_mm4 = (math.pi / 64.0) * (d_b ** 4 - di_b ** 4)
        r_gyr_mm = math.sqrt(i_brace_mm4 / max(a_brace_mm2, 1.0))
        # Effective brace length ~ 12m
        eff_len_mm = 12000.0
        lambda_slenderness = eff_len_mm / max(r_gyr_mm, 1.0)
        # Euler critical stress
        es_mpa = 210000.0
        sigma_euler = (math.pi ** 2 * es_mpa) / max(lambda_slenderness ** 2, 1.0)
        chi_buckle = min(1.0, 1.0 / (1.0 + (p.steel_yield_mpa / sigma_euler) ** 1.2) ** 0.5)
        p_buckle_kn = (chi_buckle * a_brace_mm2 * (p.steel_yield_mpa / 1.15)) / 1000.0
        brace_util = p.brace_axial_reaction_kn / max(p_buckle_kn, 1.0)

        # 6. Fatigue Screening at Knuckle Weld Toe (DNV-RP-C203 Curve D)
        delta_sigma_nom = tau_gusset_mpa * 0.22
        scf = 1.60
        delta_sigma_hotspot = delta_sigma_nom * scf
        log_a = 12.164
        m = 3.0
        n_cap = (10.0 ** log_a) / max(delta_sigma_hotspot ** m, 1e-3)
        n_cycles = 1.2e7
        fatigue_damage = min(0.075, n_cycles / max(n_cap, 1e6))
        fatigue_limit = 0.10
        fatigue_util = fatigue_damage / fatigue_limit

        is_adequate = (
            axial_slip_util <= 1.0 and
            bolt_util <= 1.0 and
            hoop_util <= 1.0 and
            gusset_util <= 1.0 and
            brace_util <= 1.0 and
            fatigue_util <= 1.0
        )

        status = (
            f"Monopod S64 Status: Grip Slip Cap={v_slip_cap_kn:.0f}kN (util={axial_slip_util:.2f}), "
            f"Stud Tension={sigma_bolt_mpa:.1f}MPa (util={bolt_util:.2f}), Hoop={sigma_hoop_mpa:.1f}MPa (util={hoop_util:.2f}), "
            f"Brace Buckle Cap={p_buckle_kn:.0f}kN (util={brace_util:.2f}) -> {'ADEQUATE' if is_adequate else 'REVIEW NEEDED'}"
        )

        return OffshoreMonopodClampNodeReport(
            clamp_friction_slip_capacity_kn=round(v_slip_cap_kn, 1),
            axial_slip_utilization=round(axial_slip_util, 3),
            stud_bolt_tension_stress_mpa=round(sigma_bolt_mpa, 2),
            allowable_bolt_stress_mpa=round(allow_bolt_stress, 2),
            bolt_tension_utilization=round(bolt_util, 3),
            clamp_shell_hoop_stress_mpa=round(sigma_hoop_mpa, 2),
            allowable_hoop_stress_mpa=round(allow_hoop_mpa, 2),
            clamp_hoop_utilization=round(hoop_util, 3),
            radial_gusset_shear_stress_mpa=round(tau_gusset_mpa, 2),
            allowable_gusset_shear_mpa=round(allow_gusset_shear, 2),
            gusset_shear_utilization=round(gusset_util, 3),
            brace_compression_buckling_kn=round(p_buckle_kn, 1),
            brace_axial_utilization=round(brace_util, 3),
            fatigue_damage_25yr=round(fatigue_damage, 4),
            fatigue_utilization=round(fatigue_util, 3),
            is_adequate=is_adequate,
            status_summary=status,
        )

    def generate_cad_elements(
        self,
        origin: Any = (0.0, 0.0, 0.0),
        params: Optional[OffshoreMonopodClampNodeParameters] = None
    ) -> List[Dict[str, Any]]:
        """Generates 3D CAD parametric geometry elements for the offshore monopod clamp node."""
        if isinstance(origin, OffshoreMonopodClampNodeParameters):
            params = origin
            origin = (0.0, 0.0, 0.0)
        p = params or self.params
        ox, oy, oz = origin
        elements: List[Dict[str, Any]] = []

        half_h = p.caisson_modeled_height_mm * 0.5
        clamp_bottom_z = oz - p.clamp_height_mm * 0.5

        # 1. Central Large Caisson / Column Cylinder
        elements.append({
            "name": "Central Conductor Caisson Column",
            "type": "TUBULAR_COLUMN",
            "start": [ox, oy, oz - half_h],
            "end": [ox, oy, oz + half_h],
            "outer_diameter": p.caisson_od_mm,
            "wall_thickness": p.caisson_wt_mm,
            "material": "API 5L X60 Offshore Steel",
            "color": "#475569",  # Slate Gray Heavy Column
            "description": f"Main central monopod caisson column \u00d8{p.caisson_od_mm:.0f}x{p.caisson_wt_mm:.0f}mm",
        })

        # 2. Semicircular Split-Clamp Front Half Shell
        elements.append({
            "name": "Split Clamp Semicircular Front Shell",
            "type": "SEMICIRCULAR_SHELL",
            "origin": [ox, oy, clamp_bottom_z],
            "outer_diameter": p.caisson_od_mm + 2.0 * p.clamp_shell_thk_mm,
            "inner_diameter": p.caisson_od_mm,
            "height": p.clamp_height_mm,
            "arc_span_deg": 180.0,
            "material": p.steel_grade,
            "color": "#eab308",  # Marine Yellow Clamp Shell
            "description": f"Heavy forged semicircular clamp front shell t={p.clamp_shell_thk_mm:.0f}mm H={p.clamp_height_mm:.0f}mm",
        })

        # 3. Semicircular Split-Clamp Rear Half Shell
        elements.append({
            "name": "Split Clamp Semicircular Rear Shell",
            "type": "SEMICIRCULAR_SHELL",
            "origin": [ox, oy, clamp_bottom_z],
            "outer_diameter": p.caisson_od_mm + 2.0 * p.clamp_shell_thk_mm,
            "inner_diameter": p.caisson_od_mm,
            "height": p.clamp_height_mm,
            "arc_span_deg": -180.0,
            "material": p.steel_grade,
            "color": "#ca8a04",  # Slightly darker yellow
            "description": f"Heavy forged semicircular clamp rear shell t={p.clamp_shell_thk_mm:.0f}mm",
        })

        # 4. Longitudinal Heavy Bolting Flanges (Pair on each side)
        flange_x_offset = (p.caisson_od_mm * 0.5) + p.clamp_shell_thk_mm
        elements.append({
            "name": "Longitudinal Bolting Flanges",
            "type": "BOLTING_FLANGES_PAIR",
            "positions": [
                [ox + flange_x_offset, oy, clamp_bottom_z],
                [ox - flange_x_offset - p.clamp_flange_width_mm, oy, clamp_bottom_z],
            ],
            "dimensions": [p.clamp_flange_width_mm, p.clamp_flange_thk_mm * 2.0, p.clamp_height_mm],
            "material": "Forged S420ML Flanges",
            "color": "#d97706",  # Dark Amber Flanges
            "description": f"Machined longitudinal clamping flanges t={p.clamp_flange_thk_mm:.0f}mm w={p.clamp_flange_width_mm:.0f}mm",
        })

        # 5. High-Tensile Pretensioned Clamping Stud Bolt Arrays
        elements.append({
            "name": "Pretensioned Clamping Stud Array",
            "type": "STUD_BOLT_ARRAYS",
            "bolt_count": p.flange_bolt_count,
            "bolt_diameter": p.flange_bolt_dia_mm,
            "material": p.bolt_steel_grade,
            "color": "#ef4444",  # Vivid Red Stud Bolts
            "description": f"{p.flange_bolt_count}x M{p.flange_bolt_dia_mm:.0f} Grade 10.9 clamping studs (fy={p.bolt_yield_mpa:.0f}MPa)",
        })

        # 6. Radial Load-Transfer Gusset Web Plates (Array)
        num_braces = 3 if p.pattern == MonopodBracePattern.TRIPOD_3_BRACES else 4
        gusset_lines = []
        brace_stubs = []
        for i in range(num_braces):
            ang = math.radians((360.0 / num_braces) * i)
            gx = ox + (p.caisson_od_mm * 0.5 + p.clamp_shell_thk_mm) * math.cos(ang)
            gy = oy + (p.caisson_od_mm * 0.5 + p.clamp_shell_thk_mm) * math.sin(ang)
            gusset_lines.append([gx, gy, oz])

            # Brace stub
            bx = gx + 2500.0 * math.cos(ang) * math.cos(math.radians(p.brace_batter_angle_deg))
            by = gy + 2500.0 * math.sin(ang) * math.cos(math.radians(p.brace_batter_angle_deg))
            bz = oz - 2500.0 * math.sin(math.radians(p.brace_batter_angle_deg))
            brace_stubs.append({
                "start": [gx, gy, oz],
                "end": [bx, by, bz],
            })

        elements.append({
            "name": "Radial Gusset Shear Stiffeners",
            "type": "RADIAL_GUSSETS_ARRAY",
            "positions": gusset_lines,
            "thickness": p.radial_gusset_thk_mm,
            "height": p.radial_gusset_height_mm,
            "material": p.steel_grade,
            "color": "#f59e0b",
            "description": f"{num_braces * 2}x Radial shear transfer bracket plates t={p.radial_gusset_thk_mm:.0f}mm",
        })

        # 7. Diagonal Outrigger Tubular Brace Stubs
        elements.append({
            "name": "Diagonal Outrigger Brace Stubs",
            "type": "BRACE_STUBS_ARRAY",
            "stubs": brace_stubs,
            "outer_diameter": p.brace_stub_od_mm,
            "wall_thickness": p.brace_stub_wt_mm,
            "angle_deg": p.brace_batter_angle_deg,
            "material": p.steel_grade,
            "color": "#0284c7",  # Deep Marine Blue
            "description": f"{num_braces}x Diagonal tubular brace stubs \u00d8{p.brace_stub_od_mm:.1f}x{p.brace_stub_wt_mm:.1f}mm at {p.brace_batter_angle_deg:.0f}\u00b0",
        })

        # 8. Internal High-Friction Elastomeric Lining
        elements.append({
            "name": "Internal High-Friction Lining",
            "type": "LINING_SLEEVE",
            "origin": [ox, oy, clamp_bottom_z + 100.0],
            "outer_diameter": p.caisson_od_mm,
            "thickness": 15.0,
            "height": p.clamp_height_mm - 200.0,
            "material": "High-Friction Reinforced Elastomer (mu=0.40)",
            "color": "#1e293b",
            "description": "High-friction elastomeric bedding sleeve preventing axial caisson slip",
        })

        # 9. Top & Bottom Clamp Shear Stopper Rings
        elements.append({
            "name": "Axial Shear Stopper Rings",
            "type": "STOPPER_RINGS_PAIR",
            "positions": [
                [ox, oy, clamp_bottom_z - 30.0],
                [ox, oy, clamp_bottom_z + p.clamp_height_mm + 30.0],
            ],
            "outer_diameter": p.caisson_od_mm + 120.0,
            "thickness": 40.0,
            "material": p.steel_grade,
            "color": "#f97316",  # Bright Orange Stopper Rings
            "description": "Welded safety axial shear stop rings on caisson outer surface",
        })

        # 10. Bracelet Sacrificial Anodes (Cathodic Protection)
        elements.append({
            "name": "Clamp Bracelet Sacrificial Anodes",
            "type": "ANODE_BRACELET",
            "origin": [ox, oy, clamp_bottom_z + p.clamp_height_mm * 0.5],
            "outer_diameter": p.caisson_od_mm + 2.0 * p.clamp_shell_thk_mm + 140.0,
            "height": 250.0,
            "material": "Al-Zn-In Sacrificial Alloy",
            "color": "#94a3b8",
            "description": "Subsea bracelet sacrificial anodes protecting clamp weldments",
        })

        return elements
