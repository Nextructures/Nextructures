"""
core/subsea_flowline_collet_spool_engine.py

Design and 3D modeling engine for Subsea Pipeline Tie-In Flowline Goose-Neck Swivel Spool
& Collet Hub Termination (Tekla Component 1078).
Compliant with ASME B31.8 Chapter VIII, API RP 1111, ISO 13628-15, and DNV-ST-F101 / DNV-RP-F105.
"""

import math
from dataclasses import dataclass
from enum import Enum
from typing import List, Dict, Any, Tuple, Optional


class SpoolGeometryType(str, Enum):
    GOOSE_NECK_M_SHAPE = "GOOSE_NECK_M_SHAPE"     # 3D Goose-Neck with M-expansion loop
    GOOSE_NECK_Z_SHAPE = "GOOSE_NECK_Z_SHAPE"     # 3D Goose-Neck with Z-expansion offset
    VERTICAL_JUMPER_U = "VERTICAL_JUMPER_U"       # Inverted U-jumper with dual vertical collet hubs


class ColletConnectorSize(str, Enum):
    COLLET_HUB_10_INCH = "COLLET_HUB_10_INCH"     # 10" Collet Hub (API Spec 17D)
    COLLET_HUB_12_INCH = "COLLET_HUB_12_INCH"     # 12" Collet Hub (API Spec 17D)
    COLLET_HUB_16_INCH = "COLLET_HUB_16_INCH"     # 16" Collet Hub (API Spec 17D)
    COLLET_HUB_20_INCH = "COLLET_HUB_20_INCH"     # 20" Collet Hub (API Spec 17D)


@dataclass
class SubseaFlowlineColletSpoolParameters:
    """Design parameters for Subsea Flowline Collet Spool (Component 1078)."""
    # Spool Configuration
    spool_type: SpoolGeometryType = SpoolGeometryType.GOOSE_NECK_M_SHAPE
    hub_size: ColletConnectorSize = ColletConnectorSize.COLLET_HUB_16_INCH
    
    # Pipe Spool Dimensions
    nominal_pipe_od_mm: float = 406.4             # 16" Outer diameter (mm)
    pipe_wall_thk_mm: float = 28.0                # Nominal wall thickness (mm)
    corrosion_allowance_mm: float = 3.0           # Corrosion allowance (mm)
    main_span_length_m: float = 24.0              # Main horizontal expansion run (m)
    offset_leg_length_m: float = 8.5              # Offset expansion leg length (m)
    gooseneck_height_m: float = 3.8               # Vertical riser / goose-neck rise (m)
    bend_radius_factor: float = 5.0               # 5D induction bend radius multiplier
    
    # Operating & Deepwater Environmental Conditions
    water_depth_m: float = 1800.0                 # Sea water depth (m)
    design_pressure_mpa: float = 32.0             # Internal design pressure (320 bar / 32 MPa)
    operating_temp_c: float = 85.0                # Flowline operating temperature (\u00b0C)
    ambient_sea_temp_c: float = 4.0               # Deepwater ambient temperature (\u00b0C)
    bottom_current_speed_ms: float = 0.85         # Seabed cross-current speed for VIV (m/s)
    
    # Collet Hub & Termination Details
    hub_outer_dia_mm: float = 680.0               # Collet hub outer profile diameter (mm)
    funnel_outer_dia_mm: float = 920.0            # Guide funnel outer diameter (mm)
    collet_locking_fingers: int = 12              # Number of segmented locking fingers
    has_swivel_flange: bool = True                # Rotating swivel flange assembly included
    swivel_bolt_size_mm: float = 42.0             # M42 stud bolts
    swivel_bolt_count: int = 16                   # Number of swivel studs
    has_anode_bracelets: bool = True              # Sacrificial zinc anode bracelets
    has_rov_handle: bool = True                   # Standard ROV grab handle bar
    
    # Material Specification
    steel_grade: str = "API 5L X65 / DNV SAWL 450"
    yield_strength_mpa: float = 450.0             # Material yield strength fy (MPa)
    youngs_modulus_gpa: float = 207.0             # Young's modulus E (GPa)
    thermal_expansion_coeff: float = 1.17e-5      # Coefficient of thermal expansion (1/\u00b0C)
    poisson_ratio: float = 0.30                   # Poisson's ratio


@dataclass
class SubseaFlowlineColletSpoolReport:
    """Engineering calculation results and code checks."""
    external_hydrostatic_pressure_mpa: float
    net_burst_pressure_mpa: float
    required_burst_wall_mm: float
    actual_corroded_wall_mm: float
    burst_utilization: float
    
    collapse_resistance_mpa: float
    collapse_utilization: float
    
    thermal_expansion_stroke_mm: float
    hub_bending_moment_knm: float
    hub_bending_stress_mpa: float
    allowable_hub_stress_mpa: float
    hub_stress_utilization: float
    
    collet_separation_force_kn: float
    collet_clamp_preload_kn: float
    
    swivel_bolt_tension_stress_mpa: float
    allowable_swivel_bolt_stress_mpa: float
    swivel_bolt_utilization: float
    
    vortex_shedding_frequency_hz: float
    spool_natural_frequency_hz: float
    reduced_velocity_vr: float
    viv_lockin_safe: bool
    
    is_adequate: bool
    status_summary: str


class SubseaFlowlineColletSpoolEngine:
    """
    Subsea Pipeline Tie-In Flowline Goose-Neck Swivel Spool & Collet Hub (Tekla Component 1078).
    Performs deepwater pressure containment, collapse, thermal flexibility, hub stress,
    swivel flange integrity, and VIV vortex shedding screening.
    """

    def __init__(self, params: Optional[SubseaFlowlineColletSpoolParameters] = None):
        self.params = params or SubseaFlowlineColletSpoolParameters()

    def calculate(self, params: Optional[SubseaFlowlineColletSpoolParameters] = None) -> SubseaFlowlineColletSpoolReport:
        p = params or self.params
        
        # 1. Deepwater External Hydrostatic Pressure Netting (DNV-ST-F101 / API RP 1111)
        # Seawater density 1025 kg/m^3
        rho_sw = 1025.0
        g = 9.81
        p_ext_mpa = (rho_sw * g * p.water_depth_m) / 1e6
        net_burst_p_mpa = max(1.0, p.design_pressure_mpa - p_ext_mpa)
        
        # 2. Net Burst Hoop Stress Sizing (API RP 1111 / ASME B31.8 Ch VIII)
        # S = SMYS, Design factor F = 0.72 (subsea spool), Joint factor E = 1.0, Temp factor T = 1.0
        f_design = 0.72
        s_allow = p.yield_strength_mpa * f_design
        # ASME Barlow formula with Y factor = 0.4: t = (P * D) / (2 * (S*E + P*Y))
        t_req_burst = (net_burst_p_mpa * p.nominal_pipe_od_mm) / (2.0 * (s_allow + net_burst_p_mpa * 0.4)) + p.corrosion_allowance_mm
        t_net = max(1.0, p.pipe_wall_thk_mm - p.corrosion_allowance_mm)
        burst_util = t_req_burst / p.pipe_wall_thk_mm
        
        # 3. External Hydrostatic Collapse Resistance (API RP 1111 / DNV-ST-F101)
        # Elastic collapse pressure Pe = 2 * E * (t/D)^3 / (1 - nu^2)
        d_od = p.nominal_pipe_od_mm
        e_mpa = p.youngs_modulus_gpa * 1000.0
        nu = p.poisson_ratio
        t_od_ratio = t_net / d_od
        p_elastic = (2.0 * e_mpa * (t_od_ratio ** 3)) / (1.0 - nu ** 2)
        # Plastic collapse pressure Py = 2 * fy * (t/D)
        p_yield = 2.0 * p.yield_strength_mpa * t_od_ratio
        # Combined collapse resistance Pc
        p_collapse = (p_elastic * p_yield) / math.sqrt(p_elastic ** 2 + p_yield ** 2)
        # Check against pure external pressure (unflooded/evacuated condition)
        collapse_util = p_ext_mpa / max(0.1, p_collapse)
        
        # 4. Spool Thermal Expansion & Hub Bending
        delta_t = max(5.0, p.operating_temp_c - p.ambient_sea_temp_c)
        total_spool_length_m = p.main_span_length_m + p.offset_leg_length_m + p.gooseneck_height_m
        thermal_stroke_mm = p.thermal_expansion_coeff * delta_t * (total_spool_length_m * 1000.0)
        
        # Spool lateral flexibility stiffness approximation (guided cantilever model)
        # I_pipe = pi/64 * (OD^4 - ID^4)
        d_id = d_od - 2.0 * p.pipe_wall_thk_mm
        i_pipe_mm4 = (math.pi / 64.0) * (d_od ** 4 - d_id ** 4)
        z_pipe_mm3 = (math.pi / 32.0) * (d_od ** 4 - d_id ** 4) / (d_od / 2.0)
        
        # Equivalent flexural arm L_eff = offset leg length
        l_eff_mm = max(1000.0, p.offset_leg_length_m * 1000.0)
        # Deflection delta = P * L^3 / (3 * E * I) -> Force P_therm = 3 * E * I * delta / L^3
        force_therm_n = (3.0 * e_mpa * i_pipe_mm4 * (thermal_stroke_mm * 0.45)) / (l_eff_mm ** 3)
        # Moment at collet hub M = Force * Gooseneck height
        m_hub_nmm = force_therm_n * (p.gooseneck_height_m * 1000.0)
        m_hub_knm = m_hub_nmm / 1e6
        
        # Hub neck bending stress: Hub neck outer diameter is typically 1.25 * OD
        hub_neck_od = d_od * 1.20
        hub_neck_id = d_id
        z_hub_mm3 = (math.pi / 32.0) * (hub_neck_od ** 4 - hub_neck_id ** 4) / (hub_neck_od / 2.0)
        hub_stress_mpa = m_hub_nmm / max(1.0, z_hub_mm3)
        allow_hub_stress = 0.67 * p.yield_strength_mpa
        hub_stress_util = hub_stress_mpa / allow_hub_stress
        
        # 5. Collet Connector Clamp Preload (API 17D)
        # End separating pressure force = P_int * (pi/4) * ID^2
        f_sep_n = p.design_pressure_mpa * (math.pi / 4.0) * (d_id ** 2)
        f_sep_kn = f_sep_n / 1000.0
        # Required pre-clamp load to prevent face separation under bending + internal pressure
        # F_preload = 1.5 * F_sep + 4 * M_hub / D_hub
        f_clamp_kn = 1.5 * f_sep_kn + (4.0 * m_hub_knm * 1000.0) / p.hub_outer_dia_mm
        
        # 6. Swivel Flange Bolt Tension Stress
        # Bolt circle tension under separating load + moment
        a_bolt_mm2 = (math.pi / 4.0) * (p.swivel_bolt_size_mm ** 2)
        total_bolt_area_mm2 = a_bolt_mm2 * p.swivel_bolt_count
        bolt_tension_mpa = (f_sep_n * 1.35) / max(1.0, total_bolt_area_mm2)
        allow_bolt_stress_mpa = 0.60 * 720.0 # Grade L7 / B7M stud bolt allowable
        swivel_bolt_util = bolt_tension_mpa / allow_bolt_stress_mpa
        
        # 7. VIV Vortex-Induced Vibration Screening (DNV-RP-F105)
        # Strouhal number St = 0.20
        strouhal = 0.20
        f_shed_hz = (strouhal * p.bottom_current_speed_ms) / (d_od / 1000.0)
        
        # Free span natural frequency (pinned-pinned span over main span)
        # Pipe mass + content (gas/condensate 300 kg/m^3) + added water mass
        a_steel = (math.pi / 4.0) * (d_od ** 2 - d_id ** 2) / 1e6
        m_steel = a_steel * 7850.0
        m_content = ((math.pi / 4.0) * (d_id ** 2) / 1e6) * 350.0
        m_added = ((math.pi / 4.0) * (d_od ** 2) / 1e6) * rho_sw
        m_total_kg_m = m_steel + m_content + m_added
        
        # Natural frequency fn = (pi / 2) * sqrt(E * I / (m * L^4))
        i_pipe_m4 = i_pipe_mm4 / 1e12
        l_span_m = p.main_span_length_m * 0.70 # Effective unsupported span
        fn_hz = (math.pi / 2.0) * math.sqrt((p.youngs_modulus_gpa * 1e9 * i_pipe_m4) / (m_total_kg_m * (l_span_m ** 4)))
        
        # Reduced velocity Vr = U / (fn * D)
        vr = p.bottom_current_speed_ms / max(0.01, fn_hz * (d_od / 1000.0))
        # DNV-RP-F105: In-line VIV occurs for 1.0 <= Vr <= 4.5; Cross-flow VIV occurs for Vr > 4.5
        viv_safe = (vr < 1.0) or (abs(f_shed_hz - fn_hz) / max(0.01, fn_hz) > 0.30)
        
        is_adequate = (
            burst_util <= 1.0 and
            collapse_util <= 1.0 and
            hub_stress_util <= 1.0 and
            swivel_bolt_util <= 1.0
        )
        
        status_summary = (
            "ADEQUATE (Compliant with ASME B31.8 Ch VIII, API RP 1111, & DNV-ST-F101)"
            if is_adequate else "OVERSTRESSED - Review pipe wall thickness or spool flexibility"
        )
        
        return SubseaFlowlineColletSpoolReport(
            external_hydrostatic_pressure_mpa=round(p_ext_mpa, 2),
            net_burst_pressure_mpa=round(net_burst_p_mpa, 2),
            required_burst_wall_mm=round(t_req_burst, 2),
            actual_corroded_wall_mm=round(t_net, 2),
            burst_utilization=round(burst_util, 3),
            collapse_resistance_mpa=round(p_collapse, 2),
            collapse_utilization=round(collapse_util, 3),
            thermal_expansion_stroke_mm=round(thermal_stroke_mm, 2),
            hub_bending_moment_knm=round(m_hub_knm, 2),
            hub_bending_stress_mpa=round(hub_stress_mpa, 2),
            allowable_hub_stress_mpa=round(allow_hub_stress, 2),
            hub_stress_utilization=round(hub_stress_util, 3),
            collet_separation_force_kn=round(f_sep_kn, 2),
            collet_clamp_preload_kn=round(f_clamp_kn, 2),
            swivel_bolt_tension_stress_mpa=round(bolt_tension_mpa, 2),
            allowable_swivel_bolt_stress_mpa=round(allow_bolt_stress_mpa, 2),
            swivel_bolt_utilization=round(swivel_bolt_util, 3),
            vortex_shedding_frequency_hz=round(f_shed_hz, 3),
            spool_natural_frequency_hz=round(fn_hz, 3),
            reduced_velocity_vr=round(vr, 2),
            viv_lockin_safe=viv_safe,
            is_adequate=is_adequate,
            status_summary=status_summary,
        )

    def generate_cad_elements(
        self,
        origin: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        params: Optional[SubseaFlowlineColletSpoolParameters] = None,
    ) -> List[Dict[str, Any]]:
        """
        Generate 3D CAD parametric solid elements for Tekla Structures viewport visualization.
        Produces at least 10 CAD components representing the complete subsea spool assembly.
        """
        # Support dual signature: if first arg is params object
        if isinstance(origin, SubseaFlowlineColletSpoolParameters):
            params = origin
            origin = (0.0, 0.0, 0.0)
            
        p = params or self.params
        ox, oy, oz = origin
        elements = []
        
        od = p.nominal_pipe_od_mm
        h_rise = p.gooseneck_height_m * 1000.0
        l_main = p.main_span_length_m * 1000.0
        l_off = p.offset_leg_length_m * 1000.0
        r_bend = od * p.bend_radius_factor
        
        # 1. Vertical Collet Connector Hub (Forged Termination)
        elements.append({
            "name": "Vertical Collet Connector Hub",
            "type": "CYLINDER",
            "center": [ox, oy, oz + h_rise],
            "diameter": p.hub_outer_dia_mm,
            "length": 650.0,
            "axis": [0.0, 0.0, 1.0],
            "material": "Forged Alloy 8630 / AISI 4130",
            "color": "#f59e0b", # Bright Amber Hub
            "description": f"Forged {p.hub_size.value} vertical collet connector hub with metal-to-metal seal pocket",
        })
        
        # 2. Collet Connector Funnel & Locking Sleeve
        elements.append({
            "name": "Collet Alignment Funnel & Latch Sleeve",
            "type": "TRUNCATED_CONE",
            "start_pt": [ox, oy, oz + h_rise - 200.0],
            "end_pt": [ox, oy, oz + h_rise + 550.0],
            "base_dia": p.funnel_outer_dia_mm,
            "top_dia": p.hub_outer_dia_mm * 1.15,
            "material": "Structural Steel S355ML",
            "color": "#eab308", # Subsea Yellow Funnel
            "description": f"ROV alignment guide funnel with {p.collet_locking_fingers} collet lock fingers",
        })
        
        # 3. Goose-Neck Upper 90\u00b0 Forged Induction Bend
        elements.append({
            "name": "Goose-Neck Upper 90-Deg Bend",
            "type": "TORUS_ELBOW",
            "center": [ox + r_bend, oy, oz + h_rise - r_bend],
            "pipe_od": od,
            "bend_radius": r_bend,
            "angle_deg": 90.0,
            "material": p.steel_grade,
            "color": "#0ea5e9", # Pipeline Blue
            "description": f"5D Heavy forged induction bend R={r_bend:.0f}mm",
        })
        
        # 4. Goose-Neck Vertical Dropper Pipe
        elements.append({
            "name": "Goose-Neck Vertical Dropper Pipe",
            "type": "PIPE",
            "start_pt": [ox, oy, oz + r_bend],
            "end_pt": [ox, oy, oz + h_rise - r_bend],
            "diameter": od,
            "wall_thickness": p.pipe_wall_thk_mm,
            "material": p.steel_grade,
            "color": "#0284c7",
            "description": f"Vertical dropper pipe run H={h_rise:.0f}mm",
        })
        
        # 5. Goose-Neck Lower 45\u00b0 Forged Elbow Transition
        elements.append({
            "name": "Goose-Neck Lower 45-Deg Elbow",
            "type": "TORUS_ELBOW",
            "center": [ox + r_bend, oy + r_bend, oz + r_bend],
            "pipe_od": od,
            "bend_radius": r_bend,
            "angle_deg": 45.0,
            "material": p.steel_grade,
            "color": "#0284c7",
            "description": "Lower 45-degree expansion transition bend",
        })
        
        # 6. Main Horizontal Spool Expansion Pipe Run
        elements.append({
            "name": "Main Spool Expansion Pipe Run",
            "type": "PIPE",
            "start_pt": [ox + r_bend * 2.0, oy + r_bend, oz],
            "end_pt": [ox + r_bend * 2.0 + l_main, oy + r_bend, oz],
            "diameter": od,
            "wall_thickness": p.pipe_wall_thk_mm,
            "material": p.steel_grade,
            "color": "#0369a1",
            "description": f"Primary flexible horizontal expansion span L={l_main/1000:.1f}m",
        })
        
        # 7. Offset Spool Expansion Pipe Leg
        elements.append({
            "name": "Offset Spool Expansion Pipe Leg",
            "type": "PIPE",
            "start_pt": [ox + r_bend * 2.0 + l_main, oy + r_bend, oz],
            "end_pt": [ox + r_bend * 2.0 + l_main, oy + r_bend + l_off, oz],
            "diameter": od,
            "wall_thickness": p.pipe_wall_thk_mm,
            "material": p.steel_grade,
            "color": "#0369a1",
            "description": f"Secondary offset thermal relief leg L={l_off/1000:.1f}m",
        })
        
        # 8. Subsea Rotating Swivel Flange Assembly
        swivel_pos = [ox + r_bend * 2.0 + l_main, oy + r_bend + l_off, oz]
        elements.append({
            "name": "Subsea Rotating Swivel Flange",
            "type": "SWIVEL_FLANGE",
            "center": swivel_pos,
            "flange_od": od * 1.85,
            "flange_thickness": 140.0,
            "bolt_count": p.swivel_bolt_count,
            "bolt_size_mm": p.swivel_bolt_size_mm,
            "material": "Forged Alloy F22 / Inconel 625 Clad",
            "color": "#d97706",
            "description": f"360-degree rotating swivel flange with {p.swivel_bolt_count}x M{p.swivel_bolt_size_mm:.0f} studs",
        })
        
        # 9. Sacrificial Zinc Anode Bracelet Cluster (Pair)
        anode_pos1 = [ox + r_bend * 2.0 + l_main * 0.35, oy + r_bend, oz]
        anode_pos2 = [ox + r_bend * 2.0 + l_main * 0.70, oy + r_bend, oz]
        elements.append({
            "name": "Sacrificial Zinc Anode Bracelets",
            "type": "ANODE_BRACELETS",
            "positions": [anode_pos1, anode_pos2],
            "inner_dia": od,
            "outer_dia": od + 120.0,
            "length": 600.0,
            "material": "US Mil-Spec Zinc Alloy",
            "color": "#94a3b8", # Zinc Grey
            "description": "Half-shell bolt-on sacrificial cathodic protection anode bracelets",
        })
        
        # 10. ROV Grab Bar Handle & Seabed Support Cradle
        elements.append({
            "name": "ROV Grab Handle & Alignment Cradle",
            "type": "ROV_INTERFACE",
            "handle_center": [ox, oy - 450.0, oz + h_rise - 600.0],
            "cradle_center": [ox + r_bend * 2.0 + l_main * 0.5, oy + r_bend, oz - od * 0.6],
            "cradle_dims": [1200.0, 1600.0, 300.0],
            "material": "High Density Polyurethane / S355",
            "color": "#10b981", # Emerald Green ROV interface
            "description": "API 17H ROV grab handle and seabed non-stick landing cradle",
        })
        
        return elements
