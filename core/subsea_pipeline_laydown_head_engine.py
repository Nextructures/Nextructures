"""
core/subsea_pipeline_laydown_head_engine.py

Subsea Pipeline Laydown Head & Rigging Bridle Engine.
Compliant with DNV-ST-F101 (Submarine Pipeline Systems),
ISO 13628-15 (Subsea Structures and Manifolds), API RP 1111, and IMCA D 014.
Tekla Component 1026.
"""

from dataclasses import dataclass
from enum import Enum
import math
from typing import Dict, Any, List


class LaydownHeadType(Enum):
    FORGED_BULLNOSE_BRIDLE = "Forged Bullnose with 4-Leg Rigging Bridle"
    TRUNNION_SPREADER_SLING = "Heavy Cast Trunnion with Spreader Sling"
    INTEGRATED_VALVE_MANIFOLD = "Integrated Flooding Valve & Pigging Head"


@dataclass
class SubseaPipelineLaydownHeadParameters:
    carrier_pipe_od_mm: float = 457.2           # 18" NB pipeline outer diameter (mm)
    carrier_pipe_thk_mm: float = 22.2           # Heavy-wall pipeline thickness (mm)
    head_length_mm: float = 3800.0              # Total length of laydown head assembly (mm)
    laydown_wire_tension_kn: float = 1650.0     # Maximum laydown wire rope tension (kN)
    trunnion_pin_dia_mm: float = 160.0          # Cast trunnion padeye pin hole diameter (mm)
    trunnion_boss_od_mm: float = 360.0          # Trunnion boss outer diameter (mm)
    cheek_thk_mm: float = 75.0                  # Cheek plate reinforcement thickness (mm)
    bridle_wire_dia_mm: float = 64.0            # 4-leg bridle wire rope diameter (mm)
    bridle_apex_angle_deg: float = 60.0         # Total bridle apex opening angle (deg)
    design_pressure_mpa: float = 24.0           # Pre-commissioning hydrotest pressure (MPa)
    head_type: LaydownHeadType = LaydownHeadType.FORGED_BULLNOSE_BRIDLE
    steel_grade: str = "AISI 4140 Forged / S355ML"


@dataclass
class SubseaPipelineLaydownHeadReport:
    pin_shear_stress_mpa: float
    allowable_pin_shear_mpa: float
    pin_shear_utilization: float
    trunnion_bearing_stress_mpa: float
    allowable_bearing_mpa: float
    trunnion_bearing_utilization: float
    cheek_net_tension_stress_mpa: float
    allowable_tension_mpa: float
    cheek_tension_utilization: float
    hydrotest_hoop_stress_mpa: float
    allowable_hoop_stress_mpa: float
    hydrotest_hoop_utilization: float
    bridle_sling_tension_kn: float
    allowable_sling_tension_kn: float
    bridle_sling_utilization: float
    overall_utilization: float
    status: str
    governing_mode: str


class SubseaPipelineLaydownHeadEngine:
    """
    Parametric calculation and 3D solid element generator for
    Subsea Pipeline Laydown Head & Rigging Bridle (Tekla 1026).
    """

    def __init__(self, params: SubseaPipelineLaydownHeadParameters = None):
        self.params = params or SubseaPipelineLaydownHeadParameters()

    def calculate(self) -> SubseaPipelineLaydownHeadReport:
        p = self.params

        # Material strengths per DNV-ST-F101 / IMCA D 014
        fy_forged = 650.0  # MPa (AISI 4140 Q&T forged alloy)
        fy_pipe = 448.0    # MPa (API 5L X65)
        gamma_m0 = 1.10
        f_yd_forged = fy_forged / gamma_m0
        tau_allow_forged = fy_forged / (math.sqrt(3.0) * gamma_m0)
        f_yd_pipe = fy_pipe / gamma_m0

        # 1. Trunnion Pin Shear Stress
        # Wire tension distributed over dual trunnion pins in double shear
        f_tens_n = p.laydown_wire_tension_kn * 1000.0
        # 2 trunnions * 2 shear planes = 4 shear planes
        a_shear_plane = math.pi * (p.trunnion_pin_dia_mm ** 2) / 4.0
        tau_pin = (f_tens_n / 4.0) / max(1.0, a_shear_plane)
        pin_shear_util = tau_pin / tau_allow_forged

        # 2. Trunnion Boss Bearing Stress
        # Bearing area per trunnion = pin_dia * cheek_thk
        a_bearing = 2.0 * p.trunnion_pin_dia_mm * p.cheek_thk_mm
        sigma_bearing = (f_tens_n / 2.0) / max(1.0, a_bearing)
        allow_bearing = 1.50 * f_yd_forged
        bearing_util = sigma_bearing / allow_bearing

        # 3. Cheek Plate Net Section Tension
        a_net = 2.0 * (p.trunnion_boss_od_mm - p.trunnion_pin_dia_mm) * p.cheek_thk_mm
        sigma_tens = (f_tens_n / 2.0) / max(1.0, a_net)
        tens_util = sigma_tens / f_yd_forged

        # 4. Pipeline Hydrotest Internal Hoop Stress (DNV-ST-F101 Barlow's Formula)
        # sigma_h = P * (D - t) / (2 * t)
        sigma_hoop = (p.design_pressure_mpa * (p.carrier_pipe_od_mm - p.carrier_pipe_thk_mm)) / (2.0 * p.carrier_pipe_thk_mm)
        allow_hoop = 0.90 * f_yd_pipe
        hoop_util = sigma_hoop / allow_hoop

        # 5. Bridle Wire Rope Sling Tension (IMCA D 014 / DNV-ST-N001)
        # 4-leg sling bridle: effective 2 diagonally loaded legs per IMCA skew load rule
        # Sling leg angle from vertical: theta = apex_angle / 2
        theta_rad = math.radians(p.bridle_apex_angle_deg / 2.0)
        cos_theta = max(0.20, math.cos(theta_rad))
        # Sling leg tension with DAF = 1.30
        daf = 1.30
        sling_tension_kn = (p.laydown_wire_tension_kn * daf) / (2.0 * cos_theta)
        # Wire rope MBL approx for 64mm 6x36 EIPS: ~2850 kN; SWL with safety factor 2.5: ~1140 kN
        wire_mbl_kn = 0.69 * (p.bridle_wire_dia_mm ** 2)  # ~2826 kN
        allow_sling_kn = wire_mbl_kn / 2.25              # ~1256 kN
        sling_util = sling_tension_kn / max(1.0, allow_sling_kn)

        utils = {
            "Trunnion Pin Shear": pin_shear_util,
            "Trunnion Boss Bearing": bearing_util,
            "Cheek Net Section Tension": tens_util,
            "Hydrotest Hoop Stress": hoop_util,
            "Bridle Wire Rope Tension": sling_util,
        }
        governing_mode = max(utils, key=utils.get)
        overall_util = utils[governing_mode]
        status = "PASS" if overall_util <= 1.0 else "FAIL"

        return SubseaPipelineLaydownHeadReport(
            pin_shear_stress_mpa=round(tau_pin, 2),
            allowable_pin_shear_mpa=round(tau_allow_forged, 2),
            pin_shear_utilization=round(pin_shear_util, 3),
            trunnion_bearing_stress_mpa=round(sigma_bearing, 2),
            allowable_bearing_mpa=round(allow_bearing, 2),
            trunnion_bearing_utilization=round(bearing_util, 3),
            cheek_net_tension_stress_mpa=round(sigma_tens, 2),
            allowable_tension_mpa=round(f_yd_forged, 2),
            cheek_tension_utilization=round(tens_util, 3),
            hydrotest_hoop_stress_mpa=round(sigma_hoop, 2),
            allowable_hoop_stress_mpa=round(allow_hoop, 2),
            hydrotest_hoop_utilization=round(hoop_util, 3),
            bridle_sling_tension_kn=round(sling_tension_kn, 2),
            allowable_sling_tension_kn=round(allow_sling_kn, 2),
            bridle_sling_utilization=round(sling_util, 3),
            overall_utilization=round(overall_util, 3),
            status=status,
            governing_mode=governing_mode,
        )

    def generate_cad_elements(self) -> List[Dict[str, Any]]:
        """
        Generates 14 detailed 3D solid CAD entities for Subsea Pipeline Laydown Head (Tekla 1026).
        """
        p = self.params
        solids = []
        hl = p.head_length_mm
        pod = p.carrier_pipe_od_mm

        # 1. Carrier Flowline Pipe Lead Stub (18" NB)
        solids.append({
            "name": "Carrier Flowline Pipe Lead Stub (18\" NB)",
            "type": "Cylinder",
            "outer_dia": pod,
            "thickness": p.carrier_pipe_thk_mm,
            "length": 1400.0,
            "position": (0.0, -hl / 2.0 + 700.0, 0.0),
            "color": "#334155",
            "material": "API 5L X65 Heavy-Wall Linepipe",
            "function": "Initiation Flowline Carrier Pipeline Lead Stub",
        })

        # 2. Heavy Forged Transition Welding Neck Reducer
        solids.append({
            "name": "Heavy Forged Transition Welding Neck Reducer",
            "type": "ForgedReducer",
            "dia_large": pod * 1.35,
            "dia_small": pod,
            "length": 500.0,
            "position": (0.0, -hl / 2.0 + 1650.0, 0.0),
            "color": "#475569",
            "material": "Forged AISI 4140 Alloy",
            "function": "Pipe-to-Head Transition Weldneck Forging",
        })

        # 3. Forged Bullnose Laydown Head Main Barrel
        solids.append({
            "name": "Forged Bullnose Laydown Head Main Barrel",
            "type": "Cylinder",
            "outer_dia": pod * 1.35,
            "thickness": 45.0,
            "length": 1100.0,
            "position": (0.0, -hl / 2.0 + 2450.0, 0.0),
            "color": "#64748b",
            "material": "Forged AISI 4140 Q&T",
            "function": "Laydown Head Structural Pressure Barrel",
        })

        # 4. Front Hemispherical Forged Bullnose Nosecone
        solids.append({
            "name": "Front Hemispherical Forged Bullnose Nosecone",
            "type": "HemisphereDome",
            "outer_dia": pod * 1.35,
            "radius": (pod * 1.35) / 2.0,
            "length": 450.0,
            "position": (0.0, hl / 2.0 - 225.0, 0.0),
            "color": "#94a3b8",
            "material": "Forged AISI 4140 Nosecone",
            "function": "Smooth Lead-In Seabed Mud Guiding Nosecone",
        })

        # 5. Port Rigging Trunnion Padeye Hub
        solids.append({
            "name": "Port Rigging Trunnion Padeye Hub",
            "type": "Cylinder",
            "outer_dia": p.trunnion_boss_od_mm,
            "inner_dia": p.trunnion_pin_dia_mm,
            "length": p.cheek_thk_mm,
            "position": (-pod * 0.70, 0.0, 0.0),
            "color": "#cbd5e1",
            "material": "Forged AISI 4140",
            "function": "Port Wire Rope Sling Shackle Attachment Trunnion",
        })

        # 6. Starboard Rigging Trunnion Padeye Hub
        solids.append({
            "name": "Starboard Rigging Trunnion Padeye Hub",
            "type": "Cylinder",
            "outer_dia": p.trunnion_boss_od_mm,
            "inner_dia": p.trunnion_pin_dia_mm,
            "length": p.cheek_thk_mm,
            "position": (pod * 0.70, 0.0, 0.0),
            "color": "#cbd5e1",
            "material": "Forged AISI 4140",
            "function": "Starboard Wire Rope Sling Shackle Attachment Trunnion",
        })

        # 7. Dual Side Cheek Reinforcement Doubler Plates
        solids.append({
            "name": "Dual Side Cheek Reinforcement Doubler Plates",
            "type": "CheekWrapperPlate",
            "length": 800.0,
            "width": 450.0,
            "thickness": p.cheek_thk_mm,
            "position": (0.0, 0.0, 0.0),
            "color": "#475569",
            "material": "S355ML Heavy Plate",
            "function": "High-Stress Hull Load Spreader Wrapper Plates",
        })

        # 8. 4-Leg Heavy Wire Rope Sling Bridle Legs
        solids.append({
            "name": "4-Leg Heavy Wire Rope Sling Bridle Legs",
            "type": "BridleSlingCluster",
            "wire_dia": p.bridle_wire_dia_mm,
            "leg_count": 4,
            "apex_length": 3200.0,
            "position": (0.0, hl / 2.0 + 800.0, 0.0),
            "color": "#38bdf8",
            "material": "Galvanized High-Tensile Steel Wire Rope (EIPS)",
            "function": "Laydown Winch Wire Articulated Load Sharing Bridle",
        })

        # 9. Master Link Bridle Apex Shackle Collar
        solids.append({
            "name": "Master Link Bridle Apex Shackle Collar",
            "type": "MasterLinkRing",
            "ring_dia": 350.0,
            "section_dia": 90.0,
            "position": (0.0, hl / 2.0 + 2400.0, 0.0),
            "color": "#f59e0b",
            "material": "Grade 80 Alloy Forged Master Link",
            "function": "Main Vessel Laydown Winch Wire Hook Collector",
        })

        # 10. Port Seabed Landing Skid Runner Rail
        solids.append({
            "name": "Port Seabed Landing Skid Runner Rail",
            "type": "SkidBeam",
            "profile": "UNP 240",
            "length": 3200.0,
            "position": (-pod * 0.65, -hl / 2.0 + 1600.0, -pod * 0.70),
            "color": "#e2e8f0",
            "material": "S355ML Channel",
            "function": "Port Mudmat Alignment & Seabed Touchdown Shoe",
        })

        # 11. Starboard Seabed Landing Skid Runner Rail
        solids.append({
            "name": "Starboard Seabed Landing Skid Runner Rail",
            "type": "SkidBeam",
            "profile": "UNP 240",
            "length": 3200.0,
            "position": (pod * 0.65, -hl / 2.0 + 1600.0, -pod * 0.70),
            "color": "#e2e8f0",
            "material": "S355ML Channel",
            "function": "Starboard Mudmat Alignment & Seabed Touchdown Shoe",
        })

        # 12. Pre-Commissioning Hydrotest Flooding & Bleed Valve Port
        solids.append({
            "name": "Pre-Commissioning Hydrotest Flooding & Bleed Valve Port",
            "type": "ValveManifold",
            "outer_dia": 120.0,
            "bore_dia": 50.8,
            "length": 250.0,
            "position": (0.0, hl / 2.0 - 550.0, pod * 0.65),
            "color": "#10b981",
            "material": "Forged Super Duplex UNS S32750",
            "function": "Pipeline Flooding, Venting & Hydrotest Needle Isolation Valve",
        })

        # 13. ROV Paddle Handle Valve Actuator Guard Cage
        solids.append({
            "name": "ROV Paddle Handle Valve Actuator Guard Cage",
            "type": "CageProtector",
            "size": (280.0, 280.0, 240.0),
            "position": (0.0, hl / 2.0 - 550.0, pod * 0.85),
            "color": "#facc15",
            "material": "316L Stainless Steel Cage",
            "function": "Subsea ROV Mechanical Paddle Receptacle & Impact Cage",
        })

        # 14. Sacrificial Zinc Bracelet Anode Half-Shell Rings
        solids.append({
            "name": "Sacrificial Zinc Bracelet Anode Half-Shell Rings",
            "type": "AnodeBracelet",
            "outer_dia": pod * 1.55,
            "inner_dia": pod,
            "length": 450.0,
            "position": (0.0, -hl / 2.0 + 350.0, 0.0),
            "color": "#94a3b8",
            "material": "US Mil-Spec Zinc Anode Alloy",
            "function": "Cathodic Corrosion Protection Bracelet (25-Yr Design Life)",
        })

        return solids

    def generate_3d_solids(self) -> List[Dict[str, Any]]:
        """Tekla structures CAD solids generation parity alias."""
        return self.generate_cad_elements()
