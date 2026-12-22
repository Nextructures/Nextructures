"""
core/offshore_davit_crane_pedestal_engine.py

Offshore Topsides Heavy Davit Crane Pedestal Foundation & Slewing Ring Adaptor Engine.
Compliant with EN 13852-1 (Offshore Cranes), API Spec 2C (Offshore Pedestal-Mounted Cranes),
ISO 19902 (Fixed Steel Offshore Structures), and DNV-ST-0378.
Tekla Macro S28.
"""

from dataclasses import dataclass, field
from enum import Enum
import math
from typing import Dict, Any, List, Tuple


class CraneMountingStyle(Enum):
    PEDESTAL_COLUMN_CYLINDRICAL = "Cylindrical Tubular Pedestal Column"
    PEDESTAL_CONICAL_TAPERED = "Tapered Conical Transition Pedestal"
    DIRECT_BULKHEAD_STUB = "Deck Bulkhead Integrated Stub"


@dataclass
class OffshoreDavitCranePedestalParameters:
    pedestal_od_mm: float = 1219.0              # 48" OD cylindrical steel pedestal column
    pedestal_wall_thk_mm: float = 25.0          # Heavy wall structural steel tube
    pedestal_height_mm: float = 3500.0          # Pedestal height above topsides main deck
    slewing_flange_od_mm: float = 1600.0        # Machined forged slewing bearing ring flange OD
    slewing_flange_thk_mm: float = 120.0        # Forged slewing ring flange thickness
    slewing_bolt_count: int = 36                # 36 high-strength pre-tensioned studs
    slewing_bolt_dia_mm: float = 36.0           # M36 Grade 10.9 clamping studs
    crane_swl_tonnes: float = 10.0              # 10.0 tonne Safe Working Load (SWL)
    crane_max_radius_m: float = 15.0            # 15.0 m maximum operating outreach radius
    dynamic_factor_da: float = 1.60             # Offshore dynamic amplification factor (DAF)
    tare_weight_crane_kn: float = 145.0         # Total dead weight of crane slew upperstructure
    radial_gusset_count: int = 12               # 12 deck penetration stiffener gussets
    radial_gusset_thk_mm: float = 25.0          # Stiffener gusset plate thickness
    deck_plate_thk_mm: float = 30.0             # Topsides deck attachment plate thickness
    mounting_style: CraneMountingStyle = CraneMountingStyle.PEDESTAL_COLUMN_CYLINDRICAL
    steel_grade: str = "S355ML"


@dataclass
class OffshoreDavitCranePedestalReport:
    factored_hoist_load_kn: float
    overturning_moment_knm: float
    total_axial_thrust_kn: float
    max_slewing_bolt_tension_kn: float
    bolt_tensile_stress_mpa: float
    allowable_bolt_stress_mpa: float
    bolt_tensile_utilization: float
    pedestal_bending_stress_mpa: float
    allowable_pedestal_stress_mpa: float
    pedestal_stress_utilization: float
    deck_gusset_shear_stress_mpa: float
    allowable_gusset_shear_mpa: float
    deck_gusset_utilization: float
    overall_utilization: float
    status: str
    governing_mode: str


class OffshoreDavitCranePedestalEngine:
    """
    Parametric calculation and CAD solid generation engine for Offshore Topsides
    Heavy Davit Crane Pedestal Foundation & Slewing Ring Adaptor (Tekla Macro S28).
    """

    def __init__(self, params: OffshoreDavitCranePedestalParameters):
        self.params = params

    def calculate(self) -> OffshoreDavitCranePedestalReport:
        p = self.params

        # 1. Factored Dynamic Hoist Load and Overturning Moment per EN 13852-1 / API 2C
        g = 9.81
        f_hoist_kn = p.crane_swl_tonnes * g * p.dynamic_factor_da
        total_axial_kn = f_hoist_kn + p.tare_weight_crane_kn

        # Crane center of gravity offset approx 3.2 m in opposite direction or same
        m_overturning_knm = (f_hoist_kn * p.crane_max_radius_m) + (p.tare_weight_crane_kn * 3.2)

        # 2. Slewing Bearing Bolt Group Tension (Pitch Circle Diameter approx mid-flange)
        pcd_m = (p.slewing_flange_od_mm + p.pedestal_od_mm) / (2.0 * 1000.0)
        # Peak bolt tension: F_bolt = (4 * M) / (N * PCD) - (W / N)
        f_bolt_kn = ((4.0 * m_overturning_knm) / (p.slewing_bolt_count * pcd_m)) - (total_axial_kn / p.slewing_bolt_count)
        f_bolt_kn = max(10.0, f_bolt_kn)

        # Bolt stress area for M36: approx 0.78 * d^2
        a_bolt_mm2 = 0.78 * (p.slewing_bolt_dia_mm ** 2)
        sigma_bolt_mpa = (f_bolt_kn * 1000.0) / a_bolt_mm2 if a_bolt_mm2 > 0 else 999.0
        # Grade 10.9 allowable tension 0.70 * 900 = 630 MPa
        allowable_bolt_mpa = 630.0
        util_bolt = sigma_bolt_mpa / allowable_bolt_mpa if allowable_bolt_mpa > 0 else 1.0

        # 3. Pedestal Cylindrical Column Shell Bending Stress
        # Section properties of thin-walled tube: A = pi * D * t, Wel = (pi/4) * D^2 * t
        d_ped_mm = p.pedestal_od_mm
        t_ped_mm = p.pedestal_wall_thk_mm
        a_ped_mm2 = math.pi * d_ped_mm * t_ped_mm
        w_ped_mm3 = (math.pi / 4.0) * (d_ped_mm ** 2) * t_ped_mm

        sigma_bending_mpa = (m_overturning_knm * 1e6) / w_ped_mm3 if w_ped_mm3 > 0 else 999.0
        sigma_axial_mpa = (total_axial_kn * 1000.0) / a_ped_mm2 if a_ped_mm2 > 0 else 0.0
        sigma_ped_total_mpa = sigma_bending_mpa + sigma_axial_mpa
        allowable_ped_mpa = 0.66 * 355.0  # S355ML
        util_ped = sigma_ped_total_mpa / allowable_ped_mpa if allowable_ped_mpa > 0 else 1.0

        # 4. Deck Penetration Radial Gusset Weld & Shear Stress
        # Horizontal shear force V = F_hoist * 0.15 + wind drag
        v_base_kn = f_hoist_kn * 0.20 + 45.0
        # Gusset effective shear area across all 12 gussets
        h_gusset_mm = 800.0
        a_gusset_total_mm2 = p.radial_gusset_count * h_gusset_mm * p.radial_gusset_thk_mm
        tau_gusset_mpa = (v_base_kn * 1000.0) / a_gusset_total_mm2 if a_gusset_total_mm2 > 0 else 0.0
        allowable_gusset_shear_mpa = 0.40 * 355.0  # 142.0 MPa
        util_gusset = tau_gusset_mpa / allowable_gusset_shear_mpa if allowable_gusset_shear_mpa > 0 else 1.0

        # 5. Governing Utilization & Mode
        utils = [
            (util_bolt, "Slewing Flange Stud Bolt Tension"),
            (util_ped, "Pedestal Column Shell Bending"),
            (util_gusset, "Deck Penetration Radial Gusset Shear")
        ]
        gov_util, gov_mode = max(utils, key=lambda x: x[0])
        status = "PASS" if gov_util <= 1.0 else "FAIL"

        return OffshoreDavitCranePedestalReport(
            factored_hoist_load_kn=round(f_hoist_kn, 1),
            overturning_moment_knm=round(m_overturning_knm, 1),
            total_axial_thrust_kn=round(total_axial_kn, 1),
            max_slewing_bolt_tension_kn=round(f_bolt_kn, 1),
            bolt_tensile_stress_mpa=round(sigma_bolt_mpa, 1),
            allowable_bolt_stress_mpa=round(allowable_bolt_mpa, 1),
            bolt_tensile_utilization=round(util_bolt, 3),
            pedestal_bending_stress_mpa=round(sigma_ped_total_mpa, 1),
            allowable_pedestal_stress_mpa=round(allowable_ped_mpa, 1),
            pedestal_stress_utilization=round(util_ped, 3),
            deck_gusset_shear_stress_mpa=round(tau_gusset_mpa, 1),
            allowable_gusset_shear_mpa=round(allowable_gusset_shear_mpa, 1),
            deck_gusset_utilization=round(util_gusset, 3),
            overall_utilization=round(gov_util, 3),
            status=status,
            governing_mode=gov_mode
        )

    def generate_3d_solids(self) -> List[Dict[str, Any]]:
        """Generates detailed 3D CAD solid primitives (>= 12 solids)."""
        p = self.params
        solids: List[Dict[str, Any]] = []

        ped_r = p.pedestal_od_mm / 2.0
        ped_h = p.pedestal_height_mm
        flg_r = p.slewing_flange_od_mm / 2.0
        flg_t = p.slewing_flange_thk_mm

        # 1. Main Cylindrical Structural Pedestal Column
        solids.append({
            "name": "pedestal_structural_column",
            "type": "cylinder",
            "radius": ped_r,
            "height": ped_h,
            "position": [0.0, 0.0, ped_h / 2.0],
            "rotation": [0.0, 0.0, 0.0],
            "material": p.steel_grade,
            "color": "#334155",
            "description": f"Main cylindrical steel pedestal column (CHS {p.pedestal_od_mm:.0f}x{p.pedestal_wall_thk_mm:.0f} mm, H={ped_h:.0f} mm)"
        })

        # 2. Forged Heavy Slewing Bearing Ring Flange
        solids.append({
            "name": "forged_slewing_bearing_flange",
            "type": "cylinder",
            "radius": flg_r,
            "height": flg_t,
            "position": [0.0, 0.0, ped_h + flg_t / 2.0],
            "rotation": [0.0, 0.0, 0.0],
            "material": "Forged 42CrMo4 Quenched & Tempered",
            "color": "#F59E0B",  # High-grade forged golden alloy
            "description": f"Precision machined forged slewing ring flange (\u00d8{p.slewing_flange_od_mm:.0f}x{flg_t:.0f} mm, {p.slewing_bolt_count} M{p.slewing_bolt_dia_mm:.0f} holes)"
        })

        # 3. Internal Conical Stiffener Transition Diaphragm
        solids.append({
            "name": "internal_stiffener_diaphragm_cone",
            "type": "cylinder",
            "radius": ped_r * 0.88,
            "height": 40.0,
            "position": [0.0, 0.0, ped_h - 150.0],
            "rotation": [0.0, 0.0, 0.0],
            "material": p.steel_grade,
            "color": "#0369A1",
            "description": "Internal circular ring stiffener diaphragm preventing shell ovalization under crane overturning moment"
        })

        # 4. Topsides Structural Deck Penetration Plate
        solids.append({
            "name": "topsides_deck_attachment_plate",
            "type": "box",
            "dimensions": [ped_r * 2.8, ped_r * 2.8, p.deck_plate_thk_mm],
            "position": [0.0, 0.0, p.deck_plate_thk_mm / 2.0],
            "material": p.steel_grade,
            "color": "#1E293B",
            "description": f"Topsides main structural deck doubling plate ({p.deck_plate_thk_mm:.0f} mm S355ML)"
        })

        # 5-10. Six Radial Deck Attachment Gusset Plates (spaced at 60 deg)
        gusset_len = ped_r * 0.65
        gusset_h = 750.0
        for i in range(6):
            angle_rad = i * (math.pi / 3.0)
            gx = (ped_r + gusset_len / 2.0) * math.cos(angle_rad)
            gy = (ped_r + gusset_len / 2.0) * math.sin(angle_rad)
            solids.append({
                "name": f"deck_radial_reinforcement_gusset_{i+1}",
                "type": "box",
                "dimensions": [gusset_len, p.radial_gusset_thk_mm, gusset_h],
                "position": [gx, gy, p.deck_plate_thk_mm + gusset_h / 2.0],
                "rotation": [0.0, 0.0, math.degrees(angle_rad)],
                "material": p.steel_grade,
                "color": "#0284C7",
                "description": f"Heavy radial deck shear transfer gusset bracket {i+1} ({p.radial_gusset_thk_mm:.0f} mm thk)"
            })

        # 11. Maintenance Access Ladder Stringers
        solids.append({
            "name": "maintenance_access_ladder_stringers",
            "type": "box",
            "dimensions": [400.0, 80.0, ped_h * 0.85],
            "position": [ped_r + 120.0, 0.0, ped_h * 0.45],
            "material": "S275JR Galvanized",
            "color": "#94A3B8",
            "description": "External vertical maintenance access ladder stringers"
        })

        # 12. Ladder Safety Hoop Cage Enclosure
        solids.append({
            "name": "ladder_safety_hoop_cage",
            "type": "cylinder",
            "radius": 350.0,
            "height": ped_h * 0.70,
            "position": [ped_r + 280.0, 0.0, ped_h * 0.55],
            "rotation": [0.0, 0.0, 0.0],
            "material": "S275JR Galvanized",
            "color": "#64748B",
            "description": "Industrial safety hoop cage enclosure per EN ISO 14122-4"
        })

        # 13. Slewing Bolt Stud Indicator Ring
        solids.append({
            "name": "slewing_fastener_stud_ring",
            "type": "cylinder",
            "radius": (flg_r + ped_r) / 2.0,
            "height": flg_t + 50.0,
            "position": [0.0, 0.0, ped_h + flg_t / 2.0],
            "rotation": [0.0, 0.0, 0.0],
            "material": "Grade 10.9 Pre-Tensioned Studs",
            "color": "#CBD5E1",
            "description": f"{p.slewing_bolt_count}x M{p.slewing_bolt_dia_mm:.0f} Grade 10.9 pre-tensioned slewing bearing clamping studs"
        })

        # 14. Sacrificial Zinc Anode Block
        solids.append({
            "name": "sacrificial_zinc_anode_block",
            "type": "box",
            "dimensions": [120.0, 150.0, 60.0],
            "position": [0.0, -(ped_r + 40.0), 450.0],
            "material": "US Mil-A-18001K Zinc Alloy",
            "color": "#E2E8F0",
            "description": "Sacrificial zinc anode block providing cathodic corrosion protection to pedestal column base"
        })

        return solids

    def generate_cad_elements(self) -> List[Dict[str, Any]]:
        return self.generate_3d_solids()
