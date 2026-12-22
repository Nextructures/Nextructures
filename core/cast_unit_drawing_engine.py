"""core/cast_unit_drawing_engine.py
Tekla Structures 2022 Automated Cast Unit Drawing (Type C) Engine.
Implements 3-view projections (Front, Top, Bottom) with automated 2-tier associative dimensioning,
embed / hardware dimensioning, rebar mass takeoff, and crane lifting COG calculations.
Strictly adheres to Zero-Emoji Policy.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Tuple
import math

@dataclass
class CastUnitDrawingSettings:
    """Settings and dimensioning layout rules for Cast Unit Drawings."""
    sheet_size: str = "A1"             # "A1", "A2", "A3", "A4"
    drawing_scale: str = "1:20"        # "1:10", "1:20", "1:25", "1:50"
    include_front_view: bool = True
    include_top_view: bool = True
    include_bottom_view: bool = True
    dimension_outer_bounds: bool = True
    dimension_recesses: bool = True
    dimension_embeds: bool = True
    dimension_rebars: bool = True
    dim_text_height: float = 3.5       # mm
    view_margin: float = 50.0          # mm
    concrete_density: float = 2450.0   # kg/m3

class CastUnitDrawingEngine:
    """Generates 2D automated drawings for precast concrete cast units."""

    def __init__(self):
        self._scale_factors = {
            "1:10": 0.1,
            "1:20": 0.05,
            "1:25": 0.04,
            "1:50": 0.02,
            "1:100": 0.01,
        }

    def generate_cast_unit_drawing(
        self,
        cast_unit_data: Dict[str, Any],
        settings: Optional[CastUnitDrawingSettings] = None
    ) -> Dict[str, Any]:
        """Produces 2D views, dimension lines, BOM schedules, and COG for a precast cast unit."""
        s = settings or CastUnitDrawingSettings()
        scale = self._scale_factors.get(s.drawing_scale, 0.05)
        
        mark = cast_unit_data.get("mark", "[CU-1]")
        name = cast_unit_data.get("name", "Precast Concrete Unit")
        grade = cast_unit_data.get("concrete_grade", "C35/45")
        bounds = cast_unit_data.get("bounds", (0.0, 0.0, 0.0, 6000.0, 400.0, 500.0))
        # bounds: (min_x, min_y, min_z, max_x, max_y, max_z)
        length = bounds[3] - bounds[0]
        width = bounds[4] - bounds[1]
        depth = bounds[5] - bounds[2]
        
        # Volume & Concrete Weight
        vol_m3 = (length * width * depth) / 1e9
        concrete_wt = vol_m3 * s.concrete_density
        
        # Embedded Steel Parts (from Macro 100, Macro 82, lifting loops)
        embeds = cast_unit_data.get("embeds", [])
        embed_total_wt = sum(e.get("weight_kg", 0.0) for e in embeds)
        
        # Rebars (from RebarSets or cages)
        rebars = cast_unit_data.get("rebars", [])
        rebar_total_wt = sum(r.get("weight_kg", 0.0) for r in rebars)
        
        gross_weight = concrete_wt + embed_total_wt + rebar_total_wt
        
        # Calculate Center of Gravity (COG)
        cog_x = (bounds[0] + bounds[3]) / 2.0
        cog_y = (bounds[1] + bounds[4]) / 2.0
        cog_z = (bounds[2] + bounds[5]) / 2.0
        
        views = []
        
        # 1. Front View (Elevation: X-Z plane)
        if s.include_front_view:
            dim_chains = []
            if s.dimension_outer_bounds:
                # Overall length at bottom
                dim_chains.append({
                    "type": "OVERALL",
                    "orientation": "HORIZONTAL",
                    "position_y": -30.0,
                    "points": [0.0, length],
                    "dimension_value": length,
                })
                # Overall depth at right
                dim_chains.append({
                    "type": "OVERALL",
                    "orientation": "VERTICAL",
                    "position_x": length + 30.0,
                    "points": [0.0, depth],
                    "dimension_value": depth,
                })
            
            # Embed location dimensions along X
            if s.dimension_embeds and embeds:
                pts = [0.0]
                for e in embeds:
                    pos = e.get("center", (0.0, 0.0, 0.0))
                    rel_x = pos[0] - bounds[0]
                    if 0.0 < rel_x < length:
                        pts.append(rel_x)
                pts.append(length)
                pts = sorted(list(set(pts)))
                if len(pts) > 2:
                    dim_chains.append({
                        "type": "EMBED_LOCATIONS",
                        "orientation": "HORIZONTAL",
                        "position_y": -60.0,
                        "points": pts,
                    })

            views.append({
                "view_name": "Front View",
                "projection": "XZ",
                "scale": s.drawing_scale,
                "bbox_2d": (0.0, 0.0, length * scale, depth * scale),
                "outline_polygon": [
                    (0.0, 0.0),
                    (length, 0.0),
                    (length, depth),
                    (0.0, depth),
                ],
                "dimension_chains": dim_chains,
            })

        # 2. Top View (Plan: X-Y plane)
        if s.include_top_view:
            dim_chains = []
            if s.dimension_outer_bounds:
                dim_chains.append({
                    "type": "OVERALL",
                    "orientation": "VERTICAL",
                    "position_x": -30.0,
                    "points": [0.0, width],
                    "dimension_value": width,
                })
            views.append({
                "view_name": "Top View",
                "projection": "XY",
                "scale": s.drawing_scale,
                "bbox_2d": (0.0, 0.0, length * scale, width * scale),
                "outline_polygon": [
                    (0.0, 0.0),
                    (length, 0.0),
                    (length, width),
                    (0.0, width),
                ],
                "dimension_chains": dim_chains,
            })

        # 3. Bottom View (Underside: X-Y plane flipped)
        if s.include_bottom_view:
            views.append({
                "view_name": "Bottom View",
                "projection": "XY_BOTTOM",
                "scale": s.drawing_scale,
                "bbox_2d": (0.0, 0.0, length * scale, width * scale),
                "outline_polygon": [
                    (0.0, 0.0),
                    (length, 0.0),
                    (length, width),
                    (0.0, width),
                ],
                "dimension_chains": [],
            })

        return {
            "drawing_type": "CAST_UNIT_DRAWING",
            "type_code": "C",
            "mark": mark,
            "title": f"Cast Unit - {mark}",
            "name": name,
            "concrete_grade": grade,
            "sheet_size": s.sheet_size,
            "scale": s.drawing_scale,
            "dimensions_mm": {
                "length": length,
                "width": width,
                "depth": depth,
            },
            "takeoff": {
                "concrete_volume_m3": round(vol_m3, 3),
                "concrete_weight_kg": round(concrete_wt, 1),
                "embed_steel_weight_kg": round(embed_total_wt, 1),
                "rebar_weight_kg": round(rebar_total_wt, 1),
                "gross_weight_kg": round(gross_weight, 1),
                "cog": (round(cog_x, 1), round(cog_y, 1), round(cog_z, 1)),
            },
            "views": views,
        }

cast_unit_drawing_engine = CastUnitDrawingEngine()
