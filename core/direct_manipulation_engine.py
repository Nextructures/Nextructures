"""
core.direct_manipulation_engine

Direct Manipulation (DM) engine mirroring Tekla.Structures.DirectManipulation and Tekla.BIM.DirectManipulation.
Provides 3D contextual grips (PointHandle, LineHandle, PlaneHandle, RotationHandle),
live measurement graphics, 3-axis transform gizmos, dynamic snapping, and contextual mini-toolbars.
Strict Zero-Emoji Policy.
"""

from __future__ import annotations
import math
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Tuple, Optional, Any, Callable


class HandleType(Enum):
    POINT = "POINT"
    START = "START"
    END = "END"
    MIDPOINT = "MIDPOINT"
    CORNER = "CORNER"
    CENTER = "CENTER"
    EDGE = "EDGE"
    FACE = "FACE"
    ROTATION = "ROTATION"


class DragConstraint(Enum):
    FREE = "FREE"
    AXIAL = "AXIAL"
    PLANAR = "PLANAR"
    NORMAL = "NORMAL"
    CIRCULAR = "CIRCULAR"


@dataclass
class Vector3:
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0

    def length(self) -> float:
        return math.sqrt(self.x * self.x + self.y * self.y + self.z * self.z)

    def normalize(self) -> Vector3:
        l = self.length()
        if l > 1e-9:
            return Vector3(self.x / l, self.y / l, self.z / l)
        return Vector3(0.0, 0.0, 0.0)

    def dot(self, other: Vector3) -> float:
        return self.x * other.x + self.y * other.y + self.z * other.z

    def cross(self, other: Vector3) -> Vector3:
        return Vector3(
            self.y * other.z - self.z * other.y,
            self.z * other.x - self.x * other.z,
            self.x * other.y - self.y * other.x
        )

    def distance_to(self, other: Vector3) -> float:
        return math.sqrt(
            (self.x - other.x) ** 2 +
            (self.y - other.y) ** 2 +
            (self.z - other.z) ** 2
        )

    def __add__(self, other: Vector3) -> Vector3:
        return Vector3(self.x + other.x, self.y + other.y, self.z + other.z)

    def __sub__(self, other: Vector3) -> Vector3:
        return Vector3(self.x - other.x, self.y - other.y, self.z - other.z)

    def __mul__(self, scalar: float) -> Vector3:
        return Vector3(self.x * scalar, self.y * scalar, self.z * scalar)

    def to_tuple(self) -> Tuple[float, float, float]:
        return (self.x, self.y, self.z)


@dataclass
class PointHandle:
    handle_id: str
    owner_id: int
    position: Vector3
    handle_type: HandleType = HandleType.POINT
    constraint: DragConstraint = DragConstraint.FREE
    constraint_axis: Vector3 = field(default_factory=lambda: Vector3(1.0, 0.0, 0.0))
    color: str = "#FFFF00"  # Tekla yellow grip
    size_pixels: int = 10
    is_hovered: bool = False
    is_selected: bool = False

    def project_drag(self, raw_delta: Vector3) -> Vector3:
        """Projects a raw mouse 3D delta according to the grip constraint."""
        if self.constraint == DragConstraint.FREE:
            return raw_delta
        elif self.constraint == DragConstraint.AXIAL:
            axis = self.constraint_axis.normalize()
            proj_len = raw_delta.dot(axis)
            return axis * proj_len
        elif self.constraint == DragConstraint.PLANAR:
            norm = self.constraint_axis.normalize()
            perp_len = raw_delta.dot(norm)
            return raw_delta - (norm * perp_len)
        return raw_delta


@dataclass
class LineHandle:
    handle_id: str
    owner_id: int
    start: Vector3
    end: Vector3
    color: str = "#00BFFF"
    thickness: int = 3
    is_hovered: bool = False

    def length(self) -> float:
        return self.start.distance_to(self.end)

    def midpoint(self) -> Vector3:
        return (self.start + self.end) * 0.5

    def direction(self) -> Vector3:
        return (self.end - self.start).normalize()


@dataclass
class RotationHandle:
    handle_id: str
    owner_id: int
    center: Vector3
    normal_axis: Vector3 = field(default_factory=lambda: Vector3(0.0, 0.0, 1.0))
    radius: float = 300.0
    color: str = "#32CD32"
    current_angle_deg: float = 0.0
    is_active: bool = False


@dataclass
class MeasurementGraphic:
    """Live interactive dimension graphic overlay during DM dragging."""
    start: Vector3
    end: Vector3
    offset_normal: Vector3 = field(default_factory=lambda: Vector3(0.0, 1.0, 0.0))
    offset_distance: float = 150.0
    text_override: Optional[str] = None
    color: str = "#00FFFF"
    is_editing: bool = False

    def get_dimension_value(self) -> float:
        return self.start.distance_to(self.end)

    def get_display_text(self) -> str:
        if self.text_override is not None:
            return self.text_override
        return f"{self.get_dimension_value():.1f}"

    def parse_inline_input(self, input_text: str) -> Optional[float]:
        """Parses inline direct manipulation input (e.g. '6000', '+500', '-200')."""
        s = input_text.strip()
        try:
            curr = self.get_dimension_value()
            if s.startswith("+"):
                delta = float(s[1:])
                return max(1.0, curr + delta)
            elif s.startswith("-"):
                delta = float(s[1:])
                return max(1.0, curr - delta)
            else:
                val = float(s)
                return max(1.0, val)
        except ValueError:
            return None


class GizmoAxis(Enum):
    X = "X"
    Y = "Y"
    Z = "Z"
    XY = "XY"
    XZ = "XZ"
    YZ = "YZ"
    ROTATE_Z = "ROTATE_Z"


@dataclass
class TransformGizmo:
    origin: Vector3 = field(default_factory=lambda: Vector3(0.0, 0.0, 0.0))
    axis_length: float = 500.0
    visible: bool = True
    active_axis: Optional[GizmoAxis] = None

    def get_axis_colors(self) -> Dict[GizmoAxis, str]:
        return {
            GizmoAxis.X: "#FF3333",  # Red
            GizmoAxis.Y: "#33FF33",  # Green
            GizmoAxis.Z: "#3388FF",  # Blue
            GizmoAxis.XY: "#FFFF33", # Yellow
            GizmoAxis.XZ: "#FF33FF", # Magenta
            GizmoAxis.YZ: "#33FFFF", # Cyan
        }

    def compute_translation(self, axis: GizmoAxis, mouse_delta: Vector3) -> Vector3:
        if axis == GizmoAxis.X:
            return Vector3(mouse_delta.x, 0.0, 0.0)
        elif axis == GizmoAxis.Y:
            return Vector3(0.0, mouse_delta.y, 0.0)
        elif axis == GizmoAxis.Z:
            return Vector3(0.0, 0.0, mouse_delta.z)
        elif axis == GizmoAxis.XY:
            return Vector3(mouse_delta.x, mouse_delta.y, 0.0)
        elif axis == GizmoAxis.XZ:
            return Vector3(mouse_delta.x, 0.0, mouse_delta.z)
        elif axis == GizmoAxis.YZ:
            return Vector3(0.0, mouse_delta.y, mouse_delta.z)
        return Vector3(0.0, 0.0, 0.0)


class SnappingEngine:
    """Dynamic 3D snapping engine for DM handles and cursor movements."""

    def __init__(self, snap_tolerance: float = 25.0) -> None:
        self.snap_tolerance = snap_tolerance
        self.orthogonal_angles = [0.0, 45.0, 90.0, 135.0, 180.0, 225.0, 270.0, 315.0]

    def snap_to_point(self, candidate: Vector3, reference_points: List[Vector3]) -> Tuple[Vector3, bool]:
        best_pt = candidate
        min_dist = self.snap_tolerance
        snapped = False
        for ref in reference_points:
            d = candidate.distance_to(ref)
            if d < min_dist:
                min_dist = d
                best_pt = ref
                snapped = True
        return (best_pt, snapped)

    def snap_to_angle(self, base: Vector3, candidate: Vector3) -> Tuple[Vector3, Optional[float]]:
        """Snaps angle in degrees in the XY plane to closest orthogonal / 45-deg increment."""
        dx = candidate.x - base.x
        dy = candidate.y - base.y
        dist = math.sqrt(dx * dx + dy * dy)
        if dist < 1e-4:
            return (candidate, None)

        angle_deg = (math.degrees(math.atan2(dy, dx)) + 360.0) % 360.0
        for target in self.orthogonal_angles:
            if abs(angle_deg - target) <= 3.0:  # 3 degree angular snap band
                rad = math.radians(target)
                snapped_pt = Vector3(
                    base.x + dist * math.cos(rad),
                    base.y + dist * math.sin(rad),
                    candidate.z
                )
                return (snapped_pt, target)
        return (candidate, None)


@dataclass
class MiniToolbarAction:
    action_id: str
    label: str
    tooltip: str
    callback_name: str
    icon_text: str = ""
    is_toggle: bool = False
    is_active: bool = False


class ContextualMiniToolbar:
    """Floating contextual toolbar for quick-action model modification."""

    def __init__(self, owner_object_id: int = 0) -> None:
        self.owner_object_id = owner_object_id
        self.position_screen: Tuple[int, int] = (100, 100)
        self.visible: bool = False
        self.actions: List[MiniToolbarAction] = [
            MiniToolbarAction("ROTATE_90", "Rotate 90", "Rotate part 90 degrees around axis", "on_rotate_90"),
            MiniToolbarAction("CHANGE_PROFILE", "Profile", "Quickly change profile string", "on_change_profile"),
            MiniToolbarAction("CHANGE_CLASS", "Class", "Cycle Tekla display class color", "on_change_class"),
            MiniToolbarAction("CREATE_CUT", "Cut", "Add cutting plane at handle", "on_create_cut"),
            MiniToolbarAction("PROPERTIES", "Props", "Open full Object Properties dialog", "on_open_properties"),
        ]

    def set_position(self, screen_x: int, screen_y: int) -> None:
        self.position_screen = (screen_x, screen_y)

    def trigger_action(self, action_id: str) -> Optional[str]:
        for act in self.actions:
            if act.action_id == action_id:
                return act.callback_name
        return None


class DirectManipulationEngine:
    """Coordinates DM handles, gizmos, dimensions, and interactions for active selection."""

    def __init__(self) -> None:
        self.handles: List[PointHandle] = []
        self.line_handles: List[LineHandle] = []
        self.rotation_handles: List[RotationHandle] = []
        self.measurement: Optional[MeasurementGraphic] = None
        self.gizmo: TransformGizmo = TransformGizmo()
        self.mini_toolbar: ContextualMiniToolbar = ContextualMiniToolbar()
        self.snapping: SnappingEngine = SnappingEngine()
        self.active_handle: Optional[PointHandle] = None
        self.is_enabled: bool = True

    def build_handles_for_part(self, part_data: Dict[str, Any]) -> None:
        """Extracts contextual DM handles from a modeled part."""
        self.handles.clear()
        self.line_handles.clear()
        self.rotation_handles.clear()

        obj_id = int(part_data.get("id", 0))
        part_type = str(part_data.get("type", "BEAM")).upper()

        sp = part_data.get("start_point", (0.0, 0.0, 0.0))
        ep = part_data.get("end_point", (6000.0, 0.0, 0.0))
        p_start = Vector3(sp[0], sp[1], sp[2])
        p_end = Vector3(ep[0], ep[1], ep[2])
        axis = (p_end - p_start).normalize()

        # Start and End Point handles
        h_start = PointHandle(
            handle_id=f"part_{obj_id}_start",
            owner_id=obj_id,
            position=p_start,
            handle_type=HandleType.START,
            constraint=DragConstraint.AXIAL,
            constraint_axis=axis,
            color="#FFFF00"
        )
        h_end = PointHandle(
            handle_id=f"part_{obj_id}_end",
            owner_id=obj_id,
            position=p_end,
            handle_type=HandleType.END,
            constraint=DragConstraint.AXIAL,
            constraint_axis=axis,
            color="#FFFF00"
        )
        p_mid = (p_start + p_end) * 0.5
        h_mid = PointHandle(
            handle_id=f"part_{obj_id}_mid",
            owner_id=obj_id,
            position=p_mid,
            handle_type=HandleType.MIDPOINT,
            constraint=DragConstraint.FREE,
            color="#00FF00"
        )

        self.handles.extend([h_start, h_end, h_mid])

        # Centerline line handle
        self.line_handles.append(LineHandle(
            handle_id=f"part_{obj_id}_centerline",
            owner_id=obj_id,
            start=p_start,
            end=p_end,
            color="#00FFFF"
        ))

        # Rotation ring at midpoint
        self.rotation_handles.append(RotationHandle(
            handle_id=f"part_{obj_id}_rot",
            owner_id=obj_id,
            center=p_mid,
            normal_axis=axis,
            radius=250.0
        ))

        # Transform Gizmo centered at midpoint
        self.gizmo.origin = p_mid

        # Setup live measurement along the member length
        self.measurement = MeasurementGraphic(start=p_start, end=p_end)

        # Contextual mini toolbar
        self.mini_toolbar.owner_object_id = obj_id
        self.mini_toolbar.visible = True

    def drag_handle(self, handle_id: str, raw_delta: Vector3, reference_points: Optional[List[Vector3]] = None) -> Vector3:
        """Applies constrained drag and returns effective delta after snapping."""
        target_handle = None
        for h in self.handles:
            if h.handle_id == handle_id:
                target_handle = h
                break

        if not target_handle:
            return raw_delta

        constrained_delta = target_handle.project_drag(raw_delta)
        new_pos = target_handle.position + constrained_delta

        # Apply point snapping if references provided
        if reference_points:
            snapped_pos, is_snapped = self.snapping.snap_to_point(new_pos, reference_points)
            if is_snapped:
                constrained_delta = snapped_pos - target_handle.position

        # Update handle position and live measurement
        target_handle.position = target_handle.position + constrained_delta
        if self.measurement:
            if target_handle.handle_type == HandleType.START:
                self.measurement.start = target_handle.position
            elif target_handle.handle_type == HandleType.END:
                self.measurement.end = target_handle.position

        return constrained_delta

    def apply_length_input(self, target_part: Dict[str, Any], new_length: float, from_start: bool = False) -> None:
        """Updates member geometry to exact specified length via DM."""
        sp = list(target_part.get("start_point", (0.0, 0.0, 0.0)))
        ep = list(target_part.get("end_point", (6000.0, 0.0, 0.0)))
        p_start = Vector3(sp[0], sp[1], sp[2])
        p_end = Vector3(ep[0], ep[1], ep[2])
        axis = (p_end - p_start).normalize()

        if from_start:
            # Move start point back from end
            new_p_start = p_end - (axis * new_length)
            target_part["start_point"] = new_p_start.to_tuple()
        else:
            # Move end point forward from start
            new_p_end = p_start + (axis * new_length)
            target_part["end_point"] = new_p_end.to_tuple()

        # Update center coordinates
        mid = (Vector3(*target_part["start_point"]) + Vector3(*target_part["end_point"])) * 0.5
        target_part["cx"] = mid.x
        target_part["cy"] = mid.y
        target_part["cz"] = mid.z
        target_part["dx"] = new_length

        # Rebuild handles
        self.build_handles_for_part(target_part)
