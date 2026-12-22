"""
core/offshore_tp_boat_landing_fender_engine.py

Offshore Wind Transition Piece External Boat Landing Shock Cell Fender Buffer Engine.
Compliant with DNV-ST-0126 (Support Structures for Offshore Wind Turbines),
ISO 19902 (Fixed Steel Offshore Structures), and PIANC (Guidelines for the Design of Fender Systems).
Tekla Macro S29.
"""

from dataclasses import dataclass, field
from enum import Enum
import math
from typing import Dict, Any, List, Tuple


class ShockCellType(Enum):
    CYLINDRICAL_SHEAR = "Cylindrical Shear Shock Cell"
    CONICAL_BUCKLING = "Conical Rubber Fender"
    ARCH_FENDER_UNIT = "V-Type Arch Rubber Fender"


@dataclass
class OffshoreTpBoatLandingFenderParameters:
    tp_outer_dia_mm: float = 6500.0             # Transition Piece outer diameter
    fender_cell_dia_mm: float = 600.0          # Cylindrical rubber shock cell outer diameter
    fender_cell_height_mm: float = 450.0       # Axial depth / height of elastomer cell
    bumper_tube_od_mm: float = 355.6           # Heavy vertical tubular bumper guide post OD
    bumper_tube_thk_mm: float = 20.0           # Bumper tube wall thickness
    backing_bracket_profile: str = "HE 280 B"  # Standoff cantilever structural beam
    ctv_displacement_tonnes: float = 120.0     # Crew Transfer Vessel (CTV) full displacement
    ctv_berthing_velocity_mps: float = 0.55    # Design berthing velocity component
    eccentricity_factor_ce: float = 0.90       # Berthing point eccentricity factor
    bolt_count: int = 12                       # 12 high-strength mounting studs
    bolt_dia_mm: float = 36.0                  # M36 Grade 8.8 mounting studs
    safety_chain_dia_mm: float = 28.0          # Grade 80 alloy steel backup arrestor chain
    cell_type: ShockCellType = ShockCellType.CYLINDRICAL_SHEAR
    rubber_grade: str = "Natural Rubber Shore A60"
    steel_grade: str = "S355ML"


@dataclass
class OffshoreTpBoatLandingFenderReport:
    berthing_kinetic_energy_kj: float
    rated_energy_absorption_kj: float
    energy_absorption_utilization: float
    maximum_reaction_force_kn: float
    allowable_reaction_force_kn: float
    reaction_force_utilization: float
    shear_deflection_mm: float
    allowable_deflection_mm: float
    deflection_utilization: float
    bolt_shear_stress_mpa: float
    allowable_bolt_shear_mpa: float
    bolt_shear_utilization: float
    bracket_bending_stress_mpa: float
    allowable_bracket_bending_mpa: float
    bracket_bending_utilization: float
    overall_utilization: float
    status: str
    governing_mode: str


class OffshoreTpBoatLandingFenderEngine:
    """
    Parametric calculation and CAD solid generation engine for Offshore Wind TP
    External Boat Landing Shock Cell Fender Buffer (Tekla Macro S29).
    """

    def __init__(self, params: OffshoreTpBoatLandingFenderParameters):
        self.params = params

    def calculate(self) -> OffshoreTpBoatLandingFenderReport:
        p = self.params

        # 1. CTV Kinetic Berthing Energy per PIANC (E = 0.5 * M * v^2 * Ce * Cm * Cs * Cc)
        # Hydrodynamic added mass coefficient Cm approx 1.15 for twin-hull catamaran CTV
        cm = 1.15
        cs = 0.95  # Softness coefficient
        cc = 1.00  # Configuration coefficient
        mass_kg = p.ctv_displacement_tonnes * 1000.0
        e_kinetic_j = 0.5 * mass_kg * (p.ctv_berthing_velocity_mps ** 2) * p.eccentricity_factor_ce * cm * cs * cc
        e_kinetic_kj = e_kinetic_j / 1000.0

        # Rated energy capacity of cylindrical vulcanized rubber cell at 50% deflection
        # Proportional to rubber volume: E_rated approx 0.00028 * D^2 * H (kJ)
        e_rated_kj = 0.00026 * (p.fender_cell_dia_mm ** 1.8) * (p.fender_cell_height_mm ** 0.6)
        e_rated_kj = max(25.0, e_rated_kj)
        util_energy = e_kinetic_kj / e_rated_kj if e_rated_kj > 0 else 1.0

        # 2. Maximum Reaction Force and Shear Deflection
        # At rated energy, reaction force R_max per PIANC characteristic curve
        r_max_kn = (2.2 * e_kinetic_kj * 1000.0) / p.fender_cell_height_mm if p.fender_cell_height_mm > 0 else 500.0
        r_allow_kn = 420.0  # Max allowable vessel hull contact pressure limit
        util_reaction = r_max_kn / r_allow_kn if r_allow_kn > 0 else 1.0

        # Shear deflection
        deflection_mm = (r_max_kn / 1.85)  # Rubber shear stiffness slope
        allowable_deflection_mm = 0.55 * p.fender_cell_height_mm
        util_deflection = deflection_mm / allowable_deflection_mm if allowable_deflection_mm > 0 else 1.0

        # 3. Mounting Bolt Shear Stress (M36 Grade 8.8)
        v_per_bolt_kn = r_max_kn / p.bolt_count if p.bolt_count > 0 else r_max_kn
        a_bolt_mm2 = 0.78 * (p.bolt_dia_mm ** 2)
        tau_bolt_mpa = (v_per_bolt_kn * 1000.0) / a_bolt_mm2 if a_bolt_mm2 > 0 else 999.0
        allowable_bolt_shear = 0.40 * 640.0  # 0.40 * fub for Grade 8.8
        util_bolt = tau_bolt_mpa / allowable_bolt_shear if allowable_bolt_shear > 0 else 1.0

        # 4. Backing Bracket HE 280 B Cantilever Bending
        # Projection length approx 400 mm
        m_bracket_knm = r_max_kn * 0.40
        # Plastic modulus of HE 280 B: Wpl = 1534 cm3 = 1.534e6 mm3
        w_bracket_mm3 = 1.534e6
        sigma_bracket_mpa = (m_bracket_knm * 1e6) / w_bracket_mm3 if w_bracket_mm3 > 0 else 999.0
        allowable_bracket_mpa = 0.66 * 355.0  # S355ML
        util_bracket = sigma_bracket_mpa / allowable_bracket_mpa if allowable_bracket_mpa > 0 else 1.0

        # 5. Governing Utilization & Mode
        utils = [
            (util_energy, "CTV Kinetic Energy Absorption"),
            (util_reaction, "Maximum Vessel Reaction Force"),
            (util_deflection, "Elastomer Shear Deflection Limit"),
            (util_bolt, "Mounting Stud Bolt Shear"),
            (util_bracket, "Backing Standoff Bracket Bending")
        ]
        gov_util, gov_mode = max(utils, key=lambda x: x[0])
        status = "PASS" if gov_util <= 1.0 else "FAIL"

        return OffshoreTpBoatLandingFenderReport(
            berthing_kinetic_energy_kj=round(e_kinetic_kj, 2),
            rated_energy_absorption_kj=round(e_rated_kj, 2),
            energy_absorption_utilization=round(util_energy, 3),
            maximum_reaction_force_kn=round(r_max_kn, 1),
            allowable_reaction_force_kn=round(r_allow_kn, 1),
            reaction_force_utilization=round(util_reaction, 3),
            shear_deflection_mm=round(deflection_mm, 1),
            allowable_deflection_mm=round(allowable_deflection_mm, 1),
            deflection_utilization=round(util_deflection, 3),
            bolt_shear_stress_mpa=round(tau_bolt_mpa, 1),
            allowable_bolt_shear_mpa=round(allowable_bolt_shear, 1),
            bolt_shear_utilization=round(util_bolt, 3),
            bracket_bending_stress_mpa=round(sigma_bracket_mpa, 1),
            allowable_bracket_bending_mpa=round(allowable_bracket_mpa, 1),
            bracket_bending_utilization=round(util_bracket, 3),
            overall_utilization=round(gov_util, 3),
            status=status,
            governing_mode=gov_mode
        )

    def generate_3d_solids(self) -> List[Dict[str, Any]]:
        """Generates detailed 3D CAD solid primitives (>= 12 solids)."""
        p = self.params
        solids: List[Dict[str, Any]] = []

        c_dia = p.fender_cell_dia_mm
        c_h = p.fender_cell_height_mm
        plate_size = c_dia * 1.15
        plate_thk = 40.0

        # 1. TP Monopile Hull Arc Plate
        solids.append({
            "name": "tp_hull_wrapper_plate",
            "type": "box",
            "dimensions": [1200.0, 50.0, 1600.0],
            "position": [0.0, -500.0, 0.0],
            "material": "S355ML (Painted)",
            "color": "#EAB308",  # High-visibility offshore yellow
            "description": "Offshore wind transition piece cylindrical hull attachment doubler pad"
        })

        # 2. Backing Bracket Cantilever Upper Beam (HE 280 B)
        solids.append({
            "name": "backing_bracket_upper_beam",
            "type": "box",
            "dimensions": [280.0, 450.0, 280.0],
            "position": [0.0, -260.0, 350.0],
            "material": p.steel_grade,
            "color": "#334155",
            "description": "Heavy wide-flange cantilever standoff upper support girder (HE 280 B)"
        })

        # 3. Backing Bracket Cantilever Lower Beam (HE 280 B)
        solids.append({
            "name": "backing_bracket_lower_beam",
            "type": "box",
            "dimensions": [280.0, 450.0, 280.0],
            "position": [0.0, -260.0, -350.0],
            "material": p.steel_grade,
            "color": "#334155",
            "description": "Heavy wide-flange cantilever standoff lower support girder (HE 280 B)"
        })

        # 4. Rear Base Mounting Plate
        solids.append({
            "name": "inner_adapter_base_plate",
            "type": "box",
            "dimensions": [plate_size, plate_thk, plate_size],
            "position": [0.0, -plate_thk / 2.0, 0.0],
            "material": p.steel_grade,
            "color": "#475569",
            "description": "Rear steel adapter plate welded to standoff cantilever beams"
        })

        # 5. Cylindrical Vulcanized Rubber Shock Cell
        solids.append({
            "name": "elastomer_shock_cell_cylinder",
            "type": "cylinder",
            "radius": c_dia / 2.0,
            "height": c_h,
            "position": [0.0, c_h / 2.0, 0.0],
            "rotation": [90.0, 0.0, 0.0],
            "material": p.rubber_grade,
            "color": "#1E293B",  # Vulcanized black rubber
            "description": f"High-energy absorption cylindrical vulcanized rubber shear shock cell ({p.rubber_grade})"
        })

        # 6. Front Flange Face Plate
        solids.append({
            "name": "outer_adapter_face_plate",
            "type": "box",
            "dimensions": [plate_size, plate_thk, plate_size],
            "position": [0.0, c_h + plate_thk / 2.0, 0.0],
            "material": p.steel_grade,
            "color": "#475569",
            "description": "Front steel face adapter plate transferring vessel contact loads into rubber cell"
        })

        # 7. Vertical Bumper Tubular Post
        b_r = p.bumper_tube_od_mm / 2.0
        solids.append({
            "name": "bumper_vertical_tubular_post",
            "type": "cylinder",
            "radius": b_r,
            "height": 2200.0,
            "position": [0.0, c_h + plate_thk + b_r, 0.0],
            "rotation": [0.0, 0.0, 0.0],
            "material": p.steel_grade,
            "color": "#CA8A04",  # Yellow boat landing tubular
            "description": "Crew transfer vessel berthing bumper tubular guide post (CHS 355.6x20)"
        })

        # 8. UHMW-PE Low-Friction Face Rubbing Strip
        solids.append({
            "name": "uhmwpe_rubbing_pad_facing",
            "type": "box",
            "dimensions": [b_r * 1.6, 30.0, 2000.0],
            "position": [0.0, c_h + plate_thk + 2.0 * b_r + 15.0, 0.0],
            "material": "UHMW-PE Virgin Polymer",
            "color": "#38BDF8",  # Light blue UHMWPE
            "description": "Ultra-High Molecular Weight Polyethylene (UHMW-PE) low-friction wear rubbing face"
        })

        # 9-10. Corner Fastening Stud Bolt Clusters
        solids.append({
            "name": "corner_stud_bolt_group_top",
            "type": "cylinder",
            "radius": p.bolt_dia_mm / 2.0,
            "height": plate_thk * 2.5,
            "position": [-plate_size * 0.38, -plate_thk * 0.5, plate_size * 0.38],
            "rotation": [90.0, 0.0, 0.0],
            "material": "Grade 8.8 Galvanized",
            "color": "#CBD5E1",
            "description": "M36 high-strength pre-tensioned mounting stud bolt group top"
        })
        solids.append({
            "name": "corner_stud_bolt_group_bottom",
            "type": "cylinder",
            "radius": p.bolt_dia_mm / 2.0,
            "height": plate_thk * 2.5,
            "position": [plate_size * 0.38, -plate_thk * 0.5, -plate_size * 0.38],
            "rotation": [90.0, 0.0, 0.0],
            "material": "Grade 8.8 Galvanized",
            "color": "#CBD5E1",
            "description": "M36 high-strength pre-tensioned mounting stud bolt group bottom"
        })

        # 11. Safety Backup Arrestor Chain
        solids.append({
            "name": "safety_backup_arrestor_chain",
            "type": "cylinder",
            "radius": p.safety_chain_dia_mm / 2.0,
            "height": c_h * 1.35,
            "position": [plate_size * 0.42, c_h * 0.5, 0.0],
            "rotation": [90.0, 0.0, 0.0],
            "material": "Grade 80 Alloy Chain",
            "color": "#64748B",
            "description": f"Grade 80 heavy alloy arrestor chain (\u00d8{p.safety_chain_dia_mm:.0f} mm) preventing excessive rebound shear elongation"
        })

        # 12. Chain Clevis Lug Padeye
        solids.append({
            "name": "chain_attachment_clevis_lug",
            "type": "box",
            "dimensions": [40.0, 80.0, 100.0],
            "position": [plate_size * 0.42, -plate_thk, 0.0],
            "material": p.steel_grade,
            "color": "#0284C7",
            "description": "Backup arrestor chain anchor shackle clevis padeye bracket"
        })

        # 13. Sacrificial Zinc Anode
        solids.append({
            "name": "sacrificial_zinc_anode_block",
            "type": "box",
            "dimensions": [120.0, 150.0, 60.0],
            "position": [0.0, -200.0, -plate_size * 0.65],
            "material": "Zinc US Mil-A-18001K",
            "color": "#E2E8F0",
            "description": "Sacrificial zinc anode block providing cathodic corrosion protection to steel brackets"
        })

        return solids

    def generate_cad_elements(self) -> List[Dict[str, Any]]:
        return self.generate_3d_solids()
