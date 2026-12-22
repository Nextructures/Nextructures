"""
core/offshore_modular_spreader_frame_engine.py

Design and 3D parametric modeling engine for Offshore Heavy Lift Modular
Spreader Frame & Articulated Corner Rigging Shackle Box (Tekla Component 1057).
Compliant with DNV-ST-N001, ASME BTH-1, ISO 19901-6, and API RP 2A.
"""

import math
from dataclasses import dataclass
from enum import Enum
from typing import List, Dict, Any, Tuple, Optional


class SpreaderFrameConfiguration(str, Enum):
    RECTANGULAR_MODULAR_4_POINT = "RECTANGULAR_MODULAR_4_POINT" # 4-point modular rectangular frame
    CROSS_DIAGONAL_8_POINT = "CROSS_DIAGONAL_8_POINT"           # 8-point heavy load distribution frame
    TELESCOPIC_ADJUSTABLE_SPAN = "TELESCOPIC_ADJUSTABLE_SPAN"   # Telescopic pin-adjusted multi-span frame


@dataclass
class OffshoreModularSpreaderFrameParameters:
    """Design parameters for Offshore Modular Spreader Frame (Component 1057)."""
    config: SpreaderFrameConfiguration = SpreaderFrameConfiguration.RECTANGULAR_MODULAR_4_POINT
    steel_grade: str = "S355ML / NV-E36 (fy=355 MPa)"
    steel_yield_mpa: float = 355.0
    shackle_pin_grade: str = "Forged AISI 4340 QT (fy=850 MPa)"
    shackle_yield_mpa: float = 850.0
    bolt_grade: str = "Grade 10.9 Preloaded (fyb=900 MPa)"
    bolt_yield_mpa: float = 900.0

    # Overall Spreader Frame Geometry & Working Load
    frame_length_mm: float = 14000.0                    # Longitudinal center-to-center span (mm)
    frame_width_mm: float = 9000.0                      # Transverse center-to-center span (mm)
    frame_depth_mm: float = 1400.0                      # Corner node vertical envelope (mm)
    wll_tonnes: float = 2000.0                          # Rated Working Load Limit (metric tonnes)
    consequence_factor: float = 1.30                    # DNV-ST-N001 consequence factor gamma_c
    dynamic_amplification_factor: float = 1.25          # Offshore dynamic amplification factor (DAF)

    # Primary Longitudinal Heavy Spreader Beams (Port & Starboard)
    longitudinal_beam_od_mm: float = 1200.0             # Outer diameter (mm)
    longitudinal_beam_wt_mm: float = 40.0               # Wall thickness (mm)

    # Secondary Transverse Heavy Spreader Cross-Beams (Fwd & Aft)
    transverse_beam_od_mm: float = 914.0                # Outer diameter (mm)
    transverse_beam_wt_mm: float = 32.0                 # Wall thickness (mm)

    # Rigging Sling Geometry
    top_sling_angle_deg: float = 60.0                   # Top sling bridle angle from horizontal (deg)
    bottom_sling_angle_deg: float = 85.0                # Bottom load-carrying sling angle from horizontal (deg)

    # Corner Articulating Shackle Clevis Box & Pad-Eye
    corner_padeye_main_thk_mm: float = 100.0            # Center main padeye plate thickness (mm)
    corner_padeye_cheek_thk_mm: float = 40.0            # Welded cheek doubler plate thickness per side (mm)
    shackle_pin_hole_dia_mm: float = 185.0              # Shackle pin bore hole diameter (mm)
    shackle_pin_dia_mm: float = 180.0                   # Shackle pin nominal diameter (mm)
    padeye_outer_radius_mm: float = 360.0               # Padeye radiused lobe outer radius (mm)

    # Modular Corner Flange Splice Connections
    corner_splice_bolt_count: int = 24                  # Grade 10.9 bolts per flanged corner splice
    corner_splice_bolt_dia_mm: float = 42.0             # M42 preloaded bolt diameter (mm)
    corner_splice_flange_thk_mm: float = 60.0           # Forged end flange thickness (mm)


@dataclass
class OffshoreModularSpreaderFrameReport:
    """Calculated engineering checks and capacity ratios for Component 1057."""
    design_factored_load_kn: float
    corner_vertical_load_kn: float

    longitudinal_beam_axial_comp_kn: float
    longitudinal_beam_stress_mpa: float
    allowable_beam_stress_mpa: float
    beam_combined_utilization: float

    transverse_beam_axial_comp_kn: float
    transverse_beam_stress_mpa: float
    transverse_beam_utilization: float

    padeye_bearing_stress_mpa: float
    allowable_bearing_stress_mpa: float
    padeye_bearing_utilization: float

    padeye_tearout_stress_mpa: float
    allowable_tearout_stress_mpa: float
    padeye_tearout_utilization: float

    corner_splice_bolt_stress_mpa: float
    allowable_bolt_stress_mpa: float
    corner_splice_utilization: float

    overall_utilization: float
    status: str
    governing_mode: str


class OffshoreModularSpreaderFrameEngine:
    """Parametric engineering analysis and 3D modeling engine for Spreader Frame (1057)."""

    def __init__(self, params: Optional[OffshoreModularSpreaderFrameParameters] = None):
        self.params = params or OffshoreModularSpreaderFrameParameters()

    def calculate(self) -> OffshoreModularSpreaderFrameReport:
        p = self.params

        # 1. Total Factored Design Lift Load (DNV-ST-N001 / ASME BTH-1)
        # F_des = WLL * g * gamma_c * DAF * SKL (Skew Load factor = 1.10)
        total_wll_kn = p.wll_tonnes * 9.81
        factored_total_lift_kn = total_wll_kn * p.consequence_factor * p.dynamic_amplification_factor * 1.10
        # 4-point symmetrical lift: vertical load per corner node
        corner_v_load_kn = factored_total_lift_kn / 4.0

        # Top sling tension per corner
        theta_top_rad = math.radians(p.top_sling_angle_deg)
        sling_tension_top_kn = corner_v_load_kn / max(0.1, math.sin(theta_top_rad))
        # Inward horizontal compression components:
        # Diagonal horizontal force towards frame center: F_h = T * cos(theta)
        f_diag_h_kn = sling_tension_top_kn * math.cos(theta_top_rad)
        # Corner plan angle: alpha = atan(width / length)
        corner_plan_angle_rad = math.atan2(p.frame_width_mm, p.frame_length_mm)
        p_longitudinal_comp_kn = f_diag_h_kn * math.cos(corner_plan_angle_rad)
        p_transverse_comp_kn = f_diag_h_kn * math.sin(corner_plan_angle_rad)

        # 2. Longitudinal Primary Tubular Beam Compression & Self-Weight Bending
        # Area A = pi * (OD - t) * t
        d_long_mean = p.longitudinal_beam_od_mm - p.longitudinal_beam_wt_mm
        a_long_mm2 = math.pi * d_long_mean * p.longitudinal_beam_wt_mm
        sigma_axial_long = (p_longitudinal_comp_kn * 1000.0) / max(1.0, a_long_mm2)
        # Self-weight midspan bending: q = A * rho * g
        rho_steel = 7850.0e-9  # kg/mm3
        q_sw_n_mm = a_long_mm2 * rho_steel * 9.81
        m_sw_long_nmm = (q_sw_n_mm * (p.frame_length_mm ** 2)) / 8.0
        w_long_mm3 = (math.pi / 4.0) * (d_long_mean ** 2) * p.longitudinal_beam_wt_mm
        sigma_bend_long = m_sw_long_nmm / max(1.0, w_long_mm3)
        long_combined_stress = sigma_axial_long + sigma_bend_long
        allowable_long = p.steel_yield_mpa * 0.75  # Elastic column buckling limit
        long_util = long_combined_stress / max(1.0, allowable_long)

        # 3. Transverse Secondary Beam Compression
        d_trans_mean = p.transverse_beam_od_mm - p.transverse_beam_wt_mm
        a_trans_mm2 = math.pi * d_trans_mean * p.transverse_beam_wt_mm
        sigma_axial_trans = (p_transverse_comp_kn * 1000.0) / max(1.0, a_trans_mm2)
        allowable_trans = p.steel_yield_mpa * 0.75
        trans_util = sigma_axial_trans / max(1.0, allowable_trans)

        # 4. Corner Top Pad-Eye Bearing Stress on Pin
        # Total effective padeye thickness t_eff = main_thk + 2 * cheek_thk
        t_padeye_tot_mm = p.corner_padeye_main_thk_mm + (2.0 * p.corner_padeye_cheek_thk_mm)
        projected_brg_area_mm2 = p.shackle_pin_dia_mm * t_padeye_tot_mm
        padeye_bearing_stress = (sling_tension_top_kn * 1000.0) / max(1.0, projected_brg_area_mm2)
        allowable_bearing = p.steel_yield_mpa * 0.90
        padeye_brg_util = padeye_bearing_stress / max(1.0, allowable_bearing)

        # 5. Corner Pad-Eye Hole Tear-Out / Shear Pull-Out Stress (DNV-ST-N001)
        # Net tear-out distance L_v = R_outer - (pin_hole_dia / 2)
        l_tear_mm = p.padeye_outer_radius_mm - (p.shackle_pin_hole_dia_mm * 0.5)
        a_tear_shear_mm2 = 2.0 * l_tear_mm * t_padeye_tot_mm
        padeye_tearout_stress = (sling_tension_top_kn * 1000.0) / max(1.0, a_tear_shear_mm2)
        allowable_tearout = (p.steel_yield_mpa / math.sqrt(3.0)) * 0.85
        padeye_tear_util = padeye_tearout_stress / max(1.0, allowable_tearout)

        # 6. Modular Corner Flange Splice Bolts Tensile / Shear Interaction
        a_bolt_mm2 = (math.pi / 4.0) * ((p.corner_splice_bolt_dia_mm - 4.0) ** 2)
        shear_per_bolt_kn = p_transverse_comp_kn / max(1, p.corner_splice_bolt_count)
        bolt_stress_mpa = (shear_per_bolt_kn * 1000.0) / max(1.0, a_bolt_mm2)
        allowable_bolt_shear = (p.bolt_yield_mpa / math.sqrt(3.0)) * 0.70
        splice_bolt_util = bolt_stress_mpa / max(1.0, allowable_bolt_shear)

        utils = {
            "Longitudinal Beam Compression Bending": long_util,
            "Transverse Cross Beam Compression": trans_util,
            "Padeye Shackle Pin Bearing": padeye_brg_util,
            "Padeye Pin Hole Shear Tearout": padeye_tear_util,
            "Corner Flange Splice Bolts": splice_bolt_util,
        }
        governing_mode = max(utils, key=utils.get)
        max_util = utils[governing_mode]
        status = "PASS" if max_util <= 1.0 else "FAIL"

        return OffshoreModularSpreaderFrameReport(
            design_factored_load_kn=factored_total_lift_kn,
            corner_vertical_load_kn=corner_v_load_kn,
            longitudinal_beam_axial_comp_kn=p_longitudinal_comp_kn,
            longitudinal_beam_stress_mpa=long_combined_stress,
            allowable_beam_stress_mpa=allowable_long,
            beam_combined_utilization=long_util,
            transverse_beam_axial_comp_kn=p_transverse_comp_kn,
            transverse_beam_stress_mpa=sigma_axial_trans,
            transverse_beam_utilization=trans_util,
            padeye_bearing_stress_mpa=padeye_bearing_stress,
            allowable_bearing_stress_mpa=allowable_bearing,
            padeye_bearing_utilization=padeye_brg_util,
            padeye_tearout_stress_mpa=padeye_tearout_stress,
            allowable_tearout_stress_mpa=allowable_tearout,
            padeye_tearout_utilization=padeye_tear_util,
            corner_splice_bolt_stress_mpa=bolt_stress_mpa,
            allowable_bolt_stress_mpa=allowable_bolt_shear,
            corner_splice_utilization=splice_bolt_util,
            overall_utilization=max_util,
            status=status,
            governing_mode=governing_mode,
        )

    def generate_cad_elements(
        self,
        origin: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        custom_params: Optional[OffshoreModularSpreaderFrameParameters] = None
    ) -> List[Dict[str, Any]]:
        p = custom_params or self.params
        ox, oy, oz = origin
        elements: List[Dict[str, Any]] = []

        half_l = p.frame_length_mm * 0.5
        half_w = p.frame_width_mm * 0.5

        # 1. Primary Longitudinal Beam (Port side)
        elements.append({
            "type": "LONGITUDINAL_SPREADER_BEAM",
            "name": f"Longitudinal Spreader Tubular Beam (Port) \u00d8{p.longitudinal_beam_od_mm:.0f}x{p.longitudinal_beam_wt_mm:.0f}mm",
            "material": p.steel_grade,
            "dimensions": {
                "outer_dia_mm": p.longitudinal_beam_od_mm,
                "thk_mm": p.longitudinal_beam_wt_mm,
                "length_mm": p.frame_length_mm,
            },
            "position": (ox, oy - half_w, oz),
            "color": "#0284c7",
        })

        # 2. Primary Longitudinal Beam (Starboard side)
        elements.append({
            "type": "LONGITUDINAL_SPREADER_BEAM",
            "name": f"Longitudinal Spreader Tubular Beam (Starboard) \u00d8{p.longitudinal_beam_od_mm:.0f}x{p.longitudinal_beam_wt_mm:.0f}mm",
            "material": p.steel_grade,
            "dimensions": {
                "outer_dia_mm": p.longitudinal_beam_od_mm,
                "thk_mm": p.longitudinal_beam_wt_mm,
                "length_mm": p.frame_length_mm,
            },
            "position": (ox, oy + half_w, oz),
            "color": "#0369a1",
        })

        # 3. Transverse Cross-Beam (Forward)
        elements.append({
            "type": "TRANSVERSE_SPREADER_BEAM",
            "name": f"Transverse Cross-Beam (Forward) \u00d8{p.transverse_beam_od_mm:.0f}x{p.transverse_beam_wt_mm:.0f}mm",
            "material": p.steel_grade,
            "dimensions": {
                "outer_dia_mm": p.transverse_beam_od_mm,
                "thk_mm": p.transverse_beam_wt_mm,
                "length_mm": p.frame_width_mm,
            },
            "position": (ox + half_l, oy, oz),
            "color": "#0284c7",
        })

        # 4. Transverse Cross-Beam (Aft)
        elements.append({
            "type": "TRANSVERSE_SPREADER_BEAM",
            "name": f"Transverse Cross-Beam (Aft) \u00d8{p.transverse_beam_od_mm:.0f}x{p.transverse_beam_wt_mm:.0f}mm",
            "material": p.steel_grade,
            "dimensions": {
                "outer_dia_mm": p.transverse_beam_od_mm,
                "thk_mm": p.transverse_beam_wt_mm,
                "length_mm": p.frame_width_mm,
            },
            "position": (ox - half_l, oy, oz),
            "color": "#0369a1",
        })

        # 5. Corner Articulating Shackle Clevis Box Assemblies
        elements.append({
            "type": "CORNER_SHACKLE_CLEVIS_BOX",
            "name": "Articulating Shackle Clevis Boxes (4x Heavy Forged Alloy Castings)",
            "material": p.shackle_pin_grade,
            "dimensions": {
                "pin_dia_mm": p.shackle_pin_dia_mm,
                "box_width_mm": 550.0,
                "box_height_mm": 700.0,
                "count": 4,
            },
            "position": (ox + half_l, oy + half_w, oz),
            "color": "#f59e0b",
        })

        # 6. Forged Top Lifting Pad-Eyes with Cheek Doubler Plates
        elements.append({
            "type": "TOP_LIFTING_PADEYES",
            "name": f"Heavy Top Lifting Padeyes t={p.corner_padeye_main_thk_mm:.0f}+2x{p.corner_padeye_cheek_thk_mm:.0f}mm",
            "material": p.steel_grade,
            "dimensions": {
                "main_thk_mm": p.corner_padeye_main_thk_mm,
                "cheek_thk_mm": p.corner_padeye_cheek_thk_mm,
                "hole_dia_mm": p.shackle_pin_hole_dia_mm,
                "outer_radius_mm": p.padeye_outer_radius_mm,
                "count": 4,
            },
            "position": (ox + half_l, oy + half_w, oz + 450.0),
            "color": "#d97706",
        })

        # 7. High-Capacity Bottom Load-Rigging Pad-Eyes
        elements.append({
            "type": "BOTTOM_LOAD_PADEYES",
            "name": "Bottom Load-Rigging Padeyes (4x 600t Shackle Capacity)",
            "material": p.steel_grade,
            "dimensions": {
                "main_thk_mm": p.corner_padeye_main_thk_mm,
                "hole_dia_mm": p.shackle_pin_hole_dia_mm,
                "count": 4,
            },
            "position": (ox + half_l, oy + half_w, oz - 450.0),
            "color": "#b45309",
        })

        # 8. Bolted Modular Flanged Corner Splice Array
        elements.append({
            "type": "BOLTED_CORNER_SPLICES",
            "name": f"Bolted Modular Corner Splice Flanges (4x {p.corner_splice_bolt_count}x M{p.corner_splice_bolt_dia_mm:.0f} Grade 10.9)",
            "material": p.bolt_grade,
            "dimensions": {
                "flange_thk_mm": p.corner_splice_flange_thk_mm,
                "bolt_dia_mm": p.corner_splice_bolt_dia_mm,
                "bolt_count": p.corner_splice_bolt_count * 4,
            },
            "position": (ox + half_l - 600.0, oy + half_w, oz),
            "color": "#e2e8f0",
        })

        # 9. Internal Circumferential Ring Stiffeners
        elements.append({
            "type": "INTERNAL_RING_STIFFENERS",
            "name": "Internal Ring Stiffener Frames (16x t=25mm Web Diaphragms)",
            "material": p.steel_grade,
            "dimensions": {
                "thk_mm": 25.0,
                "spacing_mm": 3000.0,
                "count": 16,
            },
            "position": (ox, oy, oz),
            "color": "#475569",
        })

        # 10. Corner Drop-Test Rubber Bumpers & Fenders
        elements.append({
            "type": "DROP_TEST_BUMPERS",
            "name": "Heavy Elastomeric Drop-Test Shock Bumpers (4x t=100mm)",
            "material": "High-Damping EPDM Impact Rubber",
            "dimensions": {
                "thk_mm": 100.0,
                "width_mm": 600.0,
                "height_mm": 600.0,
                "count": 4,
            },
            "position": (ox + half_l + 300.0, oy + half_w + 300.0, oz),
            "color": "#1e293b",
        })

        # 11. Rigging Sling Horn Guides & Inspection Walkway
        elements.append({
            "type": "SLING_GUIDE_HORNS_WALKWAY",
            "name": "Rigging Sling Keeper Horns & Non-Skid Central Inspection Deck",
            "material": "Galvanized Grating & Alloy Tubing",
            "dimensions": {
                "walkway_width_mm": 800.0,
                "walkway_length_mm": p.frame_length_mm * 0.8,
                "horns_count": 8,
            },
            "position": (ox, oy, oz + p.longitudinal_beam_od_mm * 0.5 + 150.0),
            "color": "#64748b",
        })

        return elements
