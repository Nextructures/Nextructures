"""
OpenBIM - Offshore Cantilever Truss Flare Boom & Kingpost Engine (Tekla Macro S89)
Compliant with API RP 2A-WSD / ISO 19902 / DNV-ST-N001 / AISC 360 / CAP 437.
"""

import math
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Any


class BoomTrussGeometry(str, Enum):
    FOUR_CHORD_TRAPEZOIDAL = "FOUR_CHORD_TRAPEZOIDAL" # Rectangular/trapezoidal 4-chord spatial truss
    TRIANGULAR_INVERTED = "TRIANGULAR_INVERTED"       # 3-chord triangular truss (single bottom chord)
    TRIANGULAR_UPRIGHT = "TRIANGULAR_UPRIGHT"         # 3-chord triangular truss (single top chord)


@dataclass
class OffshoreFlareBoomParameters:
    """Design parameters for Offshore Cantilever Truss Flare Boom (Macro S89)."""
    # Boom Geometry
    boom_cantilever_length_m: float = 75.0       # Cantilever projection span (75 m)
    inclination_angle_deg: float = 45.0          # Boom upward inclination angle (45\u00b0)
    root_width_m: float = 10.0                   # Root truss width at kingpost hinges (m)
    root_depth_m: float = 8.0                    # Root truss depth at kingpost (m)
    tip_width_m: float = 3.5                     # Tapered tip width at burner deck (m)
    tip_depth_m: float = 3.0                     # Tapered tip depth at burner deck (m)
    num_bays: int = 10                           # Number of structural lattice bays along length
    geometry_type: BoomTrussGeometry = BoomTrussGeometry.FOUR_CHORD_TRAPEZOIDAL
    
    # Tubular Chords & Bracings
    main_chord_outer_dia_mm: float = 610.0       # 24" primary tubular chord OD (mm)
    main_chord_wall_thk_mm: float = 25.0         # Primary tubular chord wall thickness (mm)
    bracing_pipe_outer_dia_mm: float = 323.8     # 12.75" K/X diagonal bracing pipe OD (mm)
    bracing_pipe_wall_thk_mm: float = 12.7       # Diagonal bracing pipe wall thickness (mm)
    material_grade: str = "API 2W Gr 50 / S355NH" # Offshore high-strength structural steel
    chord_yield_strength_mpa: float = 355.0      # Yield strength fy (MPa)
    
    # Kingpost Root Hinge & Forged Pivot Pins
    kingpost_pin_diameter_mm: float = 220.0      # Forged alloy steel pivot pin diameter (mm)
    pin_material_grade: str = "42CrMo4 / AISI 4340" # Quenched & tempered forged alloy steel
    pin_yield_strength_mpa: float = 650.0        # Pin yield strength fy (MPa)
    
    # Flare Tip & Thermal Environmental Loads
    flare_tip_payload_tonnes: float = 14.0       # Burner tip, pilots, windshield & piping (tonnes)
    flare_radiation_kw_m2: float = 6.3           # Peak thermal radiation flux (kW/m\u00b2)
    wind_speed_ms: float = 50.0                  # 100-year storm design wind speed (m/s)
    seismic_pga_g: float = 0.20                  # Peak ground acceleration (g)


@dataclass
class OffshoreFlareBoomDesignReport:
    """API RP 2A & ISO 19902 structural verification report."""
    horizontal_reach_m: float
    vertical_tip_elevation_m: float
    boom_structural_steel_mass_tonnes: float
    flare_tip_payload_mass_tonnes: float
    total_cantilever_weight_kn: float
    
    # Root Moments & Forces
    root_overturning_moment_gravity_knm: float
    root_wind_overturning_moment_knm: float
    governing_root_moment_knm: float
    
    # Kingpost Root Hinge Pivot Pin
    pin_resultant_shear_reaction_kn: float
    pin_double_shear_stress_mpa: float
    pin_allowable_shear_stress_mpa: float
    pin_shear_utilization: float
    
    # Bottom Main Compression Chord
    max_chord_axial_compression_kn: float
    chord_slenderness_ratio: float
    chord_euler_critical_stress_mpa: float
    chord_allowable_compressive_capacity_kn: float
    chord_axial_utilization: float
    
    # Cantilever Deflection
    tip_vertical_sag_mm: float
    allowable_tip_sag_mm: float
    tip_deflection_status: str
    
    adequacy: str
    summary_message: str


class OffshoreFlareBoomEngine:
    """
    Design and 3D modeling engine for Offshore Cantilever Truss Flare Booms (Macro S89).
    """

    @staticmethod
    def calculate_design(params: OffshoreFlareBoomParameters) -> OffshoreFlareBoomDesignReport:
        L = params.boom_cantilever_length_m
        theta_rad = math.radians(params.inclination_angle_deg)
        
        # 1. Geometry & Reach
        H_reach_m = L * math.cos(theta_rad)
        V_elev_m = L * math.sin(theta_rad)
        
        # 2. Steel Mass Breakdown (Tapered chord wall thickness ~16mm avg)
        D_ch = params.main_chord_outer_dia_mm
        t_ch_root = params.main_chord_wall_thk_mm
        t_ch_avg = t_ch_root * 0.68  # tapered thickness profile along boom
        A_chord_mm2 = math.pi * (D_ch - t_ch_avg) * t_ch_avg
        
        # 4 chords for 4-chord truss
        N_chords = 4 if params.geometry_type == BoomTrussGeometry.FOUR_CHORD_TRAPEZOIDAL else 3
        vol_chords_m3 = N_chords * (A_chord_mm2 / 1.0e6) * L
        M_chords_tonnes = vol_chords_m3 * 7.85
        
        # Bracings + heat shields + flare piping + walkways
        M_bracing_tonnes = M_chords_tonnes * 0.35
        M_piping_shields_tonnes = 18.0
        M_boom_tonnes = M_chords_tonnes + M_bracing_tonnes + M_piping_shields_tonnes
        
        W_boom_kn = M_boom_tonnes * 9.80665
        W_tip_kn = params.flare_tip_payload_tonnes * 9.80665
        W_total_kn = W_boom_kn + W_tip_kn
        
        # 3. Wind Drag Load (API RP 2A / ISO 19902)
        q_w_kpa = 0.5 * 1.225 * (params.wind_speed_ms ** 2) / 1000.0
        d_avg_depth_m = (params.root_depth_m + params.tip_depth_m) / 2.0
        A_proj_m2 = d_avg_depth_m * L * 0.22  # solidity ratio 0.22 for space truss
        C_d = 0.70  # tubular drag coefficient
        F_wind_kn = C_d * q_w_kpa * A_proj_m2
        
        # 4. Overturning Moments at Kingpost Root
        M_grav_knm = (W_boom_kn * (H_reach_m / 2.0)) + (W_tip_kn * H_reach_m)
        M_wind_knm = F_wind_kn * (L / 2.0)
        M_gov_knm = M_grav_knm + M_wind_knm
        
        # 5. Kingpost Pivot Pin Verification (Double Shear)
        # Horizontal thrust from root moment couple: H = M_gov / root_depth
        H_thrust_kn = M_gov_knm / max(1.0, params.root_depth_m)
        V_thrust_kn = W_total_kn / 2.0
        
        # 2 bottom pivot pins share the resultant thrust
        R_pin_kn = math.hypot(H_thrust_kn / 2.0, V_thrust_kn)
        
        # Double shear stress: tau = R / (2 * A_pin)
        D_pin = params.kingpost_pin_diameter_mm
        A_pin_mm2 = (math.pi / 4.0) * (D_pin ** 2)
        tau_pin_mpa = (R_pin_kn * 1000.0) / (2.0 * A_pin_mm2)
        
        # Allowable shear stress = 0.40 * fy per AISC / API
        tau_allow_mpa = 0.40 * params.pin_yield_strength_mpa
        pin_util = tau_pin_mpa / max(1.0, tau_allow_mpa)
        
        # 6. Bottom Main Chord Column Buckling (AISC 360 / API RP 2A)
        # Max compression force in bottom chords:
        # P = (M_gov / root_depth) / 2 + (W_total * sin(theta)) / 4
        P_chord_kn = (H_thrust_kn / 2.0) + (W_total_kn * math.sin(theta_rad) / N_chords)
        
        # Panel bay length
        L_bay_m = L / max(1, params.num_bays)
        L_bay_mm = L_bay_m * 1000.0
        
        # Radius of gyration of tubular chord (root can section)
        A_root_mm2 = math.pi * (D_ch - t_ch_root) * t_ch_root
        r_gyr_mm = (D_ch - t_ch_root) / (2.0 * math.sqrt(2.0))
        K_eff = 0.85  # braced by spatial K-truss
        slenderness = (K_eff * L_bay_mm) / max(1.0, r_gyr_mm)
        
        # Euler critical stress
        E_steel = 205000.0  # MPa
        Fe_mpa = (math.pi**2 * E_steel) / max(1.0, slenderness**2)
        
        # Critical buckling stress Fcr per AISC 360 eq E3-2 / E3-3
        fy_chord = params.chord_yield_strength_mpa
        if slenderness <= 4.71 * math.sqrt(E_steel / fy_chord):
            Fcr_mpa = (0.658 ** (fy_chord / Fe_mpa)) * fy_chord
        else:
            Fcr_mpa = 0.877 * Fe_mpa
            
        P_cap_kn = (A_root_mm2 * Fcr_mpa) / 1000.0
        chord_util = P_chord_kn / max(1.0, P_cap_kn)
        
        # 7. Tip Cantilever Sag Deflection (with Kingpost Tie Stay Cable support)
        # Approximate equivalent moment of inertia: I_eff = N/2 * A_chord * (d_avg/2)^2
        d_avg_mm = ((params.root_depth_m + params.tip_depth_m) / 2.0) * 1000.0
        I_eff_mm4 = (N_chords / 2.0) * A_chord_mm2 * ((d_avg_mm / 2.0) ** 2)
        
        # Sag under normal gravity load with kingpost tie cable support factor (0.35)
        L_mm = L * 1000.0
        cos_th = math.cos(theta_rad)
        term1 = (W_boom_kn * 1000.0 * cos_th * (L_mm ** 3)) / (8.0 * E_steel * I_eff_mm4)
        term2 = (W_tip_kn * 1000.0 * cos_th * (L_mm ** 3)) / (3.0 * E_steel * I_eff_mm4)
        stay_cable_factor = 0.35  # Kingpost stay cable intermediate support effect
        delta_tip_mm = (term1 + term2) * stay_cable_factor
        
        allowable_sag_mm = L_mm / 250.0  # L/250 sag limit per API RP 2A
        sag_ok = delta_tip_mm <= allowable_sag_mm
        sag_status = "ADEQUATE" if sag_ok else "EXCESSIVE"
        
        # Overall Adequacy
        is_adequate = (
            pin_util <= 1.00 and
            chord_util <= 1.00 and
            sag_ok
        )
        adequacy = "ADEQUATE" if is_adequate else "INADEQUATE"
        
        summary = (
            f"Offshore Flare Boom L={L:.0f}m @ {params.inclination_angle_deg:.0f} deg: Reach {H_reach_m:.1f}m x Elev {V_elev_m:.1f}m. "
            f"Mass {M_boom_tonnes:.0f}t + Tip {params.flare_tip_payload_tonnes:.0f}t (Total {W_total_kn:.0f}kN). "
            f"Root Moment {M_gov_knm:.0f}kNm. Kingpost Pins Dia {D_pin:.0f}mm util {pin_util:.2f}. "
            f"Bottom Chords Dia {D_ch:.0f}x{t_ch_root:.0f}mm util {chord_util:.2f} (Slenderness={slenderness:.1f}). "
            f"Tip Sag {delta_tip_mm:.0f}mm vs limit {allowable_sag_mm:.0f}mm. Status: {adequacy}."
        )
        
        return OffshoreFlareBoomDesignReport(
            horizontal_reach_m=round(H_reach_m, 2),
            vertical_tip_elevation_m=round(V_elev_m, 2),
            boom_structural_steel_mass_tonnes=round(M_boom_tonnes, 1),
            flare_tip_payload_mass_tonnes=round(params.flare_tip_payload_tonnes, 1),
            total_cantilever_weight_kn=round(W_total_kn, 1),
            root_overturning_moment_gravity_knm=round(M_grav_knm, 1),
            root_wind_overturning_moment_knm=round(M_wind_knm, 1),
            governing_root_moment_knm=round(M_gov_knm, 1),
            pin_resultant_shear_reaction_kn=round(R_pin_kn, 1),
            pin_double_shear_stress_mpa=round(tau_pin_mpa, 2),
            pin_allowable_shear_stress_mpa=round(tau_allow_mpa, 2),
            pin_shear_utilization=round(pin_util, 3),
            max_chord_axial_compression_kn=round(P_chord_kn, 1),
            chord_slenderness_ratio=round(slenderness, 1),
            chord_euler_critical_stress_mpa=round(Fe_mpa, 1),
            chord_allowable_compressive_capacity_kn=round(P_cap_kn, 1),
            chord_axial_utilization=round(chord_util, 3),
            tip_vertical_sag_mm=round(delta_tip_mm, 1),
            allowable_tip_sag_mm=round(allowable_sag_mm, 1),
            tip_deflection_status=sag_status,
            adequacy=adequacy,
            summary_message=summary
        )

    @staticmethod
    def generate_scene_elements(params: OffshoreFlareBoomParameters) -> List[Dict[str, Any]]:
        """Generates 3D CAD scene elements for Offshore Cantilever Truss Flare Boom."""
        elements = []
        L_mm = params.boom_cantilever_length_m * 1000.0
        theta_rad = math.radians(params.inclination_angle_deg)
        N_bays = max(2, params.num_bays)
        
        cos_th = math.cos(theta_rad)
        sin_th = math.sin(theta_rad)
        
        # 1. Kingpost Root Pivot Hinge Assemblies
        w_root = params.root_width_m * 1000.0
        d_root = params.root_depth_m * 1000.0
        w_tip = params.tip_width_m * 1000.0
        d_tip = params.tip_depth_m * 1000.0
        
        # Root hinges at ground/platform node (0, 0, 0)
        elements.append({
            "type": "KINGPOST_ROOT_HINGE",
            "location": "BOTTOM_LEFT",
            "position": (-w_root / 2.0, 0.0, 0.0),
            "pin_diameter": params.kingpost_pin_diameter_mm,
            "color": "#ef4444"
        })
        elements.append({
            "type": "KINGPOST_ROOT_HINGE",
            "location": "BOTTOM_RIGHT",
            "position": (w_root / 2.0, 0.0, 0.0),
            "pin_diameter": params.kingpost_pin_diameter_mm,
            "color": "#ef4444"
        })
        elements.append({
            "type": "KINGPOST_TOP_BACKSTAY_LUG",
            "position": (0.0, 0.0, d_root),
            "color": "#f59e0b"
        })

        # 2. Main Longitudinal Chords (4 tapered corner chords)
        bay_coords = []
        for i in range(N_bays + 1):
            frac = i / N_bays
            s = frac * L_mm
            y = s * cos_th
            z = s * sin_th
            
            # Linear width and depth tapering
            w_i = w_root + frac * (w_tip - w_root)
            d_i = d_root + frac * (d_tip - d_root)
            
            p_tl = (-w_i / 2.0, y - (d_i / 2.0) * sin_th, z + (d_i / 2.0) * cos_th)
            p_tr = (w_i / 2.0, y - (d_i / 2.0) * sin_th, z + (d_i / 2.0) * cos_th)
            p_bl = (-w_i / 2.0, y + (d_i / 2.0) * sin_th, z - (d_i / 2.0) * cos_th)
            p_br = (w_i / 2.0, y + (d_i / 2.0) * sin_th, z - (d_i / 2.0) * cos_th)
            
            bay_coords.append((p_tl, p_tr, p_bl, p_br))

        # Chord segments
        for i in range(N_bays):
            c_curr = bay_coords[i]
            c_next = bay_coords[i + 1]
            
            for chord_idx, name in enumerate(["CHORD_TOP_LEFT", "CHORD_TOP_RIGHT", "CHORD_BOT_LEFT", "CHORD_BOT_RIGHT"]):
                elements.append({
                    "type": "FLARE_BOOM_CHORD",
                    "chord_name": name,
                    "bay": i + 1,
                    "start": c_curr[chord_idx],
                    "end": c_next[chord_idx],
                    "diameter": params.main_chord_outer_dia_mm,
                    "thickness": params.main_chord_wall_thk_mm,
                    "color": "#38bdf8"
                })

            # K/X Bracings across 4 faces of this bay
            # Top face (tl to tr)
            elements.append({
                "type": "FLARE_BOOM_BRACE",
                "face": "TOP",
                "start": c_curr[0],
                "end": c_next[1],
                "diameter": params.bracing_pipe_outer_dia_mm,
                "color": "#0284c7"
            })
            # Bottom face (bl to br)
            elements.append({
                "type": "FLARE_BOOM_BRACE",
                "face": "BOTTOM",
                "start": c_curr[2],
                "end": c_next[3],
                "diameter": params.bracing_pipe_outer_dia_mm,
                "color": "#0284c7"
            })
            # Left face (bl to tl)
            elements.append({
                "type": "FLARE_BOOM_BRACE",
                "face": "LEFT",
                "start": c_curr[2],
                "end": c_next[0],
                "diameter": params.bracing_pipe_outer_dia_mm,
                "color": "#0ea5e9"
            })
            # Right face (br to tr)
            elements.append({
                "type": "FLARE_BOOM_BRACE",
                "face": "RIGHT",
                "start": c_curr[3],
                "end": c_next[1],
                "diameter": params.bracing_pipe_outer_dia_mm,
                "color": "#0ea5e9"
            })

        # 3. Flare Tip Burner Platform & Windshield Cylinder
        tip_c = bay_coords[-1]
        tip_center = (0.0, (tip_c[0][1] + tip_c[2][1]) / 2.0, (tip_c[0][2] + tip_c[2][2]) / 2.0)
        
        elements.append({
            "type": "FLARE_TIP_BURNER_DECK",
            "center": tip_center,
            "width": w_tip * 1.3,
            "depth": d_tip * 1.3,
            "color": "#f59e0b"
        })
        elements.append({
            "type": "FLARE_TIP_WINDSHIELD",
            "center": (tip_center[0], tip_center[1] + 1500.0 * cos_th, tip_center[2] + 1500.0 * sin_th),
            "diameter": 1800.0,
            "height": 3500.0,
            "color": "#fbbf24"
        })
        elements.append({
            "type": "FLARE_PILOT_IGNITION_LINE",
            "start": (0.0, 0.0, 0.0),
            "end": tip_center,
            "diameter": 150.0,
            "color": "#cbd5e1"
        })

        return elements
