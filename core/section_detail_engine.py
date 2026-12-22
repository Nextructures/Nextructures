"""core/section_detail_engine.py
Tekla Structures 2022 Drawing Section & Detail View Callout Engine.
Generates SectionMark (A-A) cutting lines with view direction arrows and DetailMark circular callouts.
Strictly adheres to Zero-Emoji Policy.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Tuple
import math

@dataclass
class SectionMark:
    """Section cutting plane annotation with directional arrows."""
    mark_id: int
    section_name: str                  # "A", "B", "C"
    cutting_start: Tuple[float, float]
    cutting_end: Tuple[float, float]
    direction: str = "LEFT"            # "LEFT", "RIGHT", "UP", "DOWN"
    arrow_length: float = 12.0         # mm
    label_start: str = "A"
    label_end: str = "A"

    @property
    def title(self) -> str:
        return f"SECTION {self.section_name}-{self.section_name}"

@dataclass
class DetailMark:
    """Detail callout circle and boundary for enlarged views."""
    mark_id: int
    detail_name: str                   # "D", "E", "F"
    center: Tuple[float, float]
    radius: float = 25.0               # mm
    detail_scale: str = "1:5"
    leader_point: Tuple[float, float] = (0.0, 0.0)

    @property
    def title(self) -> str:
        return f"DETAIL {self.detail_name} ({self.detail_scale})"

class SectionDetailEngine:
    """Generates cutting lines, arrows, and detail boundary symbols."""

    def __init__(self):
        self.sections: Dict[int, SectionMark] = {}
        self.details: Dict[int, DetailMark] = {}

    def create_section_mark(
        self,
        mark_id: int,
        section_name: str,
        start_pt: Tuple[float, float],
        end_pt: Tuple[float, float],
        direction: str = "LEFT",
    ) -> SectionMark:
        sm = SectionMark(
            mark_id=mark_id,
            section_name=section_name,
            cutting_start=start_pt,
            cutting_end=end_pt,
            direction=direction,
            label_start=section_name,
            label_end=section_name,
        )
        self.sections[mark_id] = sm
        return sm

    def create_detail_mark(
        self,
        mark_id: int,
        detail_name: str,
        center: Tuple[float, float],
        radius: float = 25.0,
        detail_scale: str = "1:5",
    ) -> DetailMark:
        # Leader text 30mm offset from center
        leader = (center[0] + radius + 15.0, center[1] + radius + 10.0)
        dm = DetailMark(
            mark_id=mark_id,
            detail_name=detail_name,
            center=center,
            radius=radius,
            detail_scale=detail_scale,
            leader_point=leader,
        )
        self.details[mark_id] = dm
        return dm

    def get_section_arrow_geometry(self, sm: SectionMark) -> Dict[str, Any]:
        """Calculates 2D arrow line segments at section start and end."""
        sx, sy = sm.cutting_start
        ex, ey = sm.cutting_end
        
        # Perpendicular normal vector
        dx = ex - sx
        dy = ey - sy
        L = math.sqrt(dx*dx + dy*dy) or 1.0
        # Normal
        nx = -dy / L
        ny = dx / L
        if sm.direction in ("RIGHT", "DOWN"):
            nx = -nx
            ny = -ny
            
        arrow_len = sm.arrow_length
        return {
            "start_arrow": {
                "tip": (sx + nx * arrow_len, sy + ny * arrow_len),
                "base": (sx, sy),
            },
            "end_arrow": {
                "tip": (ex + nx * arrow_len, ey + ny * arrow_len),
                "base": (ex, ey),
            },
            "cutting_line": ((sx, sy), (ex, ey)),
            "label_text": sm.title,
        }

section_detail_engine = SectionDetailEngine()
