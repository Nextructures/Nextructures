"""
core/offshore_escape_chute_platform_engine.py

Offshore Topsides Cantilever Escape Chute & Lifeboat Muster Platform Engine.
Compliant with SOLAS Chapter III (Life-Saving Appliances), DNV-OS-E406,
ISO 19901-3 (Offshore Topsides Structures), and NORSOK S-002.
Tekla Macro S16.
"""

from dataclasses import dataclass
from enum import Enum
import math
from typing import Dict, Any, List


class EscapeChuteDeployType(Enum):
    VERTICAL_DROP_BARREL = "Vertical Drop Barrel with Spring-Assisted Storm Hatch"
    INCLINED_NET_CHUTE = "Inclined Kevlar Mesh Chute with Wave Compensator"
    DUAL_CAPSULE_MUSTERING = "Dual Chute Capsules with Extended Muster Staging"


@dataclass
class OffshoreEscapeChutePlatformParameters:
    cantilever_length_mm: float = 4500.0        # Outboard cantilever extension from cellar deck (mm)
    platform_width_mm: float = 3200.0           # Transverse muster platform width (mm)
    beam_depth_mm: float = 300.0                # HE 300 B primary cantilever beam depth (mm)
    beam_flange_w_mm: float = 300.0             # Beam flange width (mm)
    beam_flange_thk_mm: float = 19.0            # Beam flange thickness (mm)
    beam_web_thk_mm: float = 11.0               # Beam web thickness (mm)
    raker_dia_mm: float = 219.1                 # Diagonal raker tubular strut outer dia (mm)
    raker_thk_mm: float = 16.0                  # Diagonal raker wall thickness (mm)
    chute_opening_dia_mm: float = 1400.0        # Circular escape chute drop barrel opening dia (mm)
    muster_live_load_kpa: float = 5.0           # Muster personnel live load (kPa per NORSOK S-002)
    chute_dynamic_load_kn: float = 65.0         # Dynamic chute deployment impact load (kN)
    handrail_height_mm: float = 1100.0          # Perimeter handrail height (mm)
    chute_type: EscapeChuteDeployType = EscapeChuteDeployType.VERTICAL_DROP_BARREL
    steel_grade: str = "S355ML Heavy Structural Steel"


@dataclass
class OffshoreEscapeChutePlatformReport:
    cantilever_bending_stress_mpa: float
    allowable_bending_mpa: float
    cantilever_bending_utilization: float
    cantilever_shear_stress_mpa: float
    allowable_shear_mpa: float
    cantilever_shear_utilization: float
    raker_compression_kn: float
    allowable_raker_buckling_kn: float
    raker_buckling_utilization: float
    tip_deflection_mm: float
    allowable_deflection_mm: float
    deflection_utilization: float
    chute_rim_stress_mpa: float
    allowable_rim_stress_mpa: float
    chute_rim_utilization: float
    overall_utilization: float
    status: str
    governing_mode: str


class OffshoreEscapeChutePlatformEngine:
    """
    Parametric calculation and 3D solid element generator for
    Offshore Topsides Cantilever Escape Chute & Muster Platform (Tekla S16).
    """

    def __init__(self, params: OffshoreEscapeChutePlatformParameters = None):
        self.params = params or OffshoreEscapeChutePlatformParameters()

    def calculate(self) -> OffshoreEscapeChutePlatformReport:
        p = self.params

        # Steel material properties (S355ML, fy = 355 MPa, E = 210,000 MPa)
        fy = 355.0
        e_mod = 210000.0
        gamma_m0 = 1.10
        gamma_m1 = 1.15
        f_yd = fy / gamma_m0
        tau_allow = fy / (math.sqrt(3.0) * gamma_m0)

        # 1. Total Loads & Reactions
        # Platform area = L * W
        area_m2 = (p.cantilever_length_mm / 1000.0) * (p.platform_width_mm / 1000.0)
        # Dead load (grating + steel approx 1.5 kPa)
        q_dead_kpa = 1.5
        q_total_kpa = (q_dead_kpa * 1.20) + (p.muster_live_load_kpa * 1.50)
        total_udl_kn = q_total_kpa * area_m2
        # Load per primary cantilever beam (2 beams)
        udl_per_beam_knm = (total_udl_kn / 2.0) / (p.cantilever_length_mm / 1000.0)

        # Dynamic point load at tip from escape chute deployment (shared by 2 beams)
        p_tip_kn = (p.chute_dynamic_load_kn * 1.50) / 2.0

        # Raker strut support point located at 0.65 * L from root
        l_cant_m = p.cantilever_length_mm / 1000.0
        x_raker_m = l_cant_m * 0.65
        h_raker_drop_m = 2.50  # Vertical drop to jacket topsides raker node
        theta_raker = math.atan2(h_raker_drop_m, x_raker_m)

        # Beam Bending Moment: supported by raker at x_raker, cantilever tip beyond x_raker
        # Tip cantilever overhang length = L - x_raker
        l_overhang_m = l_cant_m - x_raker_m
        m_overhang_knm = (udl_per_beam_knm * (l_overhang_m ** 2) / 2.0) + (p_tip_kn * l_overhang_m)
        # Mid-span moment between root and raker approx
        m_mid_knm = (udl_per_beam_knm * (x_raker_m ** 2) / 8.0)
        m_design_knm = max(m_overhang_knm, m_mid_knm)

        # Section modulus of HE 300 B (approx Wel = 1678 cm3 = 1.678e6 mm3)
        # Exact calculation:
        d = p.beam_depth_mm
        bf = p.beam_flange_w_mm
        tf = p.beam_flange_thk_mm
        tw = p.beam_web_thk_mm
        iz_mm4 = (bf * (d ** 3) - (bf - tw) * ((d - 2 * tf) ** 3)) / 12.0
        w_el_mm3 = iz_mm4 / (d / 2.0)

        sigma_bend = (m_design_knm * 1.0e6) / max(1.0, w_el_mm3)
        bend_util = sigma_bend / f_yd

        # 2. Cantilever Beam Shear Stress
        v_max_kn = (udl_per_beam_knm * l_overhang_m) + p_tip_kn
        a_web_mm2 = d * tw
        tau_shear = (v_max_kn * 1000.0) / max(1.0, a_web_mm2)
        shear_util = tau_shear / tau_allow

        # 3. Diagonal Raker Strut Axial Buckling (DNV-RP-C201 / EN 1993-1-1)
        # Upward vertical reaction at raker support:
        r_vert_kn = (udl_per_beam_knm * l_cant_m / 2.0) + (m_design_knm / max(0.5, x_raker_m)) + p_tip_kn
        # Axial compression in raker strut: N_Ed = R_vert / sin(theta)
        n_raker_kn = r_vert_kn / max(0.1, math.sin(theta_raker))

        # CHS strut properties:
        r_od = p.raker_dia_mm
        r_thk = p.raker_thk_mm
        a_raker_mm2 = math.pi * (r_od - r_thk) * r_thk
        i_raker_mm4 = (math.pi / 64.0) * (r_od ** 4 - (r_od - 2 * r_thk) ** 4)
        rg_mm = math.sqrt(i_raker_mm4 / max(1.0, a_raker_mm2))
        l_raker_mm = math.hypot(x_raker_m * 1000.0, h_raker_drop_m * 1000.0)
        slenderness = l_raker_mm / max(1.0, rg_mm)

        # Euler buckling capacity:
        n_crit_n = ((math.pi ** 2) * e_mod * i_raker_mm4) / (l_raker_mm ** 2)
        lambda_bar = math.sqrt(max(0.01, (a_raker_mm2 * fy) / n_crit_n))
        # Buckling reduction factor chi (Eurocode curve c, alpha=0.49)
        phi = 0.5 * (1.0 + 0.49 * (lambda_bar - 0.2) + (lambda_bar ** 2))
        chi = min(1.0, 1.0 / (phi + math.sqrt(max(0.0, phi ** 2 - lambda_bar ** 2))))
        n_b_rd_kn = (chi * a_raker_mm2 * fy / gamma_m1) / 1000.0
        raker_util = n_raker_kn / max(1.0, n_b_rd_kn)

        # 4. Cantilever Tip Live Deflection
        # Deflection of overhang: w = (P * L^3 / (3*E*I)) + (q * L^4 / (8*E*I))
        l_ov_mm = l_overhang_m * 1000.0
        w_tip_p = (p_tip_kn * 1000.0 * (l_ov_mm ** 3)) / (3.0 * e_mod * iz_mm4)
        w_tip_q = ((udl_per_beam_knm / 1000.0) * (l_ov_mm ** 4)) / (8.0 * e_mod * iz_mm4)
        tip_defl_mm = w_tip_p + w_tip_q
        allow_defl_mm = p.cantilever_length_mm / 250.0  # 18.0 mm
        defl_util = tip_defl_mm / allow_defl_mm

        # 5. Chute Opening Rim Doubler Plate Local Stress
        # Local shear and hoop tension around chute barrel rim doubler
        sigma_rim = (p_tip_kn * 1000.0) / (math.pi * p.chute_opening_dia_mm * 20.0)
        rim_util = sigma_rim / f_yd

        utils = {
            "Cantilever Beam Bending": bend_util,
            "Cantilever Beam Shear": shear_util,
            "Raker Strut Buckling": raker_util,
            "Cantilever Tip Deflection": defl_util,
            "Chute Rim Stress": rim_util,
        }
        governing_mode = max(utils, key=utils.get)
        overall_util = utils[governing_mode]
        status = "PASS" if overall_util <= 1.0 else "FAIL"

        return OffshoreEscapeChutePlatformReport(
            cantilever_bending_stress_mpa=round(sigma_bend, 2),
            allowable_bending_mpa=round(f_yd, 2),
            cantilever_bending_utilization=round(bend_util, 3),
            cantilever_shear_stress_mpa=round(tau_shear, 2),
            allowable_shear_mpa=round(tau_allow, 2),
            cantilever_shear_utilization=round(shear_util, 3),
            raker_compression_kn=round(n_raker_kn, 2),
            allowable_raker_buckling_kn=round(n_b_rd_kn, 2),
            raker_buckling_utilization=round(raker_util, 3),
            tip_deflection_mm=round(tip_defl_mm, 2),
            allowable_deflection_mm=round(allow_defl_mm, 2),
            deflection_utilization=round(defl_util, 3),
            chute_rim_stress_mpa=round(sigma_rim, 2),
            allowable_rim_stress_mpa=round(f_yd, 2),
            chute_rim_utilization=round(rim_util, 3),
            overall_utilization=round(overall_util, 3),
            status=status,
            governing_mode=governing_mode,
        )

    def generate_cad_elements(self) -> List[Dict[str, Any]]:
        """
        Generates 14 detailed 3D solid CAD entities for Offshore Escape Chute Platform (Tekla S16).
        """
        p = self.params
        solids = []

        l_cant = p.cantilever_length_mm
        w_plat = p.platform_width_mm
        bd = p.beam_depth_mm

        # 1. Port Cantilever Main Support Beam (HE 300 B)
        solids.append({
            "name": "Port Cantilever Main Support Beam (HE 300 B)",
            "type": "IBeam",
            "depth": bd,
            "flange_w": p.beam_flange_w_mm,
            "flange_thk": p.beam_flange_thk_mm,
            "web_thk": p.beam_web_thk_mm,
            "length": l_cant,
            "position": (-w_plat / 2.0 + 200.0, l_cant / 2.0, -bd / 2.0),
            "color": "#334155",
            "material": "S355ML Heavy Flange Beam",
            "function": "Primary Port Cantilever Moment Carrier",
        })

        # 2. Starboard Cantilever Main Support Beam (HE 300 B)
        solids.append({
            "name": "Starboard Cantilever Main Support Beam (HE 300 B)",
            "type": "IBeam",
            "depth": bd,
            "flange_w": p.beam_flange_w_mm,
            "flange_thk": p.beam_flange_thk_mm,
            "web_thk": p.beam_web_thk_mm,
            "length": l_cant,
            "position": (w_plat / 2.0 - 200.0, l_cant / 2.0, -bd / 2.0),
            "color": "#334155",
            "material": "S355ML Heavy Flange Beam",
            "function": "Primary Starboard Cantilever Moment Carrier",
        })

        # 3. Outer Outboard Header Transom Beam
        solids.append({
            "name": "Outer Outboard Header Transom Beam",
            "type": "IBeam",
            "depth": bd,
            "flange_w": p.beam_flange_w_mm,
            "flange_thk": p.beam_flange_thk_mm,
            "web_thk": p.beam_web_thk_mm,
            "length": w_plat,
            "position": (0.0, l_cant - 150.0, -bd / 2.0),
            "color": "#475569",
            "material": "S355ML Transom Beam",
            "function": "Outboard Perimeter Transverse Framing",
        })

        # 4. Port Inclined Tubular Raker Support Strut
        solids.append({
            "name": "Port Inclined Tubular Raker Support Strut",
            "type": "Cylinder",
            "outer_dia": p.raker_dia_mm,
            "thickness": p.raker_thk_mm,
            "length": 3850.0,
            "position": (-w_plat / 2.0 + 200.0, l_cant * 0.35, -1250.0),
            "color": "#64748b",
            "material": "S355ML Seamless CHS Pipe",
            "function": "Port Under-Slung Compression Strut Supporting Overhang",
        })

        # 5. Starboard Inclined Tubular Raker Support Strut
        solids.append({
            "name": "Starboard Inclined Tubular Raker Support Strut",
            "type": "Cylinder",
            "outer_dia": p.raker_dia_mm,
            "thickness": p.raker_thk_mm,
            "length": 3850.0,
            "position": (w_plat / 2.0 - 200.0, l_cant * 0.35, -1250.0),
            "color": "#64748b",
            "material": "S355ML Seamless CHS Pipe",
            "function": "Starboard Under-Slung Compression Strut Supporting Overhang",
        })

        # 6. Escape Chute Drop Barrel Circular Collar Opening
        solids.append({
            "name": "Escape Chute Drop Barrel Circular Collar Opening",
            "type": "CylinderHole",
            "diameter": p.chute_opening_dia_mm,
            "rim_dia": p.chute_opening_dia_mm + 250.0,
            "thickness": 25.0,
            "position": (0.0, l_cant * 0.70, 0.0),
            "color": "#e11d48",
            "material": "Reinforced Doubler Flange Rim Plate",
            "function": "Circular Evacuation Chute Deployment Throat",
        })

        # 7. Spring-Assisted Hinged Storm Hatch Cover
        solids.append({
            "name": "Spring-Assisted Hinged Storm Hatch Cover",
            "type": "HingedDoor",
            "diameter": p.chute_opening_dia_mm + 120.0,
            "thickness": 12.0,
            "position": (0.0, l_cant * 0.70, 15.0),
            "color": "#f43f5e",
            "material": "Heavy Marine Aluminum / Rubber Seal",
            "function": "Weather-Tight Storm Cover with Emergency Foot Pedal Release",
        })

        # 8. Non-Slip Galvanized Safety Grating Muster Floor
        solids.append({
            "name": "Non-Slip Galvanized Safety Grating Muster Floor",
            "type": "GratingFloor",
            "length": l_cant,
            "width": w_plat,
            "thickness": 38.0,
            "position": (0.0, l_cant / 2.0, 0.0),
            "color": "#94a3b8",
            "material": "Serrated Galvanized Steel Grating (38x5mm)",
            "function": "High-Traction Muster Area Deck Flooring",
        })

        # 9. Perimeter Safety Handrail Stanchions & Top Rail
        solids.append({
            "name": "Perimeter Safety Handrail Stanchions & Top Rail",
            "type": "HandrailSystem",
            "height": p.handrail_height_mm,
            "rail_dia": 42.4,
            "perimeter_len": l_cant * 2.0 + w_plat,
            "position": (0.0, l_cant / 2.0, p.handrail_height_mm / 2.0),
            "color": "#facc15",
            "material": "Safety Yellow Galvanized Tubular Handrail",
            "function": "SOLAS Compliant Fall Protection Barrier",
        })

        # 10. Stainless Steel Kickplate Toe Boards (150mm Height)
        solids.append({
            "name": "Stainless Steel Kickplate Toe Boards (150mm Height)",
            "type": "KickplateBoard",
            "height": 150.0,
            "thickness": 6.0,
            "position": (0.0, l_cant / 2.0, 75.0),
            "color": "#eab308",
            "material": "Toe Kickplate Strip Plate",
            "function": "Dropped Object Ingress Protection Toe Board",
        })

        # 11. Port Inflatable Life Raft Cradle Saddle
        solids.append({
            "name": "Port Inflatable Life Raft Cradle Saddle",
            "type": "RaftCradle",
            "length": 1800.0,
            "width": 900.0,
            "height": 750.0,
            "position": (-w_plat / 2.0 + 650.0, l_cant * 0.40, 400.0),
            "color": "#f97316",
            "material": "Galvanized Life Raft Container Cradle",
            "function": "25-Person SOLAS Throw-Over Life Raft Container Mount",
        })

        # 12. Starboard Inflatable Life Raft Cradle Saddle
        solids.append({
            "name": "Starboard Inflatable Life Raft Cradle Saddle",
            "type": "RaftCradle",
            "length": 1800.0,
            "width": 900.0,
            "height": 750.0,
            "position": (w_plat / 2.0 - 650.0, l_cant * 0.40, 400.0),
            "color": "#f97316",
            "material": "Galvanized Life Raft Container Cradle",
            "function": "25-Person SOLAS Throw-Over Life Raft Container Mount",
        })

        # 13. Hydrostatic Automatic Release Unit (HRU) Brackets
        solids.append({
            "name": "Hydrostatic Automatic Release Unit (HRU) Brackets",
            "type": "HRUReleaseAssembly",
            "size": (200.0, 150.0, 250.0),
            "position": (0.0, l_cant * 0.40, 550.0),
            "color": "#3b82f6",
            "material": "Hammar H20 Hydrostatic Release Units",
            "function": "Water-Submergence Automatic Raft Deployment Mechanism",
        })

        # 14. Cantilever Cellar Deck Root Moment Connection Splice Plates
        solids.append({
            "name": "Cantilever Cellar Deck Root Moment Connection Splice Plates",
            "type": "MomentSplicePlate",
            "length": 650.0,
            "width": p.beam_flange_w_mm,
            "thickness": 28.0,
            "position": (0.0, 325.0, 0.0),
            "color": "#1e293b",
            "material": "S355ML Preloaded Bolted Flange Splice Plates",
            "function": "Cellar Deck Box Girder Structural Tie-In Joints",
        })

        return solids

    def generate_3d_solids(self) -> List[Dict[str, Any]]:
        """Tekla structures CAD solids generation parity alias."""
        return self.generate_cad_elements()
