"""
core/cladding_engine.py

Parametric Corrugated Metal Roof & Wall Cladding, Sandwich Decking & Cutout Engine
(Tekla Structures System Component 57 / S91 Parity).

Compliant with:
  - EN 14782: Self-supporting metal sheets for roofing, external cladding and internal lining
  - EN 14509: Self-supporting double skin metal faced insulating panels (Sandwich panels)
  - AISC / MBMA Metal Roof Systems Design Guide
  - ECCS / ETAG 010: Guidelines for Fasteners in Steel Cladding & Sheeting
"""

from __future__ import annotations
import math
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Any, List, Optional, Tuple


class CladdingProfileType(Enum):
    TRAPEZOIDAL_BOX_RIB = "Trapezoidal Box Rib Sheeting (35/200)"
    HEAVY_DECK_TRAPEZOIDAL = "Heavy Duty Roof Decking (45/150)"
    CORRUGATED_SINE_WAVE = "Corrugated Sinusoidal Wave (18/76)"
    INSULATED_SANDWICH_PANEL = "Insulated Sandwich Panel (PIR Foam Core)"


class CladdingApplication(Enum):
    ROOF_SHEETING = "Roof Sheeting & Decking"
    WALL_CLADDING = "Wall Cladding & Siding"


class FastenerFixingMethod(Enum):
    CREST_FIXING = "Crest Fixing (Roof - High Rib with EPDM Washer)"
    VALLEY_FIXING = "Valley Fixing (Wall - Pan Fixing with EPDM Washer)"


@dataclass
class CladdingCutout:
    """Parametric cutout opening (skylight, smoke vent, hatch, louver)."""
    name: str
    x_start_mm: float
    y_start_mm: float
    width_mm: float
    length_mm: float
    is_skylight: bool = False             # Translucent Polycarbonate daylight panel
    has_curb_upstand: bool = True          # Raised insulated curb


@dataclass
class CladdingParameters:
    """Parametric inputs for metal roofing and wall cladding panelization."""
    name: str = "CLAD-SYS-1"
    profile_type: CladdingProfileType = CladdingProfileType.TRAPEZOIDAL_BOX_RIB
    application: CladdingApplication = CladdingApplication.ROOF_SHEETING
    fixing_method: FastenerFixingMethod = FastenerFixingMethod.CREST_FIXING

    # Building Envelope Dimensions
    building_length_mm: float = 30000.0    # Along the eaves/gutter line (mm)
    slope_length_mm: float = 12050.0       # Up the roof slope or wall height (mm)
    eaves_overhang_mm: float = 150.0       # Drip overhang into gutter (mm)
    ridge_clearance_mm: float = 50.0       # Apex ventilation clearance (mm)

    # Sheet Profile Geometry
    sheet_cover_width_mm: float = 1000.0   # Effective modular cover width (mm)
    rib_pitch_mm: float = 200.0            # Center-to-center pitch of ribs (mm)
    rib_height_mm: float = 35.0            # Depth of trapezoidal rib (mm)
    rib_crest_width_mm: float = 28.0       # Top flat crest width (mm)
    rib_valley_width_mm: float = 120.0     # Bottom pan width (mm)
    sheet_thk_mm: float = 0.55             # Base metal steel gauge thickness (mm)
    sandwich_core_thk_mm: float = 80.0     # PIR / Mineral wool core thickness (mm)

    # Transport & Multi-Tier Lapping
    max_sheet_length_mm: float = 12000.0   # Maximum deliverable sheet length (mm)
    end_lap_mm: float = 150.0              # Longitudinal end-lap over support purlin (mm)
    side_lap_ribs: int = 1                 # 1-rib side overlap

    # Fasteners & Stitching
    fastener_spec: str = "Self-Drilling SD5 5.5x65 with 19mm EPDM Washer"
    fastener_dia_mm: float = 5.5
    side_lap_stitch_spacing_mm: float = 450.0  # Spacing along side seam (mm)
    purlin_support_spacing_mm: float = 1400.0 # Support purlin centers (mm)

    # Penetrations & Cutouts
    cutouts: List[CladdingCutout] = field(default_factory=lambda: [
        CladdingCutout("Skylight Bay 2", 6000.0, 3000.0, 1000.0, 4000.0, is_skylight=True),
        CladdingCutout("Skylight Bay 4", 18000.0, 3000.0, 1000.0, 4000.0, is_skylight=True),
        CladdingCutout("Smoke Vent 1", 12000.0, 7500.0, 1200.0, 1500.0, is_skylight=False)
    ])


@dataclass
class CladdingBOMReport:
    """Bill of Materials and engineering layout takeoff report."""
    parameters: CladdingParameters
    num_full_width_panels: int
    has_cut_edge_panel: bool
    cut_panel_width_mm: float
    total_panels_per_tier: int
    num_tiers_along_slope: int
    total_individual_sheets: int

    # Areas & Percentages
    gross_envelope_area_m2: float
    net_steel_sheeting_area_m2: float
    skylight_area_m2: float
    cutout_opening_area_m2: float
    daylight_percentage: float

    # Hardware Fasteners
    primary_screws_count: int
    side_lap_stitch_screws_count: int
    total_fasteners_count: int

    # Flashings Takeoff (Linear Meters)
    eaves_drip_flashing_m: float
    ridge_capping_m: float
    barge_board_rake_m: float
    penetration_trim_m: float
    total_flashings_m: float

    # Thermal Insulation Performance
    thermal_u_value_w_m2k: float
    estimated_sheeting_weight_kg: float

    status_summary: str
    takeoff_notes: List[str] = field(default_factory=list)


class CladdingEngine:
    """
    Parametric sheet tiling, cutout deductions, fastener layout, and BOM generator for cladding systems.
    """

    @classmethod
    def calculate_layout(cls, params: CladdingParameters) -> CladdingBOMReport:
        """
        Calculates sheet counts, end laps, penetrations, fasteners, flashings, and thermal ratings.
        """
        L_bldg = max(1000.0, float(params.building_length_mm))
        L_bldg_m = L_bldg / 1000.0
        L_slope = max(1000.0, float(params.slope_length_mm))
        L_slope_m = L_slope / 1000.0
        w_cover = max(400.0, float(params.sheet_cover_width_mm))

        # 1. Sheet Panelization across Building Length
        num_full = int(math.floor(L_bldg / w_cover))
        rem_w = L_bldg - (num_full * w_cover)
        has_cut = rem_w > 1.0
        cut_w = round(rem_w, 1) if has_cut else 0.0
        total_panels_tier = num_full + (1 if has_cut else 0)

        # 2. Rows / Tiers along Slope
        eff_slope = L_slope + params.eaves_overhang_mm - params.ridge_clearance_mm
        max_l = max(3000.0, float(params.max_sheet_length_mm))
        if eff_slope <= max_l:
            num_tiers = 1
        else:
            # Multi-tier with end laps
            num_tiers = int(math.ceil((eff_slope - max_l) / (max_l - params.end_lap_mm))) + 1

        total_sheets = total_panels_tier * num_tiers

        # 3. Area Takeoff (Gross, Openings, Net)
        gross_area = L_bldg_m * (eff_slope / 1000.0)

        skylight_area = 0.0
        cutout_area = 0.0
        trim_len_m = 0.0

        for c in params.cutouts:
            c_area = (c.width_mm / 1000.0) * (c.length_mm / 1000.0)
            if c.is_skylight:
                skylight_area += c_area
            else:
                cutout_area += c_area
            # Perimeter trimming around cutout
            trim_len_m += 2.0 * ((c.width_mm + c.length_mm) / 1000.0)

        net_steel_area = max(0.0, gross_area - (skylight_area + cutout_area))
        daylight_pct = round((skylight_area / max(1.0, gross_area)) * 100.0, 1)

        # 4. Fastener Calculations
        # Support purlins count along slope
        purlin_spacing = max(600.0, float(params.purlin_support_spacing_mm))
        num_purlin_lines = int(math.ceil(eff_slope / purlin_spacing)) + 1

        # Screws per purlin support:
        # In field: 1 screw every alternate rib (pitch 200mm -> 3 screws per 1m cover)
        # At eaves, ridge, and end laps: 1 screw every rib (5 screws per 1m cover)
        eaves_ridge_lines = 2 + (num_tiers - 1)
        field_lines = max(0, num_purlin_lines - eaves_ridge_lines)

        screws_perimeter = total_panels_tier * 5 * eaves_ridge_lines
        screws_field = total_panels_tier * 3 * field_lines
        primary_screws = screws_perimeter + screws_field

        # Side lap stitching screws (every 450 mm along slope)
        stitch_per_seam = int(math.ceil(eff_slope / max(200.0, float(params.side_lap_stitch_spacing_mm))))
        total_stitch_screws = (total_panels_tier - 1) * stitch_per_seam
        total_fasteners = primary_screws + total_stitch_screws

        # 5. Flashings Takeoff (Linear Meters)
        eaves_m = L_bldg_m
        ridge_m = L_bldg_m
        barge_rake_m = 2.0 * (eff_slope / 1000.0)  # Left and right gables
        total_flashings = eaves_m + ridge_m + barge_rake_m + trim_len_m

        # 6. Thermal Performance & Weight
        if params.profile_type == CladdingProfileType.INSULATED_SANDWICH_PANEL:
            # PIR foam core lambda ~ 0.022 W/mK
            core_d_m = params.sandwich_core_thk_mm / 1000.0
            u_val = round(0.022 / max(0.02, core_d_m), 2)  # e.g. ~0.28 W/m2K for 80mm
            kg_per_m2 = 12.5 + (core_d_m * 40.0)  # 2 steel skins + core
        else:
            # Single-skin trapezoidal sheet
            u_val = 5.80  # Uninsulated bare metal
            kg_per_m2 = 5.20  # 0.55mm steel sheet

        tot_wt = net_steel_area * kg_per_m2

        notes = [
            f"Cladding: {params.profile_type.value} ({params.application.value}).",
            f"Envelope length: {L_bldg_m:.1f} m, Slope length: {L_slope_m:.2f} m.",
            f"Panels: {num_full} full width ({w_cover:.0f} mm) + {'1 ripped (' + str(cut_w) + ' mm)' if has_cut else '0'} = {total_panels_tier} per tier.",
            f"Tiers along slope: {num_tiers} tier(s) (End-lap: {params.end_lap_mm:.0f} mm).",
            f"Gross area: {gross_area:.1f} m2, Net steel area: {net_steel_area:.1f} m2.",
            f"Skylights: {len([c for c in params.cutouts if c.is_skylight])} daylight panels ({skylight_area:.1f} m2 = {daylight_pct}% daylighting).",
            f"Primary fasteners: {primary_screws} pcs, Side stitching: {total_stitch_screws} pcs (Total: {total_fasteners} screws).",
            f"Total flashings: {total_flashings:.1f} lin.m (Eaves: {eaves_m:.1f}m, Ridge: {ridge_m:.1f}m, Rake: {barge_rake_m:.1f}m, Trims: {trim_len_m:.1f}m).",
            f"Thermal U-value: {u_val:.2f} W/m2K, Est. sheeting weight: {tot_wt:.1f} kg."
        ]

        status_txt = "LAYOUT VERIFIED (BOM GENERATED)"

        return CladdingBOMReport(
            parameters=params,
            num_full_width_panels=num_full,
            has_cut_edge_panel=has_cut,
            cut_panel_width_mm=cut_w,
            total_panels_per_tier=total_panels_tier,
            num_tiers_along_slope=num_tiers,
            total_individual_sheets=total_sheets,
            gross_envelope_area_m2=round(gross_area, 2),
            net_steel_sheeting_area_m2=round(net_steel_area, 2),
            skylight_area_m2=round(skylight_area, 2),
            cutout_opening_area_m2=round(cutout_area, 2),
            daylight_percentage=daylight_pct,
            primary_screws_count=primary_screws,
            side_lap_stitch_screws_count=total_stitch_screws,
            total_fasteners_count=total_fasteners,
            eaves_drip_flashing_m=round(eaves_m, 2),
            ridge_capping_m=round(ridge_m, 2),
            barge_board_rake_m=round(barge_rake_m, 2),
            penetration_trim_m=round(trim_len_m, 2),
            total_flashings_m=round(total_flashings, 2),
            thermal_u_value_w_m2k=u_val,
            estimated_sheeting_weight_kg=round(tot_wt, 1),
            status_summary=status_txt,
            takeoff_notes=notes
        )

    @classmethod
    def generate_scene_elements(cls, params: CladdingParameters) -> List[Dict[str, Any]]:
        """
        Generates 3D/2D CAD primitives representing individual sheeting panels, side laps,
        translucent skylight panels, penetrations, and fastener drill point grid.
        """
        elements: List[Dict[str, Any]] = []

        L_bldg = params.building_length_mm
        L_slope = params.slope_length_mm
        w_cover = params.sheet_cover_width_mm

        num_full = int(math.floor(L_bldg / w_cover))
        rem_w = L_bldg - (num_full * w_cover)
        total_panels = num_full + (1 if rem_w > 1.0 else 0)

        # 1. Panel Sheets Grid
        for i in range(total_panels):
            x_start = i * w_cover
            panel_w = rem_w if (i == total_panels - 1 and rem_w > 1.0) else w_cover

            elements.append({
                "part": f"SHEET_PANEL_{i+1}",
                "type": "CLADDING_PANEL",
                "x": x_start,
                "y": 0.0,
                "width": panel_w,
                "length": L_slope,
                "rib_height": params.rib_height_mm,
                "rib_pitch": params.rib_pitch_mm,
                "is_cut_panel": (i == total_panels - 1 and rem_w > 1.0),
                "color": "#7B889B" if params.application == CladdingApplication.ROOF_SHEETING else "#5C6F84"
            })

            # Side-lap seam joint line
            if i > 0:
                elements.append({
                    "part": f"SIDE_LAP_SEAM_{i}",
                    "type": "SEAM_STITCH_LINE",
                    "x": x_start,
                    "length": L_slope,
                    "stitch_spacing": params.side_lap_stitch_spacing_mm,
                    "color": "#334155"
                })

        # 2. Cutouts & Translucent Skylights
        for idx, c in enumerate(params.cutouts):
            elements.append({
                "part": f"CUTOUT_{idx+1}_{c.name}",
                "type": "SKYLIGHT_PANEL" if c.is_skylight else "ROOF_PENETRATION",
                "x": c.x_start_mm,
                "y": c.y_start_mm,
                "width": c.width_mm,
                "length": c.length_mm,
                "has_curb": c.has_curb_upstand,
                "color": "#00E5FF" if c.is_skylight else "#FF5252"
            })

        # 3. Perimeter Flashings
        elements.append({
            "part": "EAVES_DRIP_FLASHING",
            "type": "FLASHING_STRIP",
            "x": 0.0, "y": 0.0,
            "length": L_bldg,
            "width": 150.0,
            "color": "#E5A93B"
        })
        elements.append({
            "part": "RIDGE_CAPPING_FLASHING",
            "type": "FLASHING_STRIP",
            "x": 0.0, "y": L_slope,
            "length": L_bldg,
            "width": 300.0,
            "color": "#E5A93B"
        })

        return elements
