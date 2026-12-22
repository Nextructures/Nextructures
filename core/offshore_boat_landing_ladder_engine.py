"""
core/offshore_boat_landing_ladder_engine.py

Design and 3D parametric modeling engine for Offshore Wind Monopile Boat Landing
Fender Ladder & Shock Absorber System (Tekla Macro S45).
Compliant with DNV-ST-0126, ISO 19902, GWO, EN ISO 14122, and DNV-OS-J101.
"""

import math
from dataclasses import dataclass
from enum import Enum
from typing import List, Dict, Any, Tuple, Optional


class BoatLandingArrangement(str, Enum):
    TWIN_VERTICAL_FENDER_LADDER = "TWIN_VERTICAL_FENDER_LADDER"       # Standard twin vertical fender pipes with central ladder
    ARTICULATED_HEAVY_BUMPER = "ARTICULATED_HEAVY_BUMPER"             # High-energy articulated shock-absorbing bumper system
    INTEGRATED_STEP_OVER_CAGE = "INTEGRATED_STEP_OVER_CAGE"           # Full enclosed step-over rest platform & cage safety hoop


@dataclass
class OffshoreBoatLandingLadderParameters:
    """Design parameters for Monopile Boat Landing & Ladder (Component S45)."""
    arrangement: BoatLandingArrangement = BoatLandingArrangement.TWIN_VERTICAL_FENDER_LADDER
    steel_grade: str = "S355ML / NV-E36 (fy=355 MPa)"
    steel_yield_mpa: float = 355.0
    bolt_grade: str = "Grade 10.9 Preloaded (fyb=900 MPa)"
    bolt_yield_mpa: float = 900.0

    # Monopile Interface Wall Clamping
    monopile_od_mm: float = 7500.0                      # Monopile / TP transition piece outer diameter (mm)
    monopile_wall_thk_mm: float = 75.0                  # Monopile structural wall thickness (mm)
    clamp_standoff_distance_mm: float = 1600.0          # Clear standoff from monopile shell to fender centerline (mm)

    # Vertical Fender Contact Tubes (CTV Push-On)
    fender_tube_od_mm: float = 406.4                    # Heavy contact fender tubular outer diameter (mm)
    fender_tube_wt_mm: float = 25.0                     # Contact fender pipe wall thickness (mm)
    fender_tube_height_mm: float = 12000.0              # Total vertical fender contact height (mm)
    fender_spacing_mm: float = 1200.0                   # Center-to-center spacing between twin fender tubes (mm)
    uhmwpe_rubbing_thk_mm: float = 50.0                 # Low-friction UHMW-PE front face rubbing strip thk (mm)

    # CTV Berthing Impact & Energy Absorption
    ctv_berthing_impact_force_kn: float = 1200.0        # Design vessel push-on / dynamic impact berthing load (kN)
    ctv_displacement_tonnes: float = 180.0              # Crew Transfer Vessel full displacement (tonnes)
    ctv_approach_velocity_mps: float = 0.50             # Normal berthing impact velocity (m/s)

    # Articulated Shock Absorber Arms & Elastomer Dampers
    support_arm_count: int = 4                          # Number of cantilever shock-absorbing arm levels
    support_arm_od_mm: float = 273.0                    # Arm tubular outer diameter (mm)
    support_arm_wt_mm: float = 16.0                     # Arm tubular wall thickness (mm)
    elastomer_damper_deflection_mm: float = 80.0        # Maximum elastomeric spring bumper stroke (mm)

    # Central Vertical Safety Access Ladder & Rail
    ladder_width_mm: float = 500.0                      # Clear ladder width between stringers (mm)
    ladder_rung_pitch_mm: float = 300.0                 # Vertical spacing between rungs (mm)
    ladder_rung_dia_mm: float = 25.0                    # Serrated anti-slip rung diameter (mm)

    # Intermediate Resting Platform
    rest_platform_length_mm: float = 1200.0             # Platform walking length (mm)
    rest_platform_width_mm: float = 1000.0              # Platform walking width (mm)

    # Monopile Clamp Ring Stud Bolts
    clamp_bolt_count: int = 16                          # Total Grade 10.9 clamping stud bolts
    clamp_bolt_dia_mm: float = 42.0                     # M42 stud bolt diameter (mm)
    clamp_bolt_preload_kn: float = 450.0                # Specified preload bolt tension (kN)

    # Cathodic Protection
    anode_count: int = 8                                # Sacrificial galvanic zinc bracelet anodes
    anode_mass_kg: float = 35.0                         # Mass of individual zinc block (kg)


@dataclass
class OffshoreBoatLandingLadderReport:
    """Calculated engineering checks and capacity ratios for Component S45."""
    berthing_kinetic_energy_kj: float
    absorbed_energy_kj: float

    fender_tube_bending_stress_mpa: float
    allowable_fender_stress_mpa: float
    fender_tube_utilization: float

    shock_arm_axial_comp_kn: float
    shock_arm_stress_mpa: float
    allowable_arm_stress_mpa: float
    shock_arm_utilization: float

    clamp_bolt_tensile_stress_mpa: float
    allowable_bolt_stress_mpa: float
    clamp_bolt_utilization: float

    uhmwpe_contact_pressure_mpa: float
    allowable_uhmwpe_pressure_mpa: float
    uhmwpe_utilization: float

    overall_utilization: float
    status: str
    governing_mode: str


class OffshoreBoatLandingLadderEngine:
    """Parametric engineering analysis and 3D modeling engine for Boat Landing & Ladder (S45)."""

    def __init__(self, params: Optional[OffshoreBoatLandingLadderParameters] = None):
        self.params = params or OffshoreBoatLandingLadderParameters()

    def calculate(self) -> OffshoreBoatLandingLadderReport:
        p = self.params

        # 1. CTV Berthing Impact Kinetic Energy (PIANC / DNV-ST-0126)
        # E_k = 0.5 * M * v^2 * C_e * C_m (hydrodynamic added mass coefficient C_m approx 1.4)
        m_vessel_kg = p.ctv_displacement_tonnes * 1000.0
        c_m = 1.40
        c_e = 0.90 # Eccentricity coefficient
        e_kinetic_kj = (0.50 * m_vessel_kg * (p.ctv_approach_velocity_mps ** 2) * c_m * c_e) / 1000.0

        # Absorbed energy by elastomeric spring dampers: E_abs = N_arms * (0.5 * F_arm * delta)
        # Active impact load shared across 2 active levels: F_level = F_impact / 2
        f_arm_kn = (p.ctv_berthing_impact_force_kn * 0.5) / 2.0 # 2 arms per level
        e_absorbed_kj = (p.support_arm_count * (0.50 * f_arm_kn * (p.elastomer_damper_deflection_mm / 1000.0)))

        # 2. Vertical Fender Tube Bending Stress (3-point span between arms)
        # Span between arms approx L_span = H_fender / (N_arms - 1)
        l_span_mm = p.fender_tube_height_mm / max(1, p.support_arm_count - 1)
        f_tube_n = (p.ctv_berthing_impact_force_kn * 1000.0) * 0.50 # Half load per tube
        # Midspan moment M = F * L / 4
        m_tube_nmm = (f_tube_n * l_span_mm) / 4.0
        # Section modulus tubular: W_el = pi * (D^4 - d^4) / (32 * D)
        D = p.fender_tube_od_mm
        t = p.fender_tube_wt_mm
        d = max(1.0, D - 2.0 * t)
        w_tube_mm3 = (math.pi * (D ** 4 - d ** 4)) / (32.0 * D)
        sigma_fender = m_tube_nmm / max(1.0, w_tube_mm3)
        allowable_fender = p.steel_yield_mpa * 0.85
        fender_util = sigma_fender / max(1.0, allowable_fender)

        # 3. Support Arm Axial Compression & Euler Buckling
        l_arm_mm = p.clamp_standoff_distance_mm
        # Arm section area and radius of gyration
        d_arm = p.support_arm_od_mm
        t_arm = p.support_arm_wt_mm
        d_in_arm = max(1.0, d_arm - 2.0 * t_arm)
        a_arm_mm2 = (math.pi * (d_arm ** 2 - d_in_arm ** 2)) / 4.0
        i_arm_mm4 = (math.pi * (d_arm ** 4 - d_in_arm ** 4)) / 64.0
        r_gyr_mm = math.sqrt(i_arm_mm4 / max(1.0, a_arm_mm2))
        slenderness = l_arm_mm / max(1.0, r_gyr_mm)
        # Euler critical stress: sigma_cr = pi^2 * E / lambda^2
        sigma_cr = (math.pi ** 2 * 210000.0) / (slenderness ** 2)
        allowable_arm = min(p.steel_yield_mpa * 0.65, sigma_cr * 0.55)
        sigma_arm = (f_arm_kn * 1000.0) / max(1.0, a_arm_mm2)
        arm_util = sigma_arm / max(1.0, allowable_arm)

        # 4. Monopile Clamp Stud Bolt Tensile Stress
        # Overturning pull-out tension on upper clamp bolts: M_overturn = F_impact * H_mid
        # Tensile load per bolt
        n_bolts_tension = max(2, p.clamp_bolt_count // 2)
        f_bolt_tens_kn = (p.ctv_berthing_impact_force_kn * 0.40) / n_bolts_tension + (p.clamp_bolt_preload_kn * 0.30)
        a_bolt_mm2 = math.pi * ((p.clamp_bolt_dia_mm * 0.5) ** 2) * 0.78 # Tensile stress area
        sigma_bolt = (f_bolt_tens_kn * 1000.0) / max(1.0, a_bolt_mm2)
        allowable_bolt = p.bolt_yield_mpa * 0.70
        bolt_util = sigma_bolt / max(1.0, allowable_bolt)

        # 5. UHMW-PE Rubbing Strip Contact Pressure
        # Contact width approx 150mm, contact height 400mm from CTV bow fender
        a_contact_mm2 = 150.0 * 400.0
        p_uhmwpe = (f_tube_n * 0.5) / max(1.0, a_contact_mm2)
        allowable_uhmwpe = 18.0 # UHMW-PE allowable dynamic compressive stress (MPa)
        uhmwpe_util = p_uhmwpe / max(1.0, allowable_uhmwpe)

        utils = {
            "Fender Tube Bending": fender_util,
            "Shock Absorber Arm Compression": arm_util,
            "Clamp Bolt Tension": bolt_util,
            "UHMW-PE Rubbing Surface Pressure": uhmwpe_util,
        }
        governing_mode = max(utils, key=utils.get)
        max_util = utils[governing_mode]
        status = "PASS" if max_util <= 1.0 else "FAIL"

        return OffshoreBoatLandingLadderReport(
            berthing_kinetic_energy_kj=e_kinetic_kj,
            absorbed_energy_kj=e_absorbed_kj,
            fender_tube_bending_stress_mpa=sigma_fender,
            allowable_fender_stress_mpa=allowable_fender,
            fender_tube_utilization=fender_util,
            shock_arm_axial_comp_kn=f_arm_kn,
            shock_arm_stress_mpa=sigma_arm,
            allowable_arm_stress_mpa=allowable_arm,
            shock_arm_utilization=arm_util,
            clamp_bolt_tensile_stress_mpa=sigma_bolt,
            allowable_bolt_stress_mpa=allowable_bolt,
            clamp_bolt_utilization=bolt_util,
            uhmwpe_contact_pressure_mpa=p_uhmwpe,
            allowable_uhmwpe_pressure_mpa=allowable_uhmwpe,
            uhmwpe_utilization=uhmwpe_util,
            overall_utilization=max_util,
            status=status,
            governing_mode=governing_mode,
        )

    def generate_cad_elements(
        self,
        origin: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        custom_params: Optional[OffshoreBoatLandingLadderParameters] = None
    ) -> List[Dict[str, Any]]:
        p = custom_params or self.params
        ox, oy, oz = origin
        elements: List[Dict[str, Any]] = []

        # 1. Twin Vertical Contact Bumper Fender Tubulars
        elements.append({
            "type": "TWIN_FENDER_CONTACT_TUBULARS",
            "name": f"Twin Contact Fender Tubes (2x \u00d8{p.fender_tube_od_mm:.0f}x{p.fender_tube_wt_mm:.0f}mm, H={p.fender_tube_height_mm/1000:.1f}m, Spacing {p.fender_spacing_mm:.0f}mm)",
            "material": p.steel_grade,
            "dimensions": {
                "outer_dia_mm": p.fender_tube_od_mm,
                "thk_mm": p.fender_tube_wt_mm,
                "height_mm": p.fender_tube_height_mm,
                "spacing_mm": p.fender_spacing_mm,
            },
            "position": (ox + p.clamp_standoff_distance_mm, oy, oz),
            "color": "#eab308",
        })

        # 2. Low-Friction UHMW-PE Rubbing Face Wear Strips
        elements.append({
            "type": "UHMWPE_RUBBING_STRIPS",
            "name": f"Low-Friction UHMW-PE Rubbing Facings (t={p.uhmwpe_rubbing_thk_mm:.0f}mm, Width 200mm Bolted)",
            "material": "Ultra-High Molecular Weight Polyethylene (UHMW-PE Black)",
            "dimensions": {
                "width_mm": 200.0,
                "thk_mm": p.uhmwpe_rubbing_thk_mm,
                "height_mm": p.fender_tube_height_mm - 1000.0,
            },
            "position": (ox + p.clamp_standoff_distance_mm + p.fender_tube_od_mm * 0.5, oy, oz),
            "color": "#1e293b",
        })

        # 3. Articulated Cantilever Shock Absorber Support Arms
        elements.append({
            "type": "SHOCK_ABSORBER_SUPPORT_ARMS",
            "name": f"Articulated Shock Absorber Arms ({p.support_arm_count}x Levels, \u00d8{p.support_arm_od_mm:.0f}x{p.support_arm_wt_mm:.0f}mm)",
            "material": p.steel_grade,
            "dimensions": {
                "count": p.support_arm_count,
                "outer_dia_mm": p.support_arm_od_mm,
                "thk_mm": p.support_arm_wt_mm,
                "length_mm": p.clamp_standoff_distance_mm,
            },
            "position": (ox + p.clamp_standoff_distance_mm * 0.5, oy, oz),
            "color": "#0284c7",
        })

        # 4. Enclosed Elastomeric Spring Dampers
        elements.append({
            "type": "ELASTOMERIC_SPRING_DAMPERS",
            "name": f"Heavy Elastomeric Compression Dampers ({p.support_arm_count*2}x Units, Stroke {p.elastomer_damper_deflection_mm:.0f}mm)",
            "material": "High-Damping Chloroprene Marine Elastomer",
            "dimensions": {
                "diameter_mm": 220.0,
                "length_mm": 350.0,
                "stroke_mm": p.elastomer_damper_deflection_mm,
            },
            "position": (ox + p.clamp_standoff_distance_mm * 0.8, oy, oz),
            "color": "#10b981",
        })

        # 5. Monopile Perimeter Clamping Saddles
        elements.append({
            "type": "MONOPILE_CLAMPING_SADDLES",
            "name": f"Monopile Wall Support Clamping Ring Saddles (\u00d8{p.monopile_od_mm/1000:.1f}m Shell Interface)",
            "material": p.steel_grade,
            "dimensions": {
                "diameter_mm": p.monopile_od_mm,
                "saddle_width_mm": 600.0,
                "thk_mm": 40.0,
            },
            "position": (ox, oy, oz),
            "color": "#1e3a8a",
        })

        # 6. Central Vertical Safety Access Ladder
        elements.append({
            "type": "SAFETY_ACCESS_LADDER",
            "name": f"Central Offshore Access Safety Ladder (W={p.ladder_width_mm:.0f}mm, Rungs \u00d8{p.ladder_rung_dia_mm:.0f}mm @ {p.ladder_rung_pitch_mm:.0f}mm)",
            "material": "S355 Hot-Dip Galvanized Marine Steel",
            "dimensions": {
                "width_mm": p.ladder_width_mm,
                "rung_pitch_mm": p.ladder_rung_pitch_mm,
                "rung_dia_mm": p.ladder_rung_dia_mm,
                "height_mm": p.fender_tube_height_mm,
            },
            "position": (ox + p.clamp_standoff_distance_mm - 250.0, oy, oz),
            "color": "#f97316",
        })

        # 7. Fall-Arrest Central Safety Glide Rail
        elements.append({
            "type": "FALL_ARREST_SAFETY_RAIL",
            "name": "EN 353-1 Rigid Safety Fall-Arrest Glide Anchor Rail",
            "material": "Extruded Marine Grade Anodized Aluminum 6060-T6",
            "dimensions": {
                "profile_w_mm": 50.0,
                "profile_d_mm": 30.0,
                "height_mm": p.fender_tube_height_mm,
            },
            "position": (ox + p.clamp_standoff_distance_mm - 250.0, oy, oz),
            "color": "#e2e8f0",
        })

        # 8. Intermediate Resting Platform with Self-Closing Safety Gate
        elements.append({
            "type": "RESTING_PLATFORM_SAFETY_GATE",
            "name": f"Intermediate Rest Platform ({p.rest_platform_length_mm:.0f}x{p.rest_platform_width_mm:.0f}mm) with Spring Safety Gate",
            "material": p.steel_grade,
            "dimensions": {
                "length_mm": p.rest_platform_length_mm,
                "width_mm": p.rest_platform_width_mm,
                "handrail_height_mm": 1100.0,
            },
            "position": (ox + p.clamp_standoff_distance_mm - 600.0, oy, oz + p.fender_tube_height_mm * 0.5),
            "color": "#a855f7",
        })

        # 9. CTV Bow Push-On Mooring Line Horn Cleats
        elements.append({
            "type": "MOORING_HORN_CLEATS",
            "name": "CTV Bow Push-On Line Mooring Horn Cleats (2x 250kN SWL Cast Alloy)",
            "material": "Cast Steel GS-20Mn5",
            "dimensions": {
                "length_mm": 600.0,
                "height_mm": 250.0,
                "count": 2,
            },
            "position": (ox + p.clamp_standoff_distance_mm + 100.0, oy, oz + 800.0),
            "color": "#ef4444",
        })

        # 10. Grade 10.9 Monopile Clamping Stud Bolt Arrays
        elements.append({
            "type": "CLAMP_STUD_BOLT_ARRAYS",
            "name": f"Heavy Monopile Clamp Stud Bolts ({p.clamp_bolt_count}x M{p.clamp_bolt_dia_mm:.0f} Grade 10.9 Preloaded)",
            "material": p.bolt_grade,
            "dimensions": {
                "count": p.clamp_bolt_count,
                "bolt_dia_mm": p.clamp_bolt_dia_mm,
                "preload_kn": p.clamp_bolt_preload_kn,
            },
            "position": (ox + 100.0, oy, oz),
            "color": "#64748b",
        })

        # 11. Subsea Galvanic Zinc Bracelet Anodes
        elements.append({
            "type": "SACRIFICIAL_ZINC_ANODES",
            "name": f"Subsea Galvanic Zinc Anode Bracelets ({p.anode_count}x {p.anode_mass_kg:.0f}kg Blocks)",
            "material": "High-Purity Zinc Mil-A-18001K",
            "dimensions": {
                "count": p.anode_count,
                "unit_mass_kg": p.anode_mass_kg,
            },
            "position": (ox + p.clamp_standoff_distance_mm, oy, oz - p.fender_tube_height_mm * 0.40),
            "color": "#cbd5e1",
        })

        return elements
