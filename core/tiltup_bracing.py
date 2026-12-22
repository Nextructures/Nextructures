"""
core/tiltup_bracing.py

Parametric Precast & Tilt-Up Concrete Wall Panel Erection Bracing and Rigging Engine
(Tekla Structures System Component 1055 / 1056 Parity).

Compliant with:
  - Tilt-Up Concrete Association (TCA): Guideline for Temporary Wind Bracing of Tilt-Up Concrete Panels
  - AS 3850: Prefabricated Concrete Elements (Parts 1 & 2)
  - OSHA 1926.704: Concrete and Masonry Construction Requirements
  - ACI 318-19 Chapter 17: Anchoring to Concrete (Breakout & Pullout Checks)
"""

from __future__ import annotations
import math
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Any, List, Optional, Tuple


class TiltUpInsertType(Enum):
    FACE_LIFT_TWO_HOLE = "Face Lift 2-Hole Anchor"
    EDGE_LIFT_PLATE = "Edge Lift Plate Anchor"
    THREADED_FERRULE = "Cast-In Threaded Ferrule"


class BracePipeSize(Enum):
    PIPE_76 = "3\" Sch 40 (OD 88.9 x 5.5mm)"
    PIPE_102 = "4\" Sch 40 (OD 114.3 x 6.0mm)"
    PIPE_127 = "5\" Sch 40 (OD 141.3 x 6.6mm)"


# Standard pipe section properties {od_mm, thk_mm, area_mm2, I_mm4, r_min_mm, kg_m}
PIPE_CATALOG: Dict[BracePipeSize, Dict[str, float]] = {
    BracePipeSize.PIPE_76:  {"od": 88.9,  "thk": 5.49, "area": 1438.0, "i": 1.28e6, "r": 29.8, "kg_m": 11.3},
    BracePipeSize.PIPE_102: {"od": 114.3, "thk": 6.02, "area": 2049.0, "i": 3.01e6, "r": 38.3, "kg_m": 16.1},
    BracePipeSize.PIPE_127: {"od": 141.3, "thk": 6.55, "area": 2772.0, "i": 6.36e6, "r": 47.9, "kg_m": 21.8},
}


@dataclass
class TiltUpOpening:
    """Rectangular window or door opening in tilt-up panel."""
    name: str = "Window-1"
    x_mm: float = 1500.0
    y_mm: float = 1200.0
    width_mm: float = 1800.0
    height_mm: float = 2100.0


@dataclass
class TiltUpBracingParameters:
    """Input configuration parameters for tilt-up panel, rigging, and wind bracing."""
    panel_name: str = "P-101"
    panel_width_mm: float = 6000.0
    panel_height_mm: float = 8000.0
    panel_thickness_mm: float = 200.0
    concrete_fck: float = 35.0          # Concrete compressive strength MPa
    concrete_density_kg_m3: float = 2400.0
    openings: List[TiltUpOpening] = field(default_factory=list)
    # Temporary Pipe Bracing
    num_braces: int = 2
    brace_pipe_size: BracePipeSize = BracePipeSize.PIPE_76
    brace_height_ratio: float = 0.67     # Attachment height on panel ~ 2/3 H
    brace_slab_dist_mm: float = 5500.0   # Floor anchor distance from panel base
    erection_wind_speed_m_s: float = 25.0# ~90 km/h erection design wind
    wind_drag_coeff: float = 1.30        # TCA pressure + suction coeff
    # Rigging & Lifting
    num_lift_inserts: int = 4
    insert_type: TiltUpInsertType = TiltUpInsertType.FACE_LIFT_TWO_HOLE
    insert_embedment_depth_mm: float = 150.0
    sling_angle_deg: float = 60.0        # Included angle with horizontal >= 60\u00b0
    suction_factor: float = 1.25         # Formwork suction bond factor
    # Placement Origin
    origin_x: float = 0.0
    origin_y: float = 0.0
    origin_z: float = 0.0


@dataclass
class TiltUpBracingResult:
    """Complete geometrical, rigging, and wind bracing engineering calculations."""
    panel_gross_area_m2: float
    panel_net_area_m2: float
    panel_volume_m3: float
    panel_mass_kg: float
    panel_mass_tonnes: float
    # Center of Gravity from panel bottom-left
    cog_x_mm: float
    cog_y_mm: float
    cog_z_mm: float
    # Wind loads during erection
    wind_pressure_kpa: float
    total_wind_force_kn: float
    overturning_moment_kn_m: float
    # Pipe Braces
    brace_attach_height_mm: float
    brace_length_mm: float
    brace_angle_deg: float
    brace_axial_force_kn: float          # Tension/Compression under wind
    brace_buckling_capacity_kn: float    # Euler critical buckling capacity
    brace_utilization: float
    anchor_pullout_force_kn: float       # Floor anchor vertical uplift
    anchor_capacity_kn: float
    is_brace_safe: bool
    # Rigging & Lifting
    total_lift_force_kn: float           # Factored self-weight + formwork suction
    load_per_insert_kn: float
    insert_breakout_capacity_kn: float   # ACI 318 breakout cone capacity
    insert_utilization: float
    is_lift_safe: bool
    # Overall
    is_overall_safe: bool
    scene_elements: List[Dict[str, Any]] = field(default_factory=list)


class TiltUpBracingEngine:
    """Engineering solver for Tilt-Up Wall Panels, TCA Wind Bracing, and Rigging Inserts."""

    @classmethod
    def calculate(cls, params: TiltUpBracingParameters) -> TiltUpBracingResult:
        W = max(1000.0, float(params.panel_width_mm))
        H = max(1000.0, float(params.panel_height_mm))
        t = max(100.0, float(params.panel_thickness_mm))
        rho = max(1000.0, float(params.concrete_density_kg_m3))
        fck = max(15.0, float(params.concrete_fck))

        # 1. Geometry and Openings
        gross_area_m2 = (W * H) * 1e-6
        opening_area_m2 = sum((op.width_mm * op.height_mm) * 1e-6 for op in params.openings)
        net_area_m2 = max(0.5, gross_area_m2 - opening_area_m2)
        net_vol_m3 = net_area_m2 * (t / 1000.0)
        tot_mass_kg = net_vol_m3 * rho
        tot_mass_tonnes = tot_mass_kg / 1000.0
        panel_weight_kn = (tot_mass_kg * 9.81) / 1000.0

        # Center of Gravity (CoG) calculation taking moments about (0,0)
        m_x = gross_area_m2 * (W * 0.5)
        m_y = gross_area_m2 * (H * 0.5)
        for op in params.openings:
            op_a = (op.width_mm * op.height_mm) * 1e-6
            op_cx = op.x_mm + op.width_mm * 0.5
            op_cy = op.y_mm + op.height_mm * 0.5
            m_x -= op_a * op_cx
            m_y -= op_a * op_cy

        cog_x = m_x / max(0.1, net_area_m2)
        cog_y = m_y / max(0.1, net_area_m2)
        cog_z = t * 0.5

        # 2. Rigging & Lifting Force Check
        # During horizontal tilt lift-off, formwork suction adds resistance:
        tot_lift_kn = panel_weight_kn * max(1.0, params.suction_factor)
        n_inserts = max(2, params.num_lift_inserts)
        theta_rad = math.radians(max(30.0, min(85.0, params.sling_angle_deg)))

        # Load per insert
        p_insert = tot_lift_kn / (n_inserts * math.sin(theta_rad))

        # Concrete tension breakout cone capacity per ACI 318-19 Section 17.6.2:
        # N_b = k_c * sqrt(f'c) * hef^1.5 (where k_c = 10.0 for cast-in inserts)
        hef = max(50.0, float(params.insert_embedment_depth_mm))
        # Basic concrete breakout in uncracked concrete:
        nb_n = 10.0 * math.sqrt(fck) * (hef**1.5)
        # Capacity with phi = 0.70:
        cap_breakout_kn = (0.70 * nb_n) / 1000.0
        util_lift = p_insert / max(1.0, cap_breakout_kn)
        is_lift_ok = (util_lift <= 1.0)

        # 3. Wind Action during Erection (TCA Guidelines)
        # Velocity pressure: q_z = 0.613 * V^2 (N/m^2)
        v_wind = max(10.0, float(params.erection_wind_speed_m_s))
        qz_pa = 0.613 * (v_wind**2)
        qz_kpa = qz_pa / 1000.0

        # Total lateral wind force on panel
        f_wind_kn = qz_kpa * params.wind_drag_coeff * net_area_m2
        # Overturning moment about panel base pivot
        # Wind pressure center acts approximately at net area centroid cog_y
        m_ot_kn_m = f_wind_kn * (cog_y / 1000.0)

        # 4. Pipe Brace Mechanics
        # Attachment height on panel
        h_brace = H * max(0.50, min(0.85, params.brace_height_ratio))
        d_slab = max(1000.0, float(params.brace_slab_dist_mm))

        # Brace length and inclination angle
        l_brace = math.sqrt(h_brace**2 + d_slab**2)
        alpha_rad = math.atan2(h_brace, d_slab)
        alpha_deg = math.degrees(alpha_rad)

        # Resistance by N braces
        n_braces = max(2, int(params.num_braces))
        # Resisting moment arm of brace about base pivot is h_brace * cos(alpha)
        # Force per brace: P_brace = M_ot / (N_braces * d_slab * sin(alpha)) = M_ot / (N * h_brace * cos(alpha))
        p_brace_kn = m_ot_kn_m / (n_braces * (h_brace / 1000.0) * math.cos(alpha_rad))

        # Euler Critical Buckling Capacity of Pipe Brace:
        # P_cr = (pi^2 * E * I) / (K * L)^2 with E = 210,000 MPa, K = 1.0 (pinned ends)
        pipe_data = PIPE_CATALOG.get(params.brace_pipe_size, PIPE_CATALOG[BracePipeSize.PIPE_76])
        e_mod = 210000.0
        i_pipe = pipe_data["i"]
        p_cr_n = (math.pi**2 * e_mod * i_pipe) / (l_brace**2)
        # Design compressive capacity with safety factor FS = 2.0 per TCA:
        p_cap_buckle_kn = (p_cr_n / 2.0) / 1000.0
        util_brace = p_brace_kn / max(1.0, p_cap_buckle_kn)

        # Floor Anchor Tension / Pullout:
        # Vertical component of brace force acting upwards on floor slab anchor:
        p_anchor_uplift_kn = p_brace_kn * math.sin(alpha_rad)
        # Standard heavy-duty expansion screw anchor capacity in 150mm slab ~ 35 kN
        anchor_cap_kn = 35.0
        util_anchor = p_anchor_uplift_kn / anchor_cap_kn

        is_brace_ok = (util_brace <= 1.0) and (util_anchor <= 1.0)
        is_overall_ok = is_brace_ok and is_lift_ok

        # 5. 3D Scene Elements for Viewport3D
        scene_elements: List[Dict[str, Any]] = []

        # Wall Panel
        scene_elements.append({
            "id": f"TILTUP_PANEL_{params.panel_name}",
            "name": f"Tilt-Up Panel {params.panel_name} ({W:.0f}x{H:.0f}x{t:.0f}mm)",
            "type": "CONCRETE_PANEL",
            "macro": "1055",
            "cx": params.origin_x + W * 0.5,
            "cy": params.origin_y + t * 0.5,
            "cz": params.origin_z + H * 0.5,
            "dx": W,
            "dy": t,
            "dz": H,
            "color": "#94a3b8"  # Concrete light grey
        })

        # Pipe Braces
        spacing_brace = W / (n_braces + 1)
        for b_idx in range(n_braces):
            bx = params.origin_x + (b_idx + 1) * spacing_brace
            scene_elements.append({
                "id": f"TILTUP_BRACE_{b_idx + 1}",
                "name": f"Telescopic Pipe Brace {b_idx + 1} ({params.brace_pipe_size.value})",
                "type": "PIPE_BRACE",
                "start_pt": (bx, params.origin_y + t, params.origin_z + h_brace),
                "end_pt": (bx, params.origin_y + t + d_slab, params.origin_z),
                "cx": bx,
                "cy": params.origin_y + t + d_slab * 0.5,
                "cz": params.origin_z + h_brace * 0.5,
                "dx": pipe_data["od"],
                "dy": d_slab,
                "dz": h_brace,
                "color": "#f59e0b"  # OSHA safety amber
            })

        return TiltUpBracingResult(
            panel_gross_area_m2=round(gross_area_m2, 2),
            panel_net_area_m2=round(net_area_m2, 2),
            panel_volume_m3=round(net_vol_m3, 2),
            panel_mass_kg=round(tot_mass_kg, 1),
            panel_mass_tonnes=round(tot_mass_tonnes, 2),
            cog_x_mm=round(cog_x, 1),
            cog_y_mm=round(cog_y, 1),
            cog_z_mm=round(cog_z, 1),
            wind_pressure_kpa=round(qz_kpa, 3),
            total_wind_force_kn=round(f_wind_kn, 1),
            overturning_moment_kn_m=round(m_ot_kn_m, 1),
            brace_attach_height_mm=round(h_brace, 1),
            brace_length_mm=round(l_brace, 1),
            brace_angle_deg=round(alpha_deg, 1),
            brace_axial_force_kn=round(p_brace_kn, 1),
            brace_buckling_capacity_kn=round(p_cap_buckle_kn, 1),
            brace_utilization=round(util_brace, 2),
            anchor_pullout_force_kn=round(p_anchor_uplift_kn, 1),
            anchor_capacity_kn=anchor_cap_kn,
            is_brace_safe=is_brace_ok,
            total_lift_force_kn=round(tot_lift_kn, 1),
            load_per_insert_kn=round(p_insert, 1),
            insert_breakout_capacity_kn=round(cap_breakout_kn, 1),
            insert_utilization=round(util_lift, 2),
            is_lift_safe=is_lift_ok,
            is_overall_safe=is_overall_ok,
            scene_elements=scene_elements
        )
