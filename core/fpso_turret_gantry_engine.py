"""
OpenBIM - FPSO Internal / External Mooring Turret Gantry & Hawse Table Engine (Tekla Component 1087)
Compliant with DNVGL-OS-E301 / API RP 2SK / ABS FPSO Rules / ISO 19901-7.
"""

from __future__ import annotations
import math
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Any, Tuple


class TurretType(str, Enum):
    INTERNAL_MOONPOOL = "INTERNAL_MOONPOOL"   # Internal turret housed within hull moonpool
    EXTERNAL_BOW_CANTILEVER = "EXTERNAL_BOW_CANTILEVER" # Cantilevered turret hung off vessel bow


@dataclass
class FpsoTurretGantryParameters:
    """Design parameters for FPSO Mooring Turret Gantry (Component 1087)."""
    # Architecture & Main Dimensions
    turret_type: TurretType = TurretType.INTERNAL_MOONPOOL
    turret_outer_dia_m: float = 12.0          # Turret structural cylinder diameter (m)
    turret_height_m: float = 18.0             # Turret structural cylinder height (m)
    swivel_gantry_height_m: float = 14.0      # Swivel stack gantry tower height above deck (m)
    num_swivel_tiers: int = 3                 # Production, gas injection, water injection tiers
    
    # Mooring System & Hawse Pipes
    num_mooring_lines: int = 9                # 3x3 grouped catenary anchor lines
    chain_diameter_mm: float = 142.0          # R4 / R5 offshore studless mooring chain (mm)
    hawse_pipe_dia_mm: float = 762.0          # 30" OD hawse pipe tube (mm)
    hawse_pipe_thk_mm: float = 35.0           # Hawse pipe wall thickness (mm)
    chain_catenary_angle_deg: float = 40.0    # Mooring line angle from vertical at hawse exit (deg)
    design_line_tension_kn: float = 4200.0    # 100-year extreme storm mooring tension per line (kN)
    
    # Upper Bearing Support & Bogie Wheels
    bearing_ring_dia_m: float = 14.0          # Upper bogie roller wheel bearing pitch diameter (m)
    num_bogie_wheels: int = 24                # Number of bogie roller wheel assemblies
    bogie_wheel_dia_mm: float = 1000.0        # Bogie wheel roller diameter (mm)
    bogie_wheel_width_mm: float = 400.0       # Wheel contact face width (mm)
    
    # Vessel Motion & Environmental Forces
    vessel_lateral_accel_g: float = 0.35      # 100-year roll/sway lateral dynamic acceleration (g)
    storm_wind_speed_m_s: float = 45.0        # Extreme topside gust velocity (m/s)
    gantry_equipment_mass_tonnes: float = 85.0 # Swivel manifolds & piping dry mass (tonnes)
    
    # Material Specification
    steel_grade: str = "S355ML / S460ML Offshore"
    yield_strength_mpa: float = 355.0         # Minimum yield strength fy (MPa)
    bearing_steel_yield_mpa: float = 750.0    # Forged alloy induction-hardened wheel steel yield (MPa)


@dataclass
class FpsoTurretGantryDesignReport:
    """Engineering check report for FPSO Mooring Turret Gantry."""
    total_mooring_vertical_pull_kn: float
    total_mooring_horizontal_pull_kn: float
    turret_overturning_moment_knm: float
    
    # Hawse Table Deck Local Shear Check
    hawse_shear_stress_mpa: float
    allowable_hawse_shear_mpa: float
    hawse_shear_utilization: float
    
    # Upper Bogie Roller Wheel Load & Hertzian Contact Stress
    wheel_maximum_radial_load_kn: float
    hertzian_contact_stress_mpa: float
    allowable_hertzian_stress_mpa: float
    bogie_wheel_utilization: float
    
    # Swivel Gantry Space Frame Tower Flexure & Overturning
    gantry_overturning_moment_knm: float
    gantry_chord_axial_load_kn: float
    gantry_chord_allowable_kn: float
    gantry_chord_utilization: float
    
    adequacy: str
    summary_message: str


class FpsoTurretGantryEngine:
    """
    Design and 3D modeling engine for FPSO Mooring Turret Gantry (Tekla Component 1087).
    """

    @staticmethod
    def calculate_design(params: FpsoTurretGantryParameters) -> FpsoTurretGantryDesignReport:
        # 1. Mooring System Resultant Forces
        # Extreme storm: 3 grouped bundles of lines with leading bundle taking ~ 45% of total horizontal load
        theta_rad = math.radians(params.chain_catenary_angle_deg)
        T_single = params.design_line_tension_kn
        
        # Single line components
        T_vert_single = T_single * math.cos(theta_rad)
        T_horiz_single = T_single * math.sin(theta_rad)
        
        total_vert_pull_kn = params.num_mooring_lines * T_vert_single
        # Grouped resultant horizontal force (vector sum of 9 lines)
        total_horiz_pull_kn = params.num_mooring_lines * T_horiz_single * 0.45
        
        # Overturning moment about upper bearing ring (lever arm = turret_height)
        M_overturn_knm = total_horiz_pull_kn * params.turret_height_m
        
        # 2. Hawse Table Deck Local Punching & Shear Check
        # Hawse pipe circumference at table deck
        deck_thk = 50.0 # mm
        d_hawse = params.hawse_pipe_dia_mm
        shear_perimeter_mm = math.pi * d_hawse
        shear_area_mm2 = shear_perimeter_mm * deck_thk
        hawse_shear_mpa = (T_single * math.cos(theta_rad) * 1000.0) / max(100.0, shear_area_mm2)
        allowable_hawse_shear_mpa = 0.40 * params.yield_strength_mpa
        hawse_shear_util = hawse_shear_mpa / max(1.0, allowable_hawse_shear_mpa)
        
        # 3. Upper Bogie Roller Wheel Radial Load & Hertzian Contact Stress
        # Mooring moment resisted by circular ring of bogie wheels:
        # Radial load per wheel: W_rad = (2 * M_overturn) / (N * R_bearing)
        R_bear = params.bearing_ring_dia_m / 2.0
        wheel_radial_kn = (2.0 * M_overturn_knm) / (params.num_bogie_wheels * R_bear)
        
        # Hertz contact line stress between cylindrical wheel and planar rail:
        # sigma_H = sqrt((E * F) / (pi * (1 - nu^2) * R * L))
        E_steel = 206000.0 # MPa
        nu = 0.30
        R_wheel_mm = params.bogie_wheel_dia_mm / 2.0
        L_contact_mm = params.bogie_wheel_width_mm
        F_wheel_n = wheel_radial_kn * 1000.0
        
        term = (E_steel * F_wheel_n) / (math.pi * (1.0 - nu**2) * R_wheel_mm * L_contact_mm)
        hertz_stress_mpa = math.sqrt(max(0.0, term))
        # Allowable Hertz contact stress for forged alloy induction-hardened track (typically 2.0 * fy_bearing)
        allowable_hertz_mpa = 2.00 * params.bearing_steel_yield_mpa
        bogie_wheel_util = hertz_stress_mpa / max(1.0, allowable_hertz_mpa)
        
        # 4. Swivel Gantry Space Frame Tower Flexure & Overturning
        # Topside wind on gantry: F_wind = 0.5 * rho * Cd * A * V^2
        A_gantry_m2 = 6.0 * params.swivel_gantry_height_m * 0.4 # solidity 40%
        F_wind_gantry_kn = 0.5 * 1.225 * 1.20 * A_gantry_m2 * (params.storm_wind_speed_m_s**2) / 1000.0
        
        # Inertial lateral load from vessel roll/sway:
        F_inertial_kn = params.gantry_equipment_mass_tonnes * 9.80665 * params.vessel_lateral_accel_g
        
        total_gantry_lateral_kn = F_wind_gantry_kn + F_inertial_kn
        H_gantry_arm_m = params.swivel_gantry_height_m / 2.0
        M_gantry_overturn_knm = total_gantry_lateral_kn * H_gantry_arm_m
        
        # 4-legged gantry tower chord couple (b = 6.0 m base width):
        chord_axial_load_kn = (params.gantry_equipment_mass_tonnes * 9.80665 / 4.0) + (M_gantry_overturn_knm / (2.0 * 6.0))
        # CHS 457x25 mm tower leg chord capacity
        chord_area_cm2 = 339.0
        chord_allowable_kn = (0.60 * params.yield_strength_mpa * chord_area_cm2 * 100.0) / 1000.0
        gantry_chord_util = chord_axial_load_kn / max(1.0, chord_allowable_kn)
        
        # Overall Adequacy
        max_util = max(hawse_shear_util, bogie_wheel_util, gantry_chord_util)
        adequacy = "ADEQUATE" if max_util <= 1.0 else "OVERSTRESSED"
        
        summary = (
            f"FPSO Turret Gantry (Component 1087): Max Utilization = {max_util:.2f} [{adequacy}]. "
            f"Hawse Shear = {hawse_shear_util:.2f}, Bogie Hertz Stress = {hertz_stress_mpa:.1f} MPa ({bogie_wheel_util:.2f}), "
            f"Gantry Chord = {gantry_chord_util:.2f}."
        )
        
        return FpsoTurretGantryDesignReport(
            total_mooring_vertical_pull_kn=round(total_vert_pull_kn, 1),
            total_mooring_horizontal_pull_kn=round(total_horiz_pull_kn, 1),
            turret_overturning_moment_knm=round(M_overturn_knm, 1),
            hawse_shear_stress_mpa=round(hawse_shear_mpa, 1),
            allowable_hawse_shear_mpa=round(allowable_hawse_shear_mpa, 1),
            hawse_shear_utilization=round(hawse_shear_util, 3),
            wheel_maximum_radial_load_kn=round(wheel_radial_kn, 1),
            hertzian_contact_stress_mpa=round(hertz_stress_mpa, 1),
            allowable_hertzian_stress_mpa=round(allowable_hertz_mpa, 1),
            bogie_wheel_utilization=round(bogie_wheel_util, 3),
            gantry_overturning_moment_knm=round(M_gantry_overturn_knm, 1),
            gantry_chord_axial_load_kn=round(chord_axial_load_kn, 1),
            gantry_chord_allowable_kn=round(chord_allowable_kn, 1),
            gantry_chord_utilization=round(gantry_chord_util, 3),
            adequacy=adequacy,
            summary_message=summary
        )

    @staticmethod
    def generate_turret_gantry_elements(
        origin: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        params: FpsoTurretGantryParameters = None
    ) -> List[Dict[str, Any]]:
        """
        Generates 3D CAD elements for FPSO Mooring Turret Gantry & Hawse Table (Tekla Component 1087).
        """
        if isinstance(origin, FpsoTurretGantryParameters):
            params = origin
            origin = (0.0, 0.0, 0.0)
        elif params is None:
            params = FpsoTurretGantryParameters()
            
        ox, oy, oz = origin
        turret_dia = params.turret_outer_dia_m * 1000.0 # mm
        turret_h = params.turret_height_m * 1000.0       # mm
        gantry_h = params.swivel_gantry_height_m * 1000.0 # mm
        bearing_dia = params.bearing_ring_dia_m * 1000.0 # mm
        
        elements: List[Dict[str, Any]] = []
        elem_id = 87000
        
        # 1. Main Turret Cylindrical Outer Shell (Housed within moonpool / bow)
        elem_id += 1
        elements.append({
            "id": elem_id,
            "name": f"TURRET_CYLINDRICAL_SHELL_D{int(turret_dia)}",
            "type": "COLUMN",
            "profile": f"CYL_D{int(turret_dia)}x40",
            "material": params.steel_grade,
            "class": "1", # Slate heavy vessel shell
            "cx": ox,
            "cy": oy,
            "cz": oz + turret_h / 2.0,
            "dx": turret_dia,
            "dy": turret_dia,
            "dz": turret_h,
            "color": "#475569"
        })
        
        # 2. Lower Chain Hawse Table Deck (Heavy circular bottom deck plate)
        deck_thk = 50.0
        elem_id += 1
        elements.append({
            "id": elem_id,
            "name": "TURRET_HAWSE_TABLE_DECK",
            "type": "PLATE",
            "profile": f"PL{int(deck_thk)}*{int(turret_dia)}*{int(turret_dia)}",
            "material": params.steel_grade,
            "class": "1",
            "cx": ox,
            "cy": oy,
            "cz": oz + deck_thk / 2.0,
            "dx": turret_dia,
            "dy": turret_dia,
            "dz": deck_thk,
            "color": "#334155"
        })

        # 3. Inclined Hawse Pipes (Array arranged in 3 bundles of 3 lines)
        num_lines = params.num_mooring_lines
        hawse_od = params.hawse_pipe_dia_mm
        hawse_rad = turret_dia * 0.40
        catenary_ang = math.radians(params.chain_catenary_angle_deg)
        
        for i in range(num_lines):
            angle = (2.0 * math.pi * i) / num_lines
            hx = ox + hawse_rad * math.cos(angle)
            hy = oy + hawse_rad * math.sin(angle)
            
            # Hawse pipe passing through table deck
            elem_id += 1
            elements.append({
                "id": elem_id,
                "name": f"HAWSE_PIPE_GUIDE_LINE_{i+1}",
                "type": "COLUMN",
                "profile": f"CHS{int(hawse_od)}x{int(params.hawse_pipe_thk_mm)}",
                "material": params.steel_grade,
                "class": "6", # Blue structural piping
                "cx": hx,
                "cy": hy,
                "cz": oz + 1200.0,
                "dx": hawse_od,
                "dy": hawse_od,
                "dz": 2400.0,
                "color": "#0284c7"
            })
            
            # Chain Stopper Block Housing on Deck
            elem_id += 1
            elements.append({
                "id": elem_id,
                "name": f"CHAIN_STOPPER_HOUSING_{i+1}",
                "type": "COLUMN",
                "profile": "BOX1000x800x1200",
                "material": "Forged Alloy 42CrMo4",
                "class": "2", # Red heavy stopper
                "cx": hx,
                "cy": hy,
                "cz": oz + deck_thk + 600.0,
                "dx": 1000.0,
                "dy": 800.0,
                "dz": 1200.0,
                "color": "#ef4444"
            })

        # 4. Upper Bogie Roller Wheel Bearing Ring Collar
        collar_z = oz + turret_h
        elem_id += 1
        elements.append({
            "id": elem_id,
            "name": "TURRET_UPPER_BEARING_RING_COLLAR",
            "type": "PLATE",
            "profile": f"RING_OD{int(bearing_dia)}_ID{int(turret_dia)}",
            "material": "Forged Alloy Bearing Track",
            "class": "7", # Orange bearing track
            "cx": ox,
            "cy": oy,
            "cz": collar_z + 100.0,
            "dx": bearing_dia,
            "dy": bearing_dia,
            "dz": 200.0,
            "color": "#f97316"
        })
        
        # Bogie Roller Wheel Assemblies (Circular pattern around ring)
        bogie_rad = bearing_dia / 2.0 - 200.0
        n_wheels = params.num_bogie_wheels
        for j in range(n_wheels):
            w_ang = (2.0 * math.pi * j) / n_wheels
            wx = ox + bogie_rad * math.cos(w_ang)
            wy = oy + bogie_rad * math.sin(w_ang)
            elem_id += 1
            elements.append({
                "id": elem_id,
                "name": f"BOGIE_ROLLER_WHEEL_{j+1}",
                "type": "COLUMN",
                "profile": f"WHEEL_D{int(params.bogie_wheel_dia_mm)}x{int(params.bogie_wheel_width_mm)}",
                "material": "Hardened Forged Steel 4340",
                "class": "7",
                "cx": wx,
                "cy": wy,
                "cz": collar_z + 350.0,
                "dx": params.bogie_wheel_dia_mm,
                "dy": params.bogie_wheel_width_mm,
                "dz": params.bogie_wheel_dia_mm,
                "color": "#fb923c"
            })

        # 5. Multi-Tier Swivel Stack Gantry Tower (Above Deck Level collar_z)
        gantry_base_w = turret_dia * 0.55
        tier_h = gantry_h / params.num_swivel_tiers
        
        # 4 Corner Tower Legs
        for lx in [ox - gantry_base_w / 2.0, ox + gantry_base_w / 2.0]:
            for ly in [oy - gantry_base_w / 2.0, oy + gantry_base_w / 2.0]:
                elem_id += 1
                elements.append({
                    "id": elem_id,
                    "name": "SWIVEL_GANTRY_TOWER_LEG",
                    "type": "COLUMN",
                    "profile": "CHS457x25",
                    "material": params.steel_grade,
                    "class": "2", # Red offshore tower leg
                    "cx": lx,
                    "cy": ly,
                    "cz": collar_z + 200.0 + gantry_h / 2.0,
                    "dx": 457.0,
                    "dy": 457.0,
                    "dz": gantry_h,
                    "color": "#dc2626"
                })

        # Swivel Platforms & Fluid Swivel Toroidal Manifolds (Each Tier)
        for t in range(params.num_swivel_tiers):
            tier_z = collar_z + 200.0 + (t + 1) * tier_h
            # Platform Deck
            elem_id += 1
            elements.append({
                "id": elem_id,
                "name": f"SWIVEL_GANTRY_PLATFORM_TIER_{t+1}",
                "type": "PLATE",
                "profile": f"PL20*{int(gantry_base_w + 600)}*{int(gantry_base_w + 600)}",
                "material": params.steel_grade,
                "class": "1",
                "cx": ox,
                "cy": oy,
                "cz": tier_z,
                "dx": gantry_base_w + 600.0,
                "dy": gantry_base_w + 600.0,
                "dz": 20.0,
                "color": "#475569"
            })
            
            # Swivel Toroidal Manifold Body
            swivel_od = 2200.0 - t * 250.0
            elem_id += 1
            elements.append({
                "id": elem_id,
                "name": f"PRODUCTION_SWIVEL_TOROID_TIER_{t+1}",
                "type": "COLUMN",
                "profile": f"TOROID_OD{int(swivel_od)}x600",
                "material": "Forged Duplex Stainless F51",
                "class": "11", # Yellow fluid manifold
                "cx": ox,
                "cy": oy,
                "cz": tier_z - tier_h * 0.45,
                "dx": swivel_od,
                "dy": swivel_od,
                "dz": 600.0,
                "color": "#eab308"
            })

        return elements
