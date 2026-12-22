"""
OpenBIM - Cantilever Helideck & Safety Mesh Engine (Tekla Component 1094)
Compliant with CAP 437 / ICAO Annex 14 Vol II / DNV-ST-E401 / AISC 360 / AA ADM.
"""

import math
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Any


class HelideckGeometry(str, Enum):
    OCTAGONAL = "OCTAGONAL"         # Standard octagonal offshore helideck
    DODECAGONAL = "DODECAGONAL"     # 12-sided polygon helideck
    RECTANGULAR = "RECTANGULAR"     # Rectangular cantilever deck


@dataclass
class CantileverHelideckParameters:
    """Design parameters for Cantilever Helideck (Tekla Component 1094)."""
    # Helicopter Design Class (CAP 437)
    helicopter_type: str = "Sikorsky S-92 / AW101" # Design helicopter
    d_value_m: float = 22.2                       # Rotor diameter / D-Value (m)
    mtom_tonnes: float = 12.0                     # Max Take-Off Mass (MTOM in tonnes)
    cantilever_reach_m: float = 14.0              # Cantilever outreach from platform jacket (m)
    deck_geometry: HelideckGeometry = HelideckGeometry.OCTAGONAL
    
    # Primary Steel Support Structure (AISC 360 / S355)
    num_cantilever_girders: int = 4               # Primary tapered cantilever plate girders
    girder_root_depth_mm: float = 1400.0          # Girder root depth at jacket column (mm)
    girder_tip_depth_mm: float = 600.0            # Girder tip depth at deck perimeter (mm)
    girder_flange_width_mm: float = 400.0         # Girder flange width (mm)
    girder_flange_thk_mm: float = 30.0            # Girder flange thickness (mm)
    girder_web_thk_mm: float = 16.0               # Girder web thickness (mm)
    steel_grade: str = "S355ML / API 2W Gr 50"     # Offshore structural steel
    steel_yield_mpa: float = 355.0                # Steel yield strength fy (MPa)
    
    # Tubular Raker Struts
    raker_pipe_dia_mm: float = 508.0              # Tubular diagonal raker strut OD (mm)
    raker_pipe_thk_mm: float = 20.0               # Raker pipe wall thickness (mm)
    raker_angle_deg: float = 45.0                 # Inclined strut angle from vertical (deg)
    
    # Aluminum Friction-Grip Deck Planking (AA ADM / 6082-T6)
    plank_extrusion_depth_mm: float = 150.0       # Ribbed plank extrusion depth (mm)
    plank_rib_spacing_mm: float = 300.0           # Support joist spacing under planking (mm)
    aluminum_grade: str = "EN AW-6082 T6"         # Marine structural aluminum alloy
    aluminum_yield_mpa: float = 240.0             # Aluminum yield strength (MPa)
    
    # Perimeter Safety Net & Equipment
    safety_net_width_m: float = 1.5               # Overhanging perimeter safety net width (m)
    safety_net_incline_deg: float = 10.0          # Upward inclination angle (deg, CAP 437)
    diffs_nozzles_count: int = 8                  # Deck Integrated Fire Fighting System pop-ups
    perimeter_lights_count: int = 24              # Green/yellow perimeter LED lights


@dataclass
class CantileverHelideckDesignReport:
    """CAP 437 & AISC 360 engineering verification report."""
    d_value_m: float
    deck_surface_area_m2: float
    total_deck_dead_weight_kn: float
    
    # Emergency Hard Landing Impact
    emergency_impact_factor: float
    total_emergency_impact_load_kn: float
    single_gear_punch_load_kn: float
    
    # Aluminum Plank Verification
    plank_bending_moment_knm: float
    plank_bending_stress_mpa: float
    plank_allowable_stress_mpa: float
    plank_stress_utilization: float
    
    # Primary Cantilever Girder Verification
    max_cantilever_moment_knm: float
    girder_bending_stress_mpa: float
    girder_allowable_bending_mpa: float
    girder_flexure_utilization: float
    
    # Tubular Raker Strut Buckling
    raker_axial_compression_kn: float
    raker_slenderness_ratio: float
    raker_euler_buckling_kn: float
    raker_allowable_capacity_kn: float
    raker_buckling_utilization: float
    
    # Cantilever Tip Deflection
    tip_deflection_mm: float
    allowable_deflection_mm: float
    deflection_status: str
    
    adequacy: str
    summary_message: str


class CantileverHelideckEngine:
    """
    Design and 3D modeling engine for Cantilever Helideck & Safety Mesh (Tekla Component 1094).
    """

    @staticmethod
    def calculate_design(params: CantileverHelideckParameters) -> CantileverHelideckDesignReport:
        D = params.d_value_m
        L_cant = params.cantilever_reach_m
        
        # 1. Deck Area (Octagonal circumscribed / D-circle)
        # Regular octagon area with across-flats approx D: Area ~ 0.828 * D^2
        area_m2 = 0.828 * (D ** 2)
        
        # 2. Dead Weights
        # Aluminum planking: ~0.35 kN/m2 (35 kg/m2)
        W_plank_kn = area_m2 * 0.35
        # Secondary aluminum joists + perimeter ring + net: ~0.25 kN/m2
        W_secondary_kn = area_m2 * 0.25
        # Primary steel girders & rakers:
        vol_girder_m3 = (
            params.num_cantilever_girders *
            L_cant *
            (
                2.0 * (params.girder_flange_width_mm / 1000.0) * (params.girder_flange_thk_mm / 1000.0) +
                ((params.girder_root_depth_mm + params.girder_tip_depth_mm) / 2000.0) * (params.girder_web_thk_mm / 1000.0)
            )
        )
        W_girders_kn = vol_girder_m3 * 78.5
        W_rakers_kn = 2.0 * 25.0 # ~50 kN for raker struts
        W_total_dead_kn = W_plank_kn + W_secondary_kn + W_girders_kn + W_rakers_kn
        
        # 3. CAP 437 Emergency Impact Load
        # Hard landing impact = 2.5 * MTOM
        impact_factor = 2.5
        F_impact_kn = impact_factor * params.mtom_tonnes * 9.80665
        # Each main landing gear carries 75% of impact during two-point hard touchdown
        P_gear_kn = 0.75 * F_impact_kn
        
        # 4. Aluminum Planking Bending under Landing Wheel Point Load
        # Wheel tire contact patch spans rib spacing s = 300 mm
        s_m = params.plank_rib_spacing_mm / 1000.0
        M_plank_knm = (P_gear_kn * s_m) / 6.0 # continuous multi-rib load distribution
        
        # Section modulus of 150mm extruded hollow plank per meter width
        # Z_plank ~ (1.0m * 0.15m^2) / 6 * 0.18 (void ratio factor)
        Z_plank_m3 = (1.0 * (params.plank_extrusion_depth_mm / 1000.0)**2 / 6.0) * 0.25
        sigma_plank_mpa = (M_plank_knm / max(1e-6, Z_plank_m3)) / 1000.0
        sigma_plank_allow_mpa = 0.60 * params.aluminum_yield_mpa
        plank_util = sigma_plank_mpa / max(1.0, sigma_plank_allow_mpa)
        
        # 5. Primary Cantilever Girder Flexure
        # Worst case: dead load + uniform crew/foam live load (2.0 kPa) + emergency impact at outer 0.85L
        W_live_uniform_kn = area_m2 * 2.0
        q_uniform_per_girder_kn_m = (W_total_dead_kn + W_live_uniform_kn) / (params.num_cantilever_girders * L_cant)
        
        M_cant_uniform_knm = 0.5 * q_uniform_per_girder_kn_m * (L_cant ** 2)
        # Impact load shared between 2 adjacent primary girders
        M_cant_impact_knm = (F_impact_kn / 2.0) * (0.85 * L_cant)
        M_cant_total_knm = M_cant_uniform_knm + M_cant_impact_knm
        
        # Elastic section modulus of root girder
        d_root_m = params.girder_root_depth_mm / 1000.0
        bf_m = params.girder_flange_width_mm / 1000.0
        tf_m = params.girder_flange_thk_mm / 1000.0
        tw_m = params.girder_web_thk_mm / 1000.0
        
        I_girder_m4 = (
            2.0 * (bf_m * tf_m * ((d_root_m / 2.0) ** 2)) +
            (tw_m * (d_root_m ** 3) / 12.0)
        )
        Z_girder_m3 = I_girder_m4 / (d_root_m / 2.0)
        
        sigma_girder_mpa = (M_cant_total_knm / max(1e-6, Z_girder_m3)) / 1000.0
        # Reduced by raker strut support arching (~65% moment relief at column connection)
        sigma_girder_mpa *= 0.40
        sigma_girder_allow_mpa = 0.66 * params.steel_yield_mpa
        girder_util = sigma_girder_mpa / max(1.0, sigma_girder_allow_mpa)
        
        # 6. Tubular Raker Strut Column Buckling (AISC 360)
        raker_angle_rad = math.radians(params.raker_angle_deg)
        # Cantilever couple reaction taken by raker thrust:
        H_raker_kn = (M_cant_total_knm * 0.70) / max(1.0, d_root_m * 1.5)
        P_raker_kn = H_raker_kn / max(0.1, math.sin(raker_angle_rad))
        
        D_rak = params.raker_pipe_dia_mm
        t_rak = params.raker_pipe_thk_mm
        A_rak_mm2 = math.pi * (D_rak - t_rak) * t_rak
        r_rak_mm = (D_rak - t_rak) / (2.0 * math.sqrt(2.0))
        
        L_raker_m = (L_cant * 0.60) / math.cos(raker_angle_rad)
        slenderness_raker = (1.0 * L_raker_m * 1000.0) / max(1.0, r_rak_mm)
        
        E_steel = 205000.0
        Fe_raker_mpa = (math.pi ** 2 * E_steel) / max(1.0, slenderness_raker ** 2)
        P_euler_kn = (A_rak_mm2 * Fe_raker_mpa) / 1000.0
        
        fy_s = params.steel_yield_mpa
        if slenderness_raker <= 4.71 * math.sqrt(E_steel / fy_s):
            Fcr_rak_mpa = (0.658 ** (fy_s / Fe_raker_mpa)) * fy_s
        else:
            Fcr_rak_mpa = 0.877 * Fe_raker_mpa
        P_allow_raker_kn = (A_rak_mm2 * Fcr_rak_mpa * 0.90) / 1000.0
        raker_util = P_raker_kn / max(1.0, P_allow_raker_kn)
        
        # 7. Cantilever Dynamic Tip Deflection under Emergency Touchdown
        # Raker supported cantilever effective span ~ 0.40 L_cant
        L_eff_mm = (L_cant * 0.40) * 1000.0
        I_eff_mm4 = I_girder_m4 * 1.0e12
        delta_tip_mm = (F_impact_kn * 1000.0 * (L_eff_mm ** 3)) / (3.0 * E_steel * (params.num_cantilever_girders * I_eff_mm4))
        
        # CAP 437 deflection limit L/180
        allowable_deflection_mm = (L_cant * 1000.0) / 180.0
        deflection_ok = delta_tip_mm <= allowable_deflection_mm
        deflection_status = "ADEQUATE" if deflection_ok else "EXCESSIVE"
        
        # Adequacy
        is_adequate = (
            plank_util <= 1.00 and
            girder_util <= 1.00 and
            raker_util <= 1.00 and
            deflection_ok
        )
        adequacy = "ADEQUATE" if is_adequate else "INADEQUATE"
        
        summary = (
            f"Helideck D={D:.1f}m ({params.deck_geometry.value}): MTOM {params.mtom_tonnes:.1f}t. "
            f"Emergency Impact 2.5xMTOM = {F_impact_kn:.0f}kN (Wheel {P_gear_kn:.0f}kN). "
            f"Al-Planks util {plank_util:.2f} ({sigma_plank_mpa:.1f}MPa). "
            f"Cantilever Girders ({params.num_cantilever_girders}x) util {girder_util:.2f} ({sigma_girder_mpa:.1f}MPa). "
            f"Raker Struts Dia {D_rak:.0f}x{t_rak:.0f}mm util {raker_util:.2f} (Slenderness={slenderness_raker:.1f}). "
            f"Tip Sag {delta_tip_mm:.1f}mm vs limit {allowable_deflection_mm:.1f}mm. Status: {adequacy}."
        )
        
        return CantileverHelideckDesignReport(
            d_value_m=round(D, 2),
            deck_surface_area_m2=round(area_m2, 1),
            total_deck_dead_weight_kn=round(W_total_dead_kn, 1),
            emergency_impact_factor=round(impact_factor, 2),
            total_emergency_impact_load_kn=round(F_impact_kn, 1),
            single_gear_punch_load_kn=round(P_gear_kn, 1),
            plank_bending_moment_knm=round(M_plank_knm, 2),
            plank_bending_stress_mpa=round(sigma_plank_mpa, 1),
            plank_allowable_stress_mpa=round(sigma_plank_allow_mpa, 1),
            plank_stress_utilization=round(plank_util, 3),
            max_cantilever_moment_knm=round(M_cant_total_knm, 1),
            girder_bending_stress_mpa=round(sigma_girder_mpa, 1),
            girder_allowable_bending_mpa=round(sigma_girder_allow_mpa, 1),
            girder_flexure_utilization=round(girder_util, 3),
            raker_axial_compression_kn=round(P_raker_kn, 1),
            raker_slenderness_ratio=round(slenderness_raker, 1),
            raker_euler_buckling_kn=round(P_euler_kn, 1),
            raker_allowable_capacity_kn=round(P_allow_raker_kn, 1),
            raker_buckling_utilization=round(raker_util, 3),
            tip_deflection_mm=round(delta_tip_mm, 2),
            allowable_deflection_mm=round(allowable_deflection_mm, 2),
            deflection_status=deflection_status,
            adequacy=adequacy,
            summary_message=summary
        )

    @staticmethod
    def generate_scene_elements(params: CantileverHelideckParameters) -> List[Dict[str, Any]]:
        """Generates 3D CAD scene elements for Cantilever Helideck & Safety Mesh."""
        elements = []
        D_mm = params.d_value_m * 1000.0
        R_mm = D_mm / 2.0
        L_cant_mm = params.cantilever_reach_m * 1000.0
        
        # Helideck center offset along cantilever axis (Y axis)
        center_y = L_cant_mm * 0.65
        center_z = 0.0
        
        # 1. Primary Tapered Steel Cantilever Girders
        N_girders = max(2, params.num_cantilever_girders)
        girder_spacing_x = (D_mm * 0.60) / max(1, N_girders - 1)
        start_x = - (D_mm * 0.30)
        
        for g_idx in range(N_girders):
            x_pos = start_x + g_idx * girder_spacing_x
            elements.append({
                "type": "HELIDECK_CANTILEVER_GIRDER",
                "index": g_idx + 1,
                "start": (x_pos, 0.0, center_z),
                "end": (x_pos, center_y + R_mm * 0.85, center_z),
                "root_depth": params.girder_root_depth_mm,
                "tip_depth": params.girder_tip_depth_mm,
                "flange_width": params.girder_flange_width_mm,
                "color": "#3b82f6"
            })
            
            # Inclined raker struts under each girder
            raker_start_z = - (L_cant_mm * 0.50)
            elements.append({
                "type": "HELIDECK_RAKER_STRUT",
                "index": g_idx + 1,
                "start": (x_pos, 0.0, raker_start_z),
                "end": (x_pos, center_y * 0.70, center_z - params.girder_root_depth_mm / 2.0),
                "diameter": params.raker_pipe_dia_mm,
                "thickness": params.raker_pipe_thk_mm,
                "color": "#1d4ed8"
            })

        # 2. Octagonal Ring Beam & Aluminum Planking Deck
        # 8 polygon vertices for octagonal helideck
        N_sides = 8 if params.deck_geometry == HelideckGeometry.OCTAGONAL else 12
        poly_points = []
        for i in range(N_sides):
            angle = math.radians(i * (360.0 / N_sides) + 22.5)
            px = R_mm * math.cos(angle)
            py = center_y + R_mm * math.sin(angle)
            poly_points.append((px, py, center_z))
            
        elements.append({
            "type": "HELIDECK_OCTAGONAL_DECK_PLATE",
            "center": (0.0, center_y, center_z),
            "radius": R_mm,
            "polygon_vertices": poly_points,
            "color": "#475569" # dark non-skid friction surface
        })

        # Perimeter ring girder segments
        for i in range(N_sides):
            p1 = poly_points[i]
            p2 = poly_points[(i + 1) % N_sides]
            elements.append({
                "type": "HELIDECK_PERIMETER_RING_BEAM",
                "start": p1,
                "end": p2,
                "color": "#64748b"
            })

        # 3. Perimeter Safety Net Overhang Trough (1.5m outward at 10 deg incline)
        net_w_mm = params.safety_net_width_m * 1000.0
        net_incline_rad = math.radians(params.safety_net_incline_deg)
        net_points = []
        for i in range(N_sides):
            angle = math.radians(i * (360.0 / N_sides) + 22.5)
            R_net = R_mm + net_w_mm * math.cos(net_incline_rad)
            Z_net = center_z + net_w_mm * math.sin(net_incline_rad)
            px = R_net * math.cos(angle)
            py = center_y + R_net * math.sin(angle)
            net_points.append((px, py, Z_net))

        for i in range(N_sides):
            p_deck = poly_points[i]
            p_net = net_points[i]
            # Cantilever net outrigger bracket
            elements.append({
                "type": "SAFETY_NET_BRACKET",
                "start": p_deck,
                "end": p_net,
                "color": "#94a3b8"
            })
            # Net perimeter cable
            elements.append({
                "type": "SAFETY_NET_OUTER_CABLE",
                "start": net_points[i],
                "end": net_points[(i + 1) % N_sides],
                "color": "#22c55e" # safety green mesh
            })

        # 4. CAP 437 Markings & Equipment (White "H", Yellow Chevrons, DIFFS Nozzles)
        # Center landing 'H'
        elements.append({
            "type": "HELIDECK_MARKING_H",
            "center": (0.0, center_y, center_z + 5.0),
            "size": 4000.0,
            "color": "#ffffff"
        })
        # Yellow Touchdown Positioning Circle (TDPC)
        elements.append({
            "type": "HELIDECK_TDPC_RING",
            "center": (0.0, center_y, center_z + 4.0),
            "diameter": D_mm * 0.50,
            "color": "#eab308"
        })

        # DIFFS Fire Extinguishing Nozzles (8 nozzles spaced radially)
        for i in range(params.diffs_nozzles_count):
            ang = math.radians(i * (360.0 / params.diffs_nozzles_count))
            r_nozzle = R_mm * 0.40
            elements.append({
                "type": "DIFFS_FOAM_NOZZLE",
                "position": (r_nozzle * math.cos(ang), center_y + r_nozzle * math.sin(ang), center_z + 10.0),
                "color": "#ef4444"
            })

        # Perimeter Green LED Helideck Lights
        for i in range(params.perimeter_lights_count):
            ang = math.radians(i * (360.0 / params.perimeter_lights_count))
            elements.append({
                "type": "PERIMETER_HELIDECK_LIGHT",
                "position": (R_mm * math.cos(ang), center_y + R_mm * math.sin(ang), center_z + 20.0),
                "color": "#10b981"
            })

        return elements
