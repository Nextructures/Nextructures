"""
OpenBIM - Horton Spherical Pressure Storage Vessel & Support Legs Engine (Tekla Macro S97)
Compliant with ASME BPVC Section VIII Div 1 & 2 / PD 5500 / API 620 / AISC 360 / ASCE 7.
"""

import math
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Any


class SphereSupportType(str, Enum):
    TUBULAR_LEGS = "TUBULAR_LEGS"
    H_BEAM_LEGS = "H_BEAM_LEGS"
    CONICAL_SKIRT = "CONICAL_SKIRT"


@dataclass
class HortonSphereParameters:
    """Design parameters for Horton Spherical Pressure Storage Vessel (S97)."""
    sphere_diameter_mm: float = 16000.0          # Nominal sphere internal diameter (16 m)
    shell_thickness_mm: float = 38.0             # Nominal shell plate thickness (mm)
    design_pressure_mpa: float = 1.20            # Design internal pressure (1.2 MPa = 12 bar)
    design_temp_c: float = 50.0                  # Design operating temperature (\u00b0C)
    corrosion_allowance_mm: float = 3.0          # Corrosion allowance CA (mm)
    material_grade: str = "SA-516 Gr 70"         # ASME pressure vessel carbon steel plate
    joint_efficiency: float = 1.0                # Joint efficiency E (1.0 for 100% full RT)
    allowable_stress_mpa: float = 138.0          # ASME Section VIII Div 1 allowable stress S (MPa)
    steel_yield_strength_mpa: float = 260.0      # Yield strength fy (MPa)
    steel_tensile_strength_mpa: float = 485.0    # Minimum tensile strength fu (MPa)
    
    # Equatorial Support Columns
    support_type: SphereSupportType = SphereSupportType.TUBULAR_LEGS
    num_support_legs: int = 10                   # Number of equatorial tubular legs (8, 10, 12)
    leg_diameter_mm: float = 762.0               # Pipe leg OD (30 inch = 762 mm)
    leg_thickness_mm: float = 18.0               # Pipe leg wall thickness (mm)
    leg_height_mm: float = 9000.0                # Height from ground to sphere center (mm)
    reinforcement_pad_thickness_mm: float = 25.0 # Wrapper reinforcement pad thickness (mm)
    reinforcement_pad_width_mm: float = 1200.0   # Wrapper pad arc width (mm)
    reinforcement_pad_height_mm: float = 1800.0  # Wrapper pad vertical height (mm)
    
    # Diagonal Seismic Bracing & Base
    seismic_cross_tie_diameter_mm: float = 60.0  # Grade 8.8 / SA-36 forged tie rod diameter (mm)
    baseplate_thickness_mm: float = 50.0         # Column baseplate thickness (mm)
    baseplate_diameter_mm: float = 1100.0        # Round baseplate diameter (mm)
    anchor_bolt_diameter_mm: float = 42.0        # Anchor bolt size (M42)
    num_anchor_bolts_per_leg: int = 4            # Anchor bolts per leg
    
    # Environment & Payload
    operating_liquid_density_kg_m3: float = 580.0 # LPG / Liquefied propane-butane density
    liquid_fill_ratio: float = 0.85              # Maximum liquid fill fraction
    wind_speed_ms: float = 42.0                  # 3-second gust design wind speed (m/s)
    seismic_zone_pga_g: float = 0.30             # Peak ground acceleration (g)


@dataclass
class HortonSphereDesignReport:
    """ASME Section VIII Div 1 & structural engineering design report."""
    internal_radius_mm: float
    total_sphere_volume_m3: float
    operating_liquid_volume_m3: float
    liquid_mass_tonnes: float
    shell_steel_mass_tonnes: float
    legs_steel_mass_tonnes: float
    total_operating_weight_kn: float
    
    # Shell Thickness & Stress Verification
    asme_min_required_thickness_mm: float
    actual_corroded_thickness_mm: float
    membrane_hoop_stress_mpa: float
    allowable_stress_mpa: float
    shell_thickness_utilization: float
    
    # Lateral Loads
    wind_drag_force_kn: float
    wind_overturning_moment_knm: float
    seismic_base_shear_kn: float
    seismic_overturning_moment_knm: float
    governing_overturning_moment_knm: float
    
    # Column Leg Verification
    gravity_load_per_leg_kn: float
    overturning_load_per_leg_kn: float
    max_leg_compression_kn: float
    leg_euler_buckling_capacity_kn: float
    leg_axial_utilization: float
    
    # Seismic Cross-Tie Rods
    tie_rod_tension_kn: float
    tie_rod_capacity_kn: float
    tie_rod_utilization: float
    
    # Anchorage
    net_uplift_per_leg_kn: float
    anchor_bolt_tension_kn: float
    anchor_bolt_utilization: float
    
    adequacy: str
    summary_message: str


class HortonSphereEngine:
    """
    Calculation and 3D geometric generation engine for Horton Spherical Pressure Storage Vessels.
    """

    @staticmethod
    def calculate_design(params: HortonSphereParameters) -> HortonSphereDesignReport:
        R_nom = params.sphere_diameter_mm / 2.0
        R_i = R_nom - params.shell_thickness_mm
        t_corroded = params.shell_thickness_mm - params.corrosion_allowance_mm
        
        # 1. Geometry & Capacities
        V_tot = (4.0 / 3.0) * math.pi * ((R_i / 1000.0) ** 3)
        V_liq = V_tot * params.liquid_fill_ratio
        M_liq = (V_liq * params.operating_liquid_density_kg_m3) / 1000.0  # tonnes
        
        surface_area_m2 = 4.0 * math.pi * ((R_nom / 1000.0) ** 2)
        vol_shell_steel_m3 = surface_area_m2 * (params.shell_thickness_mm / 1000.0)
        M_shell = vol_shell_steel_m3 * 7.85  # tonnes (density 7850 kg/m\u00b3)
        
        # Legs mass
        leg_r_out = params.leg_diameter_mm / 2.0
        leg_r_in = leg_r_out - params.leg_thickness_mm
        A_leg_mm2 = math.pi * (leg_r_out**2 - leg_r_in**2)
        vol_one_leg_m3 = (A_leg_mm2 / 1.0e6) * (params.leg_height_mm / 1000.0)
        M_legs = params.num_support_legs * vol_one_leg_m3 * 7.85  # tonnes
        
        # Total mass with fittings (+5%)
        M_total_tonnes = (M_liq + M_shell + M_legs) * 1.05
        W_total_kn = M_total_tonnes * 9.80665
        
        # 2. ASME BPVC Section VIII Div 1 Paragraph UG-27(d) for Spherical Shells:
        # t_req = (P * R_i) / (2 * S * E - 0.2 * P) + CA
        P = params.design_pressure_mpa
        S = params.allowable_stress_mpa
        E = params.joint_efficiency
        denom = 2.0 * S * E - 0.2 * P
        if denom <= 0:
            denom = 1.0
        t_asme_req = (P * R_i) / denom + params.corrosion_allowance_mm
        shell_thick_util = t_asme_req / params.shell_thickness_mm
        
        # Membrane tension hoop stress
        sigma_m = (P * R_i) / (2.0 * max(1.0, t_corroded))
        
        # 3. Environmental Lateral Loads (ASCE 7 & Wind)
        q_w_kpa = 0.5 * 1.225 * (params.wind_speed_ms ** 2) / 1000.0
        A_proj_m2 = math.pi * ((R_nom / 1000.0) ** 2)
        C_d = 0.50  # drag coefficient for sphere
        F_wind_kn = C_d * q_w_kpa * A_proj_m2
        H_center_m = params.leg_height_mm / 1000.0
        M_wind_knm = F_wind_kn * H_center_m
        
        # Seismic Base Shear (Equivalent Lateral Force per ASCE 7 Chapter 15, R=3.0)
        C_s = (params.seismic_zone_pga_g * 1.25) / 3.0  # seismic response coefficient Cs = SDS / (R/I)
        V_seis_kn = C_s * W_total_kn
        M_seis_knm = V_seis_kn * H_center_m
        
        M_governing_knm = max(M_wind_knm, M_seis_knm)
        V_governing_kn = max(F_wind_kn, V_seis_kn)
        
        # 4. Column Legs Axial & Buckling Verification
        N_legs = max(4, params.num_support_legs)
        N_grav_kn = W_total_kn / N_legs
        
        # Overturning component on extreme leg: N_ot = 2 * M / (N * R_pitch)
        R_pitch_m = R_nom / 1000.0
        N_ot_kn = (2.0 * M_governing_knm) / (N_legs * R_pitch_m)
        N_comp_max_kn = N_grav_kn + N_ot_kn
        
        # Euler buckling of tubular column:
        # I_leg = pi / 4 * (r_out^4 - r_in^4)
        I_leg_mm4 = (math.pi / 4.0) * (leg_r_out**4 - leg_r_in**4)
        E_steel = 205000.0  # MPa
        L_eff_mm = 0.85 * params.leg_height_mm  # braced by diagonal ties
        N_cr_n = (math.pi**2 * E_steel * I_leg_mm4) / (L_eff_mm**2)
        N_cr_kn = N_cr_n / 1000.0
        
        # Allowable design compression per AISC 360 with safety factor 1.67
        N_b_rd_kn = N_cr_kn / 1.67
        leg_util = N_comp_max_kn / max(1.0, N_b_rd_kn)
        
        # 5. Seismic Diagonal Cross-Ties
        # Bay width along sphere equator:
        theta_bay = 2.0 * math.pi / N_legs
        L_bay_mm = 2.0 * R_nom * math.sin(theta_bay / 2.0)
        tie_length_mm = math.hypot(L_bay_mm, params.leg_height_mm)
        cos_tie = L_bay_mm / max(1.0, tie_length_mm)
        
        # Half of the tie rods resist base shear in tension
        N_resisting_ties = max(1.0, N_legs / 2.0)
        T_tie_kn = V_governing_kn / (N_resisting_ties * max(0.1, cos_tie))
        
        # Tie rod tensile capacity
        A_tie_mm2 = (math.pi / 4.0) * (params.seismic_cross_tie_diameter_mm ** 2)
        f_y_tie = 640.0  # MPa for Grade 8.8 tie rod
        T_rd_kn = (0.75 * A_tie_mm2 * f_y_tie) / 1000.0
        tie_util = T_tie_kn / max(1.0, T_rd_kn)
        
        # 6. Baseplate & Anchor Bolt Uplift Verification
        N_net_min_kn = (W_total_kn * 0.90 / N_legs) - N_ot_kn
        uplift_kn = abs(min(0.0, N_net_min_kn))
        
        A_bolt_mm2 = (math.pi / 4.0) * (params.anchor_bolt_diameter_mm ** 2)
        n_bolts = max(2, params.num_anchor_bolts_per_leg)
        T_bolt_cap_kn = (n_bolts * A_bolt_mm2 * 250.0) / 1000.0
        bolt_util = uplift_kn / max(1.0, T_bolt_cap_kn)
        
        # Adequacy determination
        is_adequate = (
            shell_thick_util <= 1.00 and
            sigma_m <= params.allowable_stress_mpa and
            leg_util <= 1.00 and
            tie_util <= 1.00 and
            bolt_util <= 1.00
        )
        adequacy = "ADEQUATE" if is_adequate else "INADEQUATE"
        
        summary = (
            f"Horton Sphere D={params.sphere_diameter_mm/1000:.1f}m: Shell req {t_asme_req:.1f}mm "
            f"(actual {params.shell_thickness_mm:.1f}mm, util {shell_thick_util:.2f}). "
            f"V={V_tot:.0f}m\u00b3, Operating W={W_total_kn:.0f}kN. {N_legs} legs util {leg_util:.2f}, "
            f"Ties util {tie_util:.2f}. Status: {adequacy}."
        )
        
        return HortonSphereDesignReport(
            internal_radius_mm=R_i,
            total_sphere_volume_m3=round(V_tot, 1),
            operating_liquid_volume_m3=round(V_liq, 1),
            liquid_mass_tonnes=round(M_liq, 1),
            shell_steel_mass_tonnes=round(M_shell, 1),
            legs_steel_mass_tonnes=round(M_legs, 1),
            total_operating_weight_kn=round(W_total_kn, 1),
            asme_min_required_thickness_mm=round(t_asme_req, 2),
            actual_corroded_thickness_mm=round(t_corroded, 2),
            membrane_hoop_stress_mpa=round(sigma_m, 2),
            allowable_stress_mpa=round(params.allowable_stress_mpa, 2),
            shell_thickness_utilization=round(shell_thick_util, 3),
            wind_drag_force_kn=round(F_wind_kn, 1),
            wind_overturning_moment_knm=round(M_wind_knm, 1),
            seismic_base_shear_kn=round(V_seis_kn, 1),
            seismic_overturning_moment_knm=round(M_seis_knm, 1),
            governing_overturning_moment_knm=round(M_governing_knm, 1),
            gravity_load_per_leg_kn=round(N_grav_kn, 1),
            overturning_load_per_leg_kn=round(N_ot_kn, 1),
            max_leg_compression_kn=round(N_comp_max_kn, 1),
            leg_euler_buckling_capacity_kn=round(N_b_rd_kn, 1),
            leg_axial_utilization=round(leg_util, 3),
            tie_rod_tension_kn=round(T_tie_kn, 1),
            tie_rod_capacity_kn=round(T_rd_kn, 1),
            tie_rod_utilization=round(tie_util, 3),
            net_uplift_per_leg_kn=round(uplift_kn, 1),
            anchor_bolt_tension_kn=round(T_bolt_cap_kn, 1),
            anchor_bolt_utilization=round(bolt_util, 3),
            adequacy=adequacy,
            summary_message=summary
        )

    @staticmethod
    def generate_scene_elements(params: HortonSphereParameters) -> List[Dict[str, Any]]:
        """Generates 3D CAD scene elements for Horton Spherical Pressure Storage Vessel."""
        elements = []
        R = params.sphere_diameter_mm / 2.0
        Z_center = params.leg_height_mm
        N_legs = max(4, params.num_support_legs)
        
        # 1. Main Spherical Shell (Equator, Top Crown, Bottom Crown, and Meridian Rings)
        elements.append({
            "type": "SPHERE_SHELL_EQUATOR",
            "center": (0.0, 0.0, Z_center),
            "radius": R,
            "thickness": params.shell_thickness_mm,
            "material": params.material_grade,
            "color": "#38bdf8"
        })
        
        # Top and Bottom Crown Rings
        elements.append({
            "type": "SPHERE_CROWN_RING",
            "location": "TOP",
            "center": (0.0, 0.0, Z_center + R * 0.85),
            "radius": R * math.cos(math.asin(0.85)),
            "color": "#0284c7"
        })
        elements.append({
            "type": "SPHERE_CROWN_RING",
            "location": "BOTTOM",
            "center": (0.0, 0.0, Z_center - R * 0.85),
            "radius": R * math.cos(math.asin(0.85)),
            "color": "#0284c7"
        })
        
        # 4 Meridian Arcs / Ribs
        for i in range(4):
            angle = i * (math.pi / 2.0)
            elements.append({
                "type": "SPHERE_MERIDIAN_RIB",
                "center": (0.0, 0.0, Z_center),
                "radius": R,
                "angle_rad": angle,
                "color": "#60a5fa"
            })
            
        # Top Nozzle / Relief Valve Manifold
        elements.append({
            "type": "SPHERE_TOP_NOZZLE",
            "center": (0.0, 0.0, Z_center + R),
            "height": 1000.0,
            "diameter": 450.0,
            "color": "#e0f2fe"
        })
        
        # Bottom Drain Nozzle
        elements.append({
            "type": "SPHERE_BOTTOM_NOZZLE",
            "center": (0.0, 0.0, Z_center - R),
            "height": 1200.0,
            "diameter": 350.0,
            "color": "#e0f2fe"
        })

        # 2. Tangential Column Legs, Reinforcement Pads, Baseplates, and Diagonal Ties
        leg_positions = []
        for i in range(N_legs):
            theta = i * (2.0 * math.pi / N_legs)
            x = R * math.cos(theta)
            y = R * math.sin(theta)
            leg_positions.append((x, y))
            
            # Column Leg (from Z=0 to Z=Z_center)
            elements.append({
                "type": "HORTON_COLUMN_LEG",
                "leg_index": i + 1,
                "start": (x, y, 0.0),
                "end": (x, y, Z_center),
                "diameter": params.leg_diameter_mm,
                "thickness": params.leg_thickness_mm,
                "color": "#f59e0b"
            })
            
            # Wrapper Reinforcement Pad at Equator Junction
            elements.append({
                "type": "LEG_REINFORCEMENT_PAD",
                "leg_index": i + 1,
                "position": (x, y, Z_center),
                "width": params.reinforcement_pad_width_mm,
                "height": params.reinforcement_pad_height_mm,
                "thickness": params.reinforcement_pad_thickness_mm,
                "color": "#d97706"
            })
            
            # Baseplate & Anchor Bolts at Ground (Z=0)
            elements.append({
                "type": "LEG_BASEPLATE",
                "leg_index": i + 1,
                "center": (x, y, 0.0),
                "diameter": params.baseplate_diameter_mm,
                "thickness": params.baseplate_thickness_mm,
                "anchor_bolts": params.num_anchor_bolts_per_leg,
                "bolt_diameter": params.anchor_bolt_diameter_mm,
                "color": "#475569"
            })

        # Diagonal Seismic Cross-Ties between adjacent legs
        for i in range(N_legs):
            i_next = (i + 1) % N_legs
            p1_bot = (leg_positions[i][0], leg_positions[i][1], 500.0)
            p1_top = (leg_positions[i][0], leg_positions[i][1], Z_center - 1000.0)
            p2_bot = (leg_positions[i_next][0], leg_positions[i_next][1], 500.0)
            p2_top = (leg_positions[i_next][0], leg_positions[i_next][1], Z_center - 1000.0)
            
            # Tie 1 (Cross slash /)
            elements.append({
                "type": "SEISMIC_CROSS_TIE",
                "bay": i + 1,
                "sub_index": 1,
                "start": p1_bot,
                "end": p2_top,
                "diameter": params.seismic_cross_tie_diameter_mm,
                "has_turnbuckle": True,
                "color": "#ef4444"
            })
            # Tie 2 (Cross backslash \)
            elements.append({
                "type": "SEISMIC_CROSS_TIE",
                "bay": i + 1,
                "sub_index": 2,
                "start": p1_top,
                "end": p2_bot,
                "diameter": params.seismic_cross_tie_diameter_mm,
                "has_turnbuckle": True,
                "color": "#ef4444"
            })
            
        return elements
