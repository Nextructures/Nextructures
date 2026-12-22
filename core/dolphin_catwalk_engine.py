"""
OpenBIM - Berthing Dolphin Catwalk Gangway Engine (Tekla Component 1089)
Compliant with PIANC / BS 6349 / AISC 360 / OSHA 1910.
"""

import math
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Any


class CatwalkTrussType(str, Enum):
    WARREN_TRUSS = "WARREN_TRUSS"       # Standard Warren lattice with handrail integration
    PRATT_TRUSS = "PRATT_TRUSS"         # Pratt truss with vertical posts
    TUBULAR_SPACE_TRUSS = "TUBULAR_SPACE_TRUSS" # Fully tubular space bridge


@dataclass
class DolphinCatwalkParameters:
    """Design parameters for Berthing Dolphin Catwalk Gangway (Tekla Component 1089)."""
    # Catwalk Geometry & Span
    walkway_span_m: float = 30.0                 # Span between dolphins (30 m)
    walkway_clear_width_m: float = 1.2           # Clear walkway width (1.2 m)
    truss_height_m: float = 1.4                  # Structural side truss / handrail height (1.4 m)
    num_panels: int = 15                         # Number of Warren bays along span
    truss_type: CatwalkTrussType = CatwalkTrussType.WARREN_TRUSS
    
    # Structural Hollow Chords & Web Diagonals (S355)
    chord_width_mm: float = 120.0                # SHS top/bottom chord width (mm)
    chord_thk_mm: float = 8.0                    # SHS chord wall thickness (mm)
    diagonal_dia_mm: float = 76.1                # CHS diagonal web pipe OD (mm)
    diagonal_thk_mm: float = 5.0                 # CHS diagonal web wall thickness (mm)
    steel_grade: str = "S355J2H / Galvanized"    # Hot-dip marine galvanized steel
    steel_yield_mpa: float = 355.0               # Yield strength fy (MPa)
    
    # Dolphin Support End Bearings (Fixed Pivot Hinge vs Sliding PTFE Shoe)
    pivot_pin_dia_mm: float = 65.0               # Stainless steel pivot pin diameter (mm)
    pin_yield_mpa: float = 650.0                 # 17-4PH / 42CrMo4 high-strength pin yield (MPa)
    ptfe_pad_length_mm: float = 250.0            # PTFE expansion sliding pad length (mm)
    ptfe_pad_width_mm: float = 200.0             # PTFE expansion sliding pad width (mm)
    allowable_ptfe_bearing_mpa: float = 20.0     # Max allowable PTFE bearing pressure (MPa)
    slot_clearance_mm: float = 180.0             # Longitudinal slotted guide travel limit (mm)
    
    # Flooring & Marine Loads (BS 6349 / PIANC / OSHA)
    pedestrian_live_load_kpa: float = 4.0        # Pedestrian uniform live load (4.0 kPa)
    wind_pressure_kpa: float = 1.5               # Extreme lateral storm wind pressure (1.5 kPa)
    dolphin_berthing_deflection_mm: float = 90.0 # Dynamic dolphin relative deflection (mm)
    thermal_displacement_mm: float = 35.0        # Thermal expansion travel (+/- 35 mm)


@dataclass
class DolphinCatwalkDesignReport:
    """PIANC & BS 6349 gangway engineering verification report."""
    walkway_span_m: float
    walkway_width_m: float
    total_gangway_mass_tonnes: float
    total_service_vertical_load_kn: float
    end_reaction_kn: float
    
    # Warren Truss Chords & Diagonals
    max_chord_axial_force_kn: float
    chord_axial_stress_mpa: float
    chord_allowable_stress_mpa: float
    chord_utilization: float
    
    # Midspan Live Load Deflection
    midspan_deflection_mm: float
    allowable_deflection_mm: float
    deflection_status: str
    
    # Fixed Pivot Hinge Pin (Double Shear)
    pivot_pin_shear_stress_mpa: float
    pivot_pin_allowable_shear_mpa: float
    pivot_pin_utilization: float
    
    # Expansion Sliding Bearing Shoe
    total_expansion_travel_mm: float
    bearing_pad_contact_pressure_mpa: float
    bearing_pressure_utilization: float
    expansion_shoe_status: str
    
    adequacy: str
    summary_message: str


class DolphinCatwalkEngine:
    """
    Design and 3D modeling engine for Berthing Dolphin Catwalk Gangway (Tekla Component 1089).
    """

    @staticmethod
    def calculate_design(params: DolphinCatwalkParameters) -> DolphinCatwalkDesignReport:
        L = params.walkway_span_m
        W = params.walkway_clear_width_m
        H = params.truss_height_m
        
        # 1. Structural Mass & Dead Weight
        # 4 longitudinal SHS chords (2 top, 2 bottom)
        w_ch = params.chord_width_mm / 1000.0
        t_ch = params.chord_thk_mm / 1000.0
        A_chord_m2 = 4.0 * (w_ch - t_ch) * t_ch
        vol_chords_m3 = 4.0 * A_chord_m2 * L
        
        # Diagonals + transverse floor beams (approx 55% of chord mass)
        M_chords_tonnes = vol_chords_m3 * 7.85
        M_web_beams_tonnes = M_chords_tonnes * 0.55
        # FRP grating floor: ~18 kg/m2 (0.18 kN/m2)
        M_grating_tonnes = (L * W * 18.0) / 1000.0
        M_total_tonnes = M_chords_tonnes + M_web_beams_tonnes + M_grating_tonnes
        
        W_dead_kn = M_total_tonnes * 9.80665
        W_dead_per_m = W_dead_kn / L
        
        # 2. Live & Environmental Loads
        W_live_per_m = W * params.pedestrian_live_load_kpa
        q_total_per_m = W_dead_per_m + W_live_per_m
        W_total_service_kn = q_total_per_m * L
        R_end_kn = W_total_service_kn / 2.0
        
        # 3. Side Warren Truss Member Forces (2 trusses share load)
        M_midspan_knm = (q_total_per_m * (L ** 2)) / 8.0
        M_per_truss_knm = M_midspan_knm / 2.0
        
        # Top chord compression / bottom chord tension: T = C = M / H
        N_chord_kn = M_per_truss_knm / max(0.5, H)
        A_single_chord_mm2 = 4.0 * (params.chord_width_mm - params.chord_thk_mm) * params.chord_thk_mm
        sigma_chord_mpa = (N_chord_kn * 1000.0) / max(1.0, A_single_chord_mm2)
        sigma_allow_mpa = 0.66 * params.steel_yield_mpa
        chord_util = sigma_chord_mpa / max(1.0, sigma_allow_mpa)
        
        # 4. Midspan Deflection (Service Live Load only per BS 6349 / AISC: limit L/360)
        # Truss moment of inertia per truss: I_truss = 2 * A_single_chord * (H/2)^2
        I_truss_m4 = 2.0 * (A_single_chord_mm2 / 1.0e6) * ((H / 2.0) ** 2)
        I_truss_mm4 = I_truss_m4 * 1.0e12
        E_steel = 205000.0
        
        q_live_per_truss_n_mm = (W_live_per_m / 2.0)
        L_mm = L * 1000.0
        delta_live_mm = (5.0 * q_live_per_truss_n_mm * (L_mm ** 4)) / (384.0 * E_steel * I_truss_mm4)
        
        allowable_deflection_mm = L_mm / 360.0  # L/360 deflection limit
        deflection_ok = delta_live_mm <= allowable_deflection_mm
        deflection_status = "ADEQUATE" if deflection_ok else "EXCESSIVE"
        
        # 5. Fixed Hinge Pivot Pin Verification (Double Shear)
        # Reaction per hinge shoe: 2 shoes at fixed end, each carries R_end / 2
        R_shoe_kn = R_end_kn / 2.0
        D_pin = params.pivot_pin_dia_mm
        A_pin_mm2 = (math.pi / 4.0) * (D_pin ** 2)
        # Double shear: tau = R / (2 * A_pin)
        tau_pin_mpa = (R_shoe_kn * 1000.0) / (2.0 * A_pin_mm2)
        tau_allow_pin_mpa = 0.40 * params.pin_yield_mpa
        pin_util = tau_pin_mpa / max(1.0, tau_allow_pin_mpa)
        
        # 6. Expansion Sliding Bearing Shoe Verification
        total_travel_mm = params.dolphin_berthing_deflection_mm + params.thermal_displacement_mm
        travel_ok = total_travel_mm <= params.slot_clearance_mm
        expansion_status = "ADEQUATE" if travel_ok else "EXCEEDS_SLOT_CAPACITY"
        
        A_ptfe_mm2 = params.ptfe_pad_length_mm * params.ptfe_pad_width_mm
        sigma_ptfe_mpa = (R_shoe_kn * 1000.0) / max(1.0, A_ptfe_mm2)
        ptfe_util = sigma_ptfe_mpa / max(1.0, params.allowable_ptfe_bearing_mpa)
        
        # Overall Adequacy
        is_adequate = (
            chord_util <= 1.00 and
            deflection_ok and
            pin_util <= 1.00 and
            travel_ok and
            ptfe_util <= 1.00
        )
        adequacy = "ADEQUATE" if is_adequate else "INADEQUATE"
        
        summary = (
            f"Dolphin Catwalk L={L:.0f}m x W={W:.1f}m: Mass {M_total_tonnes:.1f}t. Live Load {params.pedestrian_live_load_kpa:.1f}kPa. "
            f"End Reaction {R_end_kn:.1f}kN. Warren Chords SHS {params.chord_width_mm:.0f}x{params.chord_thk_mm:.0f} util {chord_util:.2f} ({sigma_chord_mpa:.1f}MPa). "
            f"Live Sag {delta_live_mm:.1f}mm vs limit {allowable_deflection_mm:.1f}mm. "
            f"Pivot Pin Dia {D_pin:.0f}mm util {pin_util:.2f}. PTFE Pad util {ptfe_util:.2f} ({sigma_ptfe_mpa:.2f}MPa). Status: {adequacy}."
        )
        
        return DolphinCatwalkDesignReport(
            walkway_span_m=round(L, 2),
            walkway_width_m=round(W, 2),
            total_gangway_mass_tonnes=round(M_total_tonnes, 2),
            total_service_vertical_load_kn=round(W_total_service_kn, 1),
            end_reaction_kn=round(R_end_kn, 1),
            max_chord_axial_force_kn=round(N_chord_kn, 1),
            chord_axial_stress_mpa=round(sigma_chord_mpa, 1),
            chord_allowable_stress_mpa=round(sigma_allow_mpa, 1),
            chord_utilization=round(chord_util, 3),
            midspan_deflection_mm=round(delta_live_mm, 1),
            allowable_deflection_mm=round(allowable_deflection_mm, 1),
            deflection_status=deflection_status,
            pivot_pin_shear_stress_mpa=round(tau_pin_mpa, 1),
            pivot_pin_allowable_shear_mpa=round(tau_allow_pin_mpa, 1),
            pivot_pin_utilization=round(pin_util, 3),
            total_expansion_travel_mm=round(total_travel_mm, 1),
            bearing_pad_contact_pressure_mpa=round(sigma_ptfe_mpa, 2),
            bearing_pressure_utilization=round(ptfe_util, 3),
            expansion_shoe_status=expansion_status,
            adequacy=adequacy,
            summary_message=summary
        )

    @staticmethod
    def generate_scene_elements(params: DolphinCatwalkParameters) -> List[Dict[str, Any]]:
        """Generates 3D CAD scene elements for Berthing Dolphin Catwalk Gangway."""
        elements = []
        L_mm = params.walkway_span_m * 1000.0
        W_mm = params.walkway_clear_width_m * 1000.0
        H_mm = params.truss_height_m * 1000.0
        N_panels = max(4, params.num_panels)
        dx_bay = L_mm / N_panels
        
        # 1. Dolphin Concrete Top Anchor Bases
        # Fixed dolphin base (Left: Y = 0)
        elements.append({
            "type": "DOLPHIN_ANCHOR_CONCRETE_BASE",
            "location": "FIXED_BREASTING_DOLPHIN",
            "center": (0.0, -1000.0, -200.0),
            "width": W_mm * 2.0,
            "length": 2000.0,
            "depth": 800.0,
            "color": "#64748b"
        })
        # Sliding expansion dolphin base (Right: Y = L_mm)
        elements.append({
            "type": "DOLPHIN_ANCHOR_CONCRETE_BASE",
            "location": "SLIDING_MOORING_DOLPHIN",
            "center": (0.0, L_mm + 1000.0, -200.0),
            "width": W_mm * 2.0,
            "length": 2000.0,
            "depth": 800.0,
            "color": "#64748b"
        })

        # 2. Support End Bearings
        # Fixed end pivot clevis & pins at Left
        for x_sign in [-1.0, 1.0]:
            x_pos = x_sign * (W_mm / 2.0)
            elements.append({
                "type": "FIXED_PIVOT_HINGE_LUG",
                "position": (x_pos, 0.0, 0.0),
                "pin_diameter": params.pivot_pin_dia_mm,
                "color": "#ef4444"
            })
            # Sliding PTFE shoe at Right
            elements.append({
                "type": "EXPANSION_SLIDING_SHOE",
                "position": (x_pos, L_mm, 0.0),
                "slot_length": params.slot_clearance_mm * 2.0,
                "ptfe_pad_length": params.ptfe_pad_length_mm,
                "color": "#f59e0b"
            })

        # 3. Side Warren Trusses (Left & Right)
        for x_sign, side_name in [(-1.0, "LEFT"), (1.0, "RIGHT")]:
            x_pos = x_sign * (W_mm / 2.0)
            
            # Bottom Chord (continuous)
            elements.append({
                "type": "CATWALK_BOTTOM_CHORD",
                "side": side_name,
                "start": (x_pos, 0.0, 0.0),
                "end": (x_pos, L_mm, 0.0),
                "width": params.chord_width_mm,
                "thickness": params.chord_thk_mm,
                "color": "#38bdf8"
            })
            # Top Chord / Handrail (continuous)
            elements.append({
                "type": "CATWALK_TOP_CHORD_HANDRAIL",
                "side": side_name,
                "start": (x_pos, 0.0, H_mm),
                "end": (x_pos, L_mm, H_mm),
                "width": params.chord_width_mm,
                "thickness": params.chord_thk_mm,
                "color": "#0284c7"
            })
            
            # Warren Truss Diagonals
            for p in range(N_panels):
                y0 = p * dx_bay
                y1 = (p + 1) * dx_bay
                
                # Alternating zigzag diagonals
                if p % 2 == 0:
                    d_start = (x_pos, y0, 0.0)
                    d_end = (x_pos, y1, H_mm)
                else:
                    d_start = (x_pos, y0, H_mm)
                    d_end = (x_pos, y1, 0.0)
                    
                elements.append({
                    "type": "CATWALK_WARREN_DIAGONAL",
                    "side": side_name,
                    "bay": p + 1,
                    "start": d_start,
                    "end": d_end,
                    "diameter": params.diagonal_dia_mm,
                    "thickness": params.diagonal_thk_mm,
                    "color": "#0ea5e9"
                })

        # 4. Transverse Floor Beams & Intermediate Mid-Rails
        for p in range(N_panels + 1):
            yp = p * dx_bay
            # Transverse floor beam
            elements.append({
                "type": "CATWALK_TRANSVERSE_BEAM",
                "bay": p,
                "start": (-W_mm / 2.0, yp, 0.0),
                "end": (W_mm / 2.0, yp, 0.0),
                "color": "#475569"
            })
            # Intermediate knee-level handrail posts
            for x_sign in [-1.0, 1.0]:
                elements.append({
                    "type": "HANDRAIL_MID_POST",
                    "start": (x_sign * W_mm / 2.0, yp, 0.0),
                    "end": (x_sign * W_mm / 2.0, yp, H_mm),
                    "color": "#94a3b8"
                })

        # 5. Continuous FRP Serrated Grating Deck & Toe Kickplates
        elements.append({
            "type": "FRP_GRATING_WALKWAY_DECK",
            "start": (0.0, 0.0, 20.0),
            "end": (0.0, L_mm, 20.0),
            "width": W_mm,
            "color": "#16a34a" # marine green non-slip FRP grating
        })
        for x_sign in [-1.0, 1.0]:
            elements.append({
                "type": "CATWALK_TOE_KICKPLATE",
                "start": (x_sign * (W_mm / 2.0 - 20.0), 0.0, 75.0),
                "end": (x_sign * (W_mm / 2.0 - 20.0), L_mm, 75.0),
                "height": 150.0,
                "color": "#facc15" # yellow kickplate
            })

        # 6. Safety Lifebuoy Ring & Mooring Cleat at Midspan
        elements.append({
            "type": "SAFETY_LIFEBUOY_RING",
            "position": (W_mm / 2.0 + 100.0, L_mm / 2.0, H_mm / 2.0),
            "diameter": 750.0,
            "color": "#f97316" # safety orange lifebuoy
        })

        return elements
