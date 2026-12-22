"""
core/subsea_mudmat_ballast_tray_engine.py

Subsea Mudmat Ballast Tray & Clump Weight Receptacle Engine.
Compliant with DNV-ST-F101 (Submarine Pipeline Systems),
ISO 13628-15 (Subsea Structures and Manifolds),
DNV-RP-C205 (Environmental Conditions and Environmental Loads), and API RP 2SK.
Tekla Component 1028.
"""

from dataclasses import dataclass, field
from enum import Enum
import math
from typing import Dict, Any, List, Tuple


class BallastMaterialType(Enum):
    HEMATITE_CONCRETE = "High-Density Hematite Concrete (3800 kg/m\u00b3)"
    CAST_IRON_BLOCKS = "Cast Iron Alloy Ingot Blocks (7200 kg/m\u00b3)"
    MAGNETITE_COMPOSITE = "Magnetite Slurry Composite (3200 kg/m\u00b3)"


@dataclass
class SubseaMudmatBallastTrayParameters:
    mudmat_length_mm: float = 7500.0             # Mudmat structural frame length (mm)
    mudmat_width_mm: float = 4500.0              # Mudmat structural frame width (mm)
    tray_depth_mm: float = 650.0                 # Ballast tray pocket depth (mm)
    tray_pocket_count_x: int = 2                 # Pockets along length
    tray_pocket_count_y: int = 2                 # Pockets along width (Total 4 pockets)
    clump_mass_per_pocket_tonnes: float = 12.5   # Individual modular clump weight mass (tonnes)
    perimeter_beam_profile: str = "HE 320 B"     # Heavy H-beam perimeter grillage profile
    floor_plate_thk_mm: float = 25.0             # Perforated tray floor plate thickness (mm)
    drainage_perforation_ratio: float = 0.15     # Seabed pore-pressure relief perforation ratio
    seabed_sliding_friction_coeff: float = 0.35  # Interface friction coefficient on seabed soil
    seabed_undrained_shear_su_kpa: float = 28.0  # Seabed cohesive undrained shear strength (kPa)
    horizontal_piping_thrust_kn: float = 280.0   # Operational pipeline expansion thrust (kN)
    wave_current_seabed_drag_kn: float = 95.0    # Extreme wave/current hydrodynamic drag (kN)
    ballast_type: BallastMaterialType = BallastMaterialType.HEMATITE_CONCRETE
    steel_grade: str = "S355ML"


@dataclass
class SubseaMudmatBallastTrayReport:
    total_ballast_mass_tonnes: float
    total_submerged_weight_kn: float
    geotechnical_sliding_capacity_kn: float
    applied_horizontal_shear_kn: float
    sliding_factor_of_safety: float
    sliding_utilization: float
    mudmat_bearing_pressure_kpa: float
    allowable_bearing_kpa: float
    bearing_utilization: float
    tray_floor_bending_stress_mpa: float
    allowable_floor_stress_mpa: float
    tray_floor_utilization: float
    perimeter_beam_bending_stress_mpa: float
    allowable_beam_stress_mpa: float
    perimeter_beam_utilization: float
    overall_utilization: float
    status: str
    governing_mode: str


class SubseaMudmatBallastTrayEngine:
    """
    Parametric calculation and 3D solid element generator for
    Subsea Mudmat Ballast Tray & Clump Weight Receptacle (Tekla 1028).
    """

    def __init__(self, params: SubseaMudmatBallastTrayParameters = None):
        self.params = params or SubseaMudmatBallastTrayParameters()

    def calculate(self) -> SubseaMudmatBallastTrayReport:
        p = self.params

        # Material strengths (S355ML)
        fy = 355.0  # MPa
        gamma_m0 = 1.05
        f_yd = fy / gamma_m0  # 338.1 MPa

        # 1. Total Ballast & Submerged Gravity Weight
        tot_pockets = p.tray_pocket_count_x * p.tray_pocket_count_y
        tot_ballast_tonnes = tot_pockets * p.clump_mass_per_pocket_tonnes
        steel_mass_est_tonnes = (p.mudmat_length_mm * p.mudmat_width_mm * 1e-6) * 0.150 * 7.85  # ~150 kg/m2 steel
        tot_dry_mass_tonnes = tot_ballast_tonnes + steel_mass_est_tonnes

        # Density of ballast
        rho_ballast = 3800.0 if p.ballast_type == BallastMaterialType.HEMATITE_CONCRETE else (
            7200.0 if p.ballast_type == BallastMaterialType.CAST_IRON_BLOCKS else 3200.0
        )
        rho_sw = 1025.0  # kg/m3 seawater
        buoyancy_factor_ballast = 1.0 - (rho_sw / rho_ballast)
        buoyancy_factor_steel = 1.0 - (rho_sw / 7850.0)

        w_submerged_ballast_kn = tot_ballast_tonnes * 9.81 * buoyancy_factor_ballast
        w_submerged_steel_kn = steel_mass_est_tonnes * 9.81 * buoyancy_factor_steel
        w_submerged_tot_kn = w_submerged_ballast_kn + w_submerged_steel_kn

        # 2. Geotechnical Sliding Stability (DNV-RP-C205 / API RP 2SK)
        mat_area_m2 = (p.mudmat_length_mm / 1000.0) * (p.mudmat_width_mm / 1000.0)
        h_applied_kn = p.horizontal_piping_thrust_kn + p.wave_current_seabed_drag_kn

        # Sliding resistance: frictional component + mud skirt adhesion
        r_fric_kn = w_submerged_tot_kn * p.seabed_sliding_friction_coeff
        alpha_adhesion = 0.65  # Soil adhesion factor
        r_cohesion_kn = mat_area_m2 * p.seabed_undrained_shear_su_kpa * alpha_adhesion
        h_capacity_kn = r_fric_kn + r_cohesion_kn

        fos_sliding = h_capacity_kn / max(1.0, h_applied_kn)
        sliding_util = 1.50 / max(0.01, fos_sliding)  # Required FOS >= 1.50

        # 3. Mudmat Seabed Bearing Capacity
        q_bearing_kpa = w_submerged_tot_kn / max(1.0, mat_area_m2)
        q_allow_kpa = 5.14 * p.seabed_undrained_shear_su_kpa / 2.0  # FOS = 2.0 bearing capacity
        bearing_util = q_bearing_kpa / max(1.0, q_allow_kpa)

        # 4. Ballast Tray Floor Plate Bending
        pocket_l_m = (p.mudmat_length_mm / 1000.0) / p.tray_pocket_count_x
        pocket_w_m = (p.mudmat_width_mm / 1000.0) / p.tray_pocket_count_y
        span_plate_m = min(pocket_l_m, pocket_w_m)

        # Submerged weight pressure per pocket floor plate
        pocket_area_m2 = pocket_l_m * pocket_w_m
        q_plate_kpa = (p.clump_mass_per_pocket_tonnes * 9.81 * buoyancy_factor_ballast) / max(0.1, pocket_area_m2)
        # Bending moment with perforation stress concentration factor (1.25x)
        m_plate_knm = (q_plate_kpa * (span_plate_m ** 2) / 8.0) * 1.25
        w_plate_mm3 = (1000.0 * (p.floor_plate_thk_mm ** 2)) / 6.0
        sigma_floor = (m_plate_knm * 1e6) / max(1.0, w_plate_mm3)
        floor_util = sigma_floor / f_yd

        # 5. Perimeter Grillage HE 320 B Beam Bending
        # Shared load on longitudinal perimeter beam
        w_beam_kn_m = (w_submerged_tot_kn / 2.0) / max(1.0, (p.mudmat_length_mm / 1000.0))
        span_beam_m = (p.mudmat_length_mm / 1000.0) / 2.0  # Intermediate transverse support
        m_beam_knm = (w_beam_kn_m * (span_beam_m ** 2)) / 8.0
        # HE 320 B: Wel = 1930 cm3 = 1,930,000 mm3
        w_beam_mm3 = 1930000.0
        sigma_beam = (m_beam_knm * 1e6) / w_beam_mm3
        beam_util = sigma_beam / f_yd

        # Overall Utilization
        utils = {
            "Geotechnical Sliding (FOS 1.5)": sliding_util,
            "Seabed Bearing Pressure": bearing_util,
            "Tray Floor Plate Bending": floor_util,
            "Grillage Perimeter Beam Flexure": beam_util,
        }
        governing_mode = max(utils, key=utils.get)
        overall_util = utils[governing_mode]
        status = "PASS" if overall_util <= 1.0 else "FAIL"

        return SubseaMudmatBallastTrayReport(
            total_ballast_mass_tonnes=round(tot_ballast_tonnes, 2),
            total_submerged_weight_kn=round(w_submerged_tot_kn, 2),
            geotechnical_sliding_capacity_kn=round(h_capacity_kn, 2),
            applied_horizontal_shear_kn=round(h_applied_kn, 2),
            sliding_factor_of_safety=round(fos_sliding, 3),
            sliding_utilization=round(sliding_util, 3),
            mudmat_bearing_pressure_kpa=round(q_bearing_kpa, 2),
            allowable_bearing_kpa=round(q_allow_kpa, 2),
            bearing_utilization=round(bearing_util, 3),
            tray_floor_bending_stress_mpa=round(sigma_floor, 2),
            allowable_floor_stress_mpa=round(f_yd, 2),
            tray_floor_utilization=round(floor_util, 3),
            perimeter_beam_bending_stress_mpa=round(sigma_beam, 2),
            allowable_beam_stress_mpa=round(f_yd, 2),
            perimeter_beam_utilization=round(beam_util, 3),
            overall_utilization=round(overall_util, 3),
            status=status,
            governing_mode=governing_mode,
        )

    def generate_cad_elements(self) -> List[Dict[str, Any]]:
        """
        Generates 14 detailed 3D solid CAD entities for the Mudmat Ballast Tray.
        """
        p = self.params
        solids = []

        ml = p.mudmat_length_mm
        mw = p.mudmat_width_mm
        td = p.tray_depth_mm

        # 1 & 2. Longitudinal Perimeter Grillage Beams (Left & Right)
        solids.append({
            "name": "Mudmat Main Grillage Perimeter Beam (Longitudinal Left)",
            "type": "IBeam",
            "profile": p.perimeter_beam_profile,
            "length": ml,
            "position": (-mw / 2.0 + 160.0, 0.0, 160.0),
            "color": "#334155",
            "material": "S355ML",
            "function": "Primary Mudmat Longitudinal Structural Beam Left",
        })
        solids.append({
            "name": "Mudmat Main Grillage Perimeter Beam (Longitudinal Right)",
            "type": "IBeam",
            "profile": p.perimeter_beam_profile,
            "length": ml,
            "position": (mw / 2.0 - 160.0, 0.0, 160.0),
            "color": "#334155",
            "material": "S355ML",
            "function": "Primary Mudmat Longitudinal Structural Beam Right",
        })

        # 3 & 4. Transverse Perimeter End Beams (Front & Aft)
        solids.append({
            "name": "Mudmat Transverse End Beam (Front)",
            "type": "IBeam",
            "profile": p.perimeter_beam_profile,
            "length": mw,
            "position": (0.0, ml / 2.0 - 160.0, 160.0),
            "color": "#475569",
            "material": "S355ML",
            "function": "Primary Mudmat Transverse Boundary Beam Front",
        })
        solids.append({
            "name": "Mudmat Transverse End Beam (Aft)",
            "type": "IBeam",
            "profile": p.perimeter_beam_profile,
            "length": mw,
            "position": (0.0, -ml / 2.0 + 160.0, 160.0),
            "color": "#475569",
            "material": "S355ML",
            "function": "Primary Mudmat Transverse Boundary Beam Aft",
        })

        # 5. Central Division Cruciform Stiffener Beam
        solids.append({
            "name": "Central Division Cruciform Stiffener Beam",
            "type": "CrossGirder",
            "profile": "HE 280 B",
            "length_x": mw - 320.0,
            "length_y": ml - 320.0,
            "position": (0.0, 0.0, 140.0),
            "color": "#64748b",
            "material": "S355ML",
            "function": "Ballast Tray Division & Load Transfer Cruciform Girder",
        })

        # 6. Perforated Ballast Tray Bottom Floor Plate
        solids.append({
            "name": "Perforated Ballast Tray Bottom Floor Plate",
            "type": "PerforatedPlate",
            "length": ml - 300.0,
            "width": mw - 300.0,
            "thickness": p.floor_plate_thk_mm,
            "perforation_ratio": p.drainage_perforation_ratio,
            "position": (0.0, 0.0, p.floor_plate_thk_mm / 2.0),
            "color": "#2a3749",
            "material": "S355ML",
            "function": "Ballast Block Support Plate with Pore-Pressure Vents",
        })

        # 7-10. Modular High-Density Clump Weight Blocks (4 Pockets)
        pocket_dx = (ml - 500.0) / 4.0
        pocket_dy = (mw - 500.0) / 4.0
        bw_l = (ml - 700.0) / 2.0
        bw_w = (mw - 700.0) / 2.0

        pockets = [
            ("NW", -pocket_dy, pocket_dx),
            ("NE", pocket_dy, pocket_dx),
            ("SW", -pocket_dy, -pocket_dx),
            ("SE", pocket_dy, -pocket_dx),
        ]
        for p_name, px, py in pockets:
            solids.append({
                "name": f"Modular High-Density Clump Weight Block ({p_name})",
                "type": "ClumpBlock",
                "length": bw_l,
                "width": bw_w,
                "height": td - 50.0,
                "mass_tonnes": p.clump_mass_per_pocket_tonnes,
                "position": (px, py, p.floor_plate_thk_mm + td / 2.0),
                "color": "#78716c",
                "material": "High-Density Hematite Concrete",
                "function": f"Subsea Geotechnical Gravity Ballast Block {p_name}",
            })

        # 11. Corner Ballast Guide Horns & ROV Alignment Bars (4 Nos)
        solids.append({
            "name": "Corner Ballast Guide Horns & ROV Alignment Bars (4 Nos)",
            "type": "GuideHornCluster",
            "count": 4,
            "height": td + 250.0,
            "position": (0.0, 0.0, td),
            "color": "#f59e0b",
            "material": "Forged Alloy 8630",
            "function": "ROV Clump Weight Installation Alignment Guide Horns",
        })

        # 12. ROV Retaining Latch Mechanism & Locking Pins
        solids.append({
            "name": "ROV Retaining Latch Mechanism & Locking Pins",
            "type": "LatchAssembly",
            "pin_dia": 50.0,
            "count": 8,
            "position": (0.0, 0.0, td + 50.0),
            "color": "#ea580c",
            "material": "Super Duplex UNS S32750",
            "function": "Subsea Retaining Latch Securing Clump Weights",
        })

        # 13. Mudmat Corner Lifting Rigging Padeyes (4 Nos)
        solids.append({
            "name": "Mudmat Corner Lifting Rigging Padeyes (4 Nos)",
            "type": "PadEyeCluster",
            "wll_tonnes": 45.0,
            "pin_hole_dia": 75.0,
            "position": (0.0, 0.0, 350.0),
            "color": "#eab308",
            "material": "Forged Steel S355NL",
            "function": "4-Point Deployment Rigging Sling Padeyes",
        })

        # 14. Sacrificial Zinc Anode Ingot Bars (6 Nos)
        solids.append({
            "name": "Sacrificial Zinc Anode Ingot Bars (6 Nos)",
            "type": "AnodeCluster",
            "count": 6,
            "unit_mass_kg": 65.0,
            "position": (0.0, 0.0, 80.0),
            "color": "#cbd5e1",
            "material": "Al-Zn-In Alloy",
            "function": "Cathodic Protection of Mudmat Grillage & Tray",
        })

        return solids

    generate_3d_solids = generate_cad_elements
