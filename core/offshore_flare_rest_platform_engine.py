"""
core/offshore_flare_rest_platform_engine.py

Offshore Topsides Modular Flare Stack Intermediate Rest Platform & Ladder Safety Cage Engine
Compliant with ISO 19902 (Fixed Steel Offshore Structures), CAP 437,
EN ISO 14122-2/4 (Permanent Means of Access), API RP 2A, and API RP 521.
Tekla Macro S32.
"""

from dataclasses import dataclass, field
from enum import Enum
import math
from typing import Dict, Any, List, Tuple


class FlarePlatformShape(Enum):
    HEXAGONAL_WRAP_AROUND = "HEXAGONAL_WRAP_AROUND"
    OCTAGONAL_WRAP_AROUND = "OCTAGONAL_WRAP_AROUND"
    SQUARE_WRAP_AROUND = "SQUARE_WRAP_AROUND"


@dataclass
class OffshoreFlareRestPlatformParameters:
    platform_shape: FlarePlatformShape = FlarePlatformShape.HEXAGONAL_WRAP_AROUND
    steel_grade: str = "S355ML"
    steel_yield_mpa: float = 355.0
    steel_uts_mpa: float = 490.0
    heat_shield_grade: str = "AISI 310S Stainless"
    flare_riser_od_mm: float = 1200.0          # Flare stack central riser OD
    platform_span_mm: float = 3200.0           # Platform outer envelope width
    walkway_clear_width_mm: float = 900.0      # Clear walkway corridor width
    primary_beam_profile: str = "HE 180 A"     # Radial cantilever outrigger profile
    primary_beam_depth_mm: float = 171.0
    primary_beam_width_mm: float = 180.0
    primary_beam_tf_mm: float = 9.5
    primary_beam_tw_mm: float = 6.0
    radial_spoke_count: int = 6                # 6 radial cantilever beams
    heat_shield_height_mm: float = 2000.0      # Stainless thermal heat shield wind wall height
    heat_shield_thk_mm: float = 3.0            # Corrugated heat shield plate
    radiant_heat_flux_kw_m2: float = 6.3       # Maximum allowed radiant heat flux
    wind_drag_speed_mps: float = 45.0          # Extreme storm gust velocity
    live_load_kpa: float = 4.0                 # Personnel live load
    ladder_cage_height_mm: float = 3000.0      # Vertical ladder with hoop cage height
    sliding_shoe_clearance_mm: float = 40.0    # Thermal vertical slide clearance


@dataclass
class OffshoreFlareRestPlatformReport:
    outrigger_cantilever_moment_knm: float
    outrigger_bending_stress_mpa: float
    allowable_outrigger_bending_mpa: float
    outrigger_bending_utilization: float
    wind_pressure_kpa: float
    heat_shield_wind_force_kn: float
    heat_shield_post_stress_mpa: float
    allowable_shield_post_mpa: float
    heat_shield_post_utilization: float
    ladder_rung_bending_stress_mpa: float
    allowable_ladder_rung_mpa: float
    ladder_rung_utilization: float
    grating_deflection_mm: float
    allowable_grating_deflection_mm: float
    grating_deflection_utilization: float
    thermal_slide_stroke_mm: float
    allowable_slide_stroke_mm: float
    thermal_slide_utilization: float
    overall_utilization: float
    status: str
    governing_mode: str


class OffshoreFlareRestPlatformEngine:
    """
    Parametric calculation and CAD generation engine for Offshore Flare Rest Platform (Tekla S32).
    """

    def __init__(self, params: OffshoreFlareRestPlatformParameters = None):
        self.params = params or OffshoreFlareRestPlatformParameters()

    def calculate(self) -> OffshoreFlareRestPlatformReport:
        p = self.params
        fy = p.steel_yield_mpa
        mod_e = 205000.0  # MPa

        # 1. Radial Cantilever Outrigger Beam Bending (ISO 19902 / API RP 2A)
        # Cantilever projection arm from flare riser wall to outer perimeter
        l_cant_m = ((p.platform_span_mm - p.flare_riser_od_mm) / 2.0) / 1000.0  # 1.0 m
        # Tributary sector area per outrigger: hexagonal annular sector
        area_total_m2 = (3.0 * math.sqrt(3.0) / 2.0) * ((p.platform_span_mm / 2.0 / 1000.0) ** 2.0) - \
                        (math.pi * ((p.flare_riser_od_mm / 2.0 / 1000.0) ** 2.0))  # ~6.65 - 1.13 = ~5.5 m2
        area_sector_m2 = area_total_m2 / p.radial_spoke_count  # ~0.92 m2
        # Factored vertical load: dead load (1.2 kPa) + live load (4.0 kPa)
        w_factor_kpa = 1.20 * 1.0 + 1.50 * p.live_load_kpa  # ~7.2 kPa
        w_sector_kn = w_factor_kpa * area_sector_m2  # ~6.6 kN
        # Uniform load along cantilever outrigger: w = W_sector / L_cant
        w_lin_kn_m = w_sector_kn / max(l_cant_m, 0.1)
        m_cant_knm = (w_lin_kn_m * (l_cant_m ** 2.0)) / 2.0 + (1.50 * 2.0 * l_cant_m)  # point load for ladder/shield

        # Section modulus of HE 180 A (h=171, b=180, tf=9.5, tw=6.0, Wel ~ 294,000 mm3)
        h = p.primary_beam_depth_mm
        b = p.primary_beam_width_mm
        tf = p.primary_beam_tf_mm
        tw = p.primary_beam_tw_mm
        i_x = (b * (h ** 3.0) - (b - tw) * ((h - 2 * tf) ** 3.0)) / 12.0
        wel_x = i_x / (h / 2.0)  # mm3 (~294,000 mm3)
        sigma_outrig_mpa = (m_cant_knm * 1e6) / wel_x
        allow_outrig_mpa = 0.66 * fy
        outrig_util = sigma_outrig_mpa / max(allow_outrig_mpa, 1.0)

        # 2. Wind Force on Stainless Heat Shield & Post Bending (API RP 2A)
        # Wind stagnation pressure: q = 0.5 * rho * v^2 = 0.5 * 1.225 * 45^2 / 1000 = 1.24 kPa
        q_wind_kpa = (0.5 * 1.225 * (p.wind_drag_speed_mps ** 2.0)) / 1000.0  # ~1.24 kPa
        # Heat shield sector area
        c_face_m = (p.platform_span_mm / 1000.0) / 2.0  # ~1.6 m
        area_shield_m2 = c_face_m * (p.heat_shield_height_mm / 1000.0)  # ~3.2 m2
        f_wind_kn = 1.30 * q_wind_kpa * area_shield_m2 * 1.20  # drag coef 1.2 -> ~5.8 kN
        # Vertical shield post: RHS 100x100x6 mm (Wel ~ 64,000 mm3), height = 2000 mm
        m_post_knm = f_wind_kn * (p.heat_shield_height_mm / 1000.0 / 2.0)  # ~5.8 kNm
        wel_post = 64000.0
        sigma_post_mpa = (m_post_knm * 1e6) / wel_post
        allow_post_mpa = 0.75 * fy
        post_util = sigma_post_mpa / max(allow_post_mpa, 1.0)

        # 3. Access Ladder Rung Bending (EN ISO 14122-4)
        # Point load 1.5 kN at center of 450 mm rung (dia 25 mm solid round bar)
        f_rung_n = 1.50 * 1000.0
        l_rung_mm = 450.0
        m_rung_nmm = (f_rung_n * l_rung_mm) / 4.0  # 168,750 Nmm
        d_rung_mm = 25.0
        wel_rung = (math.pi / 32.0) * (d_rung_mm ** 3.0)  # ~1534 mm3
        sigma_rung_mpa = m_rung_nmm / wel_rung
        allow_rung_mpa = 0.75 * fy
        rung_util = sigma_rung_mpa / max(allow_rung_mpa, 1.0)

        # 4. Bar Grating Floor Live Sag Deflection (Serviceability unfactored load)
        # Standard 38x5 mm serrated grating: I ~ 550,000 mm4 per 1000 mm width
        w_grate_n_mm = (p.live_load_kpa * 1000.0) / 1000.0  # 4.0 N/mm
        l_span_grate = 1000.0
        i_grate = 550000.0  # mm4 per 1000 mm width
        delta_grate_mm = (5.0 * w_grate_n_mm * (l_span_grate ** 4.0)) / (384.0 * mod_e * i_grate)
        allow_delta_grate = l_span_grate / 200.0  # 5.0 mm
        grate_util = delta_grate_mm / allow_delta_grate

        # 5. Flare Riser Thermal Expansion Slide Stroke
        # Thermal vertical expansion for 15 m riser run: Delta L = alpha * L * Delta T = 12e-6 * 15000 * 130 = 23.4 mm
        actual_slide_mm = 23.4
        thermal_util = actual_slide_mm / max(p.sliding_shoe_clearance_mm, 1.0)

        # Overall Status & Governing Mode
        checks = [
            ("Radial Outrigger Bending", outrig_util),
            ("Heat Shield Post Wind Bending", post_util),
            ("Ladder Rung Bending", rung_util),
            ("Grating Live Deflection", grate_util),
            ("Thermal Slide Stroke", thermal_util),
        ]
        checks.sort(key=lambda c: c[1], reverse=True)
        gov_mode, max_util = checks[0]
        status = "PASS" if max_util <= 1.0 else "FAIL"

        return OffshoreFlareRestPlatformReport(
            outrigger_cantilever_moment_knm=round(m_cant_knm, 2),
            outrigger_bending_stress_mpa=round(sigma_outrig_mpa, 1),
            allowable_outrigger_bending_mpa=round(allow_outrig_mpa, 1),
            outrigger_bending_utilization=round(outrig_util, 3),
            wind_pressure_kpa=round(q_wind_kpa, 2),
            heat_shield_wind_force_kn=round(f_wind_kn, 2),
            heat_shield_post_stress_mpa=round(sigma_post_mpa, 1),
            allowable_shield_post_mpa=round(allow_post_mpa, 1),
            heat_shield_post_utilization=round(post_util, 3),
            ladder_rung_bending_stress_mpa=round(sigma_rung_mpa, 1),
            allowable_ladder_rung_mpa=round(allow_rung_mpa, 1),
            ladder_rung_utilization=round(rung_util, 3),
            grating_deflection_mm=round(delta_grate_mm, 2),
            allowable_grating_deflection_mm=round(allow_delta_grate, 1),
            grating_deflection_utilization=round(grate_util, 3),
            thermal_slide_stroke_mm=round(actual_slide_mm, 1),
            allowable_slide_stroke_mm=round(p.sliding_shoe_clearance_mm, 1),
            thermal_slide_utilization=round(thermal_util, 3),
            overall_utilization=round(max_util, 3),
            status=status,
            governing_mode=gov_mode,
        )

    def generate_3d_solids(self) -> List[Dict[str, Any]]:
        """
        Generate >= 12 parametric 3D CAD solid primitives representing the flare rest platform.
        """
        p = self.params
        solids = []

        # 1. Central Flare Riser Column Segment
        solids.append({
            "name": "flare_riser_tubular_column",
            "type": "cylinder",
            "radius": p.flare_riser_od_mm / 2.0,
            "height": 2600.0,
            "position": [0.0, 0.0, 0.0],
            "material": p.steel_grade,
            "color": "#475569",
            "description": "Central high-temperature flare stack riser column"
        })

        # 2. Inner Circumferential Mounting Collar Ring
        solids.append({
            "name": "inner_riser_mounting_collar",
            "type": "ring",
            "outer_radius": p.flare_riser_od_mm / 2.0 + 80.0,
            "inner_radius": p.flare_riser_od_mm / 2.0,
            "height": 250.0,
            "position": [0.0, 0.0, -125.0],
            "material": p.steel_grade,
            "color": "#334155",
            "description": "Inner collar clamped to flare riser with thermal slide shoes"
        })

        # 3. Six Radial Cantilever Outrigger Beams (HE 180 A)
        r_inner = p.flare_riser_od_mm / 2.0 + 80.0
        r_outer = p.platform_span_mm / 2.0
        beam_len = r_outer - r_inner
        mid_r = (r_inner + r_outer) / 2.0
        for i in range(p.radial_spoke_count):
            angle = (2.0 * math.pi * i) / p.radial_spoke_count
            cx = mid_r * math.cos(angle)
            cy = mid_r * math.sin(angle)
            solids.append({
                "name": f"radial_outrigger_beam_{i+1}",
                "type": "box",
                "dimensions": [beam_len, p.primary_beam_width_mm, p.primary_beam_depth_mm],
                "position": [cx, cy, -p.primary_beam_depth_mm / 2.0],
                "rotation": [0.0, 0.0, math.degrees(angle)],
                "material": p.steel_grade,
                "color": "#0284C7",
                "description": f"Radial cantilever outrigger beam {i+1}"
            })

        # 4. Outer Hexagonal Perimeter Fascia Chords
        for i in range(p.radial_spoke_count):
            a1 = (2.0 * math.pi * i) / p.radial_spoke_count
            a2 = (2.0 * math.pi * (i + 1)) / p.radial_spoke_count
            x1 = r_outer * math.cos(a1)
            y1 = r_outer * math.sin(a1)
            x2 = r_outer * math.cos(a2)
            y2 = r_outer * math.sin(a2)
            seg_len = math.sqrt((x2 - x1) ** 2.0 + (y2 - y1) ** 2.0)
            mid_a = (a1 + a2) / 2.0
            solids.append({
                "name": f"hexagonal_fascia_chord_{i+1}",
                "type": "box",
                "dimensions": [seg_len, 20.0, p.primary_beam_depth_mm],
                "position": [(x1 + x2) / 2.0, (y1 + y2) / 2.0, -p.primary_beam_depth_mm / 2.0],
                "rotation": [0.0, 0.0, math.degrees(mid_a) + 90.0],
                "material": p.steel_grade,
                "color": "#0D9488",
                "description": f"Perimeter outer fascia chord {i+1}"
            })

        # 5. Galvanized Bar Grating Deck Floor Sectors
        solids.append({
            "name": "galvanized_bar_grating_deck",
            "type": "ring",
            "outer_radius": r_outer - 10.0,
            "inner_radius": r_inner + 10.0,
            "height": 38.0,
            "position": [0.0, 0.0, 19.0],
            "material": "S275JR Galvanized",
            "color": "#94A3B8",
            "description": "Serrated industrial bar grating floor"
        })

        # 6. Thermal Radiation Heat Shield Wind Wall (Stainless steel panel)
        shield_r = r_outer + 30.0
        solids.append({
            "name": "thermal_heat_shield_wind_wall",
            "type": "ring",
            "outer_radius": shield_r + 10.0,
            "inner_radius": shield_r,
            "height": p.heat_shield_height_mm,
            "position": [0.0, 0.0, p.heat_shield_height_mm / 2.0 + 38.0],
            "material": p.heat_shield_grade,
            "color": "#E2E8F0",
            "description": "AISI 310S stainless heat shield deflecting flare thermal radiation"
        })

        # 7. Vertical Access Safety Ladder
        lad_x = r_inner + 450.0
        lad_y = 0.0
        solids.append({
            "name": "safety_ladder_stringer_left",
            "type": "box",
            "dimensions": [10.0, 60.0, p.ladder_cage_height_mm],
            "position": [lad_x, lad_y - 225.0, p.ladder_cage_height_mm / 2.0],
            "material": p.steel_grade,
            "color": "#F59E0B",
            "description": "Ladder left flat bar stringer"
        })
        solids.append({
            "name": "safety_ladder_stringer_right",
            "type": "box",
            "dimensions": [10.0, 60.0, p.ladder_cage_height_mm],
            "position": [lad_x, lad_y + 225.0, p.ladder_cage_height_mm / 2.0],
            "material": p.steel_grade,
            "color": "#F59E0B",
            "description": "Ladder right flat bar stringer"
        })

        # 8. Protective Hoop Safety Cage Ring
        solids.append({
            "name": "ladder_protective_hoop_ring",
            "type": "ring",
            "outer_radius": 380.0,
            "inner_radius": 360.0,
            "height": 40.0,
            "position": [lad_x + 200.0, lad_y, 2200.0],
            "material": p.steel_grade,
            "color": "#FBBF24",
            "description": "Circular protective safety hoop cage ring"
        })

        # 9. Self-Closing Gravity Swing Gate
        solids.append({
            "name": "self_closing_safety_gate",
            "type": "box",
            "dimensions": [40.0, 650.0, 800.0],
            "position": [lad_x - 100.0, lad_y, 450.0],
            "material": p.steel_grade,
            "color": "#EF4444",
            "description": "Self-closing gravity safety swing gate"
        })

        # 10. Perimeter Safety Kickplate & Handrails
        solids.append({
            "name": "perimeter_toe_kickplate",
            "type": "ring",
            "outer_radius": r_outer - 5.0,
            "inner_radius": r_outer - 15.0,
            "height": 150.0,
            "position": [0.0, 0.0, 113.0],
            "material": p.steel_grade,
            "color": "#F59E0B",
            "description": "150 mm perimeter safety toe kickplate"
        })

        return solids

    generate_cad_elements = generate_3d_solids
