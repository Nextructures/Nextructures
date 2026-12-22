"""
survey_sop.py

Survey Setting Out Points (SOP) & Base Plate Leveling Detailing Engine for OpenBIM / NexTructures.
Provides:
- 3D Survey benchmark & setting out point markers (SOP) with Northing, Easting, Elevation coordinates.
- Transformation between Local CAD Origin and Project Survey Geodetic Coordinates (Grid/UTM/State Plane).
- ASCII and CSV Survey Setting Out Table generation for field erection teams.
- Column base plate leveling screws and slotted horseshoe leveling shim packs for plumb alignment.
"""

from __future__ import annotations
import math
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Tuple, Any


class LevelingArrangement(str, Enum):
    CORNERS_OUTSIDE = "CORNERS_OUTSIDE"
    CORNERS_INSIDE = "CORNERS_INSIDE"


class ShimType(str, Enum):
    HORSESHOE_SLOTTED = "HORSESHOE_SLOTTED"
    FLAT_PACK = "FLAT_PACK"


@dataclass
class SurveyCoordinateSystem:
    datum_name: str = "Project Survey Datum (UTM)"
    origin_easting_m: float = 50000.0      # Easting at CAD (0, 0)
    origin_northing_m: float = 20000.0     # Northing at CAD (0, 0)
    origin_elevation_m: float = 100.0      # Elevation at CAD Z = 0
    grid_north_rotation_deg: float = 0.0   # Angle between CAD +Y and Grid North


@dataclass
class SettingOutPoint:
    id: str
    name: str
    local_x: float                         # mm in CAD
    local_y: float                         # mm in CAD
    local_z: float                         # mm in CAD
    easting: float                         # meters
    northing: float                        # meters
    elevation: float                       # meters
    description: str = ""
    is_benchmark: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "local_x": self.local_x,
            "local_y": self.local_y,
            "local_z": self.local_z,
            "easting": self.easting,
            "northing": self.northing,
            "elevation": self.elevation,
            "description": self.description,
            "is_benchmark": self.is_benchmark,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> SettingOutPoint:
        return cls(
            id=data.get("id", str(uuid.uuid4())[:8]),
            name=data.get("name", "SOP-01"),
            local_x=float(data.get("local_x", 0.0)),
            local_y=float(data.get("local_y", 0.0)),
            local_z=float(data.get("local_z", 0.0)),
            easting=float(data.get("easting", 0.0)),
            northing=float(data.get("northing", 0.0)),
            elevation=float(data.get("elevation", 0.0)),
            description=data.get("description", ""),
            is_benchmark=bool(data.get("is_benchmark", False)),
        )


class SettingOutPointManager:
    """Manages project Setting Out Points (SOP) and geodetic coordinate transformations."""

    def __init__(self, coord_sys: Optional[SurveyCoordinateSystem] = None):
        self.coord_sys = coord_sys or SurveyCoordinateSystem()
        self.points: List[SettingOutPoint] = []
        self._next_index: int = 1

    def local_to_survey(self, x_mm: float, y_mm: float, z_mm: float) -> Tuple[float, float, float]:
        """Convert local CAD millimeters to project Easting, Northing, Elevation in meters."""
        rad = math.radians(self.coord_sys.grid_north_rotation_deg)
        xm = x_mm / 1000.0
        ym = y_mm / 1000.0
        zm = z_mm / 1000.0
        
        # Standard 2D rotation: CAD +X East, +Y North (with rotation toward Grid North)
        easting = self.coord_sys.origin_easting_m + (xm * math.cos(rad) + ym * math.sin(rad))
        northing = self.coord_sys.origin_northing_m + (-xm * math.sin(rad) + ym * math.cos(rad))
        elevation = self.coord_sys.origin_elevation_m + zm
        return round(easting, 4), round(northing, 4), round(elevation, 4)

    def survey_to_local(self, easting_m: float, northing_m: float, elevation_m: float) -> Tuple[float, float, float]:
        """Convert project Easting, Northing, Elevation in meters to local CAD millimeters."""
        rad = math.radians(self.coord_sys.grid_north_rotation_deg)
        de = easting_m - self.coord_sys.origin_easting_m
        dn = northing_m - self.coord_sys.origin_northing_m
        dz = elevation_m - self.coord_sys.origin_elevation_m
        
        xm = de * math.cos(rad) - dn * math.sin(rad)
        ym = de * math.sin(rad) + dn * math.cos(rad)
        return round(xm * 1000.0, 1), round(ym * 1000.0, 1), round(dz * 1000.0, 1)

    def add_point(
        self,
        local_x: float,
        local_y: float,
        local_z: float,
        name: Optional[str] = None,
        description: str = "",
        is_benchmark: bool = False
    ) -> SettingOutPoint:
        """Add a setting out point from local CAD coordinates."""
        if not name:
            name = f"SOP-{self._next_index:02d}"
            self._next_index += 1
        
        e, n, el = self.local_to_survey(local_x, local_y, local_z)
        sop = SettingOutPoint(
            id=str(uuid.uuid4())[:8],
            name=name,
            local_x=round(local_x, 1),
            local_y=round(local_y, 1),
            local_z=round(local_z, 1),
            easting=e,
            northing=n,
            elevation=el,
            description=description,
            is_benchmark=is_benchmark
        )
        self.points.append(sop)
        return sop

    def remove_point(self, point_id: str) -> bool:
        initial_len = len(self.points)
        self.points = [p for p in self.points if p.id != point_id]
        return len(self.points) < initial_len

    def get_point(self, point_id: str) -> Optional[SettingOutPoint]:
        for p in self.points:
            if p.id == point_id:
                return p
        return None

    def export_survey_report_text(self) -> str:
        """Generate formatted monospace ASCII Setting Out Points table for site surveyors."""
        lines = [
            "=========================================================================================",
            "                       PROJECT SETTING OUT POINTS (SOP) SCHEDULE                         ",
            f" Datum: {self.coord_sys.datum_name}  |  Origin: E={self.coord_sys.origin_easting_m:.3f}m, N={self.coord_sys.origin_northing_m:.3f}m, EL={self.coord_sys.origin_elevation_m:.3f}m",
            "=========================================================================================",
            f"{'MARK':<10} {'EASTING (m)':<16} {'NORTHING (m)':<16} {'ELEVATION (m)':<15} {'TYPE':<12} {'DESCRIPTION'}",
            "-----------------------------------------------------------------------------------------"
        ]
        for p in self.points:
            pt_type = "BENCHMARK" if p.is_benchmark else "SETTING OUT"
            lines.append(f"{p.name:<10} {p.easting:<16.4f} {p.northing:<16.4f} {p.elevation:<15.4f} {pt_type:<12} {p.description}")
        lines.append("=========================================================================================")
        lines.append(f"Total Points: {len(self.points)}")
        return "\n".join(lines)

    def export_survey_report_csv(self) -> str:
        lines = ["Point Name,Easting (m),Northing (m),Elevation (m),Local X (mm),Local Y (mm),Local Z (mm),Type,Description"]
        for p in self.points:
            pt_type = "BENCHMARK" if p.is_benchmark else "SETTING OUT"
            lines.append(f'"{p.name}",{p.easting:.4f},{p.northing:.4f},{p.elevation:.4f},{p.local_x:.1f},{p.local_y:.1f},{p.local_z:.1f},"{pt_type}","{p.description}"')
        return "\n".join(lines)


@dataclass
class LevelingScrewSpec:
    screw_dia: float = 24.0             # mm (M24)
    length_mm: float = 120.0
    thread_pitch_mm: float = 3.0
    arrangement: LevelingArrangement = LevelingArrangement.CORNERS_OUTSIDE
    leveling_nut_thk: float = 19.0
    grout_space_mm: float = 50.0        # elevation gap under plate
    corner_offset_mm: float = 40.0


@dataclass
class LevelingShimSpec:
    shim_type: ShimType = ShimType.HORSESHOE_SLOTTED
    width_mm: float = 90.0
    length_mm: float = 110.0
    slot_width_mm: float = 28.0         # clearance for M24 anchor rod
    total_target_thickness_mm: float = 50.0


def calculate_shim_stack(target_thk_mm: float) -> List[float]:
    """Calculate combination of standard horseshoe shim plates (5mm, 3mm, 2mm, 1mm)."""
    stack = []
    rem = round(target_thk_mm, 1)
    for t in [5.0, 3.0, 2.0, 1.0]:
        while rem >= t - 0.05:
            stack.append(t)
            rem = round(rem - t, 1)
    if rem > 0.1:
        stack.append(rem)
    return sorted(stack, reverse=True)


def generate_leveling_screw_positions(plate_width: float, plate_height: float, spec: LevelingScrewSpec) -> List[Tuple[float, float]]:
    """Compute (x, y) coordinates of the 4 corner leveling screws relative to base plate center."""
    ox = (plate_width / 2.0) - spec.corner_offset_mm
    oy = (plate_height / 2.0) - spec.corner_offset_mm
    
    # If inside, shift inward
    if spec.arrangement == LevelingArrangement.CORNERS_INSIDE:
        ox = max(30.0, ox - 35.0)
        oy = max(30.0, oy - 35.0)
        
    return [
        (-ox, -oy),
        (ox, -oy),
        (ox, oy),
        (-ox, oy)
    ]
