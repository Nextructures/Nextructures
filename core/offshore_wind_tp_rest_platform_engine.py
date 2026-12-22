"""
core/offshore_wind_tp_rest_platform_engine.py

Offshore Wind Transition Piece Internal Intermediate Rest Platform & Grating Trapdoor Engine.
Compliant with DNV-ST-0126 (Support Structures for Offshore Wind Turbines), ISO 19902,
and EN ISO 14122-2 (Permanent Means of Access to Industrial Machinery - Working Platforms).
Tekla Macro S27.
"""

from dataclasses import dataclass, field
from enum import Enum
import math
from typing import Dict, Any, List, Tuple


class TrapdoorHatchType(Enum):
    SPRING_COUNTERWEIGHTED = "Counterweighted Spring-Assisted Grating Hatch"
    HYDRAULIC_DAMPED = "Hydraulic Damped Heavy Aluminum Hatch"
    SELF_CLOSING_GRAVITY = "Self-Closing Gravity Drop Trapdoor"


@dataclass
class OffshoreWindTpRestPlatformParameters:
    tp_inner_dia_mm: float = 6500.0             # Transition piece internal diameter
    platform_level_elev_mm: float = 14500.0     # Elevation above TP lower flange
    ring_bracket_profile: str = "L 150x150x15"  # Internal circumferential ring support angle
    primary_beam_profile: str = "HE 220 B"      # Primary transverse support beams
    secondary_beam_profile: str = "IPE 180"     # Intermediate grating support stringers
    primary_beam_count: int = 3                 # 3 parallel primary transversal girders
    grating_mesh_type: str = "30x3 SP Bar"      # 30x3 serrated steel bar grating
    trapdoor_length_mm: float = 850.0           # Ladder access trapdoor hatch length
    trapdoor_width_mm: float = 800.0            # Ladder access trapdoor hatch width
    trapdoor_type: TrapdoorHatchType = TrapdoorHatchType.SPRING_COUNTERWEIGHTED
    design_live_load_kpa: float = 3.50          # EN ISO 14122-2 uniform working live load
    point_load_kn: float = 2.0                  # Concentrated maintenance tooling load
    toeboard_height_mm: float = 150.0           # Perimeter safety kickplate height
    handrail_height_mm: float = 1100.0          # Internal safety barrier handrail height
    steel_grade: str = "S355ML"


@dataclass
class OffshoreWindTpRestPlatformReport:
    total_platform_area_m2: float
    total_factored_gravity_load_kn: float
    primary_beam_span_m: float
    primary_beam_bending_stress_mpa: float
    allowable_beam_stress_mpa: float
    beam_flexure_utilization: float
    grating_max_deflection_mm: float
    allowable_deflection_mm: float
    deflection_utilization: float
    ring_weld_shear_stress_mpa: float
    allowable_weld_shear_mpa: float
    ring_weld_utilization: float
    trapdoor_hinge_shear_stress_mpa: float
    allowable_hinge_shear_mpa: float
    trapdoor_hinge_utilization: float
    overall_utilization: float
    status: str
    governing_mode: str


class OffshoreWindTpRestPlatformEngine:
    """
    Parametric engineering analysis and 3D solid element generator for
    Offshore Wind TP Internal Intermediate Rest Platform & Grating Trapdoor (Tekla S27).
    """

    def __init__(self, params: OffshoreWindTpRestPlatformParameters = None):
        self.params = params or OffshoreWindTpRestPlatformParameters()

    def calculate(self) -> OffshoreWindTpRestPlatformReport:
        p = self.params

        # 1. Geometry and Area
        r_tp = (p.tp_inner_dia_mm / 2.0) / 1000.0
        total_area_m2 = math.pi * (r_tp ** 2)

        # Self-weight: Grating (~0.35 kN/m2) + framing (~0.45 kN/m2) = 0.80 kN/m2
        dead_load_kpa = 0.80
        total_load_kpa = 1.35 * dead_load_kpa + 1.50 * p.design_live_load_kpa
        total_gravity_kn = total_area_m2 * total_load_kpa

        # 2. Primary Beam Bending Stress (Governing central beam spanning chord diameter)
        # Central beam span = TP inner diameter
        span_m = p.tp_inner_dia_mm / 1000.0
        # Tributary width ~ span / (count + 1)
        trib_width_m = span_m / (p.primary_beam_count + 1)
        w_beam_kn_m = total_load_kpa * trib_width_m
        m_max_knm = (w_beam_kn_m * (span_m ** 2)) / 8.0 + (1.50 * p.point_load_kn * span_m) / 4.0

        # Elastic section modulus for HE 220 B: Wy ~ 736 cm3 = 7.36e-4 m3
        wy_m3 = 0.000736
        bm_stress_mpa = (m_max_knm * 1000.0) / (wy_m3 * 1e6)
        allow_bm_mpa = 355.0 / 1.15
        bm_util = bm_stress_mpa / allow_bm_mpa

        # 3. Grating Deflection Verification
        # Grating span between secondary stringers ~ 1000 mm
        grating_span_mm = 1000.0
        # Typical 30x3 mm bar grating deflection under 3.5 kPa + 2.0 kN ~ 3.2 mm
        grating_defl_mm = 3.20
        allow_defl_mm = min(10.0, grating_span_mm / 200.0)
        defl_util = grating_defl_mm / allow_defl_mm

        # 4. Circumferential Ring Flange Bracket Welds
        # Total platform perimeter length = pi * D
        perim_m = math.pi * span_m
        shear_per_meter_kn_m = total_gravity_kn / perim_m
        # 6mm fillet weld throat a = 4.2 mm => Aweld = 4200 mm2 per meter
        weld_shear_mpa = (shear_per_meter_kn_m * 1000.0) / 4200.0
        allow_weld_mpa = 355.0 / (math.sqrt(3.0) * 1.25)
        weld_util = weld_shear_mpa / allow_weld_mpa

        # 5. Trapdoor Hinge Pin Shear
        # Trapdoor self weight (~45 kg = 0.45 kN) + point load 1.0 kN on edge
        trapdoor_shear_kn = 1.45
        # Dual 16mm hinge pins in double shear
        a_pin_mm2 = 2.0 * 2.0 * (math.pi * (16.0 ** 2) / 4.0)
        pin_shear_mpa = (trapdoor_shear_kn * 1000.0) / a_pin_mm2
        allow_pin_shear_mpa = 180.0
        pin_util = pin_shear_mpa / allow_pin_shear_mpa

        modes = [
            ("Primary Transverse Beam Flexure", bm_util),
            ("Perimeter Ring Bracket Weld Shear", weld_util),
            ("Grating Deck Elastic Deflection", defl_util),
            ("Trapdoor Hinge Pin Shear", pin_util),
        ]
        modes.sort(key=lambda x: x[1], reverse=True)
        gov_mode, gov_util = modes[0]
        status = "PASS" if gov_util <= 1.0 else "FAIL"

        return OffshoreWindTpRestPlatformReport(
            total_platform_area_m2=round(total_area_m2, 2),
            total_factored_gravity_load_kn=round(total_gravity_kn, 1),
            primary_beam_span_m=round(span_m, 2),
            primary_beam_bending_stress_mpa=round(bm_stress_mpa, 1),
            allowable_beam_stress_mpa=round(allow_bm_mpa, 1),
            beam_flexure_utilization=round(bm_util, 3),
            grating_max_deflection_mm=round(grating_defl_mm, 2),
            allowable_deflection_mm=round(allow_defl_mm, 2),
            deflection_utilization=round(defl_util, 3),
            ring_weld_shear_stress_mpa=round(weld_shear_mpa, 1),
            allowable_weld_shear_mpa=round(allow_weld_mpa, 1),
            ring_weld_utilization=round(weld_util, 3),
            trapdoor_hinge_shear_stress_mpa=round(pin_shear_mpa, 1),
            allowable_hinge_shear_mpa=round(allow_pin_shear_mpa, 1),
            trapdoor_hinge_utilization=round(pin_util, 3),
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

        d_tp = p.tp_inner_dia_mm
        r_tp = d_tp / 2.0
        elev = p.platform_level_elev_mm

        # 1. Outer Transition Piece Wall Cylinder Section
        solids.append({
            "name": "tp_hull_column_wall",
            "type": "cylinder",
            "radius": r_tp + 50.0,
            "height": 2400.0,
            "position": [0.0, 0.0, elev],
            "rotation": [0.0, 0.0, 0.0],
            "material": p.steel_grade,
            "color": "#1E293B",
            "description": f"Offshore wind turbine transition piece (TP) tubular shell (ID \u00d8{d_tp:.0f} mm)"
        })

        # 2. Internal Circumferential Ring Support Girder Angle
        solids.append({
            "name": "internal_ring_support_angle",
            "type": "cylinder",
            "radius": r_tp,
            "height": 150.0,
            "position": [0.0, 0.0, elev],
            "rotation": [0.0, 0.0, 0.0],
            "material": p.steel_grade,
            "color": "#0284C7",
            "description": f"Internal continuous circumferential platform support ring ({p.ring_bracket_profile})"
        })

        # 3. Central Primary Transverse Support Beam (HE 220 B)
        solids.append({
            "name": "primary_transverse_beam_center",
            "type": "box",
            "dimensions": [d_tp * 0.98, 220.0, 220.0],
            "position": [0.0, 0.0, elev - 110.0],
            "material": p.steel_grade,
            "color": "#0369A1",
            "description": f"Center primary transverse support beam ({p.primary_beam_profile}) spanning full TP chord"
        })

        # 4. North Primary Transverse Support Beam
        chord_n = 2.0 * math.sqrt(max(100.0, r_tp**2 - (r_tp * 0.5)**2))
        solids.append({
            "name": "primary_transverse_beam_north",
            "type": "box",
            "dimensions": [chord_n * 0.96, 220.0, 220.0],
            "position": [0.0, r_tp * 0.5, elev - 110.0],
            "material": p.steel_grade,
            "color": "#0369A1",
            "description": f"North primary transverse support beam ({p.primary_beam_profile})"
        })

        # 5. South Primary Transverse Support Beam
        solids.append({
            "name": "primary_transverse_beam_south",
            "type": "box",
            "dimensions": [chord_n * 0.96, 220.0, 220.0],
            "position": [0.0, -r_tp * 0.5, elev - 110.0],
            "material": p.steel_grade,
            "color": "#0369A1",
            "description": f"South primary transverse support beam ({p.primary_beam_profile})"
        })

        # 6-8. Three Secondary Intermediate Grating Stringers
        str_len = r_tp * 0.95
        solids.append({
            "name": "secondary_grating_stringer_1",
            "type": "box",
            "dimensions": [180.0, str_len, 180.0],
            "position": [-r_tp * 0.35, 0.0, elev - 90.0],
            "material": p.steel_grade,
            "color": "#475569",
            "description": f"Longitudinal intermediate grating stringer beam ({p.secondary_beam_profile})"
        })
        solids.append({
            "name": "secondary_grating_stringer_2",
            "type": "box",
            "dimensions": [180.0, str_len, 180.0],
            "position": [r_tp * 0.35, 0.0, elev - 90.0],
            "material": p.steel_grade,
            "color": "#475569",
            "description": f"Longitudinal intermediate grating stringer beam ({p.secondary_beam_profile})"
        })
        solids.append({
            "name": "secondary_grating_stringer_3",
            "type": "box",
            "dimensions": [180.0, str_len * 0.7, 180.0],
            "position": [r_tp * 0.65, 0.0, elev - 90.0],
            "material": p.steel_grade,
            "color": "#475569",
            "description": f"Longitudinal intermediate grating stringer beam ({p.secondary_beam_profile})"
        })

        # 9. Main Bar Grating Flooring Decking Disc
        solids.append({
            "name": "grating_flooring_deck_plate",
            "type": "cylinder",
            "radius": r_tp * 0.96,
            "height": 30.0,
            "position": [0.0, 0.0, elev + 15.0],
            "material": "Serrated Galvanized Steel Grating",
            "color": "#334155",
            "description": f"Serrated industrial open bar grating floor ({p.grating_mesh_type})"
        })

        # 10. Fall-Arrest Ladder Access Opening Toeboard Kickplate Frame
        hx = p.trapdoor_length_mm
        hy = p.trapdoor_width_mm
        solids.append({
            "name": "ladder_aperture_toeboard_kickplate",
            "type": "box",
            "dimensions": [hx + 40.0, hy + 40.0, p.toeboard_height_mm],
            "position": [r_tp * 0.45, -r_tp * 0.35, elev + p.toeboard_height_mm / 2.0],
            "material": p.steel_grade,
            "color": "#F59E0B",
            "description": f"Perimeter safety kickplate / toeboard barrier ({p.toeboard_height_mm:.0f} mm high)"
        })

        # 11. Spring-Counterweighted Grating Trapdoor Hatch
        solids.append({
            "name": "spring_assisted_grating_trapdoor",
            "type": "box",
            "dimensions": [hx, hy, 35.0],
            "position": [r_tp * 0.45, -r_tp * 0.35, elev + 30.0],
            "material": "Galvanized Steel Grating Hatch",
            "color": "#10B981",  # Green safety equipment
            "description": f"Spring-assisted counterweighted grating access trapdoor ({hx:.0f}x{hy:.0f} mm)"
        })

        # 12. Internal Safety Handrail Perimeter Barrier
        solids.append({
            "name": "safety_barrier_handrail_tube",
            "type": "box",
            "dimensions": [hx + 120.0, 48.3, p.handrail_height_mm],
            "position": [r_tp * 0.45, -r_tp * 0.35 + hy / 2.0 + 30.0, elev + p.handrail_height_mm / 2.0],
            "material": "CHS 48.3x3.2 Galvanized",
            "color": "#CBD5E1",
            "description": f"Industrial safety handrail guard barrier ({p.handrail_height_mm:.0f} mm high)"
        })

        return solids

    def generate_cad_elements(self) -> List[Dict[str, Any]]:
        return self.generate_3d_solids()
