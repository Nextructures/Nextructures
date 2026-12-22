"""
core/snap_engine.py

Tekla Structures 2022 Snapping Engine with Multi-Switch Filtering:
Supports discrete switches:
- Master Snapping Toggle (F2)
- Endpoints / Vertices (Points)
- Midpoints
- Centers
- Intersections
- Geometry & Reference Lines
- Perpendicular
- Nearest Points
- Grid Points
"""

import math
from enum import Enum
from dataclasses import dataclass
from typing import List, Dict, Any, Optional, Callable
from PySide6.QtCore import QPointF


class SnapType(Enum):
    GRID = 1
    ENDPOINT = 2
    MIDPOINT = 3
    INTERSECTION = 4
    CENTER = 5
    PERPENDICULAR = 6
    NEAREST = 7
    LINE = 8
    NONE = 9


class SnapPoint:
    def __init__(self, x: float, y: float, z: float, snap_type: SnapType, label: str):
        self.x = x
        self.y = y
        self.z = z
        self.snap_type = snap_type
        self.label = label

    def to_tuple(self):
        return (self.x, self.y, self.z)


@dataclass
class SnapSettings:
    """Configurable snap filter switches matching Tekla Structures 2022 snapping toolbar."""
    is_enabled: bool = True           # Master snap switch (F2)
    snap_grid: bool = True            # Grid points
    snap_endpoints: bool = True       # Endpoints & vertices
    snap_midpoints: bool = True       # Edge & member midpoints
    snap_centers: bool = True         # Member centroid / circle centers
    snap_intersections: bool = True   # Grid & line intersections
    snap_lines: bool = True           # Member axes / geometry lines
    snap_perpendicular: bool = True   # Perpendicular projections
    snap_nearest: bool = True         # Nearest edge points


class SnapEngine:
    def __init__(self, settings: Optional[SnapSettings] = None):
        self.settings = settings or SnapSettings()

    def toggle_master_snap(self) -> bool:
        """Toggles master snap on/off (F2 shortcut in Tekla Structures)."""
        self.settings.is_enabled = not self.settings.is_enabled
        return self.settings.is_enabled

    def set_switch(self, switch_name: str, enabled: bool) -> None:
        """Updates a specific snap switch."""
        if hasattr(self.settings, switch_name):
            setattr(self.settings, switch_name, enabled)

    def get_snap_points(
        self,
        scene_objects: List[Dict[str, Any]],
        construction_lines: Optional[List[Dict[str, Any]]] = None,
        construction_points: Optional[List[Any]] = None,
        target_z: float = 0.0,
        radial_grid: Optional[Any] = None,
        grid_system: Optional[Any] = None
    ) -> List[SnapPoint]:
        """Collects candidate snap points filtered by active snap switches."""
        if not self.settings.is_enabled:
            return []

        points: List[SnapPoint] = []

        # 1. Grid Points & Intersections (if enabled)
        if self.settings.snap_grid:
            if radial_grid and hasattr(radial_grid, "get_intersections"):
                for item in radial_grid.get_intersections():
                    points.append(SnapPoint(
                        float(item['x']), float(item['y']), float(item.get('z', 0.0)),
                        SnapType.GRID, f"Radial Grid ({item['ring_label']}-{item['ray_label']})"
                    ))
            elif grid_system and hasattr(grid_system, "get_all_intersections"):
                for item in grid_system.get_all_intersections():
                    points.append(SnapPoint(
                        float(item['x']), float(item['y']), 0.0,
                        SnapType.GRID, f"Grid ({item['x_label']}-{item['y_label']})"
                    ))
            else:
                grid_extent = 10000
                step = 2000
                for x in range(-grid_extent, grid_extent + 1, step):
                    for y in range(-grid_extent, grid_extent + 1, step):
                        points.append(SnapPoint(x, y, 0, SnapType.GRID, "Grid"))


        # 2. Structural Object Snap Points
        for obj in scene_objects:
            cx = float(obj.get("cx", 0.0))
            cy = float(obj.get("cy", 0.0))
            cz = float(obj.get("cz", 0.0))
            dx = float(obj.get("dx", 300.0))
            dy = float(obj.get("dy", 300.0))
            dz = float(obj.get("dz", 3000.0 if obj.get("type") == "COLUMN" else 300.0))

            # Centers (Centroids)
            if self.settings.snap_centers:
                points.append(SnapPoint(cx, cy, cz, SnapType.CENTER, "Center"))

            if obj.get("type") == "COLUMN":
                # Endpoints (Top & Bottom)
                if self.settings.snap_endpoints:
                    points.append(SnapPoint(cx, cy, cz - dz / 2.0, SnapType.ENDPOINT, "Endpoint"))
                    points.append(SnapPoint(cx, cy, cz + dz / 2.0, SnapType.ENDPOINT, "Endpoint"))
                # Midpoint
                if self.settings.snap_midpoints:
                    points.append(SnapPoint(cx, cy, cz, SnapType.MIDPOINT, "Midpoint"))

            elif obj.get("type") in ["BEAM", "PLATE", "BASEPLATE", "MEMBER"]:
                # Endpoints (Start & End along dx)
                if self.settings.snap_endpoints:
                    points.append(SnapPoint(cx - dx / 2.0, cy, cz, SnapType.ENDPOINT, "Endpoint"))
                    points.append(SnapPoint(cx + dx / 2.0, cy, cz, SnapType.ENDPOINT, "Endpoint"))
                # Midpoint
                if self.settings.snap_midpoints:
                    points.append(SnapPoint(cx, cy, cz, SnapType.MIDPOINT, "Midpoint"))

        # 3. Construction Lines & Points
        if construction_lines:
            for cl in construction_lines:
                p1 = cl.get("p1")
                p2 = cl.get("p2")
                if p1 and p2:
                    if self.settings.snap_endpoints:
                        points.append(SnapPoint(float(p1[0]), float(p1[1]), float(p1[2]), SnapType.ENDPOINT, "Const Endpoint"))
                        points.append(SnapPoint(float(p2[0]), float(p2[1]), float(p2[2]), SnapType.ENDPOINT, "Const Endpoint"))
                    if self.settings.snap_midpoints:
                        points.append(SnapPoint(
                            (float(p1[0]) + float(p2[0])) / 2.0,
                            (float(p1[1]) + float(p2[1])) / 2.0,
                            (float(p1[2]) + float(p2[2])) / 2.0,
                            SnapType.MIDPOINT, "Const Midpoint"
                        ))

        if construction_points and self.settings.snap_intersections:
            for cp in construction_points:
                if len(cp) >= 3:
                    points.append(SnapPoint(float(cp[0]), float(cp[1]), float(cp[2]), SnapType.INTERSECTION, "Const Point"))

        return points

    def find_closest_snap(
        self,
        mouse_pos: QPointF,
        project_func: Callable,
        unproject_func: Callable,
        scene_objects: List[Dict[str, Any]],
        target_z: float = 0.0,
        construction_lines: Optional[List[Dict[str, Any]]] = None,
        construction_points: Optional[List[Any]] = None,
        radial_grid: Optional[Any] = None,
        grid_system: Optional[Any] = None,
        **kwargs
    ) -> SnapPoint:
        if not self.settings.is_enabled:
            ux, uy, uz = unproject_func(mouse_pos, target_z)
            return SnapPoint(ux, uy, uz, SnapType.NONE, "Plane")

        snap_points = self.get_snap_points(
            scene_objects,
            construction_lines=construction_lines,
            construction_points=construction_points,
            radial_grid=radial_grid,
            grid_system=grid_system
        )
        best_point = None
        min_dist_sq = 15 * 15  # 15px radius squared

        for sp in snap_points:
            pt2d = project_func(sp.x, sp.y, sp.z)
            dist_sq = (pt2d.x() - mouse_pos.x()) ** 2 + (pt2d.y() - mouse_pos.y()) ** 2
            if dist_sq < min_dist_sq:
                min_dist_sq = dist_sq
                best_point = sp

        if best_point is None:
            ux, uy, uz = unproject_func(mouse_pos, target_z)
            return SnapPoint(ux, uy, uz, SnapType.NONE, "Plane")

        return best_point

    def find_all_snaps_near(
        self,
        mouse_pos: QPointF,
        project_func: Callable,
        scene_objects: List[Dict[str, Any]],
        radius_px: float = 25.0,
        construction_lines: Optional[List[Dict[str, Any]]] = None,
        construction_points: Optional[List[Any]] = None
    ) -> List[SnapPoint]:
        """Returns all candidate snap points within radius_px of mouse_pos for Tekla Tab cycling."""
        if not self.settings.is_enabled:
            return []

        snap_points = self.get_snap_points(scene_objects, construction_lines, construction_points)
        radius_sq = radius_px * radius_px
        matching = []
        for sp in snap_points:
            pt2d = project_func(sp.x, sp.y, sp.z)
            dist_sq = (pt2d.x() - mouse_pos.x()) ** 2 + (pt2d.y() - mouse_pos.y()) ** 2
            if dist_sq < radius_sq:
                matching.append((dist_sq, sp))
        matching.sort(key=lambda item: item[0])
        return [item[1] for item in matching]
