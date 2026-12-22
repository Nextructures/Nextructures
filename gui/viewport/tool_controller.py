"""
tool_controller.py - Tekla Structures 2022 Modeling Tool & Snapping Controller.

Decomposed modular tool and snapping subsystem for Nextructures OpenBIM:
- Modeling tool state machine (SELECT, BEAM, COLUMN, PLATE, BOLT, WELD, REBAR, etc.)
- Tekla discrete snapping switches (Points, Midpoints, Intersections, Centers, Perpendicular, Grid, Surface)
- Orthogonal (F8) and polar constraint locking
- Direct numeric distance tracking input (typing distance e.g. "6000" + Enter)
- Active snap candidate detection and snap indicator rendering

Strict Zero-Emoji Policy Enforced.
"""

from __future__ import annotations
import math
from enum import Enum, auto
from typing import Dict, Any, Optional, Tuple, List, Callable


class ToolMode(Enum):
    """Supported interactive viewport tool modes."""
    SELECT = "SELECT"
    PAN = "PAN"
    ORBIT = "ORBIT"
    ZOOM_WINDOW = "ZOOM_WINDOW"
    CREATE_BEAM = "CREATE_BEAM"
    CREATE_COLUMN = "CREATE_COLUMN"
    CREATE_PLATE = "CREATE_PLATE"
    CREATE_POLYBEAM = "CREATE_POLYBEAM"
    CREATE_SLAB = "CREATE_SLAB"
    CREATE_BOLT = "CREATE_BOLT"
    CREATE_WELD = "CREATE_WELD"
    CREATE_REBAR = "CREATE_REBAR"
    MEASURE_DISTANCE = "MEASURE_DISTANCE"
    MEASURE_ANGLE = "MEASURE_ANGLE"
    CLIP_PLANE = "CLIP_PLANE"
    SECTION_CUT = "SECTION_CUT"


class SnapType(Enum):
    """Tekla Structures 2022 Snap Modes."""
    NONE = "NONE"
    POINT = "POINT"
    MIDPOINT = "MIDPOINT"
    INTERSECTION = "INTERSECTION"
    PERPENDICULAR = "PERPENDICULAR"
    CENTER = "CENTER"
    GRID = "GRID"
    NEAREST = "NEAREST"
    SURFACE = "SURFACE"


class SnapCandidate:
    """Represents a detected 3D snap point candidate with screen-space proximity."""
    def __init__(
        self,
        world_pt: Tuple[float, float, float],
        screen_pt: Tuple[float, float],
        snap_type: SnapType,
        source_id: Optional[Any] = None,
        distance_px: float = 0.0
    ) -> None:
        self.world_pt: Tuple[float, float, float] = world_pt
        self.screen_pt: Tuple[float, float] = screen_pt
        self.snap_type: SnapType = snap_type
        self.source_id: Optional[Any] = source_id
        self.distance_px: float = distance_px


class ViewportToolController:
    """
    Manages active tool states, user coordinate input, direct numeric distance entry,
    and snapping candidate resolution.
    """

    DEFAULT_SNAP_RADIUS_PX: float = 12.0

    def __init__(self) -> None:
        self.tool_mode: ToolMode = ToolMode.SELECT
        self.ortho_enabled: bool = False
        self.snap_radius_px: float = self.DEFAULT_SNAP_RADIUS_PX

        # Snap switches (matching Tekla Snapping Switches toolbar)
        self.snap_to_points: bool = True
        self.snap_to_lines: bool = True
        self.snap_to_midpoints: bool = True
        self.snap_to_intersections: bool = True
        self.snap_to_perpendicular: bool = True
        self.snap_to_centers: bool = True
        self.snap_to_grid: bool = True
        self.snap_to_nearest: bool = False
        self.snap_to_surface: bool = False

        # Current mouse state
        self.current_world_pos: Tuple[float, float, float] = (0.0, 0.0, 0.0)
        self.snapped_world_pos: Tuple[float, float, float] = (0.0, 0.0, 0.0)
        self.active_snap_candidate: Optional[SnapCandidate] = None

        # Multi-point creation state (e.g. beam start -> beam end)
        self.picked_points: List[Tuple[float, float, float]] = []

        # Direct Numeric Distance Tracking Input buffer (typing e.g. "6000" + Enter)
        self.numeric_input_buffer: str = ""
        self.numeric_input_active: bool = False

    def set_tool(self, mode: ToolMode) -> None:
        """Switches active viewport tool mode and resets ephemeral picking state."""
        self.tool_mode = mode
        self.picked_points.clear()
        self.cancel_numeric_input()

    def get_tool(self) -> ToolMode:
        """Returns active ToolMode enum."""
        return self.tool_mode

    def toggle_ortho(self) -> bool:
        """Toggles orthogonal tracking mode (Tekla F8 key parity)."""
        self.ortho_enabled = not self.ortho_enabled
        return self.ortho_enabled

    def set_snap_switch(self, switch_name: str, enabled: bool) -> None:
        """Sets individual snapping switch."""
        name = switch_name.lower().strip()
        attr = f"snap_to_{name}" if not name.startswith("snap_to_") else name
        if hasattr(self, attr):
            setattr(self, attr, bool(enabled))

    # -------------------------------------------------------------------------
    # Direct Numeric Distance Tracking
    # -------------------------------------------------------------------------

    def append_numeric_input(self, char: str) -> bool:
        """
        Appends typed character ('0'..'9', '.', '-', '+') to the distance tracking buffer.
        Returns True if character was accepted.
        """
        if char in "0123456789.-+":
            self.numeric_input_buffer += char
            self.numeric_input_active = True
            return True
        return False

    def backspace_numeric_input(self) -> str:
        """Removes last character from the numeric buffer."""
        if self.numeric_input_buffer:
            self.numeric_input_buffer = self.numeric_input_buffer[:-1]
        if not self.numeric_input_buffer:
            self.numeric_input_active = False
        return self.numeric_input_buffer

    def cancel_numeric_input(self) -> None:
        """Clears direct numeric distance input buffer."""
        self.numeric_input_buffer = ""
        self.numeric_input_active = False

    def evaluate_numeric_distance(self) -> Optional[float]:
        """
        Evaluates the numeric input buffer as a float distance in millimeters.
        Supports simple math like '6000+500' or '-1200'.
        """
        if not self.numeric_input_buffer:
            return None
        try:
            # Safe numeric expression evaluation
            clean = self.numeric_input_buffer.replace(" ", "")
            # Only allow digits and operators
            if all(c in "0123456789.+-*/" for c in clean):
                val = float(eval(clean, {"__builtins__": None}, {}))
                return val
        except Exception:
            pass
        return None

    def compute_numeric_target_point(
        self,
        base_pt: Tuple[float, float, float],
        cursor_pt: Tuple[float, float, float]
    ) -> Optional[Tuple[float, float, float]]:
        """
        Calculates exact 3D target point at typed distance along the vector from base_pt to cursor_pt.
        """
        dist = self.evaluate_numeric_distance()
        if dist is None:
            return None

        vx = cursor_pt[0] - base_pt[0]
        vy = cursor_pt[1] - base_pt[1]
        vz = cursor_pt[2] - base_pt[2]
        length = math.sqrt(vx * vx + vy * vy + vz * vz)
        if length < 1e-4:
            # Default along positive X axis if cursor is coincident with base
            return (base_pt[0] + dist, base_pt[1], base_pt[2])

        ux, uy, uz = vx / length, vy / length, vz / length
        target_pt = (
            base_pt[0] + ux * dist,
            base_pt[1] + uy * dist,
            base_pt[2] + uz * dist
        )
        return target_pt

    # -------------------------------------------------------------------------
    # Snapping Resolution
    # -------------------------------------------------------------------------

    def apply_ortho_constraint(
        self,
        start_pt: Tuple[float, float, float],
        curr_pt: Tuple[float, float, float]
    ) -> Tuple[float, float, float]:
        """
        Constrains curr_pt to the nearest cardinal axis (X, Y, or Z) from start_pt.
        """
        if not self.ortho_enabled:
            return curr_pt

        dx = abs(curr_pt[0] - start_pt[0])
        dy = abs(curr_pt[1] - start_pt[1])
        dz = abs(curr_pt[2] - start_pt[2])

        if dx >= dy and dx >= dz:
            return (curr_pt[0], start_pt[1], start_pt[2])
        elif dy >= dx and dy >= dz:
            return (start_pt[0], curr_pt[1], start_pt[2])
        else:
            return (start_pt[0], start_pt[1], curr_pt[2])

    def find_nearest_snap(
        self,
        mouse_screen: Tuple[float, float],
        candidates: List[SnapCandidate]
    ) -> Optional[SnapCandidate]:
        """
        Finds the closest enabled snap candidate within snap_radius_px.
        """
        valid_candidates = []
        for c in candidates:
            if c.snap_type == SnapType.POINT and not self.snap_to_points:
                continue
            if c.snap_type == SnapType.MIDPOINT and not self.snap_to_midpoints:
                continue
            if c.snap_type == SnapType.INTERSECTION and not self.snap_to_intersections:
                continue
            if c.snap_type == SnapType.PERPENDICULAR and not self.snap_to_perpendicular:
                continue
            if c.snap_type == SnapType.CENTER and not self.snap_to_centers:
                continue
            if c.snap_type == SnapType.GRID and not self.snap_to_grid:
                continue

            dx = c.screen_pt[0] - mouse_screen[0]
            dy = c.screen_pt[1] - mouse_screen[1]
            dist = math.sqrt(dx * dx + dy * dy)
            if dist <= self.snap_radius_px:
                c.distance_px = dist
                valid_candidates.append(c)

        if not valid_candidates:
            self.active_snap_candidate = None
            return None

        # Prioritize closest candidate
        valid_candidates.sort(key=lambda item: item.distance_px)
        best = valid_candidates[0]
        self.active_snap_candidate = best
        self.snapped_world_pos = best.world_pt
        return best
