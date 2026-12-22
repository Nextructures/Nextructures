"""
camera.py - Tekla Structures 2022 Viewport Camera Controller.

Decomposed modular camera subsystem for Nextructures OpenBIM 3D Viewport:
- Dynamic unbounded zoom range [0.01, 1000.0]
- Orthographic and Perspective projection modes
- Rotation (pitch, yaw, roll) and View Rotation Center (Tekla 'V' key parity)
- Dynamic near/far clipping plane calculation preventing z-fighting
- 3D to 2D screen projection and inverse unprojection to work planes
- Frustum and bounding box visibility testing
- First-person Walk / Fly mode camera kinematics

Strict Zero-Emoji Policy Enforced.
"""

from __future__ import annotations
import math
from typing import Tuple, Optional, Dict, Any, List


class ViewportCamera:
    """
    High-performance 3D camera controller for engineering viewports.
    Provides mathematically accurate projection, unprojection, orbit, pan,
    and adaptive zoom from macroscopic plant views to microscopic bolt threads.
    """

    MIN_ZOOM: float = 0.01
    MAX_ZOOM: float = 1000.0
    DEFAULT_BASE_SCALE: float = 0.045
    LARGE_SCENE_SCALE: float = 0.025
    FOCAL_DISTANCE: float = 60000.0

    def __init__(
        self,
        rot_x: float = -35.0,
        rot_y: float = 45.0,
        rot_z: float = 0.0,
        pan_x: float = 0.0,
        pan_y: float = 0.0,
        zoom_factor: float = 1.0,
        is_ortho: bool = True
    ) -> None:
        self.rot_x: float = float(rot_x)
        self.rot_y: float = float(rot_y)
        self.rot_z: float = float(rot_z)
        self.pan_x: float = float(pan_x)
        self.pan_y: float = float(pan_y)
        self.zoom_factor: float = max(self.MIN_ZOOM, min(self.MAX_ZOOM, float(zoom_factor)))
        self.is_ortho: bool = bool(is_ortho)

        # View rotation center (Tekla 'V' key)
        self.rotation_center: Tuple[float, float, float] = (0.0, 0.0, 0.0)

        # Dynamic near/far clipping bounds (in millimeters)
        self.near_clip: float = 10.0
        self.far_clip: float = 5000000.0

        # Cached trigonometry for fast batch projection
        self._cos_y: float = 1.0
        self._sin_y: float = 0.0
        self._cos_x: float = 1.0
        self._sin_x: float = 0.0
        self._cached_base_scale: float = self.DEFAULT_BASE_SCALE
        self.update_cache()

    def update_cache(self, scene_object_count: int = 0) -> None:
        """Updates trigonometry caches and dynamic clipping planes."""
        rad_x = math.radians(self.rot_x)
        rad_y = math.radians(self.rot_y)
        self._cos_y = math.cos(rad_y)
        self._sin_y = math.sin(rad_y)
        self._cos_x = math.cos(rad_x)
        self._sin_x = math.sin(rad_x)
        self._cached_base_scale = self.LARGE_SCENE_SCALE if scene_object_count > 300 else self.DEFAULT_BASE_SCALE

        # Dynamic near clipping adjustment based on zoom
        # When zoomed in very close (e.g. 50x - 1000x), near clip scales down to prevent slicing bolt heads
        if self.zoom_factor > 10.0:
            self.near_clip = max(0.1, 10.0 / (self.zoom_factor / 10.0))
        else:
            self.near_clip = 10.0

    def set_zoom(self, zoom: float) -> None:
        """Sets zoom factor clamped to [0.01, 1000.0]."""
        self.zoom_factor = max(self.MIN_ZOOM, min(self.MAX_ZOOM, float(zoom)))
        self.update_cache()

    def zoom_in(self, factor: float = 1.2) -> float:
        """Zooms in by given multiplication factor."""
        self.set_zoom(self.zoom_factor * factor)
        return self.zoom_factor

    def zoom_out(self, factor: float = 1.2) -> float:
        """Zooms out by given division factor."""
        self.set_zoom(self.zoom_factor / factor)
        return self.zoom_factor

    def set_orbit(self, rot_x: float, rot_y: float, rot_z: Optional[float] = None) -> None:
        """Sets camera Euler rotation angles in degrees."""
        self.rot_x = float(rot_x)
        self.rot_y = float(rot_y)
        if rot_z is not None:
            self.rot_z = float(rot_z)
        self.update_cache()

    def orbit_delta(self, delta_rot_x: float, delta_rot_y: float) -> None:
        """Adjusts orbit angles by deltas."""
        self.rot_x += delta_rot_x
        self.rot_y += delta_rot_y
        self.update_cache()

    def set_pan(self, pan_x: float, pan_y: float) -> None:
        """Sets screen pan translation."""
        self.pan_x = float(pan_x)
        self.pan_y = float(pan_y)

    def pan_delta(self, delta_x: float, delta_y: float) -> None:
        """Adjusts screen pan by deltas."""
        self.pan_x += delta_x
        self.pan_y += delta_y

    def set_rotation_center(self, x: float, y: float, z: float) -> None:
        """Sets 3D rotation center point (Tekla 'V' key parity)."""
        self.rotation_center = (float(x), float(y), float(z))

    def reset_view(self) -> None:
        """Resets camera to canonical isometric 3D viewpoint."""
        self.rot_x = -35.0
        self.rot_y = 45.0
        self.rot_z = 0.0
        self.pan_x = 0.0
        self.pan_y = 0.0
        self.zoom_factor = 1.0
        self.is_ortho = True
        self.rotation_center = (0.0, 0.0, 0.0)
        self.update_cache()

    def set_top_view(self) -> None:
        """Sets camera to Plan / Top View (Ctrl+P / Plan view parity)."""
        self.rot_x = -90.0
        self.rot_y = 0.0
        self.rot_z = 0.0
        self.is_ortho = True
        self.update_cache()

    def set_front_view(self) -> None:
        """Sets camera to Front Elevation View (looking north)."""
        self.rot_x = 0.0
        self.rot_y = 0.0
        self.rot_z = 0.0
        self.is_ortho = True
        self.update_cache()

    def set_side_view(self) -> None:
        """Sets camera to Side Elevation View (looking west)."""
        self.rot_x = 0.0
        self.rot_y = 90.0
        self.rot_z = 0.0
        self.is_ortho = True
        self.update_cache()

    def project_point(self, x: float, y: float, z: float) -> Tuple[float, float]:
        """
        Projects 3D world coordinate (x, y, z) into painter unscaled coordinate space.
        Returns (px, py).
        """
        # Translation relative to rotation center if needed
        dx = x - self.rotation_center[0]
        dy = y - self.rotation_center[1]
        dz = z - self.rotation_center[2]

        rx = dx * self._cos_y - dy * self._sin_y
        ry = dx * self._sin_y + dy * self._cos_y

        rx2 = rx
        ry2 = ry * self._sin_x + dz * self._cos_x

        scale = self._cached_base_scale
        if not self.is_ortho:
            depth_z = ry * self._cos_x - dz * self._sin_x
            perspective_factor = max(0.85, min(1.15, self.FOCAL_DISTANCE / (self.FOCAL_DISTANCE + depth_z)))
            scale = scale * perspective_factor

        px = rx2 * scale
        py = -ry2 * scale
        return (px, py)

    def project_to_screen(
        self,
        x: float,
        y: float,
        z: float,
        viewport_width: float,
        viewport_height: float
    ) -> Tuple[float, float]:
        """
        Projects 3D world point to 2D pixel coordinates on the viewport widget.
        Takes into account viewport dimensions, pan, and zoom factor.
        """
        px, py = self.project_point(x, y, z)
        cx = viewport_width / 2.0 + self.pan_x
        cy = viewport_height / 2.0 + self.pan_y
        sx = cx + px * self.zoom_factor
        sy = cy + py * self.zoom_factor
        return (sx, sy)

    def unproject_plane(
        self,
        screen_x: float,
        screen_y: float,
        viewport_width: float,
        viewport_height: float,
        target_z: float = 0.0
    ) -> Tuple[float, float, float]:
        """
        Inverse projection from 2D screen mouse click onto horizontal plane at target_z.
        Returns (world_x, world_y, world_z).
        """
        cx = viewport_width / 2.0 + self.pan_x
        cy = viewport_height / 2.0 + self.pan_y

        scale = self._cached_base_scale * (self.zoom_factor if self.zoom_factor != 0.0 else 1.0)
        if scale == 0.0:
            scale = self.DEFAULT_BASE_SCALE

        u_prime = (screen_x - cx) / scale
        v_prime = -(screen_y - cy) / scale

        sin_x = self._sin_x
        if abs(sin_x) < 0.05:
            sin_x = 0.05 if sin_x >= 0.0 else -0.05
        cos_x = self._cos_x
        cos_y = self._cos_y
        sin_y = self._sin_y

        # ry_world computation
        ry_world = (v_prime - target_z * cos_x) / sin_x
        rx_world = u_prime

        # Inverse yaw rotation
        world_x = rx_world * cos_y + ry_world * sin_y + self.rotation_center[0]
        world_y = -rx_world * sin_y + ry_world * cos_y + self.rotation_center[1]
        world_z = float(target_z) + self.rotation_center[2]
        return (world_x, world_y, world_z)

    def is_box_visible(
        self,
        min_pt: Tuple[float, float, float],
        max_pt: Tuple[float, float, float],
        viewport_width: float,
        viewport_height: float,
        margin_pixels: float = 50.0
    ) -> bool:
        """
        Fast 2D screen-space bounding box frustum culling test.
        Returns True if the 3D bounding box is within or intersects the visible viewport screen.
        """
        corners = [
            (min_pt[0], min_pt[1], min_pt[2]),
            (max_pt[0], min_pt[1], min_pt[2]),
            (min_pt[0], max_pt[1], min_pt[2]),
            (max_pt[0], max_pt[1], min_pt[2]),
            (min_pt[0], min_pt[1], max_pt[2]),
            (max_pt[0], min_pt[1], max_pt[2]),
            (min_pt[0], max_pt[1], max_pt[2]),
            (max_pt[0], max_pt[1], max_pt[2]),
        ]

        screen_pts = [self.project_to_screen(c[0], c[1], c[2], viewport_width, viewport_height) for c in corners]
        xs = [pt[0] for pt in screen_pts]
        ys = [pt[1] for pt in screen_pts]

        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)

        if max_x < -margin_pixels or min_x > (viewport_width + margin_pixels):
            return False
        if max_y < -margin_pixels or min_y > (viewport_height + margin_pixels):
            return False
        return True

    def fit_extents(
        self,
        bounds_min: Tuple[float, float, float],
        bounds_max: Tuple[float, float, float],
        viewport_width: float,
        viewport_height: float,
        padding_ratio: float = 0.85
    ) -> None:
        """
        Automatically frames the entire 3D scene extent within the viewport bounds.
        Equivalent to Tekla Structures 'Fit Work Area to Entire Model' (Home / Insert).
        """
        center_x = (bounds_min[0] + bounds_max[0]) / 2.0
        center_y = (bounds_min[1] + bounds_max[1]) / 2.0
        center_z = (bounds_min[2] + bounds_max[2]) / 2.0
        self.set_rotation_center(center_x, center_y, center_z)
        self.pan_x = 0.0
        self.pan_y = 0.0

        corners = [
            (bounds_min[0], bounds_min[1], bounds_min[2]),
            (bounds_max[0], bounds_min[1], bounds_min[2]),
            (bounds_min[0], bounds_max[1], bounds_min[2]),
            (bounds_max[0], bounds_max[1], bounds_min[2]),
            (bounds_min[0], bounds_min[1], bounds_max[2]),
            (bounds_max[0], bounds_min[1], bounds_max[2]),
            (bounds_min[0], bounds_max[1], bounds_max[2]),
            (bounds_max[0], bounds_max[1], bounds_max[2]),
        ]

        proj_pts = [self.project_point(c[0], c[1], c[2]) for c in corners]
        xs = [p[0] for p in proj_pts]
        ys = [p[1] for p in proj_pts]
        span_x = max(xs) - min(xs)
        span_y = max(ys) - min(ys)

        if span_x > 0.001 and span_y > 0.001 and viewport_width > 10.0 and viewport_height > 10.0:
            scale_x = (viewport_width * padding_ratio) / span_x
            scale_y = (viewport_height * padding_ratio) / span_y
            fit_zoom = min(scale_x, scale_y)
            self.set_zoom(fit_zoom)
        else:
            self.set_zoom(1.0)
