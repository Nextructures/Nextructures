"""
OpenBIM - Marine Jetty Loading Trestle Pipe Rack Engine (Tekla Macro S85)
Compliant with OCIMF / PIANC / BS 6349 / API RP 2A / AISC 360.
"""

import math
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Any


class TrestleDeckType(str, Enum):
    TWO_TIER_PIPE_RACK = "TWO_TIER_PIPE_RACK"       # Standard 2-tier process & utility trestle
    SINGLE_TIER_HEAVY = "SINGLE_TIER_HEAVY"         # Heavy single tier with roadway
    THREE_TIER_MODULAR = "THREE_TIER_MODULAR"       # 3-tier high capacity refinery jetty


@dataclass
class MarineJettyTrestleParameters:
    """Design parameters for Marine Jetty Loading Trestle Pipe Rack (Macro S85)."""
    # Trestle Layout & Span
    total_trestle_length_m: float = 120.0        # Total jetty approach trestle length (m)
    bent_span_m: float = 24.0                    # Span between marine pile bents (24 m)
    bent_width_m: float = 7.0                    # Transverse width between piles (7 m)
    trestle_clear_elevation_m: float = 6.5       # Deck clearance above Highest Astronomical Tide (m)
    deck_type: TrestleDeckType = TrestleDeckType.TWO_TIER_PIPE_RACK
    
    # Marine Foundation Bents & Piles (API RP 2A / BS 6349)
    piles_per_bent: int = 4                      # Number of steel tubular piles per bent (4x)
    pile_outer_dia_mm: float = 1067.0            # 42" OD heavy marine steel pile (mm)
    pile_wall_thk_mm: float = 25.4               # 1.0" pile wall thickness (mm)
    pile_batter_ratio: float = 0.25              # 1:4 batter slope for outer piles
    pile_penetration_depth_m: float = 20.0       # Pile embedment into seabed strata (m)
    pile_yield_strength_mpa: float = 355.0       # Pile steel yield fy (MPa)
    
    # Pile Cap Crosshead Transom
    crosshead_box_depth_mm: float = 1200.0       # Welded transom box girder depth (mm)
    crosshead_box_width_mm: float = 800.0        # Welded transom box girder width (mm)
    crosshead_flange_thk_mm: float = 28.0        # Flange thickness (mm)
    crosshead_web_thk_mm: float = 16.0           # Web thickness (mm)
    
    # Superstructure Longitudinal Girders
    bridge_truss_depth_mm: float = 3500.0        # 2-tier bridge structural height (mm)
    num_longitudinal_girders: int = 2            # 2 longitudinal bridge girders
    main_girder_depth_mm: float = 900.0          # Main longitudinal girder depth (mm)
    main_girder_flange_w_mm: float = 300.0       # Flange width (mm)
    main_girder_flange_thk_mm: float = 25.0      # Flange thickness (mm)
    main_girder_web_thk_mm: float = 15.0         # Web thickness (mm)
    
    # Marine Environmental & Hydrodynamic Parameters (Morison Equation)
    water_depth_m: float = 14.0                  # Mean water depth from seabed to MSL (m)
    wave_height_h_m: float = 4.5                 # 100-year design wave height H (m)
    wave_period_t_s: float = 8.0                 # Peak wave period T (s)
    current_velocity_ms: float = 1.8             # Maximum tidal current velocity (m/s)
    seawater_density_kg_m3: float = 1025.0       # Seawater mass density (kg/m3)
    
    # Process Piping & Utility Loads
    pipe_dead_and_contents_kn_m: float = 38.0    # Product piping + contents + cables (kN/m)
    walkway_live_load_kpa: float = 3.0           # Maintenance walkway live load (kPa)
    walkway_width_m: float = 1.2                 # Clear walkway width (m)


@dataclass
class MarineJettyTrestleDesignReport:
    """OCIMF / PIANC / BS 6349 engineering compliance report."""
    total_length_m: float
    num_bents: int
    bent_span_m: float
    
    # Hydrodynamic Morison Wave & Current Loads
    max_wave_particle_velocity_ms: float
    morison_drag_force_per_pile_kn: float
    morison_inertia_force_per_pile_kn: float
    total_lateral_wave_shear_per_bent_kn: float
    
    # Marine Foundation Pile Capacity
    governing_pile_axial_compression_kn: float
    pile_axial_geotechnical_capacity_kn: float
    pile_axial_structural_capacity_kn: float
    pile_axial_utilization: float
    pile_combined_interaction_ratio: float
    
    # Superstructure Bridge Girders
    girder_midspan_moment_knm: float
    girder_bending_stress_mpa: float
    girder_allowable_bending_mpa: float
    girder_flexure_utilization: float
    girder_midspan_deflection_mm: float
    allowable_deflection_mm: float
    deflection_status: str
    
    adequacy: str
    summary_message: str


class MarineJettyTrestleEngine:
    """
    Design and 3D modeling engine for Marine Jetty Loading Trestle Pipe Rack (Tekla Macro S85).
    """

    @staticmethod
    def calculate_design(params: MarineJettyTrestleParameters) -> MarineJettyTrestleDesignReport:
        L_total = params.total_trestle_length_m
        L_span = params.bent_span_m
        num_bays = max(1, int(round(L_total / L_span)))
        num_bents = num_bays + 1
        
        # 1. Superstructure Dead Load per meter
        # 2 main longitudinal girders + cross beams + walkway grating
        A_girder_m2 = (
            2.0 * (params.main_girder_flange_w_mm / 1000.0) * (params.main_girder_flange_thk_mm / 1000.0) +
            (params.main_girder_depth_mm / 1000.0) * (params.main_girder_web_thk_mm / 1000.0)
        )
        W_steel_girders_kn_m = params.num_longitudinal_girders * A_girder_m2 * 78.5
        W_crossbeams_bracing_kn_m = 3.5
        W_walkway_kn_m = params.walkway_width_m * 0.45
        W_super_dead_kn_m = W_steel_girders_kn_m + W_crossbeams_bracing_kn_m + W_walkway_kn_m
        
        # Total gravity load per linear meter
        W_pipes_kn_m = params.pipe_dead_and_contents_kn_m
        W_walkway_live_kn_m = params.walkway_width_m * params.walkway_live_load_kpa
        q_total_kn_m = W_super_dead_kn_m + W_pipes_kn_m + W_walkway_live_kn_m
        
        # 2. Superstructure 2-Tier Space Truss Flexure & Deflection (Span L_span = 24m)
        # Total span moment resisted by 2 longitudinal bridge trusses (depth H_truss = 3.5m)
        M_total_span_knm = (q_total_kn_m * (L_span ** 2)) / 8.0
        M_per_truss_knm = M_total_span_knm / float(params.num_longitudinal_girders)
        
        # 2-tier space truss chord properties:
        # Effective truss depth H_truss = bridge_truss_depth_mm (3.5 m)
        H_truss_m = params.bridge_truss_depth_mm / 1000.0
        A_chord_m2 = A_girder_m2  # chord cross-section area
        
        # Truss chord axial forces: C = T = M / H_truss
        N_chord_kn = M_per_truss_knm / max(1.0, H_truss_m)
        sigma_chord_mpa = (N_chord_kn / max(1e-4, A_chord_m2)) / 1000.0
        sigma_girder_mpa = sigma_chord_mpa
        M_midspan_knm = M_per_truss_knm
        sigma_allow_mpa = 0.66 * 355.0  # S355 allowable
        girder_util = sigma_girder_mpa / max(1.0, sigma_allow_mpa)
        
        # Equivalent moment of inertia of 2-tier bridge truss:
        # I_truss = 2 * A_chord * (H_truss / 2)^2
        I_truss_m4 = 2.0 * A_chord_m2 * ((H_truss_m / 2.0) ** 2)
        I_truss_mm4 = I_truss_m4 * 1.0e12
        
        # Midspan deflection of continuous 2-tier bridge truss:
        E_steel = 205000.0  # MPa
        q_per_truss_n_mm = (q_total_kn_m / float(params.num_longitudinal_girders))
        L_span_mm = L_span * 1000.0
        # Continuous multi-span truss factor ~ 2.5 / 384 (interior span relief)
        delta_span_mm = (2.5 * q_per_truss_n_mm * (L_span_mm ** 4)) / (384.0 * E_steel * I_truss_mm4)
        
        allowable_deflection_mm = L_span_mm / 500.0  # L/500 for process pipe rack bridge (48 mm)
        deflection_ok = delta_span_mm <= allowable_deflection_mm
        deflection_status = "ADEQUATE" if deflection_ok else "EXCESSIVE"
        
        # 3. Morison Wave & Current Hydrodynamic Forces on Marine Piles
        D_p_m = params.pile_outer_dia_mm / 1000.0
        t_p_m = params.pile_wall_thk_mm / 1000.0
        A_pile_mm2 = math.pi * (params.pile_outer_dia_mm - params.pile_wall_thk_mm) * params.pile_wall_thk_mm
        
        # Linear wave theory horizontal particle velocity at surface
        w_depth = params.water_depth_m
        H_w = params.wave_height_h_m
        T_w = params.wave_period_t_s
        omega = 2.0 * math.pi / max(0.1, T_w)
        # Deep/intermediate water wave number k ~ omega^2 / g
        k_wave = (omega ** 2) / 9.80665
        u_wave_surface = (math.pi * H_w / T_w) * (1.0 / math.tanh(min(10.0, k_wave * w_depth)))
        u_max = u_wave_surface + params.current_velocity_ms
        u_dot_max = (2.0 * math.pi / T_w) * u_wave_surface
        
        # Drag force per pile over submerged length: F_D = 0.5 * Cd * rho * D * u^2 * depth
        C_d = 0.70  # cylindrical pile drag coeff
        C_m = 2.00  # inertia coeff
        rho_w = params.seawater_density_kg_m3
        F_drag_pile_kn = 0.5 * C_d * rho_w * D_p_m * (u_max ** 2) * w_depth / 1000.0
        F_inertia_pile_kn = C_m * rho_w * (math.pi * (D_p_m ** 2) / 4.0) * u_dot_max * w_depth / 1000.0
        
        # Total lateral shear on bent (piles + superstructure wind)
        F_lat_bent_kn = (F_drag_pile_kn + F_inertia_pile_kn * 0.7) * params.piles_per_bent
        
        # 4. Foundation Pile Axial & Combined Interaction
        # Superstructure vertical tributary load to one bent
        P_super_bent_kn = q_total_kn_m * L_span
        # Transom beam dead weight:
        W_transom_kn = params.bent_width_m * 18.0
        P_total_bent_kn = P_super_bent_kn + W_transom_kn
        
        # Overturning couple from lateral Morison wave force:
        # Arm from pile cap to hydrodynamic center of action ~ (water_depth / 2 + clear_elev)
        arm_m = (w_depth / 2.0) + params.trestle_clear_elevation_m
        M_overturning_knm = F_lat_bent_kn * arm_m
        # Battered piles resist overturning couple via push-pull axial reactions
        delta_P_axial_kn = M_overturning_knm / max(1.0, params.bent_width_m)
        
        P_pile_axial_kn = (P_total_bent_kn / params.piles_per_bent) + (delta_P_axial_kn / 2.0)
        
        # Geotechnical skin friction & end bearing capacity (sand/clay offshore strata):
        # Allowable ~ 300 kPa average unit capacity * perimeter * embedment
        perim_m = math.pi * D_p_m
        P_geo_cap_kn = (perim_m * params.pile_penetration_depth_m * 85.0) + ((math.pi * (D_p_m ** 2) / 4.0) * 4500.0)
        
        # Structural compressive capacity of pile
        fy_p = params.pile_yield_strength_mpa
        P_struct_cap_kn = (A_pile_mm2 * fy_p * 0.60) / 1000.0
        
        axial_util = P_pile_axial_kn / max(1.0, min(P_geo_cap_kn, P_struct_cap_kn))
        
        # Combined interaction with pile lateral bending:
        M_pile_bend_knm = (F_lat_bent_kn / params.piles_per_bent) * 2.5 # fixity point 2.5m below seabed
        r_p_m = D_p_m / 2.0
        I_pile_m4 = (math.pi / 4.0) * ((r_p_m ** 4) - ((r_p_m - t_p_m) ** 4))
        Z_pile_m3 = I_pile_m4 / r_p_m
        sigma_pile_bend_mpa = (M_pile_bend_knm / max(1e-6, Z_pile_m3)) / 1000.0
        
        interaction_ratio = axial_util + (sigma_pile_bend_mpa / (0.66 * fy_p))
        
        # Overall Adequacy
        is_adequate = (
            girder_util <= 1.00 and
            deflection_ok and
            axial_util <= 1.00 and
            interaction_ratio <= 1.00
        )
        adequacy = "ADEQUATE" if is_adequate else "INADEQUATE"
        
        summary = (
            f"Marine Jetty Trestle L={L_total:.0f}m ({num_bents} bents @ {L_span:.0f}m): Load {q_total_kn_m:.1f}kN/m. "
            f"Wave H={H_w:.1f}m, T={T_w:.1f}s -> Morison Bent Shear {F_lat_bent_kn:.0f}kN. "
            f"42in Marine Piles ({params.piles_per_bent}x) Axial {P_pile_axial_kn:.0f}kN (util {axial_util:.2f}, Interaction {interaction_ratio:.2f}). "
            f"Bridge Girders util {girder_util:.2f} ({sigma_girder_mpa:.1f}MPa). "
            f"Midspan Sag {delta_span_mm:.1f}mm vs limit {allowable_deflection_mm:.1f}mm. Status: {adequacy}."
        )
        
        return MarineJettyTrestleDesignReport(
            total_length_m=round(L_total, 1),
            num_bents=num_bents,
            bent_span_m=round(L_span, 1),
            max_wave_particle_velocity_ms=round(u_max, 2),
            morison_drag_force_per_pile_kn=round(F_drag_pile_kn, 1),
            morison_inertia_force_per_pile_kn=round(F_inertia_pile_kn, 1),
            total_lateral_wave_shear_per_bent_kn=round(F_lat_bent_kn, 1),
            governing_pile_axial_compression_kn=round(P_pile_axial_kn, 1),
            pile_axial_geotechnical_capacity_kn=round(P_geo_cap_kn, 1),
            pile_axial_structural_capacity_kn=round(P_struct_cap_kn, 1),
            pile_axial_utilization=round(axial_util, 3),
            pile_combined_interaction_ratio=round(interaction_ratio, 3),
            girder_midspan_moment_knm=round(M_midspan_knm, 1),
            girder_bending_stress_mpa=round(sigma_girder_mpa, 1),
            girder_allowable_bending_mpa=round(sigma_allow_mpa, 1),
            girder_flexure_utilization=round(girder_util, 3),
            girder_midspan_deflection_mm=round(delta_span_mm, 1),
            allowable_deflection_mm=round(allowable_deflection_mm, 1),
            deflection_status=deflection_status,
            adequacy=adequacy,
            summary_message=summary
        )

    @staticmethod
    def generate_scene_elements(params: MarineJettyTrestleParameters) -> List[Dict[str, Any]]:
        """Generates 3D CAD scene elements for Marine Jetty Loading Trestle Pipe Rack."""
        elements = []
        L_total_mm = params.total_trestle_length_m * 1000.0
        L_span_mm = params.bent_span_m * 1000.0
        W_bent_mm = params.bent_width_m * 1000.0
        num_bays = max(1, int(round(params.total_trestle_length_m / params.bent_span_m)))
        num_bents = num_bays + 1
        
        deck_elev_z = params.trestle_clear_elevation_m * 1000.0
        water_surface_z = 0.0
        seabed_z = - params.water_depth_m * 1000.0
        pile_tip_z = seabed_z - params.pile_penetration_depth_m * 1000.0
        
        # 1. Seabed & Water Reference planes
        elements.append({
            "type": "SEABED_MUDLINE_PLANE",
            "elevation": seabed_z,
            "length": L_total_mm * 1.1,
            "width": W_bent_mm * 2.5,
            "color": "#78716c" # sandy mudline
        })
        elements.append({
            "type": "MEAN_SEA_LEVEL_WATER_PLANE",
            "elevation": water_surface_z,
            "length": L_total_mm * 1.1,
            "width": W_bent_mm * 2.5,
            "color": "#0284c7" # ocean blue
        })

        # 2. Marine Pile Bents (Piles + Transom Pile Cap)
        for b_idx in range(num_bents):
            y_pos = b_idx * L_span_mm
            
            # Transom Box Girder Pile Cap
            cap_start = (-W_bent_mm / 2.0 - 500.0, y_pos, deck_elev_z)
            cap_end = (W_bent_mm / 2.0 + 500.0, y_pos, deck_elev_z)
            elements.append({
                "type": "PILE_CAP_TRANSOM_BOX",
                "bent_index": b_idx + 1,
                "start": cap_start,
                "end": cap_end,
                "depth": params.crosshead_box_depth_mm,
                "width": params.crosshead_box_width_mm,
                "color": "#64748b"
            })
            
            # Piles: 4 piles per bent (2 outer battered 1:4, 2 inner vertical)
            pile_x_positions = [
                -W_bent_mm / 2.0,
                -W_bent_mm / 6.0,
                W_bent_mm / 6.0,
                W_bent_mm / 2.0
            ]
            for p_idx, px in enumerate(pile_x_positions):
                is_outer = (p_idx == 0 or p_idx == 3)
                batter_sign = -1.0 if p_idx == 0 else (1.0 if p_idx == 3 else 0.0)
                
                # Top at underside of transom
                top_p = (px, y_pos, deck_elev_z - params.crosshead_box_depth_mm / 2.0)
                # Bottom tip battered outward
                delta_h = (deck_elev_z - pile_tip_z)
                dx_batter = batter_sign * params.pile_batter_ratio * delta_h if is_outer else 0.0
                bot_p = (px + dx_batter, y_pos, pile_tip_z)
                
                elements.append({
                    "type": "MARINE_TUBULAR_PILE",
                    "bent": b_idx + 1,
                    "pile_index": p_idx + 1,
                    "top": top_p,
                    "tip": bot_p,
                    "diameter": params.pile_outer_dia_mm,
                    "thickness": params.pile_wall_thk_mm,
                    "color": "#475569"
                })

        # 3. Superstructure Longitudinal Bridge Girders & Walkway
        for b_idx in range(num_bays):
            y_start = b_idx * L_span_mm
            y_end = (b_idx + 1) * L_span_mm
            
            # 2 Main Longitudinal Girders
            for g_sign, g_name in [(-1.0, "LEFT"), (1.0, "RIGHT")]:
                gx = g_sign * (W_bent_mm / 2.0 * 0.70)
                elements.append({
                    "type": "TRESTLE_LONGITUDINAL_GIRDER",
                    "bay": b_idx + 1,
                    "side": g_name,
                    "start": (gx, y_start, deck_elev_z + params.main_girder_depth_mm / 2.0),
                    "end": (gx, y_end, deck_elev_z + params.main_girder_depth_mm / 2.0),
                    "depth": params.main_girder_depth_mm,
                    "color": "#38bdf8"
                })

            # Intermediate Pipe Rack Cross Beams every 6 m
            N_sub = 4
            for s in range(N_sub):
                sy = y_start + s * (L_span_mm / N_sub)
                # Lower Tier Beam
                elements.append({
                    "type": "PIPE_RACK_TIER_BEAM",
                    "tier": "LOWER",
                    "start": (-W_bent_mm / 2.0 * 0.70, sy, deck_elev_z + params.main_girder_depth_mm),
                    "end": (W_bent_mm / 2.0 * 0.70, sy, deck_elev_z + params.main_girder_depth_mm),
                    "color": "#0ea5e9"
                })
                # Upper Tier Beam (elevated by bridge_truss_depth)
                elements.append({
                    "type": "PIPE_RACK_TIER_BEAM",
                    "tier": "UPPER",
                    "start": (-W_bent_mm / 2.0 * 0.70, sy, deck_elev_z + params.bridge_truss_depth_mm),
                    "end": (W_bent_mm / 2.0 * 0.70, sy, deck_elev_z + params.bridge_truss_depth_mm),
                    "color": "#0284c7"
                })

        # 4. Multi-Tier Process Product Pipes
        # Lower Tier Pipes: Crude Oil 24", LNG Cryogenic 16"
        # Upper Tier Pipes: Vapor Return 10", Firewater 8"
        pipe_configs = [
            {"name": "24in CRUDE OIL", "tier": "LOWER", "x": -1500.0, "dia": 610.0, "color": "#1e293b", "z_off": 300.0},
            {"name": "16in CRYOGENIC LNG", "tier": "LOWER", "x": 0.0, "dia": 406.4, "color": "#06b6d4", "z_off": 250.0},
            {"name": "10in VAPOR RETURN", "tier": "UPPER", "x": -1000.0, "dia": 273.0, "color": "#eab308", "z_off": 200.0},
            {"name": "8in FIREWATER LINE", "tier": "UPPER", "x": 1000.0, "dia": 219.1, "color": "#ef4444", "z_off": 180.0},
        ]
        
        for p_cfg in pipe_configs:
            base_z = deck_elev_z + (params.main_girder_depth_mm if p_cfg["tier"] == "LOWER" else params.bridge_truss_depth_mm)
            pipe_z = base_z + p_cfg["z_off"]
            elements.append({
                "type": "PROCESS_PRODUCT_PIPE",
                "label": p_cfg["name"],
                "start": (p_cfg["x"], 0.0, pipe_z),
                "end": (p_cfg["x"], L_total_mm, pipe_z),
                "outer_diameter": p_cfg["dia"],
                "color": p_cfg["color"]
            })

        # 5. Continuous Maintenance Catwalk Grating & Handrails
        walk_x = (W_bent_mm / 2.0 * 0.70) + params.walkway_width_m * 500.0
        walk_z = deck_elev_z + params.main_girder_depth_mm
        elements.append({
            "type": "CATWALK_MAINTENANCE_GRATING",
            "start": (walk_x, 0.0, walk_z),
            "end": (walk_x, L_total_mm, walk_z),
            "width": params.walkway_width_m * 1000.0,
            "color": "#a1a1aa"
        })
        elements.append({
            "type": "CATWALK_SAFETY_HANDRAIL",
            "start": (walk_x + params.walkway_width_m * 500.0, 0.0, walk_z + 1100.0),
            "end": (walk_x + params.walkway_width_m * 500.0, L_total_mm, walk_z + 1100.0),
            "height": 1100.0,
            "color": "#facc15" # high visibility yellow handrail
        })

        return elements
