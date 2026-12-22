"""core/column_shoe_engine.py
Tekla Structures 2022 Precast Column Shoe (Macro 82 / Peikko HPK Parity) Engine.
Parametrically models corner column shoes, anchor bolts, recess pockets, and grout pads.
Strictly adheres to Zero-Emoji Policy.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Tuple
import math

@dataclass
class ColumnShoeParams:
    """Parameters for Precast Column Base Shoe (Macro 82)."""
    shoe_model: str = "HPK24"          # "HPK20", "HPK24", "HPK30", "HPK36", "HPK39"
    bolt_diameter: float = 24.0        # mm (M24)
    shoe_width: float = 120.0          # mm
    shoe_depth: float = 120.0          # mm
    recess_height: float = 260.0       # mm (pocket height in concrete)
    recess_width: float = 140.0        # mm
    recess_depth: float = 140.0        # mm
    base_plate_thick: float = 30.0     # mm
    grout_thickness: float = 50.0      # mm under column
    anchor_embedment: float = 550.0    # mm into foundation
    has_shear_key: bool = True
    shear_key_size: Tuple[float, float, float] = (150.0, 150.0, 100.0)
    anchor_grade: str = "8.8"
    concrete_grade: str = "C35/45"

class ColumnShoeEngine:
    """Regenerates precast column base shoes and foundation anchor details."""

    def __init__(self):
        self._standard_shoes = {
            "HPK20": {"bolt_dia": 20.0, "plate_thk": 25.0, "recess_h": 220.0, "embed": 450.0},
            "HPK24": {"bolt_dia": 24.0, "plate_thk": 30.0, "recess_h": 260.0, "embed": 550.0},
            "HPK30": {"bolt_dia": 30.0, "plate_thk": 35.0, "recess_h": 310.0, "embed": 700.0},
            "HPK36": {"bolt_dia": 36.0, "plate_thk": 40.0, "recess_h": 360.0, "embed": 850.0},
            "HPK39": {"bolt_dia": 39.0, "plate_thk": 45.0, "recess_h": 400.0, "embed": 950.0},
        }

    def generate_column_shoes(
        self,
        column_pos: Tuple[float, float, float],
        column_size: Tuple[float, float],
        params: Optional[ColumnShoeParams] = None
    ) -> Dict[str, Any]:
        """Calculates 4 corner shoes, recess pocket cutouts, anchor bolts, and grout pad."""
        p = params or ColumnShoeParams()
        col_x, col_y, col_base_z = column_pos
        col_w, col_d = column_size
        
        # Check standard presets
        if p.shoe_model in self._standard_shoes:
            std = self._standard_shoes[p.shoe_model]
            bolt_dia = std["bolt_dia"]
            plate_thk = std["plate_thk"]
            recess_h = std["recess_h"]
            embed = std["embed"]
        else:
            bolt_dia = p.bolt_diameter
            plate_thk = p.base_plate_thick
            recess_h = p.recess_height
            embed = p.anchor_embedment

        # Calculate corner coordinates relative to column center
        # Corner 0: (-dx, -dy), Corner 1: (+dx, -dy), Corner 2: (+dx, +dy), Corner 3: (-dx, +dy)
        dx = col_w / 2.0 - p.recess_width / 2.0
        dy = col_d / 2.0 - p.recess_depth / 2.0
        
        corners = [
            (-1.0, -1.0),
            (1.0, -1.0),
            (1.0, 1.0),
            (-1.0, 1.0),
        ]
        
        shoes = []
        pockets = []
        anchors = []
        
        for idx, (sx, sy) in enumerate(corners):
            px = col_x + sx * dx
            py = col_y + sy * dy
            
            # Recess pocket cutout
            pockets.append({
                "corner_index": idx,
                "center": (px, py, col_base_z + recess_h / 2.0),
                "width": p.recess_width,
                "depth": p.recess_depth,
                "height": recess_h,
            })
            
            # Shoe steel body in corner
            shoes.append({
                "corner_index": idx,
                "model": p.shoe_model,
                "center": (px, py, col_base_z + plate_thk / 2.0),
                "plate_thickness": plate_thk,
                "width": p.shoe_width,
                "depth": p.shoe_depth,
                "rebar_anchor_length": recess_h * 1.5,
            })
            
            # Anchor bolt extending into foundation
            anchors.append({
                "corner_index": idx,
                "diameter": bolt_dia,
                "top": (px, py, col_base_z + plate_thk + 40.0), # Washer + double nut projection
                "bottom": (px, py, col_base_z - p.grout_thickness - embed),
                "embedment_length": embed,
                "grout_thickness": p.grout_thickness,
                "thread_length": 120.0,
            })

        # Grout pad under column
        grout_w = col_w + 100.0
        grout_d = col_d + 100.0
        grout_vol_mm3 = grout_w * grout_d * p.grout_thickness
        
        # Central shear key cutout
        shear_key = None
        if p.has_shear_key:
            shear_key = {
                "center": (col_x, col_y, col_base_z - p.grout_thickness - p.shear_key_size[2] / 2.0),
                "dimensions": p.shear_key_size,
            }

        return {
            "component_id": 82,
            "component_name": "Column Shoe Detail (82)",
            "shoe_model": p.shoe_model,
            "column_center": (col_x, col_y, col_base_z),
            "column_size": (col_w, col_d),
            "shoes": shoes,
            "recess_pockets": pockets,
            "anchor_bolts": anchors,
            "grout_pad": {
                "center": (col_x, col_y, col_base_z - p.grout_thickness / 2.0),
                "width": grout_w,
                "depth": grout_d,
                "thickness": p.grout_thickness,
                "volume_m3": grout_vol_mm3 / 1e9,
                "material": "NON_SHRINK_HIGH_STRENGTH_GROUT",
            },
            "shear_key": shear_key,
        }

column_shoe_engine = ColumnShoeEngine()
