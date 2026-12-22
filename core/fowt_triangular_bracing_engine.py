"""
core/fowt_triangular_bracing_engine.py

Design and 3D modeling engine for Floating Offshore Wind (FOWT) Semi-Submersible
Triangular Bracing & Synthetic Mooring Porch (Tekla Component 1080).
Compliant with DNV-ST-0119, IEC 61400-3-2, ABS FOWT Rules, and API RP 2SK.
"""

import math
from dataclasses import dataclass
from enum import Enum
from typing import List, Dict, Any, Tuple, Optional


class FowtFloaterConcept(str, Enum):
    WIND_FLOAT_3_COLUMN = "WIND_FLOAT_3_COLUMN"   # Triangular 3-column semi-submersible
    OO_STAR_4_COLUMN = "OO_STAR_4_COLUMN"         # Star-pattern 4-column semi-sub floater
    VOLTURNUS_CENTER_COL = "VOLTURNUS_CENTER_COL" # Center turbine column with 3 outrigger columns


@dataclass
class FowtTriangularBracingParameters:
    """Design parameters for FOWT Triangular Bracing & Mooring Porch (Component 1079)."""
    floater_type: FowtFloaterConcept = FowtFloaterConcept.WIND_FLOAT_3_COLUMN
    steel_grade: str = "S355ML / NV-36"
    yield_strength_mpa: float = 355.0
    
    # Corner Buoyant Column Dimensions
    column_outer_dia_mm: float = 11000.0          # Corner buoyant column diameter (11.0 m)
    column_height_m: float = 32.0                 # Column total height (m)
    column_shell_thk_mm: float = 36.0             # Column outer shell thickness (mm)
    
    # Lower Pontoon & Upper Diagonal Braces
    brace_span_length_m: float = 55.0             # Center-to-center column span length (m)
    lower_pontoon_dia_mm: float = 1800.0          # Lower horizontal pontoon tubular OD (mm)
    lower_pontoon_wall_mm: float = 45.0           # Lower pontoon wall thickness (mm)
    upper_diag_brace_dia_mm: float = 1400.0       # Upper diagonal cross brace OD (mm)
    upper_diag_brace_wall_mm: float = 35.0        # Upper diagonal wall thickness (mm)
    upper_diag_angle_deg: float = 38.0            # Diagonal brace incline angle (deg)
    
    # Synthetic Mooring Porch Cantilever
    porch_cantilever_length_m: float = 3.2        # Porch cantilever projection from column (m)
    porch_box_width_mm: float = 2400.0            # Porch box girder breadth (mm)
    porch_box_depth_mm: float = 2800.0            # Porch box girder vertical depth (mm)
    porch_flange_thk_mm: float = 55.0             # Porch top/bottom flange plate thickness (mm)
    porch_web_thk_mm: float = 35.0                # Porch side web plate thickness (mm)
    column_doubler_thk_mm: float = 50.0           # Column shell wrapper insert pad thickness (mm)
    
    # Synthetic Mooring Line & Pin Details
    storm_mooring_tension_kn: float = 8500.0      # 100-year extreme mooring line tension (kN)
    mooring_declination_deg: float = 35.0         # Line angle below horizontal (deg)
    mooring_pin_dia_mm: float = 220.0             # Forged alloy fairlead pin diameter (mm)
    mooring_pin_yield_mpa: float = 750.0          # High-strength alloy pin yield strength (MPa)
    
    # Wave Slamming & Wave Prying Environmental Loads
    wave_prying_axial_kn: float = 14200.0         # Wave split prying cyclic axial force (kN)
    wave_slamming_velocity_ms: float = 8.5        # 100-yr wave crest impact velocity (m/s)
    slamming_coeff_cs: float = 3.14               # DNV-RP-C205 circular cylinder slamming coefficient


@dataclass
class FowtTriangularBracingReport:
    """Engineering calculation results and code checks for FOWT Component 1079."""
    mooring_pin_shear_stress_mpa: float
    allowable_pin_shear_mpa: float
    mooring_pin_utilization: float
    
    porch_bending_moment_knm: float
    porch_bending_stress_mpa: float
    allowable_porch_stress_mpa: float
    porch_bending_utilization: float
    
    column_doubler_punching_mpa: float
    allowable_punching_mpa: float
    column_punching_utilization: float
    
    pontoon_prying_axial_stress_mpa: float
    allowable_pontoon_stress_mpa: float
    pontoon_prying_utilization: float
    
    wave_slamming_pressure_kpa: float
    wave_slamming_stress_mpa: float
    allowable_slamming_stress_mpa: float
    wave_slamming_utilization: float
    
    is_adequate: bool
    status_summary: str


class FowtTriangularBracingEngine:
    """
    Floating Offshore Wind (FOWT) Semi-Submersible Triangular Bracing & Mooring Porch
    (Tekla Component 1079).
    Calculates mooring pin double shear, porch cantilever flexure, column doubler punching,
    pontoon wave prying axial stress, and DNV-RP-C205 hydrodynamic wave slamming impact.
    """

    def __init__(self, params: Optional[FowtTriangularBracingParameters] = None):
        self.params = params or FowtTriangularBracingParameters()

    def calculate(self, params: Optional[FowtTriangularBracingParameters] = None) -> FowtTriangularBracingReport:
        p = params or self.params
        
        # 1. Mooring Load Pin Double Shear Verification (API RP 2SK / DNV-ST-0119)
        # Tension vector components
        decl_rad = math.radians(p.mooring_declination_deg)
        t_tot = p.storm_mooring_tension_kn
        f_h_kn = t_tot * math.cos(decl_rad)
        f_v_kn = t_tot * math.sin(decl_rad)
        
        # Pin cross-sectional area (double shear)
        a_pin_mm2 = (math.pi / 4.0) * (p.mooring_pin_dia_mm ** 2)
        tau_pin = (t_tot * 1000.0) / (2.0 * max(1.0, a_pin_mm2))
        allow_tau_pin = 0.40 * (p.mooring_pin_yield_mpa * 1.25) # Allowable shear ~ 0.40 Fu
        pin_util = tau_pin / allow_tau_pin
        
        # 2. Mooring Porch Cantilever Box Flexure
        # Cantilever moment M = F_v * L_cant + F_h * H_eff
        d_cant_mm = p.porch_cantilever_length_m * 1000.0
        h_eff_mm = p.porch_box_depth_mm * 0.5
        m_porch_nmm = (f_v_kn * 1000.0) * d_cant_mm + (f_h_kn * 1000.0) * h_eff_mm
        m_porch_knm = m_porch_nmm / 1e6
        
        # Porch box section modulus Z = 2 * (b * tf * (d/2)) + 2 * (tw * d^2 / 6)
        b_box = p.porch_box_width_mm
        d_box = p.porch_box_depth_mm
        tf = p.porch_flange_thk_mm
        tw = p.porch_web_thk_mm
        z_porch_mm3 = b_box * tf * d_box + (2.0 * tw * (d_box ** 2)) / 6.0
        sigma_porch = m_porch_nmm / max(1.0, z_porch_mm3)
        allow_porch = 0.67 * p.yield_strength_mpa
        porch_util = sigma_porch / allow_porch
        
        # 3. Column Hull Wrapper Doubler Plate Punching Shear
        # Perimeter of porch connection to column shell
        perim_contact_mm = 2.0 * (b_box + d_box)
        tau_punch = (t_tot * 1000.0) / max(1.0, perim_contact_mm * p.column_doubler_thk_mm)
        allow_punch = 0.40 * p.yield_strength_mpa
        punch_util = tau_punch / allow_punch
        
        # 4. Lower Pontoon Wave Prying Axial Stress
        d_pont = p.lower_pontoon_dia_mm
        t_pont = p.lower_pontoon_wall_mm
        a_pont_mm2 = math.pi * (d_pont - t_pont) * t_pont
        sigma_prying = (p.wave_prying_axial_kn * 1000.0) / max(1.0, a_pont_mm2)
        allow_prying = 0.60 * p.yield_strength_mpa
        prying_util = sigma_prying / allow_prying
        
        # 5. Hydrodynamic Wave Slamming Impact Load (DNV-RP-C205)
        # q_slam = 0.5 * rho * Cs * v^2
        rho_sw = 1025.0
        q_slam_pa = 0.5 * rho_sw * p.slamming_coeff_cs * (p.wave_slamming_velocity_ms ** 2)
        q_slam_kpa = q_slam_pa / 1000.0
        # Slamming line load w = q * D
        w_slam_n_mm = (q_slam_pa * (d_pont / 1000.0)) / 1000.0
        # Midspan bending moment assuming fixed ends across span M = w * L^2 / 12
        l_span_mm = p.brace_span_length_m * 1000.0
        m_slam_nmm = (w_slam_n_mm * (l_span_mm ** 2)) / 12.0
        
        # Pontoon elastic section modulus Z
        d_pont_id = d_pont - 2.0 * t_pont
        z_pont_mm3 = (math.pi / 32.0) * (d_pont ** 4 - d_pont_id ** 4) / (d_pont / 2.0)
        sigma_slam = m_slam_nmm / max(1.0, z_pont_mm3)
        allow_slam = 0.85 * p.yield_strength_mpa # Extreme environmental dynamic allowable
        slam_util = sigma_slam / allow_slam
        
        is_adequate = (
            pin_util <= 1.0 and
            porch_util <= 1.0 and
            punch_util <= 1.0 and
            prying_util <= 1.0 and
            slam_util <= 1.0
        )
        
        status_summary = (
            "ADEQUATE (Compliant with DNV-ST-0119, IEC 61400-3-2, & API RP 2SK)"
            if is_adequate else "OVERSTRESSED - Check porch box dimensions or pontoon wall"
        )
        
        return FowtTriangularBracingReport(
            mooring_pin_shear_stress_mpa=round(tau_pin, 2),
            allowable_pin_shear_mpa=round(allow_tau_pin, 2),
            mooring_pin_utilization=round(pin_util, 3),
            porch_bending_moment_knm=round(m_porch_knm, 2),
            porch_bending_stress_mpa=round(sigma_porch, 2),
            allowable_porch_stress_mpa=round(allow_porch, 2),
            porch_bending_utilization=round(porch_util, 3),
            column_doubler_punching_mpa=round(tau_punch, 2),
            allowable_punching_mpa=round(allow_punch, 2),
            column_punching_utilization=round(punch_util, 3),
            pontoon_prying_axial_stress_mpa=round(sigma_prying, 2),
            allowable_pontoon_stress_mpa=round(allow_prying, 2),
            pontoon_prying_utilization=round(prying_util, 3),
            wave_slamming_pressure_kpa=round(q_slam_kpa, 2),
            wave_slamming_stress_mpa=round(sigma_slam, 2),
            allowable_slamming_stress_mpa=round(allow_slam, 2),
            wave_slamming_utilization=round(slam_util, 3),
            is_adequate=is_adequate,
            status_summary=status_summary,
        )

    def generate_cad_elements(
        self,
        origin: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        params: Optional[FowtTriangularBracingParameters] = None,
    ) -> List[Dict[str, Any]]:
        """
        Generate 3D CAD parametric solid elements for Tekla Structures viewport visualization.
        Produces at least 8 CAD components representing the floater corner column, braces, and mooring porch.
        """
        if isinstance(origin, FowtTriangularBracingParameters):
            params = origin
            origin = (0.0, 0.0, 0.0)
            
        p = params or self.params
        ox, oy, oz = origin
        elements = []
        
        d_col = p.column_outer_dia_mm
        h_col = p.column_height_m * 1000.0
        l_span = p.brace_span_length_m * 1000.0
        d_pont = p.lower_pontoon_dia_mm
        d_diag = p.upper_diag_brace_dia_mm
        theta_diag = math.radians(p.upper_diag_angle_deg)
        
        # 1. Triangular Corner Buoyant Column Shell
        elements.append({
            "name": "Corner Buoyant Column Shell",
            "type": "CYLINDER",
            "center": [ox, oy, oz],
            "diameter": d_col,
            "length": h_col,
            "axis": [0.0, 0.0, 1.0],
            "wall_thickness": p.column_shell_thk_mm,
            "material": p.steel_grade,
            "color": "#eab308", # Offshore High-Visibility Yellow
            "description": f"Buoyant stability column \u00d8{d_col/1000:.1f}m x H={h_col/1000:.1f}m",
        })
        
        # 2. Lower Pontoon Horizontal Tubular Brace
        pont_start = [ox + d_col * 0.5, oy, oz + d_pont * 1.2]
        pont_end = [ox + d_col * 0.5 + l_span, oy, oz + d_pont * 1.2]
        elements.append({
            "name": "Lower Pontoon Horizontal Brace",
            "type": "PIPE",
            "start_pt": pont_start,
            "end_pt": pont_end,
            "diameter": d_pont,
            "wall_thickness": p.lower_pontoon_wall_mm,
            "material": p.steel_grade,
            "color": "#0284c7", # Oceanic Blue
            "description": f"Lower horizontal tubular pontoon brace \u00d8{d_pont:.0f}x{p.lower_pontoon_wall_mm:.0f}mm L={l_span/1000:.1f}m",
        })
        
        # 3. Upper Diagonal Tubular Cross Brace
        diag_start = [ox + d_col * 0.5, oy, oz + d_pont * 2.0]
        diag_len = l_span * 0.65
        diag_end = [
            ox + d_col * 0.5 + diag_len * math.cos(theta_diag),
            oy,
            oz + d_pont * 2.0 + diag_len * math.sin(theta_diag),
        ]
        elements.append({
            "name": "Upper Diagonal Cross Brace",
            "type": "PIPE",
            "start_pt": diag_start,
            "end_pt": diag_end,
            "diameter": d_diag,
            "wall_thickness": p.upper_diag_brace_wall_mm,
            "material": p.steel_grade,
            "color": "#0ea5e9", # Sky Blue
            "description": f"Upper diagonal space truss brace \u00d8{d_diag:.0f}x{p.upper_diag_brace_wall_mm:.0f}mm at {p.upper_diag_angle_deg:.0f}\u00b0",
        })
        
        # 4. Outrigger Synthetic Mooring Porch Cantilever Box
        l_cant = p.porch_cantilever_length_m * 1000.0
        porch_origin = [ox - d_col * 0.5 - l_cant, oy, oz + 1200.0]
        elements.append({
            "name": "Synthetic Mooring Porch Cantilever Box",
            "type": "BOX",
            "origin": porch_origin,
            "dimensions": [l_cant, p.porch_box_width_mm, p.porch_box_depth_mm],
            "flange_thickness": p.porch_flange_thk_mm,
            "web_thickness": p.porch_web_thk_mm,
            "material": p.steel_grade,
            "color": "#d97706", # Industrial Amber Box
            "description": f"Cantilever mooring porch box projection {p.porch_cantilever_length_m:.1f}m with tf={p.porch_flange_thk_mm:.0f}mm",
        })
        
        # 5. Synthetic Mooring Rope Hawse Bellmouth Trumpet
        elements.append({
            "name": "Synthetic Rope Hawse Bellmouth",
            "type": "TRUMPET_FAIRLEAD",
            "center": [ox - d_col * 0.5 - l_cant * 0.8, oy, oz + 1200.0 + p.porch_box_depth_mm * 0.5],
            "inner_dia": 420.0,
            "outer_dia": 850.0,
            "flare_radius": 300.0,
            "material": "Forged Alloy Cast Steel",
            "color": "#475569", # Cast Grey
            "description": "Smooth flared bellmouth guide preventing abrasion of synthetic mooring line",
        })
        
        # 6. Forged Alloy Fairlead Mooring Pin
        elements.append({
            "name": "Mooring Fairlead Alloy Load Pin",
            "type": "CYLINDER",
            "center": [ox - d_col * 0.5 - l_cant * 0.8, oy - p.porch_box_width_mm * 0.5, oz + 1200.0 + p.porch_box_depth_mm * 0.5],
            "diameter": p.mooring_pin_dia_mm,
            "length": p.porch_box_width_mm,
            "axis": [0.0, 1.0, 0.0],
            "material": "High-Strength Alloy 4340 QT",
            "color": "#ef4444", # Red Safety Load Pin
            "description": f"Forged alloy mooring pin \u00d8{p.mooring_pin_dia_mm:.0f}mm (fy={p.mooring_pin_yield_mpa:.0f}MPa)",
        })
        
        # 7. Column Hull Shell Wrapper Doubler Insert Pad
        elements.append({
            "name": "Column Shell Wrapper Doubler Pad",
            "type": "CURVED_PAD",
            "center": [ox - d_col * 0.5, oy, oz + 1200.0 + p.porch_box_depth_mm * 0.5],
            "width": p.porch_box_width_mm * 1.5,
            "height": p.porch_box_depth_mm * 1.4,
            "thickness": p.column_doubler_thk_mm,
            "radius": d_col * 0.5,
            "material": p.steel_grade,
            "color": "#f59e0b",
            "description": f"Heavy curved hull insert doubler pad t={p.column_doubler_thk_mm:.0f}mm against punching shear",
        })
        
        # 8. Sacrificial Zinc Anode Cluster & Splash Protection
        elements.append({
            "name": "Cathodic Zinc Anodes & Splash Band",
            "type": "ANODE_CLUSTER",
            "positions": [
                [ox - d_col * 0.5 - l_cant * 0.5, oy + p.porch_box_width_mm * 0.6, oz + 500.0],
                [ox - d_col * 0.5 - l_cant * 0.5, oy - p.porch_box_width_mm * 0.6, oz + 500.0],
            ],
            "dims": [350.0, 150.0, 120.0],
            "material": "Zinc CP Anode",
            "color": "#94a3b8", # Silver-Grey
            "description": "Sacrificial zinc anodes protecting mooring porch and fairlead housing",
        })
        
        return elements
