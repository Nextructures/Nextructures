"""
core/quay_wall_tieback_waling_engine.py

Design and 3D modeling engine for Marine Harbor Quay Wall Heavy Tie-Back Anchor Wall
& Deadman Sheet Pile Waling System (Tekla Macro S58).
Compliant with BS 6349, EN 1993-5 (Sheet Piling), EAU 2020, and PIANC MarCom.
"""

import math
from dataclasses import dataclass
from enum import Enum
from typing import List, Dict, Any, Tuple, Optional


class WalingProfileType(str, Enum):
    TWIN_CHANNEL_UPN = "TWIN_CHANNEL_UPN"               # 2x UPN channel waling girders (back-to-back with gap)
    TWIN_IBEAM_HEB = "TWIN_IBEAM_HEB"                   # 2x HEB I-beam heavy waling girders
    FABRICATED_BOX_WALE = "FABRICATED_BOX_WALE"         # Heavy fabricated box waling beam


@dataclass
class QuayWallTiebackWalingParameters:
    """Design parameters for Harbor Quay Wall Tie-Back & Waling System (Macro S58)."""
    waling_type: WalingProfileType = WalingProfileType.TWIN_CHANNEL_UPN
    steel_grade: str = "S355GP (fy=355 MPa)"
    steel_yield_mpa: float = 355.0
    tie_steel_grade: str = "Macalloy 500 / SAS 670 (fy=650 MPa)"
    tie_yield_mpa: float = 650.0

    # Quay Wall Geometry
    quay_wall_height_m: float = 16.0                    # Front quay wall retained soil height (m)
    sheet_pile_depth_m: float = 22.0                    # Total sheet pile embedment length (m)
    waling_elevation_m: float = 2.5                     # Waling level below quay deck level (+0.00m)
    quay_segment_length_m: float = 12.0                 # Longitudinal harbor berth segment modeled (m)

    # Tie-Back Anchor Rod System (EN 1993-5 / EAU 2020)
    tie_rod_diameter_mm: float = 95.0                   # High-strength upset thread tie-rod bar OD (mm)
    tie_rod_spacing_m: float = 3.0                      # Longitudinal spacing between tie-rod anchor lines (m)
    tie_rod_length_m: float = 24.0                      # Total anchor tie-rod length to deadman wall (m)
    inclination_angle_deg: float = 3.0                  # Downward inclination angle of tie-rod (deg)
    has_articulated_ball_hinge: bool = True             # Spherical washer / ball-and-socket nut hinge

    # Front Waling Beam Configuration
    waling_profile: str = "2x UPN400"                   # Channel size
    waling_channel_depth_mm: float = 400.0              # Channel web height (mm)
    waling_channel_flange_mm: float = 110.0             # Channel flange width (mm)
    waling_channel_web_thk_mm: float = 14.0             # Channel web thickness (mm)
    waling_channel_flange_thk_mm: float = 18.0          # Channel flange thickness (mm)
    waling_clear_gap_mm: float = 140.0                  # Gap between channels for tie-rod clearance (mm)
    anchor_plate_length_mm: float = 450.0               # Anchor bearing plate length (mm)
    anchor_plate_width_mm: float = 450.0                # Anchor bearing plate width (mm)
    anchor_plate_thk_mm: float = 50.0                   # Anchor plate thickness (mm)

    # Rear Deadman Anchor Wall
    deadman_wall_height_m: float = 4.5                  # Vertical height of rear anchor sheet pile / concrete block (m)
    deadman_distance_m: float = 24.0                    # Distance from front quay wall to deadman wall (m)

    # Soil & Hydraulic Factored Loads (BS 6349 / EAU 2020)
    factored_tie_force_kn: float = 1250.0               # Ultimate factored tensile anchor pull force TEd (kN)
    soil_active_pressure_kpa: float = 75.0              # Active earth + surcharge pressure at waling level (kPa)
    deadman_passive_cap_kn: float = 2100.0              # Characteristic passive soil resistance at deadman (kN)


@dataclass
class QuayWallTiebackWalingReport:
    """Calculated engineering checks and capacity ratios for Macro S58."""
    tie_rod_tension_stress_mpa: float
    allowable_tie_stress_mpa: float
    tie_rod_tension_utilization: float

    waling_bending_moment_knm: float
    waling_bending_stress_mpa: float
    allowable_waling_stress_mpa: float
    waling_bending_utilization: float

    waling_shear_stress_mpa: float
    allowable_waling_shear_mpa: float
    waling_shear_utilization: float

    anchor_plate_bearing_stress_mpa: float
    allowable_plate_bearing_mpa: float
    plate_bearing_utilization: float

    deadman_passive_fos: float
    deadman_capacity_utilization: float

    corrosion_sacrifice_mm: float

    is_adequate: bool
    status_summary: str


class QuayWallTiebackWalingEngine:
    """
    Marine Harbor Quay Wall Heavy Tie-Back Anchor Wall & Waling System (Tekla Macro S58).
    Calculates tie-rod tensile capacity, twin waling channel flexure & shear between anchors,
    anchor bearing plate stress, and rear deadman passive earth resistance factor of safety.
    """

    def __init__(self, params: Optional[QuayWallTiebackWalingParameters] = None):
        self.params = params or QuayWallTiebackWalingParameters()

    def calculate(self, params: Optional[QuayWallTiebackWalingParameters] = None) -> QuayWallTiebackWalingReport:
        p = params or self.params
        t_ed_n = p.factored_tie_force_kn * 1000.0

        # 1. High-Strength Tie-Rod Tensile Capacity (EN 1993-5 Section 5.6)
        # Marine corrosion deduction: 3.0mm on radius -> diameter reduction 6.0mm
        d_net_mm = max(p.tie_rod_diameter_mm - 6.0, 20.0)
        a_core_mm2 = (math.pi / 4.0) * (d_net_mm ** 2)
        sigma_tie_mpa = t_ed_n / max(a_core_mm2, 1.0)
        gamma_m2 = 1.25  # EN 1993-5 tie-rod material factor
        allow_tie_stress = p.tie_yield_mpa / gamma_m2
        tie_util = sigma_tie_mpa / max(allow_tie_stress, 1.0)

        # 2. Twin Waling Channel Girder Bending & Shear (EN 1993-5 / EAU 2020)
        # Uniform line load along waling: q_wale = T_Ed / spacing
        q_wale_kn_m = p.factored_tie_force_kn / max(p.tie_rod_spacing_m, 0.5)
        # Bending moment between tie-rod supports: M_Ed = q * L^2 / 10
        m_wale_knm = (q_wale_kn_m * (p.tie_rod_spacing_m ** 2)) / 10.0
        m_wale_nmm = m_wale_knm * 1e6

        # Plastic/elastic section modulus of 2x channels about strong axis
        h_ch = p.waling_channel_depth_mm
        b_ch = p.waling_channel_flange_mm
        tw = p.waling_channel_web_thk_mm
        tf = p.waling_channel_flange_thk_mm
        i_single_mm4 = (tw * (h_ch ** 3) / 12.0) + 2.0 * (b_ch * tf * ((h_ch * 0.5) ** 2))
        i_twin_mm4 = 2.0 * i_single_mm4
        z_twin_mm3 = i_twin_mm4 / (h_ch * 0.5)

        sigma_wale_mpa = m_wale_nmm / max(z_twin_mm3, 1.0)
        allow_wale_stress = p.steel_yield_mpa / 1.10
        wale_bending_util = sigma_wale_mpa / max(allow_wale_stress, 1.0)

        # Waling Shear Stress at Anchor Support
        v_wale_n = (q_wale_kn_m * 1000.0 * p.tie_rod_spacing_m) * 0.5
        a_shear_twin_mm2 = 2.0 * (h_ch * tw)
        tau_wale_mpa = v_wale_n / max(a_shear_twin_mm2, 1.0)
        allow_wale_shear = (p.steel_yield_mpa / math.sqrt(3.0)) / 1.10
        wale_shear_util = tau_wale_mpa / max(allow_wale_shear, 1.0)

        # 3. Anchor Bearing Plate Contact Stress on Channels
        # Bearing contact area on 2 channel flanges
        a_plate_contact_mm2 = 2.0 * (p.anchor_plate_length_mm * b_ch)
        sigma_plate_brg_mpa = t_ed_n / max(a_plate_contact_mm2, 1.0)
        allow_plate_brg = (1.5 * p.steel_yield_mpa) / 1.15
        plate_brg_util = sigma_plate_brg_mpa / max(allow_plate_brg, 1.0)

        # 4. Rear Deadman Anchor Wall Passive Resistance (EAU 2020)
        deadman_fos = p.deadman_passive_cap_kn / max(p.factored_tie_force_kn, 1.0)
        deadman_util = 1.50 / max(deadman_fos, 0.01)  # 1.50 is code required minimum FOS

        is_adequate = (
            tie_util <= 1.0 and
            wale_bending_util <= 1.0 and
            wale_shear_util <= 1.0 and
            plate_brg_util <= 1.0 and
            deadman_fos >= 1.50
        )

        status = (
            f"Quay Wall S58 Status: Tie Stress={sigma_tie_mpa:.1f}MPa (util={tie_util:.2f}), "
            f"Waling Bending={sigma_wale_mpa:.1f}MPa (util={wale_bending_util:.2f}), "
            f"Deadman FOS={deadman_fos:.2f} (min 1.50, util={deadman_util:.2f}) -> {'ADEQUATE' if is_adequate else 'REVIEW NEEDED'}"
        )

        return QuayWallTiebackWalingReport(
            tie_rod_tension_stress_mpa=round(sigma_tie_mpa, 2),
            allowable_tie_stress_mpa=round(allow_tie_stress, 2),
            tie_rod_tension_utilization=round(tie_util, 3),
            waling_bending_moment_knm=round(m_wale_knm, 1),
            waling_bending_stress_mpa=round(sigma_wale_mpa, 2),
            allowable_waling_stress_mpa=round(allow_wale_stress, 2),
            waling_bending_utilization=round(wale_bending_util, 3),
            waling_shear_stress_mpa=round(tau_wale_mpa, 2),
            allowable_waling_shear_mpa=round(allow_wale_shear, 2),
            waling_shear_utilization=round(wale_shear_util, 3),
            anchor_plate_bearing_stress_mpa=round(sigma_plate_brg_mpa, 2),
            allowable_plate_bearing_mpa=round(allow_plate_brg, 2),
            plate_bearing_utilization=round(plate_brg_util, 3),
            deadman_passive_fos=round(deadman_fos, 2),
            deadman_capacity_utilization=round(deadman_util, 3),
            corrosion_sacrifice_mm=3.0,
            is_adequate=is_adequate,
            status_summary=status,
        )

    def generate_cad_elements(
        self,
        origin: Any = (0.0, 0.0, 0.0),
        params: Optional[QuayWallTiebackWalingParameters] = None
    ) -> List[Dict[str, Any]]:
        """Generates 3D CAD parametric geometry elements for the harbor quay wall tie-back system."""
        if isinstance(origin, QuayWallTiebackWalingParameters):
            params = origin
            origin = (0.0, 0.0, 0.0)
        p = params or self.params
        ox, oy, oz = origin
        elements: List[Dict[str, Any]] = []

        seg_len_mm = p.quay_segment_length_m * 1000.0
        waling_z = oz - (p.waling_elevation_m * 1000.0)

        # 1. Front Steel Sheet Pile Retaining Wall Segment
        elements.append({
            "name": "Front Sheet Pile Quay Wall",
            "type": "SHEET_PILE_WALL",
            "origin": [ox, oy - seg_len_mm * 0.5, oz - p.sheet_pile_depth_m * 1000.0],
            "dimensions": [500.0, seg_len_mm, p.sheet_pile_depth_m * 1000.0],
            "material": "S355GP Interlocking Sheet Piles (AZ36)",
            "color": "#475569",  # Slate Gray Sheet Piles
            "description": f"Front maritime combi/sheet pile wall H={p.sheet_pile_depth_m:.1f}m",
        })

        # 2. Continuous Front Twin Channel Waling Girders (Upper & Lower Channels)
        gap = p.waling_clear_gap_mm
        elements.append({
            "name": "Continuous Twin Waling Channels",
            "type": "TWIN_WALING_GIRDERS",
            "profile": p.waling_profile,
            "positions": [
                [ox + 150.0, oy - seg_len_mm * 0.5, waling_z - (gap * 0.5 + p.waling_channel_depth_mm * 0.5)],
                [ox + 150.0, oy - seg_len_mm * 0.5, waling_z + (gap * 0.5 + p.waling_channel_depth_mm * 0.5)],
            ],
            "length": seg_len_mm,
            "dimensions": [p.waling_channel_flange_mm, seg_len_mm, p.waling_channel_depth_mm],
            "material": p.steel_grade,
            "color": "#0284c7",  # Structural Blue Channels
            "description": f"Twin {p.waling_profile} horizontal waling beams with {gap:.0f}mm tie clearance",
        })

        # 3. Waling Intermediate Web Spacer Blocks
        spacer_count = int(seg_len_mm / 1500.0)
        spacer_positions = []
        for i in range(spacer_count + 1):
            sy = oy - seg_len_mm * 0.5 + i * 1500.0
            spacer_positions.append([ox + 150.0, sy, waling_z])

        elements.append({
            "name": "Waling Spacer Diaphragms",
            "type": "SPACER_BLOCKS_ARRAY",
            "positions": spacer_positions,
            "dimensions": [p.waling_channel_flange_mm, 20.0, gap],
            "material": p.steel_grade,
            "color": "#334155",
            "description": "Welded internal spacing plates maintaining waling gap alignment",
        })

        # 4. High-Strength Articulated Tie-Rod Anchor Bars (Array along quay)
        tie_count = int(seg_len_mm / (p.tie_rod_spacing_m * 1000.0))
        rod_elements = []
        plate_positions = []
        deadman_x = ox + (p.deadman_distance_m * 1000.0)

        for i in range(tie_count):
            ty = oy - seg_len_mm * 0.5 + (i + 0.5) * (p.tie_rod_spacing_m * 1000.0)
            rod_elements.append({
                "start": [ox + 150.0, ty, waling_z],
                "end": [deadman_x, ty, waling_z - (p.deadman_distance_m * 1000.0) * math.tan(math.radians(p.inclination_angle_deg))],
            })
            plate_positions.append([ox + 150.0 + p.waling_channel_flange_mm, ty, waling_z])

        elements.append({
            "name": "High-Strength Tie-Rod Bars",
            "type": "TIE_RODS_ARRAY",
            "rods": rod_elements,
            "diameter": p.tie_rod_diameter_mm,
            "material": p.tie_steel_grade,
            "color": "#ef4444",  # High-Tensile Red Tie-Rods
            "description": f"{len(rod_elements)}x High-strength articulated tie-rods \u00d8{p.tie_rod_diameter_mm:.0f}mm L={p.tie_rod_length_m:.1f}m",
        })

        # 5. Heavy Forged Bearing Anchor Plates with Spherical Hinges
        elements.append({
            "name": "Front Spherical Hinge Anchor Plates",
            "type": "ANCHOR_PLATES_ARRAY",
            "positions": plate_positions,
            "dimensions": [p.anchor_plate_thk_mm, p.anchor_plate_length_mm, p.anchor_plate_width_mm],
            "material": "Forged S420ML with Spherical Washer",
            "color": "#eab308",  # Amber Anchor Plates
            "description": f"{len(plate_positions)}x Articulated spherical bearing plates {p.anchor_plate_length_mm:.0f}x{p.anchor_plate_width_mm:.0f}x{p.anchor_plate_thk_mm:.0f}mm",
        })

        # 6. Central Turnbuckle Length-Adjustment Sleeves
        turnbuckle_positions = []
        for rod in rod_elements:
            mx = (rod["start"][0] + rod["end"][0]) * 0.5
            my = rod["start"][1]
            mz = (rod["start"][2] + rod["end"][2]) * 0.5
            turnbuckle_positions.append([mx, my, mz])

        elements.append({
            "name": "Forged Turnbuckle Adjusters",
            "type": "TURNBUCKLE_SLEEVES",
            "positions": turnbuckle_positions,
            "dimensions": [600.0, p.tie_rod_diameter_mm * 1.6, p.tie_rod_diameter_mm * 1.6],
            "material": "Forged Alloy Macalloy Sleeves",
            "color": "#f97316",  # Orange Turnbuckles
            "description": "Threaded turnbuckle sleeves providing pretensioning and alignment adjustment",
        })

        # 7. Rear Deadman Anchor Wall (Sheet Piles / Concrete Block)
        elements.append({
            "name": "Rear Deadman Anchor Wall",
            "type": "DEADMAN_WALL",
            "origin": [deadman_x, oy - seg_len_mm * 0.5, waling_z - (p.deadman_wall_height_m * 1000.0 * 0.5)],
            "dimensions": [400.0, seg_len_mm, p.deadman_wall_height_m * 1000.0],
            "material": "S355GP Deadman Anchor Sheet Piling",
            "color": "#64748b",  # Steel Anchor Wall
            "description": f"Rear continuous deadman anchor wall H={p.deadman_wall_height_m:.1f}m (Passive cap {p.deadman_passive_cap_kn:.0f}kN)",
        })

        # 8. Rear Deadman Continuous Waling Beam
        elements.append({
            "name": "Rear Deadman Waling Beam",
            "type": "REAR_WALING",
            "origin": [deadman_x - 200.0, oy - seg_len_mm * 0.5, waling_z],
            "dimensions": [p.waling_channel_flange_mm, seg_len_mm, p.waling_channel_depth_mm * 2.0],
            "material": p.steel_grade,
            "color": "#0284c7",
            "description": "Continuous waling girder distributing anchor tension to deadman sheet piles",
        })

        # 9. Rear Anchor Plates with Double Locking Nuts
        rear_plates = []
        for rod in rod_elements:
            rear_plates.append([deadman_x, rod["start"][1], waling_z])

        elements.append({
            "name": "Rear Locking Anchor Plates",
            "type": "REAR_LOCK_PLATES",
            "positions": rear_plates,
            "dimensions": [50.0, p.anchor_plate_length_mm, p.anchor_plate_width_mm],
            "material": "S355 Heavy Plate & Grade 8.8 Nuts",
            "color": "#cbd5e1",
            "description": "Rear anchor bearing plates with spherical nuts and lock washers",
        })

        # 10. Front Waling Bracket Support Corbel Cleats
        elements.append({
            "name": "Waling Bracket Corbel Supports",
            "type": "CORBEL_BRACKETS",
            "positions": plate_positions,
            "dimensions": [250.0, 30.0, 350.0],
            "material": p.steel_grade,
            "color": "#334155",
            "description": "Under-waling shelf angle brackets supporting deadweight of waling beams",
        })

        return elements
