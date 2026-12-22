"""
core/cable_stay_anchor.py

Parametric Cable-Stayed & Suspension Bridge Hanger Anchorage Detailing Engine
(Tekla Structures System Component 105 / 205 Parity).

Compliant with:
  - PTI DC35.1: Recommendations for Stay Cable Design, Testing and Installation (Post-Tensioning Institute)
  - fib Bulletin 89: Acceptance of Cable Stay Systems using Prestressing Steels
  - AASHTO LRFD Bridge Design Specifications (Section 6.13: Cable Systems)
  - CIP (International Commission on Pylons and Cables) Guidelines
"""

from __future__ import annotations
import math
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Any, List, Optional, Tuple


class StrandType(Enum):
    SEVEN_WIRE_STRAND = "15.7mm (0.62 in) Epoxy-Coated 7-Wire Strand (Gr 1860)"
    PARALLEL_WIRE_STRAND_PWS = "Galvanized High-Tensile Parallel Wire Strand (PWS)"


class AnchorageType(Enum):
    CYLINDRICAL_SOCKET_HEAD = "Cylindrical Bearing Socket Head (Guide Pipe & Damper)"
    TENSION_FORK_CLEVIS = "Fork Clevis with High-Strength Pin & Gusset"


@dataclass
class CableStayParameters:
    """Parametric input parameters for bridge cable stay and anchorage system."""
    name: str = "STAY-C12"
    cable_length_m: float = 145.0          # Unstretched length between anchor working points (m)
    stay_angle_deg: float = 34.5           # Inclination angle with deck horizontal (deg)
    strand_type: StrandType = StrandType.SEVEN_WIRE_STRAND
    num_strands: int = 43                  # Number of individual 7-wire strands in bundle
    strand_dia_mm: float = 15.7            # Nominal strand diameter (mm)
    strand_area_mm2: float = 150.0         # Nominal steel cross-section area per strand (mm2)
    tensile_strength_mpa: float = 1860.0   # Guaranteed Ultimate Tensile Strength f_pu (MPa)
    modulus_gpa: float = 195.0             # Modulus of elasticity of stay cable E_s (GPa)
    steel_density_kg_m3: float = 7850.0

    # Stay Tension Design Loads
    working_tension_kn: float = 3850.0     # Service I stay tension load (kN)
    ultimate_tension_kn: float = 5800.0    # ULS Strength I factored tension load (kN)

    # Socket & Bearing Head Assembly (Tekla 105)
    anchorage_type: AnchorageType = AnchorageType.CYLINDRICAL_SOCKET_HEAD
    socket_head_dia_mm: float = 320.0      # External diameter of forged anchor head (mm)
    socket_head_length_mm: float = 480.0   # Length of conical wedge block socket (mm)
    bearing_plate_dia_mm: float = 520.0    # Circular or square bearing plate width (mm)
    bearing_plate_thk_mm: float = 55.0     # Bearing plate thickness (mm)
    has_spherical_washer: bool = True      # Spherical seat allowing 1-3 deg alignment tolerance
    guide_pipe_dia_mm: float = 240.0       # Transition steel guide pipe embedded in tower/deck (mm)
    guide_pipe_length_mm: float = 1800.0   # Embedded length of guide pipe (mm)
    hdpe_stay_pipe_dia_mm: float = 200.0   # External aerodynamic co-extruded HDPE duct (mm)

    # Internal Vibration Damper
    has_neoprene_damper: bool = True       # High-damping elastomeric ring inside guide pipe
    damper_thickness_mm: float = 35.0      # Radial thickness of elastomer ring (mm)
    damper_length_mm: float = 250.0        # Axial contact length of damper (mm)

    # Pin & Clevis Fork Options (Tekla 205)
    pin_dia_mm: float = 110.0              # High-strength clevis hinge pin diameter (mm)
    pin_steel_grade: str = "42CrMo4 / AISI 4140 Quenched & Tempered"
    pin_yield_mpa: float = 650.0
    gusset_plate_thk_mm: float = 40.0      # Deck anchor box central gusset thickness (mm)
    clevis_ear_thk_mm: float = 30.0        # Clevis fork twin ear thickness (mm)


@dataclass
class CableStayDesignReport:
    """Comprehensive PTI / fib / AASHTO capacity and stay mechanics report."""
    parameters: CableStayParameters
    total_steel_area_mm2: float
    cable_unit_weight_kg_m: float
    total_cable_weight_kg: float

    # Tensile Capacity Verification (PTI DC35.1)
    breaking_capacity_guts_kn: float       # Guaranteed Ultimate Tensile Strength (GUTS)
    allowable_service_tension_kn: float    # PTI service limit = 0.45 * GUTS
    service_tension_ratio: float
    allowable_uls_tension_kn: float        # PTI ULS limit = 0.65 * GUTS
    uls_tension_ratio: float

    # Ernst Equivalent Modulus & Cable Sag
    ernst_equivalent_modulus_gpa: float    # Apparent stiffness accounting for catenary sag
    elastic_elongation_mm: float           # Elongation under working tension delta_L

    # Anchorage Stresses
    bearing_stress_mpa: float
    bearing_stress_limit_mpa: float
    bearing_ok: bool
    pin_shear_stress_mpa: float
    pin_shear_capacity_mpa: float
    pin_ok: bool

    is_overall_ok: bool
    status_summary: str
    design_notes: List[str] = field(default_factory=list)


class CableStayEngine:
    """
    Parametric calculation and CAD primitive generation engine for Bridge Cable Stays & Anchorages.
    """

    @classmethod
    def calculate_design(cls, params: CableStayParameters) -> CableStayDesignReport:
        """
        Calculates total steel area, GUTS breaking strength, PTI service/ULS utilization ratios,
        Ernst equivalent modulus under catenary sag, cable stretch, and anchorage bearing/pin stresses.
        """
        n_strands = max(1, params.num_strands)
        a_strand = max(50.0, params.strand_area_mm2)
        tot_area = n_strands * a_strand  # mm2

        # Unit weight (kg/m)
        rho_steel = params.steel_density_kg_m3 * 1e-9  # kg/mm3
        unit_wt_steel = tot_area * 1000.0 * rho_steel  # kg/m
        # Add 15% for HDPE duct, wax/grease corrosion protection, and helical ribbing
        total_unit_wt = unit_wt_steel * 1.15
        L_m = max(5.0, params.cable_length_m)
        total_cable_wt = total_unit_wt * L_m

        # 1. Tensile Capacity per PTI DC35.1 / fib Bulletin 89
        fpu = max(1000.0, params.tensile_strength_mpa)
        guts_kn = (tot_area * fpu) * 1e-3  # Guaranteed Ultimate Tensile Strength (kN)

        # PTI Safety Factors:
        # Service I: T_serv <= 0.45 * GUTS
        # ULS Strength I: T_uls <= 0.65 * GUTS
        t_serv_allow_kn = 0.45 * guts_kn
        t_uls_allow_kn = 0.65 * guts_kn

        serv_ratio = round(params.working_tension_kn / max(1.0, t_serv_allow_kn), 3)
        uls_ratio = round(params.ultimate_tension_kn / max(1.0, t_uls_allow_kn), 3)

        # 2. Ernst Apparent Modulus Accounting for Catenary Sag
        # E_eq = E / [1 + (w * L_horiz)^2 * E / (12 * sigma^3)]
        theta_rad = math.radians(params.stay_angle_deg)
        l_horiz = L_m * math.cos(theta_rad)
        sigma_working_mpa = (params.working_tension_kn * 1000.0) / tot_area  # N/mm2 = MPa

        # Weight density in N/mm3: gamma = (total_unit_wt * 9.80665) / (tot_area * 1000)
        gamma_n_mm3 = (total_unit_wt * 9.80665) / (tot_area * 1000.0)  # N/mm3
        e_stay_mpa = params.modulus_gpa * 1000.0

        # Sag stiffness reduction factor: (gamma * l_horiz)^2 * E / (12 * sigma^3)
        l_horiz_mm = l_horiz * 1000.0
        sag_factor = ((gamma_n_mm3 * l_horiz_mm)**2 * e_stay_mpa) / (12.0 * (sigma_working_mpa**3))
        e_eq_mpa = e_stay_mpa / (1.0 + sag_factor)
        e_eq_gpa = round(e_eq_mpa * 1e-3, 1)

        # Cable elastic elongation under working tension: delta_L = T * L / (A * E_eq)
        delta_l_mm = round((params.working_tension_kn * 1000.0 * (L_m * 1000.0)) / (tot_area * e_eq_mpa), 1)

        # 3. Anchorage Bearing Stresses on Concrete Pylon/Deck
        # Bearing area under circular/square plate minus guide pipe hole
        d_plate = params.bearing_plate_dia_mm
        d_hole = params.guide_pipe_dia_mm
        a_bearing_net = (math.pi * (d_plate**2 - d_hole**2)) / 4.0  # mm2
        # Applied ULS compressive bearing stress
        sigma_bearing_mpa = (params.ultimate_tension_kn * 1000.0) / max(1.0, a_bearing_net)
        # Concrete bearing strength: f_ck = 50 MPa, allowable f_b ~ 0.85 * f_cd * 1.5 ~ 35 MPa
        sigma_b_limit = 38.0  # MPa (confined concrete bearing zone with burst reinforcement)
        bearing_ok = sigma_bearing_mpa <= sigma_b_limit

        # 4. Clevis Pin Shear Check (if fork anchorage)
        d_pin = params.pin_dia_mm
        a_pin = math.pi * (d_pin**2) / 4.0
        # Double shear on pin: tau = T_uls / (2 * A_pin)
        tau_pin_mpa = (params.ultimate_tension_kn * 1000.0) / (2.0 * a_pin)
        tau_pin_cap = (0.58 * params.pin_yield_mpa) / 1.10  # MPa
        pin_ok = tau_pin_mpa <= tau_pin_cap

        is_overall_ok = (
            serv_ratio <= 1.0 and
            uls_ratio <= 1.0 and
            bearing_ok and
            pin_ok
        )

        notes = [
            f"Cable Stay: {params.name} ({params.strand_type.value}), L = {L_m:.1f} m @ {params.stay_angle_deg:.1f}\u00b0.",
            f"Bundle: {n_strands}x strands ({tot_area:.0f} mm2 steel, unit weight: {total_unit_wt:.1f} kg/m).",
            f"Breaking strength (GUTS): {guts_kn:.0f} kN.",
            f"Service Tension: {params.working_tension_kn:.0f} kN vs PTI limit {t_serv_allow_kn:.0f} kN (Util: {serv_ratio*100:.1f}%).",
            f"ULS Tension: {params.ultimate_tension_kn:.0f} kN vs limit {t_uls_allow_kn:.0f} kN (Util: {uls_ratio*100:.1f}%).",
            f"Apparent Modulus (Ernst sag): {e_eq_gpa:.1f} GPa (Elongation: {delta_l_mm:.1f} mm).",
            f"Anchorage bearing stress: {sigma_bearing_mpa:.1f} MPa vs limit {sigma_b_limit:.1f} MPa ({'PASS' if bearing_ok else 'FAIL'}).",
            f"Pin double shear: {tau_pin_mpa:.1f} MPa vs cap {tau_pin_cap:.1f} MPa ({'PASS' if pin_ok else 'FAIL'})."
        ]

        status_txt = "ADEQUATE (PASS)" if is_overall_ok else "OVERSTRESSED (PTI CRITERIA EXCEEDED)"

        return CableStayDesignReport(
            parameters=params,
            total_steel_area_mm2=tot_area,
            cable_unit_weight_kg_m=round(total_unit_wt, 2),
            total_cable_weight_kg=round(total_cable_wt, 1),
            breaking_capacity_guts_kn=round(guts_kn, 1),
            allowable_service_tension_kn=round(t_serv_allow_kn, 1),
            service_tension_ratio=serv_ratio,
            allowable_uls_tension_kn=round(t_uls_allow_kn, 1),
            uls_tension_ratio=uls_ratio,
            ernst_equivalent_modulus_gpa=e_eq_gpa,
            elastic_elongation_mm=delta_l_mm,
            bearing_stress_mpa=round(sigma_bearing_mpa, 2),
            bearing_stress_limit_mpa=round(sigma_b_limit, 2),
            bearing_ok=bearing_ok,
            pin_shear_stress_mpa=round(tau_pin_mpa, 2),
            pin_shear_capacity_mpa=round(tau_pin_cap, 2),
            pin_ok=pin_ok,
            is_overall_ok=is_overall_ok,
            status_summary=status_txt,
            design_notes=notes
        )

    @classmethod
    def generate_scene_elements(cls, params: CableStayParameters) -> List[Dict[str, Any]]:
        """
        Generates 3D/2D CAD primitives representing the stay cable duct, socket head,
        spherical washer, guide pipe, elastomeric damper ring, and clevis fork / pin.
        """
        elements: List[Dict[str, Any]] = []

        theta = math.radians(params.stay_angle_deg)
        cos_t = math.cos(theta)
        sin_t = math.sin(theta)
        L = params.cable_length_m * 1000.0

        # Working points: (0, 0, 0) at deck anchor to (L*cos_t, 0, L*sin_t) at pylon
        top_x = L * cos_t
        top_z = L * sin_t

        # 1. Stay Cable Outer HDPE Duct
        elements.append({
            "part": "STAY_CABLE_DUCT",
            "type": "CABLE_PIPE",
            "x1": 0.0, "z1": 0.0,
            "x2": top_x, "z2": top_z,
            "diameter": params.hdpe_stay_pipe_dia_mm,
            "color": "#E5E7EB"
        })

        # 2. Bottom Deck Anchorage: Guide Pipe
        elements.append({
            "part": "DECK_GUIDE_PIPE",
            "type": "GUIDE_PIPE",
            "x": 0.0, "z": 0.0,
            "length": params.guide_pipe_length_mm,
            "dia": params.guide_pipe_dia_mm,
            "angle_deg": params.stay_angle_deg,
            "color": "#4B5563"
        })

        # 3. Neoprene Vibration Damper
        if params.has_neoprene_damper:
            elements.append({
                "part": "INTERNAL_NEOPRENE_DAMPER",
                "type": "DAMPER_RING",
                "x": params.guide_pipe_length_mm * 0.4 * cos_t,
                "z": params.guide_pipe_length_mm * 0.4 * sin_t,
                "thickness": params.damper_thickness_mm,
                "length": params.damper_length_mm,
                "color": "#10B981"
            })

        # 4. Socket Anchor Head & Spherical Washer
        elements.append({
            "part": "DECK_SOCKET_HEAD",
            "type": "FORGED_SOCKET",
            "x": 0.0, "z": 0.0,
            "diameter": params.socket_head_dia_mm,
            "length": params.socket_head_length_mm,
            "has_spherical_seat": params.has_spherical_washer,
            "color": "#D97706"
        })

        # 5. Heavy Bearing Plate
        elements.append({
            "part": "DECK_BEARING_PLATE",
            "type": "BEARING_PLATE",
            "x": 0.0, "z": 0.0,
            "size": params.bearing_plate_dia_mm,
            "thickness": params.bearing_plate_thk_mm,
            "color": "#9CA3AF"
        })

        # 6. Top Pylon Anchor Head Assembly
        elements.append({
            "part": "PYLON_SOCKET_HEAD",
            "type": "FORGED_SOCKET",
            "x": top_x, "z": top_z,
            "diameter": params.socket_head_dia_mm,
            "length": params.socket_head_length_mm,
            "color": "#D97706"
        })

        # 7. Clevis Fork & Pin (if fork connection)
        if params.anchorage_type == AnchorageType.TENSION_FORK_CLEVIS:
            elements.append({
                "part": "CLEVIS_FORK_PIN",
                "type": "CLEVIS_PIN_JOINT",
                "pin_dia": params.pin_dia_mm,
                "gusset_thk": params.gusset_plate_thk_mm,
                "ear_thk": params.clevis_ear_thk_mm,
                "color": "#EF4444"
            })

        return elements
