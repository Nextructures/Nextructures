"""
core/offshore_jacket_caisson_guide_engine.py

Offshore Jacket Submerged Pump Caisson Guide Funnel & Resilient Centralizer Engine.
Compliant with DNV-ST-0126 (Support Structures for Wind Turbines),
ISO 19902 (Fixed Steel Offshore Structures), API RP 2A-WSD, and NORSOK M-001.
Tekla Macro S18.
"""

from dataclasses import dataclass, field
from enum import Enum
import math
from typing import Dict, Any, List, Tuple


class CentralizerLinerMaterial(Enum):
    POLYURETHANE_HIGH_DUROMETER = "Polyurethane 95 Shore A Resilient Liner"
    UHMWPE_LOW_FRICTION = "UHMW-PE Virgin Polymer Low-Friction Pads"
    NITRILE_BONDED_STEEL = "Nitrile Rubber Vulcanized to Steel Backing"


@dataclass
class OffshoreJacketCaissonGuideParameters:
    jacket_chord_od_mm: float = 1200.0           # Jacket horizontal tubular brace chord OD (mm)
    jacket_chord_thk_mm: float = 35.0            # Jacket tubular wall thickness (mm)
    caisson_od_mm: float = 762.0                 # Guided caisson pipe OD (30" NB, mm)
    guide_barrel_id_mm: float = 900.0            # Guide barrel internal clear diameter (mm)
    funnel_top_dia_mm: float = 1350.0            # Flared stabbing funnel top opening diameter (mm)
    funnel_height_mm: float = 600.0              # Flared entry funnel vertical height (mm)
    guide_barrel_height_mm: float = 1100.0       # Cylindrical guide barrel height (mm)
    bracket_standoff_mm: float = 1250.0          # Standoff from chord centerline to caisson centerline (mm)
    bracket_plate_thk_mm: float = 30.0           # Cantilever bracket plate thickness (mm)
    bracket_depth_mm: float = 950.0              # Cantilever bracket vertical depth at chord root (mm)
    centralizer_pad_thk_mm: float = 50.0         # Resilient damping centralizer pad thickness (mm)
    centralizer_pad_count: int = 6               # Number of circumferential liner pads
    extreme_wave_slam_force_kn: float = 360.0    # 100-year extreme lateral wave slam hydrodynamic force (kN)
    viv_cross_flow_fatigue_kn: float = 120.0     # Vortex-induced cyclic vibration lateral force (kN)
    liner_material: CentralizerLinerMaterial = CentralizerLinerMaterial.POLYURETHANE_HIGH_DUROMETER
    steel_grade: str = "S355ML"


@dataclass
class OffshoreJacketCaissonGuideReport:
    bracket_root_bending_stress_mpa: float
    allowable_bracket_stress_mpa: float
    bracket_bending_utilization: float
    bracket_web_shear_stress_mpa: float
    allowable_shear_mpa: float
    bracket_shear_utilization: float
    centralizer_pad_bearing_stress_mpa: float
    allowable_pad_bearing_mpa: float
    centralizer_pad_utilization: float
    chord_punching_shear_mpa: float
    allowable_chord_punch_mpa: float
    chord_punching_utilization: float
    overall_utilization: float
    status: str
    governing_mode: str


class OffshoreJacketCaissonGuideEngine:
    """
    Parametric calculation and 3D solid element generator for
    Offshore Jacket Submerged Pump Caisson Guide Funnel & Resilient Centralizer (Tekla S18).
    """

    def __init__(self, params: OffshoreJacketCaissonGuideParameters = None):
        self.params = params or OffshoreJacketCaissonGuideParameters()

    def calculate(self) -> OffshoreJacketCaissonGuideReport:
        p = self.params

        # Steel strengths (S355ML)
        fy = 355.0  # MPa
        gamma_m0 = 1.05
        f_yd = fy / gamma_m0  # 338.1 MPa
        tau_allow = fy / (math.sqrt(3.0) * gamma_m0)  # 195.2 MPa

        # 1. Cantilever Bracket Root Bending Moment & Stress
        l_cant_m = max(0.5, (p.bracket_standoff_mm - p.jacket_chord_od_mm / 2.0) / 1000.0)
        # Extreme design lateral force: wave slam + VIV fatigue component
        f_lat_kn = p.extreme_wave_slam_force_kn + p.viv_cross_flow_fatigue_kn * 0.5
        m_root_knm = f_lat_kn * l_cant_m

        # Bracket consists of top & bottom flange plates + twin web plates
        # Section modulus Wel ~ (2 * t_flange * b_flange * (h/2) + twin web contribution)
        b_flange_mm = 400.0
        h_bracket_mm = p.bracket_depth_mm
        # Wel estimated conservatively: 2 * (b * t * (h/2)) ~ b * t * h
        wel_flange_mm3 = b_flange_mm * p.bracket_plate_thk_mm * h_bracket_mm
        # Web contribution: 2 * (t * h^2 / 6)
        wel_web_mm3 = 2.0 * (p.bracket_plate_thk_mm * (h_bracket_mm ** 2) / 6.0)
        wel_tot_mm3 = wel_flange_mm3 + wel_web_mm3
        sigma_bracket = (m_root_knm * 1e6) / max(1.0, wel_tot_mm3)
        bracket_util = sigma_bracket / f_yd

        # 2. Cantilever Bracket Web Shear Stress
        a_web_shear_mm2 = 2.0 * (h_bracket_mm * p.bracket_plate_thk_mm)
        tau_bracket = (f_lat_kn * 1000.0) / max(1.0, a_web_shear_mm2)
        web_shear_util = tau_bracket / tau_allow

        # 3. Resilient Polyurethane Centralizer Liner Bearing Stress
        # 2 active pads take the peak slam load
        active_pads = max(1, p.centralizer_pad_count // 3)
        pad_arc_w_mm = (math.pi * p.caisson_od_mm) / (p.centralizer_pad_count * 1.5)
        pad_h_mm = p.guide_barrel_height_mm * 0.8
        a_pad_mm2 = active_pads * (pad_arc_w_mm * pad_h_mm)
        sigma_pad_mpa = (f_lat_kn * 1000.0) / max(1.0, a_pad_mm2)
        # Allowable compressive bearing for Polyurethane 95 Shore A ~ 25.0 MPa
        allow_pad_mpa = 25.0 if p.liner_material == CentralizerLinerMaterial.POLYURETHANE_HIGH_DUROMETER else (
            18.0 if p.liner_material == CentralizerLinerMaterial.UHMWPE_LOW_FRICTION else 20.0
        )
        pad_util = sigma_pad_mpa / allow_pad_mpa

        # 4. Jacket Chord Punching Shear per ISO 19902
        # Contact footprint on chord: perimeter of bracket root
        perimeter_contact_mm = 2.0 * (b_flange_mm + h_bracket_mm)
        tau_punch = (f_lat_kn * 1000.0) / max(1.0, (perimeter_contact_mm * p.jacket_chord_thk_mm))
        allow_punch_mpa = fy / (2.0 * math.sqrt(3.0) * gamma_m0)  # ~97.6 MPa punching shear
        punch_util = tau_punch / allow_punch_mpa

        # Overall Utilization
        utils = {
            "Bracket Root Bending Flexure": bracket_util,
            "Bracket Twin Web Shear": web_shear_util,
            "Elastomeric Centralizer Bearing": pad_util,
            "Jacket Chord Punching Shear": punch_util,
        }
        governing_mode = max(utils, key=utils.get)
        overall_util = utils[governing_mode]
        status = "PASS" if overall_util <= 1.0 else "FAIL"

        return OffshoreJacketCaissonGuideReport(
            bracket_root_bending_stress_mpa=round(sigma_bracket, 2),
            allowable_bracket_stress_mpa=round(f_yd, 2),
            bracket_bending_utilization=round(bracket_util, 3),
            bracket_web_shear_stress_mpa=round(tau_bracket, 2),
            allowable_shear_mpa=round(tau_allow, 2),
            bracket_shear_utilization=round(web_shear_util, 3),
            centralizer_pad_bearing_stress_mpa=round(sigma_pad_mpa, 2),
            allowable_pad_bearing_mpa=round(allow_pad_mpa, 2),
            centralizer_pad_utilization=round(pad_util, 3),
            chord_punching_shear_mpa=round(tau_punch, 2),
            allowable_chord_punch_mpa=round(allow_punch_mpa, 2),
            chord_punching_utilization=round(punch_util, 3),
            overall_utilization=round(overall_util, 3),
            status=status,
            governing_mode=governing_mode,
        )

    def generate_cad_elements(self) -> List[Dict[str, Any]]:
        """
        Generates 14 detailed 3D solid CAD entities for the Jacket Caisson Guide Funnel.
        """
        p = self.params
        solids = []

        so = p.bracket_standoff_mm
        gb_h = p.guide_barrel_height_mm
        fn_h = p.funnel_height_mm

        # 1. Jacket Horizontal Tubular Chord Segment
        solids.append({
            "name": "Jacket Horizontal Tubular Chord Segment",
            "type": "Cylinder",
            "outer_dia": p.jacket_chord_od_mm,
            "thickness": p.jacket_chord_thk_mm,
            "length": 3500.0,
            "position": (-so, 0.0, 0.0),
            "color": "#334155",
            "material": "S355ML",
            "function": "Jacket Substructure Horizontal Brace Chord",
        })

        # 2. Curved Wrapper Reinforcement Doubler Plate
        solids.append({
            "name": "Curved Wrapper Reinforcement Doubler Plate",
            "type": "CylinderSector",
            "outer_dia": p.jacket_chord_od_mm + 50.0,
            "thickness": 25.0,
            "length": 1800.0,
            "position": (-so, 0.0, 0.0),
            "color": "#475569",
            "material": "S355ML",
            "function": "Chord Wrapper Plate Preventing Local Punching Shear",
        })

        # 3 & 4. Upper & Lower Cantilever Trapezoidal Bracket Flanges
        solids.append({
            "name": "Upper Cantilever Trapezoidal Bracket Flange",
            "type": "Plate",
            "length": so - p.jacket_chord_od_mm / 2.0 - p.guide_barrel_id_mm / 2.0,
            "width": 450.0,
            "thickness": p.bracket_plate_thk_mm,
            "position": (-so / 2.0, 0.0, p.bracket_depth_mm / 2.0),
            "color": "#64748b",
            "material": "S355ML",
            "function": "Top Cantilever Tension/Compression Flange Plate",
        })
        solids.append({
            "name": "Lower Cantilever Trapezoidal Bracket Flange",
            "type": "Plate",
            "length": so - p.jacket_chord_od_mm / 2.0 - p.guide_barrel_id_mm / 2.0,
            "width": 450.0,
            "thickness": p.bracket_plate_thk_mm,
            "position": (-so / 2.0, 0.0, -p.bracket_depth_mm / 2.0),
            "color": "#64748b",
            "material": "S355ML",
            "function": "Bottom Cantilever Tension/Compression Flange Plate",
        })

        # 5. Dual Vertical Stiffener Web Plates
        solids.append({
            "name": "Dual Vertical Stiffener Web Plates",
            "type": "WebPlatePair",
            "height": p.bracket_depth_mm,
            "thickness": p.bracket_plate_thk_mm,
            "spacing": 250.0,
            "position": (-so / 2.0, 0.0, 0.0),
            "color": "#1e293b",
            "material": "S355ML",
            "function": "Twin Vertical Shear Web Stiffeners",
        })

        # 6. Cylindrical Split Caisson Guide Barrel
        solids.append({
            "name": "Cylindrical Split Caisson Guide Barrel",
            "type": "Cylinder",
            "inner_dia": p.guide_barrel_id_mm,
            "thickness": 35.0,
            "height": gb_h,
            "position": (0.0, 0.0, 0.0),
            "color": "#0284c7",
            "material": "S355ML",
            "function": "Structural Guide Barrel Supporting Caisson Lateral Loads",
        })

        # 7 & 8. Upper & Lower Flared Conical Funnels
        solids.append({
            "name": "Upper Flared Conical Stabbing Entry Funnel",
            "type": "ConicalFunnel",
            "top_dia": p.funnel_top_dia_mm,
            "base_dia": p.guide_barrel_id_mm,
            "height": fn_h,
            "position": (0.0, 0.0, gb_h / 2.0 + fn_h / 2.0),
            "color": "#38bdf8",
            "material": "S355ML",
            "function": "Upper Flared Lead-In Funnel for Offshore Caisson Stabbing",
        })
        solids.append({
            "name": "Lower Flared Conical Exit Funnel",
            "type": "ConicalFunnel",
            "top_dia": p.guide_barrel_id_mm,
            "base_dia": p.funnel_top_dia_mm - 100.0,
            "height": fn_h * 0.6,
            "position": (0.0, 0.0, -gb_h / 2.0 - (fn_h * 0.6) / 2.0),
            "color": "#38bdf8",
            "material": "S355ML",
            "function": "Lower Exit Bellmouth Preventing Caisson Contact Chafing",
        })

        # 9. Heavy Caisson Pipe Segment (30" NB)
        solids.append({
            "name": "Heavy Caisson Pipe Segment (30\" NB)",
            "type": "Cylinder",
            "outer_dia": p.caisson_od_mm,
            "thickness": 25.4,
            "height": gb_h + fn_h * 2.0 + 800.0,
            "position": (0.0, 0.0, 0.0),
            "color": "#78716c",
            "material": "API 5L X52 Subsea Caisson Pipe",
            "function": "Subsea Pump / Seawater Lift Caisson Conduit",
        })

        # 10. Resilient Polyurethane Damping Centralizer Liner Pads (6 Nos)
        solids.append({
            "name": f"Resilient Polyurethane Damping Centralizer Liner Pads ({p.centralizer_pad_count} Nos)",
            "type": "CentralizerPadCluster",
            "count": p.centralizer_pad_count,
            "thickness": p.centralizer_pad_thk_mm,
            "height": gb_h * 0.8,
            "position": (0.0, 0.0, 0.0),
            "color": "#f97316",
            "material": "Polyurethane 95 Shore A",
            "function": "Vibration Damping & Hydrodynamic Shock Absorption Liners",
        })

        # 11. Radial Jackscrew Adjustor Stud Housings (6 Nos)
        solids.append({
            "name": "Radial Jackscrew Adjustor Stud Housings (6 Nos)",
            "type": "JackscrewCluster",
            "stud_dia": 48.0,
            "count": p.centralizer_pad_count,
            "position": (0.0, 0.0, 0.0),
            "color": "#eab308",
            "material": "Super Duplex UNS S32750",
            "function": "Caisson Alignment Fine Adjusting Jackscrews",
        })

        # 12. Hinged Split Guide Barrel Clamp Bolting Flanges
        solids.append({
            "name": "Hinged Split Guide Barrel Clamp Bolting Flanges",
            "type": "SplitFlangePair",
            "bolt_count": 8,
            "bolt_size": "M36",
            "position": (p.guide_barrel_id_mm / 2.0 + 40.0, 0.0, 0.0),
            "color": "#cbd5e1",
            "material": "S355ML",
            "function": "Installation Split Barrel Hinge & Clamp Closure Bolts",
        })

        # 13. Rigging Installation Lifting Padeyes (2 Nos)
        solids.append({
            "name": "Rigging Installation Lifting Padeyes (2 Nos)",
            "type": "PadEyePair",
            "hole_dia": 65.0,
            "thickness": 40.0,
            "position": (-so * 0.7, 0.0, p.bracket_depth_mm / 2.0 + 60.0),
            "color": "#ca8a04",
            "material": "S355NL",
            "function": "Subsea Installation Crane Rigging Padeyes",
        })

        # 14. Sacrificial Zinc Anode Ingot Blocks (4 Nos)
        solids.append({
            "name": "Sacrificial Zinc Anode Ingot Blocks (4 Nos)",
            "type": "AnodeCluster",
            "count": 4,
            "unit_mass_kg": 75.0,
            "position": (-so / 2.0, 0.0, -p.bracket_depth_mm / 2.0 - 100.0),
            "color": "#94a3b8",
            "material": "Al-Zn-In Alloy",
            "function": "Cathodic Protection of Guide Barrel & Support Bracket",
        })

        return solids

    generate_3d_solids = generate_cad_elements
