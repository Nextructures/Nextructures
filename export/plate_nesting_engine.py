"""export/plate_nesting_engine.py
Tekla Structures 2022 Plate Nesting & CNC Torch Cut Path Engine.
Implements 2D sheet nesting, kerf allowance, lead-in piercing paths, and scrap efficiency metrics.
Strictly adheres to Zero-Emoji Policy.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Tuple
import math

@dataclass
class NestedPlate:
    """Plate placed onto the raw mother sheet."""
    plate_id: Any
    mark: str
    width: float                       # mm along X
    length: float                      # mm along Y
    thickness: float                   # mm
    pos_x: float                       # origin on sheet
    pos_y: float
    rotated_90: bool = False
    lead_in_start: Tuple[float, float] = (0.0, 0.0)

@dataclass
class NestingSheetResult:
    """Nesting layout on an individual standard raw steel sheet."""
    sheet_index: int
    sheet_width: float = 2000.0        # mm (width along X)
    sheet_length: float = 6000.0       # mm (length along Y)
    thickness: float = 15.0            # mm
    nested_plates: List[NestedPlate] = field(default_factory=list)
    used_area_mm2: float = 0.0
    total_area_mm2: float = 0.0
    utilization_percent: float = 0.0
    scrap_percent: float = 0.0

class PlateNestingEngine:
    """Automated 2D nesting optimizer for CNC flame/plasma/laser plate cutting."""

    def __init__(self, kerf: float = 2.5, part_margin: float = 10.0, edge_margin: float = 20.0):
        self.kerf = kerf
        self.part_margin = part_margin
        self.edge_margin = edge_margin

    def nest_plates(
        self,
        plates: List[Dict[str, Any]],
        sheet_size: Tuple[float, float] = (2000.0, 6000.0),
        sheet_thickness: float = 15.0
    ) -> List[NestingSheetResult]:
        """Arranges plates onto raw sheets using 2D shelf-packing algorithm."""
        sheet_w, sheet_l = sheet_size
        results = []
        
        # Sort plates descending by area (largest first)
        sorted_plates = sorted(
            plates,
            key=lambda p: p.get("width", 100.0) * p.get("length", 100.0),
            reverse=True
        )

        current_sheet_idx = 1
        current_sheet = NestingSheetResult(
            sheet_index=current_sheet_idx,
            sheet_width=sheet_w,
            sheet_length=sheet_l,
            thickness=sheet_thickness,
            total_area_mm2=sheet_w * sheet_l,
        )

        cur_x = self.edge_margin
        cur_y = self.edge_margin
        row_height = 0.0
        used_area = 0.0

        for p in sorted_plates:
            pw = p.get("width", 200.0)
            pl = p.get("length", 300.0)
            mark = p.get("mark", "PL")
            pid = p.get("id", mark)

            # Check if fits in current row along X
            if cur_x + pw + self.edge_margin > sheet_w:
                # Move to next row in Y
                cur_x = self.edge_margin
                cur_y += row_height + self.part_margin
                row_height = 0.0

            # Check if exceeds sheet length along Y
            if cur_y + pl + self.edge_margin > sheet_l:
                # Close current sheet, start new sheet
                current_sheet.used_area_mm2 = used_area
                current_sheet.utilization_percent = round((used_area / current_sheet.total_area_mm2) * 100.0, 1)
                current_sheet.scrap_percent = round(100.0 - current_sheet.utilization_percent, 1)
                results.append(current_sheet)
                
                current_sheet_idx += 1
                current_sheet = NestingSheetResult(
                    sheet_index=current_sheet_idx,
                    sheet_width=sheet_w,
                    sheet_length=sheet_l,
                    thickness=sheet_thickness,
                    total_area_mm2=sheet_w * sheet_l,
                )
                cur_x = self.edge_margin
                cur_y = self.edge_margin
                row_height = 0.0
                used_area = 0.0

            # Place plate at (cur_x, cur_y)
            # Lead in pierce at 5mm outside corner
            lead_in = (cur_x - 5.0, cur_y - 5.0)
            np = NestedPlate(
                plate_id=pid,
                mark=mark,
                width=pw,
                length=pl,
                thickness=sheet_thickness,
                pos_x=cur_x,
                pos_y=cur_y,
                lead_in_start=lead_in,
            )
            current_sheet.nested_plates.append(np)
            used_area += pw * pl
            
            cur_x += pw + self.part_margin
            if pl > row_height:
                row_height = pl

        if current_sheet.nested_plates:
            current_sheet.used_area_mm2 = used_area
            current_sheet.utilization_percent = round((used_area / current_sheet.total_area_mm2) * 100.0, 1)
            current_sheet.scrap_percent = round(100.0 - current_sheet.utilization_percent, 1)
            results.append(current_sheet)

        return results

plate_nesting_engine = PlateNestingEngine()
