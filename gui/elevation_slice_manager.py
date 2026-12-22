"""
elevation_slice_manager.py

Tekla-Authentic 2D Floor Elevation Slice Manager for OpenBIM / NexTructures.
Tracks detected elevation levels (e.g. +0, +4000, +8000, +12000, +18000, +25000, +32000 mm)
and filters 3D scene elements by active view depth range [Z - 500mm, Z + 1500mm]
for uncluttered 2D floor plan detailing.
"""

from __future__ import annotations
from typing import List, Dict, Any, Optional, Tuple, Sequence
from PySide6.QtCore import QObject, Signal


DEFAULT_ELEVATION_LEVELS: List[float] = [
    0.0,       # Ground / Base (+0 mm)
    4000.0,    # Level 1 (+4000 mm)
    8000.0,    # Level 2 (+8000 mm)
    12000.0,   # Level 3 (+12000 mm)
    18000.0,   # Level 4 (+18000 mm)
    25000.0,   # Level 5 (+25000 mm)
    32000.0,   # Level 6 / Roof (+32000 mm)
]


class ElevationSliceManager(QObject):
    """
    Manages elevation levels and view depth filtering for 2D Plan Views.
    
    Tekla Standard View Depth Range:
      Bottom offset: -500 mm (captures baseplates / seat connections just below level)
      Top offset:   +1500 mm (captures beams, slabs, purlins, mid-height braces at level)
      Active range: [Z_level - 500.0 mm, Z_level + 1500.0 mm]
    """
    active_elevation_changed = Signal(float)
    slice_enabled_changed = Signal(bool)
    levels_changed = Signal(list)
    depth_range_changed = Signal(float, float)

    def __init__(
        self,
        levels: Optional[Sequence[float]] = None,
        active_elevation: float = 0.0,
        depth_below: float = 500.0,
        depth_above: float = 1500.0,
        enabled: bool = True,
        parent: Optional[QObject] = None,
    ) -> None:
        super().__init__(parent)
        self._levels: List[float] = sorted(list(levels)) if levels is not None else list(DEFAULT_ELEVATION_LEVELS)
        if not self._levels:
            self._levels = list(DEFAULT_ELEVATION_LEVELS)
            
        self._active_elevation: float = float(active_elevation)
        self._depth_below: float = float(depth_below)
        self._depth_above: float = float(depth_above)
        self._is_enabled: bool = bool(enabled)

    # --- Properties & Getters / Setters ---

    @property
    def is_enabled(self) -> bool:
        return self._is_enabled

    @is_enabled.setter
    def is_enabled(self, val: bool) -> None:
        self.set_enabled(val)

    def set_enabled(self, enabled: bool) -> None:
        if self._is_enabled != enabled:
            self._is_enabled = bool(enabled)
            self.slice_enabled_changed.emit(self._is_enabled)

    def toggle_enabled(self) -> bool:
        self.set_enabled(not self._is_enabled)
        return self._is_enabled

    @property
    def active_elevation(self) -> float:
        return self._active_elevation

    @active_elevation.setter
    def active_elevation(self, val: float) -> None:
        self.set_active_elevation(val)

    def set_active_elevation(self, elevation: float) -> None:
        new_elev = float(elevation)
        if self._active_elevation != new_elev:
            self._active_elevation = new_elev
            self.active_elevation_changed.emit(self._active_elevation)

    def get_active_elevation(self) -> float:
        return self._active_elevation

    @property
    def depth_below(self) -> float:
        return self._depth_below

    @property
    def depth_above(self) -> float:
        return self._depth_above

    def set_depth_range(self, depth_below: float = 500.0, depth_above: float = 1500.0) -> None:
        self._depth_below = max(0.0, float(depth_below))
        self._depth_above = max(0.0, float(depth_above))
        self.depth_range_changed.emit(self._depth_below, self._depth_above)

    @property
    def levels(self) -> List[float]:
        return self.get_levels()

    def get_levels(self) -> List[float]:
        return list(self._levels)

    def set_levels(self, levels: Sequence[float]) -> None:
        if levels:
            self._levels = sorted(list(set(float(l) for l in levels)))
        else:
            self._levels = list(DEFAULT_ELEVATION_LEVELS)
        self.levels_changed.emit(self.get_levels())

    def add_level(self, elevation: float) -> None:
        elev = float(elevation)
        if elev not in self._levels:
            self._levels.append(elev)
            self._levels.sort()
            self.levels_changed.emit(self.get_levels())

    def remove_level(self, elevation: float) -> None:
        elev = float(elevation)
        if elev in self._levels and len(self._levels) > 1:
            self._levels.remove(elev)
            self.levels_changed.emit(self.get_levels())

    # --- Level Index Navigation ---

    def get_active_level_index(self) -> int:
        """Returns the index of the nearest detected level to the active elevation."""
        if not self._levels:
            return 0
        closest_idx = 0
        min_diff = float("inf")
        for i, lvl in enumerate(self._levels):
            diff = abs(lvl - self._active_elevation)
            if diff < min_diff:
                min_diff = diff
                closest_idx = i
        return closest_idx

    def set_active_level_index(self, index: int) -> float:
        """Sets active elevation by level index."""
        if not self._levels:
            return self._active_elevation
        idx = max(0, min(len(self._levels) - 1, int(index)))
        target_elev = self._levels[idx]
        self.set_active_elevation(target_elev)
        return target_elev

    def next_level(self) -> float:
        """Steps up to the next higher floor elevation level."""
        curr_idx = self.get_active_level_index()
        if curr_idx < len(self._levels) - 1:
            return self.set_active_level_index(curr_idx + 1)
        return self._active_elevation

    def prev_level(self) -> float:
        """Steps down to the next lower floor elevation level."""
        curr_idx = self.get_active_level_index()
        if curr_idx > 0:
            return self.set_active_level_index(curr_idx - 1)
        return self._active_elevation

    # --- View Depth Range Calculation ---

    def get_view_depth_range(self, target_z: Optional[float] = None) -> Tuple[float, float]:
        """
        Calculates the active view depth range [Z - depth_below, Z + depth_above].
        Default: [Z - 500 mm, Z + 1500 mm].
        """
        z = self._active_elevation if target_z is None else float(target_z)
        return (z - self._depth_below, z + self._depth_above)

    # --- Object Slicing & Filtering ---

    @staticmethod
    def get_object_z_bounds(obj: Dict[str, Any]) -> Tuple[float, float]:
        """Calculates min_z and max_z vertical bounds for a scene element."""
        sp = obj.get("start_point")
        ep = obj.get("end_point")
        dz = float(obj.get("dz", 300.0))

        if sp and ep and isinstance(sp, (list, tuple)) and isinstance(ep, (list, tuple)) and len(sp) >= 3 and len(ep) >= 3:
            sp_z = float(sp[2])
            ep_z = float(ep[2])
            min_z = min(sp_z, ep_z)
            max_z = max(sp_z, ep_z)
            if abs(max_z - min_z) < 1.0:
                # Horizontal member: expand by member depth dz
                min_z -= dz / 2.0
                max_z += dz / 2.0
            return (min_z, max_z)

        cz = float(obj.get("cz", 0.0))
        return (cz - dz / 2.0, cz + dz / 2.0)

    def is_object_in_slice(self, obj: Dict[str, Any], target_z: Optional[float] = None) -> bool:
        """
        Determines whether an object intersects the active floor level depth slice.
        Returns True if slicing is disabled or object vertical span overlaps [Z - 500, Z + 1500].
        """
        if not self._is_enabled:
            return True

        z_min, z_max = self.get_view_depth_range(target_z)
        obj_min_z, obj_max_z = self.get_object_z_bounds(obj)

        # Elements intersect if their vertical span overlaps [z_min, z_max]
        return (obj_max_z >= z_min) and (obj_min_z <= z_max)

    def filter_objects(
        self,
        objects: List[Dict[str, Any]],
        target_z: Optional[float] = None
    ) -> List[Dict[str, Any]]:
        """
        Filters a list of scene objects, returning only elements within the active elevation slice.
        If elevation slicing is disabled, returns the original list.
        """
        if not self._is_enabled:
            return list(objects)

        z_min, z_max = self.get_view_depth_range(target_z)
        filtered: List[Dict[str, Any]] = []

        for obj in objects:
            if not isinstance(obj, dict):
                continue
            obj_min_z, obj_max_z = self.get_object_z_bounds(obj)
            if (obj_max_z >= z_min) and (obj_min_z <= z_max):
                filtered.append(obj)

        return filtered

    # --- Auto-Detection from Models & Grid Systems ---

    def detect_levels_from_objects(
        self,
        objects: Sequence[Dict[str, Any]],
        cluster_tolerance: float = 200.0
    ) -> List[float]:
        """
        Dynamically detects elevation levels from scene objects (e.g. beam top/center elevations, column ends).
        Groups values within cluster_tolerance mm into distinct floor levels.
        """
        raw_z_values: List[float] = []
        for obj in objects:
            if not isinstance(obj, dict):
                continue
            sp = obj.get("start_point")
            ep = obj.get("end_point")
            if sp and ep and len(sp) >= 3 and len(ep) >= 3:
                raw_z_values.append(float(sp[2]))
                raw_z_values.append(float(ep[2]))
            
            cz = float(obj.get("cz", 0.0))
            dz = float(obj.get("dz", 0.0))
            raw_z_values.append(cz)
            if dz > 0:
                raw_z_values.append(cz - dz / 2.0)
                raw_z_values.append(cz + dz / 2.0)

        if not raw_z_values:
            return self.get_levels()

        raw_z_values.sort()
        clusters: List[float] = []
        current_cluster: List[float] = [raw_z_values[0]]

        for z in raw_z_values[1:]:
            if z - current_cluster[-1] <= cluster_tolerance:
                current_cluster.append(z)
            else:
                avg_z = sum(current_cluster) / len(current_cluster)
                # Snap to nearest 100mm for clean architectural levels
                clusters.append(round(avg_z / 100.0) * 100.0)
                current_cluster = [z]

        if current_cluster:
            avg_z = sum(current_cluster) / len(current_cluster)
            clusters.append(round(avg_z / 100.0) * 100.0)

        # Remove duplicate levels
        unique_levels = sorted(list(set(clusters)))
        if unique_levels:
            self.set_levels(unique_levels)
        return self.get_levels()

    def detect_levels_from_grid(self, grid_system: Any) -> List[float]:
        """Extracts horizontal elevation levels from a GridSystem instance."""
        if not grid_system:
            return self.get_levels()
        
        elevations = getattr(grid_system, 'elevations', [])
        levels = []
        for el in elevations:
            elev_val = getattr(el, 'elevation', None)
            if elev_val is not None:
                try:
                    levels.append(float(elev_val))
                except (ValueError, TypeError):
                    pass

        if levels:
            self.set_levels(levels)
        return self.get_levels()

    # --- Formatting Helpers ---

    def get_level_labels(self) -> List[str]:
        """Returns formatted string labels for all detected levels, e.g. ['+0', '+4000', '+8000']."""
        return [self.format_elevation_label(lvl) for lvl in self._levels]

    def get_active_level_label(self) -> str:
        """Returns formatted string label for active elevation."""
        return self.format_elevation_label(self._active_elevation)

    @staticmethod
    def format_elevation_label(z: float, include_units: bool = False) -> str:
        """Formats a float elevation into standard structural callout format, e.g. +4000 or +4000 mm."""
        z_int = int(round(z))
        sign = "+" if z_int >= 0 else ""
        text = f"{sign}{z_int}"
        if include_units:
            text += " mm"
        return text

    def get_slice_info_string(self) -> str:
        """Returns human-readable status string of the active elevation slice."""
        if not self._is_enabled:
            return "Elevation Slicing: DISABLED (All Levels Visible)"
        z_min, z_max = self.get_view_depth_range()
        active_lbl = self.get_active_level_label()
        min_lbl = self.format_elevation_label(z_min)
        max_lbl = self.format_elevation_label(z_max)
        return f"Level {active_lbl} mm [Depth: {min_lbl} to {max_lbl} mm]"
