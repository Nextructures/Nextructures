"""core/mark_placement_engine.py
Tekla Structures 2022 Collision-Avoidance Part, Bolt, and Weld Mark Placement Engine.
Iteratively optimizes 2D mark positions with leader lines and repulsive forces to prevent text overlaps.
Strictly adheres to Zero-Emoji Policy.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Tuple
import math

@dataclass
class DrawingMark:
    """Individual 2D drawing annotation mark."""
    mark_id: int
    mark_type: str                     # "PART_MARK", "BOLT_MARK", "WELD_MARK"
    text: str
    anchor_2d: Tuple[float, float]     # (u, v) attachment on object
    box_pos_2d: Tuple[float, float]    # (u, v) top-left of text box
    box_width: float = 40.0            # mm
    box_height: float = 12.0           # mm
    has_leader: bool = True
    leader_points: List[Tuple[float, float]] = field(default_factory=list)

    @property
    def bounds(self) -> Tuple[float, float, float, float]:
        """Returns (min_u, min_v, max_u, max_v)."""
        u, v = self.box_pos_2d
        return (u, v, u + self.box_width, v + self.box_height)

class MarkPlacementEngine:
    """Collision-avoidance layout optimizer for drawing marks."""

    def __init__(self, char_width: float = 2.5, line_height: float = 10.0, margin: float = 15.0):
        self.char_width = char_width
        self.line_height = line_height
        self.margin = margin

    def create_mark(
        self,
        mark_id: int,
        mark_type: str,
        text: str,
        anchor_2d: Tuple[float, float],
        preferred_offset: Tuple[float, float] = (25.0, 20.0),
    ) -> DrawingMark:
        """Constructs mark with calculated text bounding box."""
        w = max(20.0, len(text) * self.char_width + 6.0)
        h = self.line_height + 4.0
        pos = (anchor_2d[0] + preferred_offset[0], anchor_2d[1] + preferred_offset[1])
        
        mark = DrawingMark(
            mark_id=mark_id,
            mark_type=mark_type,
            text=text,
            anchor_2d=anchor_2d,
            box_pos_2d=pos,
            box_width=w,
            box_height=h,
        )
        self._update_leader(mark)
        return mark

    def _update_leader(self, mark: DrawingMark):
        """Updates leader line from anchor point to closest box border."""
        au, av = mark.anchor_2d
        bu, bv = mark.box_pos_2d
        bw, bh = mark.box_width, mark.box_height
        
        # Connect to bottom-left or bottom-center of box
        target_u = bu
        target_v = bv
        if au > bu + bw:
            target_u = bu + bw
        elif au > bu:
            target_u = (bu + bu + bw) / 2.0
            
        mark.leader_points = [
            (au, av),
            (target_u, target_v),
            (target_u + (10.0 if au <= bu else -10.0), target_v) # horizontal underline
        ]

    def resolve_mark_collisions(self, marks: List[DrawingMark], max_iterations: int = 25) -> List[DrawingMark]:
        """Applies repulsive forces between overlapping marks to achieve zero overlap."""
        n = len(marks)
        if n < 2:
            return marks

        for _ in range(max_iterations):
            has_overlap = False
            for i in range(n):
                for j in range(i + 1, n):
                    m1 = marks[i]
                    m2 = marks[j]
                    
                    b1 = m1.bounds
                    b2 = m2.bounds
                    
                    overlap_u = min(b1[2], b2[2]) - max(b1[0], b2[0])
                    overlap_v = min(b1[3], b2[3]) - max(b1[1], b2[1])
                    
                    if overlap_u > 0 and overlap_v > 0:
                        has_overlap = True
                        # Displace along minimal overlap direction
                        if overlap_u < overlap_v:
                            shift = (overlap_u + 5.0) / 2.0
                            if m1.box_pos_2d[0] < m2.box_pos_2d[0]:
                                m1.box_pos_2d = (m1.box_pos_2d[0] - shift, m1.box_pos_2d[1])
                                m2.box_pos_2d = (m2.box_pos_2d[0] + shift, m2.box_pos_2d[1])
                            else:
                                m1.box_pos_2d = (m1.box_pos_2d[0] + shift, m1.box_pos_2d[1])
                                m2.box_pos_2d = (m2.box_pos_2d[0] - shift, m2.box_pos_2d[1])
                        else:
                            shift = (overlap_v + 5.0) / 2.0
                            if m1.box_pos_2d[1] < m2.box_pos_2d[1]:
                                m1.box_pos_2d = (m1.box_pos_2d[0], m1.box_pos_2d[1] - shift)
                                m2.box_pos_2d = (m2.box_pos_2d[0], m2.box_pos_2d[1] + shift)
                            else:
                                m1.box_pos_2d = (m1.box_pos_2d[0], m1.box_pos_2d[1] + shift)
                                m2.box_pos_2d = (m2.box_pos_2d[0], m2.box_pos_2d[1] - shift)
                        
                        self._update_leader(m1)
                        self._update_leader(m2)
            if not has_overlap:
                break
        return marks

mark_placement_engine = MarkPlacementEngine()
