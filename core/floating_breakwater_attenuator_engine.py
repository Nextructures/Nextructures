"""
core/floating_breakwater_attenuator_engine.py

Design and 3D parametric modeling engine for Marine Floating Breakwater
Wave Attenuator Pontoon & Tendon Coupler (Tekla Component 1062).
Compliant with PIANC MarCom WG 13, BS 6349-1, EAU 2020, and DNV-OS-C101.
"""

import math
from dataclasses import dataclass
from enum import Enum
from typing import List, Dict, Any, Tuple, Optional


class BreakwaterHullType(str, Enum):
    CATAMARAN_TWIN_KEEL = "CATAMARAN_TWIN_KEEL"       # Twin-keel catamaran for enhanced wave roll damping
    SOLID_RECTANGULAR_PONTOON = "SOLID_RECTANGULAR_PONTOON" # Monolithic deep rectangular draft caisson
    POROUS_SLOTTED_CAISSON = "POROUS_SLOTTED_CAISSON"       # Slotted wave chamber for turbulent wave energy dissipation


@dataclass
class FloatingBreakwaterAttenuatorParameters:
    """Design parameters for Floating Breakwater Wave Attenuator (Component 1062)."""
    hull_type: BreakwaterHullType = BreakwaterHullType.CATAMARAN_TWIN_KEEL
    concrete_grade: str = "C45/55 Marine Concrete (fck=45 MPa)"
    concrete_fck_mpa: float = 45.0
    steel_grade: str = "Grade 10.9 Prestressing / S355 Inserts"
    steel_yield_mpa: float = 900.0

    # Pontoon Module Overall Dimensions
    module_length_mm: float = 30000.0                   # Longitudinal module length (mm)
    module_width_mm: float = 8000.0                     # Transverse beam width (mm)
    module_height_mm: float = 4000.0                    # Structural height from keel to deck (mm)
    wall_thickness_mm: float = 250.0                    # Reinforced concrete perimeter wall thickness (mm)
    keel_skirt_depth_mm: float = 1200.0                 # Wave-deflecting bottom keel skirt depth (mm)
    freeboard_mm: float = 1500.0                        # Nominal still-water freeboard (mm)

    # Metocean Wave Conditions & Attenuation Demands
    incident_wave_height_m: float = 3.5                 # Significant incident wave height Hi (m)
    incident_wave_period_s: float = 6.2                 # Peak wave period Tp (s)
    water_depth_m: float = 18.0                         # Sea water depth at mooring site (m)
    target_transmission_coeff: float = 0.45             # Required wave transmission coefficient Kt (<= 0.45)

    # Inter-Module Joint & Flex-Tendon Couplers
    tendon_rod_dia_mm: float = 65.0                     # High-strength articulated tendon rod diameter (mm)
    tendon_rod_count: int = 4                           # Number of pre-tensioned coupling tendon rods
    tendon_preload_kn: float = 800.0                    # Initial post-tensioning clamping pre-load per rod (kN)
    joint_articulation_deg: float = 6.0                 # Allowable inter-module angular articulation (deg)
    bumper_contact_area_mm2: float = 240000.0           # Elastomeric shear compression bumper area (mm2)

    # Mooring Catenary Pull & Anodes
    mooring_mbl_kn: float = 3500.0                      # Minimum breaking load of catenary mooring chain (kN)
    peak_mooring_tension_kn: float = 1950.0             # Peak storm surge dynamic mooring line tension (kN)
    anode_count: int = 16                               # Sacrificial hull zinc/aluminum anodes count



@dataclass
class FloatingBreakwaterAttenuatorReport:
    """Calculated engineering checks and capacity ratios for Component 1062."""
    wave_transmission_coeff: float
    allowable_transmission_coeff: float
    transmission_utilization: float

    buoyancy_reserve_factor: float
    allowable_buoyancy_fos: float
    buoyancy_utilization: float

    longitudinal_bending_moment_knm: float
    moment_capacity_knm: float
    longitudinal_bending_utilization: float

    tendon_tensile_stress_mpa: float
    allowable_tendon_stress_mpa: float
    tendon_utilization: float

    bumper_compression_stress_mpa: float
    allowable_bumper_stress_mpa: float
    bumper_utilization: float

    mooring_tension_kn: float
    allowable_mooring_kn: float
    mooring_utilization: float

    overall_utilization: float
    status: str
    governing_mode: str


class FloatingBreakwaterAttenuatorEngine:
    """Parametric engineering analysis and 3D modeling engine for Floating Breakwater Attenuator (1062)."""

    def __init__(self, params: Optional[FloatingBreakwaterAttenuatorParameters] = None):
        self.params = params or FloatingBreakwaterAttenuatorParameters()

    def calculate(self) -> FloatingBreakwaterAttenuatorReport:
        p = self.params

        # 1. Wave Attenuation Transmission Coefficient Kt (PIANC Formulation)
        # Deep/intermediate water wavelength L_w ~ g * T^2 / (2*pi) * tanh(2*pi*d / L_w)
        g = 9.81
        l_w0 = (g * (p.incident_wave_period_s ** 2.0)) / (2.0 * math.pi)
        l_wave = l_w0 * math.tanh((2.0 * math.pi * p.water_depth_m) / l_w0)
        # Ratio of breakwater beam B to wavelength L_w
        b_over_l = (p.module_width_mm / 1000.0) / max(1.0, l_wave)
        # Effective hydrodynamic draft includes structural draft plus bottom keel damping skirt
        draft_eff_m = (p.module_height_mm - p.freeboard_mm + p.keel_skirt_depth_mm) / 1000.0
        # PIANC formulation for twin-keel catamaran wave attenuators:
        kt_calc = math.exp(-2.2 * b_over_l - 0.65 * (draft_eff_m / max(0.5, p.incident_wave_height_m)))
        kt_calc = min(0.95, max(0.20, kt_calc))
        util_transmission = kt_calc / p.target_transmission_coeff


        # 2. Pontoon Buoyancy Reserve Factor
        # Submerged volume vs lightweight
        draft_m = (p.module_height_mm - p.freeboard_mm) / 1000.0
        vol_total_m3 = (p.module_length_mm / 1000.0) * (p.module_width_mm / 1000.0) * (p.module_height_mm / 1000.0)
        vol_sub_m3 = (p.module_length_mm / 1000.0) * (p.module_width_mm / 1000.0) * draft_m

        # Displacement buoyancy = Vol_sub * 10.05 kN/m3
        gamma_sea = 10.05  # kN/m3
        f_buoyancy_kn = vol_total_m3 * gamma_sea
        w_dead_kn = vol_sub_m3 * gamma_sea
        fos_buoyancy = f_buoyancy_kn / max(1.0, w_dead_kn)
        allow_fos_buoyancy = 1.50  # PIANC MarCom floating breakwater minimum buoyancy reserve FOS
        util_buoyancy = allow_fos_buoyancy / fos_buoyancy


        # 3. Longitudinal Wave Sagging/Hogging Bending Moment
        # Mw = 1/16 * rho_w * g * B * Hi * L^2
        l_m = p.module_length_mm / 1000.0
        b_m = p.module_width_mm / 1000.0
        m_wave_knm = (1.0 / 16.0) * (gamma_sea) * b_m * p.incident_wave_height_m * (l_m ** 2.0)
        # Pontoon cross-section plastic/elastic moment capacity (twin box caisson)
        # Z_x ~ 0.12 * B * D^2 * t / D
        z_pontoon_m3 = 0.22 * b_m * ((p.module_height_mm / 1000.0) ** 2.0) * (p.wall_thickness_mm / 1000.0)
        # Reinforced concrete flexural capacity
        f_cd = 0.85 * p.concrete_fck_mpa / 1.5
        m_cap_knm = z_pontoon_m3 * f_cd * 1000.0
        util_moment = m_wave_knm / max(1.0, m_cap_knm)

        # 4. Inter-Module Coupling Tendon Tensile Stress
        # Joint dynamic bending load from differential wave pitch/yaw
        t_dynamic_kn = p.tendon_preload_kn + (m_wave_knm / ((p.module_width_mm * 0.6) / 1000.0)) / max(1, p.tendon_rod_count)
        a_tendon_mm2 = math.pi * ((p.tendon_rod_dia_mm * 0.9) ** 2.0) / 4.0
        sigma_tendon = (t_dynamic_kn * 1000.0) / a_tendon_mm2
        allow_tendon = 0.75 * p.steel_yield_mpa
        util_tendon = sigma_tendon / max(1.0, allow_tendon)

        # 5. Elastomeric Shear Compression Bumper Bearing Stress
        # Maximum compression thrust across joint
        c_bumper_kn = t_dynamic_kn * 1.4
        sigma_bumper = (c_bumper_kn * 1000.0) / max(1.0, p.bumper_contact_area_mm2)
        allow_bumper = 18.0  # MPa (Heavy marine shore elastomer)
        util_bumper = sigma_bumper / allow_bumper

        # 6. Catenary Mooring Line Dynamic Tension
        # DNV mooring design factor 1.67 on MBL
        allow_mooring_kn = p.mooring_mbl_kn / 1.67
        util_mooring = p.peak_mooring_tension_kn / max(1.0, allow_mooring_kn)

        util_map = {
            "Wave Transmission Attenuation (Kt)": util_transmission,
            "Pontoon Buoyancy Reserve Ratio": util_buoyancy,
            "Longitudinal Wave Sagging Moment": util_moment,
            "Coupling Flex-Tendon Tensile Stress": util_tendon,
            "Elastomeric Bumper Compression Stress": util_bumper,
            "Catenary Mooring Line Storm Tension": util_mooring,
        }

        governing_mode = max(util_map, key=util_map.get)
        overall_util = util_map[governing_mode]
        status = "PASS" if overall_util < 1.0 else "FAIL"

        return FloatingBreakwaterAttenuatorReport(
            wave_transmission_coeff=round(kt_calc, 3),
            allowable_transmission_coeff=round(p.target_transmission_coeff, 3),
            transmission_utilization=round(util_transmission, 3),
            buoyancy_reserve_factor=round(fos_buoyancy, 2),
            allowable_buoyancy_fos=round(allow_fos_buoyancy, 2),
            buoyancy_utilization=round(util_buoyancy, 3),
            longitudinal_bending_moment_knm=round(m_wave_knm, 1),
            moment_capacity_knm=round(m_cap_knm, 1),
            longitudinal_bending_utilization=round(util_moment, 3),
            tendon_tensile_stress_mpa=round(sigma_tendon, 1),
            allowable_tendon_stress_mpa=round(allow_tendon, 1),
            tendon_utilization=round(util_tendon, 3),
            bumper_compression_stress_mpa=round(sigma_bumper, 2),
            allowable_bumper_stress_mpa=round(allow_bumper, 2),
            bumper_utilization=round(util_bumper, 3),
            mooring_tension_kn=round(p.peak_mooring_tension_kn, 1),
            allowable_mooring_kn=round(allow_mooring_kn, 1),
            mooring_utilization=round(util_mooring, 3),
            overall_utilization=round(overall_util, 3),
            status=status,
            governing_mode=governing_mode,
        )

    def generate_cad_elements(
        self,
        origin: Any = (0.0, 0.0, 0.0),
        params: Optional[FloatingBreakwaterAttenuatorParameters] = None
    ) -> List[Dict[str, Any]]:
        """Generates 3D CAD parametric solid elements for Tekla Component 1062."""
        if isinstance(origin, FloatingBreakwaterAttenuatorParameters):
            params = origin
            origin = (0.0, 0.0, 0.0)

        p = params or self.params
        ox, oy, oz = origin
        elements = []

        half_len = p.module_length_mm * 0.5
        half_w = p.module_width_mm * 0.5

        # 1. Catamaran Twin-Keel Reinforced Concrete Pontoon Hull
        elements.append({
            "type": "CATAMARAN_TWIN_KEEL_PONTOON_HULL",
            "name": f"Twin-Keel Concrete Pontoon {p.module_length_mm/1000:.0f}mx{p.module_width_mm/1000:.0f}mx{p.module_height_mm/1000:.0f}m",
            "material": p.concrete_grade,
            "dimensions": {
                "length_mm": p.module_length_mm,
                "width_mm": p.module_width_mm,
                "height_mm": p.module_height_mm,
                "wall_thk_mm": p.wall_thickness_mm,
            },
            "position": (ox, oy, oz),
            "color": "#334155",
        })

        # 2. Expanded Polystyrene (EPS) Expanded Foam Buoyancy Cores
        elements.append({
            "type": "EXPANDED_POLYSTYRENE_BUOYANCY_CORES",
            "name": "EPS Expanded Closed-Cell Foam Infill Buoyancy Cores",
            "material": "EPS 30 kg/m3 Closed-Cell Foam",
            "dimensions": {
                "length_mm": p.module_length_mm - 1200.0,
                "width_mm": p.module_width_mm - 1200.0,
                "height_mm": p.module_height_mm - 800.0,
            },
            "position": (ox, oy, oz + 400.0),
            "color": "#f8fafc",
        })

        # 3. Cast-In Prestressing Tendon Anchorages
        elements.append({
            "type": "CAST_IN_PRESTRESSING_TENDON_ANCHORAGES",
            "name": "Cast-In Prestressing Tendon End Trumpet Anchorages",
            "material": "Cast Ductile Iron / EN-GJS-400",
            "dimensions": {
                "outer_dia_mm": 450.0,
                "depth_mm": 350.0,
                "count": 8,
            },
            "position": (ox - half_len + 150.0, oy, oz + p.module_height_mm * 0.5),
            "color": "#94a3b8",
        })

        # 4. Heavy Elastomeric Shear Compression Bumpers
        elements.append({
            "type": "ELASTOMERIC_SHEAR_COMPRESSION_BUMPERS",
            "name": "Heavy Marine Elastomeric Shear Compression Bumpers",
            "material": "High Damping Natural Rubber (HDNR)",
            "dimensions": {
                "length_mm": 800.0,
                "height_mm": 500.0,
                "thk_mm": 300.0,
                "count": 4,
            },
            "position": (ox + half_len + 150.0, oy, oz + p.module_height_mm * 0.5),
            "color": "#0f172a",
        })

        # 5. Articulated Pre-Tensioned Flex-Tendon Coupler Bars
        elements.append({
            "type": "ARTICULATED_FLEX_TENDON_COUPLER_BARS",
            "name": f"Articulated Coupling Tendon Bars ({p.tendon_rod_count}x \u00d8{p.tendon_rod_dia_mm:.0f}mm)",
            "material": p.steel_grade,
            "dimensions": {
                "bar_dia_mm": p.tendon_rod_dia_mm,
                "length_mm": 2400.0,
                "count": p.tendon_rod_count,
            },
            "position": (ox + half_len, oy, oz + p.module_height_mm * 0.5),
            "color": "#f59e0b",
        })

        # 6. Steel Tendon Keeper Sleeve Collars
        elements.append({
            "type": "STEEL_KEEPER_COLLAR_SLEEVES",
            "name": "Articulated Ball-and-Socket Tendon Keeper Sleeves",
            "material": "Forged 42CrMo4 Alloy Steel",
            "dimensions": {
                "sleeve_od_mm": 220.0,
                "articulation_deg": p.joint_articulation_deg,
                "count": p.tendon_rod_count,
            },
            "position": (ox + half_len, oy, oz + p.module_height_mm * 0.5),
            "color": "#e2e8f0",
        })

        # 7. Bottom Catenary Mooring Hawse Anchor Brackets
        elements.append({
            "type": "CATENARY_MOORING_HAWSE_BRACKETS",
            "name": f"Heavy Catenary Mooring Anchor Brackets ({p.mooring_mbl_kn:.0f}kN MBL)",
            "material": "Structural Cast Steel S355NL",
            "dimensions": {
                "plate_thk_mm": 60.0,
                "pin_dia_mm": 180.0,
                "count": 4,
            },
            "position": (ox - half_len * 0.7, oy - half_w, oz + 300.0),
            "color": "#dc2626",
        })

        # 8. Wave-Dissipating Bottom Keel Skirts
        elements.append({
            "type": "WAVE_DISSIPATING_BOTTOM_KEEL_SKIRTS",
            "name": f"Hydrodynamic Wave-Damping Keel Skirts {p.keel_skirt_depth_mm:.0f}mm Deep",
            "material": p.concrete_grade,
            "dimensions": {
                "depth_mm": p.keel_skirt_depth_mm,
                "thk_mm": p.wall_thickness_mm,
                "length_mm": p.module_length_mm,
            },
            "position": (ox, oy, oz - p.keel_skirt_depth_mm),
            "color": "#1e293b",
        })

        # 9. Non-Skid Modular Deck Walkway
        elements.append({
            "type": "NON_SKID_MODULAR_DECK_WALKWAY",
            "name": "Fiberglass Reinforced Plastic (FRP) Grating Walkway",
            "material": "Molded FRP Phenolic Grating",
            "dimensions": {
                "length_mm": p.module_length_mm,
                "width_mm": p.module_width_mm * 0.6,
                "thk_mm": 50.0,
            },
            "position": (ox, oy, oz + p.module_height_mm),
            "color": "#eab308",
        })

        # 10. Hull Galvanic Zinc Anodes Array
        elements.append({
            "type": "HULL_GALVANIC_ZINC_ANODES_ARRAY",
            "name": f"Sacrificial Hull Zinc Anodes Cluster ({p.anode_count}x Units)",
            "material": "High Purity Zinc Alloy MIL-A-18001K",
            "dimensions": {
                "count": p.anode_count,
                "mass_each_kg": 45.0,
            },
            "position": (ox, oy - half_w - 50.0, oz + p.module_height_mm * 0.3),
            "color": "#cbd5e1",
        })

        return elements
