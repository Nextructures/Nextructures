"""
core/subsea_vertebrae_bend_restrictor_engine.py

Subsea Flexible Jumper Vertebrae Bend Restrictor (VBR) Spine & Interface Collar Engine
Compliant with API Spec 17L1 (Flexible Pipe Ancillary Equipment), ISO 13628-11,
and DNV-ST-F101 (Submarine Pipeline Systems).
Tekla Component 1038.
"""

from dataclasses import dataclass, field
from enum import Enum
import math
from typing import Dict, Any, List, Tuple


class VertebraeMaterialGrade(Enum):
    DUCTILE_IRON_ENGJS400 = "EN-GJS-400-18-LT"
    CAST_STEEL_GS20MN5 = "GS-20Mn5"
    HIGH_TENSILE_POLYURETHANE = "PU-ShoreD75"


@dataclass
class SubseaVertebraeBendRestrictorParameters:
    material_grade: VertebraeMaterialGrade = VertebraeMaterialGrade.DUCTILE_IRON_ENGJS400
    material_yield_mpa: float = 320.0          # Cast ductile iron yield strength
    material_uts_mpa: float = 400.0
    flexible_pipe_od_mm: float = 273.0         # 10" flexible jumper flowline outer dia
    internal_bore_dia_mm: float = 295.0        # Inner bore clearing pipe + tolerance
    vertebra_outer_dia_mm: float = 520.0       # Outer bell envelope diameter
    vertebra_pitch_mm: float = 220.0           # Axial pitch length per vertebra unit
    vertebra_count: int = 12                   # Number of interlocking vertebrae units
    lock_up_angle_deg: float = 2.80            # Lock-up relative articulation angle
    min_bend_radius_design_m: float = 4.00     # Required Minimum Bend Radius (MBR)
    design_bending_moment_knm: float = 180.0   # Maximum applied jumper bending moment
    axial_tension_load_kn: float = 120.0       # Hydrodynamic / riser axial tension
    collar_clamp_length_mm: float = 450.0      # Interface collar clamp length
    collar_clamp_od_mm: float = 580.0          # Collar clamp outside diameter
    collar_bolt_count: int = 8                 # High-strength Grade 10.9 clamping studs
    collar_bolt_dia_mm: float = 30.0           # M30 clamping bolts
    anode_count: int = 4                       # Zinc sacrificial bracelet anodes
    anode_mass_kg: float = 15.0


@dataclass
class SubseaVertebraeBendRestrictorReport:
    total_string_length_mm: float
    total_locked_angle_deg: float
    locked_bend_radius_m: float
    mbr_design_limit_m: float
    mbr_margin_ratio: float
    mbr_utilization: float
    vertebra_bending_stress_mpa: float
    allowable_vertebra_bending_mpa: float
    vertebra_bending_utilization: float
    ball_socket_contact_stress_mpa: float
    allowable_contact_stress_mpa: float
    ball_socket_contact_utilization: float
    collar_friction_grip_kn: float
    collar_grip_utilization: float
    overall_utilization: float
    status: str
    governing_mode: str


class SubseaVertebraeBendRestrictorEngine:
    """
    Parametric calculation and CAD solid primitive generation engine for Subsea
    Flexible Jumper Vertebrae Bend Restrictor Spine & Collar Clamp (Tekla Component 1038).
    """

    def __init__(self, params: SubseaVertebraeBendRestrictorParameters):
        self.params = params

    def calculate(self) -> SubseaVertebraeBendRestrictorReport:
        p = self.params

        # 1. Total string geometry and locked Minimum Bend Radius (MBR)
        total_len = p.vertebra_count * p.vertebra_pitch_mm
        total_angle_deg = (p.vertebra_count - 1) * p.lock_up_angle_deg
        lock_angle_rad = math.radians(p.lock_up_angle_deg)

        # Locked radius R = pitch / lock_angle
        locked_radius_m = (p.vertebra_pitch_mm / 1000.0) / lock_angle_rad if lock_angle_rad > 0 else 999.0
        mbr_limit = p.min_bend_radius_design_m
        mbr_margin = locked_radius_m / mbr_limit if mbr_limit > 0 else 1.0
        mbr_util = mbr_limit / locked_radius_m if locked_radius_m > 0 else 1.0

        # 2. Vertebra Bending Stress at Lock-Up (API 17L1 / ISO 13628-11)
        daf = 1.30
        factored_moment = p.design_bending_moment_knm * daf * 1e6  # N*mm
        ro = p.vertebra_outer_dia_mm / 2.0
        ri = p.internal_bore_dia_mm / 2.0
        # Shell moment of inertia
        iz = (math.pi / 4.0) * (ro**4 - ri**4)
        z_mod = iz / ro if ro > 0 else 1.0
        sigma_b = factored_moment / z_mod if z_mod > 0 else 999.0

        allowable_bending = 0.67 * p.material_yield_mpa
        util_bending = sigma_b / allowable_bending if allowable_bending > 0 else 1.0

        # 3. Ball-and-Socket Interlocking Contact Stress
        moment_arm_mm = (p.vertebra_outer_dia_mm + p.internal_bore_dia_mm) / 4.0
        contact_force_n = factored_moment / moment_arm_mm if moment_arm_mm > 0 else 0.0
        # Effective contact projection area of the mating spherical quadrants
        contact_area_mm2 = (p.vertebra_outer_dia_mm - p.internal_bore_dia_mm) * 45.0
        contact_stress = contact_force_n / contact_area_mm2 if contact_area_mm2 > 0 else 0.0

        allowable_contact = 0.90 * p.material_yield_mpa
        util_contact = contact_stress / allowable_contact if allowable_contact > 0 else 1.0

        # 4. End Interface Collar Clamp Friction Grip
        # M30 Grade 10.9 bolt pre-tension ~ 280 kN per bolt
        bolt_pretension_kn = 280.0
        total_clamp_force = p.collar_bolt_count * bolt_pretension_kn
        friction_coeff = 0.35  # Polyurethane to steel sheath interface
        fric_grip_kn = friction_coeff * total_clamp_force
        util_collar = p.axial_tension_load_kn / fric_grip_kn if fric_grip_kn > 0 else 1.0

        # 5. Governing Utilization & Mode
        utils = [
            (mbr_util, "Minimum Bend Radius (MBR) Lock-Up"),
            (util_bending, "Vertebra Body Bending Stress"),
            (util_contact, "Ball-and-Socket Contact Bearing"),
            (util_collar, "Interface Collar Friction Grip")
        ]
        gov_util, gov_mode = max(utils, key=lambda x: x[0])
        status = "PASS" if gov_util <= 1.0 else "FAIL"

        return SubseaVertebraeBendRestrictorReport(
            total_string_length_mm=round(total_len, 1),
            total_locked_angle_deg=round(total_angle_deg, 2),
            locked_bend_radius_m=round(locked_radius_m, 2),
            mbr_design_limit_m=round(mbr_limit, 2),
            mbr_margin_ratio=round(mbr_margin, 3),
            mbr_utilization=round(mbr_util, 3),
            vertebra_bending_stress_mpa=round(sigma_b, 1),
            allowable_vertebra_bending_mpa=round(allowable_bending, 1),
            vertebra_bending_utilization=round(util_bending, 3),
            ball_socket_contact_stress_mpa=round(contact_stress, 1),
            allowable_contact_stress_mpa=round(allowable_contact, 1),
            ball_socket_contact_utilization=round(util_contact, 3),
            collar_friction_grip_kn=round(fric_grip_kn, 1),
            collar_grip_utilization=round(util_collar, 3),
            overall_utilization=round(gov_util, 3),
            status=status,
            governing_mode=gov_mode
        )

    def generate_3d_solids(self) -> List[Dict[str, Any]]:
        """
        Generates 3D CAD solids representing the interface collar clamp,
        fastening studs, interlocking vertebrae string units, internal pipe,
        and cathodic zinc bracelet anodes.
        """
        p = self.params
        solids: List[Dict[str, Any]] = []

        # 1. Flexible Pipe Core Passing Through Center
        total_len = p.vertebra_count * p.vertebra_pitch_mm + p.collar_clamp_length_mm + 200.0
        solids.append({
            "name": "flexible_pipe_core",
            "type": "cylinder",
            "radius": p.flexible_pipe_od_mm / 2.0,
            "height": total_len,
            "position": [0.0, 0.0, total_len / 2.0 - 100.0],
            "material": "Riser Polymer Sheath",
            "color": "#1E293B",
            "description": "Flexible flowline jumper pipe running through VBR core"
        })

        # 2. Interface End Collar Clamp Half-Shells
        c_len = p.collar_clamp_length_mm
        c_r = p.collar_clamp_od_mm / 2.0
        solids.append({
            "name": "interface_collar_clamp_upper",
            "type": "box",
            "dimensions": [p.collar_clamp_od_mm, c_r, c_len],
            "position": [0.0, c_r / 2.0 + 10.0, c_len / 2.0],
            "material": "S355ML",
            "color": "#F59E0B",
            "description": "Upper interface clamp half-shell bolted to seabed structure"
        })
        solids.append({
            "name": "interface_collar_clamp_lower",
            "type": "box",
            "dimensions": [p.collar_clamp_od_mm, c_r, c_len],
            "position": [0.0, -(c_r / 2.0 + 10.0), c_len / 2.0],
            "material": "S355ML",
            "color": "#D97706",
            "description": "Lower interface clamp half-shell bolted to seabed structure"
        })

        # 3. Collar Clamping Studs (4 pairs along sides)
        bolt_spacing = c_len / (p.collar_bolt_count / 2 + 1)
        for i in range(p.collar_bolt_count // 2):
            bz = (i + 1) * bolt_spacing
            solids.append({
                "name": f"collar_clamping_stud_left_{i+1}",
                "type": "cylinder",
                "radius": p.collar_bolt_dia_mm / 2.0,
                "height": p.collar_clamp_od_mm + 40.0,
                "position": [-(c_r + 20.0), 0.0, bz],
                "rotation": [90.0, 0.0, 0.0],
                "material": "Grade 10.9",
                "color": "#94A3B8",
                "description": f"M30 Grade 10.9 collar clamping stud left {i+1}"
            })
            solids.append({
                "name": f"collar_clamping_stud_right_{i+1}",
                "type": "cylinder",
                "radius": p.collar_bolt_dia_mm / 2.0,
                "height": p.collar_clamp_od_mm + 40.0,
                "position": [(c_r + 20.0), 0.0, bz],
                "rotation": [90.0, 0.0, 0.0],
                "material": "Grade 10.9",
                "color": "#94A3B8",
                "description": f"M30 Grade 10.9 collar clamping stud right {i+1}"
            })

        # 4. Interlocking Vertebrae Units (N elements along spine)
        z_start = c_len + 30.0
        for i in range(p.vertebra_count):
            vz = z_start + (i + 0.5) * p.vertebra_pitch_mm
            # Main cylindrical/conical vertebra body
            solids.append({
                "name": f"vertebra_unit_body_{i+1}",
                "type": "cylinder",
                "radius": p.vertebra_outer_dia_mm / 2.0,
                "height": p.vertebra_pitch_mm * 0.90,
                "position": [0.0, 0.0, vz],
                "material": p.material_grade.value,
                "color": "#0284C7" if i % 2 == 0 else "#0369A1",
                "description": f"Ductile iron interlocking vertebra unit body {i+1}"
            })
            # Ball/socket mating end hub ring
            solids.append({
                "name": f"vertebra_ball_socket_hub_{i+1}",
                "type": "cylinder",
                "radius": (p.vertebra_outer_dia_mm / 2.0) - 25.0,
                "height": p.vertebra_pitch_mm * 0.25,
                "position": [0.0, 0.0, vz + (p.vertebra_pitch_mm * 0.35)],
                "material": p.material_grade.value,
                "color": "#38BDF8",
                "description": f"Spherical contact articulation hub {i+1}"
            })

        # 5. Sacrificial Zinc Bracelet Anodes
        anode_z = z_start + (p.vertebra_count * p.vertebra_pitch_mm) * 0.8
        for i in range(p.anode_count):
            ang = (2.0 * math.pi * i) / p.anode_count
            ax = (p.vertebra_outer_dia_mm / 2.0 + 35.0) * math.cos(ang)
            ay = (p.vertebra_outer_dia_mm / 2.0 + 35.0) * math.sin(ang)
            solids.append({
                "name": f"zinc_anode_block_{i+1}",
                "type": "box",
                "dimensions": [80.0, 60.0, 160.0],
                "position": [ax, ay, anode_z],
                "material": "US Mil-A-18001K Zinc",
                "color": "#E2E8F0",
                "description": f"Sacrificial cathodic zinc anode block {i+1}"
            })

        return solids

    def generate_cad_elements(self) -> List[Dict[str, Any]]:
        return self.generate_3d_solids()
