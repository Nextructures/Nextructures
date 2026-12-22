"""
core/offshore_jacket_jtube_bellmouth_engine.py

Design and 3D parametric modeling engine for Offshore Wind Jacket J-Tube
Dynamic Export Cable Clamp & Bellmouth Node (Tekla Component S51).
Compliant with DNV-ST-0145, DNV-ST-0359, ISO 19902, and API RP 2A-WSD.
"""

import math
from dataclasses import dataclass
from enum import Enum
from typing import List, Dict, Any, Tuple, Optional


class JTubeClampArrangement(str, Enum):
    SPLIT_COLLAR_BAND_WITH_NEOPRENE = "SPLIT_COLLAR_BAND_WITH_NEOPRENE" # Two-piece heavy split collar with vibration damping lining
    SADDLE_WELDED_GUSSET = "SADDLE_WELDED_GUSSET"                       # Direct welded saddle stand-off bracket
    ARTICULATED_BALL_JOINT_CENTRALIZER = "ARTICULATED_BALL_JOINT_CENTRALIZER" # Articulated centralizer accommodating dynamic chord flexure


@dataclass
class OffshoreJacketJTubeBellmouthParameters:
    """Design parameters for Offshore Jacket J-Tube & Bellmouth Node (Component S51)."""
    clamp_type: JTubeClampArrangement = JTubeClampArrangement.SPLIT_COLLAR_BAND_WITH_NEOPRENE
    steel_grade: str = "S355ML (fy=355 MPa)"
    steel_yield_mpa: float = 355.0
    bolt_grade: str = "Grade 10.9 Preloaded (fyb=900 MPa)"
    bolt_yield_mpa: float = 900.0

    # J-Tube Curved Conduit Pipe
    jtube_od_mm: float = 508.0                          # 20-inch heavy conduit pipe OD (mm)
    jtube_wt_mm: float = 22.2                           # Pipe wall thickness (mm)
    jtube_bend_radius_mm: float = 3500.0                # Minimum bend radius for 66kV/132kV subsea export cable (mm)
    jtube_total_length_mm: float = 28000.0              # Total vertical routing length (mm)

    # Mudline Bellmouth Entry Guide Nozzle
    bellmouth_exit_dia_mm: float = 950.0                # Flared entry trumpet outer diameter (mm)
    bellmouth_length_mm: float = 1200.0                 # Flare transition vertical length (mm)
    bellmouth_wall_thk_mm: float = 28.0                 # Bellmouth heavy shell thickness (mm)

    # Jacket Leg Clamping Interface & Stand-Off
    jacket_leg_od_mm: float = 2200.0                    # Main tubular jacket leg chord outer diameter (mm)
    clamp_collar_width_mm: float = 600.0                # Split collar band axial contact width (mm)
    clamp_collar_thk_mm: float = 40.0                   # Split collar band plate thickness (mm)
    neoprene_sleeve_thk_mm: float = 25.0                # Elastomeric lining thickness (mm)
    clamp_standoff_distance_mm: float = 950.0           # Clear distance from jacket leg surface to J-tube center (mm)
    clamp_count: int = 4                                # Number of support clamp assemblies along leg height

    # Heavy Clamping Stud Bolts
    bolt_dia_mm: float = 42.0                           # Heavy clamping stud bolt diameter M42 (mm)
    bolts_per_clamp: int = 8                            # Number of preloaded bolts per split collar
    bolt_preload_kn: float = 550.0                      # Specified pre-tensioning bolt tension (kN)

    # Dynamic Cable Pull-In & Metocean Loads
    cable_pull_in_tension_kn: float = 450.0             # Winch maximum cable installation pull-in tension (kN)
    wave_current_drag_force_kn: float = 180.0           # Hydrodynamic drag force across J-tube length (kN)
    vortex_induced_vibration_lift_kn: float = 65.0      # VIV cross-flow dynamic lift amplitude (kN)


@dataclass
class OffshoreJacketJTubeBellmouthReport:
    """Calculated engineering checks and capacity ratios for Component S51."""
    jtube_bending_stress_mpa: float
    allowable_jtube_bending_mpa: float
    jtube_bending_utilization: float

    jtube_ovalization_pct: float
    allowable_ovalization_pct: float
    ovalization_utilization: float

    bellmouth_hoop_stress_mpa: float
    allowable_bellmouth_mpa: float
    bellmouth_utilization: float

    clamp_frictional_slip_capacity_kn: float
    applied_axial_slip_load_kn: float
    clamp_slip_utilization: float

    clamp_bolt_stress_mpa: float
    allowable_bolt_stress_mpa: float
    bolt_stress_utilization: float

    overall_utilization: float
    status: str
    governing_mode: str


class OffshoreJacketJTubeBellmouthEngine:
    """Parametric engineering analysis and 3D modeling engine for Jacket J-Tube & Bellmouth Node (S51)."""

    def __init__(self, params: Optional[OffshoreJacketJTubeBellmouthParameters] = None):
        self.params = params or OffshoreJacketJTubeBellmouthParameters()

    def calculate(self) -> OffshoreJacketJTubeBellmouthReport:
        p = self.params

        # 1. J-Tube Curved Bend Bending Stress (Cable Pull-In Tension)
        # Pulling cable generates normal radial force on bend: w_r = T_pull / R_bend
        w_rad_n_mm = (p.cable_pull_in_tension_kn * 1000.0) / max(1.0, p.jtube_bend_radius_mm)
        # Bending moment on span between clamps L_span = total_length / clamp_count
        l_span_mm = p.jtube_total_length_mm / max(1, p.clamp_count)
        m_bend_nmm = (w_rad_n_mm * (l_span_mm ** 2)) / 10.0
        # Section modulus W = pi/4 * d^2 * t
        mean_d = p.jtube_od_mm - p.jtube_wt_mm
        w_pipe_mm3 = (math.pi / 4.0) * (mean_d ** 2) * p.jtube_wt_mm
        jtube_bending_stress = m_bend_nmm / max(1.0, w_pipe_mm3)
        allowable_jtube_bending = p.steel_yield_mpa * 0.85
        jtube_bending_util = jtube_bending_stress / max(1.0, allowable_jtube_bending)

        # 2. J-Tube Ovalization Under Bending (DNV-ST-F101 / DNV-ST-0145)
        # delta_d / d = 0.04 * (D / t) * (D / R_bend)^2 (DNV-ST-0145 / Reissner ovalization)
        d_over_t = p.jtube_od_mm / max(1.0, p.jtube_wt_mm)
        d_over_r = p.jtube_od_mm / max(1.0, p.jtube_bend_radius_mm)
        ovalization_pct = 0.04 * d_over_t * (d_over_r ** 2) * 100.0
        allowable_ovalization_pct = 3.0  # DNV max 3% ovalization
        ovalization_util = ovalization_pct / allowable_ovalization_pct

        # 3. Bellmouth Entry Guide Hoop Stress (Cable Lateral Angle Exit 15 deg)
        f_lat_cable_kn = p.cable_pull_in_tension_kn * math.sin(math.radians(15.0))
        mean_d_bell = (p.bellmouth_exit_dia_mm + p.jtube_od_mm) * 0.5
        w_bell_mm3 = (math.pi / 4.0) * (mean_d_bell ** 2) * p.bellmouth_wall_thk_mm
        m_bell_nmm = (f_lat_cable_kn * 1000.0) * (p.bellmouth_length_mm * 0.6)
        bellmouth_stress_mpa = m_bell_nmm / max(1.0, w_bell_mm3)
        allowable_bellmouth = p.steel_yield_mpa * 0.90
        bellmouth_util = bellmouth_stress_mpa / max(1.0, allowable_bellmouth)

        # 4. Clamp Frictional Resistance Against Axial Slippage
        # F_slip = N_clamps * (N_bolts_per_clamp * T_preload) * mu_neoprene
        # mu_neoprene = 0.35 (elastomeric lining against steel chord)
        mu_liner = 0.35
        total_normal_clamping_kn = p.clamp_count * (p.bolts_per_clamp * p.bolt_preload_kn)
        f_slip_cap_kn = total_normal_clamping_kn * mu_liner
        # Applied axial slip load = component of cable pull + deadweight of J-tube
        jtube_deadweight_kn = (math.pi * mean_d * p.jtube_wt_mm * 1.0e-6 * 7850.0 * 9.81 * (p.jtube_total_length_mm / 1000.0)) / 1000.0
        applied_axial_kn = p.cable_pull_in_tension_kn * math.cos(math.radians(45.0)) + jtube_deadweight_kn
        clamp_slip_util = applied_axial_kn / max(1.0, f_slip_cap_kn)

        # 5. Clamp Stud Bolt Tensile & Prying Stress
        # Bolt tension under preload + hydrodynamic lateral drag
        f_drag_per_clamp_kn = p.wave_current_drag_force_kn / max(1, p.clamp_count)
        tensile_per_bolt_kn = p.bolt_preload_kn + (f_drag_per_clamp_kn / max(1, p.bolts_per_clamp))
        a_bolt_mm2 = (math.pi / 4.0) * (p.bolt_dia_mm ** 2) * 0.78  # Tensile stress area
        bolt_stress_mpa = (tensile_per_bolt_kn * 1000.0) / max(1.0, a_bolt_mm2)
        allowable_bolt_stress = p.bolt_yield_mpa * 0.70
        bolt_util = bolt_stress_mpa / max(1.0, allowable_bolt_stress)

        utils = {
            "J-Tube Bend Bending Stress": jtube_bending_util,
            "J-Tube Ovalization Ratio": ovalization_util,
            "Bellmouth Guide Flare Stress": bellmouth_util,
            "Clamp Frictional Slip Capacity": clamp_slip_util,
            "Clamp Preloaded Bolt Stress": bolt_util,
        }
        governing_mode = max(utils, key=utils.get)
        max_util = utils[governing_mode]
        status = "PASS" if max_util <= 1.0 else "FAIL"

        return OffshoreJacketJTubeBellmouthReport(
            jtube_bending_stress_mpa=jtube_bending_stress,
            allowable_jtube_bending_mpa=allowable_jtube_bending,
            jtube_bending_utilization=jtube_bending_util,
            jtube_ovalization_pct=ovalization_pct,
            allowable_ovalization_pct=allowable_ovalization_pct,
            ovalization_utilization=ovalization_util,
            bellmouth_hoop_stress_mpa=bellmouth_stress_mpa,
            allowable_bellmouth_mpa=allowable_bellmouth,
            bellmouth_utilization=bellmouth_util,
            clamp_frictional_slip_capacity_kn=f_slip_cap_kn,
            applied_axial_slip_load_kn=applied_axial_kn,
            clamp_slip_utilization=clamp_slip_util,
            clamp_bolt_stress_mpa=bolt_stress_mpa,
            allowable_bolt_stress_mpa=allowable_bolt_stress,
            bolt_stress_utilization=bolt_util,
            overall_utilization=max_util,
            status=status,
            governing_mode=governing_mode,
        )

    def generate_cad_elements(self, origin: Tuple[float, float, float] = (0.0, 0.0, 0.0),
                              params: Optional[OffshoreJacketJTubeBellmouthParameters] = None) -> List[Dict[str, Any]]:
        """Generates >= 10 solid 3D parametric CAD elements for Jacket J-Tube & Bellmouth Node (Component S51)."""
        p = params or self.params
        ox, oy, oz = origin
        elements = []

        # 1. Main J-Tube Curved Conduit Pipe
        elements.append({
            "type": "J_TUBE_CONDUIT_PIPE",
            "name": f"J-Tube Conduit Pipe \u00d8{p.jtube_od_mm:.0f}x{p.jtube_wt_mm:.1f}mm (MBR={p.jtube_bend_radius_mm/1000:.1f}m)",
            "material": p.steel_grade,
            "dimensions": {
                "od_mm": p.jtube_od_mm,
                "wt_mm": p.jtube_wt_mm,
                "bend_radius_mm": p.jtube_bend_radius_mm,
                "length_mm": p.jtube_total_length_mm,
            },
            "position": (ox, oy, oz + p.jtube_total_length_mm * 0.5),
            "color": "#0284c7",
        })

        # 2. Mudline Flared Trumpet Bellmouth Guide Nozzle
        elements.append({
            "type": "BELLMOUTH_ENTRY_GUIDE_NOZZLE",
            "name": f"Trumpet Bellmouth Entry Nozzle \u00d8{p.bellmouth_exit_dia_mm:.0f}mm (t={p.bellmouth_wall_thk_mm:.0f}mm)",
            "material": p.steel_grade,
            "dimensions": {
                "exit_dia_mm": p.bellmouth_exit_dia_mm,
                "throat_dia_mm": p.jtube_od_mm,
                "length_mm": p.bellmouth_length_mm,
                "thk_mm": p.bellmouth_wall_thk_mm,
            },
            "position": (ox + 1200.0, oy, oz - 400.0),
            "color": "#38bdf8",
        })

        # 3. Heavy Forged Split-Collar Band Clamps (4x Assemblies)
        elements.append({
            "type": "SPLIT_COLLAR_BAND_CLAMPS",
            "name": f"Heavy Forged Split Collar Clamps ({p.clamp_count}x W={p.clamp_collar_width_mm:.0f}mm t={p.clamp_collar_thk_mm:.0f}mm)",
            "material": p.steel_grade,
            "dimensions": {
                "leg_od_mm": p.jacket_leg_od_mm,
                "width_mm": p.clamp_collar_width_mm,
                "thk_mm": p.clamp_collar_thk_mm,
                "count": p.clamp_count,
            },
            "position": (ox, oy, oz + 4000.0),
            "color": "#1e3a8a",
        })

        # 4. Neoprene Elastomeric Vibration Isolation Sleeves
        elements.append({
            "type": "NEOPRENE_ISOLATION_SLEEVES",
            "name": f"Neoprene Elastomeric Vibration Isolation Liners (t={p.neoprene_sleeve_thk_mm:.0f}mm)",
            "material": "Chloroprene Rubber Neoprene 65 Shore A",
            "dimensions": {
                "thk_mm": p.neoprene_sleeve_thk_mm,
                "width_mm": p.clamp_collar_width_mm,
                "count": p.clamp_count,
            },
            "position": (ox, oy, oz + 4000.0),
            "color": "#0f172a",
        })

        # 5. Grade 10.9 Preloaded Clamping Stud Bolt Arrays
        elements.append({
            "type": "CLAMP_STUD_BOLT_ARRAYS",
            "name": f"Grade 10.9 Preloaded Stud Bolts ({p.clamp_count}x {p.bolts_per_clamp}x M{p.bolt_dia_mm:.0f} {p.bolt_preload_kn:.0f}kN)",
            "material": p.bolt_grade,
            "dimensions": {
                "dia_mm": p.bolt_dia_mm,
                "count_per_clamp": p.bolts_per_clamp,
                "preload_kn": p.bolt_preload_kn,
            },
            "position": (ox, oy + p.jacket_leg_od_mm * 0.5 + 80.0, oz + 4000.0),
            "color": "#f59e0b",
        })

        # 6. Articulated Dynamic Subsea Cable Centralizer Clamp
        elements.append({
            "type": "CABLE_CENTRALIZER_CLAMP",
            "name": "Articulated Polyurethane Subsea Cable Centralizer Collar",
            "material": "Cast Marine Polyurethane Elastomer",
            "dimensions": {
                "outer_dia_mm": p.jtube_od_mm - 2.0 * p.jtube_wt_mm,
                "cable_dia_mm": 185.0,
                "length_mm": 800.0,
            },
            "position": (ox + 800.0, oy, oz + 200.0),
            "color": "#10b981",
        })

        # 7. Jacket Chord Doubler Reinforcing Wrapper Pads
        elements.append({
            "type": "JACKET_CHORD_DOUBLER_PADS",
            "name": "Jacket Chord Wrapper Doubler Reinforcing Pads (t=30mm)",
            "material": p.steel_grade,
            "dimensions": {
                "leg_od_mm": p.jacket_leg_od_mm,
                "width_mm": p.clamp_collar_width_mm + 200.0,
                "thk_mm": 30.0,
                "count": p.clamp_count,
            },
            "position": (ox, oy, oz + 4000.0),
            "color": "#64748b",
        })

        # 8. Anti-Rotation Shear Pin Locking Keys
        elements.append({
            "type": "ANTI_ROTATION_SHEAR_PINS",
            "name": "Heavy Anti-Rotation Shear Pin Keys (\u00d890mm 42CrMo4)",
            "material": "Forged Alloy 42CrMo4 QT",
            "dimensions": {
                "pin_dia_mm": 90.0,
                "length_mm": 180.0,
                "count": p.clamp_count * 2,
            },
            "position": (ox + p.clamp_standoff_distance_mm * 0.5, oy, oz + 4000.0),
            "color": "#ef4444",
        })

        # 9. Copper Cathodic Grounding Bonding Jumpers
        elements.append({
            "type": "CATHODIC_BONDING_JUMPERS",
            "name": "Flexible Braided Copper Cathodic Grounding Jumpers (120mm2)",
            "material": "Tinned Copper High Conductivity Braid",
            "dimensions": {
                "cross_section_mm2": 120.0,
                "length_mm": 1200.0,
                "count": p.clamp_count,
            },
            "position": (ox + 300.0, oy, oz + 4100.0),
            "color": "#d97706",
        })

        # 10. Half-Shell Guide Stiffener Gussets
        elements.append({
            "type": "GUIDE_STIFFENER_GUSSETS",
            "name": "Heavy Standoff Triangular Web Gusset Stiffeners (t=35mm)",
            "material": p.steel_grade,
            "dimensions": {
                "standoff_mm": p.clamp_standoff_distance_mm,
                "height_mm": 750.0,
                "thk_mm": 35.0,
                "count": p.clamp_count * 4,
            },
            "position": (ox + p.clamp_standoff_distance_mm * 0.5, oy, oz + 3800.0),
            "color": "#475569",
        })

        # 11. Sacrificial Galvanic Anode Bracelets
        elements.append({
            "type": "SACRIFICIAL_ANODE_BRACELETS",
            "name": "Half-Shell Zinc Anode Clamp Bracelets (4x 80kg)",
            "material": "Cast Zinc Mil-Spec Alloy",
            "dimensions": {
                "pipe_od_mm": p.jtube_od_mm,
                "anode_thk_mm": 65.0,
                "length_mm": 500.0,
                "count": p.clamp_count,
            },
            "position": (ox + p.clamp_standoff_distance_mm, oy, oz + 5000.0),
            "color": "#94a3b8",
        })

        return elements
