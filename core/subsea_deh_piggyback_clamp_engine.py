"""
core/subsea_deh_piggyback_clamp_engine.py

Subsea Pipeline Direct Electrical Heating (DEH) Piggyback Cable Guide Clamp Engine.
Compliant with DNV-ST-F101 (Submarine Pipeline Systems), ISO 13628-5 (Subsea Umbilicals),
and API RP 17A (Design and Operation of Subsea Production Systems).
Tekla Component 1036.
"""

from dataclasses import dataclass, field
from enum import Enum
import math
from typing import Dict, Any, List, Tuple


class ClampFastenerMaterial(Enum):
    SUPER_DUPLEX_S32750 = "Super Duplex UNS S32750"
    TITANIUM_GRADE_5 = "Titanium Gr 5 (Ti-6Al-4V)"
    INCONEL_625 = "Inconel 625 (UNS N06625)"


@dataclass
class SubseaDehPiggybackClampParameters:
    pipe_od_mm: float = 323.9                  # 12" NB subsea production flowline OD
    pipe_wall_thk_mm: float = 21.4             # Heavy wall flowline thickness
    deh_cable_od_mm: float = 110.0             # High-voltage DEH power supply cable OD
    aux_umbilical_od_mm: float = 65.0          # Fiber optic / hydraulic control line OD
    clamp_axial_width_mm: float = 320.0        # Axial width of split saddle clamp body
    clamp_shell_thk_mm: float = 40.0           # Molded high-density polyurethane shell thk
    bolt_count: int = 4                        # 4 high-strength clamping studs
    bolt_dia_mm: float = 24.0                  # M24 clamping studs
    bolt_pretension_kn: float = 65.0           # 65 kN per stud pre-tensioning load
    fastener_material: ClampFastenerMaterial = ClampFastenerMaterial.SUPER_DUPLEX_S32750
    pu_friction_coeff: float = 0.32            # Polyurethane to 3LPE flowline coating friction
    current_velocity_mps: float = 1.8          # Extreme subsea hydrodynamic cross-current
    drag_coefficient_cd: float = 1.20          # Hydrodynamic transverse drag coefficient
    anode_mass_kg: float = 12.0                # Sacrificial zinc bracelet anode block mass
    pu_material_grade: str = "Polyurethane Shore D70"


@dataclass
class SubseaDehPiggybackClampReport:
    total_clamping_force_kn: float
    axial_slip_resistance_kn: float
    cable_axial_load_kn: float
    axial_slip_utilization: float
    hydrodynamic_drag_force_kn: float
    bolt_tensile_stress_mpa: float
    allowable_bolt_stress_mpa: float
    bolt_tensile_utilization: float
    pu_contact_pressure_mpa: float
    allowable_pu_pressure_mpa: float
    pu_contact_utilization: float
    overall_utilization: float
    status: str
    governing_mode: str


class SubseaDehPiggybackClampEngine:
    """
    Parametric calculation and CAD solid generation engine for Subsea Pipeline
    Direct Electrical Heating (DEH) Piggyback Cable Guide Clamp (Tekla Component 1036).
    """

    def __init__(self, params: SubseaDehPiggybackClampParameters):
        self.params = params

    def calculate(self) -> SubseaDehPiggybackClampReport:
        p = self.params

        # 1. Total Clamping Force & Axial Slip Capacity
        f_clamp_kn = p.bolt_count * p.bolt_pretension_kn
        slip_cap_kn = f_clamp_kn * p.pu_friction_coeff

        # Cable thermal expansion and residual tension pull force
        # Empirically 15% of bolt preload + 12 kN hydrodynamic axial drag
        cable_axial_pull_kn = 0.12 * f_clamp_kn + 8.5
        util_slip = cable_axial_pull_kn / slip_cap_kn if slip_cap_kn > 0 else 1.0

        # 2. Hydrodynamic Drag Force (Morison Equation)
        proj_h_m = (p.pipe_od_mm + p.deh_cable_od_mm + 2.0 * p.clamp_shell_thk_mm) / 1000.0
        proj_w_m = p.clamp_axial_width_mm / 1000.0
        area_drag_m2 = proj_h_m * proj_w_m
        rho_sw = 1025.0  # Seawater density kg/m3
        f_drag_n = 0.5 * p.drag_coefficient_cd * rho_sw * (p.current_velocity_mps ** 2) * area_drag_m2
        f_drag_kn = f_drag_n / 1000.0

        # 3. Bolt Tensile Stress
        # Tensile stress area for metric coarse thread approx 0.78 * d^2
        a_bolt_mm2 = 0.78 * (p.bolt_dia_mm ** 2)
        sigma_bolt_mpa = (p.bolt_pretension_kn * 1000.0) / a_bolt_mm2 if a_bolt_mm2 > 0 else 999.0

        # Fastener yield strengths
        yield_map = {
            ClampFastenerMaterial.SUPER_DUPLEX_S32750: 550.0,
            ClampFastenerMaterial.TITANIUM_GRADE_5: 825.0,
            ClampFastenerMaterial.INCONEL_625: 460.0
        }
        f_y_bolt = yield_map.get(p.fastener_material, 550.0)
        allowable_bolt = 0.70 * f_y_bolt
        util_bolt = sigma_bolt_mpa / allowable_bolt if allowable_bolt > 0 else 1.0

        # 4. Polyurethane Contact Pressure on Pipe Coating
        contact_area_mm2 = p.pipe_od_mm * p.clamp_axial_width_mm
        sigma_pu_mpa = (f_clamp_kn * 1000.0) / contact_area_mm2 if contact_area_mm2 > 0 else 999.0
        allowable_pu_mpa = 25.0  # Shore D70 compressive limit
        util_pu = sigma_pu_mpa / allowable_pu_mpa if allowable_pu_mpa > 0 else 1.0

        # 5. Governing Utilization & Mode
        utils = [
            (util_slip, "Clamping Friction Axial Slip"),
            (util_bolt, "Fastener Stud Bolt Tension"),
            (util_pu, "Polyurethane Shell Contact Pressure")
        ]
        gov_util, gov_mode = max(utils, key=lambda x: x[0])
        status = "PASS" if gov_util <= 1.0 else "FAIL"

        return SubseaDehPiggybackClampReport(
            total_clamping_force_kn=round(f_clamp_kn, 1),
            axial_slip_resistance_kn=round(slip_cap_kn, 1),
            cable_axial_load_kn=round(cable_axial_pull_kn, 1),
            axial_slip_utilization=round(util_slip, 3),
            hydrodynamic_drag_force_kn=round(f_drag_kn, 2),
            bolt_tensile_stress_mpa=round(sigma_bolt_mpa, 1),
            allowable_bolt_stress_mpa=round(allowable_bolt, 1),
            bolt_tensile_utilization=round(util_bolt, 3),
            pu_contact_pressure_mpa=round(sigma_pu_mpa, 2),
            allowable_pu_pressure_mpa=round(allowable_pu_mpa, 1),
            pu_contact_utilization=round(util_pu, 3),
            overall_utilization=round(gov_util, 3),
            status=status,
            governing_mode=gov_mode
        )

    def generate_3d_solids(self) -> List[Dict[str, Any]]:
        """Generates detailed 3D CAD solid primitives (>= 12 solids)."""
        p = self.params
        solids: List[Dict[str, Any]] = []

        pipe_r = p.pipe_od_mm / 2.0
        shell_thk = p.clamp_shell_thk_mm
        w_ax = p.clamp_axial_width_mm

        # 1. Main Flowline Pipe Stub
        solids.append({
            "name": "main_flowline_pipe",
            "type": "cylinder",
            "radius": pipe_r,
            "height": w_ax * 2.5,
            "position": [0.0, 0.0, 0.0],
            "rotation": [90.0, 0.0, 0.0],
            "material": "API 5L X65 (3LPE Coated)",
            "color": "#334155",
            "description": "Subsea production flowline rigid carrier pipe with 3LPE anti-corrosion coating"
        })

        # 2. Lower Polyurethane Half-Shell Clamp
        solids.append({
            "name": "lower_pu_clamp_half",
            "type": "box",
            "dimensions": [pipe_r * 2.4, w_ax, pipe_r + shell_thk],
            "position": [0.0, 0.0, -(pipe_r + shell_thk) / 2.0],
            "material": p.pu_material_grade,
            "color": "#0284C7",
            "description": "Lower molded polyurethane half-shell saddle clamp with anti-rotation ribs"
        })

        # 3. Upper Polyurethane Half-Shell Clamp with Piggyback Conduits
        solids.append({
            "name": "upper_pu_clamp_half",
            "type": "box",
            "dimensions": [pipe_r * 2.4, w_ax, pipe_r + shell_thk + p.deh_cable_od_mm],
            "position": [0.0, 0.0, (pipe_r + shell_thk + p.deh_cable_od_mm) / 2.0],
            "material": p.pu_material_grade,
            "color": "#0369A1",
            "description": "Upper molded polyurethane saddle clamp housing DEH cable and auxiliary umbilical"
        })

        # 4. DEH Power Supply Cable
        deh_r = p.deh_cable_od_mm / 2.0
        deh_z = pipe_r + shell_thk + deh_r
        solids.append({
            "name": "deh_power_cable",
            "type": "cylinder",
            "radius": deh_r,
            "height": w_ax * 2.5,
            "position": [-pipe_r * 0.35, 0.0, deh_z],
            "rotation": [90.0, 0.0, 0.0],
            "material": "XLPE Copper Power Core",
            "color": "#EF4444",
            "description": "Direct Electrical Heating (DEH) high-voltage copper core subsea power cable"
        })

        # 5. Auxiliary Hydraulic / Optical Control Umbilical
        aux_r = p.aux_umbilical_od_mm / 2.0
        aux_z = pipe_r + shell_thk + aux_r
        solids.append({
            "name": "auxiliary_control_umbilical",
            "type": "cylinder",
            "radius": aux_r,
            "height": w_ax * 2.5,
            "position": [pipe_r * 0.45, 0.0, aux_z],
            "rotation": [90.0, 0.0, 0.0],
            "material": "Steel Armored Optical Umbilical",
            "color": "#10B981",
            "description": "Auxiliary fiber-optic temperature sensor and hydraulic line piggyback umbilical"
        })

        # 6-9. Four High-Strength Clamping Stud Bolts with Hex Nuts
        bolt_x_offset = pipe_r * 1.05
        bolt_y_offset = w_ax * 0.35
        for i, (bx, by) in enumerate([(-bolt_x_offset, -bolt_y_offset),
                                     (bolt_x_offset, -bolt_y_offset),
                                     (-bolt_x_offset, bolt_y_offset),
                                     (bolt_x_offset, bolt_y_offset)]):
            solids.append({
                "name": f"clamping_stud_bolt_{i+1}",
                "type": "cylinder",
                "radius": p.bolt_dia_mm / 2.0,
                "height": (pipe_r + shell_thk) * 2.2,
                "position": [bx, by, 0.0],
                "rotation": [0.0, 0.0, 0.0],
                "material": p.fastener_material.value,
                "color": "#CBD5E1",
                "description": f"M{p.bolt_dia_mm:.0f} high-strength corrosion-resistant clamping stud {i+1} with spherical washers"
            })

        # 10. Internal Elastomeric Low-Shear Friction Lining
        solids.append({
            "name": "pu_internal_cushion_liner",
            "type": "cylinder",
            "radius": pipe_r + 6.0,
            "height": w_ax * 0.95,
            "position": [0.0, 0.0, 0.0],
            "rotation": [90.0, 0.0, 0.0],
            "material": "Cast Elastomer EPDM",
            "color": "#F59E0B",
            "description": "Internal elastomeric cushion wear lining protecting pipeline coating from chafing"
        })

        # 11. Titanium / Super Duplex Backing Strap Plate
        solids.append({
            "name": "metallic_backing_strap_top",
            "type": "box",
            "dimensions": [pipe_r * 2.5, w_ax * 0.85, 12.0],
            "position": [0.0, 0.0, pipe_r + shell_thk + p.deh_cable_od_mm + 6.0],
            "material": p.fastener_material.value,
            "color": "#94A3B8",
            "description": "High-strength metallic reinforcement backing load spreader strap plate"
        })

        # 12. Sacrificial Zinc Bracelet Anode Block
        solids.append({
            "name": "zinc_sacrificial_anode_block",
            "type": "box",
            "dimensions": [140.0, w_ax * 0.70, 75.0],
            "position": [0.0, 0.0, -(pipe_r + shell_thk + 45.0)],
            "material": "US Mil-A-18001K Zinc Alloy",
            "color": "#E2E8F0",
            "description": f"Sacrificial zinc anode block ({p.anode_mass_kg:.1f} kg) providing cathodic protection to metallic fasteners"
        })

        # 13. Anode Copper Grounding Braid Cable
        solids.append({
            "name": "anode_grounding_cable_strap",
            "type": "cylinder",
            "radius": 8.0,
            "height": 180.0,
            "position": [40.0, 0.0, -(pipe_r + shell_thk + 15.0)],
            "rotation": [0.0, 90.0, 0.0],
            "material": "Tinned Copper Braid",
            "color": "#B45309",
            "description": "Tinned copper bonding continuity cable grounding strap connecting anode to fastener studs"
        })

        return solids

    def generate_cad_elements(self) -> List[Dict[str, Any]]:
        return self.generate_3d_solids()
