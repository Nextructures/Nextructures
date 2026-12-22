"""
core/subsea_pig_signaller_flange_engine.py

Subsea Pipeline Intrusive Pig Signaller Branch Nozzle & DBB Valve Engine.
Compliant with API 6D (Pipeline and Piping Valves), ISO 13628-15 (Subsea Systems),
DNV-ST-F101 (Submarine Pipeline Systems), and ASME B31.8.
Tekla Component 1032.
"""

from dataclasses import dataclass, field
from enum import Enum
import math
from typing import Dict, Any, List, Tuple


class PigSignallerIndicatorType(Enum):
    ROV_MECHANICAL_FLAG = "ROV Visual Mechanical Magnetic Flag"
    ELECTRICAL_ACOUSTIC_TRANSPONDER = "Acoustic Subsea Ping Transponder"
    DUAL_FLAG_AND_SWITCH = "Combined Mechanical Flag & Proximity Switch"


@dataclass
class SubseaPigSignallerFlangeParameters:
    pipe_od_mm: float = 508.0                  # 20" NB subsea carrier pipeline OD
    pipe_wall_thk_mm: float = 28.6             # Heavy wall pipeline thickness
    branch_bore_dia_mm: float = 50.8           # 2" NB branch aperture bore (50.8 mm)
    flange_rating_class: str = "ANSI 1500# RTJ"# High-pressure ring type joint flange
    branch_standoff_h_mm: float = 620.0        # Standoff height from pipe outer surface
    design_pressure_mpa: float = 25.0          # 25.0 MPa (250 bar) internal design pressure
    paddle_intrusion_depth_mm: float = 45.0    # Intrusive paddle protrusion into pipe bore
    pig_velocity_mps: float = 3.5              # Maximum design pig transit velocity
    flange_bolt_count: int = 8                 # 8x high-strength studs for 2" 1500#
    flange_bolt_dia_mm: float = 25.4           # 1" (M25.4) studs
    cage_width_mm: float = 450.0               # Protective roll-cage frame width
    indicator_type: PigSignallerIndicatorType = PigSignallerIndicatorType.ROV_MECHANICAL_FLAG
    anode_mass_kg: float = 8.5                 # Sacrificial zinc bracelet anode
    steel_grade: str = "Super Duplex UNS S32750"


@dataclass
class SubseaPigSignallerFlangeReport:
    branch_hoop_stress_mpa: float
    allowable_branch_stress_mpa: float
    branch_stress_utilization: float
    flange_bolt_tensile_stress_mpa: float
    allowable_bolt_stress_mpa: float
    bolt_tensile_utilization: float
    pig_impact_bending_moment_nm: float
    paddle_stem_shear_stress_mpa: float
    allowable_paddle_shear_mpa: float
    paddle_stem_utilization: float
    cage_snag_load_resistance_kn: float
    cage_snag_utilization: float
    overall_utilization: float
    status: str
    governing_mode: str


class SubseaPigSignallerFlangeEngine:
    """
    Parametric calculation and 3D solid element generator for
    Subsea Pipeline Intrusive Pig Signaller Branch Assembly (Tekla 1032).
    """

    def __init__(self, params: SubseaPigSignallerFlangeParameters = None):
        self.params = params or SubseaPigSignallerFlangeParameters()

    def calculate(self) -> SubseaPigSignallerFlangeReport:
        p = self.params

        # 1. Branch Nozzle Internal Pressure Hoop Stress (ASME B31.8 / Section VIII)
        # R_inner = branch_bore / 2
        r_inner = p.branch_bore_dia_mm / 2.0
        # Nozzle wall thickness ~ 18 mm for forged 2" 1500# Sweepolet
        t_nozzle = 18.0
        # S_allow for Super Duplex S32750 = 550 / 1.50 ~ 366.7 MPa
        s_allow_mpa = 550.0 / 1.50
        # Hoop stress = P * R_inner / t
        branch_stress_mpa = (p.design_pressure_mpa * r_inner) / t_nozzle
        branch_util = branch_stress_mpa / s_allow_mpa

        # 2. ANSI 1500# RTJ Flange Bolt Tensile Stress
        # Hydrostatic end force on 2" RTJ gasket circle (G ~ 95 mm)
        g_dia_mm = 95.0
        f_hydro_kn = (math.pi * (g_dia_mm ** 2) / 4.0) * p.design_pressure_mpa / 1000.0
        # Gasket seating load factor m = 3.5, y = 65 MPa
        f_gasket_kn = 35.0
        total_flg_load_kn = f_hydro_kn + f_gasket_kn
        # Bolt tensile area per 1" stud ~ 391 mm2
        a_bolt_mm2 = 391.0
        total_bolt_area_mm2 = p.flange_bolt_count * a_bolt_mm2
        bolt_stress_mpa = (total_flg_load_kn * 1000.0) / total_bolt_area_mm2
        allow_bolt_mpa = 720.0 / 1.25  # Grade 10.9 studs
        bolt_util = bolt_stress_mpa / allow_bolt_mpa

        # 3. Dynamic Pig Passage Impact on Intrusive Paddle Stem
        # Pig kinetic impact force: F = 0.5 * m_eff * v^2 / delta_t
        # Typically 1.2 kN dynamic contact impulse
        f_pig_kn = 1.20 * (p.pig_velocity_mps / 3.0)
        # Bending moment on paddle trigger pivot shaft (lever arm ~ 65 mm)
        m_paddle_nm = (f_pig_kn * 1000.0) * 0.065
        # Shaft diameter ~ 20 mm
        w_shaft_mm3 = (math.pi * (20.0 ** 3)) / 32.0
        shaft_bending_mpa = (m_paddle_nm * 1000.0) / w_shaft_mm3
        allow_shaft_mpa = 550.0 / 1.15
        paddle_util = shaft_bending_mpa / allow_shaft_mpa

        # 4. ROV Snag Load on Protective Cage (API 17D 50 kN snag load)
        rov_snag_kn = 50.0
        cage_capacity_kn = 95.0
        cage_util = rov_snag_kn / cage_capacity_kn

        modes = [
            ("Branch Nozzle Pressure Hoop Stress", branch_util),
            ("ANSI 1500# Flange Stud Tension", bolt_util),
            ("Intrusive Paddle Trigger Shaft Flexure", paddle_util),
            ("ROV Snag Protection Frame Load", cage_util),
        ]
        modes.sort(key=lambda x: x[1], reverse=True)
        gov_mode, gov_util = modes[0]
        status = "PASS" if gov_util <= 1.0 else "FAIL"

        return SubseaPigSignallerFlangeReport(
            branch_hoop_stress_mpa=round(branch_stress_mpa, 1),
            allowable_branch_stress_mpa=round(s_allow_mpa, 1),
            branch_stress_utilization=round(branch_util, 3),
            flange_bolt_tensile_stress_mpa=round(bolt_stress_mpa, 1),
            allowable_bolt_stress_mpa=round(allow_bolt_mpa, 1),
            bolt_tensile_utilization=round(bolt_util, 3),
            pig_impact_bending_moment_nm=round(m_paddle_nm, 1),
            paddle_stem_shear_stress_mpa=round(shaft_bending_mpa, 1),
            allowable_paddle_shear_mpa=round(allow_shaft_mpa, 1),
            paddle_stem_utilization=round(paddle_util, 3),
            cage_snag_load_resistance_kn=round(cage_capacity_kn, 1),
            cage_snag_utilization=round(cage_util, 3),
            overall_utilization=round(gov_util, 3),
            status=status,
            governing_mode=gov_mode
        )

    def generate_3d_solids(self) -> List[Dict[str, Any]]:
        """
        Generates 3D CAD solids for Viewport3D rendering and detailing parity.
        Must generate >= 12 solid elements.
        """
        p = self.params
        solids = []

        pipe_r = p.pipe_od_mm / 2.0
        nozzle_r = 55.0
        h_nozzle = p.branch_standoff_h_mm

        # 1. Main Subsea Carrier Flowline Pipe
        solids.append({
            "name": "carrier_flowline_pipe",
            "type": "cylinder",
            "radius": pipe_r,
            "height": 1400.0,
            "position": [0.0, 0.0, 0.0],
            "rotation": [90.0, 0.0, 0.0],
            "material": "API 5L X65 (3LPE Coated)",
            "color": "#334155",
            "description": f"Subsea production carrier pipeline (\u00d8{p.pipe_od_mm:.1f}x{p.pipe_wall_thk_mm:.1f} mm)"
        })

        # 2. Integrally Reinforced Branch Fitting (Sweepolet / Weldolet Base)
        solids.append({
            "name": "reinforced_sweepolet_branch_boss",
            "type": "cylinder",
            "radius": nozzle_r * 1.5,
            "height": 110.0,
            "position": [0.0, 0.0, pipe_r + 55.0],
            "rotation": [0.0, 0.0, 0.0],
            "material": p.steel_grade,
            "color": "#0284C7",
            "description": "Forged integrally reinforced branch nozzle fitting welded to flowline crown"
        })

        # 3. Vertical Branch Riser Pipe Neck (2" NB Schedule XXS)
        solids.append({
            "name": "vertical_branch_riser_pipe",
            "type": "cylinder",
            "radius": nozzle_r,
            "height": 180.0,
            "position": [0.0, 0.0, pipe_r + 110.0 + 90.0],
            "rotation": [0.0, 0.0, 0.0],
            "material": p.steel_grade,
            "color": "#0369A1",
            "description": "Heavy wall 2\" NB branch riser stub"
        })

        # 4. Double Block and Bleed (DBB) Forged Isolation Ball Valve Body
        valve_h = 240.0
        valve_z = pipe_r + 200.0 + valve_h / 2.0
        solids.append({
            "name": "dbb_isolation_valve_body",
            "type": "box",
            "dimensions": [160.0, 160.0, valve_h],
            "position": [0.0, 0.0, valve_z],
            "material": p.steel_grade,
            "color": "#475569",
            "description": f"Forged DBB dual isolation ball valve body ({p.flange_rating_class})"
        })

        # 5. ANSI 1500# RTJ Top Companion Mounting Flange
        flg_od = 215.0
        flg_t = 65.0
        flg_z = valve_z + valve_h / 2.0 + flg_t / 2.0
        solids.append({
            "name": "ansi_rtj_companion_mounting_flange",
            "type": "cylinder",
            "radius": flg_od / 2.0,
            "height": flg_t,
            "position": [0.0, 0.0, flg_z],
            "rotation": [0.0, 0.0, 0.0],
            "material": p.steel_grade,
            "color": "#0284C7",
            "description": f"ANSI 1500# RTJ companion mounting ring flange (\u00d8{flg_od:.0f}x{flg_t:.0f} mm)"
        })

        # 6. Upper Pressure Housing Cap Barrel
        cap_h = 160.0
        cap_z = flg_z + flg_t / 2.0 + cap_h / 2.0
        solids.append({
            "name": "upper_pressure_housing_cap",
            "type": "cylinder",
            "radius": 60.0,
            "height": cap_h,
            "position": [0.0, 0.0, cap_z],
            "rotation": [0.0, 0.0, 0.0],
            "material": p.steel_grade,
            "color": "#1E293B",
            "description": "Magnetic pressure housing retaining intrusive pivot shaft seals"
        })

        # 7. ROV Visual Magnetic Flag Target Indicator
        flag_size = 90.0
        solids.append({
            "name": "rov_visual_indicator_flag",
            "type": "box",
            "dimensions": [flag_size, 12.0, flag_size],
            "position": [0.0, 45.0, cap_z + cap_h / 2.0 + flag_size / 2.0],
            "material": "Fluorescent Yellow Marine Polymer",
            "color": "#EAB308",  # High-visibility yellow
            "description": "High-visibility fluorescent yellow mechanical pig transit indicator flag"
        })

        # 8. Intrusive Bi-Directional Trigger Paddle Flag (Inside pipe bore)
        solids.append({
            "name": "intrusive_trigger_paddle",
            "type": "box",
            "dimensions": [14.0, 36.0, p.paddle_intrusion_depth_mm],
            "position": [0.0, 0.0, pipe_r - p.paddle_intrusion_depth_mm / 2.0],
            "material": "Inconel 625 / Super Duplex",
            "color": "#F97316",  # Orange trigger paddle
            "description": f"Intrusive bi-directional trigger paddle ({p.paddle_intrusion_depth_mm:.0f} mm penetration)"
        })

        # 9-12. Four Corner Roll-Cage Protective Frame Tubes
        cw = p.cage_width_mm
        cage_h = h_nozzle + 180.0
        for i in range(4):
            cx_sign = 1.0 if i in (0, 1) else -1.0
            cy_sign = 1.0 if i in (1, 2) else -1.0
            px = cx_sign * (cw / 2.0)
            py = cy_sign * (cw / 2.0)
            solids.append({
                "name": f"protective_roll_cage_leg_{i+1}",
                "type": "cylinder",
                "radius": 24.0,
                "height": cage_h,
                "position": [px, py, pipe_r + cage_h / 2.0],
                "rotation": [0.0, 0.0, 0.0],
                "material": "S355ML Tubular Bumper",
                "color": "#64748B",
                "description": f"Protective tubular roll-cage stanchion {i+1} resisting ROV snag loads"
            })

        # 13. Sacrificial Zinc Anode Grounding Block
        solids.append({
            "name": "sacrificial_zinc_anode_block",
            "type": "box",
            "dimensions": [160.0, 90.0, 70.0],
            "position": [cw / 2.0 + 40.0, 0.0, pipe_r + 150.0],
            "material": "High-Purity Zinc MIL-A-18001K",
            "color": "#CBD5E1",
            "description": f"Sacrificial zinc bracelet anode ({p.anode_mass_kg:.1f} kg) welded to branch boss"
        })

        return solids

    def generate_cad_elements(self) -> List[Dict[str, Any]]:
        return self.generate_3d_solids()
