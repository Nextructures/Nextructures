"""
core/offshore_tp_monorail_crane_engine.py

Offshore Wind Jacket Transition Piece Internal Monorail Crane Girder & Hoist Trolley Run Engine
Compliant with DNV-ST-0126 (Support structures for wind turbines), BS EN 13001 (Cranes - General design),
ISO 19902, and EN 1993-6 (Crane supporting structures).
Tekla Macro S33.
"""

from dataclasses import dataclass, field
from enum import Enum
import math
from typing import Dict, Any, List, Tuple


class TpMonorailArrangement(Enum):
    FULL_CIRCUMFERENTIAL_RING = "FULL_CIRCUMFERENTIAL_RING"
    SECTOR_ARC_RUNWAY = "SECTOR_ARC_RUNWAY"
    CANTILEVER_HOIST_SPUR = "CANTILEVER_HOIST_SPUR"


@dataclass
class OffshoreTpMonorailCraneParameters:
    monorail_type: TpMonorailArrangement = TpMonorailArrangement.FULL_CIRCUMFERENTIAL_RING
    steel_grade: str = "S355ML"
    steel_yield_mpa: float = 355.0
    steel_uts_mpa: float = 490.0
    tp_internal_dia_mm: float = 6500.0         # Transition Piece interior diameter
    monorail_radius_mm: float = 2950.0          # Curved runway centerline radius
    runway_profile: str = "HE 300 B"            # Heavy European monorail runway section
    runway_depth_mm: float = 300.0              # Profile total depth
    runway_flange_width_mm: float = 300.0       # Bottom flange width
    runway_tf_mm: float = 19.0                  # Flange thickness
    runway_tw_mm: float = 11.0                  # Web thickness
    hoist_rated_load_tonnes: float = 5.0        # Rated working load limit (5.0 tonnes)
    hoist_self_weight_kn: float = 8.5           # Hoist & trolley deadweight
    dynamic_hoist_factor: float = 1.30          # DAF dynamic load coefficient (EN 13001)
    outrigger_bracket_count: int = 8            # Number of radial suspension outriggers
    outrigger_projection_mm: float = 300.0      # Outrigger cantilever projection
    hanger_rod_dia_mm: float = 36.0             # M36 Grade 8.8 suspension drop rods
    trolley_wheel_count: int = 4                # Number of trolley wheels
    buffer_impact_velocity_mps: float = 1.5     # End buffer impact design speed


@dataclass
class OffshoreTpMonorailCraneReport:
    total_factored_hoist_load_kn: float
    wheel_load_kn: float
    runway_arc_span_mm: float
    runway_bending_stress_mpa: float
    allowable_runway_bending_mpa: float
    runway_bending_utilization: float
    local_flange_bending_stress_mpa: float
    allowable_flange_bending_mpa: float
    local_flange_bending_utilization: float
    hanger_rod_tension_kn: float
    hanger_rod_stress_mpa: float
    allowable_rod_tension_mpa: float
    hanger_rod_utilization: float
    outrigger_bending_moment_knm: float
    outrigger_bending_stress_mpa: float
    allowable_outrigger_bending_mpa: float
    outrigger_bending_utilization: float
    buffer_impact_force_kn: float
    allowable_buffer_force_kn: float
    buffer_impact_utilization: float
    overall_utilization: float
    status: str
    governing_mode: str


class OffshoreTpMonorailCraneEngine:
    """
    Parametric calculation and CAD generation engine for TP Monorail Crane (Tekla S33).
    """

    def __init__(self, params: OffshoreTpMonorailCraneParameters = None):
        self.params = params or OffshoreTpMonorailCraneParameters()

    def calculate(self) -> OffshoreTpMonorailCraneReport:
        p = self.params
        fy = p.steel_yield_mpa
        mod_e = 205000.0  # MPa

        # 1. Total Factored Hoist & Trolley Load (BS EN 13001)
        wll_kn = p.hoist_rated_load_tonnes * 9.81  # ~49.05 kN
        p_total_kn = (wll_kn * p.dynamic_hoist_factor) + p.hoist_self_weight_kn  # ~72.27 kN
        f_wheel_kn = p_total_kn / max(p.trolley_wheel_count, 1)  # ~18.07 kN per wheel

        # 2. Runway Curved Beam Bending & Bi-Moment (EN 1993-6)
        # Arc length between radial suspension outriggers
        l_arc_mm = (2.0 * math.pi * p.monorail_radius_mm) / p.outrigger_bracket_count  # ~2316 mm
        # Midspan moment under central 2-wheel bogie (approx point load with curvature factor 1.15)
        m_runway_knm = (p_total_kn * (l_arc_mm / 1000.0) / 4.0) * 1.15  # ~48.1 kNm
        # IPE 360: h=360, b=170, tf=12.7, tw=8.0
        h = p.runway_depth_mm
        b = p.runway_flange_width_mm
        tf = p.runway_tf_mm
        tw = p.runway_tw_mm
        i_x = (b * (h ** 3.0) - (b - tw) * ((h - 2 * tf) ** 3.0)) / 12.0
        wel_x = i_x / (h / 2.0)  # mm3 (~904,000 mm3)
        sigma_runway_mpa = (m_runway_knm * 1e6) / wel_x
        allow_runway_mpa = 0.66 * fy
        runway_util = sigma_runway_mpa / max(allow_runway_mpa, 1.0)

        # Bottom Flange Local Wheel Bending (BS EN 13001-3-1 / DIN 4132)
        # Wheel rides on bottom flange; c_x ~ 2.10 for heavy wide-flange beams with cylindrical wheels
        c_x = 2.10
        sigma_flange_local_mpa = (c_x * (f_wheel_kn * 1000.0)) / (tf ** 2.0)
        allow_flange_mpa = 0.75 * fy
        flange_local_util = sigma_flange_local_mpa / max(allow_flange_mpa, 1.0)

        # 4. Suspension Drop Hanger Rod Tension (Grade 8.8 M36)
        # Outrigger carries reaction of adjacent two half-spans
        r_outrigger_kn = p_total_kn * 1.10
        # M36 tensile stress area As ~ 817 mm2
        a_s_rod = (math.pi / 4.0) * ((p.hanger_rod_dia_mm - 0.9382 * 4.0) ** 2.0)
        sigma_rod_mpa = (r_outrigger_kn * 1000.0) / a_s_rod
        # Grade 8.8 yield = 640 MPa, allowable = 0.60 * 640 = 384 MPa
        allow_rod_mpa = 0.60 * 640.0
        rod_util = sigma_rod_mpa / max(allow_rod_mpa, 1.0)

        # 5. Radial Cantilever Outrigger Suspension Bracket Bending
        # Outrigger projection arm: L_proj = outrigger_projection_mm
        m_outrig_knm = r_outrigger_kn * (p.outrigger_projection_mm / 1000.0)
        # Outrigger beam: HE 160 B (h=160, b=160, tf=13, tw=8, Wel ~ 311,000 mm3)
        wel_outrig = 311000.0
        sigma_outrig_mpa = (m_outrig_knm * 1e6) / wel_outrig
        allow_outrig_mpa = 0.66 * fy
        outrig_util = sigma_outrig_mpa / max(allow_outrig_mpa, 1.0)

        # 6. End Buffer Impact Resistance (EN 13001-2)
        # Kinetic energy of traveling hoist + load at 1.5 m/s: E_k = 0.5 * m * v^2
        m_trolley_kg = (p_total_kn * 1000.0) / 9.81
        e_k_joules = 0.5 * m_trolley_kg * (p.buffer_impact_velocity_mps ** 2.0)  # ~8280 J
        # Neoprene buffer stroke ~ 80 mm: F_buffer = E_k / stroke = 8280 / 0.08 = 103.5 kN
        f_buffer_kn = e_k_joules / (0.080 * 1000.0)
        # Buffer bracket shear capacity (2x 20 mm plates x 150 mm depth)
        a_buffer_shear = 2.0 * (20.0 * 150.0)
        allow_buffer_kn = (0.40 * fy * a_buffer_shear) / 1000.0  # ~852 kN
        buffer_util = f_buffer_kn / max(allow_buffer_kn, 1.0)

        # Overall Status & Governing Mode
        checks = [
            ("Runway Arc Bending", runway_util),
            ("Bottom Flange Wheel Bending", flange_local_util),
            ("Hanger Rod Tension", rod_util),
            ("Outrigger Bracket Bending", outrig_util),
            ("Buffer Impact Shear", buffer_util),
        ]
        checks.sort(key=lambda c: c[1], reverse=True)
        gov_mode, max_util = checks[0]
        status = "PASS" if max_util <= 1.0 else "FAIL"

        return OffshoreTpMonorailCraneReport(
            total_factored_hoist_load_kn=round(p_total_kn, 2),
            wheel_load_kn=round(f_wheel_kn, 2),
            runway_arc_span_mm=round(l_arc_mm, 1),
            runway_bending_stress_mpa=round(sigma_runway_mpa, 1),
            allowable_runway_bending_mpa=round(allow_runway_mpa, 1),
            runway_bending_utilization=round(runway_util, 3),
            local_flange_bending_stress_mpa=round(sigma_flange_local_mpa, 1),
            allowable_flange_bending_mpa=round(allow_flange_mpa, 1),
            local_flange_bending_utilization=round(flange_local_util, 3),
            hanger_rod_tension_kn=round(r_outrigger_kn, 1),
            hanger_rod_stress_mpa=round(sigma_rod_mpa, 1),
            allowable_rod_tension_mpa=round(allow_rod_mpa, 1),
            hanger_rod_utilization=round(rod_util, 3),
            outrigger_bending_moment_knm=round(m_outrig_knm, 2),
            outrigger_bending_stress_mpa=round(sigma_outrig_mpa, 1),
            allowable_outrigger_bending_mpa=round(allow_outrig_mpa, 1),
            outrigger_bending_utilization=round(outrig_util, 3),
            buffer_impact_force_kn=round(f_buffer_kn, 1),
            allowable_buffer_force_kn=round(allow_buffer_kn, 1),
            buffer_impact_utilization=round(buffer_util, 3),
            overall_utilization=round(max_util, 3),
            status=status,
            governing_mode=gov_mode,
        )

    def generate_3d_solids(self) -> List[Dict[str, Any]]:
        """
        Generate >= 12 parametric 3D CAD solid primitives representing the monorail crane system.
        """
        p = self.params
        solids = []

        # 1. Transition Piece Internal Shell Segment Reference
        solids.append({
            "name": "tp_internal_cylindrical_shell",
            "type": "ring",
            "outer_radius": p.tp_internal_dia_mm / 2.0 + 30.0,
            "inner_radius": p.tp_internal_dia_mm / 2.0,
            "height": 1800.0,
            "position": [0.0, 0.0, 0.0],
            "material": p.steel_grade,
            "color": "#334155",
            "description": "Transition Piece internal hull wall shell segment"
        })

        # 2. Curved Circumferential Monorail Runway Girder (Represented by polygonal chord segments)
        num_segments = 16
        for i in range(num_segments):
            angle1 = (2.0 * math.pi * i) / num_segments
            angle2 = (2.0 * math.pi * (i + 1)) / num_segments
            mid_angle = (angle1 + angle2) / 2.0
            cx = p.monorail_radius_mm * math.cos(mid_angle)
            cy = p.monorail_radius_mm * math.sin(mid_angle)
            seg_len = 2.0 * p.monorail_radius_mm * math.sin(math.pi / num_segments)
            solids.append({
                "name": f"monorail_runway_segment_{i+1}",
                "type": "box",
                "dimensions": [seg_len, p.runway_flange_width_mm, p.runway_depth_mm],
                "position": [cx, cy, 0.0],
                "rotation": [0.0, 0.0, math.degrees(mid_angle) + 90.0],
                "material": p.steel_grade,
                "color": "#0284C7",
                "description": f"Curved monorail IPE 360 runway beam chord {i+1}"
            })

        # 3. Radial Cantilever Suspension Outrigger Brackets (8 units)
        r_tp = p.tp_internal_dia_mm / 2.0
        r_mono = p.monorail_radius_mm
        bracket_len = r_tp - r_mono
        for i in range(p.outrigger_bracket_count):
            angle = (2.0 * math.pi * i) / p.outrigger_bracket_count
            mid_r = (r_tp + r_mono) / 2.0
            bx = mid_r * math.cos(angle)
            by = mid_r * math.sin(angle)
            solids.append({
                "name": f"suspension_outrigger_bracket_{i+1}",
                "type": "box",
                "dimensions": [bracket_len, 160.0, 160.0],
                "position": [bx, by, p.runway_depth_mm / 2.0 + 80.0],
                "rotation": [0.0, 0.0, math.degrees(angle)],
                "material": p.steel_grade,
                "color": "#475569",
                "description": f"Radial suspension outrigger bracket {i+1}"
            })

            # Drop Hanger Rod
            hx = r_mono * math.cos(angle)
            hy = r_mono * math.sin(angle)
            solids.append({
                "name": f"hanger_drop_rod_{i+1}",
                "type": "cylinder",
                "radius": p.hanger_rod_dia_mm / 2.0,
                "height": 180.0,
                "position": [hx, hy, p.runway_depth_mm / 2.0 + 90.0],
                "material": "Grade 8.8 Alloy",
                "color": "#F59E0B",
                "description": f"High-tensile hanger drop rod {i+1}"
            })

        # 4. Traveling Electric Chain Hoist & Trolley Carriage
        trolley_angle = math.radians(45.0)
        tx = p.monorail_radius_mm * math.cos(trolley_angle)
        ty = p.monorail_radius_mm * math.sin(trolley_angle)
        solids.append({
            "name": "hoist_trolley_carriage_body",
            "type": "box",
            "dimensions": [450.0, 320.0, 220.0],
            "position": [tx, ty, -p.runway_depth_mm / 2.0 - 110.0],
            "material": p.steel_grade,
            "color": "#DC2626",
            "description": "Motorized traveling hoist trolley chassis body"
        })

        # 5. Hoist Bottom Suspension Eye & Swivel Hook
        solids.append({
            "name": "hoist_suspension_swivel_hook",
            "type": "cylinder",
            "radius": 45.0,
            "height": 160.0,
            "position": [tx, ty, -p.runway_depth_mm / 2.0 - 260.0],
            "material": "Forged Alloy Steel",
            "color": "#FBBF24",
            "description": "Heavy-duty drop forged bottom cargo swivel hook"
        })

        # 6. Runway End Buffer Stops (Twin stops)
        solids.append({
            "name": "runway_end_buffer_stop_forward",
            "type": "box",
            "dimensions": [80.0, p.runway_flange_width_mm + 20.0, p.runway_depth_mm * 0.7],
            "position": [p.monorail_radius_mm, 0.0, 0.0],
            "material": p.steel_grade,
            "color": "#EAB308",
            "description": "Runway travel limit mechanical buffer stop"
        })

        # 7. Neoprene Shock Absorber Pad
        solids.append({
            "name": "neoprene_buffer_shock_absorber",
            "type": "cylinder",
            "radius": 40.0,
            "height": 80.0,
            "position": [p.monorail_radius_mm - 50.0, 0.0, 0.0],
            "material": "Neoprene 70 ShA",
            "color": "#1E293B",
            "description": "Elastomeric shock absorber impact cushion pad"
        })

        return solids

    generate_cad_elements = generate_3d_solids
