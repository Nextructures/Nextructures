"""
Multi-Storey Elevation Level & Storey Manager Engine.
Manages building storey datum levels, elevations, floor-to-floor heights,
and spatial filtering of structural objects by storey slice.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
import math


def format_elevation_string(elevation_mm: float) -> str:
    """Formats elevation in millimeters to standard Tekla-style meter datum string, e.g. '+3.600m'."""
    val_m = elevation_mm / 1000.0
    sign = "+" if val_m >= 0 else "-"
    return f"{sign}{abs(val_m):.3f}m"


@dataclass
class StoreyLevel:
    """Single building storey elevation level datum."""
    name: str
    elevation: float                 # Elevation Z in mm
    height: float = 3600.0           # Floor-to-floor height in mm
    is_active: bool = False
    color: str = "#0284c7"
    description: str = ""

    @property
    def formatted_elevation(self) -> str:
        return format_elevation_string(self.elevation)

    @property
    def elevation_m(self) -> float:
        return self.elevation / 1000.0

    @property
    def height_m(self) -> float:
        return self.height / 1000.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "elevation": self.elevation,
            "height": self.height,
            "is_active": self.is_active,
            "color": self.color,
            "description": self.description,
            "formatted_elevation": self.formatted_elevation,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "StoreyLevel":
        return cls(
            name=str(data.get("name", "LEVEL")),
            elevation=float(data.get("elevation", 0.0)),
            height=float(data.get("height", 3600.0)),
            is_active=bool(data.get("is_active", False)),
            color=str(data.get("color", "#0284c7")),
            description=str(data.get("description", "")),
        )


class StoreyManager:
    """Manages building elevation levels and spatial filtering."""

    def __init__(self, levels: Optional[List[StoreyLevel]] = None):
        if levels is not None:
            self._levels = list(levels)
        else:
            self._levels = []
            self.generate_default_building_levels(num_storeys=3, storey_height=3600.0, base_elevation=0.0)
        self._sort_and_recalc_heights()

    @property
    def levels(self) -> List[StoreyLevel]:
        return self._levels

    def _sort_and_recalc_heights(self):
        """Sorts levels by elevation ascending and calculates heights between consecutive storeys."""
        self._levels.sort(key=lambda lvl: lvl.elevation)
        for i in range(len(self._levels) - 1):
            self._levels[i].height = self._levels[i + 1].elevation - self._levels[i].elevation

    def add_level(self, name: str, elevation: float, height: float = 3600.0, description: str = "") -> StoreyLevel:
        lvl = StoreyLevel(name=name, elevation=elevation, height=height, description=description)
        self._levels.append(lvl)
        self._sort_and_recalc_heights()
        return lvl

    def remove_level(self, index: int) -> bool:
        if 0 <= index < len(self._levels):
            del self._levels[index]
            self._sort_and_recalc_heights()
            return True
        return False

    def get_level(self, index: int) -> Optional[StoreyLevel]:
        if 0 <= index < len(self._levels):
            return self._levels[index]
        return None

    def get_active_level(self) -> Optional[StoreyLevel]:
        for lvl in self._levels:
            if lvl.is_active:
                return lvl
        return self._levels[0] if self._levels else None

    def set_active_level(self, index: int) -> bool:
        if 0 <= index < len(self._levels):
            for i, lvl in enumerate(self._levels):
                lvl.is_active = (i == index)
            return True
        return False

    def generate_default_building_levels(self, num_storeys: int = 3, storey_height: float = 3600.0, base_elevation: float = 0.0):
        """Generates standard levels: Foundation / Ground, Level 1, Level 2..., Roof."""
        self._levels = []
        for i in range(num_storeys + 1):
            elev = base_elevation + i * storey_height
            if i == 0:
                name = "LEVEL 0 - FOUNDATION / GROUND"
            elif i == num_storeys:
                name = f"LEVEL {i} - ROOF LEVEL"
            else:
                name = f"LEVEL {i} - STOREY {i}"
            lvl = StoreyLevel(name=name, elevation=elev, height=storey_height, is_active=(i == 0))
            self._levels.append(lvl)
        self._sort_and_recalc_heights()

    def get_objects_in_storey(self, level_index: int, objects: List[Dict[str, Any]], tolerance: float = 100.0) -> List[Dict[str, Any]]:
        """
        Returns all scene objects located within the elevation slice of the specified storey.
        Z range: [Z_level - tol, Z_next_level + tol] (or [Z_level - tol, Z_level + height + tol] for top level).
        """
        lvl = self.get_level(level_index)
        if not lvl:
            return []

        z_min = lvl.elevation - tolerance
        if level_index < len(self._levels) - 1:
            z_max = self._levels[level_index + 1].elevation + tolerance
        else:
            z_max = lvl.elevation + lvl.height + tolerance

        results = []
        for obj in objects:
            # Check centroid cz if available
            cz = obj.get("cz")
            if cz is not None:
                cz_val = float(cz)
                if z_min <= cz_val <= z_max:
                    results.append(obj)
                    continue

            # Check start_pos / end_pos
            sp = obj.get("start_pos")
            ep = obj.get("end_pos")
            if sp and ep:
                obj_z_min = min(float(sp[2]), float(ep[2]))
                obj_z_max = max(float(sp[2]), float(ep[2]))
                # Check bounding overlap
                if not (obj_z_max < z_min or obj_z_min > z_max):
                    results.append(obj)
                    continue

        return results

    def to_dict(self) -> Dict[str, Any]:
        return {
            "levels": [lvl.to_dict() for lvl in self._levels]
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "StoreyManager":
        raw_levels = data.get("levels", [])
        levels = [StoreyLevel.from_dict(d) for d in raw_levels]
        return cls(levels=levels)
