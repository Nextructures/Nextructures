"""
OpenBIM - Offshore Heavy Lift Rigging Spreader Bar & Spreader Frame Engine (Tekla Component 1081)
Compliant with DNV-ST-N001 / ASME BTH-1 (Design Category B) / API RP 2A / ISO 19901-6.
"""

from __future__ import annotations
import math
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Any, Tuple


class EndCapType(str, Enum):
    WELDED_FIXED = "WELDED_FIXED"             # Welded heavy plate end cap with integrated lugs
    BOLTED_MODULAR = "BOLTED_MODULAR"         # Bolted flanged modular interchangeable end cap


@dataclass
class RiggingSpreaderBarParameters:
    """Design parameters for Offshore Heavy Rigging Spreader Bar (Component 1081)."""
    # Geometry & Capacity
    rated_lift_load_tonnes: float = 160.0      # Rated suspended gross payload (tonnes)
    spreader_span_m: float = 14.0              # Pin-to-pin spreader bar span (m)
    tube_outer_dia_mm: float = 711.2           # 28" OD heavy tubular spreader pipe (mm)
    tube_wall_thk_mm: float = 25.4             # Pipe wall thickness (mm)
    end_cap_type: EndCapType = EndCapType.WELDED_FIXED
    
    # Rigging Geometry & Angles
    sling_angle_deg: float = 60.0              # Top sling angle to horizontal (typically 60\u00b0)
    sling_wire_diameter_mm: float = 96.0       # Top wire rope sling diameter (mm)
    bottom_sling_length_m: float = 4.0         # Lower suspended vertical sling length (m)
    
    # End Lug & Pin Sizing (ASME BTH-1 Category B)
    pin_hole_dia_mm: float = 135.0             # Shackle pin hole diameter (mm)
    lug_plate_thk_mm: float = 70.0             # Main lug plate thickness (mm)
    lug_edge_dist_mm: float = 180.0            # Pin center to plate edge distance (mm)
    cheek_plate_thk_mm: float = 25.0           # Cheek doubler plate thickness each side (mm)
    has_cheek_plates: bool = True              # Twin cheek reinforcement doublers
    
    # Offshore Dynamic & Consequence Factors (DNV-ST-N001)
    daf: float = 1.30                          # Dynamic Amplification Factor
    consequence_factor: float = 1.30           # Consequence Factor (CoF = 1.30 for offshore rigging)
    skew_load_factor: float = 1.10             # Skew Load Factor (SKF = 1.10)
    
    # Material Specification
    steel_grade: str = "S355ML / ASTM A572 Gr 50"
    yield_strength_mpa: float = 355.0          # Minimum yield strength fy (MPa)
    tensile_strength_mpa: float = 490.0        # Ultimate tensile strength fu (MPa)


@dataclass
class RiggingSpreaderBarDesignReport:
    """Engineering verification report for Offshore Heavy Rigging Spreader Bar."""
    factored_gross_load_kn: float
    top_sling_tension_kn: float
    spreader_axial_compression_kn: float
    spreader_bending_moment_knm: float
    
    # Spreader Tubular Section Properties
    spreader_pipe_area_cm2: float
    spreader_slenderness_kl_r: float
    euler_buckling_capacity_kn: float
    axial_compression_utilization: float
    combined_interaction_ratio: float
    
    # Lug Pin Bearing & Shear (ASME BTH-1 Category B)
    effective_lug_thk_mm: float
    pin_bearing_stress_mpa: float
    allowable_pin_bearing_mpa: float
    pin_bearing_utilization: float
    
    lug_tearout_stress_mpa: float
    allowable_lug_tearout_mpa: float
    lug_tearout_utilization: float
    
    # Wire Rope Sling Safety Factor
    sling_mbl_kn: float
    sling_safety_factor: float
    
    adequacy: str
    summary_message: str


class RiggingSpreaderBarEngine:
    """
    Design and 3D modeling engine for Offshore Rigging Spreader Bar (Tekla Component 1081).
    """

    @staticmethod
    def calculate_design(params: RiggingSpreaderBarParameters) -> RiggingSpreaderBarDesignReport:
        # 1. Factored Lift Load per DNV-ST-N001
        W_gross_kn = params.rated_lift_load_tonnes * 9.80665
        factored_load_kn = W_gross_kn * params.daf * params.consequence_factor * params.skew_load_factor
        
        # 2. Rigging Sling Tension & Spreader Axial Compression
        theta_rad = math.radians(params.sling_angle_deg)
        # Vertical load per end:
        V_end_kn = factored_load_kn / 2.0
        T_sling_kn = V_end_kn / math.sin(theta_rad)
        P_comp_kn = T_sling_kn * math.cos(theta_rad) # Spreader internal axial compression
        
        # 3. Spreader Tubular Section Properties
        D_mm = params.tube_outer_dia_mm
        t_mm = params.tube_wall_thk_mm
        r_inner = (D_mm / 2.0) - t_mm
        r_outer = D_mm / 2.0
        
        A_mm2 = math.pi * (r_outer**2 - r_inner**2)
        I_mm4 = (math.pi / 4.0) * (r_outer**4 - r_inner**4)
        r_gyr_mm = math.sqrt(I_mm4 / max(1.0, A_mm2))
        Z_mm3 = I_mm4 / r_outer
        
        # Spreader self-weight bending
        rho_steel = 7850.0 # kg/m3
        w_self_kg_m = (A_mm2 / 1e6) * rho_steel
        w_self_kn_m = (w_self_kg_m * 9.80665 / 1000.0) * params.daf
        L_span_m = params.spreader_span_m
        M_self_knm = (w_self_kn_m * L_span_m**2) / 8.0
        
        # Euler Buckling & AISC 360 / DNV-ST-N001 Beam-Column Check
        E_mpa = 205000.0
        K = 1.0 # Pin-ended
        kl_r = (K * L_span_m * 1000.0) / max(1.0, r_gyr_mm)
        
        # Critical buckling stress Fcr
        Fe_mpa = (math.pi**2 * E_mpa) / (kl_r**2)
        fy = params.yield_strength_mpa
        if kl_r <= 4.71 * math.sqrt(E_mpa / fy):
            Fcr_mpa = (0.658**(fy / Fe_mpa)) * fy
        else:
            Fcr_mpa = 0.877 * Fe_mpa
            
        phi_c = 0.90 # AISC LRFD compression factor
        Pc_kn = (phi_c * Fcr_mpa * A_mm2) / 1000.0
        axial_util = P_comp_kn / max(1.0, Pc_kn)
        
        # Moment capacity Mc
        phi_b = 0.90
        Mc_knm = (phi_b * fy * Z_mm3) / 1e6
        
        # AISC H1-1 Combined Interaction:
        if axial_util >= 0.2:
            interaction_ratio = axial_util + (8.0 / 9.0) * (M_self_knm / max(1.0, Mc_knm))
        else:
            interaction_ratio = (axial_util / 2.0) + (M_self_knm / max(1.0, Mc_knm))
            
        # 4. Lug Pin Bearing & Tear-Out (ASME BTH-1 Design Category B)
        # Total effective lug plate thickness
        t_eff = params.lug_plate_thk_mm
        if params.has_cheek_plates:
            t_eff += 2.0 * params.cheek_plate_thk_mm
            
        d_pin = params.pin_hole_dia_mm - 5.0 # Shackle pin nominal size (~ 5mm clearance)
        bearing_area_mm2 = d_pin * t_eff
        pin_bearing_mpa = (T_sling_kn * 1000.0) / max(100.0, bearing_area_mm2)
        # ASME BTH-1 allowable bearing for Category B (Nd = 1.40): Fp = 1.25 * Fy / 1.40
        allowable_bearing_mpa = (1.25 * fy) / 1.40
        pin_bearing_util = pin_bearing_mpa / max(1.0, allowable_bearing_mpa)
        
        # Tear-out shear area: 2 planes behind pin hole
        edge_dist = params.lug_edge_dist_mm
        tearout_len = max(10.0, edge_dist - (params.pin_hole_dia_mm / 2.0))
        tearout_area_mm2 = 2.0 * tearout_len * t_eff
        tearout_shear_mpa = (T_sling_kn * 1000.0) / max(100.0, tearout_area_mm2)
        # ASME BTH-1 Category B shear: Fv = 0.40 * Fy / 1.40
        allowable_shear_mpa = (0.40 * fy) / 1.40
        tearout_util = tearout_shear_mpa / max(1.0, allowable_shear_mpa)
        
        # Minimum Breaking Load (MBL) approximation for high-strength IWRC grommet / sling:
        # MBL ~ 0.70 * d^2 in kN (d in mm)
        d_wire = params.sling_wire_diameter_mm
        sling_mbl_kn = 0.70 * (d_wire**2)
        sling_sf = sling_mbl_kn / max(1.0, T_sling_kn)
        
        # Overall Adequacy
        max_util = max(interaction_ratio, pin_bearing_util, tearout_util)
        adequacy = "ADEQUATE" if max_util <= 1.0 and sling_sf >= 3.0 else "OVERSTRESSED"
        
        summary = (
            f"Rigging Spreader Bar (Component 1081): Interaction Ratio = {interaction_ratio:.2f} [{adequacy}]. "
            f"Axial Comp = {P_comp_kn:.1f} kN (Util {axial_util:.2f}), "
            f"Pin Bearing = {pin_bearing_util:.2f}, Tear-out = {tearout_util:.2f}, Sling SF = {sling_sf:.2f}."
        )
        
        return RiggingSpreaderBarDesignReport(
            factored_gross_load_kn=round(factored_load_kn, 1),
            top_sling_tension_kn=round(T_sling_kn, 1),
            spreader_axial_compression_kn=round(P_comp_kn, 1),
            spreader_bending_moment_knm=round(M_self_knm, 1),
            spreader_pipe_area_cm2=round(A_mm2 / 100.0, 1),
            spreader_slenderness_kl_r=round(kl_r, 1),
            euler_buckling_capacity_kn=round(Pc_kn, 1),
            axial_compression_utilization=round(axial_util, 3),
            combined_interaction_ratio=round(interaction_ratio, 3),
            effective_lug_thk_mm=round(t_eff, 1),
            pin_bearing_stress_mpa=round(pin_bearing_mpa, 1),
            allowable_pin_bearing_mpa=round(allowable_bearing_mpa, 1),
            pin_bearing_utilization=round(pin_bearing_util, 3),
            lug_tearout_stress_mpa=round(tearout_shear_mpa, 1),
            allowable_lug_tearout_mpa=round(allowable_shear_mpa, 1),
            lug_tearout_utilization=round(tearout_util, 3),
            sling_mbl_kn=round(sling_mbl_kn, 1),
            sling_safety_factor=round(sling_sf, 2),
            adequacy=adequacy,
            summary_message=summary
        )

    @staticmethod
    def generate_spreader_bar_elements(
        origin: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        params: RiggingSpreaderBarParameters = None
    ) -> List[Dict[str, Any]]:
        """
        Generates 3D CAD elements for Offshore Rigging Spreader Bar & Slings (Tekla Component 1081).
        """
        if isinstance(origin, RiggingSpreaderBarParameters):
            params = origin
            origin = (0.0, 0.0, 0.0)
        elif params is None:
            params = RiggingSpreaderBarParameters()
            
        ox, oy, oz = origin
        L = params.spreader_span_m * 1000.0   # mm
        D = params.tube_outer_dia_mm          # mm
        t = params.tube_wall_thk_mm           # mm
        theta_rad = math.radians(params.sling_angle_deg)
        
        elements: List[Dict[str, Any]] = []
        elem_id = 81000
        
        # 1. Main Tubular Spreader Bar (Horizontal along X axis)
        elem_id += 1
        elements.append({
            "id": elem_id,
            "name": f"SPREADER_BAR_CHS{int(D)}x{t}",
            "type": "BEAM",
            "profile": f"CHS{int(D)}x{t}",
            "material": params.steel_grade,
            "class": "13", # Tekla vivid yellow / gold high-visibility rigging
            "cx": ox,
            "cy": oy,
            "cz": oz,
            "dx": L,
            "dy": D,
            "dz": D,
            "color": "#eab308"
        })
        
        # 2. End Cap Assemblies (Port & Starboard)
        end_cap_thk = 50.0
        for side, sign in [("Port", -1), ("Starboard", 1)]:
            end_x = ox + sign * (L / 2.0)
            elem_id += 1
            elements.append({
                "id": elem_id,
                "name": f"SPREADER_END_CAP_{side.upper()}",
                "type": "PLATE",
                "profile": f"PL{int(end_cap_thk)}*{int(D + 100.0)}*{int(D + 100.0)}",
                "material": params.steel_grade,
                "class": "1",
                "cx": end_x,
                "cy": oy,
                "cz": oz,
                "dx": end_cap_thk,
                "dy": D + 100.0,
                "dz": D + 100.0,
                "color": "#334155" # Slate gray end cap
            })
            
            # Upper Inclined Sling Lift Lug
            elem_id += 1
            lug_thk = params.lug_plate_thk_mm
            lug_h = 450.0
            elements.append({
                "id": elem_id,
                "name": f"UPPER_SLING_LUG_{side.upper()}",
                "type": "PLATE",
                "profile": f"PL{int(lug_thk)}*350*{int(lug_h)}",
                "material": params.steel_grade,
                "class": "2",
                "cx": end_x - sign * 150.0,
                "cy": oy,
                "cz": oz + D / 2.0 + lug_h / 2.0,
                "dx": 350.0,
                "dy": lug_thk,
                "dz": lug_h,
                "color": "#ef4444" # Red rigging lug
            })
            
            # Lower Vertical Load Strop Lug
            elem_id += 1
            elements.append({
                "id": elem_id,
                "name": f"LOWER_LOAD_LUG_{side.upper()}",
                "type": "PLATE",
                "profile": f"PL{int(lug_thk)}*300*350",
                "material": params.steel_grade,
                "class": "2",
                "cx": end_x - sign * 150.0,
                "cy": oy,
                "cz": oz - (D / 2.0 + 175.0),
                "dx": 300.0,
                "dy": lug_thk,
                "dz": 350.0,
                "color": "#dc2626"
            })
            
            # Shackle Pin Cylinders (Upper and Lower)
            pin_dia = params.pin_hole_dia_mm - 5.0
            elem_id += 1
            elements.append({
                "id": elem_id,
                "name": f"SHACKLE_PIN_{side.upper()}",
                "type": "COLUMN",
                "profile": f"ROUND{int(pin_dia)}",
                "material": "Alloy Steel Gr 8.8",
                "class": "7",
                "cx": end_x - sign * 150.0,
                "cy": oy,
                "cz": oz + D / 2.0 + lug_h - 100.0,
                "dx": pin_dia,
                "dy": pin_dia,
                "dz": lug_thk + 100.0,
                "color": "#f97316" # Orange shackle pin
            })

        # 3. Top Inclined Lift Slings Meeting at Master Crane Hook Ring
        # Sling apex height above spreader center
        apex_h = (L / 2.0) * math.tan(theta_rad)
        apex_z = oz + D / 2.0 + 350.0 + apex_h
        
        # Master Hook Ring Link
        elem_id += 1
        elements.append({
            "id": elem_id,
            "name": "CRANE_MASTER_HOOK_RING",
            "type": "BEAM",
            "profile": "TORUS_600x120",
            "material": "Grade 100 Forged Alloy",
            "class": "7",
            "cx": ox,
            "cy": oy,
            "cz": apex_z,
            "dx": 600.0,
            "dy": 120.0,
            "dz": 600.0,
            "color": "#f97316"
        })
        
        # Top Slings (Port and Starboard lines)
        sling_d = params.sling_wire_diameter_mm
        for side, sign in [("Port", -1), ("Starboard", 1)]:
            elem_id += 1
            lug_top_x = ox + sign * (L / 2.0 - 150.0)
            lug_top_z = oz + D / 2.0 + 350.0
            mid_sling_x = (lug_top_x + ox) / 2.0
            mid_sling_z = (lug_top_z + apex_z) / 2.0
            sling_len = math.hypot(abs(lug_top_x - ox), apex_h)
            
            elements.append({
                "id": elem_id,
                "name": f"TOP_RIGGING_SLING_{side.upper()}",
                "type": "BEAM",
                "profile": f"WIRE{int(sling_d)}",
                "material": "Galvanized Steel Wire Rope EIPS",
                "class": "6",
                "cx": mid_sling_x,
                "cy": oy,
                "cz": mid_sling_z,
                "dx": sling_len,
                "dy": sling_d,
                "dz": sling_d,
                "color": "#0284c7" # Sky blue wire sling
            })

        # 4. Lower Vertical Load Slings Hanging Down
        bot_sling_len = params.bottom_sling_length_m * 1000.0
        for side, sign in [("Port", -1), ("Starboard", 1)]:
            elem_id += 1
            bot_x = ox + sign * (L / 2.0 - 150.0)
            bot_z = oz - D / 2.0 - 350.0 - bot_sling_len / 2.0
            elements.append({
                "id": elem_id,
                "name": f"BOTTOM_VERTICAL_SLING_{side.upper()}",
                "type": "BEAM",
                "profile": f"WIRE{int(sling_d * 0.9)}",
                "material": "Grommet Sling IWRC",
                "class": "6",
                "cx": bot_x,
                "cy": oy,
                "cz": bot_z,
                "dx": sling_d * 0.9,
                "dy": sling_d * 0.9,
                "dz": bot_sling_len,
                "color": "#0284c7"
            })

        return elements
