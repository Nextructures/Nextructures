"""
core/subsea_rov_rotary_actuator_bucket_engine.py

Subsea Flowline ROV Direct-Drive Rotary Valve Actuator Interface Receptacle Engine.
Compliant with API Spec 17D, ISO 13628-8 (Remotely Operated Vehicle Interfaces on Subsea Production Systems),
and API RP 17H Class 1-4 Rotary Torque Interfaces.
Tekla Component 1023.
"""

from dataclasses import dataclass
from enum import Enum
import math
from typing import Dict, Any, List


class RovInterfaceClass(Enum):
    API_17H_CLASS_4 = "API 17H Class 4 (2,711 N.m Breakout Torque)"
    API_17H_CLASS_3 = "API 17H Class 3 (1,355 N.m Standard Torque)"
    API_17H_CLASS_5 = "API 17H Class 5 (6,779 N.m High Torque)"


@dataclass
class SubseaRovRotaryActuatorBucketParameters:
    interface_class: RovInterfaceClass = RovInterfaceClass.API_17H_CLASS_4
    funnel_outer_dia_mm: float = 380.0          # Entry conical bucket opening outer diameter (mm)
    funnel_length_mm: float = 420.0             # Axial length of alignment receptacle (mm)
    funnel_thk_mm: float = 12.0                 # Conical bucket shell wall thickness (mm)
    drive_stem_dia_mm: float = 38.1             # Central splined drive shaft stem diameter (mm, 1.5")
    drive_stem_length_mm: float = 280.0         # Central drive stem axial length (mm)
    max_breakout_torque_nm: float = 2711.0      # Maximum design ROV breakout torque (N.m per API 17H Class 4)
    torque_reaction_key_width_mm: float = 38.0  # Dual reaction torque latch key width (mm)
    torque_reaction_key_depth_mm: float = 30.0  # Key radial engagement depth (mm)
    torque_reaction_pcd_mm: float = 280.0       # Pitch diameter of reaction latch key dogs (mm)
    rov_arm_push_pull_force_kn: float = 4.5     # ROV docking arm push/pull axial force (kN)
    mounting_flange_dia_mm: float = 420.0       # Rear mounting baseplate flange outer diameter (mm)
    mounting_flange_thk_mm: float = 32.0        # Mounting baseplate thickness (mm)
    mounting_bolt_count: int = 8                # Number of valve bonnet mounting bolts
    mounting_bolt_pcd_mm: float = 360.0         # Bolt pitch circle diameter (mm)
    mounting_bolt_dia_mm: float = 20.0          # Mounting stud bolt diameter (M20 mm)
    steel_grade: str = "Super Duplex UNS S32750 / 316L"


@dataclass
class SubseaRovRotaryActuatorBucketReport:
    total_receptacle_mass_kg: float
    drive_stem_torsion_shear_mpa: float
    allowable_stem_shear_mpa: float
    stem_torsion_utilization: float
    reaction_key_shear_stress_mpa: float
    allowable_key_shear_mpa: float
    key_shear_utilization: float
    reaction_key_bearing_stress_mpa: float
    allowable_key_bearing_mpa: float
    key_bearing_utilization: float
    flange_bolt_shear_stress_mpa: float
    allowable_bolt_shear_mpa: float
    bolt_shear_utilization: float
    funnel_hoop_stress_mpa: float
    funnel_hoop_utilization: float
    overall_utilization: float
    status: str
    governing_mode: str

    @property
    def max_utilization(self) -> float:
        return self.overall_utilization


class SubseaRovRotaryActuatorBucketEngine:
    """
    Parametric calculation and 3D solid element generator for
    Subsea Flowline ROV Direct-Drive Rotary Valve Actuator Bucket (Tekla 1023).
    """

    def __init__(self, params: SubseaRovRotaryActuatorBucketParameters = None):
        self.params = params or SubseaRovRotaryActuatorBucketParameters()

    def calculate(self) -> SubseaRovRotaryActuatorBucketReport:
        p = self.params

        # 1. Component Mass Estimation
        rho_steel = 7850.0  # kg/m^3
        # Funnel cone volume
        r_outer = p.funnel_outer_dia_mm / 2000.0
        r_inner = (p.funnel_outer_dia_mm - 2 * p.funnel_thk_mm) / 2000.0
        funnel_vol = math.pi * (r_outer**2 - r_inner**2) * (p.funnel_length_mm / 1000.0)
        # Mounting flange volume
        flange_vol = math.pi * (p.mounting_flange_dia_mm / 2000.0)**2 * (p.mounting_flange_thk_mm / 1000.0)
        # Drive stem volume
        stem_vol = math.pi * (p.drive_stem_dia_mm / 2000.0)**2 * (p.drive_stem_length_mm / 1000.0)
        total_steel_vol = funnel_vol + flange_vol + stem_vol + 0.003  # + handles and keys
        total_receptacle_mass_kg = total_steel_vol * rho_steel + 12.0  # bolts, dial, anodes

        # 2. Central Drive Stem Torsional Shear Stress (API Spec 17D / ASME B31.3)
        # Tau = 16 * T / (pi * d^3)
        t_n_mm = p.max_breakout_torque_nm * 1000.0
        d_stem = p.drive_stem_dia_mm
        tau_stem = (16.0 * t_n_mm) / (math.pi * d_stem**3)

        # Allowable shear stress per Von Mises for Inconel 718 / 17-4PH stem (Fy = 1030 MPa, Tau_y = 1030 / sqrt(3) = 594.7 MPa)
        # Safety factor 1.50 per API Spec 17D: allowable = 594.7 / 1.50 = 396.4 MPa
        allowable_stem_shear = 1030.0 / (math.sqrt(3.0) * 1.50)
        stem_torsion_utilization = tau_stem / allowable_stem_shear

        # 3. Dual Reaction Torque Latch Keys Shear & Bearing Stress (API RP 17H Section 7)
        # Reaction torque is shared equally between 2 keys on reaction PCD
        # F_key = T / (2 * (PCD / 2)) = T / PCD
        r_pcd_mm = p.torque_reaction_pcd_mm / 2.0
        f_reaction_per_key_n = (t_n_mm / 2.0) / max(1.0, r_pcd_mm)

        # Shear area of key: width * length (assume key length approx 65mm)
        key_len_mm = 65.0
        area_key_shear = p.torque_reaction_key_width_mm * key_len_mm
        tau_key = f_reaction_per_key_n / max(1.0, area_key_shear)
        allowable_key_shear = 450.0 / (math.sqrt(3.0) * 1.50)  # 316L / UNS S31803
        key_shear_utilization = tau_key / allowable_key_shear

        # Bearing area of key: depth * length
        area_key_bearing = p.torque_reaction_key_depth_mm * key_len_mm
        sigma_bearing_key = f_reaction_per_key_n / max(1.0, area_key_bearing)
        allowable_key_bearing = 450.0 / 1.25  # 360 MPa allowable bearing
        key_bearing_utilization = sigma_bearing_key / allowable_key_bearing

        # 4. Mounting Baseplate Flange Bolt Group Reaction Shear Stress
        # Reaction moment produces circumferential shear in the N bolts: F_bolt = T / (N * (PCD/2))
        r_bolt_pcd_mm = p.mounting_bolt_pcd_mm / 2.0
        f_shear_per_bolt_n = t_n_mm / (p.mounting_bolt_count * r_bolt_pcd_mm)
        area_bolt_tensile = (math.pi / 4.0) * (p.mounting_bolt_dia_mm * 0.85)**2
        tau_bolt = f_shear_per_bolt_n / max(1.0, area_bolt_tensile)
        allowable_bolt_shear = 640.0 / (math.sqrt(3.0) * 1.50)  # Gr 8.8 / ISO 3506 A4-80
        bolt_shear_utilization = tau_bolt / allowable_bolt_shear

        # 5. Entry Funnel Bucket Hoop Stress under ROV Docking Impact
        # Internal radial force from push-pull and alignment wedging: F_rad = F_push * tan(15 deg)
        f_radial_n = (p.rov_arm_push_pull_force_kn * 1000.0) * math.tan(math.radians(15.0))
        sigma_funnel_hoop = (f_radial_n * (p.funnel_outer_dia_mm / 2.0)) / (p.funnel_thk_mm * p.funnel_length_mm)
        allowable_funnel_hoop = 316.0 / 1.50  # 210 MPa
        funnel_hoop_utilization = sigma_funnel_hoop / allowable_funnel_hoop

        # 6. Governing Utilization & Status
        utils = {
            "Drive Stem Torsional Shear (1.5\")": stem_torsion_utilization,
            "Reaction Latch Key Shear": key_shear_utilization,
            "Reaction Latch Key Bearing": key_bearing_utilization,
            "Mounting Flange Bolt Group Shear": bolt_shear_utilization,
            "Conical Bucket Docking Hoop Stress": funnel_hoop_utilization,
        }
        governing_mode = max(utils, key=utils.get)
        overall_utilization = utils[governing_mode]
        status = "PASS" if overall_utilization <= 1.0 else "FAIL"

        return SubseaRovRotaryActuatorBucketReport(
            total_receptacle_mass_kg=round(total_receptacle_mass_kg, 1),
            drive_stem_torsion_shear_mpa=round(tau_stem, 2),
            allowable_stem_shear_mpa=round(allowable_stem_shear, 2),
            stem_torsion_utilization=round(stem_torsion_utilization, 3),
            reaction_key_shear_stress_mpa=round(tau_key, 2),
            allowable_key_shear_mpa=round(allowable_key_shear, 2),
            key_shear_utilization=round(key_shear_utilization, 3),
            reaction_key_bearing_stress_mpa=round(sigma_bearing_key, 2),
            allowable_key_bearing_mpa=round(allowable_key_bearing, 2),
            key_bearing_utilization=round(key_bearing_utilization, 3),
            flange_bolt_shear_stress_mpa=round(tau_bolt, 2),
            allowable_bolt_shear_mpa=round(allowable_bolt_shear, 2),
            bolt_shear_utilization=round(bolt_shear_utilization, 3),
            funnel_hoop_stress_mpa=round(sigma_funnel_hoop, 2),
            funnel_hoop_utilization=round(funnel_hoop_utilization, 3),
            overall_utilization=round(overall_utilization, 3),
            status=status,
            governing_mode=governing_mode,
        )

    def generate_cad_elements(self) -> List[Dict[str, Any]]:
        """
        Generates 14 parametric 3D CAD solid elements representing the
        Subsea Flowline ROV Direct-Drive Rotary Valve Actuator Bucket (Tekla 1023).
        """
        p = self.params
        solids: List[Dict[str, Any]] = []

        fod = p.funnel_outer_dia_mm
        flen = p.funnel_length_mm
        sdia = p.drive_stem_dia_mm
        slen = p.drive_stem_length_mm
        mfdia = p.mounting_flange_dia_mm
        mfthk = p.mounting_flange_thk_mm

        # 1. Conical ROV Tool Docking Entry Funnel Bucket (Dia 380mm)
        solids.append({
            "name": "Conical ROV Tool Docking Entry Funnel Bucket",
            "type": "EntryFunnel",
            "outer_dia": fod,
            "inner_dia": fod - 2.0 * p.funnel_thk_mm,
            "length": flen * 0.55,
            "position": (0.0, 0.0, flen * 0.25),
            "color": "#f59e0b",
            "material": "High-Visibility Safety Painted 316L Bucket",
            "function": "API 17H Class 4 ROV Torque Tool Guide Funnel",
        })

        # 2. Cylindrical Tool Guide Alignment Barrel Housing
        solids.append({
            "name": "Cylindrical Tool Guide Alignment Barrel Housing",
            "type": "AlignmentBarrel",
            "outer_dia": fod * 0.78,
            "inner_dia": fod * 0.78 - 2.0 * p.funnel_thk_mm,
            "length": flen * 0.45,
            "position": (0.0, 0.0, -flen * 0.20),
            "color": "#0ea5e9",
            "material": p.steel_grade,
            "function": "Precision Alignment Barrel for Torque Reaction Probe",
        })

        # 3. API 17H Internal Port Reaction Torque Latch Key Dog
        solids.append({
            "name": "API 17H Internal Port Reaction Torque Latch Key Dog",
            "type": "TorqueReactionKey",
            "size": (p.torque_reaction_key_width_mm, p.torque_reaction_key_depth_mm, 65.0),
            "position": (-p.torque_reaction_pcd_mm / 2.0, 0.0, -flen * 0.15),
            "color": "#ef4444",
            "material": "Hardened Super Duplex Reaction Key Dog",
            "function": "Port 180-Deg Torque Reaction Tool Anti-Rotation Lock",
        })

        # 4. API 17H Internal Starboard Reaction Torque Latch Key Dog
        solids.append({
            "name": "API 17H Internal Starboard Reaction Torque Latch Key Dog",
            "type": "TorqueReactionKey",
            "size": (p.torque_reaction_key_width_mm, p.torque_reaction_key_depth_mm, 65.0),
            "position": (p.torque_reaction_pcd_mm / 2.0, 0.0, -flen * 0.15),
            "color": "#ef4444",
            "material": "Hardened Super Duplex Reaction Key Dog",
            "function": "Starboard 180-Deg Torque Reaction Tool Anti-Rotation Lock",
        })

        # 5. Central High-Strength Splined Drive Shaft Stem (Dia 38.1mm)
        solids.append({
            "name": "Central High-Strength Splined Drive Shaft Stem",
            "type": "DriveStem",
            "diameter": sdia,
            "length": slen,
            "position": (0.0, 0.0, -slen * 0.10),
            "color": "#38bdf8",
            "material": "Inconel 718 / 17-4PH High-Torque Splined Shaft",
            "function": "Direct Rotary Torque Transmission to Valve Gearbox",
        })

        # 6. Mechanical Position Indicator Rotating Bevel Pointer
        solids.append({
            "name": "Mechanical Position Indicator Rotating Bevel Pointer",
            "type": "PositionPointer",
            "size": (120.0, 30.0, 15.0),
            "position": (0.0, 0.0, flen * 0.05),
            "color": "#22c55e",
            "material": "Fluorescent Green High-Visibility Mechanical Arrow",
            "function": "Direct Visual 90-Deg Open/Closed Actuator Position Pointer",
        })

        # 7. High-Visibility Fluorescent Open/Close Mechanical Dial Plate
        solids.append({
            "name": "High-Visibility Fluorescent Open/Close Mechanical Dial Plate",
            "type": "DialPlate",
            "outer_dia": 240.0,
            "thickness": 8.0,
            "position": (0.0, 0.0, flen * 0.04),
            "color": "#f8fafc",
            "material": "Engraved Anodized White Dial with Black Graduations",
            "function": "Subsea ROV Camera Visual Scale (0-100% Stroke Indicator)",
        })

        # 8. Rear Heavy Valve Body Mounting Flange (Dia 420x32mm)
        solids.append({
            "name": "Rear Heavy Valve Body Mounting Flange",
            "type": "MountingFlange",
            "diameter": mfdia,
            "thickness": mfthk,
            "position": (0.0, 0.0, -flen / 2.0 - mfthk / 2.0),
            "color": "#0284c7",
            "material": "Forged S355ML Heavy Mounting Baseplate",
            "function": "Bolted Valve Bonnet Support Bracket Interface",
        })

        # 9. Mounting Flange Stud Bolt Circle Array (8x M20)
        solids.append({
            "name": "Mounting Flange Stud Bolt Circle Array",
            "type": "BoltArray",
            "bolt_count": p.mounting_bolt_count,
            "bolt_dia": p.mounting_bolt_dia_mm,
            "pcd": p.mounting_bolt_pcd_mm,
            "position": (0.0, 0.0, -flen / 2.0 - mfthk / 2.0),
            "color": "#cbd5e1",
            "material": "Super Duplex Preloaded Stud Bolts & Nuts",
            "function": "Bolt Circle Fastening Receptacle to Valve Bonnet",
        })

        # 10. Dual Side ROV Manipulator Docking Grab Bar Handles (Dia 38.1mm)
        solids.append({
            "name": "Dual Side ROV Manipulator Docking Grab Bar Handles",
            "type": "RovGrabHandles",
            "diameter": 38.1,
            "length": 350.0,
            "positions": [
                (-fod * 0.70, 0.0, 0.0),
                (fod * 0.70, 0.0, 0.0),
            ],
            "color": "#eab308",
            "material": "API 17H Standardized T-Bar ROV Docking Handle Rails",
            "function": "ROV Robotic Arm Reaction Holding Anchor Bar",
        })

        # 11. Protective Heavy Tubular Debris Nose Sleeve
        solids.append({
            "name": "Protective Heavy Tubular Debris Nose Sleeve",
            "type": "DebrisNoseSleeve",
            "diameter": sdia + 25.0,
            "length": 80.0,
            "position": (0.0, 0.0, -slen * 0.35),
            "color": "#64748b",
            "material": "Delrin 500 Polymer / 316L Debris Protection Shroud",
            "function": "Stem Marine Growth Ingress Barrier & Wiper Sleeve",
        })

        # 12. Dual Viton Wiper & Exclusion Pressure Seal O-Rings
        solids.append({
            "name": "Dual Viton Wiper & Exclusion Pressure Seal O-Rings",
            "type": "ElastomericSeals",
            "diameter": sdia + 8.0,
            "thickness": 6.5,
            "positions": [
                (0.0, 0.0, -flen * 0.35),
                (0.0, 0.0, -flen * 0.40),
            ],
            "color": "#1e293b",
            "material": "Fluoroelastomer Viton 90 Duro O-Rings with Backup Rings",
            "function": "Seawater & Silt Ingress Barrier into Valve Stem Gearbox",
        })

        # 13. Cathodic Bonding Copper Grounding Jumper Strap
        solids.append({
            "name": "Cathodic Bonding Copper Grounding Jumper Strap",
            "type": "BondingStrap",
            "size": (250.0, 35.0, 8.0),
            "position": (0.0, -fod * 0.55, -flen * 0.25),
            "color": "#b45309",
            "material": "High-Conductivity Braided Copper Bonding Jumper",
            "function": "Cathodic Continuity Bond to Host Flowline Piping Skid",
        })

        # 14. Sacrificial Zinc Anode Ring Disc
        solids.append({
            "name": "Sacrificial Zinc Anode Ring Disc",
            "type": "AnodeDisc",
            "outer_dia": fod * 0.90,
            "inner_dia": fod * 0.70,
            "thickness": 45.0,
            "position": (0.0, 0.0, flen * 0.45),
            "color": "#94a3b8",
            "material": "US Mil-A-18001K High-Purity Zinc Anode Alloy",
            "function": "Cathodic Protection for Actuator Receptacle Assembly",
        })

        return solids

    def generate_3d_solids(self) -> List[Dict[str, Any]]:
        """Tekla structures CAD solids generation parity alias."""
        return self.generate_cad_elements()
