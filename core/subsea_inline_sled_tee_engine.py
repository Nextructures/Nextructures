"""
core/subsea_inline_sled_tee_engine.py

Subsea Pipeline Inline Sled (ILS) & Branch Tee Module Engine.
Compliant with DNV-ST-F101 (Submarine Pipeline Systems), ISO 13628-15 (Subsea Structures and Manifolds),
API RP 1111, and ASME B31.8.
Tekla Component 1030.
"""

from dataclasses import dataclass, field
from enum import Enum
import math
from typing import Dict, Any, List, Tuple


class TeeBarredType(Enum):
    WELDED_EXTRUDED_BARRED = "Forged Extruded Barred Tee (DNV-ST-F101)"
    SLOTTED_INTERNAL_SLEEVE = "Internal Slotted Guide Sleeve Barred Tee"
    SPLIT_SADDLE_FABRICATED = "Fabricated Heavy Reinforcement Barred Tee"


@dataclass
class SubseaInlineSledTeeParameters:
    main_pipe_od_mm: float = 610.0             # 24" NB subsea carrier pipeline OD
    main_pipe_wall_thk_mm: float = 31.8        # Heavy wall thickness
    branch_tee_od_mm: float = 323.9            # 12" NB lateral tie-in branch OD
    branch_wall_thk_mm: float = 21.4           # Branch wall thickness
    sled_length_mm: float = 5800.0             # Overall mudmat sled length
    sled_width_mm: float = 3400.0              # Overall mudmat sled width
    design_pressure_mpa: float = 27.5          # 27.5 MPa (275 bar) design pressure
    pipeline_expansion_stroke_mm: float = 250.0# Axial slide thermal expansion travel
    mudmat_bearing_capacity_kpa: float = 65.0  # Allowable soil bearing capacity
    soil_friction_coeff: float = 0.35          # Clay/sand interface friction
    pipeline_thermal_thrust_kn: float = 320.0  # Longitudinal expansion thrust
    valve_rating_class: str = "ANSI 1500# RTJ" # Isolation valve flange rating
    tee_type: TeeBarredType = TeeBarredType.WELDED_EXTRUDED_BARRED
    anode_mass_kg: float = 45.0                # Sacrificial zinc anode
    steel_grade: str = "DNV S450 / Super Duplex"


@dataclass
class SubseaInlineSledTeeReport:
    main_pipe_hoop_stress_mpa: float
    allowable_main_stress_mpa: float
    main_pipe_stress_utilization: float
    branch_tee_hoop_stress_mpa: float
    allowable_branch_stress_mpa: float
    branch_tee_stress_utilization: float
    sled_bearing_pressure_kpa: float
    allowable_bearing_kpa: float
    bearing_utilization: float
    thermal_sliding_resistance_kn: float
    sliding_utilization: float
    overall_utilization: float
    status: str
    governing_mode: str


class SubseaInlineSledTeeEngine:
    """
    Parametric engineering analysis and 3D solid element generator for
    Subsea Pipeline Inline Sled (ILS) & Branch Tee Module (Tekla 1030).
    """

    def __init__(self, params: SubseaInlineSledTeeParameters = None):
        self.params = params or SubseaInlineSledTeeParameters()

    def calculate(self) -> SubseaInlineSledTeeReport:
        p = self.params

        # Material properties (DNV S450 / Super Duplex)
        fy = 450.0  # MPa
        gamma_m = 1.15
        f_yd = fy / gamma_m  # 391.3 MPa

        # 1. Main Pipeline Hoop Stress (DNV-ST-F101 / ASME B31.8)
        rm_main = (p.main_pipe_od_mm - p.main_pipe_wall_thk_mm) / 2.0
        sigma_hoop_main = (p.design_pressure_mpa * rm_main) / max(1.0, p.main_pipe_wall_thk_mm)
        main_util = sigma_hoop_main / f_yd

        # 2. Branch Barred Tee Hoop Stress with Stress Concentration
        rm_branch = (p.branch_tee_od_mm - p.branch_wall_thk_mm) / 2.0
        scf = 1.20 if p.tee_type == TeeBarredType.WELDED_EXTRUDED_BARRED else 1.35
        sigma_hoop_branch = ((p.design_pressure_mpa * rm_branch) / max(1.0, p.branch_wall_thk_mm)) * scf
        branch_util = sigma_hoop_branch / f_yd

        # 3. Mudmat Sled Soil Bearing Pressure
        area_m2 = (p.sled_length_mm / 1000.0) * (p.sled_width_mm / 1000.0)
        # Sled submerged weight ~ 220 kN
        w_sub_kn = 220.0
        q_bearing_kpa = w_sub_kn / max(0.1, area_m2)
        bearing_util = q_bearing_kpa / max(1.0, p.mudmat_bearing_capacity_kpa)

        # 4. Pipeline Thermal Expansion Sliding Capacity
        # Base sliding friction + skirt soil resistance
        r_slide_kn = (w_sub_kn * p.soil_friction_coeff) + 450.0
        sliding_util = p.pipeline_thermal_thrust_kn / max(1.0, r_slide_kn)

        modes = [
            ("Main Carrier Pipe Internal Pressure", main_util),
            ("Branch Barred Tee Reinforced Stress", branch_util),
            ("Mudmat Soil Bearing Contact", bearing_util),
            ("Thermal Expansion Sliding Resistance", sliding_util),
        ]
        modes.sort(key=lambda x: x[1], reverse=True)
        gov_mode, gov_util = modes[0]
        status = "PASS" if gov_util <= 1.0 else "FAIL"

        return SubseaInlineSledTeeReport(
            main_pipe_hoop_stress_mpa=round(sigma_hoop_main, 1),
            allowable_main_stress_mpa=round(f_yd, 1),
            main_pipe_stress_utilization=round(main_util, 3),
            branch_tee_hoop_stress_mpa=round(sigma_hoop_branch, 1),
            allowable_branch_stress_mpa=round(f_yd, 1),
            branch_tee_stress_utilization=round(branch_util, 3),
            sled_bearing_pressure_kpa=round(q_bearing_kpa, 1),
            allowable_bearing_kpa=round(p.mudmat_bearing_capacity_kpa, 1),
            bearing_utilization=round(bearing_util, 3),
            thermal_sliding_resistance_kn=round(r_slide_kn, 1),
            sliding_utilization=round(sliding_util, 3),
            overall_utilization=round(gov_util, 3),
            status=status,
            governing_mode=gov_mode
        )

    def generate_3d_solids(self) -> List[Dict[str, Any]]:
        p = self.params
        solids = []

        sl_len = p.sled_length_mm
        sl_w = p.sled_width_mm
        pipe_r = p.main_pipe_od_mm / 2.0
        branch_r = p.branch_tee_od_mm / 2.0
        h_rail = 280.0
        z_pipe = h_rail + pipe_r + 50.0

        # 1. Main Subsea Carrier Pipeline Section
        solids.append({
            "name": "carrier_pipeline_section",
            "type": "cylinder",
            "radius": pipe_r,
            "height": sl_len,
            "position": [0.0, 0.0, z_pipe],
            "rotation": [90.0, 0.0, 0.0],
            "material": p.steel_grade,
            "color": "#1e293b",
            "description": f"Main flowline carrier pipe \u00d8{p.main_pipe_od_mm:.0f}x{p.main_pipe_wall_thk_mm:.1f} mm"
        })

        # 2. Forged Barred Tee Junction Body
        solids.append({
            "name": "forged_barred_tee_body",
            "type": "cylinder",
            "radius": pipe_r + 25.0,
            "height": p.branch_tee_od_mm * 2.2,
            "position": [0.0, 0.0, z_pipe],
            "rotation": [90.0, 0.0, 0.0],
            "material": "Forged F65 / UNS S32750",
            "color": "#334155",
            "description": f"Heavy forged barred tee fitting ({p.tee_type.value})"
        })

        # 3. Lateral Branch Neck Pipe
        solids.append({
            "name": "lateral_branch_neck_pipe",
            "type": "cylinder",
            "radius": branch_r,
            "height": 450.0,
            "position": [0.0, 0.0, z_pipe + pipe_r + 225.0],
            "rotation": [0.0, 0.0, 0.0],
            "material": p.steel_grade,
            "color": "#475569",
            "description": f"12\" NB lateral tie-in branch riser neck (\u00d8{p.branch_tee_od_mm:.1f} mm)"
        })

        # 4. Branch Piggable DBB Ball Valve Block
        valve_h = 320.0
        valve_z = z_pipe + pipe_r + 450.0 + valve_h / 2.0
        solids.append({
            "name": "branch_isolation_valve_block",
            "type": "box",
            "dimensions": [460.0, 460.0, valve_h],
            "position": [0.0, 0.0, valve_z],
            "material": "Forged Super Duplex UNS S32750",
            "color": "#0284c7",  # Deep subsea marine blue
            "description": f"Piggable branch isolation ball valve ({p.valve_rating_class})"
        })

        # 5. ANSI 1500# RTJ Tie-In Connection Flange
        flg_h = 95.0
        flg_z = valve_z + valve_h / 2.0 + flg_h / 2.0
        solids.append({
            "name": "branch_tie_in_flange",
            "type": "cylinder",
            "radius": branch_r + 90.0,
            "height": flg_h,
            "position": [0.0, 0.0, flg_z],
            "rotation": [0.0, 0.0, 0.0],
            "material": p.steel_grade,
            "color": "#64748b",
            "description": f"{p.valve_rating_class} RTJ hub flange with 8 high-tensile studs"
        })

        # 6. Vertical Collet Connector Hub Porch Collar
        solids.append({
            "name": "collet_tie_in_hub_collar",
            "type": "cylinder",
            "radius": branch_r + 130.0,
            "height": 140.0,
            "position": [0.0, 0.0, flg_z + flg_h / 2.0 + 70.0],
            "rotation": [0.0, 0.0, 0.0],
            "material": "AISI 4130 / Inconel 625 Clad",
            "color": "#94a3b8",
            "description": "Vertical collet tie-in connector landing porch guide hub"
        })

        # 7. Sled Mudmat Structural Foundation Baseplate
        solids.append({
            "name": "sled_mudmat_baseplate",
            "type": "box",
            "dimensions": [sl_w, sl_len, 25.0],
            "position": [0.0, 0.0, 12.5],
            "material": "S355ML Marine Steel",
            "color": "#1e293b",
            "description": f"Subsea foundation mudmat baseplate ({sl_w:.0f}x{sl_len:.0f}x25 mm)"
        })

        # 8-9. Perimeter Penetration Blade Skirts (Left and Right)
        skirt_d = 450.0
        solids.append({
            "name": "left_penetration_blade_skirt",
            "type": "box",
            "dimensions": [16.0, sl_len, skirt_d],
            "position": [-sl_w / 2.0 + 8.0, 0.0, -skirt_d / 2.0],
            "material": "S355ML Blade Plate",
            "color": "#0369a1",
            "description": "Left geotechnical penetration skirt resisting lateral sled sliding"
        })
        solids.append({
            "name": "right_penetration_blade_skirt",
            "type": "box",
            "dimensions": [16.0, sl_len, skirt_d],
            "position": [sl_w / 2.0 - 8.0, 0.0, -skirt_d / 2.0],
            "material": "S355ML Blade Plate",
            "color": "#0369a1",
            "description": "Right geotechnical penetration skirt resisting lateral sled sliding"
        })

        # 10-11. Longitudinal Skid Thermal Expansion Slide Rails (Left and Right)
        rail_w = 220.0
        solids.append({
            "name": "left_expansion_slide_rail",
            "type": "box",
            "dimensions": [rail_w, sl_len * 0.85, h_rail],
            "position": [-pipe_r - rail_w / 2.0 - 60.0, 0.0, 25.0 + h_rail / 2.0],
            "material": "S355ML Heavy Box Girder",
            "color": "#475569",
            "description": f"Left axial thermal expansion guide rail (Stroke {p.pipeline_expansion_stroke_mm:.0f} mm)"
        })
        solids.append({
            "name": "right_expansion_slide_rail",
            "type": "box",
            "dimensions": [rail_w, sl_len * 0.85, h_rail],
            "position": [pipe_r + rail_w / 2.0 + 60.0, 0.0, 25.0 + h_rail / 2.0],
            "material": "S355ML Heavy Box Girder",
            "color": "#475569",
            "description": f"Right axial thermal expansion guide rail (Stroke {p.pipeline_expansion_stroke_mm:.0f} mm)"
        })

        # 12. Protective Tubular Roll-Cage Frame Bumper Arch
        solids.append({
            "name": "protective_tubular_roll_cage",
            "type": "box",
            "dimensions": [sl_w * 0.75, 120.0, z_pipe + 650.0],
            "position": [0.0, 0.0, (z_pipe + 650.0) / 2.0],
            "material": "CHS 219.1x12.5 Roll-Cage Arch",
            "color": "#f59e0b",  # Amber safety bumper arch
            "description": "Overhead tubular roll-cage protecting valve from trawl snag and dropped objects"
        })

        # 13. Heavy Lifting Padeye / Trunnion Lug
        solids.append({
            "name": "lifting_trunnion_lug",
            "type": "box",
            "dimensions": [60.0, 300.0, 280.0],
            "position": [sl_w / 2.0 - 150.0, sl_len / 4.0, z_pipe],
            "material": "S355ML Forged Padeye",
            "color": "#cbd5e1",
            "description": "Four-point offshore rigging installation lifting trunnion lug"
        })

        # 14. Sacrificial Zinc Anode Grounding Bracelet
        solids.append({
            "name": "sacrificial_zinc_anode_bracelet",
            "type": "cylinder",
            "radius": pipe_r + 65.0,
            "height": 380.0,
            "position": [0.0, sl_len * 0.35, z_pipe],
            "rotation": [90.0, 0.0, 0.0],
            "material": "High-Purity Zinc MIL-A-18001K",
            "color": "#94a3b8",
            "description": f"Sacrificial zinc bracelet anode ({p.anode_mass_kg:.0f} kg) for 30-year subsea CP"
        })

        return solids

    def generate_cad_elements(self) -> List[Dict[str, Any]]:
        return self.generate_3d_solids()
