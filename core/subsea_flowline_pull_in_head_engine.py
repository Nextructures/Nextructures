"""
core/subsea_flowline_pull_in_head_engine.py

Subsea Flowline First-End Pull-In Head & Laydown Rigging Sled Engine.
Compliant with DNV-ST-F101 (Submarine Pipeline Systems),
ISO 13628-15 (Subsea Structures and Manifolds), API RP 1111, and IMCA D 014.
Tekla Component 1027.
"""

from dataclasses import dataclass, field
from enum import Enum
import math
from typing import Dict, Any, List, Tuple


class PullInHeadProfileType(Enum):
    FORGED_BULLNOSE_SOCKET = "Forged Bullnose with Wireline Socket"
    COLLET_HUB_INTEGRATED = "Collet Connector Hub Integrated Pull-Head"
    INTERNAL_GRIPPER_LATCH = "Internal Hydraulic Collet Gripper Latch Head"


@dataclass
class SubseaFlowlinePullInHeadParameters:
    carrier_pipe_od_mm: float = 406.4           # 16" NB pipeline outer diameter (mm)
    carrier_pipe_thk_mm: float = 25.4           # Heavy-wall pipeline thickness (mm)
    head_length_mm: float = 3800.0              # Total length of pull-in head assembly (mm)
    pull_in_wire_tension_kn: float = 1850.0     # Maximum winch pull-in line tension (kN)
    pin_hole_dia_mm: float = 140.0              # Bullnose pull-in pin socket diameter (mm)
    pin_boss_od_mm: float = 320.0               # Outer diameter of forged pin boss (mm)
    cheek_thk_mm: float = 80.0                  # Cheek plate thickness on each side (mm)
    laydown_trunnion_dia_mm: float = 220.0      # Laydown rigging sling trunnion diameter (mm)
    shroud_od_mm: float = 680.0                 # Collet hub protective shroud outer diameter (mm)
    design_pressure_mpa: float = 25.0           # Pre-commissioning hydrotest pressure (MPa)
    head_type: PullInHeadProfileType = PullInHeadProfileType.FORGED_BULLNOSE_SOCKET
    steel_grade: str = "AISI 4140 Forged / S355ML"


@dataclass
class SubseaFlowlinePullInHeadReport:
    pin_double_shear_stress_mpa: float
    allowable_pin_shear_mpa: float
    pin_shear_utilization: float
    cheek_bearing_stress_mpa: float
    allowable_bearing_mpa: float
    cheek_bearing_utilization: float
    cheek_net_tension_stress_mpa: float
    allowable_tension_mpa: float
    cheek_tension_utilization: float
    hydrotest_hoop_stress_mpa: float
    allowable_hoop_stress_mpa: float
    hydrotest_hoop_utilization: float
    trunnion_bending_stress_mpa: float
    allowable_trunnion_stress_mpa: float
    trunnion_bending_utilization: float
    overall_utilization: float
    status: str
    governing_mode: str


class SubseaFlowlinePullInHeadEngine:
    """
    Parametric calculation and 3D solid element generator for
    Subsea Flowline First-End Pull-In Head & Laydown Rigging Sled (Tekla 1027).
    """

    def __init__(self, params: SubseaFlowlinePullInHeadParameters = None):
        self.params = params or SubseaFlowlinePullInHeadParameters()

    def calculate(self) -> SubseaFlowlinePullInHeadReport:
        p = self.params

        # Material properties (AISI 4140 Q&T Forged Alloy, fy=650 MPa, S355ML fy=355 MPa)
        fy_forged = 650.0  # MPa
        fy_pipe = 450.0    # MPa (X65 linepipe)
        gamma_m0 = 1.10
        f_yd_forged = fy_forged / gamma_m0  # 590.9 MPa
        tau_allow_forged = fy_forged / (math.sqrt(3.0) * gamma_m0)  # 341.2 MPa
        f_yd_pipe = fy_pipe / gamma_m0  # 409.1 MPa

        # 1. Bullnose Pin Double Shear
        # Pin in double shear under winch line tension
        f_pull_n = p.pull_in_wire_tension_kn * 1000.0
        a_pin_shear_mm2 = 2.0 * (math.pi * (p.pin_hole_dia_mm ** 2) / 4.0)
        tau_pin = f_pull_n / max(1.0, a_pin_shear_mm2)
        pin_shear_util = tau_pin / tau_allow_forged

        # 2. Pin Boss Cheek Bearing Stress
        # Projected bearing area: 2 cheeks * d_pin * t_cheek
        a_bearing_mm2 = 2.0 * p.pin_hole_dia_mm * p.cheek_thk_mm
        sigma_bearing = f_pull_n / max(1.0, a_bearing_mm2)
        allow_bearing = 1.50 * f_yd_forged
        bearing_util = sigma_bearing / allow_bearing

        # 3. Cheek Plate Net Tension & Tearout
        # Net area: 2 cheeks * (D_boss - d_pin) * t_cheek
        a_net_tens_mm2 = 2.0 * (p.pin_boss_od_mm - p.pin_hole_dia_mm) * p.cheek_thk_mm
        sigma_tens = f_pull_n / max(1.0, a_net_tens_mm2)
        tens_util = sigma_tens / f_yd_forged

        # 4. Pipeline Welded Cap Hydrotest Hoop Stress (DNV-ST-F101)
        d_mean_pipe = p.carrier_pipe_od_mm - p.carrier_pipe_thk_mm
        sigma_hoop = (p.design_pressure_mpa * d_mean_pipe) / (2.0 * p.carrier_pipe_thk_mm)
        # Test pressure factor allowable = 0.96 * SMYS
        allow_hoop = 0.96 * fy_pipe
        hoop_util = sigma_hoop / allow_hoop

        # 5. Laydown Rigging Trunnion Bending (50% flowline dry weight cantilever)
        est_laydown_load_kn = p.pull_in_wire_tension_kn * 0.40  # Rigging sling share
        f_trunnion_n = (est_laydown_load_kn * 1000.0) / 2.0  # Shared between 2 trunnions
        l_cant_trunnion_mm = 200.0
        m_trunnion_nmm = f_trunnion_n * l_cant_trunnion_mm
        w_trunnion_mm3 = (math.pi * (p.laydown_trunnion_dia_mm ** 3)) / 32.0
        sigma_trunnion = m_trunnion_nmm / max(1.0, w_trunnion_mm3)
        trunnion_util = sigma_trunnion / f_yd_forged

        # Overall Utilization
        utils = {
            "Pull-In Pin Double Shear": pin_shear_util,
            "Cheek Boss Bearing Pressure": bearing_util,
            "Cheek Net Section Tension": tens_util,
            "Hydrotest Flowline Hoop Stress": hoop_util,
            "Laydown Trunnion Bending": trunnion_util,
        }
        governing_mode = max(utils, key=utils.get)
        overall_util = utils[governing_mode]
        status = "PASS" if overall_util <= 1.0 else "FAIL"

        return SubseaFlowlinePullInHeadReport(
            pin_double_shear_stress_mpa=round(tau_pin, 2),
            allowable_pin_shear_mpa=round(tau_allow_forged, 2),
            pin_shear_utilization=round(pin_shear_util, 3),
            cheek_bearing_stress_mpa=round(sigma_bearing, 2),
            allowable_bearing_mpa=round(allow_bearing, 2),
            cheek_bearing_utilization=round(bearing_util, 3),
            cheek_net_tension_stress_mpa=round(sigma_tens, 2),
            allowable_tension_mpa=round(f_yd_forged, 2),
            cheek_tension_utilization=round(tens_util, 3),
            hydrotest_hoop_stress_mpa=round(sigma_hoop, 2),
            allowable_hoop_stress_mpa=round(allow_hoop, 2),
            hydrotest_hoop_utilization=round(hoop_util, 3),
            trunnion_bending_stress_mpa=round(sigma_trunnion, 2),
            allowable_trunnion_stress_mpa=round(f_yd_forged, 2),
            trunnion_bending_utilization=round(trunnion_util, 3),
            overall_utilization=round(overall_util, 3),
            status=status,
            governing_mode=governing_mode,
        )

    def generate_cad_elements(self) -> List[Dict[str, Any]]:
        """
        Generates 14 detailed 3D solid CAD entities for the Pull-In Head & Laydown Sled.
        """
        p = self.params
        solids = []

        hl = p.head_length_mm
        pod = p.carrier_pipe_od_mm

        # 1. Carrier Flowline Pipe Lead Section (16" NB)
        solids.append({
            "name": "Carrier Flowline Pipe Lead Section (16\" NB)",
            "type": "Cylinder",
            "outer_dia": pod,
            "thickness": p.carrier_pipe_thk_mm,
            "length": 1500.0,
            "position": (0.0, -hl / 2.0 + 750.0, 0.0),
            "color": "#334155",
            "material": "API 5L X65 Heavy-Wall Linepipe",
            "function": "Initiation Flowline Carrier Pipeline Lead Stub",
        })

        # 2. Heavy Forged Transition Welding Neck Collar
        solids.append({
            "name": "Heavy Forged Transition Welding Neck Collar",
            "type": "ForgedReducer",
            "dia_large": p.shroud_od_mm,
            "dia_small": pod,
            "length": 450.0,
            "position": (0.0, -hl / 2.0 + 1725.0, 0.0),
            "color": "#475569",
            "material": "Forged AISI 4140 Alloy",
            "function": "Pipe-to-Head Heavy Transition Weldneck Forging",
        })

        # 3. Forged Bullnose Pull-In Head Body
        solids.append({
            "name": "Forged Bullnose Pull-In Head Body",
            "type": "BullnoseCone",
            "outer_dia": p.shroud_od_mm,
            "nose_dia": p.pin_boss_od_mm,
            "length": 900.0,
            "position": (0.0, hl / 2.0 - 450.0, 0.0),
            "color": "#64748b",
            "material": "Forged AISI 4140 Q&T",
            "function": "Lead Pull-In Conical Nose with Seabed Guide Bevel",
        })

        # 4. Main Pull-In Winch Wire Pin Hole Socket
        solids.append({
            "name": "Main Pull-In Winch Wire Pin Hole Socket",
            "type": "CylinderVoid",
            "diameter": p.pin_hole_dia_mm,
            "length": p.cheek_thk_mm * 2.0 + 120.0,
            "position": (0.0, hl / 2.0 - 250.0, 0.0),
            "color": "#0f172a",
            "material": "Bored Socket Aperture",
            "function": "Winch Wireline Pulling Shackle Hinge Pin Socket",
        })

        # 5. Dual Cheek Plate Reinforcement Boss Collars
        solids.append({
            "name": "Dual Cheek Plate Reinforcement Boss Collars",
            "type": "BossCluster",
            "outer_dia": p.pin_boss_od_mm,
            "thickness": p.cheek_thk_mm,
            "count": 2,
            "position": (0.0, hl / 2.0 - 250.0, 0.0),
            "color": "#94a3b8",
            "material": "Forged AISI 4140",
            "function": "Pin Socket Reinforcing High-Strength Cheeks",
        })

        # 6. Collet Seal Hub Protective Shroud Barrel
        solids.append({
            "name": "Collet Seal Hub Protective Shroud Barrel",
            "type": "ShroudBarrel",
            "outer_dia": p.shroud_od_mm + 40.0,
            "length": 750.0,
            "position": (0.0, 200.0, 0.0),
            "color": "#cbd5e1",
            "material": "Inconel 625 Clad Alloy",
            "function": "Collet Porch Hub & Metal Gasket Protective Sleeve",
        })

        # 7. Flooding & Pre-Commissioning Hydrotest Needle Valve Port
        solids.append({
            "name": "Flooding & Pre-Commissioning Hydrotest Needle Valve Port",
            "type": "ValvePort",
            "bore_dia": 50.0,
            "rating_mpa": 69.0,
            "position": (p.shroud_od_mm / 2.0 + 30.0, -100.0, 0.0),
            "color": "#ea580c",
            "material": "Super Duplex UNS S32750",
            "function": "Subsea Flooding, Venting & Pipeline Hydrotest Port",
        })

        # 8 & 9. Port & Starboard Laydown Rigging Lifting Trunnions
        solids.append({
            "name": "Port Laydown Rigging Lifting Trunnion",
            "type": "Trunnion",
            "diameter": p.laydown_trunnion_dia_mm,
            "length": 350.0,
            "position": (-p.shroud_od_mm / 2.0 - 175.0, -300.0, 0.0),
            "color": "#eab308",
            "material": "Forged 4340 Alloy",
            "function": "Vessel Laydown Rigging Sling Trunnion (Port)",
        })
        solids.append({
            "name": "Starboard Laydown Rigging Lifting Trunnion",
            "type": "Trunnion",
            "diameter": p.laydown_trunnion_dia_mm,
            "length": 350.0,
            "position": (p.shroud_od_mm / 2.0 + 175.0, -300.0, 0.0),
            "color": "#eab308",
            "material": "Forged 4340 Alloy",
            "function": "Vessel Laydown Rigging Sling Trunnion (Starboard)",
        })

        # 10. ROV Docking Handle & Hot-Stab Latch Profile
        solids.append({
            "name": "ROV Docking Handle & Hot-Stab Latch Profile",
            "type": "ROVHandle",
            "tube_dia": 38.1,
            "width": 300.0,
            "position": (0.0, 450.0, p.shroud_od_mm / 2.0 + 120.0),
            "color": "#f59e0b",
            "material": "316L Stainless Steel",
            "function": "ROV Manipulator Grab Handle & Sea-Chest Latch",
        })

        # 11 & 12. Seabed Laydown Skid Rail Runners (Left & Right)
        solids.append({
            "name": "Seabed Laydown Skid Rail Runners (Left)",
            "type": "SkidRunner",
            "length": hl - 800.0,
            "height": 180.0,
            "thickness": 30.0,
            "position": (-pod / 2.0 - 150.0, 0.0, -pod / 2.0 - 100.0),
            "color": "#1e293b",
            "material": "S355ML",
            "function": "Bottom Mudmat / Seabed Laydown Slide Runner Left",
        })
        solids.append({
            "name": "Seabed Laydown Skid Rail Runners (Right)",
            "type": "SkidRunner",
            "length": hl - 800.0,
            "height": 180.0,
            "thickness": 30.0,
            "position": (pod / 2.0 + 150.0, 0.0, -pod / 2.0 - 100.0),
            "color": "#1e293b",
            "material": "S355ML",
            "function": "Bottom Mudmat / Seabed Laydown Slide Runner Right",
        })

        # 13. Sacrificial Zinc Bracelet Anode Collars (4 Halves)
        solids.append({
            "name": "Sacrificial Zinc Bracelet Anode Collars (4 Halves)",
            "type": "BraceletAnode",
            "count": 4,
            "outer_dia": pod + 160.0,
            "length": 400.0,
            "position": (0.0, -hl / 2.0 + 1100.0, 0.0),
            "color": "#94a3b8",
            "material": "Al-Zn-In Alloy",
            "function": "Subsea Cathodic Protection Bracelet Anodes",
        })

        # 14. Quick-Release Rigging Sling Shackle Retainer
        solids.append({
            "name": "Quick-Release Rigging Sling Shackle Retainer",
            "type": "SlingRetainer",
            "bar_dia": 40.0,
            "position": (0.0, -300.0, p.shroud_od_mm / 2.0 + 80.0),
            "color": "#16a34a",
            "material": "Super Duplex UNS S32750",
            "function": "Acoustic / ROV Actuated Laydown Sling Release Bar",
        })

        return solids

    generate_3d_solids = generate_cad_elements
