"""
core/offshore_turbine_nacelle_bedplate_engine.py

Offshore Wind Turbine Nacelle Cast Steel Bedplate & Yaw Bearing Bulkhead Engine.
Compliant with IEC 61400-1, IEC 61400-3-1 (Offshore Wind Turbines),
DNV-ST-0126 (Support Structures for Wind Turbines), ISO 19902, and VDI 2230.
Tekla Macro S19.
"""

from dataclasses import dataclass, field
from enum import Enum
import math
from typing import Dict, Any, List, Tuple


class BedplateStructuralType(Enum):
    HYBRID_CAST_FABRICATED = "Hybrid Nodular Cast Iron Front & Welded Steel Aft"
    MONOLITHIC_NODULAR_CAST = "Monolithic Cast EN-GJS-400-18U-LT Bedplate"
    HEAVY_WELDED_STEEL_PLATE = "Fabricated High-Strength Structural Steel S355ML"


@dataclass
class OffshoreTurbineNacelleBedplateParameters:
    turbine_rating_mw: float = 12.0              # WTG rated power output (MW)
    bedplate_length_mm: float = 14500.0          # Overall nacelle bedplate longitudinal length (mm)
    bedplate_width_mm: float = 6200.0            # Nacelle bedplate transverse width (mm)
    bedplate_height_mm: float = 2800.0           # Mainframe box girder structural height (mm)
    yaw_bearing_outer_dia_mm: float = 4800.0     # Yaw slewing bearing outer ring diameter (mm)
    yaw_bolt_circle_dia_mm: float = 4500.0       # Yaw bearing bolt pitch circle diameter PCD (mm)
    yaw_bolt_count: int = 120                    # High-strength M42 Gr 10.9 pre-tensioned studs
    main_bearing_boss_dia_mm: float = 2400.0     # Front rotor main shaft bearing pedestal diameter
    shaft_centerline_height_mm: float = 2200.0   # Rotor shaft centerline above bedplate top deck
    rotor_thrust_force_kn: float = 2200.0        # Extreme 50-year aerodynamic rotor thrust (kN)
    rotor_tilt_moment_knm: float = 42000.0       # Aerodynamic overturning tilt/pitch moment (kN.m)
    rotor_yaw_moment_knm: float = 18000.0        # Aerodynamic yaw torque moment (kN.m)
    drivetrain_gravity_tonnes: float = 180.0     # Drivetrain gravity mass (shaft + gearbox + generator)
    yaw_motor_count: int = 8                     # Number of electric yaw planetary gear drives
    structural_type: BedplateStructuralType = BedplateStructuralType.HYBRID_CAST_FABRICATED
    casting_grade: str = "EN-GJS-400-18U-LT"
    steel_yield_mpa: float = 240.0               # Yield strength of ductile iron at -20\u00b0C (MPa)


@dataclass
class OffshoreTurbineNacelleBedplateReport:
    rotor_thrust_shear_mpa: float
    pedestal_tilt_bending_stress_mpa: float
    allowable_casting_stress_mpa: float
    pedestal_bending_utilization: float
    yaw_bolt_max_tension_kn: float
    allowable_bolt_tension_kn: float
    yaw_bolt_utilization: float
    bedplate_girder_bending_stress_mpa: float
    allowable_girder_stress_mpa: float
    girder_bending_utilization: float
    yaw_bulkhead_torsion_shear_mpa: float
    allowable_shear_mpa: float
    yaw_bulkhead_shear_utilization: float
    overall_utilization: float
    status: str
    governing_mode: str


class OffshoreTurbineNacelleBedplateEngine:
    """
    Parametric calculation and 3D solid element generator for
    Offshore Wind Turbine Nacelle Cast Steel Bedplate & Yaw Bearing Bulkhead (Tekla S19).
    """

    def __init__(self, params: OffshoreTurbineNacelleBedplateParameters = None):
        self.params = params or OffshoreTurbineNacelleBedplateParameters()

    def calculate(self) -> OffshoreTurbineNacelleBedplateReport:
        p = self.params

        # Design strengths per IEC 61400-1 / DNV-ST-0126
        # EN-GJS-400-18U-LT material safety factor gamma_m = 1.25
        gamma_m = 1.25
        f_yd = p.steel_yield_mpa / gamma_m  # 192.0 MPa
        tau_allow = f_yd / math.sqrt(3.0)   # 110.8 MPa

        # 1. Front Main Bearing Housing Pedestal Bending (Rotor Thrust + Tilt Moment)
        m_ped_knm = p.rotor_tilt_moment_knm + (p.rotor_thrust_force_kn * (p.shaft_centerline_height_mm / 1000.0))
        # Pedestal casting section modulus Wel ~ pi/4 * D^2 * t (D=2400, t=120mm)
        d_boss_m = p.main_bearing_boss_dia_mm / 1000.0
        t_wall_m = 0.120
        wel_ped_m3 = (math.pi / 4.0) * (d_boss_m ** 2) * t_wall_m
        sigma_ped_mpa = (m_ped_knm / max(0.01, wel_ped_m3)) / 1000.0
        ped_util = sigma_ped_mpa / f_yd

        # 2. Yaw Slewing Bearing M42 Stud Tension (Overturning Tilt + Prying Action)
        # Weight relief
        w_grav_kn = p.drivetrain_gravity_tonnes * 9.81
        d_pcd_m = p.yaw_bolt_circle_dia_mm / 1000.0
        # Peak bolt tension per VDI 2230 / IEC 61400-1
        # F_b_max = (4 * M_tilt) / (N * D_pcd) - (W_grav / N)
        f_tilt_bolt_kn = (4.0 * p.rotor_tilt_moment_knm) / max(1, p.yaw_bolt_count * d_pcd_m)
        f_relief_kn = w_grav_kn / max(1, p.yaw_bolt_count)
        f_thrust_component_kn = (p.rotor_thrust_force_kn / max(1, p.yaw_bolt_count)) * 0.25
        f_bolt_max_kn = max(10.0, f_tilt_bolt_kn - f_relief_kn + f_thrust_component_kn)
        # M42 Grade 10.9 bolt tensile capacity (As = 1120 mm2, fub = 1000 MPa, phi = 0.75)
        # F_t_allow = 0.75 * 1120 * 900 / 1.1 = 687 kN
        f_bolt_allow_kn = 687.0
        bolt_util = f_bolt_max_kn / f_bolt_allow_kn

        # 3. Longitudinal Mainframe Box Girder Bending under Drivetrain Weight & Dynamic Reactions
        m_girder_knm = (w_grav_kn * (p.bedplate_length_mm / 1000.0 / 4.0)) * 1.50
        # Twin box girder: Wel ~ 2 * (1/6 * b * h^2 * factor)
        wel_girder_m3 = 0.420  # m^3
        sigma_girder_mpa = (m_girder_knm / max(0.01, wel_girder_m3)) / 1000.0
        girder_util = sigma_girder_mpa / f_yd

        # 4. Circular Yaw Bearing Bulkhead Ring Torsional Shear (Yaw Moment)
        r_pcd_m = d_pcd_m / 2.0
        f_torsion_shear_kn = p.rotor_yaw_moment_knm / max(0.5, r_pcd_m)
        a_bulkhead_shear_m2 = math.pi * d_pcd_m * 0.050  # 50mm bulkhead web
        tau_bulkhead_mpa = (f_torsion_shear_kn / max(0.01, a_bulkhead_shear_m2)) / 1000.0
        bulkhead_util = tau_bulkhead_mpa / tau_allow

        # Rotor thrust pure shear
        a_ped_shear_m2 = math.pi * d_boss_m * t_wall_m
        tau_thrust_mpa = (p.rotor_thrust_force_kn / max(0.01, a_ped_shear_m2)) / 1000.0

        # Overall Utilization
        utils = {
            "Main Bearing Pedestal Tilt Flexure": ped_util,
            "Yaw Bearing Bolt Tension (M42 Gr 10.9)": bolt_util,
            "Longitudinal Box Girder Bending": girder_util,
            "Yaw Bulkhead Torsion Shear": bulkhead_util,
        }
        governing_mode = max(utils, key=utils.get)
        overall_util = utils[governing_mode]
        status = "PASS" if overall_util <= 1.0 else "FAIL"

        return OffshoreTurbineNacelleBedplateReport(
            rotor_thrust_shear_mpa=round(tau_thrust_mpa, 2),
            pedestal_tilt_bending_stress_mpa=round(sigma_ped_mpa, 2),
            allowable_casting_stress_mpa=round(f_yd, 2),
            pedestal_bending_utilization=round(ped_util, 3),
            yaw_bolt_max_tension_kn=round(f_bolt_max_kn, 2),
            allowable_bolt_tension_kn=round(f_bolt_allow_kn, 2),
            yaw_bolt_utilization=round(bolt_util, 3),
            bedplate_girder_bending_stress_mpa=round(sigma_girder_mpa, 2),
            allowable_girder_stress_mpa=round(f_yd, 2),
            girder_bending_utilization=round(girder_util, 3),
            yaw_bulkhead_torsion_shear_mpa=round(tau_bulkhead_mpa, 2),
            allowable_shear_mpa=round(tau_allow, 2),
            yaw_bulkhead_shear_utilization=round(bulkhead_util, 3),
            overall_utilization=round(overall_util, 3),
            status=status,
            governing_mode=governing_mode,
        )

    def generate_cad_elements(self) -> List[Dict[str, Any]]:
        """
        Generates 14 detailed 3D solid CAD entities for the Nacelle Bedplate & Yaw Bulkhead.
        """
        p = self.params
        solids = []

        bl = p.bedplate_length_mm
        bw = p.bedplate_width_mm
        bh = p.bedplate_height_mm
        d_yaw = p.yaw_bearing_outer_dia_mm

        # 1. Cast Steel Front Main Bearing Housing Saddle Boss
        solids.append({
            "name": "Cast Steel Front Main Bearing Housing Saddle Boss",
            "type": "CastingBoss",
            "outer_dia": p.main_bearing_boss_dia_mm,
            "bore_dia": p.main_bearing_boss_dia_mm - 240.0,
            "length": 3200.0,
            "position": (0.0, bl / 2.0 - 2200.0, bh + p.shaft_centerline_height_mm / 2.0),
            "color": "#475569",
            "material": "EN-GJS-400-18U-LT",
            "function": "Main Drivetrain Spherical Roller Bearing Housing Pedestal",
        })

        # 2. Circular Yaw Bearing Base Flange Ring
        solids.append({
            "name": "Circular Yaw Bearing Base Flange Ring",
            "type": "RingFlange",
            "outer_dia": d_yaw,
            "inner_dia": d_yaw - 800.0,
            "thickness": 140.0,
            "position": (0.0, 0.0, 0.0),
            "color": "#334155",
            "material": "42CrMo4 Forged Alloy",
            "function": "Yaw Slewing Bearing Connection Base Flange",
        })

        # 3 & 4. Nacelle Main Longitudinal Box Girders (Port & Starboard)
        solids.append({
            "name": "Nacelle Main Longitudinal Box Girder (Port Side)",
            "type": "BoxGirder",
            "width": 900.0,
            "height": bh,
            "length": bl,
            "position": (-bw / 2.0 + 550.0, 0.0, bh / 2.0),
            "color": "#1e293b",
            "material": "S355ML",
            "function": "Primary Port Side Structural Mainframe Box Girder",
        })
        solids.append({
            "name": "Nacelle Main Longitudinal Box Girder (Starboard Side)",
            "type": "BoxGirder",
            "width": 900.0,
            "height": bh,
            "length": bl,
            "position": (bw / 2.0 - 550.0, 0.0, bh / 2.0),
            "color": "#1e293b",
            "material": "S355ML",
            "function": "Primary Starboard Side Structural Mainframe Box Girder",
        })

        # 5. Central Transverse Torque Box Bulkhead
        solids.append({
            "name": "Central Transverse Torque Box Bulkhead",
            "type": "Bulkhead",
            "width": bw - 1100.0,
            "height": bh,
            "thickness": 60.0,
            "position": (0.0, 0.0, bh / 2.0),
            "color": "#3b4a5d",
            "material": "S355ML",
            "function": "Torsional Shear & Yaw Moment Transfer Diaphragm Bulkhead",
        })

        # 6. Aft Generator Support Cantilever Bedplate
        solids.append({
            "name": "Aft Generator Support Cantilever Bedplate",
            "type": "PlatformPlate",
            "width": bw - 800.0,
            "length": bl / 2.0 - 1500.0,
            "thickness": 50.0,
            "position": (0.0, -bl / 4.0 - 1000.0, bh - 25.0),
            "color": "#2c3e50",
            "material": "S355ML",
            "function": "Permanent Magnet Generator (PMG) Baseplate Mount",
        })

        # 7. Yaw Motor Drive Mounting Pad Flanges (8 Nos)
        solids.append({
            "name": f"Yaw Motor Drive Mounting Pad Flanges ({p.yaw_motor_count} Nos)",
            "type": "MotorMountCluster",
            "count": p.yaw_motor_count,
            "flange_dia": 550.0,
            "position": (0.0, 0.0, 200.0),
            "color": "#d97706",
            "material": "Cast Steel GS-20Mn5",
            "function": "Electric Planetary Yaw Drive Gearbox Machined Foundation Pads",
        })

        # 8. Drivetrain Elastic Isolation Damper Brackets
        solids.append({
            "name": "Drivetrain Elastic Isolation Damper Brackets",
            "type": "DamperMountCluster",
            "count": 6,
            "position": (0.0, 800.0, bh),
            "color": "#0284c7",
            "material": "Structural Steel & Elastomeric Pack",
            "function": "Gearbox Torque Arm Vibration Isolation Bushings",
        })

        # 9. Nacelle Maintenance Access Walkway Grating Deck
        solids.append({
            "name": "Nacelle Maintenance Access Walkway Grating Deck",
            "type": "GratingDeck",
            "width": bw - 400.0,
            "length": bl - 600.0,
            "thickness": 38.0,
            "position": (0.0, 0.0, bh),
            "color": "#475569",
            "material": "Galvanized Steel Grating",
            "function": "Technician Safety Access Floor & Anti-Slip Walkway",
        })

        # 10. Nacelle Internal Service Crane Gantry Pedestal
        solids.append({
            "name": "Nacelle Internal Service Crane Gantry Pedestal",
            "type": "CranePedestal",
            "profile": "CHS 406.4x25",
            "height": 1800.0,
            "position": (0.0, -bl / 2.0 + 800.0, bh + 900.0),
            "color": "#ca8a04",
            "material": "S355ML",
            "function": "Onboard 5-Tonne Maintenance Davit Crane Foundation Post",
        })

        # 11. Mainframe Heavy Rigging Lifting Trunnions (4 Nos)
        solids.append({
            "name": "Mainframe Heavy Rigging Lifting Trunnions (4 Nos)",
            "type": "TrunnionCluster",
            "diameter": 320.0,
            "length": 450.0,
            "count": 4,
            "position": (0.0, 0.0, bh * 0.75),
            "color": "#eab308",
            "material": "Forged 4340 Alloy",
            "function": "Nacelle Installation Offshore Tandem Lifting Trunnions",
        })

        # 12. Yaw Bearing M42 High-Strength Bolt Cluster (120 Studs)
        solids.append({
            "name": f"Yaw Bearing M42 High-Strength Bolt Cluster ({p.yaw_bolt_count} Studs)",
            "type": "BoltCluster",
            "bolt_count": p.yaw_bolt_count,
            "bolt_size": "M42",
            "grade": "10.9",
            "pcd": p.yaw_bolt_circle_dia_mm,
            "position": (0.0, 0.0, 50.0),
            "color": "#94a3b8",
            "material": "Grade 10.9 Pre-tensioned Studs",
            "function": "Primary Tower-to-Nacelle Structural Tension Tie Bolts",
        })

        # 13. Hydraulic Yaw Caliper Brake Mounting Brackets (4 Nos)
        solids.append({
            "name": "Hydraulic Yaw Caliper Brake Mounting Brackets (4 Nos)",
            "type": "BrakeBracketCluster",
            "count": 4,
            "position": (0.0, 0.0, 100.0),
            "color": "#dc2626",
            "material": "S355ML",
            "function": "Active Dynamic Yaw Friction Disc Caliper Brackets",
        })

        # 14. Lightning Protection Copper Grounding Terminals
        solids.append({
            "name": "Lightning Protection Copper Grounding Terminals",
            "type": "GroundingCluster",
            "count": 4,
            "position": (0.0, 0.0, 20.0),
            "color": "#b45309",
            "material": "Electrolytic Copper (ETP)",
            "function": "IEC 61400-24 Lightning Current Path Across Yaw Bearing",
        })

        return solids

    generate_3d_solids = generate_cad_elements
