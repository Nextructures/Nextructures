"""
core/marine_fender_engine.py

Parametric Quay Wall Mooring Bollard & Rubber Marine Fender Detailing Engine
(Tekla Structures System Component 1070 / PIANC 2002 / BS 6349 / ACI 318 Parity).

Compliant with:
  - PIANC 2002: Guidelines for the Design of Fender Systems
  - BS 6349-4: Maritime structures - Code of practice for design of fendering and mooring systems
  - ACI 318-19 (Chapter 17: Anchoring to Concrete) / EN 1992-4
  - AISC 360-16 / ISO 898-1: Mechanical properties of fasteners made of carbon steel
"""

from __future__ import annotations
import math
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Any, List, Optional, Tuple


class BollardType(Enum):
    T_HEAD = "T-Head Mooring Bollard"
    STAGHORN = "Staghorn Mooring Bollard"
    KIDNEY = "Kidney Mooring Bollard"
    PILLAR = "Pillar / Single Bitt Bollard"


class FenderType(Enum):
    CONE_FENDER = "Super Cone Rubber Fender (SCN)"
    CELL_FENDER = "Super Cell Rubber Fender (SC)"
    ARCH_FENDER = "Arch / V-Type Rubber Fender"
    CYLINDRICAL_FENDER = "Cylindrical Rubber Fender"


class QuayType(Enum):
    SOLID_QUAY = "Solid Concrete Gravity / Sheet Pile Quay (Cc = 0.90)"
    OPEN_BERTH = "Open Piled Jetty / Dolphin Berth (Cc = 1.00)"


@dataclass
class MarineFenderParameters:
    """Parametric input parameters for quay wall mooring bollards and rubber marine fenders."""
    name: str = "BERTH-FENDER-1070"

    # Mooring Bollard Specifications
    bollard_type: BollardType = BollardType.T_HEAD
    rated_pull_capacity_kn: float = 1000.0      # Rated line pull capacity (kN, e.g. 1000 kN = 100t)
    bollard_height_mm: float = 650.0           # Overall bollard height above quay (mm)
    bollard_base_width_mm: float = 750.0       # Base flange width (mm)
    bollard_base_length_mm: float = 750.0      # Base flange length along quay (mm)
    bollard_base_thk_mm: float = 65.0          # Base casting thickness (mm)
    horn_span_mm: float = 900.0                # Total horn span / head width (mm)
    pull_horizontal_angle_deg: float = 45.0    # Mooring line angle to quay normal (0-90 deg)
    pull_vertical_angle_deg: float = 30.0      # Mooring line inclination upward (0-60 deg)

    # Cast-In High Strength Anchor Cage
    num_anchor_bolts: int = 6                  # Number of cast-in anchor rods
    anchor_bolt_dia_mm: float = 48.0           # Anchor bolt diameter (M48, M56, M64)
    anchor_embedment_depth_mm: float = 900.0   # Effective embedment depth hef into concrete (mm)
    anchor_bolt_pcd_mm: float = 560.0          # Pitch circle or center-to-center bolt pattern (mm)
    anchor_steel_yield_mpa: float = 640.0      # Grade 8.8 Fy (MPa)
    anchor_steel_ult_mpa: float = 800.0        # Grade 8.8 Fu (MPa)
    has_bottom_embed_plate: bool = True        # Embedded steel reaction plate at anchor bottom
    bottom_plate_thk_mm: float = 30.0          # Bottom reaction plate thickness (mm)
    concrete_fc_mpa: float = 35.0              # Quay wall concrete compressive strength f'c (MPa)

    # Rubber Marine Fender Geometry & Catalogue Ratings
    fender_type: FenderType = FenderType.CONE_FENDER
    fender_height_mm: float = 1200.0           # Uncompressed rubber standoff height H (mm)
    fender_base_dia_mm: float = 1450.0         # Rubber cone base diameter (mm)
    fender_top_dia_mm: float = 1050.0          # Rubber cone top flange diameter (mm)
    rated_energy_absorption_knm: float = 550.0 # Catalogue energy absorption E at rated deflection (kNm)
    rated_reaction_force_kn: float = 850.0     # Catalogue peak reaction force R (kN)

    # Frontal Steel Shield Panel & Low-Friction Facing
    panel_width_mm: float = 2200.0             # Frontal steel panel width (mm)
    panel_height_mm: float = 2400.0            # Frontal steel panel height (mm)
    panel_box_thk_mm: float = 300.0            # Internal fabricated box depth (mm)
    uhmwpe_pad_thk_mm: float = 40.0            # Virgin UHMW-PE pad thickness (mm)
    uhmwpe_friction_coeff: float = 0.15        # Low-friction coefficient mu (0.10 - 0.20)
    allowable_hull_pressure_kpa: float = 200.0 # Maximum allowable hull skin contact pressure (kPa)
    has_restraint_chains: bool = True          # Restraint tension, shear and weight chains
    chain_nominal_dia_mm: float = 32.0         # Chain link bar diameter (mm)

    # Vessel & Berthing Dynamics per PIANC 2002
    vessel_displacement_dwt: float = 20000.0   # Vessel displacement tonnage DWT (tonnes)
    vessel_length_oa_m: float = 160.0          # Vessel length overall Loa (m)
    vessel_beam_m: float = 25.0                # Vessel beam width B (m)
    vessel_draft_m: float = 8.5                # Vessel loaded draft D (m)
    berthing_velocity_ms: float = 0.12         # Normal berthing velocity V_b (m/s)
    berthing_angle_deg: float = 6.0            # Angle of approach (deg)
    quay_type: QuayType = QuayType.SOLID_QUAY  # Quay configuration


@dataclass
class MarineFenderDesignReport:
    """Comprehensive structural & hydrodynamic engineering design report for Component 1070."""
    # Berthing Energy Factors (PIANC 2002)
    vessel_mass_tonnes: float
    berthing_kinetic_energy_knm: float
    eccentricity_ce: float
    hydrodynamic_mass_cm: float
    softness_cs: float
    berth_config_cc: float
    abnormal_impact_factor: float
    design_berthing_energy_knm: float

    # Rubber Fender Verification
    fender_energy_capacity_knm: float
    fender_energy_ratio: float
    fender_energy_ok: bool
    actual_reaction_force_kn: float

    # Frontal Panel & Hull Pressure
    fender_panel_area_m2: float
    hull_contact_pressure_kpa: float
    hull_pressure_allowable_kpa: float
    hull_pressure_ok: bool

    # Mooring Bollard & Anchor Cage Verification
    bollard_design_pull_kn: float
    bollard_overturning_knt_m: float
    tension_per_bolt_kn: float
    bolt_tensile_capacity_kn: float
    bolt_tensile_ok: bool
    concrete_breakout_capacity_kn: float
    concrete_breakout_ok: bool

    # Summary
    is_overall_ok: bool
    status_summary: str
    design_notes: List[str] = field(default_factory=list)


class MarineFenderEngine:
    """
    Parametric calculation and CAD primitive layout generator for Quay Wall Mooring Bollards
    and Marine Rubber Fenders (Tekla Structures Component 1070 / PIANC 2002 / BS 6349 Parity).
    """

    def __init__(self, params: Optional[MarineFenderParameters] = None):
        self.params = params or MarineFenderParameters()
        self.calculate_design = lambda p=None: MarineFenderEngine._calc(p or self.params)
        self.generate_scene_elements = lambda p=None: MarineFenderEngine._scene(p or self.params)

    @classmethod
    def calculate_design(cls, params: MarineFenderParameters) -> MarineFenderDesignReport:
        return cls._calc(params)

    @classmethod
    def generate_scene_elements(cls, params: MarineFenderParameters) -> List[Dict[str, Any]]:
        return cls._scene(params)

    @classmethod
    def _calc(cls, params: MarineFenderParameters) -> MarineFenderDesignReport:
        notes: List[str] = []

        # -------------------------------------------------------------
        # 1. PIANC 2002 Berthing Energy Calculation: E = 0.5 * M * V^2 * Ce * Cm * Cs * Cc * abnormal
        # -------------------------------------------------------------
        # Displacement mass (tonnes -> kg -> kN)
        m_tonnes = max(100.0, float(params.vessel_displacement_dwt))
        m_kg = m_tonnes * 1000.0
        v_b = max(0.01, float(params.berthing_velocity_ms))
        e_k = 0.5 * (m_kg * (v_b ** 2)) / 1000.0  # kNm

        # Eccentricity coefficient Ce per PIANC / Vasco Costa
        # Distance from vessel CoG to contact point R \u2248 0.25 * Loa
        loa = max(10.0, float(params.vessel_length_oa_m))
        beam = max(2.0, float(params.vessel_beam_m))
        draft = max(1.0, float(params.vessel_draft_m))
        r_contact = 0.25 * loa
        cb = min(0.90, max(0.60, m_tonnes / (1.025 * loa * beam * draft)))
        # Radius of gyration K
        k_radius = (0.19 * cb + 0.11) * loa
        theta_rad = math.radians(max(1.0, float(params.berthing_angle_deg)))
        # Ce = (K^2 + R^2 * cos^2(theta)) / (K^2 + R^2)
        ce = (k_radius**2 + (r_contact**2) * (math.cos(theta_rad)**2)) / (k_radius**2 + r_contact**2)
        ce = round(min(1.0, max(0.40, ce)), 3)

        # Hydrodynamic mass coefficient Cm (Shigeru Ueda formula)
        # Cm = 1 + (pi * draft) / (2 * Cb * beam)
        cm = 1.0 + (math.pi * draft) / (2.0 * cb * beam)
        cm = round(min(2.5, max(1.10, cm)), 3)

        # Softness / cushion coefficient Cs
        cs = 0.90

        # Berth configuration coefficient Cc
        cc = 0.90 if params.quay_type == QuayType.SOLID_QUAY else 1.00

        # Abnormal safety factor (PIANC table 4.2.3: 1.25 for normal/medium unassisted)
        abnormal = 1.25

        e_design = e_k * ce * cm * cs * cc * abnormal

        # -------------------------------------------------------------
        # 2. Rubber Fender Energy Absorption & Reaction Force
        # -------------------------------------------------------------
        e_capacity = max(1.0, float(params.rated_energy_absorption_knm))
        energy_ratio = e_design / e_capacity
        energy_ok = energy_ratio <= 1.0

        if not energy_ok:
            notes.append(f"WARNING: Berthing energy {e_design:.1f} kNm exceeds fender capacity {e_capacity:.1f} kNm (Ratio: {energy_ratio:.2f})")
        else:
            notes.append(f"PASS: Fender energy capacity {e_capacity:.1f} kNm adequate for design energy {e_design:.1f} kNm (Ratio: {energy_ratio:.2f})")

        # Actual peak reaction force R
        # Typical hyper-elastic cone curve: Reaction scales nonlinearly ~ (E_design / E_rated)^0.7
        r_rated = max(10.0, float(params.rated_reaction_force_kn))
        scale_fac = min(1.15, max(0.20, energy_ratio ** 0.65))
        actual_reaction_kn = r_rated * scale_fac

        # -------------------------------------------------------------
        # 3. Frontal Steel Shield Panel & Hull Contact Pressure Check
        # -------------------------------------------------------------
        panel_w_m = float(params.panel_width_mm) / 1000.0
        panel_h_m = float(params.panel_height_mm) / 1000.0
        panel_area = max(0.5, panel_w_m * panel_h_m)
        hull_press_kpa = actual_reaction_kn / panel_area
        hull_press_allow = max(50.0, float(params.allowable_hull_pressure_kpa))
        hull_pressure_ok = hull_press_kpa <= hull_press_allow

        if not hull_pressure_ok:
            notes.append(f"WARNING: Hull contact pressure {hull_press_kpa:.1f} kPa exceeds allowable {hull_press_allow:.1f} kPa")
        else:
            notes.append(f"PASS: Hull skin contact pressure {hull_press_kpa:.1f} kPa within limit {hull_press_allow:.1f} kPa")

        # -------------------------------------------------------------
        # 4. Mooring Bollard & Anchor Cage Pull-Out Capacity
        # -------------------------------------------------------------
        p_pull = max(50.0, float(params.rated_pull_capacity_kn))
        phi_h = math.radians(float(params.pull_horizontal_angle_deg))
        phi_v = math.radians(float(params.pull_vertical_angle_deg))

        # Horizontal and vertical force components
        p_horiz = p_pull * math.cos(phi_v)
        p_vert = p_pull * math.sin(phi_v)

        h_bollard_m = float(params.bollard_height_mm) / 1000.0
        b_base_m = float(params.bollard_base_width_mm) / 1000.0

        # Overturning moment about base toe
        m_ot_knm = p_horiz * h_bollard_m + p_vert * (0.5 * b_base_m)

        # Anchor bolt tension
        # Half bolts in tension row, lever arm z \u2248 0.85 * b_base
        n_bolts = max(4, int(params.num_anchor_bolts))
        n_tension_bolts = max(1, n_bolts // 2)
        lever_arm_m = max(0.2, 0.85 * b_base_m)
        t_bolt_tension_kn = (m_ot_knm / (lever_arm_m * n_tension_bolts)) + (p_vert / n_bolts)

        # Single Bolt Tensile Capacity (ISO 898 / AISC)
        d_bolt = max(16.0, float(params.anchor_bolt_dia_mm))
        fu_bolt = max(400.0, float(params.anchor_steel_ult_mpa))
        a_stress = 0.78 * (math.pi * (d_bolt ** 2) / 4.0)  # mm2
        # Phi * Rn = 0.75 * Fu * As
        phi_tn_kn = (0.75 * fu_bolt * a_stress) / 1000.0
        bolt_tensile_ok = t_bolt_tension_kn <= phi_tn_kn

        if not bolt_tensile_ok:
            notes.append(f"WARNING: Anchor bolt tension {t_bolt_tension_kn:.1f} kN exceeds bolt capacity {phi_tn_kn:.1f} kN")
        else:
            notes.append(f"PASS: Anchor bolt tension {t_bolt_tension_kn:.1f} kN <= capacity {phi_tn_kn:.1f} kN")

        # -------------------------------------------------------------
        # 5. Concrete Tensile Breakout Cone Capacity (ACI 318-19 Ch. 17 / EN 1992-4)
        # -------------------------------------------------------------
        fc = max(20.0, float(params.concrete_fc_mpa))
        hef = max(200.0, float(params.anchor_embedment_depth_mm))
        # Basic single anchor breakout Nb = 10.0 * sqrt(f'c) * (hef ^ 1.5) [N]
        # For group with reaction plate: anchor group capacity factor ~ 1.5 * Nb
        plate_bonus = 1.35 if params.has_bottom_embed_plate else 1.0
        nb_kn = (10.0 * math.sqrt(fc) * (hef ** 1.5) * plate_bonus) / 1000.0
        total_uplift_kn = t_bolt_tension_kn * n_tension_bolts
        concrete_breakout_ok = total_uplift_kn <= nb_kn

        if not concrete_breakout_ok:
            notes.append(f"WARNING: Group uplift {total_uplift_kn:.1f} kN exceeds concrete breakout capacity {nb_kn:.1f} kN")
        else:
            notes.append(f"PASS: Concrete breakout cone capacity {nb_kn:.1f} kN adequate for uplift {total_uplift_kn:.1f} kN")

        overall_ok = energy_ok and hull_pressure_ok and bolt_tensile_ok and concrete_breakout_ok
        status_summary = "ADEQUATE (PASS)" if overall_ok else "REVISE (FAIL)"

        return MarineFenderDesignReport(
            vessel_mass_tonnes=round(m_tonnes, 1),
            berthing_kinetic_energy_knm=round(e_k, 2),
            eccentricity_ce=ce,
            hydrodynamic_mass_cm=cm,
            softness_cs=cs,
            berth_config_cc=cc,
            abnormal_impact_factor=abnormal,
            design_berthing_energy_knm=round(e_design, 2),
            fender_energy_capacity_knm=round(e_capacity, 1),
            fender_energy_ratio=round(energy_ratio, 3),
            fender_energy_ok=energy_ok,
            actual_reaction_force_kn=round(actual_reaction_kn, 1),
            fender_panel_area_m2=round(panel_area, 2),
            hull_contact_pressure_kpa=round(hull_press_kpa, 1),
            hull_pressure_allowable_kpa=round(hull_press_allow, 1),
            hull_pressure_ok=hull_pressure_ok,
            bollard_design_pull_kn=round(p_pull, 1),
            bollard_overturning_knt_m=round(m_ot_knm, 1),
            tension_per_bolt_kn=round(t_bolt_tension_kn, 1),
            bolt_tensile_capacity_kn=round(phi_tn_kn, 1),
            bolt_tensile_ok=bolt_tensile_ok,
            concrete_breakout_capacity_kn=round(nb_kn, 1),
            concrete_breakout_ok=concrete_breakout_ok,
            is_overall_ok=overall_ok,
            status_summary=status_summary,
            design_notes=notes,
        )

    @classmethod
    def _scene(cls, params: MarineFenderParameters) -> List[Dict[str, Any]]:
        """Generates 3D CAD scene elements for bollard, anchor cage, and fender."""
        elements: List[Dict[str, Any]] = []

        # 1. Concrete Quay Wall Coping Beam
        coping_w = 4000.0
        coping_l = 3000.0
        coping_h = 2000.0
        elements.append({
            "id": "quay_coping_block",
            "type": "block",
            "name": "Concrete Quay Wall Coping",
            "center": [0.0, 0.0, -coping_h / 2.0],
            "dimensions": [coping_l, coping_w, coping_h],
            "color": [0.65, 0.65, 0.68, 1.0],
            "material": "C35/45 Concrete",
        })

        # 2. Mooring Bollard Base Flange & Body
        base_w = params.bollard_base_width_mm
        base_l = params.bollard_base_length_mm
        base_t = params.bollard_base_thk_mm
        bollard_x = 0.0
        bollard_y = 600.0  # Setback from quay edge
        elements.append({
            "id": "bollard_base_flange",
            "type": "plate",
            "name": f"{params.bollard_type.value} Base Flange",
            "center": [bollard_x, bollard_y, base_t / 2.0],
            "dimensions": [base_l, base_w, base_t],
            "color": [0.20, 0.22, 0.25, 1.0],
            "material": "Cast Steel GS-20Mn5",
        })

        # Bollard Column Stem & Horns
        stem_h = params.bollard_height_mm - base_t
        stem_dia = base_w * 0.45
        elements.append({
            "id": "bollard_stem",
            "type": "cylinder",
            "name": "Bollard Cast Stem",
            "center": [bollard_x, bollard_y, base_t + stem_h / 2.0],
            "radius": stem_dia / 2.0,
            "height": stem_h,
            "color": [0.22, 0.24, 0.27, 1.0],
        })

        elements.append({
            "id": "bollard_horns",
            "type": "cylinder",
            "name": "Bollard T-Head Horns",
            "center": [bollard_x, bollard_y, params.bollard_height_mm - 40.0],
            "radius": stem_dia * 0.35,
            "height": params.horn_span_mm,
            "rotation": [0.0, 90.0, 0.0],
            "color": [0.25, 0.27, 0.30, 1.0],
        })

        # 3. Anchor Bolts & Bottom Embedment Reaction Plate
        pcd = params.anchor_bolt_pcd_mm
        n_bolts = params.num_anchor_bolts
        hef = params.anchor_embedment_depth_mm
        d_bolt = params.anchor_bolt_dia_mm

        for i in range(n_bolts):
            ang = 2.0 * math.pi * i / n_bolts
            bx = bollard_x + (pcd / 2.0) * math.cos(ang)
            by = bollard_y + (pcd / 2.0) * math.sin(ang)
            elements.append({
                "id": f"anchor_bolt_{i+1}",
                "type": "cylinder",
                "name": f"Anchor Bolt M{int(d_bolt)} Gr8.8",
                "center": [bx, by, -hef / 2.0],
                "radius": d_bolt / 2.0,
                "height": hef + base_t + 50.0,
                "color": [0.75, 0.65, 0.20, 1.0],
                "material": "Grade 8.8 Threaded Rod",
            })

        if params.has_bottom_embed_plate:
            t_bp = params.bottom_plate_thk_mm
            elements.append({
                "id": "bottom_reaction_plate",
                "type": "plate",
                "name": "Bottom Anchor Reaction Plate",
                "center": [bollard_x, bollard_y, -hef - t_bp / 2.0],
                "dimensions": [pcd + 160.0, pcd + 160.0, t_bp],
                "color": [0.35, 0.38, 0.42, 1.0],
                "material": "S355 Steel Plate",
            })

        # 4. Rubber Marine Fender (Mounted on Quay Vertical Face at Y = -1200)
        fender_y = -1200.0  # Quay face
        f_h = params.fender_height_mm
        elements.append({
            "id": "rubber_fender_body",
            "type": "cone",
            "name": f"{params.fender_type.value} Body",
            "center": [0.0, fender_y - f_h / 2.0, -800.0],
            "base_radius": params.fender_base_dia_mm / 2.0,
            "top_radius": params.fender_top_dia_mm / 2.0,
            "height": f_h,
            "axis": [0.0, -1.0, 0.0],
            "color": [0.15, 0.15, 0.15, 1.0],
            "material": "High Energy Natural Rubber",
        })

        # 5. Frontal Steel Shield Panel & UHMW-PE Pads
        p_w = params.panel_width_mm
        p_h = params.panel_height_mm
        p_box = params.panel_box_thk_mm
        p_y = fender_y - f_h - p_box / 2.0
        elements.append({
            "id": "frontal_steel_panel",
            "type": "box",
            "name": "Frontal Steel Shield Box Panel",
            "center": [0.0, p_y, -800.0],
            "dimensions": [p_w, p_box, p_h],
            "color": [0.85, 0.70, 0.10, 1.0],  # Marine safety yellow
            "material": "S355 Marine Steel Box",
        })

        t_pad = params.uhmwpe_pad_thk_mm
        elements.append({
            "id": "uhmwpe_friction_pads",
            "type": "plate",
            "name": "UHMW-PE Low-Friction Facing Pads",
            "center": [0.0, p_y - p_box / 2.0 - t_pad / 2.0, -800.0],
            "dimensions": [p_w - 40.0, t_pad, p_h - 40.0],
            "color": [0.92, 0.95, 0.98, 1.0],  # White low-friction plastic
            "material": "Virgin UHMW-PE Low Friction",
        })

        # 6. Restraint Chains
        if params.has_restraint_chains:
            chain_dia = params.chain_nominal_dia_mm
            elements.append({
                "id": "tension_chain_port",
                "type": "chain",
                "name": f"Top Tension Chain D{int(chain_dia)}",
                "start": [-p_w * 0.45, fender_y, -300.0],
                "end": [-p_w * 0.45, fender_y - f_h, -500.0],
                "diameter": chain_dia,
                "color": [0.50, 0.52, 0.55, 1.0],
            })
            elements.append({
                "id": "tension_chain_stbd",
                "type": "chain",
                "name": f"Top Tension Chain D{int(chain_dia)}",
                "start": [p_w * 0.45, fender_y, -300.0],
                "end": [p_w * 0.45, fender_y - f_h, -500.0],
                "diameter": chain_dia,
                "color": [0.50, 0.52, 0.55, 1.0],
            })

        return elements
