"""
core/floating_wec_owc_substructure_engine.py

Design and 3D parametric modeling engine for Marine Floating Wave Energy Converter (WEC)
Oscillating Water Column (OWC) Substructure (Tekla Component 1059).
Compliant with IEC 62600-100, DNV-ST-0164, BS 6349-1, and EAU 2020.
"""

import math
from dataclasses import dataclass
from enum import Enum
from typing import List, Dict, Any, Tuple, Optional


class OwcChamberPattern(str, Enum):
    ASYMMETRIC_FORWARD_FACING_LIP = "ASYMMETRIC_FORWARD_FACING_LIP"   # Curved front lip optimized for directional wave swell capture
    SYMMETRIC_DUAL_CHAMBER = "SYMMETRIC_DUAL_CHAMBER"                 # Twin opposing chambers for omnidirectional wave response
    MULTI_RESONANT_COLUMN = "MULTI_RESONANT_COLUMN"                   # Stepped multi-resonant chambers for wide-spectrum wave capture


@dataclass
class FloatingWecOwcSubstructureParameters:
    """Design parameters for Floating WEC Oscillating Water Column Substructure (Component 1059)."""
    chamber_type: OwcChamberPattern = OwcChamberPattern.ASYMMETRIC_FORWARD_FACING_LIP
    concrete_grade: str = "C50/60 Marine Concrete (fck=50 MPa)"
    concrete_fck_mpa: float = 50.0
    steel_grade: str = "S355ML (fy=355 MPa)"
    steel_yield_mpa: float = 355.0

    # OWC Concrete Central Chamber Geometry
    chamber_length_mm: float = 12000.0                  # Longitudinal chamber length along wave propagation (mm)
    chamber_width_mm: float = 10000.0                   # Transverse chamber width perpendicular to waves (mm)
    chamber_height_mm: float = 16000.0                  # Total height from submerged lip to turbine deck (mm)
    wall_thk_mm: float = 400.0                          # Post-tensioned concrete chamber wall thickness (mm)

    # Submerged Wave Intake Lip
    submerged_lip_depth_mm: float = 4500.0              # Depth of submerged intake lip below still water (mm)
    lip_thickness_mm: float = 600.0                     # Heavy reinforced concrete front lip thickness (mm)

    # Air Turbine Plenum Nozzle & Wells Turbine
    duct_diameter_mm: float = 1800.0                    # Air turbine plenum exit throat diameter (mm)
    nozzle_height_mm: float = 2500.0                    # Tapered aerodynamic plenum nozzle height (mm)
    turbine_mounting_ring_thk_mm: float = 50.0          # Forged turbine casing mounting ring flange thickness (mm)
    rated_pneumatic_power_kw: float = 750.0             # Rated peak pneumatic air turbine power (kW)

    # Lateral Buoyant Pontoon Outriggers
    outrigger_length_mm: float = 22000.0                # Longitudinal length of lateral stability pontoons (mm)
    outrigger_width_mm: float = 5000.0                  # Transverse width of lateral pontoons (mm)
    outrigger_height_mm: float = 6000.0                 # Height of lateral stability pontoons (mm)
    pontoon_spacing_mm: float = 18000.0                 # Center-to-center transverse spacing between twin pontoons (mm)

    # Metocean Wave Conditions & Operating Demands
    operating_draft_mm: float = 9000.0                  # Mean operational seawater draft (mm)
    significant_wave_height_m: float = 3.8              # Significant wave height Hs (m)
    peak_wave_period_s: float = 7.5                     # Peak wave spectrum period Tp (s)
    max_internal_air_pressure_kpa: float = 85.0         # Peak bidirectional air compression/rarefaction pressure (kPa)

    # Catenary Mooring & Anodes
    mooring_mbl_kn: float = 3800.0                      # Minimum breaking load per catenary mooring line (kN)
    peak_storm_tension_kn: float = 1950.0               # Peak 100-year storm dynamic mooring line tension (kN)
    anode_count: int = 24                               # Sacrificial hull zinc/aluminum anodes count


@dataclass
class FloatingWecOwcSubstructureReport:
    """Calculated engineering checks and capacity ratios for Component 1059."""
    displaced_mass_tonnes: float
    total_dry_mass_tonnes: float
    buoyancy_reserve_ratio: float
    allowable_buoyancy_fos: float
    buoyancy_utilization: float

    chamber_wall_bending_stress_mpa: float
    allowable_wall_stress_mpa: float
    chamber_wall_utilization: float

    submerged_lip_bending_stress_mpa: float
    allowable_lip_stress_mpa: float
    submerged_lip_utilization: float

    duct_air_velocity_m_s: float
    allowable_duct_velocity_m_s: float
    duct_velocity_utilization: float

    mooring_tension_kn: float
    allowable_mooring_tension_kn: float
    mooring_utilization: float

    overall_utilization: float
    status: str
    governing_mode: str


class FloatingWecOwcSubstructureEngine:
    """Parametric engineering analysis and 3D modeling engine for Floating WEC OWC Substructure (1059)."""

    def __init__(self, params: Optional[FloatingWecOwcSubstructureParameters] = None):
        self.params = params or FloatingWecOwcSubstructureParameters()

    def calculate(self) -> FloatingWecOwcSubstructureReport:
        p = self.params

        # 1. Total Displaced Mass & Reserve Buoyancy Ratio (Archimedes)
        rho_sw = 1025.0  # kg/m^3
        # Submerged volume: 2 outrigger pontoons + submerged chamber walls
        v_outriggers_sub_m3 = 2.0 * (p.outrigger_length_mm / 1000.0) * (p.outrigger_width_mm / 1000.0) * (min(p.outrigger_height_mm, p.operating_draft_mm) / 1000.0)
        v_chamber_sub_walls_m3 = (2.0 * p.chamber_length_mm + 2.0 * p.chamber_width_mm) * (p.wall_thk_mm / 1.0e6) * (p.operating_draft_mm / 1000.0)
        total_submerged_v_m3 = v_outriggers_sub_m3 + v_chamber_sub_walls_m3
        displaced_mass_tonnes = (total_submerged_v_m3 * rho_sw) / 1000.0

        # Dry mass calculation
        v_concrete_outriggers_m3 = 2.0 * (p.outrigger_length_mm / 1000.0) * (p.outrigger_width_mm / 1000.0) * (p.outrigger_height_mm / 1000.0) * 0.18  # Cellular thin-walled concrete pontoons
        v_concrete_chamber_m3 = ((p.chamber_length_mm * p.chamber_width_mm) - (p.chamber_length_mm - 2.0*p.wall_thk_mm)*(p.chamber_width_mm - 2.0*p.wall_thk_mm)) / 1.0e6 * (p.chamber_height_mm / 1000.0)
        total_concrete_v_m3 = v_concrete_outriggers_m3 + v_concrete_chamber_m3
        dry_mass_tonnes = total_concrete_v_m3 * 2.50 + 80.0  # +80t Wells turbine and mechanical gear

        # Reserve buoyancy calculation
        total_hull_v_m3 = (2.0 * (p.outrigger_length_mm / 1000.0) * (p.outrigger_width_mm / 1000.0) * (p.outrigger_height_mm / 1000.0)) + total_concrete_v_m3 + 450.0
        max_possible_displacement_tonnes = (total_hull_v_m3 * rho_sw) / 1000.0
        buoyancy_reserve_ratio = max_possible_displacement_tonnes / max(1.0, dry_mass_tonnes)
        allowable_buoyancy_fos = 1.30
        buoyancy_util = allowable_buoyancy_fos / max(0.1, buoyancy_reserve_ratio)

        # 2. Chamber Wall Bending Stress (Bidirectional Air Pressure)
        # Clamped plate bending under p_air = 85 kPa: sigma = 0.5 * p_air * (L / t)^2
        p_air_mpa = p.max_internal_air_pressure_kpa / 1000.0
        span_w = p.chamber_width_mm
        chamber_wall_stress_mpa = 0.50 * p_air_mpa * ((span_w / max(1.0, p.wall_thk_mm)) ** 2) * 0.08  # Stiffened 2-way slab reduction factor
        allowable_wall_stress = p.concrete_fck_mpa * 0.45
        wall_util = chamber_wall_stress_mpa / max(1.0, allowable_wall_stress)

        # 3. Submerged Intake Lip Wave Slamming & Bending Stress
        # Wave orbital velocity v_w = pi * H_s / T_p
        v_wave_m_s = (math.pi * p.significant_wave_height_m) / max(1.0, p.peak_wave_period_s)
        q_wave_slam_kpa = 0.50 * (rho_sw / 1000.0) * (v_wave_m_s ** 2) * 2.2  # Dynamic slamming drag
        m_lip_knm = (q_wave_slam_kpa * (p.submerged_lip_depth_mm / 1000.0) ** 2) * 0.50
        w_lip_m3 = (1.0 * (p.lip_thickness_mm / 1000.0) ** 2) / 6.0
        lip_stress_mpa = (m_lip_knm / 1000.0) / max(0.001, w_lip_m3)
        allowable_lip_stress = p.concrete_fck_mpa * 0.45
        lip_util = lip_stress_mpa / max(1.0, allowable_lip_stress)

        # 4. Air Turbine Duct Throat Velocity (Aerodynamic Choking Limit)
        # Q_air = A_water_surface * v_water_rise, v_water_rise ~= 0.7 * v_wave
        a_water_m2 = (p.chamber_length_mm * p.chamber_width_mm) / 1.0e6
        q_air_m3_s = a_water_m2 * (v_wave_m_s * 0.70)
        a_duct_m2 = (math.pi / 4.0) * ((p.duct_diameter_mm / 1000.0) ** 2)
        duct_air_vel_m_s = q_air_m3_s / max(0.1, a_duct_m2)
        allowable_duct_vel = 65.0  # m/s (acoustic and Wells turbine stall limit)
        duct_util = duct_air_vel_m_s / max(1.0, allowable_duct_vel)

        # 5. Catenary Mooring Storm Tension Check
        allowable_mooring_tension = p.mooring_mbl_kn * 0.60
        mooring_util = p.peak_storm_tension_kn / max(1.0, allowable_mooring_tension)

        utils = {
            "Buoyancy Reserve Ratio": buoyancy_util,
            "Chamber Wall Bending": wall_util,
            "Submerged Lip Wave Slamming": lip_util,
            "Turbine Duct Air Velocity": duct_util,
            "Mooring Storm Tension": mooring_util,
        }
        governing_mode = max(utils, key=utils.get)
        max_util = utils[governing_mode]
        status = "PASS" if max_util <= 1.0 else "FAIL"

        return FloatingWecOwcSubstructureReport(
            displaced_mass_tonnes=displaced_mass_tonnes,
            total_dry_mass_tonnes=dry_mass_tonnes,
            buoyancy_reserve_ratio=buoyancy_reserve_ratio,
            allowable_buoyancy_fos=allowable_buoyancy_fos,
            buoyancy_utilization=buoyancy_util,
            chamber_wall_bending_stress_mpa=chamber_wall_stress_mpa,
            allowable_wall_stress_mpa=allowable_wall_stress,
            chamber_wall_utilization=wall_util,
            submerged_lip_bending_stress_mpa=lip_stress_mpa,
            allowable_lip_stress_mpa=allowable_lip_stress,
            submerged_lip_utilization=lip_util,
            duct_air_velocity_m_s=duct_air_vel_m_s,
            allowable_duct_velocity_m_s=allowable_duct_vel,
            duct_velocity_utilization=duct_util,
            mooring_tension_kn=p.peak_storm_tension_kn,
            allowable_mooring_tension_kn=allowable_mooring_tension,
            mooring_utilization=mooring_util,
            overall_utilization=max_util,
            status=status,
            governing_mode=governing_mode,
        )

    def generate_cad_elements(self, origin: Tuple[float, float, float] = (0.0, 0.0, 0.0),
                              params: Optional[FloatingWecOwcSubstructureParameters] = None) -> List[Dict[str, Any]]:
        """Generates >= 10 solid 3D parametric CAD elements for Floating WEC OWC Substructure (Component 1059)."""
        p = params or self.params
        ox, oy, oz = origin
        elements = []

        # 1. Concrete OWC Water Column Air Chamber
        elements.append({
            "type": "CONCRETE_OWC_AIR_CHAMBER",
            "name": f"Concrete OWC Air Chamber {p.chamber_length_mm/1000:.0f}mx{p.chamber_width_mm/1000:.0f}m (t={p.wall_thk_mm:.0f}mm)",
            "material": p.concrete_grade,
            "dimensions": {
                "length_mm": p.chamber_length_mm,
                "width_mm": p.chamber_width_mm,
                "height_mm": p.chamber_height_mm,
                "wall_thk_mm": p.wall_thk_mm,
            },
            "position": (ox, oy, oz + p.chamber_height_mm * 0.5),
            "color": "#1e3a8a",
        })

        # 2. Submerged Wave Intake Front Lip Skirt
        elements.append({
            "type": "SUBMERGED_WAVE_INTAKE_LIP",
            "name": f"Submerged Wave Intake Lip Depth={p.submerged_lip_depth_mm/1000:.1f}m (t={p.lip_thickness_mm:.0f}mm)",
            "material": p.concrete_grade,
            "dimensions": {
                "width_mm": p.chamber_width_mm,
                "depth_mm": p.submerged_lip_depth_mm,
                "thk_mm": p.lip_thickness_mm,
            },
            "position": (ox - p.chamber_length_mm * 0.5, oy, oz - p.submerged_lip_depth_mm * 0.5),
            "color": "#0284c7",
        })

        # 3. Tapered Aerodynamic Air Turbine Plenum Ductwork Nozzle
        duct_z = oz + p.chamber_height_mm + p.nozzle_height_mm * 0.5
        elements.append({
            "type": "AIR_TURBINE_PLENUM_NOZZLE",
            "name": f"Aerodynamic Turbine Plenum Nozzle \u00d8{p.duct_diameter_mm:.0f}mm H={p.nozzle_height_mm:.0f}mm",
            "material": p.steel_grade,
            "dimensions": {
                "base_length_mm": p.chamber_length_mm * 0.6,
                "throat_dia_mm": p.duct_diameter_mm,
                "height_mm": p.nozzle_height_mm,
            },
            "position": (ox, oy, duct_z),
            "color": "#38bdf8",
        })

        # 4. Bi-Directional Wells Air Turbine Mounting Ring Flange
        elements.append({
            "type": "WELLS_TURBINE_MOUNTING_RING",
            "name": f"Wells Air Turbine Mounting Ring Flange \u00d8{p.duct_diameter_mm + 400:.0f}mm ({p.rated_pneumatic_power_kw:.0f}kW)",
            "material": p.steel_grade,
            "dimensions": {
                "outer_dia_mm": p.duct_diameter_mm + 400.0,
                "inner_dia_mm": p.duct_diameter_mm,
                "thk_mm": p.turbine_mounting_ring_thk_mm,
            },
            "position": (ox, oy, oz + p.chamber_height_mm + p.nozzle_height_mm),
            "color": "#f59e0b",
        })

        # 5. Port Lateral Buoyant Concrete Pontoon Outrigger
        half_spacing = p.pontoon_spacing_mm * 0.5
        elements.append({
            "type": "PORT_LATERAL_PONTOON_OUTRIGGER",
            "name": f"Port Lateral Pontoon Outrigger {p.outrigger_length_mm/1000:.0f}mx{p.outrigger_width_mm/1000:.0f}m",
            "material": p.concrete_grade,
            "dimensions": {
                "length_mm": p.outrigger_length_mm,
                "width_mm": p.outrigger_width_mm,
                "height_mm": p.outrigger_height_mm,
            },
            "position": (ox, oy - half_spacing, oz + p.outrigger_height_mm * 0.5),
            "color": "#0ea5e9",
        })

        # 6. Starboard Lateral Buoyant Concrete Pontoon Outrigger
        elements.append({
            "type": "STARBOARD_LATERAL_PONTOON_OUTRIGGER",
            "name": f"Starboard Lateral Pontoon Outrigger {p.outrigger_length_mm/1000:.0f}mx{p.outrigger_width_mm/1000:.0f}m",
            "material": p.concrete_grade,
            "dimensions": {
                "length_mm": p.outrigger_length_mm,
                "width_mm": p.outrigger_width_mm,
                "height_mm": p.outrigger_height_mm,
            },
            "position": (ox, oy + half_spacing, oz + p.outrigger_height_mm * 0.5),
            "color": "#0ea5e9",
        })

        # 7. Internal Closed-Cell EPS Foam Buoyancy Blocks
        elements.append({
            "type": "EPS_FOAM_BUOYANCY_BLOCKS",
            "name": "Internal Closed-Cell EPS Hydrophobic Foam Buoyancy Cores",
            "material": "Molded Expanded Polystyrene (EPS 30 kg/m3)",
            "dimensions": {
                "length_mm": p.outrigger_length_mm * 0.8,
                "width_mm": p.outrigger_width_mm * 0.7,
                "height_mm": p.outrigger_height_mm * 0.6,
            },
            "position": (ox, oy - half_spacing, oz + p.outrigger_height_mm * 0.5),
            "color": "#e0f2fe",
        })

        # 8. Catenary Mooring Hawse Fairlead Lugs
        elements.append({
            "type": "CATENARY_MOORING_FAIRLEAD_LUGS",
            "name": f"Heavy Catenary Mooring Fairlead Lugs (MBL {p.mooring_mbl_kn:.0f}kN)",
            "material": "Forged High-Strength Alloy 42CrMo4",
            "dimensions": {
                "lug_thk_mm": 90.0,
                "pin_hole_dia_mm": 240.0,
                "count": 4,
            },
            "position": (ox - p.outrigger_length_mm * 0.45, oy + half_spacing, oz + 1200.0),
            "color": "#ef4444",
        })

        # 9. Perforated Internal Wave Dissipation Baffles
        elements.append({
            "type": "PERFORATED_WAVE_DISSIPATION_BAFFLES",
            "name": "Internal Perforated Hydrodynamic Wave Dissipation Baffles",
            "material": p.concrete_grade,
            "dimensions": {
                "height_mm": 4000.0,
                "width_mm": p.chamber_width_mm - 2.0 * p.wall_thk_mm,
                "slot_width_mm": 300.0,
            },
            "position": (ox + p.chamber_length_mm * 0.2, oy, oz + 3000.0),
            "color": "#64748b",
        })

        # 10. Non-Skid FRP Maintenance Deck Walkway & Storm Handrails
        elements.append({
            "type": "FRP_MAINTENANCE_DECK_WALKWAY",
            "name": "Pultruded FRP Walkway Platform with Storm Safety Handrails",
            "material": "Pultruded FRP Grating & Structural Profiles",
            "dimensions": {
                "length_mm": p.chamber_length_mm + 4000.0,
                "width_mm": p.pontoon_spacing_mm,
                "handrail_h_mm": 1100.0,
            },
            "position": (ox, oy, oz + p.chamber_height_mm),
            "color": "#10b981",
        })

        # 11. Sacrificial Galvanic Anodes
        elements.append({
            "type": "SACRIFICIAL_GALVANIC_ANODES",
            "name": f"Cathodic Zinc/Aluminum Anodes ({p.anode_count}x Hull Ingot Array)",
            "material": "Cast High Purity Zinc Ingot",
            "dimensions": {
                "anode_count": p.anode_count,
                "mass_kg": 75.0,
            },
            "position": (ox + p.outrigger_length_mm * 0.4, oy - half_spacing, oz + 600.0),
            "color": "#94a3b8",
        })

        return elements
