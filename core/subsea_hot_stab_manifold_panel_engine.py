"""
core/subsea_hot_stab_manifold_panel_engine.py

Subsea ROV Dual-Port Hot-Stab Hydraulic Interface Manifold Panel Engine.
Compliant with API Spec 17D (Subsea Wellhead and Tree Equipment),
ISO 13628-8 (Remotely Operated Vehicle Interfaces), and NORSOK U-001.
Tekla Component 1031.
"""

from dataclasses import dataclass, field
from enum import Enum
import math
from typing import Dict, Any, List, Tuple


class HotStabReceptacleType(Enum):
    API_17D_TYPE_4_DUAL_PORT = "API 17D Type 4 Dual-Port (High-Flow)"
    API_17D_TYPE_1_SINGLE_PORT = "API 17D Type 1 Single-Port"
    HIGH_PRESSURE_MULTI_PORT = "10,000 psi Multi-Port High Pressure"


@dataclass
class SubseaHotStabManifoldPanelParameters:
    panel_height_mm: float = 800.0             # ROV interface panel height
    panel_width_mm: float = 650.0              # ROV interface panel width
    panel_plate_thk_mm: float = 12.0           # 316L stainless steel panel plate thickness
    receptacle_type: HotStabReceptacleType = HotStabReceptacleType.API_17D_TYPE_4_DUAL_PORT
    receptacle_bore_dia_mm: float = 38.1       # 1.5" standard API 17D receptacle bore
    design_pressure_mpa: float = 34.5          # 34.5 MPa (5,000 psi) hydraulic circuit rating
    grab_bar_dia_mm: float = 38.1              # ROV grab rail tubular diameter
    grab_bar_standoff_mm: float = 150.0        # Standoff clearance for ROV manipulator claw
    rov_push_force_kn: float = 5.0             # ROV docking push/impact load
    rov_manipulator_torque_knm: float = 3.0    # Accidental torque from ROV manipulator
    valve_count: int = 2                       # 2 isolation needle valves
    anode_mass_kg: float = 6.0                 # Sacrificial zinc anode
    steel_grade: str = "316L Stainless Steel"


@dataclass
class SubseaHotStabManifoldPanelReport:
    receptacle_hoop_stress_mpa: float
    allowable_receptacle_stress_mpa: float
    receptacle_stress_utilization: float
    grab_bar_bending_stress_mpa: float
    allowable_grab_bar_stress_mpa: float
    grab_bar_utilization: float
    panel_plate_bending_stress_mpa: float
    allowable_panel_stress_mpa: float
    panel_plate_utilization: float
    overall_utilization: float
    status: str
    governing_mode: str


class SubseaHotStabManifoldPanelEngine:
    """
    Parametric calculation and 3D solid element generator for
    Subsea ROV Dual-Port Hot-Stab Hydraulic Interface Manifold Panel (Tekla 1031).
    """

    def __init__(self, params: SubseaHotStabManifoldPanelParameters = None):
        self.params = params or SubseaHotStabManifoldPanelParameters()

    def calculate(self) -> SubseaHotStabManifoldPanelReport:
        p = self.params

        # 1. Receptacle Barrel Hydraulic Pressure Hoop Stress (ASME VIII / API 17D)
        # R_inner = bore / 2, wall thickness ~ 22 mm for forged Nitronic 50 / Super Duplex
        r_inner_mm = p.receptacle_bore_dia_mm / 2.0
        t_receptacle_mm = 22.0
        recept_stress_mpa = (p.design_pressure_mpa * r_inner_mm) / t_receptacle_mm
        allow_recept_mpa = 550.0 / 1.50  # Super Duplex / Nitronic 50
        recept_util = recept_stress_mpa / allow_recept_mpa

        # 2. ROV Grab Rail Bending Stress under Manipulator Docking Force
        # Grab bar supported by dual standoff brackets; span between brackets = panel_width * 0.55
        span_bracket_m = (p.panel_width_mm * 0.55) / 1000.0
        # Continuous tubular with bracket support (M = P * L / 8) + localized torsional transfer
        m_grab_knm = (p.rov_push_force_kn * span_bracket_m) / 8.0 + (p.rov_manipulator_torque_knm * 0.05)
        # Section modulus CHS 38.1x3.2: W ~ 3.1 cm3 = 3.1e-6 m3
        w_grab_m3 = 0.0000031
        grab_stress_mpa = (m_grab_knm * 1000.0) / (w_grab_m3 * 1e6)
        allow_grab_mpa = 240.0 / 1.15  # 316L stainless steel yield ~ 240 MPa
        grab_util = grab_stress_mpa / allow_grab_mpa

        # 3. Panel Backing Plate Flexure under Center Docking Force
        # Plate bending under central push load: M ~ F / 4
        span_m = p.panel_width_mm / 1000.0
        m_plate_knm = (p.rov_push_force_kn * (span_m * 0.5)) / 4.0
        # Effective width ~ 350 mm, t = 12 mm
        w_plate_mm3 = (350.0 * (p.panel_plate_thk_mm ** 2)) / 6.0
        plate_stress_mpa = (m_plate_knm * 1e6) / w_plate_mm3
        allow_plate_mpa = 240.0 / 1.15
        plate_util = plate_stress_mpa / allow_plate_mpa

        modes = [
            ("ROV Grab Bar Manipulator Flexure", grab_util),
            ("Receptacle Hydraulic Pressure Hoop Stress", recept_util),
            ("Panel Backing Plate Docking Bending", plate_util),
        ]
        modes.sort(key=lambda x: x[1], reverse=True)
        gov_mode, gov_util = modes[0]
        status = "PASS" if gov_util <= 1.0 else "FAIL"

        return SubseaHotStabManifoldPanelReport(
            receptacle_hoop_stress_mpa=round(recept_stress_mpa, 1),
            allowable_receptacle_stress_mpa=round(allow_recept_mpa, 1),
            receptacle_stress_utilization=round(recept_util, 3),
            grab_bar_bending_stress_mpa=round(grab_stress_mpa, 1),
            allowable_grab_bar_stress_mpa=round(allow_grab_mpa, 1),
            grab_bar_utilization=round(grab_util, 3),
            panel_plate_bending_stress_mpa=round(plate_stress_mpa, 1),
            allowable_panel_stress_mpa=round(allow_plate_mpa, 1),
            panel_plate_utilization=round(plate_util, 3),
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

        ph = p.panel_height_mm
        pw = p.panel_width_mm
        pt = p.panel_plate_thk_mm

        # 1. Main 316L Stainless Steel Panel Backing Plate
        solids.append({
            "name": "hotstab_panel_backing_plate",
            "type": "box",
            "dimensions": [pw, pt, ph],
            "position": [0.0, pt / 2.0, 0.0],
            "material": p.steel_grade,
            "color": "#334155",
            "description": f"Subsea ROV hydraulic intervention interface backing plate ({pw:.0f}x{ph:.0f}x{pt:.0f} mm)"
        })

        # 2. High-Visibility Yellow Marine Face Marker Sheet
        solids.append({
            "name": "marine_yellow_marking_overlay",
            "type": "box",
            "dimensions": [pw * 0.94, 3.0, ph * 0.94],
            "position": [0.0, -1.5, 0.0],
            "material": "Fluorescent Yellow Marine Polyurethane",
            "color": "#EAB308",  # High-visibility ROV yellow
            "description": "High-visibility fluorescent yellow faceplate with subsea alignment markings"
        })

        # 3. API 17D Type 4 Female Hot-Stab Receptacle Body
        rec_od = 120.0
        rec_len = 220.0
        solids.append({
            "name": "api_17d_female_hotstab_receptacle",
            "type": "cylinder",
            "radius": rec_od / 2.0,
            "height": rec_len,
            "position": [0.0, -rec_len / 2.0, 60.0],
            "rotation": [90.0, 0.0, 0.0],
            "material": "Nitronic 50 / Super Duplex",
            "color": "#0284C7",
            "description": f"API 17D Type 4 dual-port female hot-stab receptacle barrel ({p.design_pressure_mpa:.1f} MPa)"
        })

        # 4. Receptacle Front Guide Funnel Cone
        solids.append({
            "name": "receptacle_lead_in_guide_funnel",
            "type": "cylinder",
            "radius": rec_od * 0.85,
            "height": 45.0,
            "position": [0.0, -rec_len - 22.5, 60.0],
            "rotation": [90.0, 0.0, 0.0],
            "material": "Super Duplex UNS S32750",
            "color": "#0369A1",
            "description": "ROV stab male nose lead-in guide entry funnel"
        })

        # 5. Dual Hydraulic Isolation Needle Valve 1 (Left)
        solids.append({
            "name": "isolation_needle_valve_1",
            "type": "box",
            "dimensions": [70.0, 70.0, 110.0],
            "position": [-160.0, -35.0, 60.0],
            "material": "316L Stainless Steel",
            "color": "#475569",
            "description": "Port A high-pressure hydraulic circuit isolation needle valve"
        })

        # 6. Dual Hydraulic Isolation Needle Valve 2 (Right)
        solids.append({
            "name": "isolation_needle_valve_2",
            "type": "box",
            "dimensions": [70.0, 70.0, 110.0],
            "position": [160.0, -35.0, 60.0],
            "material": "316L Stainless Steel",
            "color": "#475569",
            "description": "Port B high-pressure hydraulic circuit isolation needle valve"
        })

        # 7. ROV T-Bar Valve Handle 1 (Left)
        solids.append({
            "name": "rov_tbar_valve_handle_1",
            "type": "box",
            "dimensions": [140.0, 24.0, 32.0],
            "position": [-160.0, -85.0, 60.0],
            "material": "API 17D Standard T-Bar Handle",
            "color": "#F97316",  # Bright orange handle
            "description": "API 17D standard T-bar handle for ROV manipulator quarter-turn actuation"
        })

        # 8. ROV T-Bar Valve Handle 2 (Right)
        solids.append({
            "name": "rov_tbar_valve_handle_2",
            "type": "box",
            "dimensions": [140.0, 24.0, 32.0],
            "position": [160.0, -85.0, 60.0],
            "material": "API 17D Standard T-Bar Handle",
            "color": "#F97316",  # Bright orange handle
            "description": "API 17D standard T-bar handle for ROV manipulator quarter-turn actuation"
        })

        # 9. Horizontal ROV Tubular Grab Rail (Front)
        gb_d = p.grab_bar_dia_mm
        gb_so = p.grab_bar_standoff_mm
        solids.append({
            "name": "rov_docking_grab_rail_tube",
            "type": "cylinder",
            "radius": gb_d / 2.0,
            "height": pw * 0.88,
            "position": [0.0, -gb_so, -ph * 0.32],
            "rotation": [0.0, 90.0, 0.0],
            "material": "CHS 38.1x3.2 316L Stainless",
            "color": "#CBD5E1",
            "description": f"Standardized ROV manipulator docking grab bar (\u00d8{gb_d:.1f} mm)"
        })

        # 10. Grab Rail Left Standoff Bracket
        solids.append({
            "name": "grab_rail_standoff_bracket_left",
            "type": "box",
            "dimensions": [30.0, gb_so, 40.0],
            "position": [-pw * 0.38, -gb_so / 2.0, -ph * 0.32],
            "material": p.steel_grade,
            "color": "#475569",
            "description": "Left standoff support bracket anchoring grab rail"
        })

        # 11. Grab Rail Right Standoff Bracket
        solids.append({
            "name": "grab_rail_standoff_bracket_right",
            "type": "box",
            "dimensions": [30.0, gb_so, 40.0],
            "position": [pw * 0.38, -gb_so / 2.0, -ph * 0.32],
            "material": p.steel_grade,
            "color": "#475569",
            "description": "Right standoff support bracket anchoring grab rail"
        })

        # 12. Rear Hydraulic Tubing Distribution Block
        solids.append({
            "name": "rear_hydraulic_tubing_manifold_block",
            "type": "box",
            "dimensions": [220.0, 90.0, 140.0],
            "position": [0.0, pt + 45.0, 60.0],
            "material": "Forged 316L Distribution Manifold",
            "color": "#1E293B",
            "description": "Rear hydraulic distribution block connecting 3/8\" high-pressure tubing lines"
        })

        # 13. Sacrificial Zinc Anode Grounding Block
        solids.append({
            "name": "sacrificial_zinc_anode_block",
            "type": "box",
            "dimensions": [120.0, 60.0, 60.0],
            "position": [0.0, -30.0, ph * 0.40],
            "material": "Sacrificial Zinc MIL-A-18001K",
            "color": "#E2E8F0",
            "description": f"Sacrificial zinc anode ({p.anode_mass_kg:.1f} kg) ensuring panel cathodic protection"
        })

        return solids

    def generate_cad_elements(self) -> List[Dict[str, Any]]:
        return self.generate_3d_solids()
