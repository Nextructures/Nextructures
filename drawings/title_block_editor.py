"""
drawings/title_block_editor.py

Comprehensive Title Block & Drawing Sheet Border Template Editor for NexTructures.
Tekla Structures Drawing Layout (.lay / .tpl) parity.

Features:
1. SheetBorder:
   - Parametric drawing sheet borders with standard 20mm binding margins and 10mm margins.
   - Standard paper sizes (A0, A1, A2, A3, A4, AISC Arch D 24x36, Arch E 30x42, ANSI B 11x17).
   - Zone coordinates (1..8 horizontally, A..F vertically) with boundary tick marks.
   - Plotter corner crop marks and center folding indicators.
2. ParametricTitleBlock:
   - Multi-cell professional title block layout with sub-tables.
   - Project metadata, Drawing Identification, Steel/Bolt Specs, and Sign-offs.
   - Associative Revision History Table (Rev, Description, Date, By, Chk).
   - Standard presets: STANDARD_A1, FABRICATION_SHOP_A3, GA_PLAN_A0, AISC_24x36.
   - Template JSON export and import for user-defined firm standards.
"""

from __future__ import annotations
import json
import math
from dataclasses import dataclass, field, asdict
from enum import Enum
from typing import List, Dict, Tuple, Any, Optional

from .drawing_engine import PaperSize, DrawingEngine, ViewProjection, ViewType


class SheetSizePreset(Enum):
    A0 = "A0"
    A1 = "A1"
    A2 = "A2"
    A3 = "A3"
    A4 = "A4"
    ARCH_D = "ARCH_D"       # 24" x 36" (914.4 x 609.6 mm)
    ARCH_E = "ARCH_E"       # 30" x 42" (1066.8 x 762.0 mm)
    ANSI_B = "ANSI_B"       # 11" x 17" (431.8 x 279.4 mm)


STANDARD_SHEET_DIMENSIONS: Dict[SheetSizePreset, Tuple[float, float]] = {
    SheetSizePreset.A0: (1189.0, 841.0),
    SheetSizePreset.A1: (841.0, 594.0),
    SheetSizePreset.A2: (594.0, 420.0),
    SheetSizePreset.A3: (420.0, 297.0),
    SheetSizePreset.A4: (297.0, 210.0),
    SheetSizePreset.ARCH_D: (914.4, 609.6),
    SheetSizePreset.ARCH_E: (1066.8, 762.0),
    SheetSizePreset.ANSI_B: (431.8, 279.4),
}


class TitleBlockPreset(Enum):
    STANDARD_A1 = "STANDARD_A1"
    FABRICATION_SHOP_A3 = "FABRICATION_SHOP_A3"
    GA_PLAN_A0 = "GA_PLAN_A0"
    AISC_24x36 = "AISC_24x36"


@dataclass
class PrintableRect:
    _x: float
    _y: float
    _w: float
    _h: float

    def x(self) -> float: return self._x
    def y(self) -> float: return self._y
    def width(self) -> float: return self._w
    def height(self) -> float: return self._h
    def left(self) -> float: return self._x
    def right(self) -> float: return self._x + self._w
    def top(self) -> float: return self._y
    def bottom(self) -> float: return self._y + self._h

    def to_tuple(self) -> Tuple[float, float, float, float]:
        return (self._x, self._y, self._w, self._h)


@dataclass
class RevisionRecord:
    rev: str = "0"
    description: str = "Issued for Fabrication"
    date: str = "2026-09-16"
    by: str = "DET"
    checked: str = "CHK"
    approved: str = "APP"


@dataclass
class SheetBorder:
    """Parametric Sheet Border with margins, grid zones, and trim marks."""
    size_preset: SheetSizePreset = SheetSizePreset.A1
    landscape: bool = True
    binding_margin: float = 20.0  # Left edge binding margin (mm)
    top_margin: float = 10.0      # Top edge margin (mm)
    right_margin: float = 10.0    # Right edge margin (mm)
    bottom_margin: float = 10.0   # Bottom edge margin (mm)
    grid_zones_x: int = 8         # Number of horizontal grid zones (1..8)
    grid_zones_y: int = 6         # Number of vertical grid zones (A..F)
    show_folding_marks: bool = True
    show_corner_ticks: bool = True
    show_grid_zones: bool = True

    @property
    def sheet_width(self) -> float:
        w, h = STANDARD_SHEET_DIMENSIONS.get(self.size_preset, (841.0, 594.0))
        return w if self.landscape else h

    @property
    def sheet_height(self) -> float:
        w, h = STANDARD_SHEET_DIMENSIONS.get(self.size_preset, (841.0, 594.0))
        return h if self.landscape else w

    def printable_rect(self) -> PrintableRect:
        """Returns the inner printable rectangular boundary within the margins."""
        x = self.binding_margin
        y = self.top_margin
        w = self.sheet_width - (self.binding_margin + self.right_margin)
        h = self.sheet_height - (self.top_margin + self.bottom_margin)
        return PrintableRect(x, y, w, h)

    def generate_elements(self) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
        """
        Generates line and text primitives for the drawing sheet border.
        """
        lines: List[Dict[str, Any]] = []
        texts: List[Dict[str, Any]] = []

        sw = self.sheet_width
        sh = self.sheet_height
        pr = self.printable_rect()

        # 1. Outer paper sheet edge (thin border, 0.18mm)
        lines.extend([
            {"p1": (0.0, 0.0, 0.0), "p2": (sw, 0.0, 0.0), "width": 0.18, "style": "SOLID", "layer": "BORDER_OUTER"},
            {"p1": (sw, 0.0, 0.0), "p2": (sw, sh, 0.0), "width": 0.18, "style": "SOLID", "layer": "BORDER_OUTER"},
            {"p1": (sw, sh, 0.0), "p2": (0.0, sh, 0.0), "width": 0.18, "style": "SOLID", "layer": "BORDER_OUTER"},
            {"p1": (0.0, sh, 0.0), "p2": (0.0, 0.0, 0.0), "width": 0.18, "style": "SOLID", "layer": "BORDER_OUTER"},
        ])

        # 2. Inner printable frame (heavy structural frame, 0.70mm)
        x0, y0, w, h = pr.left(), pr.top(), pr.width(), pr.height()
        x1, y1 = pr.right(), pr.bottom()

        lines.extend([
            {"p1": (x0, y0, 0.0), "p2": (x1, y0, 0.0), "width": 0.70, "style": "SOLID", "layer": "BORDER_INNER"},
            {"p1": (x1, y0, 0.0), "p2": (x1, y1, 0.0), "width": 0.70, "style": "SOLID", "layer": "BORDER_INNER"},
            {"p1": (x1, y1, 0.0), "p2": (x0, y1, 0.0), "width": 0.70, "style": "SOLID", "layer": "BORDER_INNER"},
            {"p1": (x0, y1, 0.0), "p2": (x0, y0, 0.0), "width": 0.70, "style": "SOLID", "layer": "BORDER_INNER"},
        ])

        # 3. Alphanumeric Grid Zones (1..8, A..F)
        if self.show_grid_zones and self.grid_zones_x > 0 and self.grid_zones_y > 0:
            dx = w / float(self.grid_zones_x)
            dy = h / float(self.grid_zones_y)
            tick_len = 5.0

            # Horizontal zones (Numbers 1..N) along top and bottom
            for i in range(self.grid_zones_x):
                gx = x0 + i * dx
                if i > 0:
                    # Top tick
                    lines.append({"p1": (gx, y0, 0.0), "p2": (gx, y0 - tick_len, 0.0), "width": 0.35, "style": "SOLID", "layer": "BORDER_GRID"})
                    # Bottom tick
                    lines.append({"p1": (gx, y1, 0.0), "p2": (gx, y1 + tick_len, 0.0), "width": 0.35, "style": "SOLID", "layer": "BORDER_GRID"})

                label = str(i + 1)
                mid_x = gx + dx / 2.0
                texts.append({"text": label, "pos": (mid_x, y0 - 3.0, 0.0), "font_size": 7.0, "layer": "BORDER_GRID"})
                texts.append({"text": label, "pos": (mid_x, y1 + 7.0, 0.0), "font_size": 7.0, "layer": "BORDER_GRID"})

            # Vertical zones (Letters A..Z) along left and right
            for j in range(self.grid_zones_y):
                gy = y0 + j * dy
                if j > 0:
                    # Left tick
                    lines.append({"p1": (x0, gy, 0.0), "p2": (x0 - tick_len, gy, 0.0), "width": 0.35, "style": "SOLID", "layer": "BORDER_GRID"})
                    # Right tick
                    lines.append({"p1": (x1, gy, 0.0), "p2": (x1 + tick_len, gy, 0.0), "width": 0.35, "style": "SOLID", "layer": "BORDER_GRID"})

                label = chr(ord('A') + j)
                mid_y = gy + dy / 2.0
                texts.append({"text": label, "pos": (x0 - 6.0, mid_y, 0.0), "font_size": 7.0, "layer": "BORDER_GRID"})
                texts.append({"text": label, "pos": (x1 + 3.0, mid_y, 0.0), "font_size": 7.0, "layer": "BORDER_GRID"})

        # 4. Corner Crop Marks
        if self.show_corner_ticks:
            c_len = 10.0
            for cx, cy, sx, sy in [(0.0, 0.0, 1, 1), (sw, 0.0, -1, 1), (sw, sh, -1, -1), (0.0, sh, 1, -1)]:
                lines.append({"p1": (cx, cy, 0.0), "p2": (cx + sx * c_len, cy, 0.0), "width": 0.35, "style": "SOLID", "layer": "BORDER_TRIM"})
                lines.append({"p1": (cx, cy, 0.0), "p2": (cx, cy + sy * c_len, 0.0), "width": 0.35, "style": "SOLID", "layer": "BORDER_TRIM"})

        # 5. Center Folding Marks
        if self.show_folding_marks:
            f_len = 8.0
            # Midpoint of top/bottom
            lines.append({"p1": (sw / 2.0, 0.0, 0.0), "p2": (sw / 2.0, f_len, 0.0), "width": 0.35, "style": "SOLID", "layer": "BORDER_FOLD"})
            lines.append({"p1": (sw / 2.0, sh, 0.0), "p2": (sw / 2.0, sh - f_len, 0.0), "width": 0.35, "style": "SOLID", "layer": "BORDER_FOLD"})
            # Midpoint of left/right
            lines.append({"p1": (0.0, sh / 2.0, 0.0), "p2": (f_len, sh / 2.0, 0.0), "width": 0.35, "style": "SOLID", "layer": "BORDER_FOLD"})
            lines.append({"p1": (sw, sh / 2.0, 0.0), "p2": (sw - f_len, sh / 2.0, 0.0), "width": 0.35, "style": "SOLID", "layer": "BORDER_FOLD"})

        return lines, texts


# ==============================================================================
# Parametric Title Block Layout Engine
# ==============================================================================

@dataclass
class ParametricTitleBlock:
    """Multi-table parametric title block matching Tekla Structures templates."""
    width: float = 190.0
    height: float = 85.0
    margin_offset: float = 0.0  # offset from printable frame bottom-right

    # Metadata attributes
    project_name: str = "Commercial Logistics Hub Bay 1-4"
    project_number: str = "PRJ-2026-088"
    client: str = "Structural Steel Logistics Corp."
    fabricator: str = "NexTructures Detailing & Fab"
    drawing_title: str = "ROOF FRAMING GENERAL ARRANGEMENT"
    drawing_number: str = "GA-101"
    drawing_type: str = "GA DRAWING"
    scale: str = "1:50"
    sheet_size: str = "A1"
    status: str = "ISSUED FOR FABRICATION"
    phase: str = "TIER 1"
    drawn_by: str = "TIG"
    checked_by: str = "SENIOR_PE"
    approved_by: str = "CHIEF_ENG"
    date: str = "2026-09-16"

    # Engineering Specifications Block
    steel_grade: str = "S355JR / ASTM A992"
    bolt_grade: str = "Grade 8.8 / ASTM A325"
    weld_spec: str = "E70XX AWS D1.1 / EN ISO 5817"
    general_notes: str = "All dimensions in mm. Verify on site."

    # Revisions
    revisions: List[RevisionRecord] = field(default_factory=lambda: [
        RevisionRecord(rev="0", description="ISSUED FOR TENDER", date="2026-08-01", by="DET", checked="CHK", approved="ENG"),
        RevisionRecord(rev="A", description="DESIGN MODIFICATION RFI #04", date="2026-08-20", by="DET", checked="CHK", approved="ENG"),
        RevisionRecord(rev="B", description="FROZEN FOR FABRICATION", date="2026-09-16", by="DET", checked="CHK", approved="ENG"),
    ])

    @classmethod
    def from_preset(
        cls,
        preset: TitleBlockPreset = TitleBlockPreset.STANDARD_A1,
        **kwargs
    ) -> ParametricTitleBlock:
        """Instantiates a title block from a predefined drafting standard."""
        if preset == TitleBlockPreset.FABRICATION_SHOP_A3:
            tb = cls(
                width=170.0,
                height=70.0,
                sheet_size="A3",
                drawing_type="ASSEMBLY SHOP DRAWING",
                drawing_number="A-101",
                drawing_title="BEAM B101 FABRICATION DETAIL",
                scale="1:15",
            )
        elif preset == TitleBlockPreset.GA_PLAN_A0:
            tb = cls(
                width=220.0,
                height=95.0,
                sheet_size="A0",
                drawing_type="GENERAL ARRANGEMENT",
                drawing_number="GA-001",
                drawing_title="FOUNDATION & ERECTION MASTER PLAN",
                scale="1:100",
            )
        elif preset == TitleBlockPreset.AISC_24x36:
            tb = cls(
                width=190.0,
                height=85.0,
                sheet_size="ARCH D",
                drawing_type="STRUCTURAL STEEL SHOP DRAWING",
                drawing_number="S-101",
                scale="1/4\" = 1'-0\"",
                steel_grade="ASTM A992 Gr 50 / A36",
                bolt_grade="ASTM F3125 Gr A325",
                weld_spec="AWS D1.1 E70XX",
            )
        else:  # STANDARD_A1
            tb = cls(
                width=190.0,
                height=85.0,
                sheet_size="A1",
            )

        for k, v in kwargs.items():
            if hasattr(tb, k):
                setattr(tb, k, v)
        return tb

    def add_revision(self, rev: str, desc: str, date: str, by: str = "DET", chk: str = "CHK", app: str = "ENG") -> None:
        """Appends a new revision row."""
        self.revisions.append(RevisionRecord(
            rev=rev, description=desc, date=date, by=by, checked=chk, approved=app
        ))

    def export_template_json(self, file_path: str) -> None:
        """Serializes title block configuration to JSON file."""
        data = asdict(self)
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

    @classmethod
    def import_template_json(cls, file_path: str) -> ParametricTitleBlock:
        """Deserializes title block configuration from JSON file."""
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        revs = [RevisionRecord(**r) for r in data.pop("revisions", [])]
        tb = cls(**data)
        tb.revisions = revs
        return tb

    def generate_elements(
        self,
        sheet_border: SheetBorder
    ) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
        """
        Generates line and text primitives anchored at bottom-right corner of sheet border.
        """
        lines: List[Dict[str, Any]] = []
        texts: List[Dict[str, Any]] = []

        pr = sheet_border.printable_rect()
        # Bottom-right corner of printable rect
        x_br = pr.right() - self.margin_offset
        y_br = pr.bottom() - self.margin_offset
        x0 = x_br - self.width
        y0 = y_br - self.height

        # 1. Outer title block box (heavy 0.70mm)
        lines.extend([
            {"p1": (x0, y0, 0.0), "p2": (x_br, y0, 0.0), "width": 0.70, "style": "SOLID", "layer": "TITLE_BLOCK_BORDER"},
            {"p1": (x_br, y0, 0.0), "p2": (x_br, y_br, 0.0), "width": 0.70, "style": "SOLID", "layer": "TITLE_BLOCK_BORDER"},
            {"p1": (x_br, y_br, 0.0), "p2": (x0, y_br, 0.0), "width": 0.70, "style": "SOLID", "layer": "TITLE_BLOCK_BORDER"},
            {"p1": (x0, y_br, 0.0), "p2": (x0, y0, 0.0), "width": 0.70, "style": "SOLID", "layer": "TITLE_BLOCK_BORDER"},
        ])

        # 2. Main horizontal divider rows
        row1_y = y0 + 16.0  # Project block
        row2_y = y0 + 34.0  # Drawing title block
        row3_y = y0 + 52.0  # Specs block
        row4_y = y0 + 68.0  # Status & phase block

        for ry in [row1_y, row2_y, row3_y, row4_y]:
            lines.append({"p1": (x0, ry, 0.0), "p2": (x_br, ry, 0.0), "width": 0.35, "style": "SOLID", "layer": "TITLE_BLOCK_GRID"})

        # 3. Vertical cell dividers
        # Row 1 (Project Info | Client)
        lines.append({"p1": (x0 + 110.0, y0, 0.0), "p2": (x0 + 110.0, row1_y, 0.0), "width": 0.35, "style": "SOLID", "layer": "TITLE_BLOCK_GRID"})
        # Row 2 (Drawing Title | DWG Number)
        lines.append({"p1": (x0 + 130.0, row1_y, 0.0), "p2": (x0 + 130.0, row2_y, 0.0), "width": 0.50, "style": "SOLID", "layer": "TITLE_BLOCK_GRID"})
        # Row 3 (Steel & Bolt Specs | Date & Scale)
        lines.append({"p1": (x0 + 120.0, row2_y, 0.0), "p2": (x0 + 120.0, row3_y, 0.0), "width": 0.35, "style": "SOLID", "layer": "TITLE_BLOCK_GRID"})
        # Row 4 & 5 (Sign-offs: Drawn | Checked | Approved | Rev)
        lines.append({"p1": (x0 + 45.0, row3_y, 0.0), "p2": (x0 + 45.0, y_br, 0.0), "width": 0.35, "style": "SOLID", "layer": "TITLE_BLOCK_GRID"})
        lines.append({"p1": (x0 + 90.0, row3_y, 0.0), "p2": (x0 + 90.0, y_br, 0.0), "width": 0.35, "style": "SOLID", "layer": "TITLE_BLOCK_GRID"})
        lines.append({"p1": (x0 + 135.0, row3_y, 0.0), "p2": (x0 + 135.0, y_br, 0.0), "width": 0.35, "style": "SOLID", "layer": "TITLE_BLOCK_GRID"})

        # 4. Text Entries
        # Row 1: Project & Client
        texts.append({"text": "PROJECT:", "pos": (x0 + 2.0, y0 + 4.0, 0.0), "font_size": 5.0, "layer": "TITLE_BLOCK_TEXT"})
        texts.append({"text": self.project_name, "pos": (x0 + 2.0, y0 + 11.0, 0.0), "font_size": 7.0, "layer": "TITLE_BLOCK_TEXT"})
        texts.append({"text": f"NO: {self.project_number}", "pos": (x0 + 80.0, y0 + 4.0, 0.0), "font_size": 5.5, "layer": "TITLE_BLOCK_TEXT"})

        texts.append({"text": "CLIENT / FABRICATOR:", "pos": (x0 + 112.0, y0 + 4.0, 0.0), "font_size": 5.0, "layer": "TITLE_BLOCK_TEXT"})
        texts.append({"text": self.client, "pos": (x0 + 112.0, y0 + 10.0, 0.0), "font_size": 6.0, "layer": "TITLE_BLOCK_TEXT"})

        # Row 2: Drawing Title & Mark
        texts.append({"text": "DRAWING TITLE:", "pos": (x0 + 2.0, row1_y + 4.0, 0.0), "font_size": 5.0, "layer": "TITLE_BLOCK_TEXT"})
        texts.append({"text": self.drawing_title, "pos": (x0 + 2.0, row1_y + 12.0, 0.0), "font_size": 8.0, "layer": "TITLE_BLOCK_TEXT"})

        texts.append({"text": "DRAWING NO:", "pos": (x0 + 132.0, row1_y + 4.0, 0.0), "font_size": 5.5, "layer": "TITLE_BLOCK_TEXT"})
        texts.append({"text": self.drawing_number, "pos": (x0 + 132.0, row1_y + 13.0, 0.0), "font_size": 10.0, "layer": "TITLE_BLOCK_TEXT"})

        # Row 3: Steel & Bolt Specs
        texts.append({"text": f"STEEL: {self.steel_grade} | BOLTS: {self.bolt_grade}", "pos": (x0 + 2.0, row2_y + 5.0, 0.0), "font_size": 5.5, "layer": "TITLE_BLOCK_TEXT"})
        texts.append({"text": f"WELDING: {self.weld_spec}", "pos": (x0 + 2.0, row2_y + 12.0, 0.0), "font_size": 5.5, "layer": "TITLE_BLOCK_TEXT"})

        texts.append({"text": f"SCALE: {self.scale}", "pos": (x0 + 122.0, row2_y + 5.0, 0.0), "font_size": 6.0, "layer": "TITLE_BLOCK_TEXT"})
        texts.append({"text": f"SIZE: {self.sheet_size} | {self.status}", "pos": (x0 + 122.0, row2_y + 12.0, 0.0), "font_size": 5.0, "layer": "TITLE_BLOCK_TEXT"})

        # Row 4: Sign-offs & Revisions
        latest_rev = self.revisions[-1].rev if self.revisions else "0"
        texts.append({"text": f"DRAWN: {self.drawn_by}", "pos": (x0 + 2.0, row3_y + 6.0, 0.0), "font_size": 5.5, "layer": "TITLE_BLOCK_TEXT"})
        texts.append({"text": f"CHECKED: {self.checked_by}", "pos": (x0 + 47.0, row3_y + 6.0, 0.0), "font_size": 5.5, "layer": "TITLE_BLOCK_TEXT"})
        texts.append({"text": f"APPROVED: {self.approved_by}", "pos": (x0 + 92.0, row3_y + 6.0, 0.0), "font_size": 5.5, "layer": "TITLE_BLOCK_TEXT"})
        texts.append({"text": f"REV: {latest_rev}", "pos": (x0 + 137.0, row3_y + 6.0, 0.0), "font_size": 8.0, "layer": "TITLE_BLOCK_TEXT"})

        # Row 5: Date
        texts.append({"text": f"DATE: {self.date}", "pos": (x0 + 2.0, row4_y + 6.0, 0.0), "font_size": 6.0, "layer": "TITLE_BLOCK_TEXT"})
        texts.append({"text": f"PHASE: {self.phase}", "pos": (x0 + 47.0, row4_y + 6.0, 0.0), "font_size": 6.0, "layer": "TITLE_BLOCK_TEXT"})
        texts.append({"text": f"NOTES: {self.general_notes}", "pos": (x0 + 92.0, row4_y + 6.0, 0.0), "font_size": 4.5, "layer": "TITLE_BLOCK_TEXT"})

        # 5. Revision Table Stacked Directly Above Title Block
        if self.revisions:
            rev_row_h = 6.0
            rev_table_w = self.width
            num_revs = len(self.revisions)
            total_rev_h = (num_revs + 1) * rev_row_h  # header + rows
            ry0 = y0 - total_rev_h

            # Revision outer box
            lines.extend([
                {"p1": (x0, ry0, 0.0), "p2": (x_br, ry0, 0.0), "width": 0.50, "style": "SOLID", "layer": "REV_TABLE"},
                {"p1": (x_br, ry0, 0.0), "p2": (x_br, y0, 0.0), "width": 0.50, "style": "SOLID", "layer": "REV_TABLE"},
                {"p1": (x0, y0, 0.0), "p2": (x0, ry0, 0.0), "width": 0.50, "style": "SOLID", "layer": "REV_TABLE"},
            ])

            # Columns: [REV (15mm) | DESCRIPTION (100mm) | DATE (30mm) | BY (15mm) | CHK (15mm) | APP (15mm)]
            c_rev = x0 + 15.0
            c_desc = c_rev + 85.0
            c_date = c_desc + 30.0
            c_by = c_date + 18.0
            c_chk = c_by + 20.0

            for cx in [c_rev, c_desc, c_date, c_by, c_chk]:
                lines.append({"p1": (cx, ry0, 0.0), "p2": (cx, y0, 0.0), "width": 0.25, "style": "SOLID", "layer": "REV_TABLE"})

            # Header row
            header_y = ry0 + rev_row_h
            lines.append({"p1": (x0, header_y, 0.0), "p2": (x_br, header_y, 0.0), "width": 0.35, "style": "SOLID", "layer": "REV_TABLE"})
            texts.append({"text": "REV", "pos": (x0 + 3.0, ry0 + 4.0, 0.0), "font_size": 4.5, "layer": "REV_TABLE"})
            texts.append({"text": "DESCRIPTION OF REVISION", "pos": (c_rev + 3.0, ry0 + 4.0, 0.0), "font_size": 4.5, "layer": "REV_TABLE"})
            texts.append({"text": "DATE", "pos": (c_desc + 3.0, ry0 + 4.0, 0.0), "font_size": 4.5, "layer": "REV_TABLE"})
            texts.append({"text": "BY", "pos": (c_date + 3.0, ry0 + 4.0, 0.0), "font_size": 4.5, "layer": "REV_TABLE"})
            texts.append({"text": "CHK", "pos": (c_by + 3.0, ry0 + 4.0, 0.0), "font_size": 4.5, "layer": "REV_TABLE"})

            # Revision data rows
            for idx, r in enumerate(self.revisions):
                row_top = ry0 + (idx + 1) * rev_row_h
                row_bot = row_top + rev_row_h
                if idx > 0:
                    lines.append({"p1": (x0, row_top, 0.0), "p2": (x_br, row_top, 0.0), "width": 0.20, "style": "SOLID", "layer": "REV_TABLE"})

                texts.append({"text": r.rev, "pos": (x0 + 4.0, row_top + 4.0, 0.0), "font_size": 4.5, "layer": "REV_TABLE"})
                texts.append({"text": r.description[:35], "pos": (c_rev + 3.0, row_top + 4.0, 0.0), "font_size": 4.5, "layer": "REV_TABLE"})
                texts.append({"text": r.date, "pos": (c_desc + 2.0, row_top + 4.0, 0.0), "font_size": 4.0, "layer": "REV_TABLE"})
                texts.append({"text": r.by, "pos": (c_date + 4.0, row_top + 4.0, 0.0), "font_size": 4.0, "layer": "REV_TABLE"})
                texts.append({"text": r.checked, "pos": (c_by + 4.0, row_top + 4.0, 0.0), "font_size": 4.0, "layer": "REV_TABLE"})

        return lines, texts

    def draw(self, engine: DrawingEngine) -> None:
        """Draws the title block and border directly onto a DrawingEngine sheet."""
        border = SheetBorder(landscape=engine.sheet.landscape)
        tb_view = ViewProjection(ViewType.TOP, scale=1.0, name="TITLE_BLOCK")
        
        # Border
        b_lines, b_texts = border.generate_elements()
        for l in b_lines:
            engine.add_line(
                l["p1"], l["p2"], tb_view,
                width=l.get("width", 0.35),
                style=l.get("style", "SOLID"),
                color=l.get("color", "#0f172a"),
                layer=l.get("layer", "BORDER"),
                visibility=l.get("visibility", "VISIBLE")
            )
        for t in b_texts:
            engine.add_text(t["text"], t["pos"], tb_view, font_size=t.get("font_size", 6.0), layer=t.get("layer", "BORDER_TEXT"))

        # Title Block
        tb_lines, tb_texts = self.generate_elements(border)
        for l in tb_lines:
            engine.add_line(
                l["p1"], l["p2"], tb_view,
                width=l.get("width", 0.35),
                style=l.get("style", "SOLID"),
                color=l.get("color", "#0f172a"),
                layer=l.get("layer", "TITLE_BLOCK"),
                visibility=l.get("visibility", "VISIBLE")
            )
        for t in tb_texts:
            engine.add_text(t["text"], t["pos"], tb_view, font_size=t.get("font_size", 6.0), layer=t.get("layer", "TITLE_BLOCK_TEXT"))

        engine.add_view(tb_view)
