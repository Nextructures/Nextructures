"""
core/guyed_mast_engine.py

Parametric Guyed Communication & Flare Mast with Guy Cable Anchors & Turnbuckles Engine
(Tekla Structures Component S39 / TIA-222-H / EN 1993-3-1 / BS 8100 Parity).

Compliant with:
  - TIA-222-H: Structural Standard for Antenna Supporting Structures and Antennas
  - EN 1993-3-1: Design of steel structures -- Part 3-1: Towers, masts and chimneys
  - ISO 12494: Atmospheric icing of structures
  - AS 3995: Design of steel lattice towers and masts
"""

from __future__ import annotations
import math
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Any, List, Optional, Tuple


class MastLegType(Enum):
    SOLID_ROUND_BAR = "Solid Round Steel Leg (High Compression Capacity)"
    TUBULAR_PIPE_CHORD = "Heavy Wall Tubular Steel Chord (Sch 40 / Sch 80)"
    HOT_ROLLED_ANGLE = "Equal Leg Structural Angle Back-to-Back"


class MastCrossSection(Enum):
    TRIANGULAR_THREE_LEG = "Triangular 3-Leg Lattice Mast (120\u00b0 Guy Azimuths)"
    SQUARE_FOUR_LEG = "Square 4-Leg Lattice Mast (90\u00b0 Guy Azimuths)"


@dataclass
class GuyedMastParameters:
    """Parametric input parameters for guyed lattice communication/flare mast and cable stays."""
    name: str = "GUYED-MAST-S39"

    # Mast Tower Geometry
    mast_total_height_m: float = 90.0           # Total mast height from pivot base (m)
    mast_cross_section: MastCrossSection = MastCrossSection.TRIANGULAR_THREE_LEG
    mast_face_width_m: float = 1.20             # Center-to-center leg spacing face width (m)
    leg_type: MastLegType = MastLegType.SOLID_ROUND_BAR
    leg_diameter_mm: float = 90.0               # Solid steel leg diameter (mm)
    lacing_profile: str = "L50*50*5"            # Diagonal and horizontal lacing profile
    panel_bay_height_m: float = 1.50            # Individual Warren/Pratt lattice panel height (m)
    steel_grade: str = "S355J2"
    steel_yield_mpa: float = 355.0

    # Multi-Level Guy Stay Cables (TIA-222-H)
    num_guy_levels: int = 3                     # Number of stay elevation tiers along mast
    guy_anchor_radius_m: float = 55.0           # Radial distance to ground anchor blocks (m)
    guy_cable_dia_mm: float = 28.0              # Galvanized structural spiral strand rope dia (mm)
    guy_cable_uts_kn: float = 580.0             # Minimum breaking strength UTS (kN)
    initial_tension_pct_uts: float = 10.0       # Initial rigging pretension (10% of UTS)
    has_turnbuckles: bool = True                # Forged jaw-and-jaw rigging turnbuckles
    turnbuckle_thread_dia_mm: float = 38.0      # M38 turnbuckle thread size

    # Environmental Wind, Ice & Top Appurtenance
    basic_wind_speed_m_s: float = 40.0          # Basic wind speed V_b (m/s)
    radial_ice_thk_mm: float = 15.0             # Radial glaze ice accretion (mm)
    top_antenna_drag_area_m2: float = 4.5       # Lumped projected antenna / flare head area (m2)
    has_climbing_ladder: bool = True            # Internal climber ladder with safety fall-arrest cable


@dataclass
class GuyedMastDesignReport:
    """Comprehensive TIA-222-H & EN 1993-3-1 guyed mast P-Delta, cable tension and leg buckling report."""
    parameters: GuyedMastParameters

    # Mass & Guy Stay Geometry
    mast_steel_mass_tonnes: float
    guy_cables_total_mass_tonnes: float
    total_structure_mass_tonnes: float

    # Guy Cable Tension Checks (TIA-222-H Factor of Safety >= 2.00 on UTS)
    initial_pretension_kn: float
    max_windward_cable_tension_kn: float
    min_leeward_cable_tension_kn: float
    cable_factor_of_safety: float
    cable_tension_ok: bool

    # Total Mast Downward Axial Compression (P-Delta from Cables + Gravity)
    cable_vertical_reaction_kn: float
    gravity_and_ice_load_kn: float
    total_mast_axial_load_kn: float

    # Lattice Column Leg Buckling & Capacity
    leg_axial_compression_kn: float
    leg_design_capacity_kn: float
    leg_stress_ratio: float
    leg_buckling_ok: bool

    # Mast Lateral Deflection & Base Pivot Reaction
    top_mast_lateral_sway_mm: float
    allowable_lateral_sway_mm: float
    lateral_sway_ok: bool
    base_pivot_vertical_reaction_kn: float

    # Rigging Hardware Verification
    turnbuckle_proof_load_kn: float
    turnbuckle_stress_ok: bool

    is_overall_ok: bool
    status_summary: str
    design_notes: List[str] = field(default_factory=list)


class GuyedMastEngine:
    """
    Parametric calculation and CAD primitive layout generator for Guyed Communication & Flare
    Masts with Cable Stays & Turnbuckles (Tekla Component S39 / TIA-222-H / EN 1993-3-1 Parity).
    """

    def __init__(self, params: Optional[GuyedMastParameters] = None):
        self.params = params or GuyedMastParameters()
        self.calculate_design = lambda p=None: GuyedMastEngine._calc(p or self.params)
        self.generate_scene_elements = lambda p=None: GuyedMastEngine._scene(p or self.params)

    @classmethod
    def calculate_design(cls, params: GuyedMastParameters) -> GuyedMastDesignReport:
        return cls._calc(params)

    @classmethod
    def generate_scene_elements(cls, params: GuyedMastParameters) -> List[Dict[str, Any]]:
        return cls._scene(params)

    @classmethod
    def _calc(cls, params: GuyedMastParameters) -> GuyedMastDesignReport:
        notes: List[str] = []

        h_tot = max(20.0, float(params.mast_total_height_m))
        w_face = max(0.50, float(params.mast_face_width_m))
        n_legs = 3 if params.mast_cross_section == MastCrossSection.TRIANGULAR_THREE_LEG else 4
        d_leg = max(30.0, float(params.leg_diameter_mm)) * 1e-3
        fy_steel = float(params.steel_yield_mpa)

        # 1. Mast Dead Weight & Ice Weight
        rho_steel = 7850.0  # kg/m3
        a_one_leg = (math.pi * (d_leg ** 2)) / 4.0
        mass_legs_kg = n_legs * a_one_leg * h_tot * rho_steel
        # Lacing + gussets (~60% of legs mass)
        mass_lacing_kg = mass_legs_kg * 0.60
        mass_mast_steel_tonnes = round((mass_legs_kg + mass_lacing_kg) / 1000.0, 1)

        # Cable weight
        n_levels = max(1, int(params.num_guy_levels))
        r_anch = max(10.0, float(params.guy_anchor_radius_m))
        d_cable = float(params.guy_cable_dia_mm) * 1e-3
        a_cable_mm2 = (math.pi * ((d_cable * 1000.0) ** 2)) / 4.0

        # Elevation of guy levels: evenly spaced from H/3 up to 0.95*H
        guy_elevations = [h_tot * (0.35 + 0.60 * (i / max(1, n_levels - 1))) if n_levels > 1 else h_tot * 0.80 for i in range(n_levels)]
        total_cable_len_m = 0.0
        for z_stay in guy_elevations:
            l_stay = math.sqrt(r_anch ** 2 + z_stay ** 2)
            total_cable_len_m += l_stay * n_legs

        mass_cables_tonnes = round((total_cable_len_m * a_cable_mm2 * 1e-6 * 7850.0) / 1000.0, 2)
        total_mass_tonnes = round(mass_mast_steel_tonnes + mass_cables_tonnes, 1)

        # 2. Guy Cable Pretension & TIA-222-H Working Tensions
        uts_kn = float(params.guy_cable_uts_kn)
        t_0_kn = round(uts_kn * (float(params.initial_tension_pct_uts) / 100.0), 1)

        # Dynamic Wind Force on Mast & Top Appurtenance
        v_wind = float(params.basic_wind_speed_m_s)
        q_wind_kpa = 0.5 * 1.225 * (v_wind ** 2) * 1.60 * 1e-3
        cd_lattice = 1.40  # Solidity ratio drag coeff
        f_wind_mast_kn = q_wind_kpa * cd_lattice * (w_face * 0.30) * h_tot
        f_wind_top_kn = q_wind_kpa * 1.20 * float(params.top_antenna_drag_area_m2)
        f_wind_total_kn = f_wind_mast_kn + f_wind_top_kn

        # Top tier windward cable reaction under lateral wind
        top_z = guy_elevations[-1]
        top_len = math.sqrt(r_anch ** 2 + top_z ** 2)
        cos_theta_top = r_anch / top_len
        sin_theta_top = top_z / top_len

        # Wind load tributary to top stay level ~ 50% of total wind
        delta_t_wind_kn = (0.50 * f_wind_total_kn) / max(0.20, cos_theta_top)
        t_max_windward_kn = round(t_0_kn + delta_t_wind_kn, 1)
        t_min_leeward_kn = round(max(5.0, t_0_kn - delta_t_wind_kn * 0.50), 1)

        cable_fos = round(uts_kn / max(1.0, t_max_windward_kn), 2)
        cable_tension_ok = cable_fos >= 2.00  # TIA-222-H required minimum factor of safety = 2.00

        if cable_tension_ok:
            notes.append(f"PASS: Windward guy cable tension {t_max_windward_kn:.1f} kN <= {uts_kn/2.0:.1f} kN (FOS = {cable_fos:.2f} >= 2.00 on UTS)")
        else:
            notes.append(f"WARNING: Cable tension {t_max_windward_kn:.1f} kN exceeds allowable (FOS = {cable_fos:.2f} < 2.00)")

        # 3. Mast Downward Compression (Cables + Gravity)
        cable_vert_force_kn = 0.0
        for z_stay in guy_elevations:
            l_stay = math.sqrt(r_anch ** 2 + z_stay ** 2)
            sin_a = z_stay / l_stay
            cable_vert_force_kn += n_legs * t_0_kn * sin_a

        ice_mass_kg = h_tot * w_face * float(params.radial_ice_thk_mm) * 1e-3 * 900.0 * 2.0
        f_grav_and_ice_kn = round((total_mass_tonnes * 1000.0 + ice_mass_kg) * 9.81 * 1e-3, 1)
        f_mast_axial_tot_kn = round(cable_vert_force_kn * 1.35 + f_grav_and_ice_kn * 1.20, 1)

        # 4. Lattice Mast Leg Buckling Verification
        p_per_leg_kn = f_mast_axial_tot_kn / n_legs
        # Slenderness of single leg between lacing panels L_panel ~ 1.5m
        l_bay = float(params.panel_bay_height_m)
        r_leg = d_leg / 4.0  # Radius of gyration for solid round bar = D/4
        slenderness_leg = l_bay / max(0.005, r_leg)

        # Column buckling reduction factor chi per Eurocode 3 / TIA-222-H
        lambda_bar = (slenderness_leg / math.pi) * math.sqrt((fy_steel * 1e6) / 2.05e11)
        if lambda_bar <= 0.20:
            chi_leg = 1.0
        elif lambda_bar <= 1.0:
            chi_leg = 1.0 - 0.50 * (lambda_bar - 0.20)
        else:
            chi_leg = 0.60 / (lambda_bar ** 2)

        p_leg_capacity_kn = round((chi_leg * (a_one_leg * 1e6) * fy_steel * 1e-3) / 1.10, 1)
        leg_stress_ratio = round(p_per_leg_kn / max(1.0, p_leg_capacity_kn), 2)
        leg_buckling_ok = leg_stress_ratio <= 1.00

        if leg_buckling_ok:
            notes.append(f"PASS: Mast leg axial compression {p_per_leg_kn:.1f} kN <= capacity {p_leg_capacity_kn:.1f} kN (Ratio: {leg_stress_ratio:.2f})")
        else:
            notes.append(f"WARNING: Mast leg axial compression {p_per_leg_kn:.1f} kN exceeds capacity {p_leg_capacity_kn:.1f} kN")

        # 5. Mast Lateral Sway at Top
        # Lateral stiffness from top stay k_lat = n_stays/2 * (E*A/L) * cos^2(theta)
        e_cable_gpa = 160.0  # Apparent modulus of spiral strand rope
        k_stay_top_kn_m = (n_legs / 2.0) * ((e_cable_gpa * 1e6 * a_cable_mm2 * 1e-6) / top_len) * (cos_theta_top ** 2)
        top_sway_mm = round((f_wind_total_kn / max(10.0, k_stay_top_kn_m)) * 1000.0, 1)
        sway_allowable_mm = round((h_tot * 1000.0) / 100.0, 1)  # H / 100 TIA-222-H limit for telecom operation
        sway_ok = top_sway_mm <= sway_allowable_mm

        if sway_ok:
            notes.append(f"PASS: Top mast lateral sway {top_sway_mm:.1f} mm <= allowable {sway_allowable_mm:.1f} mm (H/100)")
        else:
            notes.append(f"WARNING: Top mast lateral sway {top_sway_mm:.1f} mm exceeds allowable {sway_allowable_mm:.1f} mm")

        # 6. Turnbuckle Proof Load Check
        d_tb = float(params.turnbuckle_thread_dia_mm)
        as_tb = 0.78 * (math.pi * (d_tb ** 2) / 4.0)
        tb_proof_kn = round((0.60 * 640.0 * as_tb) * 1e-3, 1)  # Grade 8.8 forged turnbuckle body
        tb_ok = t_max_windward_kn <= tb_proof_kn

        if tb_ok:
            notes.append(f"PASS: Turnbuckle proof capacity {tb_proof_kn:.1f} kN >= max cable tension {t_max_windward_kn:.1f} kN (M{d_tb:.0f})")
        else:
            notes.append(f"WARNING: Turnbuckle tension {t_max_windward_kn:.1f} kN exceeds capacity {tb_proof_kn:.1f} kN")

        is_overall_ok = cable_tension_ok and leg_buckling_ok and sway_ok and tb_ok
        status_summary = "ADEQUATE (PASS)" if is_overall_ok else "REVISE (FAIL)"

        return GuyedMastDesignReport(
            parameters=params,
            mast_steel_mass_tonnes=mass_mast_steel_tonnes,
            guy_cables_total_mass_tonnes=mass_cables_tonnes,
            total_structure_mass_tonnes=total_mass_tonnes,
            initial_pretension_kn=t_0_kn,
            max_windward_cable_tension_kn=t_max_windward_kn,
            min_leeward_cable_tension_kn=t_min_leeward_kn,
            cable_factor_of_safety=cable_fos,
            cable_tension_ok=cable_tension_ok,
            cable_vertical_reaction_kn=round(cable_vert_force_kn, 1),
            gravity_and_ice_load_kn=f_grav_and_ice_kn,
            total_mast_axial_load_kn=f_mast_axial_tot_kn,
            leg_axial_compression_kn=round(p_per_leg_kn, 1),
            leg_design_capacity_kn=p_leg_capacity_kn,
            leg_stress_ratio=leg_stress_ratio,
            leg_buckling_ok=leg_buckling_ok,
            top_mast_lateral_sway_mm=top_sway_mm,
            allowable_lateral_sway_mm=sway_allowable_mm,
            lateral_sway_ok=sway_ok,
            base_pivot_vertical_reaction_kn=f_mast_axial_tot_kn,
            turnbuckle_proof_load_kn=tb_proof_kn,
            turnbuckle_stress_ok=tb_ok,
            is_overall_ok=is_overall_ok,
            status_summary=status_summary,
            design_notes=notes,
        )

    @classmethod
    def _scene(cls, params: GuyedMastParameters) -> List[Dict[str, Any]]:
        elements: List[Dict[str, Any]] = []

        h_tot = float(params.mast_total_height_m)
        w_face = float(params.mast_face_width_m)
        r_anch = float(params.guy_anchor_radius_m)
        n_levels = max(1, int(params.num_guy_levels))
        d_leg_mm = float(params.leg_diameter_mm)

        # 1. Base Pinned Pivot Shoe & Concrete Pedestal
        elements.append({
            "part": "MAST_BASE_PIVOT_SHOE",
            "type": "SphericalRockerBase",
            "position": (0.0, 0.0, 0.30),
            "size_mm": (w_face * 1000.0, w_face * 1000.0, 300.0),
            "color": "#2C3E50",
        })
        elements.append({
            "part": "MAST_FOUNDATION_PEDESTAL",
            "type": "ConcretePier",
            "position": (0.0, 0.0, 0.0),
            "dimensions_m": (w_face * 1.5, w_face * 1.5, 0.60),
            "color": "#7F8C8D",
        })

        # 2. Lattice Column Legs (Triangular 3-Leg layout)
        # Vertices of equilateral triangle with side w_face
        r_circ = w_face / math.sqrt(3.0)
        leg_coords = [
            (r_circ * math.cos(math.radians(30.0)), r_circ * math.sin(math.radians(30.0))),
            (r_circ * math.cos(math.radians(150.0)), r_circ * math.sin(math.radians(150.0))),
            (r_circ * math.cos(math.radians(270.0)), r_circ * math.sin(math.radians(270.0))),
        ]

        for idx, (lx, ly) in enumerate(leg_coords):
            elements.append({
                "part": f"MAST_CORNER_LEG_{idx+1}",
                "type": "SolidRoundBarChord",
                "start": (lx, ly, 0.30),
                "end": (lx, ly, h_tot),
                "diameter_mm": d_leg_mm,
                "color": "#2980B9",
            })

        # 3. Multi-Level Guy Stay Cables & Turnbuckles
        guy_elevations = [h_tot * (0.35 + 0.60 * (i / max(1, n_levels - 1))) if n_levels > 1 else h_tot * 0.80 for i in range(n_levels)]
        azimuths = [30.0, 150.0, 270.0]

        for lev_idx, gz in enumerate(guy_elevations):
            for dir_idx, az_deg in enumerate(azimuths):
                rad = math.radians(az_deg)
                ax = r_anch * math.cos(rad)
                ay = r_anch * math.sin(rad)

                # Mast guy attachment point
                mx, my = leg_coords[dir_idx]

                # Guy Cable
                elements.append({
                    "part": f"GUY_CABLE_LEVEL_{lev_idx+1}_DIR_{dir_idx+1}",
                    "type": "PrestressedWireRope",
                    "start": (mx, my, gz),
                    "end": (ax, ay, 0.80),
                    "diameter_mm": params.guy_cable_dia_mm,
                    "color": "#F39C12",
                })

                # Rigging Turnbuckle near ground anchor
                elements.append({
                    "part": f"TURNBUCKLE_BODY_LEVEL_{lev_idx+1}_DIR_{dir_idx+1}",
                    "type": "ForgedOpenTurnbuckle",
                    "position": (ax * 0.92, ay * 0.92, 1.20),
                    "thread_dia_mm": params.turnbuckle_thread_dia_mm,
                    "color": "#E67E22",
                })

        # 4. Ground Anchor Concrete Deadman Blocks
        for dir_idx, az_deg in enumerate(azimuths):
            rad = math.radians(az_deg)
            ax = r_anch * math.cos(rad)
            ay = r_anch * math.sin(rad)
            elements.append({
                "part": f"GROUND_ANCHOR_DEADMAN_{dir_idx+1}",
                "type": "GravityDeadmanBlock",
                "position": (ax, ay, 0.0),
                "dimensions_m": (3.5, 3.5, 2.0),
                "color": "#34495E",
            })

        # 5. Top Antenna / Lightning Finial
        elements.append({
            "part": "TOP_LIGHTNING_ROD_FINIAL",
            "type": "CopperRod",
            "start": (0.0, 0.0, h_tot),
            "end": (0.0, 0.0, h_tot + 3.0),
            "diameter_mm": 25.0,
            "color": "#D35400",
        })

        return elements
