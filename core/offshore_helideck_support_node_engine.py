"""
core/offshore_helideck_support_node_engine.py

Offshore Topsides Helideck Support Truss Node & Vibration Damper Mount Engine
Compliant with CAP 437, DNV-OS-E401, ISO 19902, and BS EN 1993-1-9.
Tekla Macro S42.
"""

from dataclasses import dataclass, field
from enum import Enum
import math
from typing import Dict, Any, List, Tuple


class HelideckMountArrangement(Enum):
    CANTILEVER_BOX_TRUNNION_CLEVIS = "CANTILEVER_BOX_TRUNNION_CLEVIS"
    INCLINED_RAKER_SPACE_TRUSS_NODE = "INCLINED_RAKER_SPACE_TRUSS_NODE"
    ELASTOMERIC_ISOLATED_GIMBAL_SEAT = "ELASTOMERIC_ISOLATED_GIMBAL_SEAT"


@dataclass
class OffshoreHelideckSupportNodeParameters:
    arrangement: HelideckMountArrangement = HelideckMountArrangement.CANTILEVER_BOX_TRUNNION_CLEVIS
    steel_grade: str = "S355ML"
    steel_yield_mpa: float = 355.0
    cast_grade: str = "GS-20Mn5"
    cast_yield_mpa: float = 300.0
    pin_grade: str = "34CrNiMo6"
    pin_yield_mpa: float = 800.0
    cantilever_box_length_mm: float = 1400.0
    cantilever_box_width_mm: float = 1000.0
    cantilever_box_height_mm: float = 800.0
    box_flange_thk_mm: float = 30.0
    box_web_thk_mm: float = 20.0
    raker_brace_dia_mm: float = 508.0
    raker_brace_thk_mm: float = 25.0
    raker_angle_deg: float = 45.0
    clevis_jaw_thk_mm: float = 50.0
    clevis_pin_dia_mm: float = 160.0
    damper_pad_length_mm: float = 500.0
    damper_pad_width_mm: float = 500.0
    damper_pad_thk_mm: float = 120.0
    damper_dynamic_stiffness_kn_per_mm: float = 80.0
    helicopter_mtom_tonnes: float = 14.6
    emergency_landing_factor: float = 2.5
    wind_uplift_load_kn: float = 250.0
    column_backing_doubler_thk_mm: float = 35.0
    anode_count: int = 8
    anode_mass_kg: float = 65.0


@dataclass
class OffshoreHelideckSupportNodeReport:
    factored_vertical_landing_force_kn: float
    raker_brace_axial_load_kn: float
    raker_brace_compressive_stress_mpa: float
    allowable_raker_stress_mpa: float
    raker_brace_utilization: float
    clevis_pin_shear_stress_mpa: float
    allowable_pin_shear_mpa: float
    clevis_pin_utilization: float
    clevis_jaw_bearing_stress_mpa: float
    allowable_jaw_bearing_mpa: float
    clevis_jaw_bearing_utilization: float
    cantilever_box_bending_stress_mpa: float
    allowable_box_stress_mpa: float
    cantilever_box_utilization: float
    damper_compression_stress_mpa: float
    allowable_damper_stress_mpa: float
    damper_utilization: float
    overall_utilization: float
    status: str
    governing_mode: str


class OffshoreHelideckSupportNodeEngine:
    """
    Parametric calculation and CAD generation engine for Offshore Helideck Support Node (Tekla S42).
    """

    def __init__(self, params: OffshoreHelideckSupportNodeParameters = None):
        self.params = params or OffshoreHelideckSupportNodeParameters()

    def calculate(self) -> OffshoreHelideckSupportNodeReport:
        p = self.params
        fy_steel = p.steel_yield_mpa
        fy_cast = p.cast_yield_mpa
        fy_pin = p.pin_yield_mpa

        allowable_flexure_steel = 0.90 * fy_steel
        allowable_bearing_cast = 1.25 * fy_cast
        allowable_shear_pin = 0.58 * fy_pin
        allowable_damper_comp = 15.0  # MPa allowable dynamic compression for multi-layer chloroprene

        # 1. Extreme Helideck Landing Impact Forces per CAP 437
        # Vertical impact load from critical helicopter landing (Sikorsky S-92 / AW101)
        f_impact_vert_kn = p.helicopter_mtom_tonnes * 9.81 * p.emergency_landing_factor
        # Plus tributary deadweight of cantilever truss & helideck aluminum deck (200 kN)
        f_vert_total_kn = f_impact_vert_kn + 200.0
        f_vert_total_n = f_vert_total_kn * 1000.0

        # 2. Raker Brace Axial Compressive Load & Stress
        theta_rad = math.radians(p.raker_angle_deg)
        f_raker_axial_n = f_vert_total_n / max(0.1, math.sin(theta_rad))
        f_raker_axial_kn = f_raker_axial_n / 1000.0

        r_out_raker = p.raker_brace_dia_mm / 2.0
        r_in_raker = r_out_raker - p.raker_brace_thk_mm
        a_raker_steel = math.pi * (r_out_raker ** 2 - r_in_raker ** 2)

        sigma_raker_comp = f_raker_axial_n / max(1.0, a_raker_steel)
        raker_util = sigma_raker_comp / allowable_flexure_steel

        # 3. Clevis Trunnion Pivot Pin Double Shear
        # Pin in double shear through twin clevis jaws
        a_pin_shear = 2.0 * ((math.pi / 4.0) * (p.clevis_pin_dia_mm ** 2))
        tau_pin_shear = f_raker_axial_n / max(1.0, a_pin_shear)
        pin_util = tau_pin_shear / allowable_shear_pin

        # 4. Cast Clevis Jaw Bearing Stress
        a_jaw_bearing = 2.0 * p.clevis_jaw_thk_mm * p.clevis_pin_dia_mm
        sigma_jaw_bearing = f_raker_axial_n / max(1.0, a_jaw_bearing)
        jaw_util = sigma_jaw_bearing / allowable_bearing_cast

        # 5. Cantilever Box Girder Stub Bending Stress
        m_box_knm = f_vert_total_kn * (p.cantilever_box_length_mm / 1000.0)
        m_box_nmm = m_box_knm * 1e6

        # Hollow box moment of inertia about major axis
        b_out = p.cantilever_box_width_mm
        h_out = p.cantilever_box_height_mm
        b_in = b_out - 2.0 * p.box_web_thk_mm
        h_in = h_out - 2.0 * p.box_flange_thk_mm

        i_box = (b_out * (h_out ** 3) - b_in * (h_in ** 3)) / 12.0
        z_box = i_box / (h_out / 2.0)

        sigma_box_bend = m_box_nmm / max(1.0, z_box)
        box_util = sigma_box_bend / allowable_flexure_steel

        # 6. Elastomeric Vibration Damper Pad Dynamic Compression Stress
        a_damper = p.damper_pad_length_mm * p.damper_pad_width_mm
        sigma_damper_comp = f_vert_total_n / max(1.0, a_damper)
        damper_util = sigma_damper_comp / allowable_damper_comp

        utils = {
            "Cantilever Box Bending": box_util,
            "Clevis Jaw Bearing": jaw_util,
            "Clevis Pin Shear": pin_util,
            "Damper Compression": damper_util,
            "Raker Brace Compressive": raker_util,
        }
        gov_mode = max(utils, key=utils.get)
        max_util = utils[gov_mode]
        status = "PASS" if max_util <= 1.0 else "FAIL"

        return OffshoreHelideckSupportNodeReport(
            factored_vertical_landing_force_kn=round(f_vert_total_kn, 1),
            raker_brace_axial_load_kn=round(f_raker_axial_kn, 1),
            raker_brace_compressive_stress_mpa=round(sigma_raker_comp, 1),
            allowable_raker_stress_mpa=round(allowable_flexure_steel, 1),
            raker_brace_utilization=round(raker_util, 3),
            clevis_pin_shear_stress_mpa=round(tau_pin_shear, 1),
            allowable_pin_shear_mpa=round(allowable_shear_pin, 1),
            clevis_pin_utilization=round(pin_util, 3),
            clevis_jaw_bearing_stress_mpa=round(sigma_jaw_bearing, 1),
            allowable_jaw_bearing_mpa=round(allowable_bearing_cast, 1),
            clevis_jaw_bearing_utilization=round(jaw_util, 3),
            cantilever_box_bending_stress_mpa=round(sigma_box_bend, 1),
            allowable_box_stress_mpa=round(allowable_flexure_steel, 1),
            cantilever_box_utilization=round(box_util, 3),
            damper_compression_stress_mpa=round(sigma_damper_comp, 2),
            allowable_damper_stress_mpa=round(allowable_damper_comp, 2),
            damper_utilization=round(damper_util, 3),
            overall_utilization=round(max_util, 3),
            status=status,
            governing_mode=gov_mode,
        )

    def generate_cad_elements(self, origin: Tuple[float, float, float] = (0.0, 0.0, 0.0), params: OffshoreHelideckSupportNodeParameters = None) -> List[Dict[str, Any]]:
        p = params or self.params
        ox, oy, oz = origin
        elems = []

        # 1. Cantilever Box Girder Stub
        elems.append({
            "type": "BOX_BEAM",
            "name": "Cantilever_Box_Girder_Stub",
            "material": p.steel_grade,
            "dimensions": {"length": p.cantilever_box_length_mm, "width": p.cantilever_box_width_mm, "height": p.cantilever_box_height_mm, "flange_thk": p.box_flange_thk_mm, "web_thk": p.box_web_thk_mm},
            "position": (ox + p.cantilever_box_length_mm * 0.5, oy, oz),
            "color": "#475569"
        })

        # 2. Inclined Raker Brace Stub
        elems.append({
            "type": "CYLINDER",
            "name": "Inclined_Raker_Brace_Stub",
            "material": p.steel_grade,
            "dimensions": {"outer_diameter": p.raker_brace_dia_mm, "wall_thickness": p.raker_brace_thk_mm, "length": 2200.0, "angle_deg": p.raker_angle_deg},
            "position": (ox + p.cantilever_box_length_mm * 0.8, oy, oz - 1200.0),
            "color": "#64748b"
        })

        # 3. Cast Steel Trunnion Clevis Bearing Node
        elems.append({
            "type": "CLEVIS_NODE",
            "name": "Cast_Steel_Trunnion_Clevis_Node",
            "material": p.cast_grade,
            "dimensions": {"jaw_thickness": p.clevis_jaw_thk_mm, "jaw_spacing": 220.0, "pin_hole_diameter": p.clevis_pin_dia_mm + 2.0, "height": 450.0},
            "position": (ox + p.cantilever_box_length_mm, oy, oz),
            "color": "#d97706"
        })

        # 4. High-Strength Forged Clevis Pivot Pin
        elems.append({
            "type": "CYLINDER",
            "name": "High_Strength_Clevis_Pivot_Pin",
            "material": p.pin_grade,
            "dimensions": {"diameter": p.clevis_pin_dia_mm, "length": 420.0},
            "position": (ox + p.cantilever_box_length_mm, oy, oz),
            "color": "#b45309"
        })

        # 5. Elastomeric Chloroprene Vibration Isolation Damper Pad
        elems.append({
            "type": "ELASTOMERIC_PAD",
            "name": "Elastomeric_Vibration_Damper_Pad",
            "material": "Chloroprene_Multi_Layer_60ShA",
            "dimensions": {"length": p.damper_pad_length_mm, "width": p.damper_pad_width_mm, "thickness": p.damper_pad_thk_mm},
            "position": (ox + p.cantilever_box_length_mm * 0.7, oy, oz + p.cantilever_box_height_mm * 0.5 + p.damper_pad_thk_mm * 0.5),
            "color": "#1e293b"
        })

        # 6. Topsides Exterior Module Column Backing Doubler Wrapper
        elems.append({
            "type": "PLATE",
            "name": "Module_Column_Backing_Doubler_Wrapper",
            "material": "S460ML",
            "dimensions": {"thickness": p.column_backing_doubler_thk_mm, "width": p.cantilever_box_width_mm + 400.0, "height": 1800.0},
            "position": (ox, oy, oz),
            "color": "#334155"
        })

        # 7. Internal Box Cruciform Shear Transfer Diaphragms
        elems.append({
            "type": "PLATE_PAIR",
            "name": "Internal_Cruciform_Shear_Diaphragms",
            "material": p.steel_grade,
            "dimensions": {"thickness": p.box_web_thk_mm, "height": p.cantilever_box_height_mm - 60.0, "width": p.cantilever_box_width_mm - 40.0},
            "position": (ox + p.cantilever_box_length_mm * 0.5, oy, oz),
            "color": "#94a3b8"
        })

        # 8. Lightning Protection Grounding Copper Bonding Strap
        elems.append({
            "type": "STRAP",
            "name": "Lightning_Protection_Copper_Bonding_Jumper",
            "material": "Tinned_Copper_50kA",
            "dimensions": {"width": 80.0, "thickness": 8.0, "length": 600.0},
            "position": (ox + p.cantilever_box_length_mm * 0.85, oy + p.cantilever_box_width_mm * 0.4, oz + 100.0),
            "color": "#f59e0b"
        })

        # 9. Perimeter Helideck Safety Mesh Outrigger Bracket
        elems.append({
            "type": "BRACKET",
            "name": "Perimeter_Safety_Mesh_Outrigger_Bracket",
            "material": "S355ML",
            "dimensions": {"outreach": 1500.0, "height": 400.0, "angle_rise_deg": 10.0},
            "position": (ox + p.cantilever_box_length_mm + 200.0, oy, oz + 200.0),
            "color": "#0284c7"
        })

        # 10. Parent Topsides Column Stub
        elems.append({
            "type": "COLUMN_STUB",
            "name": "Parent_Topsides_Exterior_Column_Stub",
            "material": p.steel_grade,
            "dimensions": {"width": 1200.0, "depth": 1200.0, "height": 3000.0},
            "position": (ox - 600.0, oy, oz),
            "color": "#1e3a8a"
        })

        # 11. Sacrificial Zinc Anodes Cluster
        elems.append({
            "type": "ARRAY",
            "name": "Sacrificial_Zinc_Anodes_Cluster",
            "material": "Zinc_US_Mil_A_18001K",
            "dimensions": {"count": p.anode_count, "mass_kg": p.anode_mass_kg, "length": 400.0, "width": 120.0},
            "position": (ox + p.cantilever_box_length_mm * 0.3, oy, oz - 400.0),
            "color": "#94a3b8"
        })

        return elems
