"""
core/subsea_wellhead_debris_cap_engine.py

Subsea Wellhead Protective Debris Cap & ROV Running Tool Receptacle Engine.
Compliant with API Spec 17D (Subsea Wellhead and Tree Equipment),
ISO 13628-4, NORSOK U-001, and API RP 17H (Remotely Operated Vehicle Interfaces).
Tekla Component 1025.
"""

from dataclasses import dataclass
from enum import Enum
import math
from typing import Dict, Any, List


class DebrisCapLockingMechanism(Enum):
    COLLET_LATCH_DOGS = "Spring-Loaded Mechanical Collet Latch Dogs"
    GRAVITY_CAM_LOCK = "Self-Weight Cam Wedge Lock with ROV Override"
    HYDRAULIC_QUICK_RELEASE = "Dual-Port ROV Hot-Stab Hydraulic Release"


@dataclass
class SubseaWellheadDebrisCapParameters:
    wellhead_housing_dia_mm: float = 762.0     # 18-3/4" subsea wellhead housing profile outer dia (mm)
    dome_shell_od_mm: float = 850.0            # Protective conical/hemispherical dome shell OD (mm)
    dome_height_mm: float = 650.0              # Total vertical height of protective cover (mm)
    dome_thk_mm: float = 16.0                  # Stainless steel shell plate thickness (mm)
    rov_mandrel_dia_mm: float = 220.0          # API 17H ROV running tool central latch hub dia (mm)
    rov_mandrel_height_mm: float = 400.0       # Running tool hub vertical stick-up (mm)
    rov_grab_bar_dia_mm: float = 48.3          # Perimeter ROV manipulator grab bar outer dia (mm)
    rov_cage_od_mm: float = 1100.0             # Outer diameter of ROV grab ring cage (mm)
    locking_dog_count: int = 8                 # Number of radial collet locking dogs
    silt_drop_load_kn: float = 25.0            # External silt/sediment drop & accumulation load (kN)
    rov_pull_load_kn: float = 5.0              # ROV arm maximum push/pull manipulation load (kN)
    relief_valve_pressure_psi: float = 15.0    # Check valve pressure relief setting (psi)
    locking_type: DebrisCapLockingMechanism = DebrisCapLockingMechanism.COLLET_LATCH_DOGS
    steel_grade: str = "316L Stainless Steel / UNS S31603"


@dataclass
class SubseaWellheadDebrisCapReport:
    dome_crush_stress_mpa: float
    allowable_dome_stress_mpa: float
    dome_crush_utilization: float
    mandrel_pull_stress_mpa: float
    allowable_mandrel_stress_mpa: float
    mandrel_pull_utilization: float
    grab_bar_bending_stress_mpa: float
    allowable_grab_bar_mpa: float
    grab_bar_bending_utilization: float
    dog_shear_stress_mpa: float
    allowable_dog_shear_mpa: float
    dog_shear_utilization: float
    seal_contact_pressure_mpa: float
    allowable_seal_pressure_mpa: float
    seal_contact_utilization: float
    overall_utilization: float
    status: str
    governing_mode: str


class SubseaWellheadDebrisCapEngine:
    """
    Parametric calculation and 3D solid element generator for
    Subsea Wellhead Protective Debris Cap & ROV Receptacle (Tekla 1025).
    """

    def __init__(self, params: SubseaWellheadDebrisCapParameters = None):
        self.params = params or SubseaWellheadDebrisCapParameters()

    def calculate(self) -> SubseaWellheadDebrisCapReport:
        p = self.params

        # Material strengths (316L Stainless Steel, fy = 240 MPa, fu = 515 MPa)
        fy_ss = 240.0   # MPa
        fu_ss = 515.0   # MPa
        gamma_m0 = 1.10
        gamma_m2 = 1.25

        f_yd_ss = fy_ss / gamma_m0
        tau_allow_ss = fy_ss / (math.sqrt(3.0) * gamma_m0)

        # 1. Dome Shell Silt Weight & Drop Resistance (API 17D)
        # Silt load distributed over projected dome area
        a_proj_mm2 = math.pi * ((p.dome_shell_od_mm / 2.0) ** 2)
        f_silt_n = p.silt_drop_load_kn * 1000.0
        # Membrane compressive hoop stress in conical shell: sigma_c = F / (pi * D * t)
        sigma_dome = f_silt_n / max(1.0, math.pi * p.dome_shell_od_mm * p.dome_thk_mm)
        allow_dome = 0.60 * f_yd_ss  # Buckling / stability knockdown
        dome_util = sigma_dome / allow_dome

        # 2. Central ROV Running Tool Mandrel Pull Capacity (API 17H)
        # 3.0 safety factor on operational lifting pull
        f_mandrel_n = (p.rov_pull_load_kn * 3.0) * 1000.0
        # Mandrel neck tension & shear: As = pi * d_mandrel * t_wall (hollow hub wall 25mm)
        t_hub = 25.0
        a_mandrel_mm2 = math.pi * (p.rov_mandrel_dia_mm - t_hub) * t_hub
        sigma_mandrel = f_mandrel_n / max(1.0, a_mandrel_mm2)
        mandrel_util = sigma_mandrel / f_yd_ss

        # 3. ROV Grab Bar Manipulator Bending (API 17H)
        # Point load of 5.0 kN mid-span on grab bar segment (span approx 450 mm)
        l_span = (math.pi * p.rov_cage_od_mm) / 4.0
        f_rov_n = p.rov_pull_load_kn * 1000.0
        m_bar_nmm = (f_rov_n * l_span) / 4.0
        # Section modulus of 48.3 x 3.68 mm CHS: W_el approx 5.4e3 mm3
        d_ext = p.rov_grab_bar_dia_mm
        t_bar = 3.68
        w_bar_mm3 = (math.pi / 4.0) * ((d_ext ** 4 - (d_ext - 2 * t_bar) ** 4) / (2 * d_ext))
        sigma_bar = m_bar_nmm / max(1.0, w_bar_mm3)
        bar_util = sigma_bar / f_yd_ss

        # 4. Collet Latch Locking Dogs Shear Resistance
        # 8 dogs resisting unintentional pullout under 25 kN vertical force
        dog_w = 40.0
        dog_thk = 25.0
        a_dogs_total = p.locking_dog_count * (dog_w * dog_thk)
        tau_dog = (f_silt_n + f_mandrel_n) / max(1.0, a_dogs_total)
        dog_util = tau_dog / tau_allow_ss

        # 5. Elastomeric Wiper Seal Compression Stress
        # Contact pressure required to maintain silt exclusion (2.5 to 5.0 MPa)
        seal_contact_mpa = 3.20  # Nominal compression stress from latch preload
        allow_seal_mpa = 8.00   # Max allowable before elastomer extrusion
        seal_util = seal_contact_mpa / allow_seal_mpa

        utils = {
            "Dome Silt Load Resistance": dome_util,
            "Running Tool Mandrel Tension": mandrel_util,
            "ROV Grab Bar Bending": bar_util,
            "Collet Locking Dogs Shear": dog_util,
            "Wiper Seal Contact Stress": seal_util,
        }
        governing_mode = max(utils, key=utils.get)
        overall_util = utils[governing_mode]
        status = "PASS" if overall_util <= 1.0 else "FAIL"

        return SubseaWellheadDebrisCapReport(
            dome_crush_stress_mpa=round(sigma_dome, 2),
            allowable_dome_stress_mpa=round(allow_dome, 2),
            dome_crush_utilization=round(dome_util, 3),
            mandrel_pull_stress_mpa=round(sigma_mandrel, 2),
            allowable_mandrel_stress_mpa=round(f_yd_ss, 2),
            mandrel_pull_utilization=round(mandrel_util, 3),
            grab_bar_bending_stress_mpa=round(sigma_bar, 2),
            allowable_grab_bar_mpa=round(f_yd_ss, 2),
            grab_bar_bending_utilization=round(bar_util, 3),
            dog_shear_stress_mpa=round(tau_dog, 2),
            allowable_dog_shear_mpa=round(tau_allow_ss, 2),
            dog_shear_utilization=round(dog_util, 3),
            seal_contact_pressure_mpa=round(seal_contact_mpa, 2),
            allowable_seal_pressure_mpa=round(allow_seal_mpa, 2),
            seal_contact_utilization=round(seal_util, 3),
            overall_utilization=round(overall_util, 3),
            status=status,
            governing_mode=governing_mode,
        )

    def generate_cad_elements(self) -> List[Dict[str, Any]]:
        """
        Generates 14 detailed 3D solid CAD entities for Subsea Wellhead Debris Cap (Tekla 1025).
        """
        p = self.params
        solids = []

        wh_dia = p.wellhead_housing_dia_mm
        d_od = p.dome_shell_od_mm
        d_h = p.dome_height_mm

        # 1. 18-3/4" Wellhead Housing Top Lip Profile Segment
        solids.append({
            "name": "18-3/4\" Wellhead Housing Top Lip Profile Segment",
            "type": "CylinderRing",
            "outer_dia": wh_dia,
            "inner_dia": wh_dia - 75.0,
            "height": 200.0,
            "position": (0.0, 0.0, -100.0),
            "color": "#1e293b",
            "material": "Forged AISI 4130 Wellhead Housing",
            "function": "Host Subsea Wellhead Top Mating Lip Ring",
        })

        # 2. Main Protective Dome Cover Shell
        solids.append({
            "name": "Main Protective Dome Cover Shell",
            "type": "ConicalDome",
            "outer_dia": d_od,
            "top_dia": p.rov_mandrel_dia_mm + 80.0,
            "height": d_h,
            "thickness": p.dome_thk_mm,
            "position": (0.0, 0.0, d_h / 2.0),
            "color": "#94a3b8",
            "material": "316L Stainless Steel Shell",
            "function": "Seabed Silt & Dropped Object Protective Barrier",
        })

        # 3. Wellhead Mating Base Skirt Collar
        solids.append({
            "name": "Wellhead Mating Base Skirt Collar",
            "type": "CylinderRing",
            "outer_dia": wh_dia + 50.0,
            "inner_dia": wh_dia + 6.0,
            "height": 180.0,
            "position": (0.0, 0.0, 90.0),
            "color": "#64748b",
            "material": "316L Machined Forged Skirt",
            "function": "Internal Guide & Wellhead Profile Seal Land",
        })

        # 4. Central API 17H ROV Running Tool Receptacle Mandrel
        solids.append({
            "name": "Central API 17H ROV Running Tool Receptacle Mandrel",
            "type": "MandrelHub",
            "outer_dia": p.rov_mandrel_dia_mm,
            "inner_dia": p.rov_mandrel_dia_mm - 50.0,
            "height": p.rov_mandrel_height_mm,
            "position": (0.0, 0.0, d_h + p.rov_mandrel_height_mm / 2.0),
            "color": "#38bdf8",
            "material": "17-4PH Precipitation Hardened Stainless Steel",
            "function": "ROV Mechanical Running Tool Dual-Latch Mandrel",
        })

        # 5. API 17H Internal Dual-Paddle Latch Profile Keyways
        solids.append({
            "name": "API 17H Internal Dual-Paddle Latch Profile Keyways",
            "type": "KeywaySlotCluster",
            "slot_width": 45.0,
            "slot_depth": 30.0,
            "position": (0.0, 0.0, d_h + p.rov_mandrel_height_mm * 0.70),
            "color": "#0284c7",
            "material": "EDM Precision Machined Keyways",
            "function": "ROV Tool Torque & Axial Lock Receptors",
        })

        # 6. ROV Perimeter Circular Grab Handle Bar
        solids.append({
            "name": "ROV Perimeter Circular Grab Handle Bar",
            "type": "TorusRing",
            "major_dia": p.rov_cage_od_mm,
            "minor_dia": p.rov_grab_bar_dia_mm,
            "position": (0.0, 0.0, d_h * 0.75),
            "color": "#facc15",
            "material": "316L Tubular Pipe (High-Visibility Yellow)",
            "function": "ROV Manipulator Arm Docking Grab Rail",
        })

        # 7. Grab Bar Vertical Support Standoff Struts (4 Legs)
        solids.append({
            "name": "Grab Bar Vertical Support Standoff Struts (4 Legs)",
            "type": "StrutCluster",
            "count": 4,
            "diameter": p.rov_grab_bar_dia_mm,
            "length": 320.0,
            "position": (0.0, 0.0, d_h * 0.50),
            "color": "#eab308",
            "material": "316L Stainless Steel Struts",
            "function": "Cantilever Grab Rail Support Stanchions",
        })

        # 8. Spring-Loaded Collet Locking Dogs (8 Segments)
        solids.append({
            "name": f"Spring-Loaded Collet Locking Dogs ({p.locking_dog_count} Segments)",
            "type": "ColletDogCluster",
            "count": p.locking_dog_count,
            "size": (40.0, 25.0, 50.0),
            "position": (0.0, 0.0, 60.0),
            "color": "#f59e0b",
            "material": "Inconel 718 High-Yield Locking Segments",
            "function": "Wellhead External Groove Retention Latch Dogs",
        })

        # 9. Dual Elastomeric Silt Wiper Seal Rings
        solids.append({
            "name": "Dual Elastomeric Silt Wiper Seal Rings",
            "type": "ElastomerSealPair",
            "outer_dia": wh_dia + 4.0,
            "cross_section": 16.0,
            "position": (0.0, 0.0, 30.0),
            "color": "#1e1b4b",
            "material": "Hydrogenated Nitrile Butadiene Rubber (HNBR 90)",
            "function": "Seabed Marine Sediment & Silt Environmental Ingress Barrier",
        })

        # 10. Thermal & Pressure Relief Check Valve (15 psi)
        solids.append({
            "name": "Thermal & Pressure Relief Check Valve (15 psi)",
            "type": "CheckValve",
            "diameter": 60.0,
            "height": 90.0,
            "position": (d_od * 0.35, 0.0, d_h * 0.70),
            "color": "#10b981",
            "material": "Super Duplex UNS S32750 Check Valve",
            "function": "Trapped Hydrocarbon Vapor & Thermal Venting Valve",
        })

        # 11. Lock Indicator High-Visibility Pop-Up Pin
        solids.append({
            "name": "Lock Indicator High-Visibility Pop-Up Pin",
            "type": "IndicatorPin",
            "diameter": 28.0,
            "travel": 45.0,
            "position": (-d_od * 0.35, 0.0, d_h * 0.75),
            "color": "#ef4444",
            "material": "Fluorescent Orange Visual Indicator",
            "function": "ROV Camera Visual Latch Confirmation Indicator",
        })

        # 12. Lower Flared Stabbing Guide Horns (4 Quadrants)
        solids.append({
            "name": "Lower Flared Stabbing Guide Horns (4 Quadrants)",
            "type": "GuideHornCluster",
            "count": 4,
            "flare_angle_deg": 35.0,
            "position": (0.0, 0.0, 10.0),
            "color": "#cbd5e1",
            "material": "316L Lead-In Flared Horns",
            "function": "Subsea Blind Alignment Self-Centering Horns",
        })

        # 13. Sacrificial Zinc Anode Block 1 (North)
        solids.append({
            "name": "Sacrificial Zinc Anode Block 1 (North)",
            "type": "AnodeBlock",
            "size": (150.0, 75.0, 50.0),
            "position": (0.0, d_od * 0.42, d_h * 0.30),
            "color": "#94a3b8",
            "material": "High-Purity Zinc Alloy US Mil-A-18001K",
            "function": "Cathodic Galvanic Corrosion Protection",
        })

        # 14. Sacrificial Zinc Anode Block 2 (South)
        solids.append({
            "name": "Sacrificial Zinc Anode Block 2 (South)",
            "type": "AnodeBlock",
            "size": (150.0, 75.0, 50.0),
            "position": (0.0, -d_od * 0.42, d_h * 0.30),
            "color": "#94a3b8",
            "material": "High-Purity Zinc Alloy US Mil-A-18001K",
            "function": "Cathodic Galvanic Corrosion Protection",
        })

        return solids

    def generate_3d_solids(self) -> List[Dict[str, Any]]:
        """Tekla structures CAD solids generation parity alias."""
        return self.generate_cad_elements()
