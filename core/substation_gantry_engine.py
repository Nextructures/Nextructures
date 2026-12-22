"""
core/substation_gantry_engine.py

Parametric High-Voltage Electrical Substation Gantry & Takeoff Structure Engine
(Tekla Structures Macro S43 / IEEE 605 / ASCE MOP 113 / NESC Parity).

Compliant with:
  - IEEE 605: Guide for Bus Design in Air-Insulated Substations
  - ASCE MOP 113: Substation Structure Design Guide
  - NESC (National Electrical Safety Code): Clearances and environmental loadings
  - EN 1993-1-1 / EN 50341: Overhead lines and outdoor electrical substations
"""

from __future__ import annotations
import math
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Any, List, Optional, Tuple


class VoltageClass(Enum):
    KV_110 = "110 kV Substation Gantry"
    KV_220 = "220 kV Substation Gantry"
    KV_400 = "400 kV Extra-High Voltage (EHV) Gantry"
    KV_500 = "500 kV Extra-High Voltage (EHV) Gantry"


class StructureType(Enum):
    A_FRAME_TUBULAR = "A-Frame Tubular Gantry with Box Truss Beam"
    LATTICE_TOWER = "Four-Legged Angle Lattice Tower & Girder"
    SINGLE_COLUMN_CANTILEVER = "Single Tubular Monopole Cantilever"


@dataclass
class SubstationGantryParameters:
    """Parametric input parameters for high-voltage substation gantry structures."""
    name: str = "SUBSTATION-GANTRY-S43"

    # Electrical Voltage & Spacing Criteria (IEEE 605 / NESC Table 124-1)
    voltage_class: VoltageClass = VoltageClass.KV_400
    nominal_voltage_kv: float = 400.0          # Line-to-line operating voltage (kV)
    basic_impulse_level_bil_kv: float = 1425.0 # BIL surge withstand (kV)
    num_electrical_phases: int = 3             # 3-Phase AC circuit
    phase_spacing_m: float = 5.0               # Clear horizontal spacing between phase centerlines (m)
    insulator_string_length_m: float = 3.20    # Strain/suspension insulator string length (m)

    # Gantry Overall Geometry
    structure_type: StructureType = StructureType.A_FRAME_TUBULAR
    gantry_span_m: float = 18.0                # Center-to-center span between columns (m)
    column_height_m: float = 14.0              # Clear height to underside of crossbeam (m)
    a_frame_base_spread_m: float = 3.60        # Spread between A-frame legs at foundation base (m)
    crossbeam_depth_m: float = 1.50            # Box truss crossbeam vertical depth (m)
    crossbeam_width_m: float = 1.20            # Box truss crossbeam horizontal width (m)
    peak_mast_height_m: float = 3.50           # Lightning shield wire (OHGW) peak mast height (m)

    # Conductor & Static Wire Mechanical Tension Loads (ASCE MOP 113)
    conductor_tension_per_phase_kn: float = 35.0 # Factored dead-end line tension per phase (kN)
    shield_wire_tension_kn: float = 18.0       # Factored overhead ground wire tension (kN)
    num_shield_wires: int = 2                  # Number of lightning shield ground wires (OHGW)

    # Dynamic & Environmental Loading
    short_circuit_current_ka: float = 50.0     # Symmetrical short-circuit fault current I_sc (kA)
    radial_ice_thickness_mm: float = 12.5      # NESC Heavy radial glaze ice thickness (mm)
    basic_wind_speed_m_s: float = 38.0         # Basic design 3-second gust wind speed (m/s)

    # Member Cross-Sections & Steel Specification
    column_tube_dia_mm: float = 508.0          # A-frame column leg tubular outer diameter (mm)
    column_tube_thk_mm: float = 16.0           # Column leg wall thickness (mm)
    chord_angle_size_mm: float = 120.0         # Crossbeam chord equal angle size (mm)
    chord_angle_thk_mm: float = 12.0           # Crossbeam chord angle thickness (mm)
    steel_grade: str = "S355J2"
    steel_yield_mpa: float = 355.0

    # Base Connections & Foundation Anchor Bolts
    base_plate_thickness_mm: float = 45.0      # Column base plate thickness (mm)
    base_plate_size_mm: float = 700.0          # Square base plate width (mm)
    anchor_bolt_dia_mm: float = 36.0           # Anchor bolt diameter Grade 8.8 (mm)
    num_anchor_bolts_per_leg: int = 4          # Bolts per A-frame leg base


@dataclass
class SubstationGantryDesignReport:
    """Comprehensive electrical clearance, structural load capacity, and base plate report."""
    parameters: SubstationGantryParameters

    # Electrical Clearances (IEEE 605 / NESC)
    required_phase_to_phase_clearance_m: float
    required_phase_to_ground_clearance_m: float
    actual_phase_to_phase_clearance_m: float
    actual_phase_to_ground_clearance_m: float
    clearance_ok: bool

    # Short-Circuit & Environmental Demands
    short_circuit_force_n_per_m: float         # Electrodynamic repulsion force F_sc
    total_longitudinal_pull_kn: float          # Combined conductor + shield wire tension
    total_transverse_wind_kn: float            # Wind force on conductors + structure
    total_vertical_gravity_kn: float           # Self-weight + ice load

    # Crossbeam Box Truss Capacity Check
    crossbeam_max_moment_knm: float
    crossbeam_moment_capacity_knm: float
    crossbeam_moment_ratio: float
    crossbeam_stress_ok: bool

    # Column A-Frame Buckling Capacity
    column_axial_compression_kn: float
    column_buckling_capacity_kn: float
    column_buckling_ratio: float
    column_stability_ok: bool

    # Base Plate Anchor Bolt Capacity Check
    base_bolt_tension_kn: float
    base_bolt_capacity_kn: float
    base_bolts_ok: bool

    is_overall_ok: bool
    status_summary: str
    design_notes: List[str] = field(default_factory=list)


class SubstationGantryEngine:
    """
    Parametric calculation and CAD primitive layout generator for High-Voltage Substation
    Gantry & Takeoff Structures (Tekla Macro S43 / IEEE 605 / ASCE MOP 113 Parity).
    """

    def __init__(self, params: Optional[SubstationGantryParameters] = None):
        self.params = params or SubstationGantryParameters()
        self.calculate_design = lambda p=None: SubstationGantryEngine._calc(p or self.params)
        self.generate_scene_elements = lambda p=None: SubstationGantryEngine._scene(p or self.params)

    @classmethod
    def calculate_design(cls, params: SubstationGantryParameters) -> SubstationGantryDesignReport:
        return cls._calc(params)

    @classmethod
    def generate_scene_elements(cls, params: SubstationGantryParameters) -> List[Dict[str, Any]]:
        return cls._scene(params)

    @classmethod
    def _calc(cls, params: SubstationGantryParameters) -> SubstationGantryDesignReport:
        notes: List[str] = []

        kv = max(50.0, float(params.nominal_voltage_kv))
        bil = max(100.0, float(params.basic_impulse_level_bil_kv))

        # 1. Electrical Flashover Clearance Check (IEEE 605 / NESC Table 124-1)
        # Empirical electrical clearances in air:
        # Phase-to-Ground: D_pg (m) ~ 0.0076 * (BIL / 1.0) or table: 400kV BIL 1425kV -> ~3.10 m
        # Phase-to-Phase:  D_pp (m) ~ 1.25 * D_pg -> ~3.90 m
        req_ph_grd_m = round(max(1.0, 0.0022 * bil), 2)
        req_ph_ph_m = round(max(1.5, 1.25 * req_ph_grd_m), 2)

        act_ph_ph_m = float(params.phase_spacing_m)
        # Phase to grounded steel crossbeam/column clearance:
        # Insulator string suspends conductor; clear distance from live clamp to steel
        act_ph_grd_m = float(params.insulator_string_length_m)

        clearance_ph_ph_ok = act_ph_ph_m >= req_ph_ph_m
        clearance_ph_grd_ok = act_ph_grd_m >= req_ph_grd_m
        clearance_ok = clearance_ph_ph_ok and clearance_ph_grd_ok

        if clearance_ok:
            notes.append(f"PASS: Electrical clearances adequate (Ph-Ph: {act_ph_ph_m:.2f}m >= {req_ph_ph_m:.2f}m, Ph-Grd: {act_ph_grd_m:.2f}m >= {req_ph_grd_m:.2f}m)")
        else:
            notes.append(f"WARNING: Electrical clearances inadequate (Ph-Ph req {req_ph_ph_m:.2f}m, Ph-Grd req {req_ph_grd_m:.2f}m)")

        # 2. Short-Circuit Dynamic Electrodynamic Force (IEEE 605)
        # F_sc = 0.2 * (I_sc^2 / d) in N/m
        i_sc = max(5.0, float(params.short_circuit_current_ka))
        f_sc_n_per_m = round(0.20 * (i_sc ** 2) / max(1.0, act_ph_ph_m), 1)

        # 3. Structural Loads on Crossbeam & Gantry
        n_phases = max(1, int(params.num_electrical_phases))
        t_phase = float(params.conductor_tension_per_phase_kn)
        t_shield = float(params.shield_wire_tension_kn)
        n_shield = max(1, int(params.num_shield_wires))

        # Total longitudinal pull force T_long
        t_long_kn = (n_phases * t_phase) + (n_shield * t_shield)

        # Transverse wind on conductors and structure
        v_wind = float(params.basic_wind_speed_m_s)
        q_wind = 0.5 * 1.225 * (v_wind ** 2) * 1e-3  # kPa
        # Wind on conductors over half adjacent span (assume 150m span)
        span_adjacent_m = 150.0
        w_conductors_kn = q_wind * (n_phases * 0.035 + n_shield * 0.015) * span_adjacent_m * 1.0
        w_structure_kn = q_wind * 1.6 * (params.crossbeam_depth_m * params.gantry_span_m * 0.25 + params.column_height_m * 0.8)
        t_trans_kn = round(w_conductors_kn + w_structure_kn, 1)

        # Vertical gravity load (conductors + ice + steel self weight)
        t_ice = float(params.radial_ice_thickness_mm)
        w_ice_kn = 9.1 * (math.pi * t_ice * 1e-3 * 0.04) * span_adjacent_m * n_phases
        w_steel_kn = 85.0  # Structure steel self weight ~8.5 tons
        t_vert_kn = round(w_ice_kn + w_steel_kn + 25.0, 1)

        # 4. Crossbeam Bending Capacity Check
        l_beam = max(6.0, float(params.gantry_span_m))
        # Total longitudinal load on beam = n_phases * t_phase
        p_beam_long_kn = n_phases * t_phase
        # Maximum out-of-plane horizontal moment M_hz = P_tot * L / 4 (point loads approximated)
        m_hz_knm = (p_beam_long_kn * l_beam) / 4.0
        # In-plane vertical moment M_vt from ice/weight
        m_vt_knm = (t_vert_kn * 0.4 * l_beam) / 8.0
        # Resultant biaxial moment M_ed = sqrt(M_hz^2 + M_vt^2)
        m_ed_knm = round(math.sqrt(m_hz_knm ** 2 + m_vt_knm ** 2), 1)

        # Crossbeam box truss moment capacity:
        # 4 corner chords: 4 * Angle(size, thk)
        b_beam = float(params.crossbeam_width_m)
        d_beam = float(params.crossbeam_depth_m)
        a_chord = 2.0 * float(params.chord_angle_size_mm) * float(params.chord_angle_thk_mm)  # mm2 per angle approx
        fy = float(params.steel_yield_mpa)

        # Moment capacity M_rd ~ 2 * A_chord * Fy * arm
        # With 4 corner chords, tension flange has 2 chords = 2 * A_chord
        lever_arm_m = min(b_beam, d_beam) * 0.90
        t_chord_cap_kn = (2.0 * a_chord * fy) * 1e-3
        m_rd_knm = round(t_chord_cap_kn * lever_arm_m, 1)

        beam_ratio = round(m_ed_knm / max(1.0, m_rd_knm), 2)
        beam_ok = beam_ratio <= 1.0

        if beam_ok:
            notes.append(f"PASS: Crossbeam box truss moment ratio {beam_ratio:.2f} <= 1.00 (M_ed = {m_ed_knm:.1f} kNm <= M_rd = {m_rd_knm:.1f} kNm)")
        else:
            notes.append(f"WARNING: Crossbeam box truss moment ratio {beam_ratio:.2f} exceeds 1.00")

        # 5. A-Frame Column Leg Buckling Stability Check
        # Column height H, A-frame spread S at base
        h_col = float(params.column_height_m)
        spread_base = float(params.a_frame_base_spread_m)
        # Axial leg compression from overturning moment M_ot = (P_beam_long * H_beam) + (P_shield * (H_beam + H_mast))
        m_ot_long_knm = (p_beam_long_kn * h_col) + (n_shield * t_shield * (h_col + float(params.peak_mast_height_m)))
        # Each column side (left, right) carries half overturning moment:
        # Leg axial push-pull force: F_leg = (M_ot / 2) / (spread_base) + (0.5 * W_vert / 2)
        n_ed_leg_kn = round((m_ot_long_knm / 2.0) / max(1.0, spread_base) + (0.25 * t_vert_kn), 1)

        # Column leg capacity: CHS tube (e.g. 508x16)
        d_tube = float(params.column_tube_dia_mm)
        t_tube = float(params.column_tube_thk_mm)
        r_tube = d_tube / 2.0
        a_tube_mm2 = math.pi * ((r_tube ** 2) - ((r_tube - t_tube) ** 2))
        i_tube_mm4 = (math.pi / 4.0) * ((r_tube ** 4) - ((r_tube - t_tube) ** 4))
        rg_tube_mm = math.sqrt(i_tube_mm4 / a_tube_mm2)

        # Effective buckling length for braced A-frame leg L_cr ~ 0.8 * H_col
        l_cr_mm = 0.80 * h_col * 1000.0
        slenderness_lambda = l_cr_mm / rg_tube_mm
        lambda_bar = slenderness_lambda / (math.pi * math.sqrt(205000.0 / fy))
        # Buckling reduction factor chi (Eurocode 3 curve a)
        alpha_buckling = 0.21
        phi_buckling = 0.5 * (1.0 + alpha_buckling * (lambda_bar - 0.2) + lambda_bar ** 2)
        chi = 1.0 / (phi_buckling + math.sqrt(max(0.01, phi_buckling ** 2 - lambda_bar ** 2)))
        chi = min(1.0, max(0.20, chi))

        n_rd_leg_kn = round((chi * a_tube_mm2 * fy) * 1e-3, 1)
        col_ratio = round(n_ed_leg_kn / max(1.0, n_rd_leg_kn), 2)
        col_ok = col_ratio <= 1.0

        if col_ok:
            notes.append(f"PASS: Column leg buckling ratio {col_ratio:.2f} <= 1.00 (N_ed = {n_ed_leg_kn:.1f} kN <= N_rd = {n_rd_leg_kn:.1f} kN)")
        else:
            notes.append(f"WARNING: Column leg buckling ratio {col_ratio:.2f} exceeds 1.00")

        # 6. Foundation Anchor Bolt Tension Check
        # On the tension leg of the A-frame, net uplift T_uplift = (M_ot / 2) / spread_base - 0.25 * W_vert
        t_uplift_kn = max(0.0, (m_ot_long_knm / 2.0) / max(1.0, spread_base) - (0.25 * t_vert_kn))
        n_bolts = max(2, int(params.num_anchor_bolts_per_leg))
        t_per_bolt_kn = round(t_uplift_kn / n_bolts, 1)

        d_bolt = float(params.anchor_bolt_dia_mm)
        as_bolt = 0.78 * (math.pi * (d_bolt ** 2) / 4.0)
        phi_tension_per_bolt_kn = round((0.75 * 0.90 * 800.0 * as_bolt) * 1e-3, 1)
        bolt_ok = t_per_bolt_kn <= phi_tension_per_bolt_kn

        if bolt_ok:
            notes.append(f"PASS: Anchor bolt tension {t_per_bolt_kn:.1f} kN <= capacity {phi_tension_per_bolt_kn:.1f} kN")
        else:
            notes.append(f"WARNING: Anchor bolt tension {t_per_bolt_kn:.1f} kN exceeds capacity {phi_tension_per_bolt_kn:.1f} kN")

        is_overall_ok = clearance_ok and beam_ok and col_ok and bolt_ok
        status_summary = "ADEQUATE (PASS)" if is_overall_ok else "REVISE (FAIL)"

        return SubstationGantryDesignReport(
            parameters=params,
            required_phase_to_phase_clearance_m=req_ph_ph_m,
            required_phase_to_ground_clearance_m=req_ph_grd_m,
            actual_phase_to_phase_clearance_m=act_ph_ph_m,
            actual_phase_to_ground_clearance_m=act_ph_grd_m,
            clearance_ok=clearance_ok,
            short_circuit_force_n_per_m=f_sc_n_per_m,
            total_longitudinal_pull_kn=round(t_long_kn, 1),
            total_transverse_wind_kn=t_trans_kn,
            total_vertical_gravity_kn=t_vert_kn,
            crossbeam_max_moment_knm=m_ed_knm,
            crossbeam_moment_capacity_knm=m_rd_knm,
            crossbeam_moment_ratio=beam_ratio,
            crossbeam_stress_ok=beam_ok,
            column_axial_compression_kn=n_ed_leg_kn,
            column_buckling_capacity_kn=n_rd_leg_kn,
            column_buckling_ratio=col_ratio,
            column_stability_ok=col_ok,
            base_bolt_tension_kn=t_per_bolt_kn,
            base_bolt_capacity_kn=phi_tension_per_bolt_kn,
            base_bolts_ok=bolt_ok,
            is_overall_ok=is_overall_ok,
            status_summary=status_summary,
            design_notes=notes,
        )

    @classmethod
    def _scene(cls, params: SubstationGantryParameters) -> List[Dict[str, Any]]:
        elements: List[Dict[str, Any]] = []

        span = float(params.gantry_span_m)
        h_col = float(params.column_height_m)
        spread = float(params.a_frame_base_spread_m)
        d_beam = float(params.crossbeam_depth_m)
        w_beam = float(params.crossbeam_width_m)
        h_mast = float(params.peak_mast_height_m)

        x_left = -span / 2.0
        x_right = span / 2.0

        # 1. Left A-Frame Column Legs
        elements.append({
            "part": "COLUMN_LEFT_LEG_A",
            "type": "CHS_Column",
            "dia_mm": params.column_tube_dia_mm,
            "thickness_mm": params.column_tube_thk_mm,
            "start": (x_left, -spread / 2.0, 0.0),
            "end": (x_left, 0.0, h_col),
            "color": "#7F8C8D",
        })
        elements.append({
            "part": "COLUMN_LEFT_LEG_B",
            "type": "CHS_Column",
            "dia_mm": params.column_tube_dia_mm,
            "thickness_mm": params.column_tube_thk_mm,
            "start": (x_left, spread / 2.0, 0.0),
            "end": (x_left, 0.0, h_col),
            "color": "#7F8C8D",
        })

        # 2. Right A-Frame Column Legs
        elements.append({
            "part": "COLUMN_RIGHT_LEG_A",
            "type": "CHS_Column",
            "dia_mm": params.column_tube_dia_mm,
            "thickness_mm": params.column_tube_thk_mm,
            "start": (x_right, -spread / 2.0, 0.0),
            "end": (x_right, 0.0, h_col),
            "color": "#7F8C8D",
        })
        elements.append({
            "part": "COLUMN_RIGHT_LEG_B",
            "type": "CHS_Column",
            "dia_mm": params.column_tube_dia_mm,
            "thickness_mm": params.column_tube_thk_mm,
            "start": (x_right, spread / 2.0, 0.0),
            "end": (x_right, 0.0, h_col),
            "color": "#7F8C8D",
        })

        # 3. Crossbeam Box Truss Main Chords (4 corner chords)
        elements.append({
            "part": "CROSSBEAM_CHORD_BOTTOM_FRONT",
            "type": "AngleChord",
            "start": (x_left, -w_beam / 2.0, h_col),
            "end": (x_right, -w_beam / 2.0, h_col),
            "size_mm": params.chord_angle_size_mm,
            "color": "#2980B9",
        })
        elements.append({
            "part": "CROSSBEAM_CHORD_BOTTOM_REAR",
            "type": "AngleChord",
            "start": (x_left, w_beam / 2.0, h_col),
            "end": (x_right, w_beam / 2.0, h_col),
            "size_mm": params.chord_angle_size_mm,
            "color": "#2980B9",
        })
        elements.append({
            "part": "CROSSBEAM_CHORD_TOP_FRONT",
            "type": "AngleChord",
            "start": (x_left, -w_beam / 2.0, h_col + d_beam),
            "end": (x_right, -w_beam / 2.0, h_col + d_beam),
            "size_mm": params.chord_angle_size_mm,
            "color": "#2471A3",
        })
        elements.append({
            "part": "CROSSBEAM_CHORD_TOP_REAR",
            "type": "AngleChord",
            "start": (x_left, w_beam / 2.0, h_col + d_beam),
            "end": (x_right, w_beam / 2.0, h_col + d_beam),
            "size_mm": params.chord_angle_size_mm,
            "color": "#2471A3",
        })

        # 4. Lightning Peak Shield Masts (OHGW peaks)
        elements.append({
            "part": "SHIELD_MAST_LEFT",
            "type": "TaperedMast",
            "start": (x_left, 0.0, h_col + d_beam),
            "end": (x_left, 0.0, h_col + d_beam + h_mast),
            "color": "#E67E22",
        })
        elements.append({
            "part": "SHIELD_MAST_RIGHT",
            "type": "TaperedMast",
            "start": (x_right, 0.0, h_col + d_beam),
            "end": (x_right, 0.0, h_col + d_beam + h_mast),
            "color": "#E67E22",
        })

        # 5. Electrical Phase Strain Insulators
        n_phases = int(params.num_electrical_phases)
        spacing_ph = float(params.phase_spacing_m)
        x_start_phase = -(n_phases - 1) * spacing_ph / 2.0
        for p in range(n_phases):
            xp = x_start_phase + p * spacing_ph
            elements.append({
                "part": f"INSULATOR_STRING_PHASE_{p+1}",
                "type": "InsulatorString",
                "length_m": params.insulator_string_length_m,
                "position": (xp, 0.0, h_col),
                "orientation": "HorizontalStrain",
                "color": "#2ECC71",
            })

        # 6. Column Base Plates
        for side_name, xc in [("LEFT", x_left), ("RIGHT", x_right)]:
            for leg_idx, yc in [(1, -spread / 2.0), (2, spread / 2.0)]:
                elements.append({
                    "part": f"BASE_PLATE_{side_name}_LEG_{leg_idx}",
                    "type": "SquareBasePlate",
                    "size_mm": params.base_plate_size_mm,
                    "thickness_mm": params.base_plate_thickness_mm,
                    "position": (xc, yc, 0.0),
                    "anchor_bolts": params.num_anchor_bolts_per_leg,
                    "color": "#34495E",
                })

        return elements
