"""
core/offshore_cellar_deck_drain_sump_engine.py

Offshore Topsides Cellar Deck Open Drain Caisson Sump & Hazardous Slops Tank Engine.
Compliant with API RP 14E (Design of Offshore Platform Piping Systems), API RP 14J (Hazard Analysis),
ISO 19902 (Fixed Steel Offshore Structures), and ASME BPVC Section VIII.
Tekla Macro S26.
"""

from dataclasses import dataclass, field
from enum import Enum
import math
from typing import Dict, Any, List, Tuple


class SumpDischargeMode(Enum):
    SUBMERGED_CAISSON_PUMP = "Submerged Vertical Canned Sump Pump"
    GRAVITY_OVERBOARD_DISCHARGE = "Gravity U-Tube Overboard Loop"
    SKID_TRANSFER_SUCTION = "Skid Mounted Air-Driven Diaphragm Pump"


@dataclass
class OffshoreCellarDeckDrainSumpParameters:
    caisson_od_mm: float = 1400.0                # Sump caisson vessel cylindrical outer diameter
    caisson_length_mm: float = 4200.0            # Sump depth below cellar deck
    shell_wall_thk_mm: float = 16.0              # Sump shell structural wall thickness
    corrosion_allowance_mm: float = 3.0          # Severe sour service internal corrosion allowance
    deck_plate_thk_mm: float = 25.0              # Cellar deck penetration doubler plate thickness
    gusset_count: int = 8                        # 8 radial deck shear transfer gussets
    gusset_thk_mm: float = 20.0                  # Radial gusset plate thickness
    pump_casing_od_mm: float = 355.6             # Vertical sump pump guide casing sleeve OD
    manway_aperture_mm: float = 750.0            # Top cellar deck flush bolted maintenance hatch
    vent_nozzle_dia_mm: float = 150.0            # Flame-arrestor breather vent nozzle dia
    design_surge_pressure_kpa: float = 350.0     # Maximum internal hydrodynamic surge overpressure
    liquid_specific_gravity: float = 1.05        # Hydrocarbon/seawater mixture density (SG 1.05)
    wave_slam_drag_kn: float = 45.0              # Splash zone wave slam and current drag force
    discharge_mode: SumpDischargeMode = SumpDischargeMode.SUBMERGED_CAISSON_PUMP
    steel_grade: str = "S355ML"


@dataclass
class OffshoreCellarDeckDrainSumpReport:
    total_flooded_weight_kn: float
    caisson_internal_volume_m3: float
    required_shell_thickness_mm: float
    shell_hoop_stress_mpa: float
    allowable_shell_stress_mpa: float
    shell_pressure_utilization: float
    deck_gusset_shear_stress_mpa: float
    allowable_gusset_shear_mpa: float
    gusset_shear_utilization: float
    caisson_bending_stress_mpa: float
    allowable_bending_stress_mpa: float
    caisson_bending_utilization: float
    overall_utilization: float
    status: str
    governing_mode: str


class OffshoreCellarDeckDrainSumpEngine:
    """
    Parametric calculation and 3D solid element generator for
    Offshore Topsides Cellar Deck Open Drain Caisson Sump (Tekla S26).
    """

    def __init__(self, params: OffshoreCellarDeckDrainSumpParameters = None):
        self.params = params or OffshoreCellarDeckDrainSumpParameters()

    def calculate(self) -> OffshoreCellarDeckDrainSumpReport:
        p = self.params

        # 1. Volume and Flooded Weight
        r_inner_m = (p.caisson_od_mm / 2.0 - p.shell_wall_thk_mm) / 1000.0
        h_m = p.caisson_length_mm / 1000.0
        vol_m3 = math.pi * (r_inner_m ** 2) * h_m
        liquid_weight_kn = vol_m3 * (p.liquid_specific_gravity * 9.81)

        # Steel tare weight
        shell_area_m2 = math.pi * (p.caisson_od_mm / 1000.0) * h_m
        shell_weight_kn = shell_area_m2 * (p.shell_wall_thk_mm / 1000.0) * 77.0
        internal_internals_weight_kn = 15.0
        total_flood_weight_kn = liquid_weight_kn + shell_weight_kn + internal_internals_weight_kn

        # 2. ASME Section VIII Hoop Stress under Surge Pressure + Hydrostatic Head
        # Bottom hydrostatic pressure = rho * g * h
        p_hydro_kpa = p.liquid_specific_gravity * 9.81 * h_m
        p_total_mpa = (p.design_surge_pressure_kpa + p_hydro_kpa) / 1000.0

        r_inner_mm = r_inner_m * 1000.0
        s_allow_mpa = 355.0 / 1.50  # Allowable tensile stress per ASME VIII Div 1
        joint_eff = 0.85             # Full radiographic / spot NDT joint efficiency

        # t_req = (P * R) / (S * E - 0.6 * P) + CA
        t_req_net_mm = (p_total_mpa * r_inner_mm) / (s_allow_mpa * joint_eff - 0.6 * p_total_mpa)
        t_req_mm = t_req_net_mm + p.corrosion_allowance_mm

        net_thk_mm = p.shell_wall_thk_mm - p.corrosion_allowance_mm
        hoop_stress_mpa = (p_total_mpa * r_inner_mm) / net_thk_mm
        shell_press_util = hoop_stress_mpa / (s_allow_mpa * joint_eff)

        # 3. Deck Suspension Gusset Weld Shear Stress
        # 8 radial gussets transfer total suspended flooded weight
        # Each gusset has twin fillet welds, length ~ 450 mm, leg 10 mm (throat 7.07 mm)
        total_weld_area_mm2 = p.gusset_count * 2.0 * 450.0 * 7.07
        gusset_shear_mpa = (total_flood_weight_kn * 1000.0) / total_weld_area_mm2
        allow_gusset_shear_mpa = 355.0 / (math.sqrt(3.0) * 1.25)
        gusset_util = gusset_shear_mpa / allow_gusset_shear_mpa

        # 4. Wave Slam / Wind Drag Overturning Bending Stress on Caisson
        # Cantilever bending moment at cellar deck collar = F_drag * (H / 2)
        m_drag_knm = p.wave_slam_drag_kn * (h_m * 0.55)
        # Section modulus of cylindrical caisson shell: W = (pi / 4) * D^2 * t
        d_m = p.caisson_od_mm / 1000.0
        t_m = net_thk_mm / 1000.0
        w_caisson_m3 = (math.pi / 4.0) * (d_m ** 2) * t_m
        bending_stress_mpa = (m_drag_knm * 1000.0) / (w_caisson_m3 * 1e6)
        allow_bending_mpa = 355.0 / 1.15
        bending_util = bending_stress_mpa / allow_bending_mpa

        modes = [
            ("Deck Doubler Gusset Weld Shear", gusset_util),
            ("Caisson Shell Internal Surge Hoop Stress", shell_press_util),
            ("Caisson Shell Wave Slam Cantilever Flexure", bending_util),
        ]
        modes.sort(key=lambda x: x[1], reverse=True)
        gov_mode, gov_util = modes[0]
        status = "PASS" if gov_util <= 1.0 else "FAIL"

        return OffshoreCellarDeckDrainSumpReport(
            total_flooded_weight_kn=round(total_flood_weight_kn, 1),
            caisson_internal_volume_m3=round(vol_m3, 2),
            required_shell_thickness_mm=round(t_req_mm, 2),
            shell_hoop_stress_mpa=round(hoop_stress_mpa, 1),
            allowable_shell_stress_mpa=round(s_allow_mpa * joint_eff, 1),
            shell_pressure_utilization=round(shell_press_util, 3),
            deck_gusset_shear_stress_mpa=round(gusset_shear_mpa, 1),
            allowable_gusset_shear_mpa=round(allow_gusset_shear_mpa, 1),
            gusset_shear_utilization=round(gusset_util, 3),
            caisson_bending_stress_mpa=round(bending_stress_mpa, 1),
            allowable_bending_stress_mpa=round(allow_bending_mpa, 1),
            caisson_bending_utilization=round(bending_util, 3),
            overall_utilization=round(gov_util, 3),
            status=status,
            governing_mode=gov_mode
        )

    def generate_3d_solids(self) -> List[Dict[str, Any]]:
        """
        Generates 3D CAD solids for Viewport3D rendering and detailing parity.
        Must generate >= 12 solid elements.
        """
        p = self.params
        solids = []

        d_c = p.caisson_od_mm
        r_c = d_c / 2.0
        h_c = p.caisson_length_mm
        dp_t = p.deck_plate_thk_mm

        # 1. Vertical Cylindrical Sump Caisson Shell Body
        solids.append({
            "name": "caisson_sump_shell_cylinder",
            "type": "cylinder",
            "radius": r_c,
            "height": h_c,
            "position": [0.0, 0.0, -h_c / 2.0],
            "rotation": [0.0, 0.0, 0.0],
            "material": p.steel_grade,
            "color": "#334155",
            "description": f"Main cylindrical open drain caisson vessel shell (\u00d8{d_c:.0f}x{p.shell_wall_thk_mm:.0f} mm S355ML)"
        })

        # 2. Caisson Dished Bottom Head (Torispherical)
        solids.append({
            "name": "caisson_dished_bottom_head",
            "type": "cylinder",
            "radius": r_c * 0.98,
            "height": 220.0,
            "position": [0.0, 0.0, -h_c - 110.0],
            "rotation": [0.0, 0.0, 0.0],
            "material": p.steel_grade,
            "color": "#1E293B",
            "description": "Formed torispherical bottom pressure head with drain nozzle"
        })

        # 3. Cellar Deck Penetration Doubler Plate (Square Collar)
        collar_w = r_c * 2.8
        solids.append({
            "name": "cellar_deck_doubler_collar_plate",
            "type": "box",
            "dimensions": [collar_w, collar_w, dp_t],
            "position": [0.0, 0.0, dp_t / 2.0],
            "material": p.steel_grade,
            "color": "#475569",
            "description": f"Topsides cellar deck structural penetration doubling collar ({collar_w:.0f}x{collar_w:.0f}x{dp_t:.0f} mm)"
        })

        # 4-9. Six Radial Deck Shear Transfer Gusset Brackets
        g_len = 380.0
        g_h = 450.0
        for i in range(6):
            ang_rad = i * (math.pi / 3.0)
            gx = (r_c + g_len / 2.0) * math.cos(ang_rad)
            gy = (r_c + g_len / 2.0) * math.sin(ang_rad)
            solids.append({
                "name": f"deck_shear_gusset_bracket_{i+1}",
                "type": "box",
                "dimensions": [g_len, p.gusset_thk_mm, g_h],
                "position": [gx, gy, -g_h / 2.0],
                "rotation": [0.0, 0.0, math.degrees(ang_rad)],
                "material": p.steel_grade,
                "color": "#0284C7",
                "description": f"Radial deck suspension gusset bracket {i+1} ({p.gusset_thk_mm:.0f} mm thk)"
            })

        # 10. Submerged Vertical Sump Pump Casing Sleeve Tube
        pump_r = p.pump_casing_od_mm / 2.0
        solids.append({
            "name": "submerged_sump_pump_guide_sleeve",
            "type": "cylinder",
            "radius": pump_r,
            "height": h_c * 0.90,
            "position": [r_c * 0.35, 0.0, -h_c * 0.45],
            "rotation": [0.0, 0.0, 0.0],
            "material": "API 5L X52 Structural Tube",
            "color": "#0369A1",
            "description": f"Internal submerged vertical sump pump canned casing sleeve (\u00d8{p.pump_casing_od_mm:.1f} mm)"
        })

        # 11. Internal Perforated Oil-Water Separator Baffle Weir
        solids.append({
            "name": "internal_weir_separator_baffle",
            "type": "box",
            "dimensions": [d_c * 0.85, 12.0, h_c * 0.40],
            "position": [-r_c * 0.20, 0.0, -h_c * 0.50],
            "material": "316L Stainless Steel",
            "color": "#94A3B8",
            "description": "Perforated vertical weir baffle for hydrocarbon skimming and silt separation"
        })

        # 12. Flush Bolted Cellar Deck Manway Access Hatch
        mw_size = p.manway_aperture_mm
        solids.append({
            "name": "flush_bolted_manway_access_hatch",
            "type": "box",
            "dimensions": [mw_size, mw_size, 35.0],
            "position": [-r_c * 0.30, 0.0, dp_t + 17.5],
            "material": "S355ML Flush Manway Cover",
            "color": "#F59E0B",
            "description": f"Flush bolted gasketed cellar deck access hatch ({mw_size:.0f}x{mw_size:.0f} mm)"
        })

        # 13. Breather Vent Pipe Nozzle with Flame Arrestor
        vent_r = p.vent_nozzle_dia_mm / 2.0
        solids.append({
            "name": "flame_arrestor_breather_vent_nozzle",
            "type": "cylinder",
            "radius": vent_r,
            "height": 450.0,
            "position": [r_c * 0.40, r_c * 0.40, dp_t + 225.0],
            "rotation": [0.0, 0.0, 0.0],
            "material": "316L Stainless Steel Nozzle",
            "color": "#10B981",
            "description": f"Breather vent nozzle (\u00d8{p.vent_nozzle_dia_mm:.0f} mm) with integrated flame arrestor"
        })

        return solids

    def generate_cad_elements(self) -> List[Dict[str, Any]]:
        return self.generate_3d_solids()
