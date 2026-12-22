"""
direct_manipulation.py - Tekla Structures 2022 Direct Modification (DM) Subsystem.

Decomposed modular direct manipulation subsystem for Nextructures OpenBIM:
- Interactive 3D handles (Start, End, Midpoint, Chamfer, Rotation, Leg, Bolt Pitch, Weld Length, Cut Depth)
- Constant screen-pixel handle sizing (8-10px) invariant under zoom
- Dimension draggers and associative dimension line badges
- Contextual mini-toolbar trigger coordinates and proximity tracking
- Handle dragging state machine and coordinate constraint projection

Strict Zero-Emoji Policy Enforced.
"""

from __future__ import annotations
import math
from enum import Enum, auto
from typing import Dict, Any, Optional, Tuple, List
from PySide6.QtGui import QColor


class DMHandleType(Enum):
    """Types of interactive direct manipulation handles."""
    START = "START"
    END = "END"
    MIDPOINT = "MIDPOINT"
    CHAMFER = "CHAMFER"
    ROTATION = "ROTATION"
    OFFSET = "OFFSET"
    LEG = "LEG"
    BOLT_ORIGIN = "BOLT_ORIGIN"
    BOLT_PITCH_X = "BOLT_PITCH_X"
    BOLT_PITCH_Y = "BOLT_PITCH_Y"
    WELD_START = "WELD_START"
    WELD_END = "WELD_END"
    WELD_SIZE = "WELD_SIZE"
    CUT_DEPTH = "CUT_DEPTH"


class DMHandle:
    """Represents a 3D direct modification handle with screen-space hit testing."""

    def __init__(
        self,
        handle_id: str,
        handle_type: DMHandleType,
        world_pt: Tuple[float, float, float],
        owner_id: Any,
        color: Optional[QColor] = None,
        size_px: float = 8.0,
        axis_direction: Optional[Tuple[float, float, float]] = None
    ) -> None:
        self.handle_id: str = str(handle_id)
        self.handle_type: DMHandleType = handle_type
        self.world_pt: Tuple[float, float, float] = world_pt
        self.screen_pt: Tuple[float, float] = (0.0, 0.0)
        self.owner_id: Any = owner_id
        self.color: QColor = color or QColor("#38bdf8")
        self.size_px: float = float(size_px)
        self.axis_direction: Tuple[float, float, float] = axis_direction or (1.0, 0.0, 0.0)
        self.is_hovered: bool = False
        self.is_selected: bool = False

    def hit_test(self, mouse_screen: Tuple[float, float], tolerance_px: float = 8.0) -> bool:
        """Returns True if screen mouse coordinate is within hit tolerance of handle."""
        dx = mouse_screen[0] - self.screen_pt[0]
        dy = mouse_screen[1] - self.screen_pt[1]
        dist = math.sqrt(dx * dx + dy * dy)
        return dist <= (self.size_px / 2.0 + tolerance_px)


class DMDimensionBadge:
    """Represents an associative editable dimension line and badge in 3D viewport."""

    def __init__(
        self,
        badge_id: str,
        start_world: Tuple[float, float, float],
        end_world: Tuple[float, float, float],
        dimension_value: float,
        unit: str = "mm",
        owner_id: Optional[Any] = None,
        label_prefix: str = ""
    ) -> None:
        self.badge_id: str = str(badge_id)
        self.start_world: Tuple[float, float, float] = start_world
        self.end_world: Tuple[float, float, float] = end_world
        self.dimension_value: float = float(dimension_value)
        self.unit: str = unit
        self.owner_id: Optional[Any] = owner_id
        self.label_prefix: str = label_prefix
        self.mid_screen: Tuple[float, float] = (0.0, 0.0)
        self.is_editing: bool = False

    def get_formatted_text(self) -> str:
        """Returns formatted dimension string (e.g. '6000 mm' or 'dx: 70 mm')."""
        val_str = f"{int(round(self.dimension_value))}" if abs(self.dimension_value - round(self.dimension_value)) < 1e-3 else f"{self.dimension_value:.1f}"
        if self.label_prefix:
            return f"{self.label_prefix} {val_str} {self.unit}"
        return f"{val_str} {self.unit}"


class DirectManipulationController:
    """
    Manages generation, screen updating, hit-testing, and dragging of direct modification
    handles and dimension badges for parts, bolts, welds, and cuts.
    """

    def __init__(self) -> None:
        self.handles: Dict[str, DMHandle] = {}
        self.dimension_badges: Dict[str, DMDimensionBadge] = {}
        self.active_drag_handle: Optional[DMHandle] = None
        self.drag_start_world: Optional[Tuple[float, float, float]] = None
        self.drag_current_world: Optional[Tuple[float, float, float]] = None

    def clear(self) -> None:
        """Clears all active handles and dimension badges."""
        self.handles.clear()
        self.dimension_badges.clear()
        self.active_drag_handle = None
        self.drag_start_world = None
        self.drag_current_world = None

    # -------------------------------------------------------------------------
    # Handle Generation
    # -------------------------------------------------------------------------

    def generate_part_handles(self, part_obj: Dict[str, Any]) -> List[DMHandle]:
        """
        Generates standard Tekla Direct Modification handles for a beam or column:
        - Handle 0: Start Point (Amber)
        - Handle 1: End Point (Pink)
        - Handle 2: Midpoint (Cyan)
        """
        part_id = part_obj.get("id")
        pt1 = part_obj.get("start_point") or (part_obj.get("cx", 0.0) - part_obj.get("dx", 6000.0) / 2.0, part_obj.get("cy", 0.0), part_obj.get("cz", 0.0))
        pt2 = part_obj.get("end_point") or (part_obj.get("cx", 0.0) + part_obj.get("dx", 6000.0) / 2.0, part_obj.get("cy", 0.0), part_obj.get("cz", 0.0))
        mid = ((pt1[0] + pt2[0]) / 2.0, (pt1[1] + pt2[1]) / 2.0, (pt1[2] + pt2[2]) / 2.0)

        h_start = DMHandle(
            handle_id=f"{part_id}_start",
            handle_type=DMHandleType.START,
            world_pt=(float(pt1[0]), float(pt1[1]), float(pt1[2])),
            owner_id=part_id,
            color=QColor("#f59e0b")
        )
        h_end = DMHandle(
            handle_id=f"{part_id}_end",
            handle_type=DMHandleType.END,
            world_pt=(float(pt2[0]), float(pt2[1]), float(pt2[2])),
            owner_id=part_id,
            color=QColor("#ec4899")
        )
        h_mid = DMHandle(
            handle_id=f"{part_id}_mid",
            handle_type=DMHandleType.MIDPOINT,
            world_pt=(float(mid[0]), float(mid[1]), float(mid[2])),
            owner_id=part_id,
            color=QColor("#06b6d4")
        )

        self.handles[h_start.handle_id] = h_start
        self.handles[h_end.handle_id] = h_end
        self.handles[h_mid.handle_id] = h_mid

        dx = pt2[0] - pt1[0]
        dy = pt2[1] - pt1[1]
        dz = pt2[2] - pt1[2]
        length = math.sqrt(dx * dx + dy * dy + dz * dz)
        badge = DMDimensionBadge(
            badge_id=f"{part_id}_len",
            start_world=h_start.world_pt,
            end_world=h_end.world_pt,
            dimension_value=length,
            unit="mm",
            owner_id=part_id
        )
        self.dimension_badges[badge.badge_id] = badge

        return [h_start, h_end, h_mid]

    def generate_bolt_handles(self, bolt_obj: Dict[str, Any]) -> List[DMHandle]:
        """
        Generates Direct Modification handles for a bolt group:
        - Origin point
        - Pitch X stretch dragger
        - Pitch Y stretch dragger
        """
        b_id = bolt_obj.get("id")
        cx = float(bolt_obj.get("cx", 0.0))
        cy = float(bolt_obj.get("cy", 0.0))
        cz = float(bolt_obj.get("cz", 0.0))
        pitch_x = float(bolt_obj.get("pitch_x", bolt_obj.get("dx", 70.0)) or 70.0)
        pitch_y = float(bolt_obj.get("pitch_y", bolt_obj.get("dy", 60.0)) or 60.0)

        h_origin = DMHandle(
            handle_id=f"{b_id}_origin",
            handle_type=DMHandleType.BOLT_ORIGIN,
            world_pt=(cx, cy, cz),
            owner_id=b_id,
            color=QColor("#fbbf24")  # Gold
        )
        h_pitch_x = DMHandle(
            handle_id=f"{b_id}_pitch_x",
            handle_type=DMHandleType.BOLT_PITCH_X,
            world_pt=(cx + pitch_x, cy, cz),
            owner_id=b_id,
            color=QColor("#38bdf8"),  # Cyan
            axis_direction=(1.0, 0.0, 0.0)
        )
        h_pitch_y = DMHandle(
            handle_id=f"{b_id}_pitch_y",
            handle_type=DMHandleType.BOLT_PITCH_Y,
            world_pt=(cx, cy + pitch_y, cz),
            owner_id=b_id,
            color=QColor("#38bdf8"),
            axis_direction=(0.0, 1.0, 0.0)
        )

        self.handles[h_origin.handle_id] = h_origin
        self.handles[h_pitch_x.handle_id] = h_pitch_x
        self.handles[h_pitch_y.handle_id] = h_pitch_y

        badge_x = DMDimensionBadge(
            badge_id=f"{b_id}_badge_px",
            start_world=(cx, cy, cz),
            end_world=h_pitch_x.world_pt,
            dimension_value=pitch_x,
            unit="mm",
            owner_id=b_id,
            label_prefix="px:"
        )
        badge_y = DMDimensionBadge(
            badge_id=f"{b_id}_badge_py",
            start_world=(cx, cy, cz),
            end_world=h_pitch_y.world_pt,
            dimension_value=pitch_y,
            unit="mm",
            owner_id=b_id,
            label_prefix="py:"
        )
        self.dimension_badges[badge_x.badge_id] = badge_x
        self.dimension_badges[badge_y.badge_id] = badge_y

        return [h_origin, h_pitch_x, h_pitch_y]

    def generate_weld_handles(self, weld_obj: Dict[str, Any]) -> List[DMHandle]:
        """
        Generates Direct Modification handles for a weld:
        - Weld start point
        - Weld end point
        - Weld size badge
        """
        w_id = weld_obj.get("id")
        p1 = weld_obj.get("start_point") or (0.0, 0.0, 0.0)
        p2 = weld_obj.get("end_point") or (float(weld_obj.get("dx", 200.0)), 0.0, 0.0)

        h_start = DMHandle(
            handle_id=f"{w_id}_wstart",
            handle_type=DMHandleType.WELD_START,
            world_pt=(float(p1[0]), float(p1[1]), float(p1[2])),
            owner_id=w_id,
            color=QColor("#06b6d4")
        )
        h_end = DMHandle(
            handle_id=f"{w_id}_wend",
            handle_type=DMHandleType.WELD_END,
            world_pt=(float(p2[0]), float(p2[1]), float(p2[2])),
            owner_id=w_id,
            color=QColor("#06b6d4")
        )

        self.handles[h_start.handle_id] = h_start
        self.handles[h_end.handle_id] = h_end

        dx = p2[0] - p1[0]
        dy = p2[1] - p1[1]
        dz = p2[2] - p1[2]
        length = math.sqrt(dx * dx + dy * dy + dz * dz)
        badge = DMDimensionBadge(
            badge_id=f"{w_id}_len",
            start_world=h_start.world_pt,
            end_world=h_end.world_pt,
            dimension_value=length,
            unit="mm",
            owner_id=w_id,
            label_prefix="weld:"
        )
        self.dimension_badges[badge.badge_id] = badge

        return [h_start, h_end]

    # -------------------------------------------------------------------------
    # Hit Testing & Dragging Kinematics
    # -------------------------------------------------------------------------

    def hit_test_handle(self, mouse_screen: Tuple[float, float]) -> Optional[DMHandle]:
        """Tests screen position against all handles, returning the top hovered handle."""
        for h in self.handles.values():
            if h.hit_test(mouse_screen):
                h.is_hovered = True
                return h
            else:
                h.is_hovered = False
        return None

    def start_drag(self, handle: DMHandle, start_world: Tuple[float, float, float]) -> None:
        """Begins interactive dragging of given handle."""
        self.active_drag_handle = handle
        self.drag_start_world = start_world
        self.drag_current_world = start_world
        handle.is_selected = True

    def update_drag(self, current_world: Tuple[float, float, float]) -> Tuple[float, float, float]:
        """Updates current dragged world position and returns the delta vector."""
        self.drag_current_world = current_world
        if self.active_drag_handle and self.drag_start_world:
            delta = (
                current_world[0] - self.drag_start_world[0],
                current_world[1] - self.drag_start_world[1],
                current_world[2] - self.drag_start_world[2]
            )
            return delta
        return (0.0, 0.0, 0.0)

    def end_drag(self) -> Optional[Tuple[DMHandle, Tuple[float, float, float]]]:
        """Commits handle dragging operation, returning (handle, final_delta)."""
        if self.active_drag_handle and self.drag_start_world and self.drag_current_world:
            h = self.active_drag_handle
            delta = (
                self.drag_current_world[0] - self.drag_start_world[0],
                self.drag_current_world[1] - self.drag_start_world[1],
                self.drag_current_world[2] - self.drag_start_world[2]
            )
            self.active_drag_handle.is_selected = False
            self.active_drag_handle = None
            self.drag_start_world = None
            self.drag_current_world = None
            return (h, delta)

        self.active_drag_handle = None
        self.drag_start_world = None
        self.drag_current_world = None
        return None

    # -------------------------------------------------------------------------
    # Contextual Mini-Toolbar Positioning
    # -------------------------------------------------------------------------

    @classmethod
    def calculate_mini_toolbar_anchor(
        cls,
        target_screen_pt: Tuple[float, float],
        toolbar_w: float = 240.0,
        toolbar_h: float = 40.0,
        viewport_w: float = 1200.0,
        viewport_h: float = 800.0,
        margin: float = 12.0
    ) -> Tuple[float, float]:
        """
        Calculates optimal (x, y) screen coordinates to anchor floating mini-toolbar
        adjacent to selected handle or object without viewport clipping.
        """
        tx, ty = target_screen_pt
        # Default: 16px below target, centered horizontally
        tb_x = tx - toolbar_w / 2.0
        tb_y = ty + 16.0

        # Boundary clamping horizontally
        tb_x = max(margin, min(viewport_w - toolbar_w - margin, tb_x))

        # If clipped below, flip above target
        if tb_y + toolbar_h > (viewport_h - margin):
            tb_y = max(margin, ty - toolbar_h - 16.0)

        return (tb_x, tb_y)
