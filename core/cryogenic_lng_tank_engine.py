"""
OpenBIM - Cryogenic LNG Double-Wall Full-Containment Tank Engine (Tekla Component 1097)
Compliant with API 620 Appendix Q & R / EN 14620 / NFPA 59A / ACI 376.
"""

import math
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Any


class ContainmentType(str, Enum):
    FULL_CONTAINMENT = "FULL_CONTAINMENT"        # 9% Ni inner tank + Prestressed concrete outer tank
    DOUBLE_CONTAINMENT = "DOUBLE_CONTAINMENT"    # 9% Ni inner tank + Secondary steel outer tank
    MEMBRANE_CONTAINMENT = "MEMBRANE_CONTAINMENT" # Corrugated stainless steel membrane + Concrete outer


@dataclass
class CryogenicLngTankParameters:
    """Design parameters for Cryogenic LNG Full-Containment Storage Tank (1097)."""
    # Inner Primary Containment Tank (9% Ni Steel)
    inner_tank_diameter_mm: float = 80000.0      # 80 m inner diameter (approx. 160,000 m\u00b3 capacity)
    inner_tank_height_mm: float = 36000.0        # 36 m inner shell height
    inner_bottom_course_thickness_mm: float = 32.0 # Bottom course plate thickness (mm)
    design_liquid_level_mm: float = 34000.0      # Maximum operating liquid height (mm)
    lng_density_kg_m3: float = 450.0             # Liquefied Natural Gas density at -162\u00b0C (kg/m\u00b3)
    inner_tank_material: str = "ASTM A553 Type I (9% Ni)" # 9% Nickel cryogenic steel
    allowable_stress_9ni_mpa: float = 226.0      # API 620 App Q allowable design stress (MPa)
    joint_efficiency: float = 1.0                # Joint efficiency (100% full RT)
    corrosion_allowance_mm: float = 0.0          # Non-corrosive cryogenic service (API 620 standard)
    operating_temperature_c: float = -162.0      # Boiling point of LNG at atmospheric pressure (\u00b0C)
    
    # Outer Secondary Containment Tank (Prestressed Concrete Wall & Dome)
    outer_tank_diameter_mm: float = 84000.0      # 84 m outer diameter (2 m annular gap)
    outer_tank_height_mm: float = 40000.0        # 40 m outer wall height
    outer_wall_thickness_mm: float = 800.0       # Post-tensioned concrete wall thickness (mm)
    outer_roof_rise_mm: float = 12000.0          # Spherical domed roof rise (mm)
    design_internal_vapor_pressure_kpa: float = 29.0 # Design vapor pressure (290 mbar = 29 kPa)
    
    # Insulation Systems
    annular_insulation_thickness_mm: float = 2000.0 # Expanded perlite annular insulation (2 m)
    bottom_foamglas_thickness_mm: float = 400.0  # Cellular glass high-load insulation blocks (mm)
    foamglas_compressive_strength_kpa: float = 1600.0 # HLB 1600 compressive strength (kPa)
    
    # Suspended Aluminum Deck & Ceiling Hangers
    suspended_deck_diameter_mm: float = 79200.0  # Suspended insulated ceiling diameter (mm)
    suspended_deck_load_kpa: float = 1.20        # Perlite insulation blanket + deck self weight (kPa)
    num_suspension_hanger_rods: int = 160        # Array of stainless steel hanger rods from roof dome
    hanger_rod_diameter_mm: float = 24.0         # Austenitic stainless steel 304/316 hanger rod (mm)
    hanger_rod_allowable_stress_mpa: float = 120.0 # Allowable tension in hanger rods (MPa)
    
    # Seismic & Thermal
    safe_shutdown_earthquake_pga_g: float = 0.25 # SSE peak ground acceleration (g)
    ambient_installation_temp_c: float = 20.0    # Ambient erection temperature (\u00b0C)


@dataclass
class CryogenicLngTankDesignReport:
    """API 620 Appendix Q & EN 14620 engineering verification report."""
    net_storage_capacity_m3: float
    total_lng_mass_tonnes: float
    hydrostatic_bottom_pressure_kpa: float
    total_bottom_design_pressure_kpa: float
    
    # 9% Ni Shell Sizing
    required_bottom_shell_thickness_mm: float
    actual_shell_thickness_mm: float
    shell_thickness_utilization: float
    membrane_hoop_stress_mpa: float
    allowable_stress_mpa: float
    
    # Cooldown Thermal Contraction
    temperature_drop_k: float
    thermal_radial_contraction_mm: float
    thermal_circumferential_contraction_mm: float
    annular_perlite_clearance_status: str
    
    # Suspended Insulated Ceiling Deck
    total_deck_load_kn: float
    hanger_rod_tension_kn: float
    hanger_rod_capacity_kn: float
    hanger_rod_utilization: float
    
    # Seismic Sloshing Wave
    sloshing_natural_period_s: float
    seismic_sloshing_wave_height_mm: float
    freeboard_available_mm: float
    freeboard_margin_status: str
    
    # Base Insulation Bearing
    base_compressive_pressure_kpa: float
    foamglas_allowable_bearing_kpa: float
    base_bearing_utilization: float
    
    adequacy: str
    summary_message: str


class CryogenicLngTankEngine:
    """
    Design and 3D modeling engine for Cryogenic LNG Full-Containment Storage Tanks (Tekla 1097).
    """

    @staticmethod
    def calculate_design(params: CryogenicLngTankParameters) -> CryogenicLngTankDesignReport:
        R_inner_m = (params.inner_tank_diameter_mm / 2.0) / 1000.0
        H_liq_m = params.design_liquid_level_mm / 1000.0
        
        # 1. Capacity & Pressures
        V_net_m3 = math.pi * (R_inner_m ** 2) * H_liq_m
        M_lng_tonnes = (V_net_m3 * params.lng_density_kg_m3) / 1000.0
        
        # Hydrostatic pressure P = rho * g * H
        P_hyd_kpa = (params.lng_density_kg_m3 * 9.80665 * H_liq_m) / 1000.0
        P_tot_kpa = P_hyd_kpa + params.design_internal_vapor_pressure_kpa
        P_tot_mpa = P_tot_kpa / 1000.0
        
        # 2. 9% Ni Shell Sizing per API 620 Appendix Q.3.3.1:
        # t = (P * D) / (2 * S * E) + CA
        D_inner_mm = params.inner_tank_diameter_mm
        S = params.allowable_stress_9ni_mpa
        E = params.joint_efficiency
        t_req_mm = (P_tot_mpa * D_inner_mm) / (2.0 * S * E) + params.corrosion_allowance_mm
        shell_util = t_req_mm / max(1.0, params.inner_bottom_course_thickness_mm)
        
        # Membrane hoop stress
        sigma_hoop = (P_tot_mpa * D_inner_mm) / (2.0 * params.inner_bottom_course_thickness_mm)
        
        # 3. Thermal Contraction during Cryogenic Cooldown
        delta_T = abs(params.ambient_installation_temp_c - params.operating_temperature_c)
        alpha_9ni = 10.5e-6  # coefficient of thermal expansion per Kelvin for 9% Ni
        R_inner_mm = params.inner_tank_diameter_mm / 2.0
        delta_R_mm = alpha_9ni * delta_T * R_inner_mm
        delta_C_mm = 2.0 * math.pi * delta_R_mm
        
        perlite_clearance_ok = delta_R_mm < (params.annular_insulation_thickness_mm * 0.10)
        perlite_status = "ADEQUATE" if perlite_clearance_ok else "COMPACTED"
        
        # 4. Suspended Insulated Ceiling Deck
        R_deck_m = (params.suspended_deck_diameter_mm / 2.0) / 1000.0
        A_deck_m2 = math.pi * (R_deck_m ** 2)
        W_deck_kn = A_deck_m2 * params.suspended_deck_load_kpa
        
        N_hangers = max(12, params.num_suspension_hanger_rods)
        T_rod_kn = W_deck_kn / N_hangers
        
        A_rod_mm2 = (math.pi / 4.0) * (params.hanger_rod_diameter_mm ** 2)
        T_rod_cap_kn = (A_rod_mm2 * params.hanger_rod_allowable_stress_mpa) / 1000.0
        hanger_util = T_rod_kn / max(0.1, T_rod_cap_kn)
        
        # 5. Seismic Convective Sloshing Wave (Housner / EN 14620 / API 620 App L)
        # T_slosh = 2 * pi * sqrt(R / (1.84 * g * tanh(1.84 * H / R)))
        tanh_arg = (1.84 * H_liq_m) / R_inner_m
        tanh_val = math.tanh(min(10.0, tanh_arg))
        T_slosh_s = 2.0 * math.pi * math.sqrt(R_inner_m / (1.84 * 9.80665 * max(0.01, tanh_val)))
        
        # Convective spectral acceleration Sa(c) ~ (PGA * 0.6) / T_slosh
        Sa_slosh_ms2 = min(9.80665, (params.safe_shutdown_earthquake_pga_g * 9.80665 * 0.60) / max(1.0, T_slosh_s))
        d_slosh_m = 0.84 * R_inner_m * (Sa_slosh_ms2 / 9.80665)
        d_slosh_mm = d_slosh_m * 1000.0
        
        freeboard_mm = params.inner_tank_height_mm - params.design_liquid_level_mm
        freeboard_ok = freeboard_mm >= d_slosh_mm
        freeboard_status = "ADEQUATE" if freeboard_ok else "INSUFFICIENT"
        
        # 6. Foamglas Compressive Base Bearing Check
        base_pressure_kpa = P_hyd_kpa + 15.0  # + tank self weight
        base_bearing_util = base_pressure_kpa / max(1.0, params.foamglas_compressive_strength_kpa)
        
        # Overall Adequacy
        is_adequate = (
            shell_util <= 1.00 and
            hanger_util <= 1.00 and
            freeboard_ok and
            base_bearing_util <= 1.00
        )
        adequacy = "ADEQUATE" if is_adequate else "INADEQUATE"
        
        summary = (
            f"Cryogenic LNG Tank D={params.inner_tank_diameter_mm/1000:.0f}m / H={params.inner_tank_height_mm/1000:.0f}m: "
            f"Capacity {V_net_m3:.0f}m\u00b3 ({M_lng_tonnes:.0f}t LNG). Shell req {t_req_mm:.1f}mm "
            f"(actual {params.inner_bottom_course_thickness_mm:.1f}mm, util {shell_util:.2f}). "
            f"Thermal contraction {delta_R_mm:.1f}mm. Hangers util {hanger_util:.2f}. "
            f"Slosh wave {d_slosh_mm:.0f}mm vs freeboard {freeboard_mm:.0f}mm. Status: {adequacy}."
        )
        
        return CryogenicLngTankDesignReport(
            net_storage_capacity_m3=round(V_net_m3, 1),
            total_lng_mass_tonnes=round(M_lng_tonnes, 1),
            hydrostatic_bottom_pressure_kpa=round(P_hyd_kpa, 1),
            total_bottom_design_pressure_kpa=round(P_tot_kpa, 1),
            required_bottom_shell_thickness_mm=round(t_req_mm, 2),
            actual_shell_thickness_mm=round(params.inner_bottom_course_thickness_mm, 2),
            shell_thickness_utilization=round(shell_util, 3),
            membrane_hoop_stress_mpa=round(sigma_hoop, 2),
            allowable_stress_mpa=round(S, 2),
            temperature_drop_k=round(delta_T, 1),
            thermal_radial_contraction_mm=round(delta_R_mm, 1),
            thermal_circumferential_contraction_mm=round(delta_C_mm, 1),
            annular_perlite_clearance_status=perlite_status,
            total_deck_load_kn=round(W_deck_kn, 1),
            hanger_rod_tension_kn=round(T_rod_kn, 1),
            hanger_rod_capacity_kn=round(T_rod_cap_kn, 1),
            hanger_rod_utilization=round(hanger_util, 3),
            sloshing_natural_period_s=round(T_slosh_s, 2),
            seismic_sloshing_wave_height_mm=round(d_slosh_mm, 1),
            freeboard_available_mm=round(freeboard_mm, 1),
            freeboard_margin_status=freeboard_status,
            base_compressive_pressure_kpa=round(base_pressure_kpa, 1),
            foamglas_allowable_bearing_kpa=round(params.foamglas_compressive_strength_kpa, 1),
            base_bearing_utilization=round(base_bearing_util, 3),
            adequacy=adequacy,
            summary_message=summary
        )

    @staticmethod
    def generate_scene_elements(params: CryogenicLngTankParameters) -> List[Dict[str, Any]]:
        """Generates 3D CAD scene elements for Cryogenic LNG Full-Containment Tank."""
        elements = []
        R_in = params.inner_tank_diameter_mm / 2.0
        H_in = params.inner_tank_height_mm
        R_out = params.outer_tank_diameter_mm / 2.0
        H_out = params.outer_tank_height_mm
        
        # 1. Outer Prestressed Concrete Containment Wall
        elements.append({
            "type": "OUTER_CONCRETE_WALL",
            "center": (0.0, 0.0, H_out / 2.0),
            "radius": R_out,
            "height": H_out,
            "thickness": params.outer_wall_thickness_mm,
            "color": "#64748b"
        })
        
        # Outer Domed Concrete/Carbon Steel Roof
        elements.append({
            "type": "OUTER_DOMED_ROOF",
            "center": (0.0, 0.0, H_out),
            "radius": R_out,
            "rise": params.outer_roof_rise_mm,
            "color": "#475569"
        })
        
        # 2. Cellular Glass (Foamglas) Load-Bearing Insulation Base
        elements.append({
            "type": "BOTTOM_FOAMGLAS_RING",
            "center": (0.0, 0.0, params.bottom_foamglas_thickness_mm / 2.0),
            "radius": R_in + 500.0,
            "thickness": params.bottom_foamglas_thickness_mm,
            "color": "#1e293b"
        })
        
        # 3. Inner 9% Ni Steel Cryogenic Tank Shell
        Z_in_base = params.bottom_foamglas_thickness_mm
        elements.append({
            "type": "INNER_9NI_TANK_SHELL",
            "center": (0.0, 0.0, Z_in_base + H_in / 2.0),
            "radius": R_in,
            "height": H_in,
            "thickness": params.inner_bottom_course_thickness_mm,
            "material": params.inner_tank_material,
            "color": "#38bdf8"
        })
        
        # Inner Tank Annular Bottom Plate
        elements.append({
            "type": "INNER_ANNULAR_BOTTOM_PLATE",
            "center": (0.0, 0.0, Z_in_base),
            "radius": R_in,
            "color": "#0284c7"
        })
        
        # 4. Annular Perlite Insulation Buffer Zone
        elements.append({
            "type": "ANNULAR_PERLITE_ZONE",
            "center": (0.0, 0.0, H_out / 2.0),
            "inner_radius": R_in,
            "outer_radius": R_out - params.outer_wall_thickness_mm,
            "height": H_in,
            "color": "#f8fafc"
        })
        
        # 5. Suspended Insulated Aluminum Deck Plate
        Z_deck = Z_in_base + H_in - 500.0
        R_deck = params.suspended_deck_diameter_mm / 2.0
        elements.append({
            "type": "SUSPENDED_ALUMINUM_DECK",
            "center": (0.0, 0.0, Z_deck),
            "radius": R_deck,
            "thickness": 25.0,
            "color": "#94a3b8"
        })
        
        # 6. Array of Stainless Steel Ceiling Hanger Rods (sample 16 displayed for CAD performance)
        N_display_hangers = min(16, params.num_suspension_hanger_rods)
        Z_roof_apex = H_out + params.outer_roof_rise_mm
        for i in range(N_display_hangers):
            theta = i * (2.0 * math.pi / N_display_hangers)
            # Pick a radius on the deck (e.g. 0.85 R_deck)
            r_pick = R_deck * 0.85
            x = r_pick * math.cos(theta)
            y = r_pick * math.sin(theta)
            
            # Sphere dome height at this radius:
            # Sphere radius approx R_sph = (R_out^2 + f^2) / (2f)
            z_roof_at_r = H_out + params.outer_roof_rise_mm * (1.0 - (r_pick / R_out)**2)
            
            elements.append({
                "type": "SUSPENSION_HANGER_ROD",
                "index": i + 1,
                "start": (x, y, Z_deck),
                "end": (x, y, z_roof_at_r),
                "diameter": params.hanger_rod_diameter_mm,
                "color": "#e2e8f0"
            })
            
        # 7. Roof Process Nozzles (Boil-Off Gas BOG & Safety Pressure Relief)
        elements.append({
            "type": "ROOF_BOG_NOZZLE",
            "center": (R_deck * 0.4, 0.0, Z_roof_apex - 2000.0),
            "diameter": 600.0,
            "height": 2500.0,
            "color": "#f59e0b"
        })
        elements.append({
            "type": "ROOF_SAFETY_RELIEF_VALVE",
            "center": (-R_deck * 0.4, 0.0, Z_roof_apex - 2000.0),
            "diameter": 500.0,
            "height": 3000.0,
            "color": "#ef4444"
        })
        
        return elements
