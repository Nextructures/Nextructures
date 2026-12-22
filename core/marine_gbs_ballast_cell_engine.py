"""
core/marine_gbs_ballast_cell_engine.py

Design and 3D parametric modeling engine for Marine Gravity Base Structure (GBS)
Caisson Ballast Cell & Radial Diaphragm Joint Node (Tekla Component 1067).
Compliant with DNV-ST-0126, ISO 19903, EAU 2020, BS 6349, and ASME B31.3.
"""

import math
from dataclasses import dataclass
from enum import Enum
from typing import List, Dict, Any, Tuple, Optional


class GbsCellGeometry(str, Enum):
    CYLINDRICAL_QUADRANT = "CYLINDRICAL_QUADRANT"   # 4-quadrant cylindrical caisson cell with cruciform bulkheads
    HEXAGONAL_HONEYCOMB = "HEXAGONAL_HONEYCOMB"     # Hexagonal modular cell for multimodular GBS base
    RECTANGULAR_MODULAR = "RECTANGULAR_MODULAR"     # Rectangular compartment for shallow-water harbor caissons


@dataclass
class MarineGbsBallastCellParameters:
    """Design parameters for Marine GBS Ballast Cell & Diaphragm (Component 1067)."""
    cell_shape: GbsCellGeometry = GbsCellGeometry.CYLINDRICAL_QUADRANT
    steel_grade: str = "S355ML (fy=355 MPa)"
    steel_yield_mpa: float = 355.0
    concrete_grade: str = "C50/60 (fck=50 MPa)"
    concrete_fck_mpa: float = 50.0

    # Caisson Shell Geometry
    cell_diameter_mm: float = 16000.0                   # External outer diameter of caisson cell (mm)
    cell_height_mm: float = 24000.0                     # Total cell height from skirt toe to roof (mm)
    composite_wall_thk_mm: float = 650.0                # Total concrete/steel composite wall thickness (mm)
    steel_liner_thk_mm: float = 35.0                    # Internal/external structural steel liner thickness (mm)

    # Internal Cruciform Bulkhead Diaphragms
    bulkhead_thk_mm: float = 35.0                       # Internal steel dividing bulkhead thickness (mm)
    diaphragm_stiffener_spacing_mm: float = 1600.0      # Stiffener grid spacing on bulkheads (mm)

    # Seabed Cutting Skirt & Shear Keys
    skirt_depth_mm: float = 1500.0                      # Bottom steel cutting skirt depth (mm)
    skirt_thk_mm: float = 28.0                          # Cutting skirt blade thickness (mm)
    shear_key_count: int = 16                           # Number of bottom concrete/steel shear keys

    # Ring Stiffeners & Dome Transition Girder
    ring_stiffener_spacing_mm: float = 2500.0           # Circumferential ring frame spacing (mm)
    ring_stiffener_flange_w_mm: float = 350.0           # Ring stiffener flange width (mm)
    ring_stiffener_thk_mm: float = 25.0                 # Ring stiffener web/flange thickness (mm)
    transition_girder_width_mm: float = 800.0           # Top roof transition ring girder width (mm)

    # Internal Piping & Penetrations (Ballast & J-Tubes)
    ballast_pipe_od_mm: float = 508.0                   # 20-inch slurry/water ballast distribution pipe (mm)
    ballast_pipe_wt_mm: float = 15.1                    # Ballast pipe wall thickness (mm)
    ballast_pump_pressure_mpa: float = 2.5              # Pumping discharge pressure (MPa)
    j_tube_sleeve_od_mm: float = 610.0                  # J-tube electrical export cable sleeve OD (mm)
    j_tube_sleeve_wt_mm: float = 25.4                   # J-tube sleeve wall thickness (mm)

    # Hydrostatic & Geotechnical Environmental Loads (ISO 19903 / EAU 2020)
    water_depth_m: float = 60.0                         # Submerged water depth to keel (m)
    seawater_density_kg_m3: float = 1025.0              # Sea water density (kg/m3)
    ballast_slurry_density_kn_m3: float = 23.5          # Baryte heavy ballast unit weight (kN/m3)
    ballasted_weight_kn: float = 85000.0                # Total ballasted deadweight on cell skirt (kN)


@dataclass
class MarineGbsBallastCellReport:
    """Calculated engineering checks and capacity ratios for Component 1067."""
    hydrostatic_pressure_kpa: float
    shell_hoop_stress_mpa: float
    shell_allowable_buckling_mpa: float
    shell_buckling_utilization: float

    bulkhead_diff_pressure_kpa: float
    bulkhead_bending_stress_mpa: float
    bulkhead_allowable_bending_mpa: float
    bulkhead_utilization: float

    skirt_tip_stress_mpa: float
    skirt_allowable_tip_mpa: float
    skirt_utilization: float

    j_tube_seal_pressure_kpa: float
    j_tube_allowable_seal_kpa: float
    j_tube_seal_utilization: float

    ballast_pipe_hoop_stress_mpa: float
    ballast_pipe_allowable_mpa: float
    ballast_pipe_utilization: float

    overall_utilization: float
    status: str
    governing_mode: str


class MarineGbsBallastCellEngine:
    """Engineering calculation and 3D solid element generator for Marine GBS Ballast Cell (1067)."""

    def __init__(self, params: Optional[MarineGbsBallastCellParameters] = None):
        self.params = params or MarineGbsBallastCellParameters()

    def calculate(self, params: Optional[MarineGbsBallastCellParameters] = None) -> MarineGbsBallastCellReport:
        """Evaluates hydrostatic shell buckling, bulkhead differential pressure, skirt tip, and piping stresses."""
        p = params or self.params

        # 1. External Hydrostatic Pressure & Shell Hoop Buckling (DNV-RP-C202 / ISO 19903)
        g = 9.81
        p_hydro_kpa = (p.seawater_density_kg_m3 * g * p.water_depth_m) / 1000.0  # kPa
        p_hydro_mpa = p_hydro_kpa / 1000.0

        r_cell_mm = p.cell_diameter_mm * 0.5
        # Structural steel liner carrying hoop compression (acting with ring stiffeners)
        shell_hoop_stress_mpa = (p_hydro_mpa * r_cell_mm) / max(1.0, p.steel_liner_thk_mm)
        # Elastic-plastic ring-stiffened cylindrical shell buckling resistance
        allowable_buckling_mpa = (0.75 * p.steel_yield_mpa) / 1.15
        u_shell_buckling = shell_hoop_stress_mpa / max(1.0, allowable_buckling_mpa)

        # 2. Internal Cruciform Bulkhead Differential Pressure Flexure (DNV-RP-C201 Stiffened Plate Theory)
        effective_height_m = max(5.0, (p.cell_height_mm - 2000.0) / 1000.0)
        p_bulkhead_diff_kpa = p.ballast_slurry_density_kn_m3 * effective_height_m
        p_bulkhead_diff_mpa = p_bulkhead_diff_kpa / 1000.0
        span_bulkhead_mm = min(r_cell_mm, p.diaphragm_stiffener_spacing_mm)
        # Two-way clamped plate panel moment M = beta * q * s^2 (beta = 0.027 for aspect ratio ~ 1.25)
        beta_plate = 0.027
        moment_per_mm = beta_plate * p_bulkhead_diff_mpa * (span_bulkhead_mm ** 2)
        section_mod_per_mm = (p.bulkhead_thk_mm ** 2) / 6.0
        bulkhead_bending_stress_mpa = moment_per_mm / max(0.1, section_mod_per_mm)
        allowable_bulkhead_mpa = p.steel_yield_mpa / 1.05
        u_bulkhead = bulkhead_bending_stress_mpa / max(1.0, allowable_bulkhead_mpa)

        # 3. Bottom Steel Cutting Skirt Tip Bearing Stress (EAU 2020 / DNV-ST-0126)
        perimeter_skirt_mm = math.pi * p.cell_diameter_mm
        skirt_area_mm2 = perimeter_skirt_mm * p.skirt_thk_mm
        ballasted_force_n = p.ballasted_weight_kn * 1000.0
        skirt_tip_stress_mpa = ballasted_force_n / max(1.0, skirt_area_mm2)
        allowable_skirt_tip_mpa = (0.90 * p.steel_yield_mpa) / 1.10
        u_skirt = skirt_tip_stress_mpa / max(1.0, allowable_skirt_tip_mpa)

        # 4. J-Tube Caisson Waterstop Penetration Grout Seal (API RP 2A)
        # Penetration external test capacity vs ambient pressure head
        j_tube_seal_capacity_kpa = 1600.0  # 16 bar rating for subsea cable seals
        u_jtube = p_hydro_kpa / j_tube_seal_capacity_kpa

        # 5. Ballast Header Slurry Pipe Pressure (ASME B31.3 Process Piping)
        ballast_pipe_r_mm = p.ballast_pipe_od_mm * 0.5
        pipe_hoop_stress_mpa = (p.ballast_pump_pressure_mpa * ballast_pipe_r_mm) / max(1.0, p.ballast_pipe_wt_mm)
        allowable_pipe_mpa = 0.60 * p.steel_yield_mpa  # ASME B31.3 basic allowable stress S
        u_pipe = pipe_hoop_stress_mpa / max(1.0, allowable_pipe_mpa)

        utils = {
            "Cylindrical Shell Hydrostatic Buckling": u_shell_buckling,
            "Cruciform Bulkhead Differential Flexure": u_bulkhead,
            "Cutting Skirt Seabed Tip Bearing": u_skirt,
            "J-Tube Penetration Waterstop Seal": u_jtube,
            "Ballast Slurry Pipe Hoop Stress": u_pipe,
        }
        gov_mode = max(utils, key=utils.get)
        ov_util = utils[gov_mode]
        status = "PASS" if ov_util <= 1.00 else "FAIL"

        return MarineGbsBallastCellReport(
            hydrostatic_pressure_kpa=p_hydro_kpa,
            shell_hoop_stress_mpa=shell_hoop_stress_mpa,
            shell_allowable_buckling_mpa=allowable_buckling_mpa,
            shell_buckling_utilization=u_shell_buckling,
            bulkhead_diff_pressure_kpa=p_bulkhead_diff_kpa,
            bulkhead_bending_stress_mpa=bulkhead_bending_stress_mpa,
            bulkhead_allowable_bending_mpa=allowable_bulkhead_mpa,
            bulkhead_utilization=u_bulkhead,
            skirt_tip_stress_mpa=skirt_tip_stress_mpa,
            skirt_allowable_tip_mpa=allowable_skirt_tip_mpa,
            skirt_utilization=u_skirt,
            j_tube_seal_pressure_kpa=p_hydro_kpa,
            j_tube_allowable_seal_kpa=j_tube_seal_capacity_kpa,
            j_tube_seal_utilization=u_jtube,
            ballast_pipe_hoop_stress_mpa=pipe_hoop_stress_mpa,
            ballast_pipe_allowable_mpa=allowable_pipe_mpa,
            ballast_pipe_utilization=u_pipe,
            overall_utilization=ov_util,
            status=status,
            governing_mode=gov_mode,
        )

    def generate_cad_elements(
        self,
        origin: Any = (0.0, 0.0, 0.0),
        params: Optional[MarineGbsBallastCellParameters] = None
    ) -> List[Dict[str, Any]]:
        """Generates 3D CAD parametric geometry elements for the GBS ballast cell (Component 1067)."""
        if isinstance(origin, MarineGbsBallastCellParameters):
            params = origin
            origin = (0.0, 0.0, 0.0)
        p = params or self.params
        ox, oy, oz = origin
        elements: List[Dict[str, Any]] = []

        # 1. Caisson Cylindrical Outer Shell Wall
        elements.append({
            "name": "Caisson Cylindrical Outer Shell",
            "type": "CAISSON_CYLINDRICAL_OUTER_SHELL",
            "origin": [ox, oy, oz],
            "diameter": p.cell_diameter_mm,
            "height": p.cell_height_mm,
            "thickness": p.composite_wall_thk_mm,
            "liner_thickness": p.steel_liner_thk_mm,
            "material": "C50/60 Composite Marine Shell",
            "color": "#475569",  # Slate Grey Marine Concrete
            "description": f"GBS cylindrical cell wall dia={p.cell_diameter_mm:.0f}mm H={p.cell_height_mm:.0f}mm t={p.composite_wall_thk_mm:.0f}mm",
        })

        # 2. Internal Cruciform Bulkhead Diaphragm X
        elements.append({
            "name": "Internal Cruciform Bulkhead Diaphragm X",
            "type": "CRUCIFORM_BULKHEAD_DIAPHRAGM_X",
            "origin": [ox - p.cell_diameter_mm * 0.5, oy, oz],
            "dimensions": [p.cell_diameter_mm, p.bulkhead_thk_mm, p.cell_height_mm],
            "material": p.steel_grade,
            "color": "#334155",  # Dark Steel Bulkhead
            "description": f"Transverse dividing bulkhead X t={p.bulkhead_thk_mm:.0f}mm spanning diameter",
        })

        # 3. Internal Cruciform Bulkhead Diaphragm Y
        elements.append({
            "name": "Internal Cruciform Bulkhead Diaphragm Y",
            "type": "CRUCIFORM_BULKHEAD_DIAPHRAGM_Y",
            "origin": [ox, oy - p.cell_diameter_mm * 0.5, oz],
            "dimensions": [p.bulkhead_thk_mm, p.cell_diameter_mm, p.cell_height_mm],
            "material": p.steel_grade,
            "color": "#334155",
            "description": f"Longitudinal dividing bulkhead Y t={p.bulkhead_thk_mm:.0f}mm creating 4 quadrants",
        })

        # 4. Bottom Steel Cutting Skirt Ring
        elements.append({
            "name": "Bottom Steel Cutting Skirt Ring",
            "type": "BOTTOM_STEEL_CUTTING_SKIRT_RING",
            "origin": [ox, oy, oz - p.skirt_depth_mm],
            "diameter": p.cell_diameter_mm,
            "depth": p.skirt_depth_mm,
            "thickness": p.skirt_thk_mm,
            "material": "S355ML Cutting Blade Skirt",
            "color": "#0f172a",  # Deep Charcoal Blade
            "description": f"Seabed penetration cutting skirt depth={p.skirt_depth_mm:.0f}mm t={p.skirt_thk_mm:.0f}mm",
        })

        # 5. Circumferential Ring Stiffeners Group
        elements.append({
            "name": "Circumferential Ring Stiffeners Group",
            "type": "CIRCUMFERENTIAL_RING_STIFFENERS_GROUP",
            "origin": [ox, oy, oz],
            "spacing": p.ring_stiffener_spacing_mm,
            "flange_width": p.ring_stiffener_flange_w_mm,
            "thickness": p.ring_stiffener_thk_mm,
            "material": p.steel_grade,
            "color": "#2563eb",  # Marine Stiffener Blue
            "description": f"Radial T-ring stiffener frames spaced at {p.ring_stiffener_spacing_mm:.0f}mm preventing hydrostatic buckling",
        })

        # 6. Top Cell Transition Ring Girder
        elements.append({
            "name": "Top Cell Transition Ring Girder",
            "type": "TOP_CELL_TRANSITION_RING_GIRDER",
            "origin": [ox, oy, oz + p.cell_height_mm - 600.0],
            "diameter": p.cell_diameter_mm,
            "width": p.transition_girder_width_mm,
            "height": 600.0,
            "material": p.steel_grade,
            "color": "#1d4ed8",  # Cobalt Girder
            "description": f"Heavy transition ring girder width={p.transition_girder_width_mm:.0f}mm interfacing roof dome",
        })

        # 7. Ballast Slurry Distribution Header Piping Ring
        elements.append({
            "name": "Ballast Distribution Header Ring Piping",
            "type": "BALLAST_HEADER_RING_PIPING",
            "origin": [ox, oy, oz + 1200.0],
            "pipe_od": p.ballast_pipe_od_mm,
            "wall_thickness": p.ballast_pipe_wt_mm,
            "material": "ASME B31.3 Carbon Steel Header",
            "color": "#ea580c",  # Industrial Safety Orange Piping
            "description": f"Ballast header ring OD={p.ballast_pipe_od_mm:.0f}mm Sch80 with isolation branch tees",
        })

        # 8. J-Tube Caisson Penetration Sleeve Conduit
        elements.append({
            "name": "J-Tube Penetration Sleeve Conduit",
            "type": "J_TUBE_PENETRATION_SLEEVE_CONDUIT",
            "origin": [ox + p.cell_diameter_mm * 0.35, oy, oz + 3000.0],
            "diameter": p.j_tube_sleeve_od_mm,
            "wall_thickness": p.j_tube_sleeve_wt_mm,
            "material": "Forged Waterstop Sleeve",
            "color": "#0d9488",  # Teal Conduit
            "description": f"Power cable J-tube sleeve OD={p.j_tube_sleeve_od_mm:.0f}mm with waterstop grout collars",
        })

        # 9. Seabed Concrete/Steel Shear Key Projections
        elements.append({
            "name": "Seabed Shear Key Projections",
            "type": "SEABED_SHEAR_KEY_PROJECTIONS",
            "origin": [ox, oy, oz - 400.0],
            "key_count": p.shear_key_count,
            "key_depth": 400.0,
            "material": "Cast Shear Keys",
            "color": "#64748b",  # Stone Cast
            "description": f"{p.shear_key_count}x Seabed shear keys anchoring base against horizontal sliding",
        })

        # 10. Exterior Sacrificial Cathodic Protection Anodes Band
        elements.append({
            "name": "Exterior Sacrificial Anodes Band",
            "type": "EXTERIOR_SACRIFICIAL_ANODES_BAND",
            "origin": [ox, oy, oz + 1000.0],
            "anode_count": 32,
            "material": "Al-Zn-In Flush Anodes",
            "color": "#cbd5e1",  # Zinc Silver
            "description": "32x Flush-mounted galvanic sacrificial anodes protecting external skirt and penetrations",
        })

        return elements
