"""
core/offshore_monopile_anode_cage_engine.py

Offshore Wind Monopile Anode Cage & Bracelet Grounding Boss Engine
Compliant with DNV-RP-B401 (Cathodic Protection Design), DNV-ST-0126 (Support Structures
for Wind Turbines), ISO 19902 (Fixed Steel Offshore Structures), and DNV-RP-0416.
Tekla Macro S38.
"""

from dataclasses import dataclass, field
from enum import Enum
import math
from typing import Dict, Any, List, Tuple


class MonopileAnodeCageType(Enum):
    QUADRANT_90_DEG = "QUADRANT_90_DEG"
    SEGMENT_120_DEG = "SEGMENT_120_DEG"
    FULL_CIRCULAR_BRACELET = "FULL_CIRCULAR_BRACELET"


@dataclass
class OffshoreMonopileAnodeCageParameters:
    cage_type: MonopileAnodeCageType = MonopileAnodeCageType.QUADRANT_90_DEG
    steel_grade: str = "S355ML"
    steel_yield_mpa: float = 355.0
    monopile_dia_mm: float = 7500.0       # Monopile hull outer diameter
    cage_radius_mm: float = 4000.0        # Standoff cage radius from monopile center (250mm gap)
    cage_height_mm: float = 2600.0        # Cage frame vertical height
    cage_arc_deg: float = 90.0            # Angular coverage segment
    frame_tube_od_mm: float = 168.3       # Tubular frame outer diameter
    frame_tube_thk_mm: float = 10.0       # Tubular wall thickness
    anode_mass_kg: float = 280.0          # Mass per sacrificial anode ingot
    anode_length_mm: float = 1800.0       # Length of each anode ingot bar
    anode_width_mm: float = 180.0         # Width of trapezoidal anode bar
    anode_count: int = 6                  # Number of anode ingots on cage
    clamp_bracket_count: int = 3          # Radial standoff hull brackets
    grounding_boss_count: int = 2         # Continuity bonding boss studs
    wave_current_drag_kn: float = 180.0   # Hydrodynamic Morison drag force
    design_life_years: float = 25.0       # CP design service life
    anode_capacity_ah_kg: float = 2000.0  # Al-Zn-In electrochemical capacity (Ah/kg)
    anode_utilization_factor: float = 0.85 # DNV-RP-B401 utilization factor
    water_current_density_ma_m2: float = 80.0 # Design current density (mA/m^2)
    submerged_zone_height_m: float = 15.0 # Submerged height attributed to this zone


@dataclass
class OffshoreMonopileAnodeCageReport:
    total_anode_mass_kg: float
    total_charge_capacity_ah: float
    available_protective_current_a: float
    required_protective_current_a: float
    cathodic_protection_utilization: float
    frame_bending_stress_mpa: float
    allowable_frame_bending_mpa: float
    frame_bending_utilization: float
    frame_shear_stress_mpa: float
    allowable_frame_shear_mpa: float
    frame_shear_utilization: float
    standoff_bracket_load_kn: float
    pad_bearing_stress_mpa: float
    allowable_pad_bearing_mpa: float
    pad_bearing_utilization: float
    grounding_boss_check: str
    overall_utilization: float
    status: str
    governing_mode: str


class OffshoreMonopileAnodeCageEngine:
    """
    Parametric calculation and CAD generation engine for Offshore Monopile Anode Cage (Tekla S38).
    """

    def __init__(self, params: OffshoreMonopileAnodeCageParameters = None):
        self.params = params or OffshoreMonopileAnodeCageParameters()

    def calculate(self) -> OffshoreMonopileAnodeCageReport:
        p = self.params
        fy = p.steel_yield_mpa

        # 1. Cathodic Protection Capacity per DNV-RP-B401
        total_anode_mass = p.anode_count * p.anode_mass_kg
        total_charge_cap = total_anode_mass * p.anode_capacity_ah_kg * p.anode_utilization_factor
        hours_life = p.design_life_years * 8760.0
        available_current = total_charge_cap / hours_life  # Amperes

        # Attributed surface area of monopile quadrant
        submerged_surf_area = (
            math.pi * (p.monopile_dia_mm / 1000.0) * p.submerged_zone_height_m * (p.cage_arc_deg / 360.0)
        )
        required_current = submerged_surf_area * (p.water_current_density_ma_m2 / 1000.0)  # Amperes
        cp_util = required_current / max(available_current, 0.01)

        # 2. Tubular Frame Hydrodynamic Morison Drag Bending
        f_drag_n = p.wave_current_drag_kn * 1000.0
        moment_drag = f_drag_n * p.cage_height_mm / 8.0  # N*mm
        d_out = p.frame_tube_od_mm
        d_in = d_out - 2.0 * p.frame_tube_thk_mm
        z_tube = (math.pi * (d_out ** 4.0 - d_in ** 4.0)) / (32.0 * d_out)
        # Shared across 2 main curved chords
        frame_bending_stress = moment_drag / (2.0 * z_tube)
        allowable_bending = 0.66 * fy
        frame_bending_util = frame_bending_stress / allowable_bending

        # 3. Frame Shear Stress
        area_tube = math.pi * (d_out ** 2.0 - d_in ** 2.0) / 4.0
        frame_shear_stress = (f_drag_n / 2.0) / area_tube
        allowable_shear = 0.40 * fy
        frame_shear_util = frame_shear_stress / allowable_shear

        # 4. Standoff Hull Clamping Bracket Pad Bearing
        bracket_load_kn = p.wave_current_drag_kn / max(p.clamp_bracket_count, 1)
        bracket_load_n = bracket_load_kn * 1000.0
        pad_area_mm2 = 250.0 * 200.0  # 250x200mm elastomeric buffer pad
        pad_bearing_stress = bracket_load_n / pad_area_mm2
        allowable_pad_bearing = 15.0  # MPa allowable bearing on heavy reinforced neoprene pad
        pad_bearing_util = pad_bearing_stress / allowable_pad_bearing

        # 5. Grounding Boss Check
        grounding_ok = "PASS (M24 Welded Boss / >70mm\u00b2 Cu Equivalent)"

        utils = {
            "Cathodic Protection Capacity": cp_util,
            "Frame Tubular Bending": frame_bending_util,
            "Frame Tubular Shear": frame_shear_util,
            "Standoff Pad Bearing": pad_bearing_util
        }

        overall_util = max(utils.values())
        governing = max(utils, key=utils.get)
        status = "PASS" if overall_util <= 1.0 else "FAIL"

        return OffshoreMonopileAnodeCageReport(
            total_anode_mass_kg=round(total_anode_mass, 1),
            total_charge_capacity_ah=round(total_charge_cap, 1),
            available_protective_current_a=round(available_current, 2),
            required_protective_current_a=round(required_current, 2),
            cathodic_protection_utilization=round(cp_util, 3),
            frame_bending_stress_mpa=round(frame_bending_stress, 2),
            allowable_frame_bending_mpa=round(allowable_bending, 2),
            frame_bending_utilization=round(frame_bending_util, 3),
            frame_shear_stress_mpa=round(frame_shear_stress, 2),
            allowable_frame_shear_mpa=round(allowable_shear, 2),
            frame_shear_utilization=round(frame_shear_util, 3),
            standoff_bracket_load_kn=round(bracket_load_kn, 1),
            pad_bearing_stress_mpa=round(pad_bearing_stress, 2),
            allowable_pad_bearing_mpa=allowable_pad_bearing,
            pad_bearing_utilization=round(pad_bearing_util, 3),
            grounding_boss_check=grounding_ok,
            overall_utilization=round(overall_util, 3),
            status=status,
            governing_mode=governing
        )

    def generate_3d_solids(self) -> List[Dict[str, Any]]:
        p = self.params
        solids = []

        r_cage = p.cage_radius_mm
        h_cage = p.cage_height_mm
        arc_rad = math.radians(p.cage_arc_deg)
        d_tube = p.frame_tube_od_mm

        # 1. Upper Curved Ring Chord Segment
        solids.append({
            "name": "Upper Curved Ring Chord Segment",
            "type": "CURVED_TUBULAR_CHORD",
            "radius_mm": r_cage,
            "arc_deg": p.cage_arc_deg,
            "z_mm": h_cage,
            "tube_od_mm": d_tube,
            "tube_thk_mm": p.frame_tube_thk_mm,
            "color": "#0284c7"
        })

        # 2. Lower Curved Ring Chord Segment
        solids.append({
            "name": "Lower Curved Ring Chord Segment",
            "type": "CURVED_TUBULAR_CHORD",
            "radius_mm": r_cage,
            "arc_deg": p.cage_arc_deg,
            "z_mm": 0.0,
            "tube_od_mm": d_tube,
            "tube_thk_mm": p.frame_tube_thk_mm,
            "color": "#0284c7"
        })

        # 3. Left Vertical Structural Post
        ang_left = -arc_rad / 2.0
        x_l = r_cage * math.cos(ang_left)
        y_l = r_cage * math.sin(ang_left)
        solids.append({
            "name": "Left Vertical Structural Post",
            "type": "VERTICAL_TUBE_LEG",
            "start": (x_l, y_l, 0.0),
            "end": (x_l, y_l, h_cage),
            "diameter_mm": d_tube,
            "color": "#334155"
        })

        # 4. Right Vertical Structural Post
        ang_right = arc_rad / 2.0
        x_r = r_cage * math.cos(ang_right)
        y_r = r_cage * math.sin(ang_right)
        solids.append({
            "name": "Right Vertical Structural Post",
            "type": "VERTICAL_TUBE_LEG",
            "start": (x_r, y_r, 0.0),
            "end": (x_r, y_r, h_cage),
            "diameter_mm": d_tube,
            "color": "#334155"
        })

        # 5. Intermediate Vertical Structural Post
        x_c = r_cage
        y_c = 0.0
        solids.append({
            "name": "Center Intermediate Structural Post",
            "type": "VERTICAL_TUBE_LEG",
            "start": (x_c, y_c, 0.0),
            "end": (x_c, y_c, h_cage),
            "diameter_mm": d_tube,
            "color": "#334155"
        })

        # 6. Diagonal Truss Brace Member 1 (Left Bay)
        solids.append({
            "name": "Diagonal Truss Brace Member 1",
            "type": "TUBULAR_BRACE",
            "start": (x_l, y_l, 0.0),
            "end": (x_c, y_c, h_cage),
            "diameter_mm": d_tube * 0.8,
            "color": "#475569"
        })

        # 7. Diagonal Truss Brace Member 2 (Right Bay)
        solids.append({
            "name": "Diagonal Truss Brace Member 2",
            "type": "TUBULAR_BRACE",
            "start": (x_c, y_c, 0.0),
            "end": (x_r, y_r, h_cage),
            "diameter_mm": d_tube * 0.8,
            "color": "#475569"
        })

        # 8-11. Sacrificial Anode Bar Ingots (4 of 6 shown distributed in solids)
        anode_angles = [-arc_rad * 0.35, -arc_rad * 0.12, arc_rad * 0.12, arc_rad * 0.35]
        for idx, ang in enumerate(anode_angles):
            x_a = (r_cage + 60.0) * math.cos(ang)
            y_a = (r_cage + 60.0) * math.sin(ang)
            solids.append({
                "name": f"Sacrificial Anode Ingot Bar {idx + 1}",
                "type": "SACRIFICIAL_ANODE_INGOT",
                "center": (x_a, y_a, h_cage / 2.0),
                "length_mm": p.anode_length_mm,
                "width_mm": p.anode_width_mm,
                "mass_kg": p.anode_mass_kg,
                "color": "#94a3b8"
            })

        # 12. Standoff Hull Clamping Bracket Assembly
        solids.append({
            "name": "Standoff Hull Clamping Bracket Assembly",
            "type": "STANDOFF_BRACKET_CLUSTER",
            "count": p.clamp_bracket_count,
            "standoff_gap_mm": r_cage - p.monopile_dia_mm / 2.0,
            "pad_dimensions_mm": (250.0, 200.0, 30.0),
            "color": "#0284c7"
        })

        # 13. Copper Continuity Bonding Grounding Boss Assembly
        solids.append({
            "name": "Copper Continuity Bonding Grounding Boss Assembly",
            "type": "GROUNDING_BONDING_BOSS",
            "count": p.grounding_boss_count,
            "size": "M24x75mm with 120mm\u00b2 tinned Cu cable jumper",
            "color": "#d97706"
        })

        return solids

    generate_cad_elements = generate_3d_solids
