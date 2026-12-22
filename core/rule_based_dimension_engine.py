"""
core.rule_based_dimension_engine

Rule-based automated drawing dimensioning engine mirroring Tekla.Structures.ObjectDimensioningModel.dll.
Provides automatic dimension rule application for overall dimensions, bolt hole chains,
secondary member location, grid line references, and revision clouds.
Strict Zero-Emoji Policy.
"""

from __future__ import annotations
import math
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Any, Tuple, Optional


class DimensionRuleType(Enum):
    OVERALL = "OVERALL"
    HOLES = "HOLES"
    SECONDARIES = "SECONDARIES"
    GRID = "GRID"
    CUTS = "CUTS"


@dataclass
class DimensionPoint2D:
    x: float
    y: float
    tag: str = ""


@dataclass
class DimensionChain2D:
    rule_type: DimensionRuleType
    points: List[DimensionPoint2D]
    direction: Tuple[float, float] = (1.0, 0.0)  # (1, 0) horizontal, (0, 1) vertical
    offset_distance: float = 30.0  # mm offset from part edge
    dimension_texts: List[str] = field(default_factory=list)

    def total_length(self) -> float:
        if len(self.points) < 2:
            return 0.0
        p_first = self.points[0]
        p_last = self.points[-1]
        dx = p_last.x - p_first.x
        dy = p_last.y - p_first.y
        return math.sqrt(dx * dx + dy * dy)

    def calculate_segments(self) -> List[float]:
        segs = []
        for i in range(len(self.points) - 1):
            p1 = self.points[i]
            p2 = self.points[i + 1]
            dx = p2.x - p1.x
            dy = p2.y - p1.y
            segs.append(round(math.sqrt(dx * dx + dy * dy), 1))
        return segs


@dataclass
class RevisionCloud2D:
    bounding_box: Tuple[float, float, float, float]  # min_x, min_y, max_x, max_y
    revision_mark: str = "A"
    scallop_radius: float = 15.0
    arc_points: List[Tuple[float, float]] = field(default_factory=list)

    def generate_scallop_arcs(self) -> None:
        """Generates scallop cloud perimeter around bounding box."""
        min_x, min_y, max_x, max_y = self.bounding_box
        pad = 20.0
        x0, y0 = min_x - pad, min_y - pad
        x1, y1 = max_x + pad, max_y + pad

        self.arc_points.clear()
        # Top edge
        cur_x = x0
        while cur_x < x1:
            self.arc_points.append((cur_x, y1))
            cur_x += self.scallop_radius * 1.8
        self.arc_points.append((x1, y1))

        # Right edge
        cur_y = y1
        while cur_y > y0:
            self.arc_points.append((x1, cur_y))
            cur_y -= self.scallop_radius * 1.8
        self.arc_points.append((x1, y0))

        # Bottom edge
        cur_x = x1
        while cur_x > x0:
            self.arc_points.append((cur_x, y0))
            cur_x -= self.scallop_radius * 1.8
        self.arc_points.append((x0, y0))

        # Left edge
        cur_y = y0
        while cur_y < y1:
            self.arc_points.append((x0, cur_y))
            cur_y += self.scallop_radius * 1.8
        self.arc_points.append((x0, y1))


class RuleBasedDimensionEngine:
    """Automates 2D drawing dimension chains according to Tekla drawing styles."""

    def __init__(self, base_offset: float = 30.0, stack_spacing: float = 20.0) -> None:
        self.base_offset = base_offset
        self.stack_spacing = stack_spacing
        self.rules_enabled: Dict[DimensionRuleType, bool] = {
            DimensionRuleType.OVERALL: True,
            DimensionRuleType.HOLES: True,
            DimensionRuleType.SECONDARIES: True,
            DimensionRuleType.GRID: True,
        }

    def create_overall_dimensions(self, part_data: Dict[str, Any]) -> List[DimensionChain2D]:
        """Creates horizontal and vertical overall bounding dimensions."""
        sp = part_data.get("start_point", (0.0, 0.0, 0.0))
        ep = part_data.get("end_point", (6000.0, 0.0, 0.0))
        h = float(part_data.get("height", 300.0))

        x_min = min(sp[0], ep[0])
        x_max = max(sp[0], ep[0])
        y_min = 0.0
        y_max = h

        # Horizontal overall
        pts_h = [DimensionPoint2D(x_min, y_min, "START"), DimensionPoint2D(x_max, y_min, "END")]
        chain_h = DimensionChain2D(
            rule_type=DimensionRuleType.OVERALL,
            points=pts_h,
            direction=(1.0, 0.0),
            offset_distance=self.base_offset
        )
        chain_h.dimension_texts = [f"{x_max - x_min:.0f}"]

        # Vertical overall (depth/height)
        pts_v = [DimensionPoint2D(x_min, y_min, "BOTTOM"), DimensionPoint2D(x_min, y_max, "TOP")]
        chain_v = DimensionChain2D(
            rule_type=DimensionRuleType.OVERALL,
            points=pts_v,
            direction=(0.0, 1.0),
            offset_distance=self.base_offset
        )
        chain_v.dimension_texts = [f"{y_max - y_min:.0f}"]

        return [chain_h, chain_v]

    def create_hole_chain_dimensions(self, part_data: Dict[str, Any], hole_x_coords: List[float]) -> Optional[DimensionChain2D]:
        """Generates chain dimension from start datum through all bolt holes to end datum."""
        if not hole_x_coords:
            return None

        sp = part_data.get("start_point", (0.0, 0.0, 0.0))
        ep = part_data.get("end_point", (6000.0, 0.0, 0.0))
        x_start = min(sp[0], ep[0])
        x_end = max(sp[0], ep[0])

        all_x = sorted(list(set([x_start] + hole_x_coords + [x_end])))
        pts = [DimensionPoint2D(x, 0.0, f"HOLE_{i}") for i, x in enumerate(all_x)]

        chain = DimensionChain2D(
            rule_type=DimensionRuleType.HOLES,
            points=pts,
            direction=(1.0, 0.0),
            offset_distance=self.base_offset + self.stack_spacing
        )
        chain.dimension_texts = [f"{seg:.0f}" for seg in chain.calculate_segments()]
        return chain

    def create_secondary_part_dimensions(self, main_part: Dict[str, Any], secondary_locations_x: List[float]) -> Optional[DimensionChain2D]:
        """Creates running dimensions locating secondary connections along the main member."""
        if not secondary_locations_x:
            return None

        sp = main_part.get("start_point", (0.0, 0.0, 0.0))
        x_start = sp[0]

        all_x = sorted(list(set([x_start] + secondary_locations_x)))
        pts = [DimensionPoint2D(x, 0.0, f"SEC_{i}") for i, x in enumerate(all_x)]

        chain = DimensionChain2D(
            rule_type=DimensionRuleType.SECONDARIES,
            points=pts,
            direction=(1.0, 0.0),
            offset_distance=self.base_offset + 2 * self.stack_spacing
        )
        chain.dimension_texts = [f"{seg:.0f}" for seg in chain.calculate_segments()]
        return chain

    def generate_revision_cloud(self, modified_part: Dict[str, Any], rev_mark: str = "B") -> RevisionCloud2D:
        sp = modified_part.get("start_point", (0.0, 0.0, 0.0))
        ep = modified_part.get("end_point", (6000.0, 0.0, 0.0))
        h = float(modified_part.get("height", 300.0))

        bbox = (min(sp[0], ep[0]), 0.0, max(sp[0], ep[0]), h)
        cloud = RevisionCloud2D(bounding_box=bbox, revision_mark=rev_mark)
        cloud.generate_scallop_arcs()
        return cloud
