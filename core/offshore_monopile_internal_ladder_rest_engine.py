"""
core/offshore_monopile_internal_ladder_rest_engine.py

Offshore Monopile Internal Suspended Ladder Track & Rest Flap Engine.
Compliant with EN ISO 14122-4 (Fixed Ladders), DNV-ST-0126 (Support Structures for Offshore Wind Turbines),
and BS EN 353-1 (Guided Type Fall Arresters Including a Rigid Anchor Line).
Tekla Macro S24.
"""

from dataclasses import dataclass, field
from enum import Enum
import math
from typing import Dict, Any, List, Tuple


class FallArrestSystemType(Enum):
    RIGID_T_RAIL = "Rigid Center T-Rail Guide (EN 353-1)"
    STAINLESS_CABLE = "Tensioned Stainless Wire Rope Cable (EN 353-1)"
    DUAL_NOTCHED_STRINGER = "Dual Integrated Notched Stringer Track"


@dataclass
class OffshoreMonopileInternalLadderRestParameters:
    monopile_inner_dia_mm: float = 7500.0             # Monopile internal diameter
    ladder_length_mm: float = 6000.0                  # 6.0m vertical section pitch between rest platforms
    ladder_width_mm: float = 500.0                    # Clear distance between stringers (500 mm standard)
    rung_spacing_mm: float = 280.0                    # Rung pitch (280 mm per EN ISO 14122-4)
    rest_platform_pitch_mm: float = 6000.0            # Vertical height between fold-down rest flaps
    standoff_bracket_spacing_mm: float = 1500.0       # Standoff wall bracket vertical pitch
    rest_flap_width_mm: float = 600.0                 # Folding rest flap width
    rest_flap_depth_mm: float = 500.0                 # Folding rest flap depth
    fall_arrest_type: FallArrestSystemType = FallArrestSystemType.RIGID_T_RAIL
    fall_arrest_dynamic_load_kn: float = 6.0          # EN 353-1 dynamic peak arrest force (6.0 kN)
    design_climber_mass_kg: float = 150.0             # Climber body + tool bag (150 kg)
    climber_count: int = 2                            # Maximum 2 climbers per ladder section
    stringer_profile: str = "U 80x45x6"               # Hot-rolled channel stringer
    rung_dia_mm: float = 28.0                         # Solid non-slip round rung
    steel_grade: str = "S355ML"


@dataclass
class OffshoreMonopileInternalLadderRestReport:
    climber_static_load_kn: float
    stringer_bending_stress_mpa: float
    allowable_stringer_stress_mpa: float
    stringer_stress_utilization: float
    fall_arrest_stress_mpa: float
    allowable_fall_arrest_stress_mpa: float
    fall_arrest_utilization: float
    rung_bending_stress_mpa: float
    allowable_rung_stress_mpa: float
    rung_bending_utilization: float
    standoff_weld_shear_stress_mpa: float
    allowable_weld_shear_mpa: float
    standoff_weld_utilization: float
    rest_flap_bearing_stress_mpa: float
    allowable_flap_stress_mpa: float
    rest_flap_utilization: float
    overall_utilization: float
    status: str
    governing_mode: str


class OffshoreMonopileInternalLadderRestEngine:
    """
    Parametric engineering analysis and 3D solid element generator for
    Offshore Monopile Internal Suspended Ladder Track & Rest Flap (Tekla S24).
    """

    def __init__(self, params: OffshoreMonopileInternalLadderRestParameters = None):
        self.params = params or OffshoreMonopileInternalLadderRestParameters()

    def calculate(self) -> OffshoreMonopileInternalLadderRestReport:
        p = self.params

        # Material strengths (S355ML)
        fy = 355.0  # MPa
        gamma_m0 = 1.05
        f_yd = fy / gamma_m0  # 338.1 MPa
        f_vwd = fy / (math.sqrt(3.0) * 0.9 * 1.25)  # 182.2 MPa for Eurocode fillet weld

        # 1. Climber Static Gravity Load
        # 150 kg per climber * 2 climbers * 9.81 m/s^2
        f_static_kn = (p.design_climber_mass_kg * p.climber_count * 9.81) / 1000.0

        # 2. Ladder Rung Center Bending (EN ISO 14122-4: 1.5 kN concentrated foot load)
        f_rung_n = 1500.0  # 1.5 kN
        m_rung_nmm = (f_rung_n * p.ladder_width_mm) / 4.0
        # Solid round rung elastic section modulus W = pi * d^3 / 32
        w_rung_mm3 = (math.pi * (p.rung_dia_mm ** 3)) / 32.0
        sigma_rung = m_rung_nmm / max(1.0, w_rung_mm3)
        rung_util = sigma_rung / f_yd

        # 3. Ladder Stringer Channel Flexural Bending
        # Vertical span between standoff wall brackets:
        l_span_mm = p.standoff_bracket_spacing_mm
        # Climber dynamic stepping factor = 1.4, eccentric moment from climber pull arm (150 mm)
        p_step_n = (p.design_climber_mass_kg * 9.81 * 1.4)  # ~2060 N per stringer side
        m_stringer_nmm = (p_step_n * l_span_mm) / 4.0 + (p_step_n * 150.0)
        # Channel U 80x45x6: Wel ~ 18,500 mm^3
        w_stringer_mm3 = 18500.0
        sigma_stringer = m_stringer_nmm / w_stringer_mm3
        stringer_util = sigma_stringer / f_yd

        # 4. Fall Arrest System Dynamic Impact Stress (EN 353-1)
        f_arrest_n = p.fall_arrest_dynamic_load_kn * 1000.0  # 6.0 kN peak
        # T-Rail 50x50x4: Area = 384 mm^2, Wel = 3620 mm^3, eccentricity e = 35 mm
        a_trail_mm2 = 384.0
        w_trail_mm3 = 3620.0
        m_arrest_nmm = f_arrest_n * 35.0
        sigma_arrest = (f_arrest_n / a_trail_mm2) + (m_arrest_nmm / w_trail_mm3)
        arrest_util = sigma_arrest / f_yd

        # 5. Standoff Wall Bracket Monopile Attachment Weld
        # Bracket carries gravity load + portion of arrest load with cantilever standoff (200 mm)
        f_bracket_v_n = ((f_static_kn * 1000.0) / 2.0) + (f_arrest_n / 2.0)
        m_bracket_nmm = f_bracket_v_n * 200.0
        # 5mm fillet weld on both sides of 140mm bracket flange:
        a_weld_mm2 = 2.0 * (5.0 * 140.0)  # 1400 mm^2
        w_weld_mm3 = 2.0 * (5.0 * (140.0 ** 2) / 6.0)  # 32667 mm^3
        tau_weld = f_bracket_v_n / a_weld_mm2
        sigma_weld = m_bracket_nmm / w_weld_mm3
        sigma_weld_comb = math.sqrt(sigma_weld ** 2 + 3.0 * (tau_weld ** 2))
        weld_util = sigma_weld_comb / f_vwd

        # 6. Rest Flap Grating Bearing & Hinge Reaction
        # Climber seated on rest flap (1.5 kN concentrated at 250 mm centroid)
        m_flap_nmm = 1500.0 * (p.rest_flap_depth_mm / 2.0)
        # Hinged rest flap frame Wel ~ 3400 mm^3
        w_flap_mm3 = 3400.0
        sigma_flap = m_flap_nmm / w_flap_mm3
        flap_util = sigma_flap / f_yd

        # Overall utilization
        modes = {
            "Rung Center Bending (EN ISO 14122-4)": rung_util,
            "Stringer Channel Flexure": stringer_util,
            "Fall Arrest Dynamic Impact (EN 353-1)": arrest_util,
            "Standoff Wall Bracket Weld": weld_util,
            "Folding Rest Flap Bearing": flap_util
        }
        gov_mode, max_util = max(modes.items(), key=lambda item: item[1])
        status = "PASS" if max_util < 1.0 else "FAIL"

        return OffshoreMonopileInternalLadderRestReport(
            climber_static_load_kn=round(f_static_kn, 3),
            stringer_bending_stress_mpa=round(sigma_stringer, 2),
            allowable_stringer_stress_mpa=round(f_yd, 2),
            stringer_stress_utilization=round(stringer_util, 3),
            fall_arrest_stress_mpa=round(sigma_arrest, 2),
            allowable_fall_arrest_stress_mpa=round(f_yd, 2),
            fall_arrest_utilization=round(arrest_util, 3),
            rung_bending_stress_mpa=round(sigma_rung, 2),
            allowable_rung_stress_mpa=round(f_yd, 2),
            rung_bending_utilization=round(rung_util, 3),
            standoff_weld_shear_stress_mpa=round(sigma_weld_comb, 2),
            allowable_weld_shear_mpa=round(f_vwd, 2),
            standoff_weld_utilization=round(weld_util, 3),
            rest_flap_bearing_stress_mpa=round(sigma_flap, 2),
            allowable_flap_stress_mpa=round(f_yd, 2),
            rest_flap_utilization=round(flap_util, 3),
            overall_utilization=round(max_util, 3),
            status=status,
            governing_mode=gov_mode
        )

    def generate_3d_solids(self) -> List[Dict[str, Any]]:
        p = self.params
        solids: List[Dict[str, Any]] = []

        mono_r = p.monopile_inner_dia_mm / 2.0
        standoff_dist = 220.0
        ladder_z_len = p.ladder_length_mm
        w_half = p.ladder_width_mm / 2.0

        # Ladder offset from monopile inner surface:
        # Monopile wall sits at X = 0, inner surface at Y = mono_r. Ladder is mounted inwards at Y = mono_r - standoff_dist.
        lad_y = mono_r - standoff_dist

        # 1. Monopile Inner Shell Curved Wall Segment
        solids.append({
            "name": "monopile_inner_shell_wall",
            "type": "box",
            "dimensions": [1200.0, 45.0, ladder_z_len],
            "position": [0.0, mono_r, ladder_z_len / 2.0],
            "material": "S355ML Monopile Hull",
            "color": "#334155",
            "description": f"Curved monopile inner shell plate (ID {p.monopile_inner_dia_mm:.0f} mm)"
        })

        # 2. Left Ladder Stringer Channel (U 80x45x6)
        solids.append({
            "name": "left_ladder_stringer_channel",
            "type": "box",
            "dimensions": [45.0, 80.0, ladder_z_len],
            "position": [-w_half, lad_y, ladder_z_len / 2.0],
            "material": p.steel_grade,
            "color": "#475569",
            "description": f"Left ladder stringer channel {p.stringer_profile} hot-dip galvanized"
        })

        # 3. Right Ladder Stringer Channel (U 80x45x6)
        solids.append({
            "name": "right_ladder_stringer_channel",
            "type": "box",
            "dimensions": [45.0, 80.0, ladder_z_len],
            "position": [w_half, lad_y, ladder_z_len / 2.0],
            "material": p.steel_grade,
            "color": "#475569",
            "description": f"Right ladder stringer channel {p.stringer_profile} hot-dip galvanized"
        })

        # 4. Center Fall Arrest T-Rail Rigid Guide (EN 353-1)
        solids.append({
            "name": "center_fall_arrest_t_rail",
            "type": "box",
            "dimensions": [50.0, 50.0, ladder_z_len],
            "position": [0.0, lad_y + 15.0, ladder_z_len / 2.0],
            "material": "Galvanized High-Tensile Steel",
            "color": "#E2E8F0",  # Bright zinc silver
            "description": f"Central fall arrest rigid T-rail guide track ({p.fall_arrest_type.value})"
        })

        # 5-9. Ladder Rungs (5 representative rungs spaced along the height)
        rung_z_positions = [
            p.rung_spacing_mm * 2.0,
            ladder_z_len * 0.25,
            ladder_z_len * 0.50,
            ladder_z_len * 0.75,
            ladder_z_len - p.rung_spacing_mm * 2.0
        ]
        for idx, z_pos in enumerate(rung_z_positions):
            solids.append({
                "name": f"ladder_rung_{idx+1}",
                "type": "cylinder",
                "radius": p.rung_dia_mm / 2.0,
                "height": p.ladder_width_mm,
                "position": [0.0, lad_y, z_pos],
                "rotation": [0.0, 90.0, 0.0],
                "material": "S355ML Non-Slip Perforated Rung",
                "color": "#94A3B8",
                "description": f"Anti-slip round rung {idx+1} (dia {p.rung_dia_mm:.0f} mm, pitch {p.rung_spacing_mm:.0f} mm)"
            })

        # 10-12. Three Standoff Wall Brackets to Monopile Hull (Bottom, Mid, Top)
        bracket_z_positions = [600.0, ladder_z_len / 2.0, ladder_z_len - 600.0]
        for idx, b_z in enumerate(bracket_z_positions):
            solids.append({
                "name": f"standoff_wall_bracket_{idx+1}",
                "type": "box",
                "dimensions": [p.ladder_width_mm + 120.0, standoff_dist, 70.0],
                "position": [0.0, lad_y + standoff_dist / 2.0, b_z],
                "material": p.steel_grade,
                "color": "#64748B",
                "description": f"Heavy standoff wall bracket {idx+1} welded to monopile hull"
            })

        # 13. Folding Rest Platform Flap (Grating Step Folded Down)
        flap_elev_z = ladder_z_len / 2.0  # At mid height rest level
        solids.append({
            "name": "folding_rest_platform_flap",
            "type": "box",
            "dimensions": [p.rest_flap_width_mm, p.rest_flap_depth_mm, 35.0],
            "position": [0.0, lad_y - p.rest_flap_depth_mm / 2.0, flap_elev_z],
            "material": "Serrated Bar Grating",
            "color": "#0284C7",  # Sky blue accent
            "description": f"Fold-down safety rest platform flap ({p.rest_flap_width_mm:.0f}x{p.rest_flap_depth_mm:.0f} mm)"
        })

        # 14. Rest Flap Hinge Pivot Pin & Support Bracket
        solids.append({
            "name": "rest_flap_hinge_pivot_pin",
            "type": "cylinder",
            "radius": 15.0,
            "height": p.rest_flap_width_mm + 40.0,
            "position": [0.0, lad_y, flap_elev_z],
            "rotation": [0.0, 90.0, 0.0],
            "material": "AISI 316 Stainless Hinge Pin",
            "color": "#CBD5E1",
            "description": "Heavy-duty stainless steel hinge pivot pin with spring return"
        })

        # 15. Safety Hoop Arc Barrier (EN ISO 14122-4)
        solids.append({
            "name": "safety_cage_hoop_arc",
            "type": "cylinder",
            "radius": 350.0,
            "height": 50.0,
            "position": [0.0, lad_y - 250.0, flap_elev_z + 1000.0],
            "rotation": [90.0, 0.0, 0.0],
            "material": p.steel_grade,
            "color": "#F59E0B",  # Amber safety hoop
            "description": "Rest station safety grab hoop & fall protection cage barrier"
        })

        return solids

    def generate_cad_elements(self) -> List[Dict[str, Any]]:
        return self.generate_3d_solids()
