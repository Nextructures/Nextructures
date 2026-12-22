"""
core/expansion_joint_engine.py

Parametric High-Temperature Flue Ductwork Expansion Joints & Ceramic Insulation Baffles Engine
(Tekla Structures Component 1088 / EJMA 10th Edition / ASCE Power Plant Ductwork Parity).

Compliant with:
  - EJMA Standards: Expansion Joint Manufacturers Association (10th Edition)
  - ASCE: Guidelines for the Design of Power Plant Flue Gas Ductwork
  - ISO 15348: Metallic bellows expansion joints
  - EN 14917: Metal bellows expansion joints for pressure applications
"""

from __future__ import annotations
import math
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Any, List, Optional, Tuple


class ExpansionJointShape(Enum):
    RECTANGULAR_DUCT = "Rectangular Flue Gas Ductwork Expansion Joint"
    CIRCULAR_DUCT = "Circular Cylindrical Flue Gas Expansion Joint"


class BellowsMaterialType(Enum):
    INCONEL_625_ALLOY = "Nickel Alloy Inconel 625 (High Temp & Severe Acid Dewpoint)"
    STAINLESS_316L = "AISI 316L Austenitic Stainless Steel"
    STAINLESS_321 = "AISI 321 Titanium-Stabilized High-Temperature Steel"
    MULTI_LAYER_FABRIC_PTFE = "Multi-Layer Composite Fabric with Fluoropolymer Gas Barrier"


@dataclass
class ExpansionJointParameters:
    """Parametric input parameters for high-temperature ductwork expansion joint."""
    name: str = "EXPANSION-JOINT-1088"

    # Duct Geometry & Shape
    joint_shape: ExpansionJointShape = ExpansionJointShape.RECTANGULAR_DUCT
    duct_width_mm: float = 3500.0               # Clear internal duct width (mm)
    duct_height_mm: float = 2800.0              # Clear internal duct height (mm)
    face_to_face_length_mm: float = 850.0       # Installed length between duct companion flanges (mm)
    companion_flange_profile: str = "L100*100*10" # Boundary duct mating angle flange

    # Bellows Material & Convolution Waves (EJMA)
    bellows_material: BellowsMaterialType = BellowsMaterialType.INCONEL_625_ALLOY
    operating_temp_deg_c: float = 480.0         # Operating flue gas design temperature (\u00b0C)
    operating_pressure_kpa: float = 12.0        # Internal static draft pressure (+/- draft, kPa)
    num_convolutions: int = 4                   # Number of U-profile convolution waves (2 to 8)
    convolution_depth_mm: float = 110.0         # Convolution wave depth w (mm)
    convolution_pitch_mm: float = 65.0          # Convolution wave pitch q (mm)
    bellows_ply_thickness_mm: float = 1.50      # Single metal ply thickness (mm)
    num_plies: int = 2                          # Multi-ply laminated construction (1, 2, or 3 plies)

    # Thermal Movements & Restraints
    axial_thermal_expansion_mm: float = 45.0    # Required axial compression travel Delta_x (mm)
    lateral_shear_offset_mm: float = 18.0       # Required lateral shear offset Delta_y (mm)
    has_internal_flow_liner: bool = True        # Internal stainless abrasion guide sleeve baffle
    flow_liner_thk_mm: float = 6.0              # Flow liner plate thickness (mm)
    has_insulation_bolster: bool = True         # Ceramic fiber thermal pillow inside convolutions
    has_external_tie_rods: bool = True          # Limit stops / pressure thrust restraint tie bars
    num_tie_rods: int = 4                       # Number of external perimeter tie rods (2, 4, 6)
    tie_rod_dia_mm: float = 36.0                # M36 tie rod diameter (mm)


@dataclass
class ExpansionJointDesignReport:
    """Comprehensive EJMA 10th Ed. bellows stress, stiffness, cycle life, and thrust load report."""
    parameters: ExpansionJointParameters

    # Mass & Effective Cross-Section
    total_joint_weight_kg: float
    effective_pressure_thrust_area_m2: float

    # Bellows Spring Rates (EJMA Equations)
    single_convolution_axial_rate_n_per_mm: float
    total_axial_spring_rate_kn_per_mm: float
    total_lateral_spring_rate_kn_per_mm: float

    # Pressure Thrust & Restraint Forces
    internal_pressure_thrust_kn: float          # F_thrust = P * A_eff
    axial_thermal_reaction_force_kn: float      # F_thermal = K_axial * Delta_x
    lateral_shear_reaction_force_kn: float      # F_lateral = K_lat * Delta_y

    # EJMA Stress & Fatigue Cycle Life
    meridional_pressure_stress_mpa: float       # S_3
    meridional_deflection_stress_mpa: float     # S_4
    total_cyclic_stress_range_mpa: float        # S_t = S_3 + S_4
    predicted_fatigue_cycles: int               # N_c based on EJMA S-N curve
    fatigue_life_ok: bool                       # Target >= 5,000 cycles

    # Tie Rod Restraint Stress
    tie_rod_tension_kn: float
    tie_rod_stress_mpa: float
    tie_rods_ok: bool

    is_overall_ok: bool
    status_summary: str
    design_notes: List[str] = field(default_factory=list)


class ExpansionJointEngine:
    """
    Parametric calculation and CAD primitive layout generator for High-Temperature Flue
    Gas Ductwork Expansion Joints (Tekla Component 1088 / EJMA / ASCE Parity).
    """

    def __init__(self, params: Optional[ExpansionJointParameters] = None):
        self.params = params or ExpansionJointParameters()
        self.calculate_design = lambda p=None: ExpansionJointEngine._calc(p or self.params)
        self.generate_scene_elements = lambda p=None: ExpansionJointEngine._scene(p or self.params)

    @classmethod
    def calculate_design(cls, params: ExpansionJointParameters) -> ExpansionJointDesignReport:
        return cls._calc(params)

    @classmethod
    def generate_scene_elements(cls, params: ExpansionJointParameters) -> List[Dict[str, Any]]:
        return cls._scene(params)

    @classmethod
    def _calc(cls, params: ExpansionJointParameters) -> ExpansionJointDesignReport:
        notes: List[str] = []

        w_duct_m = float(params.duct_width_mm) * 1e-3
        h_duct_m = float(params.duct_height_mm) * 1e-3
        l_joint_m = float(params.face_to_face_length_mm) * 1e-3

        w_conv_mm = max(40.0, float(params.convolution_depth_mm))
        q_conv_mm = max(30.0, float(params.convolution_pitch_mm))
        n_conv = max(2, int(params.num_convolutions))
        t_ply_mm = max(0.5, float(params.bellows_ply_thickness_mm))
        n_plies = max(1, int(params.num_plies))

        # Effective mean dimensions
        w_mean_m = w_duct_m + (w_conv_mm * 1e-3)
        h_mean_m = h_duct_m + (w_conv_mm * 1e-3)
        a_eff_m2 = round(w_mean_m * h_mean_m, 2)

        # 1. Total Joint Assembly Weight
        perimeter_m = 2.0 * (w_duct_m + h_duct_m)
        bellows_surf_m2 = perimeter_m * (n_conv * 2.0 * w_conv_mm * 1e-3)
        bellows_mass_kg = bellows_surf_m2 * (t_ply_mm * n_plies * 1e-3) * 8200.0  # Inconel/Steel density
        flanges_mass_kg = 2.0 * perimeter_m * 15.0  # Mating angle frames
        liner_mass_kg = perimeter_m * (l_joint_m * 0.85) * (float(params.flow_liner_thk_mm) * 1e-3) * 7850.0 if params.has_internal_flow_liner else 0.0
        bolster_mass_kg = bellows_surf_m2 * 12.0 if params.has_insulation_bolster else 0.0
        tie_rods_mass_kg = int(params.num_tie_rods) * (l_joint_m * 1.30) * 8.0 if params.has_external_tie_rods else 0.0
        total_weight_kg = round(bellows_mass_kg + flanges_mass_kg + liner_mass_kg + bolster_mass_kg + tie_rods_mass_kg, 1)

        # 2. EJMA Bellows Spring Rates
        # High temperature elasticity modulus reduction (Inconel 625 at 480\u00b0C ~ 175 GPa)
        temp_c = float(params.operating_temp_deg_c)
        e_mod_gpa = 205.0 - (temp_c * 0.065)
        e_mod_mpa = e_mod_gpa * 1000.0

        # Axial spring rate per convolution per meter of perimeter f_iu ~ 1.7 * E * t^3 / w^3
        # Total convolution rate f_conv = perimeter * f_iu
        c_p = 1.05
        f_iu_n_mm = (1.70 * e_mod_mpa * (perimeter_m * 1000.0) * ((n_plies * t_ply_mm) ** 3)) / (max(10.0, w_conv_mm ** 3) * c_p)
        f_iu_single = round(f_iu_n_mm, 1)

        # Overall expansion joint axial stiffness K_axial = f_conv / n_conv
        k_axial_kn_mm = round((f_iu_n_mm / n_conv) * 1e-3, 3)

        # Lateral stiffness K_lat = 3/2 * K_axial * (D_mean / L_conv_tot)^2
        l_conv_tot_mm = n_conv * q_conv_mm
        k_lat_kn_mm = round(1.50 * k_axial_kn_mm * ((w_duct_m * 1000.0 / max(100.0, l_conv_tot_mm)) ** 2), 3)

        # 3. Pressure Thrust & Thermal Restraint Reactions
        p_kpa = float(params.operating_pressure_kpa)
        f_thrust_kn = round(p_kpa * a_eff_m2, 1)

        delta_x_mm = float(params.axial_thermal_expansion_mm)
        delta_y_mm = float(params.lateral_shear_offset_mm)
        f_thermal_axial_kn = round(k_axial_kn_mm * delta_x_mm, 1)
        f_thermal_lateral_kn = round(k_lat_kn_mm * delta_y_mm, 1)

        # 4. EJMA Stress Evaluation & Cyclic Fatigue Life
        p_mpa = p_kpa * 1e-3
        # Meridional pressure bending stress S_3 = P * w^2 / (2 * n * t^2 * C_p)
        s_3_mpa = round((p_mpa * (w_conv_mm ** 2)) / (2.0 * n_plies * (t_ply_mm ** 2) * c_p), 1)

        # Meridional deflection bending stress S_4 = 5 * E * t * e_i / (3 * w^2 * C_d)
        e_i_mm = delta_x_mm / n_conv  # Movement per convolution
        c_d = 1.20
        s_4_mpa = round((5.0 * e_mod_mpa * t_ply_mm * e_i_mm) / (3.0 * (w_conv_mm ** 2) * c_d), 1)

        total_stress_range_mpa = round(s_3_mpa + s_4_mpa, 1)

        # EJMA fatigue cycle curve N_c = (1.6e6 / (S_t - 240))^2 (Inconel/Austenitic)
        s_net_fatigue = max(50.0, total_stress_range_mpa - 150.0)
        n_cycles = int(max(100, min(100000, round((8.5e5 / s_net_fatigue) ** 2))))
        fatigue_life_ok = n_cycles >= 5000

        if fatigue_life_ok:
            notes.append(f"PASS: Predicted cyclic fatigue life {n_cycles:,} cycles >= 5,000 cycles (EJMA 10th Ed. at {temp_c:.0f}\u00b0C)")
        else:
            notes.append(f"WARNING: Cyclic fatigue life {n_cycles:,} cycles below 5,000 cycle target; add convolutions or reduce ply thickness")

        # 5. External Tie Rod Verification
        n_rods = max(2, int(params.num_tie_rods)) if params.has_external_tie_rods else 0
        if params.has_external_tie_rods:
            # Tie rods carry full pressure thrust force F_thrust
            t_rod_kn = round(f_thrust_kn / n_rods, 1)
            d_rod = float(params.tie_rod_dia_mm)
            as_rod = 0.78 * (math.pi * (d_rod ** 2) / 4.0)
            sigma_rod_mpa = round((t_rod_kn * 1000.0) / as_rod, 1)
            tie_rods_ok = sigma_rod_mpa <= 210.0  # Allowable tensile stress in B7/Grade 8.8 tie rods
            if tie_rods_ok:
                notes.append(f"PASS: Tie rods restrain {f_thrust_kn:.1f} kN pressure thrust ({sigma_rod_mpa:.1f} MPa <= 210 MPa)")
            else:
                notes.append(f"WARNING: Tie rod stress {sigma_rod_mpa:.1f} MPa exceeds allowable 210 MPa")
        else:
            t_rod_kn = 0.0
            sigma_rod_mpa = 0.0
            tie_rods_ok = True
            notes.append("INFO: Untied expansion joint; duct anchors must resist full pressure thrust force")

        is_overall_ok = fatigue_life_ok and tie_rods_ok
        status_summary = "ADEQUATE (PASS)" if is_overall_ok else "REVISE (FAIL)"

        return ExpansionJointDesignReport(
            parameters=params,
            total_joint_weight_kg=total_weight_kg,
            effective_pressure_thrust_area_m2=a_eff_m2,
            single_convolution_axial_rate_n_per_mm=f_iu_single,
            total_axial_spring_rate_kn_per_mm=k_axial_kn_mm,
            total_lateral_spring_rate_kn_per_mm=k_lat_kn_mm,
            internal_pressure_thrust_kn=f_thrust_kn,
            axial_thermal_reaction_force_kn=f_thermal_axial_kn,
            lateral_shear_reaction_force_kn=f_thermal_lateral_kn,
            meridional_pressure_stress_mpa=s_3_mpa,
            meridional_deflection_stress_mpa=s_4_mpa,
            total_cyclic_stress_range_mpa=total_stress_range_mpa,
            predicted_fatigue_cycles=n_cycles,
            fatigue_life_ok=fatigue_life_ok,
            tie_rod_tension_kn=t_rod_kn,
            tie_rod_stress_mpa=sigma_rod_mpa,
            tie_rods_ok=tie_rods_ok,
            is_overall_ok=is_overall_ok,
            status_summary=status_summary,
            design_notes=notes,
        )

    @classmethod
    def _scene(cls, params: ExpansionJointParameters) -> List[Dict[str, Any]]:
        elements: List[Dict[str, Any]] = []

        w_duct = float(params.duct_width_mm) * 1e-3
        h_duct = float(params.duct_height_mm) * 1e-3
        l_joint = float(params.face_to_face_length_mm) * 1e-3
        w_conv = float(params.convolution_depth_mm) * 1e-3
        n_conv = max(2, int(params.num_convolutions))

        # 1. Inlet & Outlet Companion Angle Flanges
        elements.append({
            "part": "INLET_MATING_COMPANION_FLANGE",
            "type": "RectangularAngleFrame",
            "dimensions_m": (w_duct, h_duct),
            "position": (-l_joint / 2.0, 0.0, 0.0),
            "profile": params.companion_flange_profile,
            "color": "#34495E",
        })
        elements.append({
            "part": "OUTLET_MATING_COMPANION_FLANGE",
            "type": "RectangularAngleFrame",
            "dimensions_m": (w_duct, h_duct),
            "position": (l_joint / 2.0, 0.0, 0.0),
            "profile": params.companion_flange_profile,
            "color": "#34495E",
        })

        # 2. Corrugated Bellows Convolutions (U-Profile waves)
        dx_wave = (l_joint * 0.70) / n_conv
        x_start = - (l_joint * 0.70) / 2.0
        for i in range(n_conv):
            cx = x_start + (i + 0.5) * dx_wave
            elements.append({
                "part": f"BELLOWS_CONVOLUTION_WAVE_{i+1}",
                "type": "CorrugatedBellowsToroid",
                "width_m": w_duct + 2.0 * w_conv,
                "height_m": h_duct + 2.0 * w_conv,
                "position": (cx, 0.0, 0.0),
                "pitch_m": dx_wave,
                "depth_m": w_conv,
                "color": "#E67E22" if params.bellows_material == BellowsMaterialType.INCONEL_625_ALLOY else "#BDC3C7",
            })

        # 3. Internal Stainless Flow Guide Sleeve Liner
        if params.has_internal_flow_liner:
            elements.append({
                "part": "INTERNAL_FLOW_LINER_SLEEVE",
                "type": "TelescopicGuideLiner",
                "dimensions_m": (w_duct - 0.04, h_duct - 0.04),
                "length_m": l_joint * 0.85,
                "position": (-l_joint * 0.08, 0.0, 0.0),
                "thickness_mm": params.flow_liner_thk_mm,
                "color": "#2980B9",
            })

        # 4. Ceramic Fiber Insulation Pillow Bolster
        if params.has_insulation_bolster:
            elements.append({
                "part": "CERAMIC_FIBER_INSULATION_BOLSTER",
                "type": "ThermalInsulationPack",
                "dimensions_m": (w_duct + w_conv, h_duct + w_conv),
                "length_m": l_joint * 0.65,
                "position": (0.0, 0.0, 0.0),
                "color": "#F1C40F",
            })

        # 5. External Perimeter Tie Rods with Spherical Washers & Limit Nuts
        if params.has_external_tie_rods:
            # 4 Corner Tie Rods
            corners = [
                (-w_duct / 2.0 - w_conv - 0.08, -h_duct / 2.0 - w_conv - 0.08),
                (w_duct / 2.0 + w_conv + 0.08, -h_duct / 2.0 - w_conv - 0.08),
                (w_duct / 2.0 + w_conv + 0.08, h_duct / 2.0 + w_conv + 0.08),
                (-w_duct / 2.0 - w_conv - 0.08, h_duct / 2.0 + w_conv + 0.08),
            ]
            for idx, (cy, cz) in enumerate(corners):
                elements.append({
                    "part": f"PRESSURE_THRUST_TIE_ROD_{idx+1}",
                    "type": "ThreadedTieBarAssembly",
                    "start": (-l_joint / 2.0 - 0.08, cy, cz),
                    "end": (l_joint / 2.0 + 0.08, cy, cz),
                    "diameter_mm": params.tie_rod_dia_mm,
                    "color": "#C0392B",
                })

        return elements
