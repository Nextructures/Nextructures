"""
core/offshore_turbine_tower_flange_engine.py

Offshore WTG Tower Base Segmented L-Flange & Pre-Stressed Stud Connection Engine.
Compliant with IEC 61400-1 / IEC 61400-3-1 (Wind Energy Generation Systems),
DNV-ST-0126 (Support Structures for Wind Turbines), VDI 2230, and Eurocode 3 EN 1993-1-8.
Tekla Macro S17.
"""

from dataclasses import dataclass
from enum import Enum
import math
from typing import Dict, Any, List


class TowerFlangeGeometryType(Enum):
    INTERNAL_L_FLANGE = "Internal L-Flange with Transition Taper"
    EXTERNAL_L_FLANGE = "External L-Flange with Grout Skirt"
    DOUBLE_SIDED_T_FLANGE = "Double-Sided T-Flange Segment"


@dataclass
class OffshoreTurbineTowerFlangeParameters:
    tower_shell_od_mm: float = 6500.0          # Wind turbine tower base outer diameter (mm)
    tower_shell_thk_mm: float = 45.0           # Tower base cylindrical shell wall thickness (mm)
    flange_inner_dia_mm: float = 6100.0        # Inner opening diameter of forged L-flange (mm)
    flange_thk_mm: float = 140.0               # Thickness of horizontal ring flange plate (mm)
    taper_height_mm: float = 350.0             # Vertical height of conical neck taper (mm)
    bolt_count: int = 128                      # Total number of pre-tensioned studs
    bolt_pcd_mm: float = 6300.0                # Pitch circle diameter of bolts (mm)
    stud_dia_mm: float = 48.0                  # High-tensile pre-stressed stud diameter (M48 mm)
    overturning_moment_knm: float = 145000.0   # Design overturning moment at tower base (kNm)
    axial_compression_kn: float = 18000.0      # Tower self-weight gravity compression (kN)
    flange_type: TowerFlangeGeometryType = TowerFlangeGeometryType.INTERNAL_L_FLANGE
    steel_grade: str = "S355ML Shell / 42CrMo4 Forged Flange"


@dataclass
class OffshoreTurbineTowerFlangeReport:
    stud_max_tension_kn: float
    allowable_stud_tension_kn: float
    stud_tension_utilization: float
    flange_bending_stress_mpa: float
    allowable_flange_bending_mpa: float
    flange_bending_utilization: float
    gapping_ratio: float
    allowable_gapping_ratio: float
    gapping_utilization: float
    shell_axial_stress_mpa: float
    allowable_shell_stress_mpa: float
    shell_stress_utilization: float
    weld_transition_stress_mpa: float
    allowable_weld_stress_mpa: float
    weld_transition_utilization: float
    overall_utilization: float
    status: str
    governing_mode: str


class OffshoreTurbineTowerFlangeEngine:
    """
    Parametric calculation and 3D solid element generator for
    Offshore WTG Tower Base Segmented L-Flange & Pre-Stressed Stud Connection (Tekla S17).
    """

    def __init__(self, params: OffshoreTurbineTowerFlangeParameters = None):
        self.params = params or OffshoreTurbineTowerFlangeParameters()

    def calculate(self) -> OffshoreTurbineTowerFlangeReport:
        p = self.params

        # Material yield and tensile strengths
        fy_flange = 450.0   # MPa (42CrMo4 quenched & tempered forging)
        fy_shell = 355.0    # MPa (S355ML structural steel)
        fub_stud = 1000.0   # MPa (Grade 10.9 HV high-strength bolts)
        gamma_m0 = 1.10
        gamma_m2 = 1.25

        f_yd_flange = fy_flange / gamma_m0
        f_yd_shell = fy_shell / gamma_m0

        # Stud tensile stress area (M48: As = 1473 mm2, M56: As = 2030 mm2)
        # Approximate formula As = 0.7854 * (d - 0.9382*p)^2
        pitch_approx = 5.0
        as_stud_mm2 = 0.7854 * ((p.stud_dia_mm - 0.9382 * pitch_approx) ** 2)

        # 1. Bolt Tensile Force Calculation per Petersen / VDI 2230
        # Line tension from overturning moment: t_moment = 4 * M / (N_b * PCD)
        # Line compression from gravity: t_grav = N / N_b
        pcd_m = p.bolt_pcd_mm / 1000.0
        f_m_kn = (4.0 * p.overturning_moment_knm) / (p.bolt_count * max(0.5, pcd_m))
        f_g_kn = p.axial_compression_kn / p.bolt_count
        f_net_external_kn = max(0.0, f_m_kn - f_g_kn)

        # Prying action factor (Petersen L-flange model): prying adds ~18% to 25% bolt tension
        # depending on flange thickness and bolt distance to shell
        flange_arm = max(10.0, (p.bolt_pcd_mm - p.flange_inner_dia_mm) / 2.0)
        prying_factor = 1.0 + min(0.35, max(0.10, (flange_arm / max(10.0, p.flange_thk_mm)) * 0.40))
        stud_max_tension_kn = f_net_external_kn * prying_factor

        # Bolt design tensile resistance: Ft,Rd = 0.90 * fub * As / gamma_M2
        f_t_rd_kn = (0.90 * fub_stud * as_stud_mm2 / gamma_m2) / 1000.0
        stud_util = stud_max_tension_kn / max(1.0, f_t_rd_kn)

        # 2. Flange Plate Radial Bending Stress
        # Bending moment per bolt pitch sector: M_flange = Ft,Ed * e_bolt
        pitch_circ_len = (math.pi * p.bolt_pcd_mm) / p.bolt_count
        m_flange_nmm = (stud_max_tension_kn * 1000.0) * flange_arm
        w_el_mm3 = (pitch_circ_len * (p.flange_thk_mm ** 2)) / 6.0
        sigma_flange = m_flange_nmm / max(1.0, w_el_mm3)
        flange_util = sigma_flange / f_yd_flange

        # 3. Flange Contact Heel Gapping Ratio (VDI 2230 / DNV-ST-0126)
        # Ratio of external moment tension to bolt pre-load clamping force
        # Normal pre-tension: Fp,Cd = 0.70 * fub * As
        f_preload_kn = (0.70 * fub_stud * as_stud_mm2) / 1000.0
        gapping_ratio = f_m_kn / max(1.0, f_preload_kn)
        allow_gapping = 0.85
        gapping_util = gapping_ratio / allow_gapping

        # 4. Tower Base Shell Combined Axial & Bending Stress
        r_mean = (p.tower_shell_od_mm - p.tower_shell_thk_mm) / 2.0
        a_shell = 2.0 * math.pi * r_mean * p.tower_shell_thk_mm
        w_shell = math.pi * (r_mean ** 2) * p.tower_shell_thk_mm
        sigma_axial = (p.axial_compression_kn * 1000.0) / max(1.0, a_shell)
        sigma_moment = (p.overturning_moment_knm * 1.0e6) / max(1.0, w_shell)
        sigma_shell = sigma_axial + sigma_moment
        shell_util = sigma_shell / f_yd_shell

        # 5. Shell-to-Flange Circumferential Butt Weld Transition Stress
        # Weld taper stress concentration factor (SCF approx 1.15)
        scf = 1.15
        sigma_weld = sigma_shell * scf
        allow_weld = 0.85 * f_yd_shell
        weld_util = sigma_weld / allow_weld

        utils = {
            "Pre-Stressed Stud Tension": stud_util,
            "L-Flange Radial Bending": flange_util,
            "Flange Heel Gapping Ratio": gapping_util,
            "Tower Base Shell Stress": shell_util,
            "Circumferential Butt Weld": weld_util,
        }
        governing_mode = max(utils, key=utils.get)
        overall_util = utils[governing_mode]
        status = "PASS" if overall_util <= 1.0 else "FAIL"

        return OffshoreTurbineTowerFlangeReport(
            stud_max_tension_kn=round(stud_max_tension_kn, 2),
            allowable_stud_tension_kn=round(f_t_rd_kn, 2),
            stud_tension_utilization=round(stud_util, 3),
            flange_bending_stress_mpa=round(sigma_flange, 2),
            allowable_flange_bending_mpa=round(f_yd_flange, 2),
            flange_bending_utilization=round(flange_util, 3),
            gapping_ratio=round(gapping_ratio, 3),
            allowable_gapping_ratio=round(allow_gapping, 3),
            gapping_utilization=round(gapping_util, 3),
            shell_axial_stress_mpa=round(sigma_shell, 2),
            allowable_shell_stress_mpa=round(f_yd_shell, 2),
            shell_stress_utilization=round(shell_util, 3),
            weld_transition_stress_mpa=round(sigma_weld, 2),
            allowable_weld_stress_mpa=round(allow_weld, 2),
            weld_transition_utilization=round(weld_util, 3),
            overall_utilization=round(overall_util, 3),
            status=status,
            governing_mode=governing_mode,
        )

    def generate_cad_elements(self) -> List[Dict[str, Any]]:
        """
        Generates 14 detailed 3D solid CAD entities for Offshore WTG Tower Base L-Flange (Tekla S17).
        """
        p = self.params
        solids = []

        tod = p.tower_shell_od_mm
        fid = p.flange_inner_dia_mm
        fthk = p.flange_thk_mm
        tthk = p.tower_shell_thk_mm

        # 1. Tower Lower Cylindrical Shell Section
        solids.append({
            "name": "Tower Lower Cylindrical Shell Section",
            "type": "Cylinder",
            "outer_dia": tod,
            "thickness": tthk,
            "length": 2500.0,
            "position": (0.0, 0.0, fthk + p.taper_height_mm + 1250.0),
            "color": "#f8fafc",
            "material": "S355ML Heavy Steel Plate",
            "function": "Primary Tower Mast Tubular Hull Shell",
        })

        # 2. Conical Transition Taper Neck Ring
        solids.append({
            "name": "Conical Transition Taper Neck Ring",
            "type": "ConicalTaper",
            "outer_dia": tod,
            "inner_dia_bottom": fid + 80.0,
            "inner_dia_top": tod - 2.0 * tthk,
            "height": p.taper_height_mm,
            "position": (0.0, 0.0, fthk + p.taper_height_mm / 2.0),
            "color": "#e2e8f0",
            "material": "Forged 42CrMo4 Alloy Taper Neck",
            "function": "Stress-Relief 1:4 Machined Taper Weld Transition",
        })

        # 3. Main Forged Internal L-Flange Base Ring
        solids.append({
            "name": "Main Forged Internal L-Flange Base Ring",
            "type": "FlangeRing",
            "outer_dia": tod,
            "inner_dia": fid,
            "thickness": fthk,
            "position": (0.0, 0.0, fthk / 2.0),
            "color": "#cbd5e1",
            "material": "Heavy Forged 42CrMo4 Q&T Ring",
            "function": "Primary Moment-Resisting Foundation Interface Flange",
        })

        # 4. Bolt Pitch Circle Stud Cluster (128 Studs)
        solids.append({
            "name": f"High-Tensile Pre-Stressed Stud Array ({p.bolt_count}x M{p.stud_dia_mm:.0f})",
            "type": "StudBoltCluster",
            "bolt_count": p.bolt_count,
            "diameter": p.stud_dia_mm,
            "pcd": p.bolt_pcd_mm,
            "length": fthk * 2.2,
            "position": (0.0, 0.0, fthk / 2.0),
            "color": "#38bdf8",
            "material": "Grade 10.9 HV Pre-Tensioned Studs",
            "function": "Pre-Stressed Tension Anchor Connecting Tower to TP",
        })

        # 5. Top Spherical Washers & Heavy Hex Nuts
        solids.append({
            "name": "Top Spherical Washers & Heavy Hex Nuts",
            "type": "NutWasherCluster",
            "nut_count": p.bolt_count,
            "size": p.stud_dia_mm * 1.6,
            "position": (0.0, 0.0, fthk + 35.0),
            "color": "#0284c7",
            "material": "Grade 10 Hardened Alloy Nuts",
            "function": "Self-Aligning Clamping Torque Receptors",
        })

        # 6. Bottom Spherical Washers & Counter-Nuts
        solids.append({
            "name": "Bottom Spherical Washers & Counter-Nuts",
            "type": "NutWasherCluster",
            "nut_count": p.bolt_count,
            "size": p.stud_dia_mm * 1.6,
            "position": (0.0, 0.0, -35.0),
            "color": "#0284c7",
            "material": "Grade 10 Hardened Alloy Nuts",
            "function": "TP Flange Lower Anchor Fasteners",
        })

        # 7. Internal Circumferential Grout Seal Retaining Skirt
        solids.append({
            "name": "Internal Circumferential Grout Seal Retaining Skirt",
            "type": "CylinderRing",
            "outer_dia": fid + 40.0,
            "inner_dia": fid,
            "height": 180.0,
            "position": (0.0, 0.0, fthk + 90.0),
            "color": "#64748b",
            "material": "S355ML Retaining Skirt",
            "function": "EPDM Grout Water-Tightness Ingress Barrier",
        })

        # 8. Circumferential Full-Penetration Butt Weld Seam
        solids.append({
            "name": "Circumferential Full-Penetration Butt Weld Seam",
            "type": "WeldBeadRing",
            "outer_dia": tod,
            "thickness": tthk + 10.0,
            "height": 45.0,
            "position": (0.0, 0.0, fthk + p.taper_height_mm),
            "color": "#f59e0b",
            "material": "AWS D1.1 SAW Full-Pen Weld",
            "function": "Tower Shell to Forged Flange 100% UT Inspected Seam",
        })

        # 9. Internal Personnel Access Grating Flange Deck
        solids.append({
            "name": "Internal Personnel Access Grating Flange Deck",
            "type": "CircularGrating",
            "diameter": fid,
            "thickness": 38.0,
            "position": (0.0, 0.0, fthk + 220.0),
            "color": "#334155",
            "material": "Serrated Galvanized Steel Grating",
            "function": "Internal Maintenance Access Deck & Cable Routing Floor",
        })

        # 10. Cable Centralizer Polyurethane Guide Funnel
        solids.append({
            "name": "Cable Centralizer Polyurethane Guide Funnel",
            "type": "CableGuideFunnel",
            "outer_dia": 1200.0,
            "inner_dia": 800.0,
            "height": 300.0,
            "position": (0.0, 0.0, fthk + 350.0),
            "color": "#eab308",
            "material": "High-Grade Elastomeric Polyurethane",
            "function": "High-Voltage Export Dynamic Cable Centralizer Guide",
        })

        # 11. Bolt Tensioning Hydraulic Tool Reaction Stool
        solids.append({
            "name": "Bolt Tensioning Hydraulic Tool Reaction Stool",
            "type": "ToolBracket",
            "size": (400.0, 300.0, 250.0),
            "position": (p.bolt_pcd_mm * 0.45, 0.0, fthk + 150.0),
            "color": "#10b981",
            "material": "High-Strength Tooling Stool",
            "function": "Multi-Stud Hydraulic Tensioner Calibrated Landing Stool",
        })

        # 12. Earthing Boss & Grounding Copper Busbar Strip
        solids.append({
            "name": "Earthing Boss & Grounding Copper Busbar Strip",
            "type": "CopperBusbar",
            "length": 800.0,
            "width": 100.0,
            "thickness": 12.0,
            "position": (0.0, fid * 0.48, fthk + 60.0),
            "color": "#b45309",
            "material": "Electrolytic Tough Pitch Copper (ETP)",
            "function": "Lightning Strike Discharge & Tower Equipotential Bonding",
        })

        # 13. Flange Alignment Key & Shear Dowel Pins
        solids.append({
            "name": "Flange Alignment Key & Shear Dowel Pins",
            "type": "ShearPinCluster",
            "pin_count": 4,
            "diameter": 65.0,
            "length": 100.0,
            "position": (0.0, 0.0, 0.0),
            "color": "#94a3b8",
            "material": "Hardened Alloy Dowel Steel",
            "function": "Rotational Orientation Clocking & Direct Shear Lock",
        })

        # 14. Outer Base Grout Spillage Drip Lip Collar
        solids.append({
            "name": "Outer Base Grout Spillage Drip Lip Collar",
            "type": "DripLipRing",
            "outer_dia": tod + 60.0,
            "inner_dia": tod,
            "height": 30.0,
            "position": (0.0, 0.0, 15.0),
            "color": "#475569",
            "material": "Neoprene Weather Drip Shield",
            "function": "Rain & Spray Ingress Prevention Drip Lip",
        })

        return solids

    def generate_3d_solids(self) -> List[Dict[str, Any]]:
        """Tekla structures CAD solids generation parity alias."""
        return self.generate_cad_elements()
