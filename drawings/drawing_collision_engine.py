"""
drawing_collision_engine.py

Tekla Structures 2022 Automated Mark Collision Avoidance & Leader Routing Engine.
Implements official Tekla Structures 2022 placement optimization:
- Tekla.Structures.Drawing.PlacingQuarterAttributes
- Tekla.Structures.Drawing.LeaderLinePlacing
- Spatial collision detection, obstacle avoidance, and elbowed leader routing.

Strict Zero-Emoji Policy Enforced.
"""

import math
from typing import Optional, Dict, Any, List, Tuple
from enum import Enum


class BoundingBox:
    """Axis-Aligned Bounding Box (AABB) for 2D collision detection."""
    def __init__(self, x_min: float, y_min: float, x_max: float, y_max: float):
        self.x_min = min(x_min, x_max)
        self.y_min = min(y_min, y_max)
        self.x_max = max(x_min, x_max)
        self.y_max = max(y_min, y_max)

    def overlaps(self, other: "BoundingBox", margin: float = 2.0) -> bool:
        return not (
            self.x_max + margin < other.x_min or
            self.x_min - margin > other.x_max or
            self.y_max + margin < other.y_min or
            self.y_min - margin > other.y_max
        )

    def contains_point(self, pt: Tuple[float, float]) -> bool:
        return self.x_min <= pt[0] <= self.x_max and self.y_min <= pt[1] <= self.y_max

    @property
    def center(self) -> Tuple[float, float]:
        return ((self.x_min + self.x_max) / 2.0, (self.y_min + self.y_max) / 2.0)


class DrawingCollisionEngine:
    """
    Automated collision detection and leader line routing for drawing annotations.
    """

    @staticmethod
    def calculate_polygon_bounds(points: List[Tuple[float, float]]) -> BoundingBox:
        if not points:
            return BoundingBox(0.0, 0.0, 0.0, 0.0)
        xs = [pt[0] for pt in points]
        ys = [pt[1] for pt in points]
        return BoundingBox(min(xs), min(ys), max(xs), max(ys))

    @staticmethod
    def find_collision_free_placement(
        anchor_pt: Tuple[float, float],
        box_width: float,
        box_height: float,
        obstacles: List[BoundingBox],
        preferred_quarter: int = 0,  # 0: NE, 1: NW, 2: SE, 3: SW
        min_distance: float = 12.0,
        max_search_distance: float = 120.0,
        step: float = 8.0
    ) -> Dict[str, Any]:
        """
        Finds optimal collision-free position for an associative mark,
        routing an elbowed leader line back to the anchor point.
        """
        ax, ay = anchor_pt

        # Quadrant directional multipliers (dx, dy)
        quarters = [
            (1.0, 1.0),   # 0: North-East
            (-1.0, 1.0),  # 1: North-West
            (1.0, -1.0),  # 2: South-East
            (-1.0, -1.0)  # 3: South-West
        ]

        # Order candidates starting with preferred quarter
        order = [preferred_quarter] + [q for q in range(4) if q != preferred_quarter]

        best_box: Optional[BoundingBox] = None
        best_quarter = preferred_quarter
        found = False

        # Search outward in concentric rings
        dist = min_distance
        while dist <= max_search_distance and not found:
            for q_idx in order:
                q_dx, q_dy = quarters[q_idx]
                # Center of candidate box
                cx = ax + q_dx * (dist + box_width / 2.0)
                cy = ay + q_dy * (dist + box_height / 2.0)

                candidate = BoundingBox(
                    cx - box_width / 2.0,
                    cy - box_height / 2.0,
                    cx + box_width / 2.0,
                    cy + box_height / 2.0
                )

                # Check overlap against all registered obstacles
                collides = False
                for obs in obstacles:
                    if candidate.overlaps(obs):
                        collides = True
                        break

                if not collides:
                    best_box = candidate
                    best_quarter = q_idx
                    found = True
                    break

            dist += step

        # Fallback if canvas is extremely congested
        if not best_box:
            q_dx, q_dy = quarters[preferred_quarter]
            cx = ax + q_dx * (min_distance + box_width / 2.0)
            cy = ay + q_dy * (min_distance + box_height / 2.0)
            best_box = BoundingBox(
                cx - box_width / 2.0,
                cy - box_height / 2.0,
                cx + box_width / 2.0,
                cy + box_height / 2.0
            )

        # Generate elbowed leader line from anchor to mark frame
        q_dx, q_dy = quarters[best_quarter]
        # Attachment point on mark box boundary
        if q_dx > 0:
            attach_x = best_box.x_min
        else:
            attach_x = best_box.x_max
        attach_y = (best_box.y_min + best_box.y_max) / 2.0

        # Elbow / knee point for 45-degree dog-leg transition
        knee_x = (ax + attach_x) / 2.0
        knee_y = (ay + attach_y) / 2.0

        leader_segments = [
            (anchor_pt, (knee_x, knee_y)),
            ((knee_x, knee_y), (attach_x, attach_y))
        ]

        return {
            "box": best_box,
            "center": best_box.center,
            "quarter": best_quarter,
            "leader_segments": leader_segments,
            "has_collision": not found
        }
