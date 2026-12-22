"""
OpenBIM - Subsea Flowline Jumper Spool & Tie-In Goose-Neck Swivel Flanges Engine (Tekla Component 1084)
Compliant with ASME B31.8 / API RP 1111 / ISO 13628-15 / DNV-ST-F101 / API Spec 17D.
"""

import math
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Any


class JumperConfigurationType(str, Enum):
    M_SHAPE_VERTICAL = "M_SHAPE_VERTICAL"           # Vertical M-shape jumper with goose-neck hubs
    INVERTED_U_HORIZONTAL = "INVERTED_U_HORIZONTAL"   # Inverted U expansion loop jumper
    Z_SHAPE_3D = "Z_SHAPE_3D"                       # 3D Z-offset flexible jumper spool


@dataclass
class SubseaFlowlineJumperParameters:
    """Design parameters for Subsea Flowline Jumper Spool (Component 1084)."""
    # Spool Configuration & Overall Dimensions
    configuration: JumperConfigurationType = JumperConfigurationType.M_SHAPE_VERTICAL
    span_length_m: float = 28.0                  # Distance between subsea tie-in hubs (m)
    jumper_height_m: float = 6.5                 # Elevation rise of spool bridge above mudline (m)
    offset_width_m: float = 4.0                  # Transverse expansion offset for 3D routing (m)
    bend_radius_factor: float = 5.0              # 5D smooth induction bends (R = 5 * OD)
    
    # Flowline Pipe Sizing & Metallurgy (API 5L / DNV-ST-F101)
    pipe_outer_dia_mm: float = 273.1             # 10" OD subsea production flowline (mm)
    pipe_wall_thk_mm: float = 21.4               # Heavy wall thickness (mm)
    corrosion_allowance_mm: float = 3.0          # Internal corrosion allowance (mm)
    
    # Internal & External Hydrostatic Pressures (API RP 1111)
    design_pressure_mpa: float = 34.5            # Internal design pressure (345 bar / 5,000 psi)
    water_depth_m: float = 1500.0                # Seabed water depth (m)
    seawater_density_kg_m3: float = 1025.0       # Seawater density (kg/m3)
    
    # Thermal Expansion & Process Conditions (ASME B31.8)
    design_temperature_c: float = 115.0          # Wellhead fluid operating temperature (\u00b0C)
    ambient_seawater_temp_c: float = 4.0         # Deepwater ambient temperature (\u00b0C)
    thermal_expansion_coeff: float = 1.18e-5     # Steel thermal expansion coefficient (1/\u00b0C)
    youngs_modulus_gpa: float = 207.0            # Steel elastic modulus (GPa)
    
    # Subsea Tie-In Flange Hubs & ROV Interfaces (API Spec 17D)
    hub_type: str = "Vertical Collet Connector Hub / Swivel Flange"
    hub_allowable_moment_knm: float = 320.0      # Rated moment capacity of subsea tree hub (kNm)
    num_rov_grab_bars: int = 4                   # ROV grab bars for subsea manipulator intervention
    viv_suppression_coverage_percent: float = 60.0 # Helical strakes coverage against VIV shedding
    seabed_current_velocity_ms: float = 1.2      # Deepwater bottom boundary current (m/s)
    
    # Material Specification
    steel_grade: str = "API 5L X65 / DNV SAWL 450"
    yield_strength_mpa: float = 450.0            # Specified minimum yield strength SMYS (MPa)
    tensile_strength_mpa: float = 535.0          # Specified minimum tensile strength SMTS (MPa)


@dataclass
class SubseaFlowlineJumperDesignReport:
    """ASME B31.8 & API RP 1111 subsea jumper structural verification report."""
    internal_design_pressure_mpa: float
    external_hydrostatic_pressure_mpa: float
    net_burst_pressure_differential_mpa: float
    
    # Internal Pressure Hoop Stress (ASME B31.8)
    corroded_wall_thk_mm: float
    hoop_stress_mpa: float
    allowable_hoop_stress_mpa: float
    hoop_stress_utilization: float
    
    # External Hydrostatic Collapse Resistance (API RP 1111)
    collapse_resistance_pressure_mpa: float
    collapse_utilization: float
    
    # Thermal Expansion & Riser Leg Flexibility (ASME B31.8 Ch. VIII)
    temperature_differential_c: float
    free_thermal_expansion_mm: float
    thermal_bending_stress_mpa: float
    allowable_thermal_stress_mpa: float
    thermal_expansion_utilization: float
    
    # Combined Equivalent Stress (Von Mises)
    combined_von_mises_stress_mpa: float
    allowable_combined_stress_mpa: float
    combined_stress_utilization: float
    
    # Subsea Tie-In Hub Reaction Moment
    hub_reaction_moment_knm: float
    hub_moment_capacity_knm: float
    hub_moment_utilization: float
    
    # Vortex Induced Vibration (VIV) Screening (DNV-RP-F105)
    vortex_shedding_frequency_hz: float
    jumper_natural_frequency_hz: float
    reduced_velocity_vr: float
    viv_lockin_susceptible: bool
    
    # Overall Assessment
    governing_utilization: float
    design_status: str                           # "ADEQUATE" or "REINFORCEMENT_REQUIRED"
    messages: List[str] = field(default_factory=list)


class SubseaFlowlineJumperEngine:
    """Core calculation engine for Subsea Flowline Jumper Spool (Component 1084)."""

    @classmethod
    def calculate_design(cls, params: SubseaFlowlineJumperParameters) -> SubseaFlowlineJumperDesignReport:
        # 1. External Hydrostatic Seabed Pressure
        # P_ext = rho * g * h
        p_ext_mpa = (params.seawater_density_kg_m3 * 9.80665 * params.water_depth_m) / 1.0e6
        net_diff_mpa = max(0.0, params.design_pressure_mpa - p_ext_mpa)
        
        # 2. Corroded Wall & Internal Hoop Stress (ASME B31.8)
        t_corroded_mm = max(1.0, params.pipe_wall_thk_mm - params.corrosion_allowance_mm)
        d_mean_mm = params.pipe_outer_dia_mm - t_corroded_mm
        # Barlow hoop stress based on internal design pressure
        # sigma_h = P_i * D_mean / (2 * t_corroded)
        hoop_stress_mpa = (params.design_pressure_mpa * d_mean_mm) / (2.0 * t_corroded_mm)
        
        # Allowable hoop stress: F_d * SMYS (F_d = 0.72 for offshore subsea jumper spool)
        f_d = 0.72
        allowable_hoop_mpa = f_d * params.yield_strength_mpa
        util_hoop = hoop_stress_mpa / allowable_hoop_mpa if allowable_hoop_mpa > 0 else 1.0
        
        # 3. External Hydrostatic Collapse Resistance (API RP 1111 / Timoshenko)
        # Elastic collapse: P_e_col = 2 * E / (1 - nu^2) * (t / D_o)^3
        nu = 0.3
        E_mpa = params.youngs_modulus_gpa * 1000.0
        t_over_d = params.pipe_wall_thk_mm / params.pipe_outer_dia_mm
        p_elastic_col = (2.0 * E_mpa / (1.0 - nu**2)) * (t_over_d ** 3)
        # Yield collapse: P_y = 2 * fy * (t / D_o)
        p_yield_col = 2.0 * params.yield_strength_mpa * t_over_d
        # Plastic-elastic interaction collapse capacity
        # P_c = (P_e * P_y) / sqrt(P_e^2 + P_y^2)
        p_collapse_mpa = (p_elastic_col * p_yield_col) / math.sqrt(p_elastic_col**2 + p_yield_col**2)
        util_collapse = p_ext_mpa / p_collapse_mpa if p_collapse_mpa > 0 else 1.0
        
        # 4. Thermal Expansion & Jumper Leg Flexibility (ASME B31.8 Chapter VIII)
        delta_t_c = max(0.0, params.design_temperature_c - params.ambient_seawater_temp_c)
        free_expansion_mm = params.thermal_expansion_coeff * delta_t_c * (params.span_length_m * 1000.0)
        
        # Jumper flexibility: expansion absorbed by vertical riser legs (height H)
        # sigma_b = 3 * E * D_o * delta_L / H^2 (for guided cantilever / M-frame legs)
        h_mm = max(1000.0, params.jumper_height_m * 1000.0)
        # Account for bend flexibility factor (5D bends reduce stiffness)
        k_flex = 1.35 if params.configuration == JumperConfigurationType.M_SHAPE_VERTICAL else 1.15
        thermal_bend_mpa = (3.0 * E_mpa * params.pipe_outer_dia_mm * (free_expansion_mm / 2.0)) / (h_mm**2 * k_flex)
        
        # Allowable expansion stress range (ASME B31.8): S_A = f * (1.25 * S_c + 0.25 * S_h) <= 0.90 * SMYS
        allowable_thermal_mpa = 0.90 * params.yield_strength_mpa
        util_thermal = thermal_bend_mpa / allowable_thermal_mpa if allowable_thermal_mpa > 0 else 1.0
        
        # 5. Combined Von Mises Stress
        # sigma_vm = sqrt(sigma_h^2 + sigma_b^2 - sigma_h * sigma_b)
        sigma_vm_mpa = math.sqrt(hoop_stress_mpa**2 + thermal_bend_mpa**2 - hoop_stress_mpa * thermal_bend_mpa)
        allowable_vm_mpa = 0.96 * params.yield_strength_mpa
        util_vm = sigma_vm_mpa / allowable_vm_mpa if allowable_vm_mpa > 0 else 1.0
        
        # 6. Subsea Tie-In Flange Hub Reaction Moment
        # Z_pipe = pi / 4 * (D_o^4 - D_i^4) / D_o
        d_i_mm = params.pipe_outer_dia_mm - 2.0 * params.pipe_wall_thk_mm
        z_pipe_mm3 = (math.pi / 32.0) * (params.pipe_outer_dia_mm**4 - d_i_mm**4) / (params.pipe_outer_dia_mm / 2.0)
        hub_moment_knm = (thermal_bend_mpa * z_pipe_mm3) / 1.0e6
        util_hub = hub_moment_knm / params.hub_allowable_moment_knm if params.hub_allowable_moment_knm > 0 else 1.0
        
        # 7. Vortex Induced Vibration (VIV) Screening (DNV-RP-F105)
        # Strouhal vortex shedding: f_s = St * V / D_o (St ~ 0.2)
        d_m = params.pipe_outer_dia_mm / 1000.0
        strouhal = 0.20
        f_shedding_hz = (strouhal * params.seabed_current_velocity_ms) / d_m if d_m > 0 else 0.0
        
        # Approximate fundamental natural frequency of jumper span bridge
        # f_n = (pi / 2) * sqrt(E * I / (m * L^4))
        # Pipe steel cross section area & weight
        area_steel_m2 = (math.pi / 4.0) * (d_m**2 - (d_i_mm / 1000.0)**2)
        rho_steel = 7850.0 # kg/m3
        pipe_dry_mass_kg_m = area_steel_m2 * rho_steel
        # Internal fluid mass (crude oil ~ 850 kg/m3)
        fluid_mass_kg_m = (math.pi / 4.0) * (d_i_mm / 1000.0)**2 * 850.0
        # Added hydrodynamic mass (displaced seawater)
        added_mass_kg_m = (math.pi / 4.0) * d_m**2 * params.seawater_density_kg_m3
        total_m_kg_m = pipe_dry_mass_kg_m + fluid_mass_kg_m + added_mass_kg_m
        
        i_pipe_m4 = (math.pi / 64.0) * (d_m**4 - (d_i_mm / 1000.0)**4)
        l_span_m = max(5.0, params.span_length_m * 0.6) # bridge effective length
        f_natural_hz = (math.pi / 2.0) * math.sqrt((E_mpa * 1.0e6 * i_pipe_m4) / (total_m_kg_m * l_span_m**4))
        
        # Reduced velocity Vr = V / (fn * D)
        vr = params.seabed_current_velocity_ms / (f_natural_hz * d_m) if (f_natural_hz * d_m) > 0 else 0.0
        # VIV lock-in typically occurs in range 4.5 < Vr < 8.0 for bare pipe, suppressed by strakes
        strake_eff = 1.0 - (params.viv_suppression_coverage_percent / 100.0) * 0.85
        viv_lockin = (4.0 < vr < 9.0) and (strake_eff > 0.40)
        
        # Governing Utilization
        gov_util = max(util_hoop, util_collapse, util_thermal, util_vm, util_hub)
        status = "ADEQUATE" if gov_util <= 1.00 else "REINFORCEMENT_REQUIRED"
        
        messages = [
            f"Subsea Water Depth: {params.water_depth_m:.0f} m | Seabed Hydrostatic Pressure: {p_ext_mpa:.2f} MPa",
            f"ASME B31.8 Internal Hoop Stress: {hoop_stress_mpa:.1f} MPa vs Allowable {allowable_hoop_mpa:.1f} MPa (Util: {util_hoop:.2f})",
            f"API RP 1111 Seabed Hydrostatic Collapse Cap: {p_collapse_mpa:.1f} MPa (Util: {util_collapse:.2f})",
            f"Thermal Differential dT: {delta_t_c:.1f} C -> Free Expansion: {free_expansion_mm:.1f} mm (Util: {util_thermal:.2f})",
            f"Combined Von Mises Stress: {sigma_vm_mpa:.1f} MPa vs Allowable {allowable_vm_mpa:.1f} MPa (Util: {util_vm:.2f})",
            f"Tie-In Collet Hub Bending Moment: {hub_moment_knm:.1f} kNm vs Capacity {params.hub_allowable_moment_knm:.1f} kNm (Util: {util_hub:.2f})",
            f"DNV-RP-F105 VIV Reduced Velocity Vr: {vr:.2f} | Helical Strakes Coverage: {params.viv_suppression_coverage_percent:.0f}% -> Lock-In: {'ALERT' if viv_lockin else 'SUPPRESSED'}"
        ]
        
        return SubseaFlowlineJumperDesignReport(
            internal_design_pressure_mpa=params.design_pressure_mpa,
            external_hydrostatic_pressure_mpa=p_ext_mpa,
            net_burst_pressure_differential_mpa=net_diff_mpa,
            corroded_wall_thk_mm=t_corroded_mm,
            hoop_stress_mpa=hoop_stress_mpa,
            allowable_hoop_stress_mpa=allowable_hoop_mpa,
            hoop_stress_utilization=util_hoop,
            collapse_resistance_pressure_mpa=p_collapse_mpa,
            collapse_utilization=util_collapse,
            temperature_differential_c=delta_t_c,
            free_thermal_expansion_mm=free_expansion_mm,
            thermal_bending_stress_mpa=thermal_bend_mpa,
            allowable_thermal_stress_mpa=allowable_thermal_mpa,
            thermal_expansion_utilization=util_thermal,
            combined_von_mises_stress_mpa=sigma_vm_mpa,
            allowable_combined_stress_mpa=allowable_vm_mpa,
            combined_stress_utilization=util_vm,
            hub_reaction_moment_knm=hub_moment_knm,
            hub_moment_capacity_knm=params.hub_allowable_moment_knm,
            hub_moment_utilization=util_hub,
            vortex_shedding_frequency_hz=f_shedding_hz,
            jumper_natural_frequency_hz=f_natural_hz,
            reduced_velocity_vr=vr,
            viv_lockin_susceptible=viv_lockin,
            governing_utilization=gov_util,
            design_status=status,
            messages=messages
        )

    @classmethod
    def generate_subsea_flowline_jumper_geometry(cls, params: SubseaFlowlineJumperParameters) -> List[Dict[str, Any]]:
        """
        Generate 3D CAD geometry for Subsea Flowline Jumper Spool (Component 1084).
        Creates hubs, goose-necks, 5D elbows, horizontal bridge, VIV strakes, and ROV grab bars.
        """
        elements: List[Dict[str, Any]] = []
        
        span_mm = params.span_length_m * 1000.0
        h_mm = params.jumper_height_m * 1000.0
        r_bend_mm = params.bend_radius_factor * params.pipe_outer_dia_mm
        od_pipe = params.pipe_outer_dia_mm
        
        # 1. Subsea Vertical Collet Connector Hub A (Origin: 0, 0, 0)
        elements.append({
            "type": "SUBSEA_COLLET_HUB_A",
            "position": (0.0, 0.0, 0.0),
            "hub_outer_diameter": od_pipe * 2.2,
            "hub_height": 950.0,
            "swivel_flange_rating": "API 10K / Class 2500",
            "color": "#10b981"
        })
        
        # 2. Subsea Vertical Collet Connector Hub B (Span End: span_mm, 0, 0)
        elements.append({
            "type": "SUBSEA_COLLET_HUB_B",
            "position": (span_mm, 0.0, 0.0),
            "hub_outer_diameter": od_pipe * 2.2,
            "hub_height": 950.0,
            "swivel_flange_rating": "API 10K / Class 2500",
            "color": "#10b981"
        })
        
        # 3. Spool Tubular Routing (M-Shape with Vertical Legs and Goose-Neck Elbows)
        # Riser A (from Hub A up to goose-neck bend)
        elements.append({
            "type": "VERTICAL_RISER_SPOOL_A",
            "start": (0.0, 0.0, 950.0),
            "end": (0.0, 0.0, h_mm - r_bend_mm),
            "outer_diameter": od_pipe,
            "color": "#0284c7"
        })
        
        # 5D Induction Bend A (Corner turn towards span)
        elements.append({
            "type": "INDUCTION_BEND_5D_A",
            "center": (r_bend_mm, 0.0, h_mm - r_bend_mm),
            "radius": r_bend_mm,
            "bend_angle_deg": 90.0,
            "outer_diameter": od_pipe,
            "color": "#38bdf8"
        })
        
        # Horizontal Bridge Pipe Spool (Across top span)
        elements.append({
            "type": "HORIZONTAL_BRIDGE_SPOOL",
            "start": (r_bend_mm, 0.0, h_mm),
            "end": (span_mm - r_bend_mm, 0.0, h_mm),
            "outer_diameter": od_pipe,
            "color": "#0284c7"
        })
        
        # 5D Induction Bend B (Corner turn downwards to Hub B)
        elements.append({
            "type": "INDUCTION_BEND_5D_B",
            "center": (span_mm - r_bend_mm, 0.0, h_mm - r_bend_mm),
            "radius": r_bend_mm,
            "bend_angle_deg": 90.0,
            "outer_diameter": od_pipe,
            "color": "#38bdf8"
        })
        
        # Riser B (downwards to Hub B)
        elements.append({
            "type": "VERTICAL_RISER_SPOOL_B",
            "start": (span_mm, 0.0, h_mm - r_bend_mm),
            "end": (span_mm, 0.0, 950.0),
            "outer_diameter": od_pipe,
            "color": "#0284c7"
        })
        
        # 4. Helical VIV Suppression Strakes (along top bridge)
        strake_len = (span_mm - 2.0 * r_bend_mm) * (params.viv_suppression_coverage_percent / 100.0)
        strake_start_x = r_bend_mm + (span_mm - 2.0 * r_bend_mm - strake_len) / 2.0
        elements.append({
            "type": "VIV_HELICAL_STRAKES_SECTION",
            "start": (strake_start_x, 0.0, h_mm),
            "end": (strake_start_x + strake_len, 0.0, h_mm),
            "fin_height_mm": 0.15 * od_pipe,
            "strake_pitch_mm": 16.0 * od_pipe,
            "coverage_percent": params.viv_suppression_coverage_percent,
            "color": "#eab308"
        })
        
        # 5. ROV Grab Bars & Handling Handles (API Spec 17D / ISO 13628-8)
        num_bars = max(2, params.num_rov_grab_bars)
        for i in range(num_bars):
            frac = (i + 1) / float(num_bars + 1)
            gx = r_bend_mm + frac * (span_mm - 2.0 * r_bend_mm)
            elements.append({
                "type": "ROV_GRAB_BAR_INTERFACE",
                "index": i + 1,
                "position": (gx, 0.0, h_mm + 250.0),
                "handle_diameter": 38.1, # 1.5" standard ROV grab bar
                "handle_length": 600.0,
                "color": "#f97316"
            })
            
        # 6. Mudline Landing Alignment Guide Funnels at Base
        elements.append({
            "type": "MUDLINE_ALIGNMENT_PIN_A",
            "position": (0.0, 0.0, -300.0),
            "pin_diameter": 150.0,
            "color": "#64748b"
        })
        elements.append({
            "type": "MUDLINE_ALIGNMENT_PIN_B",
            "position": (span_mm, 0.0, -300.0),
            "pin_diameter": 150.0,
            "color": "#64748b"
        })

        return elements

    generate_scene_elements = generate_subsea_flowline_jumper_geometry
