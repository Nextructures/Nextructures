"""
core/cable_stayed_tower_saddle_engine.py

Design and 3D parametric modeling engine for Cable-Stayed Bridge Tower
Cable Saddle Casing & Friction Anchor Head (Tekla Component 1066).
Compliant with PTI Recommendations for Stay Cable Design, fib Bulletin 89,
EN 1993-1-11, EN 1992-1-1, and CIP 2018.
"""

import math
from dataclasses import dataclass
from enum import Enum
from typing import List, Dict, Any, Tuple, Optional


class SaddleFrictionType(str, Enum):
    INDIVIDUAL_STRAND_FRICTION = "INDIVIDUAL_STRAND_FRICTION"   # Individual HDPE-lined guide tubes with wedge splitters
    MONOSTRAND_CLAMPED = "MONOSTRAND_CLAMPED"                   # Transverse post-tensioned friction clamped saddle
    ISOLATED_CRADLE_ROCKER = "ISOLATED_CRADLE_ROCKER"           # Articulated rocker saddle on elastomeric bearings


@dataclass
class CableStayedTowerSaddleParameters:
    """Design parameters for Cable-Stayed Bridge Tower Saddle (Component 1066)."""
    saddle_type: SaddleFrictionType = SaddleFrictionType.INDIVIDUAL_STRAND_FRICTION
    casing_steel_grade: str = "S420ML (fy=420 MPa)"
    casing_yield_mpa: float = 420.0
    forging_grade: str = "Forged Alloy 42CrMo4 QT (fy=690 MPa)"
    forging_yield_mpa: float = 690.0

    # Curved Saddle Conduit Casing
    saddle_radius_mm: float = 4500.0                    # Radius of curvature of stay cable centerline (mm)
    saddle_arc_angle_deg: float = 48.0                  # Total stay deviation arc angle across pylon (deg)
    conduit_casing_od_mm: float = 610.0                 # Casing outer pipe diameter (mm)
    conduit_casing_wt_mm: float = 35.0                  # Casing wall thickness (mm)

    # Multi-Strand Individual Guide Tubes Bundle
    strand_count: int = 75                              # Number of 0.6-inch seven-wire prestressing strands
    strand_diameter_mm: float = 15.7                    # Strand nominal diameter (mm)
    individual_tube_od_mm: float = 28.0                 # Stainless/HDPE individual guide tube outer dia (mm)
    individual_tube_wt_mm: float = 2.5                  # Individual tube wall thickness (mm)
    friction_coefficient: float = 0.25                  # HDPE / stainless strand friction coefficient

    # Heavy Anchor Head Bearing Plates (Entry / Exit Throats)
    bearing_plate_od_mm: float = 1100.0                 # Bearing ring plate outer diameter (mm)
    bearing_plate_id_mm: float = 620.0                  # Bearing plate inner bore diameter (mm)
    bearing_plate_thk_mm: float = 80.0                  # Bearing plate thickness (mm)

    # Transverse Post-Tensioning Clamping Tie-Rods
    tie_rod_count: int = 4                              # Number of transverse post-tensioning clamping rods
    tie_rod_dia_mm: float = 47.0                        # Grade 10.9 clamping tie-rod diameter (mm)
    tie_rod_preload_kn: float = 650.0                   # Preload tension per tie-rod (kN)
    tie_rod_spacing_mm: float = 900.0                   # Spacing between transverse tie-rods (mm)

    # Pylon Internal Diaphragm Stiffeners
    diaphragm_count: int = 6                            # Number of load distribution diaphragm stiffeners
    diaphragm_thk_mm: float = 30.0                      # Diaphragm plate thickness (mm)
    pylon_concrete_fck_mpa: float = 55.0                # Concrete characteristic cylinder strength fck (MPa)

    # Design Stay Tension & Live Load Unbalance (PTI / fib)
    max_stay_tension_kn: float = 14500.0                # Factored peak stay cable tension T_max (kN)
    differential_tension_kn: float = 2400.0             # Maximum live load asymmetric differential tension \u0394T (kN)


@dataclass
class CableStayedTowerSaddleReport:
    """Calculated engineering checks and capacity ratios for Component 1066."""
    radial_line_load_kn_per_m: float
    concrete_bearing_stress_mpa: float
    allowable_concrete_bearing_mpa: float
    concrete_bearing_utilization: float

    friction_slip_capacity_kn: float
    differential_slip_utilization: float

    casing_bending_stress_mpa: float
    allowable_casing_mpa: float
    casing_utilization: float

    bearing_plate_stress_mpa: float
    allowable_plate_mpa: float
    bearing_plate_utilization: float

    tie_rod_stress_mpa: float
    allowable_tie_rod_mpa: float
    tie_rod_utilization: float

    overall_utilization: float
    status: str
    governing_mode: str


class CableStayedTowerSaddleEngine:
    """Engineering calculation and 3D solid element generator for Tower Cable Saddle (1066)."""

    def __init__(self, params: Optional[CableStayedTowerSaddleParameters] = None):
        self.params = params or CableStayedTowerSaddleParameters()

    def calculate(self, params: Optional[CableStayedTowerSaddleParameters] = None) -> CableStayedTowerSaddleReport:
        """Evaluates concrete bedding bearing, differential strand slip, casing bending, and tie-rod tension."""
        p = params or self.params

        radius_m = p.saddle_radius_mm / 1000.0
        arc_rad = math.radians(p.saddle_arc_angle_deg)

        # 1. Concrete Bedding Confined Radial Bearing Stress (fib Bulletin 89 / PTI 2018)
        # Radial line thrust q_r = T_max / R
        radial_line_load_kn_m = p.max_stay_tension_kn / max(0.5, radius_m)
        contact_w_mm = p.conduit_casing_od_mm
        # Radial contact stress over projected width
        concrete_bearing_mpa = (radial_line_load_kn_m * 1000.0) / (contact_w_mm * 1000.0)
        # Triaxially confined concrete allowable bearing stress under embedded saddle
        f_cd = p.pylon_concrete_fck_mpa / 1.50
        allowable_concrete_mpa = min(f_cd * 2.2, 45.0)  # Confined enhancement factor
        u_bearing = concrete_bearing_mpa / max(1.0, allowable_concrete_mpa)

        # 2. Friction Differential Strand Clamping Resistance (Eytelwein-Euler + Mechanical Clamp)
        # Eytelwein holding ratio e^(mu * theta)
        holding_ratio = math.exp(p.friction_coefficient * arc_rad)
        fric_differential_kn = p.max_stay_tension_kn * (1.0 - (1.0 / max(1.01, holding_ratio)))
        # Mechanical clamping wedges contribution
        mech_clamp_kn = (p.tie_rod_count * p.tie_rod_preload_kn * 0.35)
        total_slip_cap_kn = (fric_differential_kn + mech_clamp_kn) / 1.15
        u_slip = p.differential_tension_kn / max(1.0, total_slip_cap_kn)

        # 3. Curved Casing Winkler-Bach Extreme Fiber Flexure (EN 1993-1-11)
        # Radial line load causing curvature flattening moment
        moment_casing_knm = (radial_line_load_kn_m * (radius_m ** 2) * 0.015)
        ro = p.conduit_casing_od_mm * 0.5
        ri = ro - p.conduit_casing_wt_mm
        w_el_mm3 = (math.pi / 4.0) * ((ro**4 - ri**4) / ro)
        casing_stress_mpa = (moment_casing_knm * 1.0e6) / max(1.0, w_el_mm3)
        allowable_casing_mpa = p.casing_yield_mpa / 1.05
        u_casing = casing_stress_mpa / max(1.0, allowable_casing_mpa)

        # 4. Anchor Head Bearing Ring Plate Punching / Bending (PTI)
        plate_area_mm2 = (math.pi / 4.0) * (p.bearing_plate_od_mm**2 - p.bearing_plate_id_mm**2)
        plate_stress_mpa = (p.max_stay_tension_kn * 1000.0) / max(1.0, plate_area_mm2)
        allowable_plate_mpa = (0.85 * p.forging_yield_mpa) / 1.10
        u_plate = plate_stress_mpa / max(1.0, allowable_plate_mpa)

        # 5. Transverse Post-Tensioning Clamping Tie-Rods (EN 1993-1-8)
        # Radial bursting reaction kick
        bursting_kick_kn = radial_line_load_kn_m * radius_m * (1.0 - math.cos(arc_rad * 0.5))
        rod_area_mm2 = (math.pi / 4.0) * (p.tie_rod_dia_mm ** 2)
        total_rod_tension_kn = p.tie_rod_preload_kn + (bursting_kick_kn / max(1, p.tie_rod_count))
        tie_rod_stress_mpa = (total_rod_tension_kn * 1000.0) / max(1.0, rod_area_mm2)
        allowable_tie_rod_mpa = 900.0 / 1.25  # Grade 10.9 rod allowable tension
        u_tie_rods = tie_rod_stress_mpa / max(1.0, allowable_tie_rod_mpa)

        utils = {
            "Pylon Bedding Concrete Bearing": u_bearing,
            "Differential Live Load Strand Slip": u_slip,
            "Curved Casing Winkler-Bach Flexure": u_casing,
            "Anchor Head Bearing Plate Stress": u_plate,
            "Transverse Clamping Tie-Rod Tension": u_tie_rods,
        }
        gov_mode = max(utils, key=utils.get)
        ov_util = utils[gov_mode]
        status = "PASS" if ov_util <= 1.00 else "FAIL"

        return CableStayedTowerSaddleReport(
            radial_line_load_kn_per_m=radial_line_load_kn_m,
            concrete_bearing_stress_mpa=concrete_bearing_mpa,
            allowable_concrete_bearing_mpa=allowable_concrete_mpa,
            concrete_bearing_utilization=u_bearing,
            friction_slip_capacity_kn=total_slip_cap_kn,
            differential_slip_utilization=u_slip,
            casing_bending_stress_mpa=casing_stress_mpa,
            allowable_casing_mpa=allowable_casing_mpa,
            casing_utilization=u_casing,
            bearing_plate_stress_mpa=plate_stress_mpa,
            allowable_plate_mpa=allowable_plate_mpa,
            bearing_plate_utilization=u_plate,
            tie_rod_stress_mpa=tie_rod_stress_mpa,
            allowable_tie_rod_mpa=allowable_tie_rod_mpa,
            tie_rod_utilization=u_tie_rods,
            overall_utilization=ov_util,
            status=status,
            governing_mode=gov_mode,
        )

    def generate_cad_elements(
        self,
        origin: Any = (0.0, 0.0, 0.0),
        params: Optional[CableStayedTowerSaddleParameters] = None
    ) -> List[Dict[str, Any]]:
        """Generates 3D CAD parametric geometry elements for the tower saddle (Component 1066)."""
        if isinstance(origin, CableStayedTowerSaddleParameters):
            params = origin
            origin = (0.0, 0.0, 0.0)
        p = params or self.params
        ox, oy, oz = origin
        elements: List[Dict[str, Any]] = []

        arc_rad = math.radians(p.saddle_arc_angle_deg)
        chord_len = 2.0 * p.saddle_radius_mm * math.sin(arc_rad * 0.5)

        # 1. Curved Steel Saddle Conduit Casing
        elements.append({
            "name": "Curved Steel Saddle Conduit Casing",
            "type": "CURVED_STEEL_SADDLE_CONDUIT_CASING",
            "origin": [ox, oy, oz],
            "radius": p.saddle_radius_mm,
            "arc_angle": p.saddle_arc_angle_deg,
            "diameter": p.conduit_casing_od_mm,
            "wall_thickness": p.conduit_casing_wt_mm,
            "material": p.casing_steel_grade,
            "color": "#1e3a8a",  # Deep Pylon Steel Blue
            "description": f"Curved stay casing R={p.saddle_radius_mm:.0f}mm arc={p.saddle_arc_angle_deg:.1f}deg OD={p.conduit_casing_od_mm:.0f}mm",
        })

        # 2. Multi-Strand Internal Individual Guide Tubes Bundle
        elements.append({
            "name": "Multi-Strand Guide Tubes Bundle",
            "type": "MULTI_STRAND_INTERNAL_GUIDE_TUBES_BUNDLE",
            "origin": [ox, oy, oz],
            "strand_count": p.strand_count,
            "strand_dia": p.strand_diameter_mm,
            "tube_od": p.individual_tube_od_mm,
            "material": "Stainless 316L / HDPE Sleeves",
            "color": "#94a3b8",  # Strand Steel Silver
            "description": f"{p.strand_count}x Individual stay strands (0.6-inch) with HDPE anti-fretting sleeves",
        })

        # 3. Entry Anchor Head Bearing Plate South
        elements.append({
            "name": "Anchor Head Bearing Plate South",
            "type": "ENTRY_ANCHOR_HEAD_BEARING_PLATE_SOUTH",
            "origin": [ox - chord_len * 0.5, oy, oz],
            "outer_diameter": p.bearing_plate_od_mm,
            "bore_diameter": p.bearing_plate_id_mm,
            "thickness": p.bearing_plate_thk_mm,
            "material": p.forging_grade,
            "color": "#b45309",  # Forged Amber
            "description": f"Forged anchor bearing ring OD={p.bearing_plate_od_mm:.0f} t={p.bearing_plate_thk_mm:.0f}mm South throat",
        })

        # 4. Exit Anchor Head Bearing Plate North
        elements.append({
            "name": "Anchor Head Bearing Plate North",
            "type": "EXIT_ANCHOR_HEAD_BEARING_PLATE_NORTH",
            "origin": [ox + chord_len * 0.5, oy, oz],
            "outer_diameter": p.bearing_plate_od_mm,
            "bore_diameter": p.bearing_plate_id_mm,
            "thickness": p.bearing_plate_thk_mm,
            "material": p.forging_grade,
            "color": "#b45309",  # Forged Amber
            "description": f"Forged anchor bearing ring OD={p.bearing_plate_od_mm:.0f} t={p.bearing_plate_thk_mm:.0f}mm North throat",
        })

        # 5. Transverse Post-Tensioning Clamping Tie-Rods
        elements.append({
            "name": "Transverse Post-Tensioning Tie-Rods",
            "type": "TRANSVERSE_POST_TENSIONING_TIE_RODS",
            "origin": [ox, oy, oz],
            "rod_count": p.tie_rod_count,
            "diameter": p.tie_rod_dia_mm,
            "preload_kn": p.tie_rod_preload_kn,
            "material": "Grade 10.9 Prestressing Tie-Rods",
            "color": "#dc2626",  # High-Strength Red Tie-Rods
            "description": f"{p.tie_rod_count}x M{p.tie_rod_dia_mm:.0f} Transverse clamping rods ({p.tie_rod_preload_kn:.0f}kN preload each)",
        })

        # 6. Pylon Internal Diaphragm Stiffeners
        elements.append({
            "name": "Pylon Internal Diaphragm Stiffeners",
            "type": "PYLON_INTERNAL_DIAPHRAGM_STIFFENERS",
            "origin": [ox, oy, oz],
            "diaphragm_count": p.diaphragm_count,
            "thickness": p.diaphragm_thk_mm,
            "material": p.casing_steel_grade,
            "color": "#334155",  # Slate Diaphragms
            "description": f"{p.diaphragm_count}x Internal transverse load-transfer stiffener diaphragms t={p.diaphragm_thk_mm:.0f}mm",
        })

        # 7. Friction Differential Clamping Wedges
        elements.append({
            "name": "Friction Differential Clamp Wedges",
            "type": "FRICTION_DIFFERENTIAL_CLAMP_WEDGES",
            "origin": [ox, oy, oz + p.conduit_casing_od_mm * 0.5],
            "material": "Hardened Alloy Splitter Wedges",
            "color": "#0284c7",  # Structural Blue Wedges
            "description": "Internal split friction clamping wedges locking strands against asymmetric live loads",
        })

        # 8. Elastomeric Buffer Vibration Dampers
        elements.append({
            "name": "Elastomeric Buffer Vibration Dampers",
            "type": "ELASTOMERIC_BUFFER_VIBRATION_DAMPERS",
            "origin": [ox, oy, oz - p.conduit_casing_od_mm * 0.5],
            "material": "High-Damping Neoprene Elastomer",
            "color": "#1e293b",  # Damping Rubber Black
            "description": "Elastomeric cushion dampers isolating high-frequency stay cable transverse vibrations",
        })

        # 9. Grout Injection Ports and Vents
        elements.append({
            "name": "Grout Injection Ports & Vents",
            "type": "GROUT_INJECTION_PORTS_AND_VENTS",
            "origin": [ox, oy, oz + 400.0],
            "port_count": 4,
            "material": "Stainless Grout Fittings",
            "color": "#f59e0b",  # Brass Amber Fittings
            "description": "High-pressure cementitious / wax grout injection inlet ports and air escape vents",
        })

        # 10. Neoprene Waterstop Weather Seals
        elements.append({
            "name": "Neoprene Waterstop Weather Seals",
            "type": "NEOPRENE_WATERSTOP_WEATHER_SEALS",
            "origin": [ox, oy, oz],
            "seal_count": 2,
            "material": "EPDM/Neoprene Marine Boot Seals",
            "color": "#0f172a",  # Pitch Black Weather Seals
            "description": "Dual weather-tight elastomeric boot sleeves sealing stay cable exit throats against water ingress",
        })

        return elements
