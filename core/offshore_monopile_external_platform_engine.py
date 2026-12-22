"""
core/offshore_monopile_external_platform_engine.py

Offshore Wind Monopile External Work Platform & J-Tube Caisson Clamping Collar Engine
Compliant with DNV-ST-0126 (Support structures for wind turbines), ISO 19902,
and EN ISO 14122 (Permanent means of access to industrial equipment).
Tekla Macro S30.
"""

from dataclasses import dataclass, field
from enum import Enum
import math
from typing import Dict, Any, List, Tuple


class MonopileClampType(Enum):
    BOLTED_FRICTION_COLLAR = "BOLTED_FRICTION_COLLAR"
    SPLIT_FLANGED_SLEEVE = "SPLIT_FLANGED_SLEEVE"
    SHEAR_KEY_REST_RING = "SHEAR_KEY_REST_RING"


@dataclass
class OffshoreMonopileExternalPlatformParameters:
    clamp_type: MonopileClampType = MonopileClampType.BOLTED_FRICTION_COLLAR
    steel_grade: str = "S355ML"
    steel_yield_mpa: float = 355.0
    steel_uts_mpa: float = 490.0
    monopile_od_mm: float = 7500.0             # Monopile transition piece outer diameter
    platform_width_mm: float = 2000.0          # Walkway clear radial cantilever width
    collar_height_mm: float = 1200.0           # Friction clamp collar axial height
    collar_thk_mm: float = 40.0                # Collar steel shell thickness
    friction_liner_thk_mm: float = 15.0        # Polyurethane elastomeric friction sheet
    friction_coeff: float = 0.35               # Polyurethane to painted steel friction
    clamp_bolt_dia_mm: float = 48.0            # M48 Grade 10.9 pre-tensioned studs
    clamp_bolt_count: int = 24                 # 24 clamping bolts across split joints
    clamp_bolt_pretension_kn: float = 720.0    # 720 kN per bolt pre-tension
    radial_outrigger_count: int = 8            # 8 radial cantilever support arms
    outrigger_profile: str = "HE 240 B"        # European wide flange beam section
    outrigger_depth_mm: float = 240.0
    outrigger_width_mm: float = 240.0
    outrigger_tf_mm: float = 17.0
    outrigger_tw_mm: float = 10.0
    grating_height_mm: float = 38.0            # Galvanized serrated bar grating
    live_load_kpa: float = 4.0                 # Personnel maintenance live load
    jtube_count: int = 2                       # 2 external dynamic cable J-Tubes
    jtube_od_mm: float = 610.0                 # 24" J-Tube caisson outer diameter
    jtube_wave_slam_kn: float = 65.0           # Extreme hydrodynamic wave slamming force
    handrail_height_mm: float = 1100.0         # Safety perimeter handrail height
    anode_count: int = 6                       # Sacrificial zinc bracelet anodes


@dataclass
class OffshoreMonopileExternalPlatformReport:
    total_clamping_force_kn: float
    collar_friction_capacity_kn: float
    total_factored_vertical_load_kn: float
    friction_slip_utilization: float
    cantilever_bending_moment_knm: float
    cantilever_bending_stress_mpa: float
    allowable_cantilever_bending_mpa: float
    cantilever_bending_utilization: float
    grating_deflection_mm: float
    allowable_grating_deflection_mm: float
    grating_deflection_utilization: float
    jtube_guide_shear_stress_mpa: float
    allowable_jtube_shear_mpa: float
    jtube_guide_utilization: float
    overall_utilization: float
    status: str
    governing_mode: str


class OffshoreMonopileExternalPlatformEngine:
    """
    Parametric calculation and CAD solid generation engine for Offshore Wind Monopile
    External Work Platform & J-Tube Caisson Clamping Collar (Tekla Macro S30).
    """

    def __init__(self, params: OffshoreMonopileExternalPlatformParameters):
        self.params = params

    def calculate(self) -> OffshoreMonopileExternalPlatformReport:
        p = self.params

        # 1. Total Clamping Friction Capacity vs Vertical Dead + Live Load (DNV-ST-0126)
        total_bolt_preload_kn = p.clamp_bolt_count * p.clamp_bolt_pretension_kn
        # Normal clamping force across the circumferential interface
        normal_clamp_force_kn = total_bolt_preload_kn
        friction_cap_kn = p.friction_coeff * normal_clamp_force_kn

        # Platform self-weight estimate
        r_inner = p.monopile_od_mm / 2.0
        r_outer = r_inner + p.platform_width_mm
        deck_area_m2 = math.pi * ((r_outer / 1000.0)**2 - (r_inner / 1000.0)**2)

        # Grating ~0.40 kN/m2, structural steel framing ~0.75 kN/m2
        dead_load_kn = deck_area_m2 * 1.15
        live_load_kn = deck_area_m2 * p.live_load_kpa
        # Factored vertical load: 1.20 G + 1.50 Q
        factored_vertical_kn = 1.20 * dead_load_kn + 1.50 * live_load_kn

        util_slip = factored_vertical_kn / friction_cap_kn if friction_cap_kn > 0 else 1.0

        # 2. Radial Cantilever Outrigger Beam Bending (HE 240 B)
        # Tributary sector load per outrigger arm
        trib_factor = 1.0 / p.radial_outrigger_count
        arm_dead_kn = dead_load_kn * trib_factor
        arm_live_kn = live_load_kn * trib_factor
        w_dist_factored_kn_m = (1.20 * arm_dead_kn + 1.50 * arm_live_kn) / (p.platform_width_mm / 1000.0)

        cant_len_m = p.platform_width_mm / 1000.0
        # M_cant = w * L^2 / 2 + concentrated perimeter crowd load (5.0 kN * 1.50 * L)
        m_dist = (w_dist_factored_kn_m * (cant_len_m**2)) / 2.0
        m_point = 7.50 * cant_len_m
        m_cant_knm = m_dist + m_point

        # Section modulus of HE 240 B (approx 938 cm3 = 938,000 mm3)
        h = p.outrigger_depth_mm
        b = p.outrigger_width_mm
        tf = p.outrigger_tf_mm
        tw = p.outrigger_tw_mm
        iz = (b * (h**3) - (b - tw) * ((h - 2.0 * tf)**3)) / 12.0
        wel = iz / (h / 2.0) if h > 0 else 1.0
        sigma_cant = (m_cant_knm * 1e6) / wel if wel > 0 else 999.0

        allowable_bending = 0.66 * p.steel_yield_mpa
        util_cant = sigma_cant / allowable_bending if allowable_bending > 0 else 1.0

        # 3. Bar Grating Serviceability Live Deflection Check
        # Grating spans across circumferential secondary joist stringers spaced at 1100mm
        grating_span_mm = 1100.0
        # Serviceability live load on 1m strip
        w_serv_n_mm = p.live_load_kpa * 1.0  # N/mm
        # Grating moment of inertia ~ 500,000 mm4/m
        i_grating = 500000.0
        e_steel = 210000.0
        # 5 * w * L^4 / (384 * E * I)
        grating_defl_mm = (5.0 * w_serv_n_mm * (grating_span_mm**4)) / (384.0 * e_steel * i_grating)
        allowable_defl_mm = grating_span_mm / 200.0
        util_grating = grating_defl_mm / allowable_defl_mm if allowable_defl_mm > 0 else 1.0

        # 4. J-Tube Caisson Guide Sleeve Shear Check (Wave Slamming)
        bracket_shear_area_mm2 = 2.0 * 25.0 * 300.0  # Twin 25mm gusset plates
        slam_force_n = p.jtube_wave_slam_kn * 1.30 * 1000.0
        tau_jtube = slam_force_n / bracket_shear_area_mm2 if bracket_shear_area_mm2 > 0 else 0.0
        allowable_shear = 0.40 * p.steel_yield_mpa
        util_jtube = tau_jtube / allowable_shear if allowable_shear > 0 else 1.0

        # 5. Governing Utilization & Mode
        utils = [
            (util_slip, "Friction Collar Interface Slip"),
            (util_cant, "Cantilever Outrigger Girder Bending"),
            (util_grating, "Bar Grating Live Deflection"),
            (util_jtube, "J-Tube Caisson Wave Slamming Shear")
        ]
        gov_util, gov_mode = max(utils, key=lambda x: x[0])
        status = "PASS" if gov_util <= 1.0 else "FAIL"

        return OffshoreMonopileExternalPlatformReport(
            total_clamping_force_kn=round(total_bolt_preload_kn, 1),
            collar_friction_capacity_kn=round(friction_cap_kn, 1),
            total_factored_vertical_load_kn=round(factored_vertical_kn, 1),
            friction_slip_utilization=round(util_slip, 3),
            cantilever_bending_moment_knm=round(m_cant_knm, 2),
            cantilever_bending_stress_mpa=round(sigma_cant, 1),
            allowable_cantilever_bending_mpa=round(allowable_bending, 1),
            cantilever_bending_utilization=round(util_cant, 3),
            grating_deflection_mm=round(grating_defl_mm, 2),
            allowable_grating_deflection_mm=round(allowable_defl_mm, 2),
            grating_deflection_utilization=round(util_grating, 3),
            jtube_guide_shear_stress_mpa=round(tau_jtube, 1),
            allowable_jtube_shear_mpa=round(allowable_shear, 1),
            jtube_guide_utilization=round(util_jtube, 3),
            overall_utilization=round(gov_util, 3),
            status=status,
            governing_mode=gov_mode
        )

    def generate_3d_solids(self) -> List[Dict[str, Any]]:
        """
        Generates 3D CAD solids representing the monopile shell, friction clamping
        collar segments, radial outrigger arms, outer fascia rim chords, grating deck,
        J-Tube caisson guide sleeves, handrails, and sacrificial zinc anodes.
        """
        p = self.params
        solids: List[Dict[str, Any]] = []

        r_mono = p.monopile_od_mm / 2.0
        r_outer = r_mono + p.platform_width_mm

        # 1. Monopile Cylindrical Transition Piece Shell
        solids.append({
            "name": "monopile_tp_shell_wall",
            "type": "cylinder",
            "radius": r_mono,
            "height": p.collar_height_mm + 2000.0,
            "position": [0.0, 0.0, 0.0],
            "material": "S355ML Shell",
            "color": "#334155",
            "description": "Monopile transition piece cylindrical primary shell wall"
        })

        # 2. Segmented Friction Clamping Collar Ring (4 curved quadrant segments)
        num_collar_segs = 4
        collar_r = r_mono + p.friction_liner_thk_mm + (p.collar_thk_mm / 2.0)
        for i in range(num_collar_segs):
            ang = (2.0 * math.pi * (i + 0.5)) / num_collar_segs
            cx = collar_r * math.cos(ang)
            cy = collar_r * math.sin(ang)
            chord_len = 2.0 * collar_r * math.sin(math.pi / num_collar_segs)
            solids.append({
                "name": f"friction_clamp_collar_segment_{i+1}",
                "type": "box",
                "dimensions": [chord_len, p.collar_thk_mm, p.collar_height_mm],
                "position": [cx, cy, 0.0],
                "rotation": [0.0, 0.0, math.degrees(ang) + 90.0],
                "material": "S355ML",
                "color": "#F59E0B",
                "description": f"Curved friction clamping collar segment {i+1}"
            })

        # 3. Radial Cantilever Outrigger Beams (HE 240 B)
        mid_r = (r_mono + r_outer) / 2.0
        for i in range(p.radial_outrigger_count):
            ang = (2.0 * math.pi * i) / p.radial_outrigger_count
            bx = mid_r * math.cos(ang)
            by = mid_r * math.sin(ang)
            solids.append({
                "name": f"radial_cantilever_outrigger_{i+1}",
                "type": "box",
                "dimensions": [p.platform_width_mm, p.outrigger_width_mm, p.outrigger_depth_mm],
                "position": [bx, by, p.collar_height_mm / 2.0 - p.outrigger_depth_mm / 2.0],
                "rotation": [0.0, 0.0, math.degrees(ang)],
                "material": p.steel_grade,
                "color": "#0284C7",
                "description": f"Radial cantilever outrigger girder HE 240 B arm {i+1}"
            })

        # 4. Outer Perimeter Fascia Rim Chords
        for i in range(p.radial_outrigger_count):
            ang1 = (2.0 * math.pi * i) / p.radial_outrigger_count
            ang2 = (2.0 * math.pi * (i + 1)) / p.radial_outrigger_count
            mid_ang = (ang1 + ang2) / 2.0
            cx = r_outer * math.cos(mid_ang)
            cy = r_outer * math.sin(mid_ang)
            chord_len = 2.0 * r_outer * math.sin(math.pi / p.radial_outrigger_count)
            solids.append({
                "name": f"outer_fascia_rim_chord_{i+1}",
                "type": "box",
                "dimensions": [chord_len, 30.0, p.outrigger_depth_mm],
                "position": [cx, cy, p.collar_height_mm / 2.0 - p.outrigger_depth_mm / 2.0],
                "rotation": [0.0, 0.0, math.degrees(mid_ang) + 90.0],
                "material": p.steel_grade,
                "color": "#0369A1",
                "description": f"Outer polygonal fascia channel chord {i+1}"
            })

        # 5. Galvanized Bar Grating Deck Sectors
        deck_z = p.collar_height_mm / 2.0 + p.grating_height_mm / 2.0
        for i in range(p.radial_outrigger_count):
            ang1 = (2.0 * math.pi * i) / p.radial_outrigger_count
            ang2 = (2.0 * math.pi * (i + 1)) / p.radial_outrigger_count
            mid_ang = (ang1 + ang2) / 2.0
            dx = mid_r * math.cos(mid_ang)
            dy = mid_r * math.sin(mid_ang)
            chord_len = 2.0 * mid_r * math.sin(math.pi / p.radial_outrigger_count)
            solids.append({
                "name": f"grating_deck_sector_{i+1}",
                "type": "box",
                "dimensions": [p.platform_width_mm * 0.96, chord_len * 0.96, p.grating_height_mm],
                "position": [dx, dy, deck_z],
                "rotation": [0.0, 0.0, math.degrees(mid_ang)],
                "material": "Galv Serrated Grating",
                "color": "#64748B",
                "description": f"Serrated bar grating walkway deck panel {i+1}"
            })

        # 6. J-Tube Caisson Guide Sleeves & Pipes
        j_angle_step = math.pi / 6.0
        for i in range(p.jtube_count):
            ang = j_angle_step * (i + 1)
            jx = (r_mono + p.platform_width_mm * 0.5) * math.cos(ang)
            jy = (r_mono + p.platform_width_mm * 0.5) * math.sin(ang)
            # Vertical J-tube guide caisson sleeve
            solids.append({
                "name": f"jtube_guide_sleeve_{i+1}",
                "type": "cylinder",
                "radius": (p.jtube_od_mm / 2.0) + 30.0,
                "height": 600.0,
                "position": [jx, jy, deck_z],
                "material": "S355ML",
                "color": "#10B981",
                "description": f"J-Tube dynamic cable guide sleeve collar {i+1}"
            })
            # J-tube pipe passing through
            solids.append({
                "name": f"jtube_caisson_pipe_{i+1}",
                "type": "cylinder",
                "radius": p.jtube_od_mm / 2.0,
                "height": p.collar_height_mm + 2500.0,
                "position": [jx, jy, 0.0],
                "material": "API 5L X65",
                "color": "#047857",
                "description": f"J-Tube dynamic subsea cable protective caisson pipe {i+1}"
            })

        # 7. Perimeter Safety Handrail Stanchions
        for i in range(p.radial_outrigger_count):
            ang = (2.0 * math.pi * i) / p.radial_outrigger_count
            hx = (r_outer - 40.0) * math.cos(ang)
            hy = (r_outer - 40.0) * math.sin(ang)
            solids.append({
                "name": f"handrail_safety_stanchion_{i+1}",
                "type": "cylinder",
                "radius": 24.0,
                "height": p.handrail_height_mm,
                "position": [hx, hy, deck_z + p.handrail_height_mm / 2.0],
                "material": "S355ML",
                "color": "#EAB308",
                "description": f"Galvanized safety handrail post stanchion {i+1}"
            })

        # 8. Sacrificial Zinc Anodes
        anode_z = -p.collar_height_mm / 2.0 - 150.0
        for i in range(p.anode_count):
            ang = (2.0 * math.pi * i) / p.anode_count
            ax = (r_mono + p.collar_thk_mm + 60.0) * math.cos(ang)
            ay = (r_mono + p.collar_thk_mm + 60.0) * math.sin(ang)
            solids.append({
                "name": f"zinc_anode_block_{i+1}",
                "type": "box",
                "dimensions": [120.0, 70.0, 200.0],
                "position": [ax, ay, anode_z],
                "material": "US Mil-A-18001K Zinc",
                "color": "#E2E8F0",
                "description": f"Cathodic protection sacrificial zinc anode {i+1}"
            })

        return solids

    def generate_cad_elements(self) -> List[Dict[str, Any]]:
        return self.generate_3d_solids()
