"""
core/offshore_jacket_walkway_landing_engine.py

Offshore Jacket Cantilever Access Walkway Landing & Intermediate Rest Platform Engine
Compliant with ISO 19902 (Fixed Steel Offshore Structures), DNV-ST-N001 (Marine Operations),
EN ISO 14122-2/3 (Permanent Means of Access to Machinery), and NORSOK C-002.
Tekla Macro S34.
"""

from dataclasses import dataclass, field
from enum import Enum
import math
from typing import Dict, Any, List, Tuple


class PlatformArrangement(Enum):
    CANTILEVER_UNDER_KNEE_BRACED = "CANTILEVER_UNDER_KNEE_BRACED"
    SUSPENDED_OVERHEAD_TIE = "SUSPENDED_OVERHEAD_TIE"
    WRAP_AROUND_CIRCUMFERENTIAL = "WRAP_AROUND_CIRCUMFERENTIAL"


@dataclass
class OffshoreJacketWalkwayLandingParameters:
    arrangement: PlatformArrangement = PlatformArrangement.CANTILEVER_UNDER_KNEE_BRACED
    steel_grade: str = "S355ML"
    steel_yield_mpa: float = 355.0
    jacket_leg_dia_mm: float = 1500.0         # Jacket battered leg outer diameter
    platform_length_mm: float = 3000.0        # Length along walkway
    platform_width_mm: float = 1600.0         # Cantilever projection from leg
    outrigger_profile: str = "HE 200 A"       # Cantilever outrigger beam
    outrigger_depth_mm: float = 190.0
    outrigger_width_mm: float = 200.0
    outrigger_tf_mm: float = 10.0
    outrigger_tw_mm: float = 6.5
    knee_brace_od_mm: float = 139.7           # Diagonal tubular knee strut OD
    knee_brace_thk_mm: float = 8.0            # Knee brace wall thickness
    knee_brace_angle_deg: float = 45.0        # Knee brace slope angle from vertical
    backing_doubler_thk_mm: float = 25.0      # Curved wrapper doubler pad on jacket leg
    live_load_kpa: float = 5.0                # Pedestrian live load
    point_load_kn: float = 2.0                # Concentrated tool/worker load
    handrail_height_mm: float = 1100.0        # Top handrail height
    handrail_stanchion_count: int = 4         # Handrail vertical posts
    grating_depth_mm: float = 38.0            # Bar grating height
    kickplate_height_mm: float = 150.0        # Perimeter toe kick-plate height


@dataclass
class OffshoreJacketWalkwayLandingReport:
    factored_vertical_load_kn: float
    knee_brace_axial_force_kn: float
    knee_brace_stress_mpa: float
    allowable_brace_buckling_mpa: float
    knee_brace_buckling_utilization: float
    outrigger_bending_stress_mpa: float
    allowable_outrigger_bending_mpa: float
    outrigger_bending_utilization: float
    doubler_punching_stress_mpa: float
    allowable_doubler_shear_mpa: float
    doubler_punching_utilization: float
    handrail_stanchion_stress_mpa: float
    allowable_handrail_stress_mpa: float
    handrail_stanchion_utilization: float
    grating_deflection_mm: float
    allowable_grating_deflection_mm: float
    grating_deflection_utilization: float
    overall_utilization: float
    status: str
    governing_mode: str


class OffshoreJacketWalkwayLandingEngine:
    """
    Parametric calculation and CAD generation engine for Offshore Jacket Walkway Landing (Tekla S34).
    """

    def __init__(self, params: OffshoreJacketWalkwayLandingParameters = None):
        self.params = params or OffshoreJacketWalkwayLandingParameters()

    def calculate(self) -> OffshoreJacketWalkwayLandingReport:
        p = self.params
        fy = p.steel_yield_mpa
        mod_e = 205000.0  # MPa

        # 1. Total Factored Vertical Gravity Load
        area_m2 = (p.platform_length_mm * p.platform_width_mm) / 1e6  # ~4.8 m^2
        dead_load_kpa = 0.80  # Grating + structural framing
        factored_uniform_kpa = 1.20 * dead_load_kpa + 1.50 * p.live_load_kpa  # ~8.46 kPa
        total_vert_kn = factored_uniform_kpa * area_m2 + 1.50 * p.point_load_kn  # ~43.6 kN
        f_per_outrigger_n = (total_vert_kn * 1000.0) / 2.0  # 2 primary cantilever arms

        # 2. Diagonal Knee Brace Compressive Strut Buckling (ISO 19902 / API RP 2A)
        # 70% of outrigger load taken at outer knee brace support point
        r_knee_n = f_per_outrigger_n * 0.70
        angle_rad = math.radians(p.knee_brace_angle_deg)
        f_strut_n = r_knee_n / math.cos(angle_rad)

        d_out = p.knee_brace_od_mm
        t_w = p.knee_brace_thk_mm
        d_in = d_out - 2.0 * t_w
        area_strut = (math.pi / 4.0) * (d_out ** 2.0 - d_in ** 2.0)
        strut_stress = f_strut_n / area_strut

        length_brace = (p.platform_width_mm * 0.80) / math.sin(angle_rad)
        i_strut = (math.pi / 64.0) * (d_out ** 4.0 - d_in ** 4.0)
        r_gyr = math.sqrt(i_strut / area_strut)
        slenderness = (0.85 * length_brace) / r_gyr  # K = 0.85
        e_euler = (math.pi ** 2.0 * mod_e) / (slenderness ** 2.0)
        c_c = math.sqrt(2.0 * math.pi ** 2.0 * mod_e / fy)
        if slenderness <= c_c:
            f_cr_brace = (1.0 - (slenderness ** 2.0) / (2.0 * c_c ** 2.0)) * fy / 1.67
        else:
            f_cr_brace = 0.877 * e_euler / 1.67
        brace_util = strut_stress / f_cr_brace

        # 3. Cantilever Outrigger Bending Stress
        # Bending between knee support and cantilever overhang
        overhang_tip = p.platform_width_mm * 0.20
        moment_outrigger = (f_per_outrigger_n * 0.30) * overhang_tip + (f_per_outrigger_n * 0.70) * (p.platform_width_mm * 0.15)
        # Section modulus HE 200 A
        d_b = p.outrigger_depth_mm
        b_b = p.outrigger_width_mm
        tf_b = p.outrigger_tf_mm
        tw_b = p.outrigger_tw_mm
        i_out_x = (b_b * d_b ** 3.0 - (b_b - tw_b) * (d_b - 2.0 * tf_b) ** 3.0) / 12.0
        z_out_x = i_out_x / (d_b / 2.0)
        outrigger_bending_stress = moment_outrigger / z_out_x
        allowable_outrigger = 0.66 * fy
        outrigger_util = outrigger_bending_stress / allowable_outrigger

        # 4. Jacket Leg Doubler Punching Shear
        horizontal_thrust_n = f_strut_n * math.sin(angle_rad)
        # Doubler pad dimensions ~ 300 x 300 mm
        pad_perimeter = 4.0 * 300.0
        punching_stress = horizontal_thrust_n / (pad_perimeter * p.backing_doubler_thk_mm)
        allowable_shear = 0.40 * fy
        doubler_util = punching_stress / allowable_shear

        # 5. Handrail Stanchion Lateral Impact (EN ISO 14122 / NORSOK C-002)
        # 1.0 kN lateral point load at handrail top
        f_handrail_n = 1000.0
        moment_stanchion = f_handrail_n * p.handrail_height_mm
        # 48.3 x 4.0mm heavy offshore tubular stanchion
        d_stan = 48.3
        t_stan = 4.0
        z_stan = (math.pi / 32.0) * ((d_stan ** 4.0 - (d_stan - 2.0 * t_stan) ** 4.0) / d_stan)
        stanchion_stress = moment_stanchion / z_stan
        allowable_stanchion = 0.66 * fy
        handrail_util = stanchion_stress / allowable_stanchion

        # 6. Grating Live Deflection
        span_grating = p.platform_length_mm / 2.0  # Center intermediate cross tie
        # Deflection formula 5 w L^4 / 384 E I
        i_grating_unit = (1000.0 * (p.grating_depth_mm ** 3.0)) / 12.0 * 0.15  # 15% solid ratio
        q_live_n_mm = (p.live_load_kpa / 1000.0) * 1000.0
        delta_grating = (5.0 * q_live_n_mm * (span_grating ** 4.0)) / (384.0 * mod_e * i_grating_unit)
        allowable_delta = span_grating / 200.0  # L/200 limit
        grating_util = delta_grating / allowable_delta

        utils = {
            "Knee Brace Buckling": brace_util,
            "Outrigger Cantilever Bending": outrigger_util,
            "Leg Doubler Punching Shear": doubler_util,
            "Handrail Stanchion Bending": handrail_util,
            "Grating Live Deflection": grating_util
        }

        overall_util = max(utils.values())
        governing = max(utils, key=utils.get)
        status = "PASS" if overall_util <= 1.0 else "FAIL"

        return OffshoreJacketWalkwayLandingReport(
            factored_vertical_load_kn=round(total_vert_kn, 1),
            knee_brace_axial_force_kn=round(f_strut_n / 1000.0, 1),
            knee_brace_stress_mpa=round(strut_stress, 2),
            allowable_brace_buckling_mpa=round(f_cr_brace, 2),
            knee_brace_buckling_utilization=round(brace_util, 3),
            outrigger_bending_stress_mpa=round(outrigger_bending_stress, 2),
            allowable_outrigger_bending_mpa=round(allowable_outrigger, 2),
            outrigger_bending_utilization=round(outrigger_util, 3),
            doubler_punching_stress_mpa=round(punching_stress, 2),
            allowable_doubler_shear_mpa=round(allowable_shear, 2),
            doubler_punching_utilization=round(doubler_util, 3),
            handrail_stanchion_stress_mpa=round(stanchion_stress, 2),
            allowable_handrail_stress_mpa=round(allowable_stanchion, 2),
            handrail_stanchion_utilization=round(handrail_util, 3),
            grating_deflection_mm=round(delta_grating, 2),
            allowable_grating_deflection_mm=round(allowable_delta, 2),
            grating_deflection_utilization=round(grating_util, 3),
            overall_utilization=round(overall_util, 3),
            status=status,
            governing_mode=governing
        )

    def generate_3d_solids(self) -> List[Dict[str, Any]]:
        p = self.params
        solids = []

        l_plat = p.platform_length_mm
        w_plat = p.platform_width_mm
        d_leg = p.jacket_leg_dia_mm

        # 1. Jacket Battered Leg Segment
        solids.append({
            "name": "Jacket Tubular Leg Segment",
            "type": "TUBULAR_LEG",
            "start": (0.0, -l_plat * 0.6, -1500.0),
            "end": (0.0, l_plat * 0.6, 1500.0),
            "diameter_mm": d_leg,
            "wall_thk_mm": 40.0,
            "color": "#1e293b"
        })

        # 2. Upper Curved Backing Doubler Pad
        solids.append({
            "name": "Upper Curved Backing Doubler Pad",
            "type": "CURVED_DOUBLER_PAD",
            "center": (d_leg / 2.0, 0.0, 0.0),
            "dimensions_mm": (p.backing_doubler_thk_mm, l_plat * 0.8, 350.0),
            "radius_mm": d_leg / 2.0,
            "color": "#334155"
        })

        # 3. Lower Curved Knee Brace Doubler Pad
        solids.append({
            "name": "Lower Curved Knee Brace Doubler Pad",
            "type": "CURVED_DOUBLER_PAD",
            "center": (d_leg / 2.0, 0.0, -w_plat * 0.8),
            "dimensions_mm": (p.backing_doubler_thk_mm, l_plat * 0.8, 300.0),
            "radius_mm": d_leg / 2.0,
            "color": "#334155"
        })

        # 4. Cantilever Outrigger Beam (Left)
        solids.append({
            "name": "Cantilever Outrigger Beam (Left HE 200 A)",
            "type": "WIDE_FLANGE_BEAM",
            "start": (d_leg / 2.0, -l_plat / 2.0 + 150.0, 0.0),
            "end": (d_leg / 2.0 + w_plat, -l_plat / 2.0 + 150.0, 0.0),
            "dimensions_mm": (p.outrigger_depth_mm, p.outrigger_width_mm, w_plat),
            "color": "#0284c7"
        })

        # 5. Cantilever Outrigger Beam (Right)
        solids.append({
            "name": "Cantilever Outrigger Beam (Right HE 200 A)",
            "type": "WIDE_FLANGE_BEAM",
            "start": (d_leg / 2.0, l_plat / 2.0 - 150.0, 0.0),
            "end": (d_leg / 2.0 + w_plat, l_plat / 2.0 - 150.0, 0.0),
            "dimensions_mm": (p.outrigger_depth_mm, p.outrigger_width_mm, w_plat),
            "color": "#0284c7"
        })

        # 6. Transverse Front Fascia Channel Beam
        solids.append({
            "name": "Transverse Front Fascia Channel Beam",
            "type": "CHANNEL_BEAM",
            "start": (d_leg / 2.0 + w_plat, -l_plat / 2.0, 0.0),
            "end": (d_leg / 2.0 + w_plat, l_plat / 2.0, 0.0),
            "dimensions_mm": (p.outrigger_depth_mm, 75.0, l_plat),
            "color": "#0369a1"
        })

        # 7. Diagonal Knee Brace (Left Strut)
        solids.append({
            "name": "Diagonal Knee Brace (Left Strut)",
            "type": "TUBULAR_STRUT",
            "start": (d_leg / 2.0, -l_plat / 2.0 + 150.0, -w_plat * 0.8),
            "end": (d_leg / 2.0 + w_plat * 0.8, -l_plat / 2.0 + 150.0, 0.0),
            "outer_dia_mm": p.knee_brace_od_mm,
            "wall_thk_mm": p.knee_brace_thk_mm,
            "color": "#475569"
        })

        # 8. Diagonal Knee Brace (Right Strut)
        solids.append({
            "name": "Diagonal Knee Brace (Right Strut)",
            "type": "TUBULAR_STRUT",
            "start": (d_leg / 2.0, l_plat / 2.0 - 150.0, -w_plat * 0.8),
            "end": (d_leg / 2.0 + w_plat * 0.8, l_plat / 2.0 - 150.0, 0.0),
            "outer_dia_mm": p.knee_brace_od_mm,
            "wall_thk_mm": p.knee_brace_thk_mm,
            "color": "#475569"
        })

        # 9. Galvanized Serrated Bar Grating Deck
        solids.append({
            "name": "Galvanized Serrated Bar Grating Deck",
            "type": "BAR_GRATING_PANEL",
            "center": (d_leg / 2.0 + w_plat / 2.0, 0.0, p.grating_depth_mm / 2.0),
            "dimensions_mm": (w_plat, l_plat, p.grating_depth_mm),
            "color": "#64748b"
        })

        # 10. Perimeter Safety Toe Kick-Plate
        solids.append({
            "name": "Perimeter Safety Toe Kick-Plate",
            "type": "VERTICAL_KICK_PLATE",
            "center": (d_leg / 2.0 + w_plat, 0.0, p.kickplate_height_mm / 2.0),
            "dimensions_mm": (8.0, l_plat, p.kickplate_height_mm),
            "color": "#f59e0b"
        })

        # 11. Industrial Handrail Safety Enclosure
        solids.append({
            "name": "Industrial Handrail Safety Enclosure & Gate",
            "type": "HANDRAIL_ENCLOSURE",
            "stanchion_count": p.handrail_stanchion_count,
            "height_mm": p.handrail_height_mm,
            "length_mm": l_plat,
            "tube_dia_mm": 48.3,
            "color": "#e2e8f0"
        })

        # 12. Sacrificial Zinc Anodes
        solids.append({
            "name": "Sacrificial Zinc Anodes Cluster",
            "type": "ZINC_ANODES",
            "count": 4,
            "positions": [
                (d_leg / 2.0 + 80.0, -l_plat * 0.4, -w_plat * 0.85),
                (d_leg / 2.0 + 80.0, l_plat * 0.4, -w_plat * 0.85)
            ],
            "color": "#94a3b8"
        })

        return solids

    generate_cad_elements = generate_3d_solids
