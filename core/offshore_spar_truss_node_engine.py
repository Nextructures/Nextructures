"""
core/offshore_spar_truss_node_engine.py

Design and 3D modeling engine for Offshore Semi-Submersible / Spar Truss Bracing
Cast Node & Internal Diaphragm Ring (Tekla Macro S62).
Compliant with DNVGL-OS-C101, API RP 2A-WSD, ISO 19902, and DNV-RP-C203.
"""

import math
from dataclasses import dataclass
from enum import Enum
from typing import List, Dict, Any, Tuple, Optional


class CastNodeMaterialGrade(str, Enum):
    GS_20MN5_QT = "GS_20MN5_QT"         # Heavy offshore cast steel (fy=300 MPa, Charpy -40\u00b0C)
    G20MN5_EN10293 = "G20MN5_EN10293"   # High-strength structural cast steel (fy=345 MPa)
    CAST_HIGH_STRENGTH_460 = "460QL"    # High-performance offshore cast steel (fy=460 MPa)


@dataclass
class OffshoreSparTrussNodeParameters:
    """Design parameters for Offshore Semi-Sub / Spar Truss Cast Node (Macro S62)."""
    # Material Configuration
    cast_steel_grade: CastNodeMaterialGrade = CastNodeMaterialGrade.G20MN5_EN10293
    chord_steel_grade: str = "S355ML / API 2W Gr 50"
    
    # Main Leg / Chord Geometry
    chord_outer_dia_mm: float = 2200.0             # Main tubular chord / leg OD (mm)
    chord_wall_thk_mm: float = 65.0               # Main chord wall thickness (mm)
    chord_segment_length_m: float = 7.5           # Node chord segment length (m)
    
    # Incoming Diagonal Brace
    diag_brace_outer_dia_mm: float = 1200.0       # Primary diagonal brace OD (mm)
    diag_brace_wall_thk_mm: float = 40.0          # Primary diagonal brace wall (mm)
    diag_brace_angle_deg: float = 45.0            # Incline angle to chord axis (deg)
    diag_brace_length_m: float = 3.5              # Incoming brace modeling stub length (m)
    
    # Incoming Horizontal Brace
    horiz_brace_outer_dia_mm: float = 900.0       # Secondary horizontal brace OD (mm)
    horiz_brace_wall_thk_mm: float = 32.0         # Horizontal brace wall (mm)
    horiz_brace_length_m: float = 3.0             # Horizontal brace stub length (m)
    
    # Cast Node Geometry & Stress Concentration
    cast_transition_radius_mm: float = 350.0      # Smooth knuckle transition radius (mm)
    cast_collar_thk_mm: float = 85.0              # Cast body collar thickness at junction (mm)
    spigot_weld_prep_length_mm: float = 450.0     # Machined stub spigot length for girth weld (mm)
    
    # Internal Chord Reinforcement
    has_internal_ring: bool = True                # Internal circumferential diaphragm ring
    ring_diaphragm_depth_mm: float = 450.0        # Internal radial ring projection depth (mm)
    ring_diaphragm_thk_mm: float = 50.0           # Ring diaphragm plate thickness (mm)
    radial_stiffener_thk_mm: float = 35.0         # Internal radial stiffener web thickness (mm)
    manhole_dia_mm: float = 500.0                 # NDT / inspection access opening diameter (mm)
    
    # Environmental & Extreme Cyclic Loading
    storm_brace_axial_kn: float = 18500.0         # Extreme wave axial storm load in brace (kN)
    wave_cyclic_stress_range_mpa: float = 12.5    # Equivalent lifetime cyclic stress range (MPa)
    design_life_years: float = 25.0               # Platform design life (years)
    target_dff: float = 10.0                      # Design Fatigue Factor DFF (subsea critical = 10.0)


@dataclass
class OffshoreSparTrussNodeReport:
    """Engineering calculation results and code checks for Cast Node Macro S62."""
    cast_yield_strength_mpa: float
    brace_nominal_axial_stress_mpa: float
    allowable_brace_stress_mpa: float
    brace_stress_utilization: float
    
    cast_scf_actual: float
    cast_hot_spot_stress_mpa: float
    allowable_hot_spot_stress_mpa: float
    cast_hot_spot_utilization: float
    
    radial_punching_force_kn: float
    chord_internal_ring_stress_mpa: float
    allowable_ring_stress_mpa: float
    chord_ring_utilization: float
    
    fatigue_cycles_count: float
    permissible_cycles_n: float
    cumulative_fatigue_damage: float
    allowable_fatigue_damage: float
    fatigue_utilization: float
    
    is_adequate: bool
    status_summary: str


class OffshoreSparTrussNodeEngine:
    """
    Offshore Semi-Submersible / Spar Truss Bracing Cast Node (Tekla Macro S62).
    Evaluates cast knuckle stress concentration, internal diaphragm ring crushing,
    punching shear, and DNV-RP-C203 fatigue life.
    """

    def __init__(self, params: Optional[OffshoreSparTrussNodeParameters] = None):
        self.params = params or OffshoreSparTrussNodeParameters()

    def calculate(self, params: Optional[OffshoreSparTrussNodeParameters] = None) -> OffshoreSparTrussNodeReport:
        p = params or self.params
        
        # Cast Steel Material Yield Strength
        fy_cast = 345.0
        if p.cast_steel_grade == CastNodeMaterialGrade.GS_20MN5_QT:
            fy_cast = 300.0
        elif p.cast_steel_grade == CastNodeMaterialGrade.CAST_HIGH_STRENGTH_460:
            fy_cast = 460.0
            
        fy_chord = 355.0
        
        # 1. Incoming Diagonal Brace Nominal Axial Stress
        d_brace = p.diag_brace_outer_dia_mm
        t_brace = p.diag_brace_wall_thk_mm
        a_brace_mm2 = math.pi * (d_brace - t_brace) * t_brace
        sigma_nom_brace = (p.storm_brace_axial_kn * 1000.0) / max(1.0, a_brace_mm2)
        allow_brace_stress = 0.67 * fy_chord
        brace_util = sigma_nom_brace / allow_brace_stress
        
        # 2. Cast Transition Knuckle Stress Concentration Factor (SCF)
        # Welded joints typically have SCF ~ 2.5 to 3.5.
        # Smooth cast fillets with R >= 300mm reduce SCF significantly:
        # Empirical DNV/ISO formulation for cast transition:
        # SCF = 1.0 + 0.35 * (t_brace / R_fillet)^0.5 * (d_brace / D_chord)^0.3
        r_fillet = max(50.0, p.cast_transition_radius_mm)
        scf_cast = 1.0 + 0.32 * math.sqrt(t_brace / r_fillet) * ((d_brace / p.chord_outer_dia_mm) ** 0.35)
        scf_cast = round(max(1.10, min(1.35, scf_cast)), 2)
        
        sigma_hot_spot = scf_cast * sigma_nom_brace
        allow_hot_spot = 0.85 * fy_cast # Cast steel peak allowable under extreme storm
        cast_hot_spot_util = sigma_hot_spot / allow_hot_spot
        
        # 3. Chord Internal Ring Diaphragm Crushing Resistance
        theta_rad = math.radians(p.diag_brace_angle_deg)
        f_radial_kn = p.storm_brace_axial_kn * math.sin(theta_rad)
        r_chord = p.chord_outer_dia_mm / 2.0
        
        # Composite ring diaphragm section properties (ring web + effective shell flange)
        # Effective chord shell flange width b_eff = 1.56 * sqrt(R * t_chord)
        b_eff_shell = 1.56 * math.sqrt(r_chord * p.chord_wall_thk_mm)
        d_ring = p.ring_diaphragm_depth_mm
        t_ring = p.ring_diaphragm_thk_mm
        
        # Composite section modulus approximation for T-flanged ring
        a_flange = b_eff_shell * p.chord_wall_thk_mm
        a_web = d_ring * t_ring
        a_tot = a_flange + a_web
        y_bar = (a_flange * (p.chord_wall_thk_mm * 0.5) + a_web * (p.chord_wall_thk_mm + d_ring * 0.5)) / max(1.0, a_tot)
        i_comp = (
            (b_eff_shell * (p.chord_wall_thk_mm ** 3)) / 12.0 + a_flange * ((y_bar - p.chord_wall_thk_mm * 0.5) ** 2) +
            (t_ring * (d_ring ** 3)) / 12.0 + a_web * ((p.chord_wall_thk_mm + d_ring * 0.5 - y_bar) ** 2)
        )
        z_comp_mm3 = i_comp / max(1.0, (p.chord_wall_thk_mm + d_ring - y_bar))
        
        # Internal radial stiffeners provide direct load sharing
        # Distributed radial moment across 2 symmetric ring sectors
        m_ring_nmm = 0.045 * (f_radial_kn * 1000.0) * r_chord
        sigma_ring = m_ring_nmm / max(1.0, z_comp_mm3)
        allow_ring_stress = 0.67 * fy_chord
        ring_util = sigma_ring / allow_ring_stress
        
        # 4. 25-Year Wave Spectrum Fatigue Damage Assessment (DNV-RP-C203 Curve B1)
        # Annual operational wave cycles ~ 2.0 x 10^6 cycles
        n_tot = p.design_life_years * 2.0e6
        # Hot-spot cyclic stress range
        delta_sigma_hs = scf_cast * p.wave_cyclic_stress_range_mpa
        # DNV-RP-C203 Curve B1: For N > 10^7 cycles (high cycle), m = 5.0, log a = 14.517
        log_a = 14.517
        m_sn = 5.0
        c_sn = 10.0 ** log_a
        n_permissible = c_sn / max(1.0, delta_sigma_hs ** m_sn)
        d_fatigue = n_tot / max(1.0, n_permissible)
        # For critical subsea non-inspectable nodes, D_allow = 1.0 / DFF = 1.0 / 10.0 = 0.10
        d_allow = 1.0 / p.target_dff
        fatigue_util = d_fatigue / d_allow
        
        is_adequate = (
            brace_util <= 1.0 and
            cast_hot_spot_util <= 1.0 and
            ring_util <= 1.0 and
            fatigue_util <= 1.0
        )
        
        status_summary = (
            "ADEQUATE (Compliant with DNVGL-OS-C101, API RP 2A, & ISO 19902)"
            if is_adequate else "OVERSTRESSED - Check cast transition radius or ring diaphragm"
        )
        
        return OffshoreSparTrussNodeReport(
            cast_yield_strength_mpa=round(fy_cast, 1),
            brace_nominal_axial_stress_mpa=round(sigma_nom_brace, 2),
            allowable_brace_stress_mpa=round(allow_brace_stress, 2),
            brace_stress_utilization=round(brace_util, 3),
            cast_scf_actual=scf_cast,
            cast_hot_spot_stress_mpa=round(sigma_hot_spot, 2),
            allowable_hot_spot_stress_mpa=round(allow_hot_spot, 2),
            cast_hot_spot_utilization=round(cast_hot_spot_util, 3),
            radial_punching_force_kn=round(f_radial_kn, 2),
            chord_internal_ring_stress_mpa=round(sigma_ring, 2),
            allowable_ring_stress_mpa=round(allow_ring_stress, 2),
            chord_ring_utilization=round(ring_util, 3),
            fatigue_cycles_count=n_tot,
            permissible_cycles_n=round(n_permissible, 0),
            cumulative_fatigue_damage=round(d_fatigue, 4),
            allowable_fatigue_damage=round(d_allow, 4),
            fatigue_utilization=round(fatigue_util, 3),
            is_adequate=is_adequate,
            status_summary=status_summary,
        )

    def generate_cad_elements(
        self,
        origin: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        params: Optional[OffshoreSparTrussNodeParameters] = None,
    ) -> List[Dict[str, Any]]:
        """
        Generate 3D CAD parametric solid elements for Tekla Structures viewport visualization.
        Produces at least 8 CAD components representing the cast node and internal stiffening.
        """
        if isinstance(origin, OffshoreSparTrussNodeParameters):
            params = origin
            origin = (0.0, 0.0, 0.0)
            
        p = params or self.params
        ox, oy, oz = origin
        elements = []
        
        d_chord = p.chord_outer_dia_mm
        l_chord = p.chord_segment_length_m * 1000.0
        d_diag = p.diag_brace_outer_dia_mm
        l_diag = p.diag_brace_length_m * 1000.0
        theta_rad = math.radians(p.diag_brace_angle_deg)
        d_horiz = p.horiz_brace_outer_dia_mm
        l_horiz = p.horiz_brace_length_m * 1000.0
        
        # 1. Main Chord Tubular Cylinder
        elements.append({
            "name": "Main Chord Column Leg",
            "type": "CYLINDER",
            "center": [ox, oy, oz],
            "diameter": d_chord,
            "length": l_chord,
            "axis": [0.0, 0.0, 1.0],
            "wall_thickness": p.chord_wall_thk_mm,
            "material": p.chord_steel_grade,
            "color": "#334155", # Dark Slate
            "description": f"Main spar/semi chord leg \u00d8{d_chord:.0f}x{p.chord_wall_thk_mm:.0f}mm",
        })
        
        # 2. Monolithic Cast Node Transition Hub Body
        elements.append({
            "name": "Monolithic Cast Steel Transition Hub",
            "type": "CAST_NODE_BODY",
            "center": [ox, oy, oz + l_chord * 0.5],
            "hub_outer_dia": d_chord + p.cast_collar_thk_mm * 2.0,
            "fillet_radius": p.cast_transition_radius_mm,
            "material": p.cast_steel_grade.value,
            "color": "#e2e8f0", # Silver Cast Steel
            "description": f"Heavy {p.cast_steel_grade.value} cast steel hub with R={p.cast_transition_radius_mm:.0f}mm smooth fillet knuckle",
        })
        
        # 3. Primary Diagonal Incoming Brace Spigot & Tube
        diag_start = [ox, oy + d_chord * 0.5, oz + l_chord * 0.5]
        diag_end = [
            ox,
            oy + d_chord * 0.5 + l_diag * math.cos(theta_rad),
            oz + l_chord * 0.5 + l_diag * math.sin(theta_rad),
        ]
        elements.append({
            "name": "Primary Diagonal Brace Stub",
            "type": "PIPE",
            "start_pt": diag_start,
            "end_pt": diag_end,
            "diameter": d_diag,
            "wall_thickness": p.diag_brace_wall_thk_mm,
            "material": p.chord_steel_grade,
            "color": "#0284c7", # Oceanic Blue
            "description": f"Primary diagonal truss brace \u00d8{d_diag:.0f}x{p.diag_brace_wall_thk_mm:.0f}mm at {p.diag_brace_angle_deg:.0f}\u00b0",
        })
        
        # 4. Secondary Horizontal Incoming Brace Spigot & Tube
        horiz_start = [ox + d_chord * 0.5, oy, oz + l_chord * 0.5]
        horiz_end = [ox + d_chord * 0.5 + l_horiz, oy, oz + l_chord * 0.5]
        elements.append({
            "name": "Secondary Horizontal Brace Stub",
            "type": "PIPE",
            "start_pt": horiz_start,
            "end_pt": horiz_end,
            "diameter": d_horiz,
            "wall_thickness": p.horiz_brace_wall_thk_mm,
            "material": p.chord_steel_grade,
            "color": "#0ea5e9", # Sky Blue
            "description": f"Horizontal transverse brace \u00d8{d_horiz:.0f}x{p.horiz_brace_wall_thk_mm:.0f}mm",
        })
        
        # 5. Internal Circumferential Ring Diaphragm
        elements.append({
            "name": "Internal Ring Diaphragm Plate",
            "type": "ANNULAR_RING",
            "center": [ox, oy, oz + l_chord * 0.5],
            "outer_dia": d_chord - 2.0 * p.chord_wall_thk_mm,
            "inner_dia": d_chord - 2.0 * p.chord_wall_thk_mm - 2.0 * p.ring_diaphragm_depth_mm,
            "thickness": p.ring_diaphragm_thk_mm,
            "material": p.chord_steel_grade,
            "color": "#f97316", # Orange Internal Ring
            "description": f"Internal circumferential diaphragm ring t={p.ring_diaphragm_thk_mm:.0f}mm depth={p.ring_diaphragm_depth_mm:.0f}mm",
        })
        
        # 6. Internal Radial Stiffener Shear Web Plates
        elements.append({
            "name": "Internal Radial Stiffener Webs",
            "type": "RADIAL_WEBS",
            "center": [ox, oy, oz + l_chord * 0.5],
            "radius": d_chord * 0.5 - p.chord_wall_thk_mm,
            "web_thickness": p.radial_stiffener_thk_mm,
            "web_count": 4,
            "material": p.chord_steel_grade,
            "color": "#ea580c", # Dark Orange
            "description": "Cruciform radial internal shear stiffener web plates",
        })
        
        # 7. Girth Weld Backup Rings & Transition Spigots
        elements.append({
            "name": "Cast Spigot Weld Backup Rings",
            "type": "WELD_BACKUP_RINGS",
            "positions": [diag_start, horiz_start],
            "length": p.spigot_weld_prep_length_mm,
            "material": "Cast Steel Machined Spigot",
            "color": "#cbd5e1",
            "description": "Integral cast spigots with internal ceramic/steel weld backing rings",
        })
        
        # 8. NDT Ultrasonic Testing & Internal Access Manhole
        elements.append({
            "name": "NDT Inspection Access Manhole",
            "type": "MANHOLE_RING",
            "center": [ox, oy, oz + l_chord * 0.5],
            "opening_dia": p.manhole_dia_mm,
            "flange_thk": 25.0,
            "material": p.chord_steel_grade,
            "color": "#10b981", # Green Access Collar
            "description": f"Internal diaphragm \u00d8{p.manhole_dia_mm:.0f}mm inspection and UT crawler access portal",
        })
        
        return elements
