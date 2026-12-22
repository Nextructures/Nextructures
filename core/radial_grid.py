"""
core/radial_grid.py

Radial / Polar / Cylindrical Grid System for NexTructures.
Full parity with Tekla Structures 2022 Radial Grids.

Supports concentric circular/arc grid rings, radial spoke rays,
elevation levels, coordinate parsing with multipliers (e.g. '0 15*6', '5000*4'),
intersection calculation, snapping, and serialization.
"""

from __future__ import annotations
import math
from typing import List, Tuple, Dict, Any, Optional

from core.grid_system import parse_tekla_coordinate_string, format_tekla_coordinate_string


class RadialGrid:
    """
    Parametric Radial / Polar Grid System.
    Represents concentric circular/arc rings and radial ray spokes.
    """
    def __init__(
        self,
        name: str = "Radial Grid",
        origin: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        radii: Optional[List[float]] = None,
        angles: Optional[List[float]] = None,
        elevations: Optional[List[float]] = None,
        ring_labels: Optional[List[str]] = None,
        ray_labels: Optional[List[str]] = None,
        elevation_labels: Optional[List[str]] = None,
        start_angle: float = 0.0,
        end_angle: float = 360.0,
        extension: float = 2000.0
    ):
        self.name = name
        self.origin_x, self.origin_y, self.origin_z = origin
        self.radii: List[float] = radii if radii is not None else [5000.0, 10000.0, 15000.0, 20000.0]
        self.angles: List[float] = angles if angles is not None else [0.0, 15.0, 30.0, 45.0, 60.0, 75.0, 90.0]
        self.elevations: List[float] = elevations if elevations is not None else [0.0, 3600.0, 7200.0]
        
        self.ring_labels: List[str] = ring_labels if ring_labels is not None else [
            chr(ord('A') + i) for i in range(len(self.radii))
        ]
        self.ray_labels: List[str] = ray_labels if ray_labels is not None else [
            str(i + 1) for i in range(len(self.angles))
        ]
        self.elevation_labels: List[str] = elevation_labels if elevation_labels is not None else [
            f"+{el/1000.0:.3f}" for el in self.elevations
        ]
        
        self.start_angle = start_angle
        self.end_angle = end_angle
        self.extension = extension

    @property
    def origin(self) -> Tuple[float, float, float]:
        return (self.origin_x, self.origin_y, self.origin_z)

    @origin.setter
    def origin(self, pt: Tuple[float, float, float]) -> None:
        self.origin_x, self.origin_y, self.origin_z = pt

    def get_intersections(self, z_level: Optional[float] = None) -> List[Dict[str, Any]]:
        """
        Computes all 3D intersection points between concentric rings and radial spokes.
        Returns a list of dicts with x, y, z, point, ring_label, ray_label, radius, angle.
        """
        intersections = []
        elevs = [z_level] if z_level is not None else (self.elevations if self.elevations else [self.origin_z])

        for z in elevs:
            for r_idx, r in enumerate(self.radii):
                ring_lbl = self.ring_labels[r_idx] if r_idx < len(self.ring_labels) else f"R{r_idx+1}"
                for a_idx, ang_deg in enumerate(self.angles):
                    ray_lbl = self.ray_labels[a_idx] if a_idx < len(self.ray_labels) else str(a_idx+1)
                    rad = math.radians(ang_deg)
                    x = self.origin_x + r * math.cos(rad)
                    y = self.origin_y + r * math.sin(rad)
                    intersections.append({
                        'ring_label': ring_lbl,
                        'ray_label': ray_lbl,
                        'point': (round(x, 2), round(y, 2), round(z, 2)),
                        'x': round(x, 2),
                        'y': round(y, 2),
                        'z': round(z, 2),
                        'radius': r,
                        'angle': ang_deg
                    })
        return intersections

    def get_arc_segments(self, num_points_per_ring: int = 48, z_level: Optional[float] = None, segments_per_arc: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Generates discretized 3D arc points for drawing each concentric ring.
        """
        arcs = []
        elevs = [z_level] if z_level is not None else (self.elevations if self.elevations else [self.origin_z])
        
        # Determine actual angular span
        min_angle = min(self.angles) if self.angles else self.start_angle
        max_angle = max(self.angles) if self.angles else self.end_angle
        if math.isclose(min_angle, 0.0) and math.isclose(max_angle, 360.0):
            span_deg = 360.0
            is_full_circle = True
        else:
            span_deg = max_angle - min_angle
            is_full_circle = False

        for z in elevs:
            for r_idx, r in enumerate(self.radii):
                if r <= 0:
                    continue
                lbl = self.ring_labels[r_idx] if r_idx < len(self.ring_labels) else f"R{r_idx+1}"
                pts = []
                if segments_per_arc is not None:
                    steps = segments_per_arc
                else:
                    steps = max(12, int(num_points_per_ring * (span_deg / 360.0)))
                for s in range(steps + 1):
                    cur_ang = min_angle + (s / float(steps)) * span_deg
                    rad = math.radians(cur_ang)
                    x = self.origin_x + r * math.cos(rad)
                    y = self.origin_y + r * math.sin(rad)
                    pts.append((round(x, 2), round(y, 2), round(z, 2)))

                arcs.append({
                    'radius': r,
                    'label': lbl,
                    'points': pts,
                    'start_pt': pts[0],
                    'end_pt': pts[-1],
                    'is_full_circle': is_full_circle,
                    'z': round(z, 2)
                })
        return arcs

    def get_ray_segments(self, extension: Optional[float] = None, z_level: Optional[float] = None) -> List[Dict[str, Any]]:
        """
        Generates 3D start and end coordinates for radial ray spokes.
        Spokes start from origin (or inner ring) and extend past the outer ring.
        """
        rays = []
        ext = extension if extension is not None else self.extension
        elevs = [z_level] if z_level is not None else (self.elevations if self.elevations else [self.origin_z])
        max_r = max(self.radii) if self.radii else 10000.0
        total_r = max_r + ext

        for z in elevs:
            for a_idx, ang_deg in enumerate(self.angles):
                lbl = self.ray_labels[a_idx] if a_idx < len(self.ray_labels) else str(a_idx+1)
                rad = math.radians(ang_deg)
                cos_a = math.cos(rad)
                sin_a = math.sin(rad)

                # Start point at center origin
                sp = (round(self.origin_x, 2), round(self.origin_y, 2), round(z, 2))
                # End point extending past outermost ring
                ep = (
                    round(self.origin_x + total_r * cos_a, 2),
                    round(self.origin_y + total_r * sin_a, 2),
                    round(z, 2)
                )

                rays.append({
                    'angle': ang_deg,
                    'label': lbl,
                    'start': sp,
                    'end': ep,
                    'radius': total_r,
                    'z': round(z, 2)
                })
        return rays

    def snap_to_grid(self, pt_or_x: Any, y: Optional[float] = None, z: Optional[float] = None, tolerance: float = 150.0) -> Optional[Tuple[float, float, float]]:
        """
        Snaps a coordinate to the nearest radial grid intersection.
        Returns: (snapped_x, snapped_y, snapped_z) or None if no intersection is within tolerance.
        """
        if isinstance(pt_or_x, (tuple, list)):
            px = float(pt_or_x[0])
            py = float(pt_or_x[1]) if len(pt_or_x) > 1 else 0.0
            pz = float(pt_or_x[2]) if len(pt_or_x) > 2 else self.origin_z
            if y is not None and isinstance(y, (int, float)):
                tolerance = float(y)
        else:
            px = float(pt_or_x)
            py = float(y) if y is not None else 0.0
            pz = float(z) if z is not None else self.origin_z

        intersections = self.get_intersections()
        best_dist = float('inf')
        best_pt = None

        for item in intersections:
            ix, iy, iz = item['x'], item['y'], item.get('z', self.origin_z)
            dist = math.sqrt((px - ix)**2 + (py - iy)**2 + (pz - iz)**2)
            if dist < best_dist and dist <= tolerance:
                best_dist = dist
                best_pt = (ix, iy, iz)

        return best_pt

    def to_dict(self) -> Dict[str, Any]:
        """Serializes radial grid to dictionary."""
        return {
            'name': self.name,
            'type': 'RADIAL_GRID',
            'origin_x': self.origin_x,
            'origin_y': self.origin_y,
            'origin_z': self.origin_z,
            'radii': list(self.radii),
            'angles': list(self.angles),
            'elevations': list(self.elevations),
            'ring_labels': list(self.ring_labels),
            'ray_labels': list(self.ray_labels),
            'elevation_labels': list(self.elevation_labels),
            'start_angle': self.start_angle,
            'end_angle': self.end_angle,
            'extension': self.extension
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> RadialGrid:
        """Deserializes radial grid from dictionary."""
        return cls(
            name=data.get('name', 'Radial Grid'),
            origin=(
                float(data.get('origin_x', 0.0)),
                float(data.get('origin_y', 0.0)),
                float(data.get('origin_z', 0.0))
            ),
            radii=[float(r) for r in data.get('radii', [5000, 10000, 15000, 20000])],
            angles=[float(a) for a in data.get('angles', [0, 15, 30, 45, 60, 75, 90])],
            elevations=[float(e) for e in data.get('elevations', [0, 3600, 7200])],
            ring_labels=[str(l) for l in data.get('ring_labels', ['A', 'B', 'C', 'D'])],
            ray_labels=[str(l) for l in data.get('ray_labels', ['1', '2', '3', '4', '5', '6', '7'])],
            elevation_labels=[str(l) for l in data.get('elevation_labels', ['+0.000', '+3.600', '+7.200'])],
            start_angle=float(data.get('start_angle', 0.0)),
            end_angle=float(data.get('end_angle', 360.0)),
            extension=float(data.get('extension', 2000.0))
        )

    @classmethod
    def create_from_tekla_strings(
        cls,
        radii_str: str,
        angles_str: str,
        elevations_str: str = "",
        ring_labels_str: str = "",
        ray_labels_str: str = "",
        elevation_labels_str: str = "",
        origin: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        extension: float = 2000.0
    ) -> RadialGrid:
        """
        Factory method to create RadialGrid from space-delimited Tekla coordinate strings.
        Example:
            radii_str: "5000.00 5000.00*3" -> [5000, 10000, 15000, 20000]
            angles_str: "0.00 15.00*6" -> [0, 15, 30, 45, 60, 75, 90]
            elevations_str: "0.00 3600.00 7200.00"
        """
        # Parse radii
        raw_radii = parse_tekla_coordinate_string(radii_str)
        radii = raw_radii

        # Parse angles
        angles = parse_tekla_coordinate_string(angles_str)

        # Parse elevations
        elevations = parse_tekla_coordinate_string(elevations_str) if elevations_str else [0.0, 3600.0, 7200.0]

        ring_labels = ring_labels_str.strip().split() if ring_labels_str.strip() else [
            chr(ord('A') + i) for i in range(len(radii))
        ]
        ray_labels = ray_labels_str.strip().split() if ray_labels_str.strip() else [
            str(i + 1) for i in range(len(angles))
        ]
        elevation_labels = elevation_labels_str.strip().split() if elevation_labels_str.strip() else [
            f"+{el/1000.0:.3f}" for el in elevations
        ]

        start_angle = min(angles) if angles else 0.0
        end_angle = max(angles) if angles else 360.0

        return cls(
            origin=origin,
            radii=radii,
            angles=angles,
            elevations=elevations,
            ring_labels=ring_labels,
            ray_labels=ray_labels,
            elevation_labels=elevation_labels,
            start_angle=start_angle,
            end_angle=end_angle,
            extension=extension
        )
