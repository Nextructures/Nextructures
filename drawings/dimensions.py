"""
drawings/dimensions.py

Associative 2D Dimensioning Engine for NexTructures / Tekla Structures Parity.
Provides linear, continuous chain, ordinate, and overall bounding dimensions
with standard CAD extension lines, witness gaps, 45-degree slash ticks, and collision offsets.
"""

from __future__ import annotations
import math
from dataclasses import dataclass
from typing import List, Tuple, Dict, Any, Optional
from PySide6.QtCore import QPointF, Qt
from .drawing_engine import DrawingEngine, ViewProjection


@dataclass
class DimensionStyle:
    """Configures CAD drawing visual styles for dimension chains."""
    tick_style: str = "SLASH_45"  # "SLASH_45", "ARROW", "DOT"
    tick_size: float = 3.5
    witness_gap: float = 2.0       # Gap between referenced feature and start of extension line
    witness_overshoot: float = 3.0 # Overshoot of extension line beyond dimension line
    text_offset: float = 3.0       # Text baseline clearance above dimension line
    font_size: float = 8.0
    line_width: float = 0.5
    color: str = "#0284c7"
    text_color: str = "#0f172a"
    unit: str = "mm"
    show_unit: bool = False
    precision: int = 0


class DimensionText:
    """Formatted dimension numerical string."""
    def __init__(self, value: float, unit: str = "mm", show_unit: bool = False, precision: int = 0):
        self.value = value
        self.unit = unit
        self.show_unit = show_unit
        self.precision = precision

    def formatted(self) -> str:
        if self.precision == 0:
            val_str = f"{round(self.value):.0f}"
        else:
            val_str = f"{self.value:.{self.precision}f}".rstrip("0").rstrip(".")
        if self.show_unit:
            return f"{val_str} {self.unit}"
        return val_str


class DimensionLine:
    """Data container for a dimension segment."""
    def __init__(
        self,
        p1: Tuple[float, float, float],
        p2: Tuple[float, float, float],
        offset: float = 20.0,
        text_override: Optional[str] = None,
        style: Optional[DimensionStyle] = None
    ):
        self.p1 = p1
        self.p2 = p2
        self.offset = offset
        self.style = style or DimensionStyle()
        length = math.sqrt((p1[0] - p2[0])**2 + (p1[1] - p2[1])**2 + (p1[2] - p2[2])**2)
        self.length = length
        self.text_override = text_override
        self.text = text_override if text_override is not None else DimensionText(length, unit=self.style.unit, show_unit=self.style.show_unit).formatted()


class DimensionEngine:
    """
    Tekla Structures-equivalent automatic dimensioning engine.
    Generates single linear, continuous running chains, and overall bounding dimensions.
    """
    def __init__(self, drawing_engine: Optional[DrawingEngine] = None, default_style: Optional[DimensionStyle] = None):
        self.engine = drawing_engine
        self.style = default_style or DimensionStyle()

    def create_linear_dimension(
        self,
        view: ViewProjection,
        p1: Tuple[float, float, float],
        p2: Tuple[float, float, float],
        offset: float = 20.0,
        text_override: Optional[str] = None,
        style: Optional[DimensionStyle] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Draws a high-precision linear dimension with witness extension lines,
        45-degree slash ticks, and centered numerical annotation.
        """
        st = style or self.style
        x1, y1 = p1[0], p1[1]
        x2, y2 = p2[0], p2[1]
        z = p1[2] if len(p1) > 2 else 0.0

        dx = x2 - x1
        dy = y2 - y1
        length = math.hypot(dx, dy)
        if length < 1e-4:
            return None

        # Unit normal vector (perpendicular to dimension line)
        nx = -dy / length
        ny = dx / length

        # Directional offset vector
        ox = nx * offset
        oy = ny * offset

        # Dimension line end coordinates
        dp1 = (x1 + ox, y1 + oy, z)
        dp2 = (x2 + ox, y2 + oy, z)

        # Extension witness line start and end coordinates
        # Start at witness_gap away from feature point
        sign = 1.0 if offset >= 0 else -1.0
        ext_start1 = (x1 + nx * (st.witness_gap * sign), y1 + ny * (st.witness_gap * sign), z)
        ext_end1 = (dp1[0] + nx * (st.witness_overshoot * sign), dp1[1] + ny * (st.witness_overshoot * sign), z)

        ext_start2 = (x2 + nx * (st.witness_gap * sign), y2 + ny * (st.witness_gap * sign), z)
        ext_end2 = (dp2[0] + nx * (st.witness_overshoot * sign), dp2[1] + ny * (st.witness_overshoot * sign), z)

        # Draw on DrawingEngine if available
        if self.engine is not None:
            # Main dimension line
            self.engine.add_line(dp1, dp2, view, width=st.line_width, color=st.color, layer="DIMENSION")

            # Extension lines
            self.engine.add_line(ext_start1, ext_end1, view, width=st.line_width * 0.7, color=st.color, layer="DIMENSION_EXTENSION")
            self.engine.add_line(ext_start2, ext_end2, view, width=st.line_width * 0.7, color=st.color, layer="DIMENSION_EXTENSION")

            # 45-degree slash ticks or arrows
            if st.tick_style == "SLASH_45":
                ts = st.tick_size
                # 45-degree vector relative to dimension axis
                # u = (dx/length, dy/length), v = (nx, ny)
                # 45 deg tick = 0.707 * u + 0.707 * v
                ux = dx / length
                uy = dy / length
                tx = (ux + nx) * (ts * 0.5)
                ty = (uy + ny) * (ts * 0.5)
                self.engine.add_line((dp1[0] - tx, dp1[1] - ty, z), (dp1[0] + tx, dp1[1] + ty, z), view, width=st.line_width * 1.5, color=st.color, layer="DIMENSION_TICK")
                self.engine.add_line((dp2[0] - tx, dp2[1] - ty, z), (dp2[0] + tx, dp2[1] + ty, z), view, width=st.line_width * 1.5, color=st.color, layer="DIMENSION_TICK")

            # Center text annotation
            mx = (dp1[0] + dp2[0]) / 2.0 + nx * st.text_offset
            my = (dp1[1] + dp2[1]) / 2.0 + ny * st.text_offset
            text = text_override if text_override is not None else DimensionText(length, unit=st.unit, show_unit=st.show_unit, precision=st.precision).formatted()
            self.engine.add_text(text, (mx, my, z), view, font_size=st.font_size, layer="DIMENSION_TEXT")

        text_val = text_override if text_override is not None else DimensionText(length, unit=st.unit, show_unit=st.show_unit, precision=st.precision).formatted()
        return {
            "start": (x1, y1),
            "end": (x2, y2),
            "dim_start": (dp1[0], dp1[1]),
            "dim_end": (dp2[0], dp2[1]),
            "length": length,
            "text": text_val,
            "offset": offset,
        }

    def auto_chain_dimension(
        self,
        view: ViewProjection,
        points: List[Tuple[float, float, float]],
        offset: float = 25.0,
        axis: str = "X",
        style: Optional[DimensionStyle] = None
    ) -> List[Dict[str, Any]]:
        """
        Generates a continuous running dimension chain across ordered points.
        """
        if len(points) < 2:
            return []

        # Sort points along the selected axis
        key_idx = 0 if axis.upper() == "X" else 1
        sorted_pts = sorted(points, key=lambda p: p[key_idx])

        # Remove duplicate points within 0.5mm
        unique_pts = [sorted_pts[0]]
        for p in sorted_pts[1:]:
            if abs(p[key_idx] - unique_pts[-1][key_idx]) > 0.5:
                unique_pts.append(p)

        segments = []
        for i in range(len(unique_pts) - 1):
            p1 = unique_pts[i]
            p2 = unique_pts[i + 1]
            seg = self.create_linear_dimension(view, p1, p2, offset=offset, style=style)
            if seg:
                segments.append(seg)
        return segments

    def auto_overall_dimension(
        self,
        view: ViewProjection,
        points: List[Tuple[float, float, float]],
        offset: float = 45.0,
        axis: str = "X",
        style: Optional[DimensionStyle] = None,
        label_suffix: str = ""
    ) -> Optional[Dict[str, Any]]:
        """
        Finds the extreme bounding coordinates and places an overall dimension.
        """
        if not points:
            return None
        key_idx = 0 if axis.upper() == "X" else 1
        min_p = min(points, key=lambda p: p[key_idx])
        max_p = max(points, key=lambda p: p[key_idx])

        # Construct projection points on the same alignment
        if axis.upper() == "X":
            y_ref = (min_p[1] + max_p[1]) / 2.0
            p1 = (min_p[0], y_ref, min_p[2] if len(min_p) > 2 else 0.0)
            p2 = (max_p[0], y_ref, max_p[2] if len(max_p) > 2 else 0.0)
        else:
            x_ref = (min_p[0] + max_p[0]) / 2.0
            p1 = (x_ref, min_p[1], min_p[2] if len(min_p) > 2 else 0.0)
            p2 = (x_ref, max_p[1], max_p[2] if len(max_p) > 2 else 0.0)

        dist = abs(p2[key_idx] - p1[key_idx])
        text_override = f"{DimensionText(dist, unit=self.style.unit, show_unit=self.style.show_unit).formatted()}{label_suffix}" if label_suffix else None
        return self.create_linear_dimension(view, p1, p2, offset=offset, text_override=text_override, style=style)

    def create_hole_chain_dimensions(
        self,
        view: ViewProjection,
        hole_coords: List[float],
        start_edge: float,
        end_edge: float,
        baseline_y: float,
        offset: float = 25.0,
        style: Optional[DimensionStyle] = None
    ) -> List[Dict[str, Any]]:
        """
        Tekla hole chain dimensioning:
        Start Edge -> Hole 1 -> Hole 2 ... -> Hole N -> End Edge.
        """
        all_x = sorted(set([start_edge] + [h for h in hole_coords if start_edge < h < end_edge] + [end_edge]))
        points = [(x, baseline_y, 0.0) for x in all_x]
        return self.auto_chain_dimension(view, points, offset=offset, axis="X", style=style)
