"""
core/subsea_midwater_arch_buoyancy_engine.py

Subsea Mid-Water Arch (MWA) Buoyancy Tank Saddle Clamp & Tether Linkage Engine
Compliant with API Spec 17L1 (Specification for Flexible Pipe Ancillary Equipment),
API RP 17L2, DNV-ST-F101, ASME BPVC Section VIII Div 2, and DNV-OS-E301 (Position Mooring).
Tekla Component 1045.
"""

from dataclasses import dataclass, field
from enum import Enum
import math
from typing import Dict, Any, List, Tuple


class MidwaterArchType(Enum):
    CYLINDRICAL_BUOYANCY_TANK = "CYLINDRICAL_BUOYANCY_TANK"
    TWIN_BARREL_MODULAR_ARCH = "TWIN_BARREL_MODULAR_ARCH"
    OPEN_TRUSS_SYNTACTIC_ARCH = "OPEN_TRUSS_SYNTACTIC_ARCH"


@dataclass
class SubseaMidwaterArchBuoyancyParameters:
    arch_type: MidwaterArchType = MidwaterArchType.CYLINDRICAL_BUOYANCY_TANK
    steel_grade: str = "S355ML"
    steel_yield_mpa: float = 355.0
    steel_uts_mpa: float = 490.0
    pin_steel_grade: str = "42CrMo4"
    pin_yield_mpa: float = 750.0
    arch_barrel_dia_mm: float = 1800.0        # Buoyancy tank shell OD
    arch_barrel_length_mm: float = 3600.0     # Buoyancy tank length
    barrel_wall_thk_mm: float = 25.0          # Pressure shell wall thickness
    riser_gutter_count: int = 4               # Number of dynamic riser gutter cradles
    riser_gutter_radius_mm: float = 4500.0    # Gutter MBR bend radius
    riser_gutter_width_mm: float = 350.0      # Riser trough width
    tether_tension_kn: float = 1650.0         # Net upward buoyancy tension held down by tethers
    hydrodynamic_drag_kn: float = 240.0       # Transverse Morison current/wave drag
    tether_pin_dia_mm: float = 140.0          # Lower anchor tether link pivot pin
    tether_lug_thk_mm: float = 60.0           # Tether padeye bracket thickness
    diaphragm_ring_count: int = 4             # Internal ring stiffener diaphragms
    water_depth_m: float = 350.0              # Operating subsea depth (external pressure)
    anode_count: int = 6                      # Sacrificial zinc bracelet anodes
    anode_mass_kg: float = 35.0


@dataclass
class SubseaMidwaterArchBuoyancyReport:
    external_pressure_mpa: float
    critical_collapse_pressure_mpa: float
    hydrostatic_collapse_utilization: float
    resultant_tether_load_kn: float
    tether_pin_shear_stress_mpa: float
    allowable_pin_shear_mpa: float
    tether_pin_shear_utilization: float
    tether_pin_bending_stress_mpa: float
    allowable_pin_bending_mpa: float
    tether_pin_bending_utilization: float
    tether_lug_bearing_stress_mpa: float
    allowable_lug_bearing_mpa: float
    tether_lug_bearing_utilization: float
    riser_gutter_bending_stress_mpa: float
    allowable_gutter_bending_mpa: float
    riser_gutter_bending_utilization: float
    overall_utilization: float
    status: str
    governing_mode: str


class SubseaMidwaterArchBuoyancyEngine:
    """
    Parametric calculation and CAD generation engine for Subsea Mid-Water Arch (Tekla 1045).
    """

    def __init__(self, params: SubseaMidwaterArchBuoyancyParameters = None):
        self.params = params or SubseaMidwaterArchBuoyancyParameters()

    def calculate(self) -> SubseaMidwaterArchBuoyancyReport:
        p = self.params
        fy = p.steel_yield_mpa
        fu = p.steel_uts_mpa
        fy_pin = p.pin_yield_mpa

        # 1. External Hydrostatic Collapse Pressure (API 17L1 / ASME BPVC VIII Div 2)
        rho_sw = 1025.0  # kg/m^3
        g_acc = 9.81
        p_ext_mpa = (rho_sw * g_acc * p.water_depth_m) / 1e6  # ~3.52 MPa

        # Critical collapse pressure for ring-stiffened cylindrical shell
        # Ring spacing L_bay
        l_bay = p.arch_barrel_length_mm / max(p.diaphragm_ring_count + 1, 2)
        d_out = p.arch_barrel_dia_mm
        t_w = p.barrel_wall_thk_mm
        mod_e = 205000.0  # MPa
        nu = 0.30

        # Windenburg & Trilling thin-shell external pressure collapse formula
        ratio = t_w / d_out
        p_e = (2.60 * mod_e * (ratio ** 2.5)) / ((l_bay / d_out) - 0.45 * math.sqrt(ratio))
        # Plastic yield collapse pressure
        p_y = (2.0 * fy * t_w) / d_out
        # Interaction formula for elastic-plastic collapse
        p_collapse = (p_e * p_y) / (math.sqrt(p_e ** 2.0 + p_y ** 2.0))
        allowable_collapse = p_collapse / 1.50  # Design safety factor 1.5
        collapse_util = p_ext_mpa / max(allowable_collapse, 0.1)

        # 2. Resultant Tether Load & Pin Double Shear (ASME BTH-1 Category B)
        f_res_kn = math.sqrt(p.tether_tension_kn ** 2.0 + p.hydrodynamic_drag_kn ** 2.0)
        f_res_n = f_res_kn * 1000.0

        area_pin = math.pi * (p.tether_pin_dia_mm ** 2.0) / 4.0
        pin_shear_stress = f_res_n / (2.0 * area_pin)
        allowable_pin_shear = 0.40 * fy_pin
        pin_shear_util = pin_shear_stress / allowable_pin_shear

        # 3. Tether Pin Bending Stress
        lever_arm = (p.tether_lug_thk_mm * 1.5) / 2.0
        moment_pin = (f_res_n / 2.0) * lever_arm  # N*mm
        z_pin = math.pi * (p.tether_pin_dia_mm ** 3.0) / 32.0
        pin_bending_stress = moment_pin / z_pin
        allowable_pin_bending = 0.66 * fy_pin
        pin_bending_util = pin_bending_stress / allowable_pin_bending

        # 4. Tether Lug Padeye Bearing Stress
        bearing_area = p.tether_pin_dia_mm * p.tether_lug_thk_mm * 2.0
        lug_bearing_stress = f_res_n / bearing_area
        allowable_bearing = 0.90 * fy
        lug_bearing_util = lug_bearing_stress / allowable_bearing

        # 5. Riser Gutter Cantilever Support Flange Bending
        f_riser_kn = p.tether_tension_kn / max(p.riser_gutter_count, 1)
        f_riser_n = f_riser_kn * 1000.0
        # Gutter cantilever bracket overhang ~ 150 mm (half gutter width)
        overhang_gutter = 150.0
        moment_gutter = f_riser_n * overhang_gutter
        # Twin stiffener bracket webs 250x25mm per gutter
        z_gutter = 2.0 * (25.0 * (250.0 ** 2.0)) / 6.0
        gutter_bending_stress = moment_gutter / z_gutter
        allowable_gutter_bending = 0.66 * fy
        gutter_bending_util = gutter_bending_stress / allowable_gutter_bending

        utils = {
            "Hydrostatic Shell Collapse": collapse_util,
            "Tether Pin Shear": pin_shear_util,
            "Tether Pin Bending": pin_bending_util,
            "Tether Lug Bearing": lug_bearing_util,
            "Riser Gutter Bending": gutter_bending_util
        }

        overall_util = max(utils.values())
        governing = max(utils, key=utils.get)
        status = "PASS" if overall_util <= 1.0 else "FAIL"

        return SubseaMidwaterArchBuoyancyReport(
            external_pressure_mpa=round(p_ext_mpa, 2),
            critical_collapse_pressure_mpa=round(p_collapse, 2),
            hydrostatic_collapse_utilization=round(collapse_util, 3),
            resultant_tether_load_kn=round(f_res_kn, 1),
            tether_pin_shear_stress_mpa=round(pin_shear_stress, 2),
            allowable_pin_shear_mpa=round(allowable_pin_shear, 2),
            tether_pin_shear_utilization=round(pin_shear_util, 3),
            tether_pin_bending_stress_mpa=round(pin_bending_stress, 2),
            allowable_pin_bending_mpa=round(allowable_pin_bending, 2),
            tether_pin_bending_utilization=round(pin_bending_util, 3),
            tether_lug_bearing_stress_mpa=round(lug_bearing_stress, 2),
            allowable_lug_bearing_mpa=round(allowable_bearing, 2),
            tether_lug_bearing_utilization=round(lug_bearing_util, 3),
            riser_gutter_bending_stress_mpa=round(gutter_bending_stress, 2),
            allowable_gutter_bending_mpa=round(allowable_gutter_bending, 2),
            riser_gutter_bending_utilization=round(gutter_bending_util, 3),
            overall_utilization=round(overall_util, 3),
            status=status,
            governing_mode=governing
        )

    def generate_3d_solids(self) -> List[Dict[str, Any]]:
        p = self.params
        solids = []

        d_b = p.arch_barrel_dia_mm
        l_b = p.arch_barrel_length_mm
        t_w = p.barrel_wall_thk_mm

        # 1. Main Buoyancy Tank Cylindrical Barrel Shell
        solids.append({
            "name": "Main Buoyancy Tank Barrel Shell",
            "type": "CYLINDRICAL_SHELL",
            "start": (-l_b / 2.0, 0.0, 0.0),
            "end": (l_b / 2.0, 0.0, 0.0),
            "outer_dia_mm": d_b,
            "wall_thk_mm": t_w,
            "color": "#0284c7"
        })

        # 2. Forward Torispherical Bulkhead (Left Domed Head)
        solids.append({
            "name": "Forward Torispherical Bulkhead",
            "type": "DOMED_HEAD",
            "center": (-l_b / 2.0, 0.0, 0.0),
            "diameter_mm": d_b,
            "thickness_mm": t_w * 1.2,
            "dish_depth_mm": d_b * 0.22,
            "color": "#0369a1"
        })

        # 3. Aft Torispherical Bulkhead (Right Domed Head)
        solids.append({
            "name": "Aft Torispherical Bulkhead",
            "type": "DOMED_HEAD",
            "center": (l_b / 2.0, 0.0, 0.0),
            "diameter_mm": d_b,
            "thickness_mm": t_w * 1.2,
            "dish_depth_mm": d_b * 0.22,
            "color": "#0369a1"
        })

        # 4. Internal Ring Diaphragm Cluster
        solids.append({
            "name": "Internal Ring Diaphragm Cluster",
            "type": "INTERNAL_STIFFENER_RINGS",
            "count": p.diaphragm_ring_count,
            "spacing_mm": l_b / (p.diaphragm_ring_count + 1),
            "outer_dia_mm": d_b - 2.0 * t_w,
            "thickness_mm": t_w,
            "color": "#1e293b"
        })

        # 5-8. Riser Support Gutter Cradles (Array of 4 curved gutters)
        spacing_g = l_b / (p.riser_gutter_count + 1)
        for idx in range(p.riser_gutter_count):
            x_g = -l_b / 2.0 + (idx + 1) * spacing_g
            solids.append({
                "name": f"Riser Support Gutter Cradle {idx + 1}",
                "type": "CURVED_GUTTER_TROUGH",
                "center": (x_g, 0.0, d_b / 2.0 + 80.0),
                "bend_radius_mm": p.riser_gutter_radius_mm,
                "width_mm": p.riser_gutter_width_mm,
                "liner_material": "Polyurethane Low-Friction Wear Liner",
                "color": "#f59e0b"
            })

        # 9. Lower Tether Anchor Clevis Node Bracket
        solids.append({
            "name": "Lower Tether Anchor Clevis Node Bracket",
            "type": "HEAVY_CLEVIS_BRACKET",
            "center": (0.0, 0.0, -d_b / 2.0 - 120.0),
            "dimensions_mm": (400.0, p.tether_lug_thk_mm * 2.8, 280.0),
            "color": "#334155"
        })

        # 10. Tether Pivot Hinge Pin
        solids.append({
            "name": "Tether Pivot Hinge Pin (42CrMo4)",
            "type": "SOLID_CYLINDER",
            "center": (0.0, 0.0, -d_b / 2.0 - 180.0),
            "diameter_mm": p.tether_pin_dia_mm,
            "length_mm": p.tether_lug_thk_mm * 3.5,
            "color": "#e2e8f0"
        })

        # 11. Tether Link End Shackle
        solids.append({
            "name": "Tether Link End Mooring Shackle",
            "type": "DROP_FORGED_SHACKLE",
            "center": (0.0, 0.0, -d_b / 2.0 - 320.0),
            "bow_dia_mm": p.tether_pin_dia_mm * 1.1,
            "color": "#475569"
        })

        # 12. Sacrificial Zinc Bracelet Anodes
        solids.append({
            "name": "Sacrificial Zinc Bracelet Anodes Array",
            "type": "BRACELET_ANODES_ARRAY",
            "count": p.anode_count,
            "mass_total_kg": p.anode_count * p.anode_mass_kg,
            "positions": [
                (-l_b * 0.35, 0.0, d_b / 2.0 + 15.0),
                (l_b * 0.35, 0.0, d_b / 2.0 + 15.0),
                (-l_b * 0.35, 0.0, -d_b / 2.0 - 15.0),
                (l_b * 0.35, 0.0, -d_b / 2.0 - 15.0)
            ],
            "color": "#94a3b8"
        })

        return solids

    generate_cad_elements = generate_3d_solids
