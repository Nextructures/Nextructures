from __future__ import annotations
from typing import Optional
import math
from core.work_plane import WorkPlane

class GridLine:
    """A single grid line with label and coordinate."""
    def __init__(self, label: str, coordinate: float, 
                 direction: str = 'X',  # 'X' or 'Y'
                 is_curved: bool = False, radius: float = 0):
        self.label = label
        self.coordinate = coordinate  # mm
        self.direction = direction
        self.is_curved = is_curved
        self.radius = radius
        self.line_type: str = 'CONTINUOUS'  # or 'DASHED'
        self.color: str = '#808080'
        self.extension_above: float = 3000  # mm beyond last intersection
        self.extension_below: float = 3000

class Elevation:
    """A horizontal reference elevation."""
    def __init__(self, label: str, elevation: float, 
                 description: str = ''):
        self.label = label
        self.elevation = elevation  # mm from datum
        self.description = description

class GridSystem:
    """3D coordinate grid system for structural layout."""
    
    def __init__(self, name: str = 'Default Grid',
                 origin: tuple[float, float, float] = (0.0, 0.0, 0.0),
                 x_coords: Optional[list[float]] = None,
                 y_coords: Optional[list[float]] = None,
                 z_coords: Optional[list[float]] = None,
                 x_labels: Optional[list[str]] = None,
                 y_labels: Optional[list[str]] = None,
                 z_labels: Optional[list[str]] = None,
                 magnetic: bool = True):
        self.name = name
        self.origin_x, self.origin_y, self.origin_z = origin
        self.x_lines: list[GridLine] = []
        self.y_lines: list[GridLine] = []
        self.elevations: list[Elevation] = []
        self.rotation: float = 0.0  # degrees
        self.work_plane: WorkPlane = WorkPlane.global_plane()
        self.magnetic: bool = magnetic

        if x_coords is not None:
            for idx, c in enumerate(x_coords):
                lbl = x_labels[idx] if (x_labels and idx < len(x_labels)) else str(idx + 1)
                self.x_lines.append(GridLine(lbl, c, direction='X'))
        if y_coords is not None:
            for idx, c in enumerate(y_coords):
                lbl = y_labels[idx] if (y_labels and idx < len(y_labels)) else chr(ord('A') + idx)
                self.y_lines.append(GridLine(lbl, c, direction='Y'))
        if z_coords is not None:
            for idx, c in enumerate(z_coords):
                lbl = z_labels[idx] if (z_labels and idx < len(z_labels)) else f"+{c/1000.0:.3f}"
                self.elevations.append(Elevation(lbl, c))

    @property
    def origin(self) -> tuple[float, float, float]:
        return (self.origin_x, self.origin_y, self.origin_z)

    @origin.setter
    def origin(self, pt: tuple[float, float, float]) -> None:
        self.origin_x, self.origin_y, self.origin_z = pt

    @property
    def x_coords(self) -> list[float]:
        return [line.coordinate for line in self.x_lines]

    @property
    def y_coords(self) -> list[float]:
        return [line.coordinate for line in self.y_lines]

    @property
    def z_coords(self) -> list[float]:
        return [e.elevation for e in self.elevations]

    @property
    def x_labels(self) -> list[str]:
        return [line.label for line in self.x_lines]

    @property
    def y_labels(self) -> list[str]:
        return [line.label for line in self.y_lines]

    @property
    def z_labels(self) -> list[str]:
        return [e.label for e in self.elevations]
    
    def add_x_gridlines(self, labels: list[str], spacings: list[float]) -> None:
        """Add X-direction gridlines with labels and spacings.
        Example: labels=['A','B','C','D'], spacings=[6000, 9000, 6000]
        Creates gridlines at x=0, x=6000, x=15000, x=21000
        """
        if len(labels) != len(spacings) + 1:
            raise ValueError("Number of labels must be 1 more than number of spacings.")
        current_coord = 0.0
        for i, label in enumerate(labels):
            self.x_lines.append(GridLine(label, current_coord, direction='X'))
            if i < len(spacings):
                current_coord += spacings[i]
    
    def add_y_gridlines(self, labels: list[str], spacings: list[float]) -> None:
        """Add Y-direction gridlines with labels and spacings."""
        if len(labels) != len(spacings) + 1:
            raise ValueError("Number of labels must be 1 more than number of spacings.")
        current_coord = 0.0
        for i, label in enumerate(labels):
            self.y_lines.append(GridLine(label, current_coord, direction='Y'))
            if i < len(spacings):
                current_coord += spacings[i]
    
    def add_elevation(self, label: str, elevation: float, 
                      description: str = '') -> None:
        self.elevations.append(Elevation(label, elevation, description))
    
    def get_gridline(self, label: str) -> Optional[GridLine]:
        for gl in self.x_lines + self.y_lines:
            if gl.label == label:
                return gl
        return None
    
    def get_elevation(self, label: str) -> Optional[Elevation]:
        for el in self.elevations:
            if el.label == label:
                return el
        return None
    
    def get_coordinate(self, grid_label_x: str, grid_label_y: str) -> tuple[float, float]:
        """Get (x, y) coordinates for a grid intersection."""
        x_coord = None
        y_coord = None
        
        for gl in self.x_lines:
            if gl.label == grid_label_x:
                x_coord = gl.coordinate
                break
        
        for gl in self.y_lines:
            if gl.label == grid_label_y:
                y_coord = gl.coordinate
                break
                
        if x_coord is None or y_coord is None:
            raise ValueError(f"Grid intersection {grid_label_x}-{grid_label_y} not found.")
            
        rad = math.radians(self.rotation)
        rot_x = x_coord * math.cos(rad) - y_coord * math.sin(rad)
        rot_y = x_coord * math.sin(rad) + y_coord * math.cos(rad)
        
        return (self.origin_x + rot_x, self.origin_y + rot_y)
    
    def snap_to_grid(self, x: float, y: float, 
                     tolerance: float = 100.0) -> tuple[str, str, float, float]:
        """Snap a point to nearest grid intersection.
        Returns (x_label, y_label, snapped_x, snapped_y)
        """
        rel_x = x - self.origin_x
        rel_y = y - self.origin_y
        
        rad = math.radians(-self.rotation)
        unrot_x = rel_x * math.cos(rad) - rel_y * math.sin(rad)
        unrot_y = rel_x * math.sin(rad) + rel_y * math.cos(rad)
        
        best_x_dist = float('inf')
        best_x_label = ''
        best_x_coord = 0.0
        for gl in self.x_lines:
            dist = abs(unrot_x - gl.coordinate)
            if dist < best_x_dist:
                best_x_dist = dist
                best_x_label = gl.label
                best_x_coord = gl.coordinate
                
        best_y_dist = float('inf')
        best_y_label = ''
        best_y_coord = 0.0
        for gl in self.y_lines:
            dist = abs(unrot_y - gl.coordinate)
            if dist < best_y_dist:
                best_y_dist = dist
                best_y_label = gl.label
                best_y_coord = gl.coordinate
                
        if best_x_dist <= tolerance and best_y_dist <= tolerance:
            rad_rot = math.radians(self.rotation)
            snap_rot_x = best_x_coord * math.cos(rad_rot) - best_y_coord * math.sin(rad_rot)
            snap_rot_y = best_x_coord * math.sin(rad_rot) + best_y_coord * math.cos(rad_rot)
            return (best_x_label, best_y_label, self.origin_x + snap_rot_x, self.origin_y + snap_rot_y)
            
        return ('', '', x, y)
    
    def get_bay_size(self, x_label_1: str, x_label_2: str) -> float:
        """Get distance between two X gridlines (bay width)."""
        gl1 = self.get_gridline(x_label_1)
        gl2 = self.get_gridline(x_label_2)
        if gl1 and gl2 and gl1.direction == 'X' and gl2.direction == 'X':
            return abs(gl1.coordinate - gl2.coordinate)
        raise ValueError("Invalid grid labels for X direction.")
    
    def get_all_intersections(self) -> list[dict]:
        """Get all grid intersection points."""
        intersections = []
        for xl in self.x_lines:
            for yl in self.y_lines:
                x_coord, y_coord = self.get_coordinate(xl.label, yl.label)
                intersections.append({
                    'x_label': xl.label,
                    'y_label': yl.label,
                    'x': x_coord,
                    'y': y_coord
                })
        return intersections

    def get_grid_lines(self, z: float = 0.0) -> list[dict]:
        """
        Generates 3D grid line dictionary segments for 3D viewport rendering.
        Each segment dict contains 'start', 'end', 'label', 'direction', 'is_major'.
        """
        lines = []
        if not self.x_lines and not self.y_lines:
            return lines

        min_x = min([gl.coordinate for gl in self.x_lines]) if self.x_lines else 0.0
        max_x = max([gl.coordinate for gl in self.x_lines]) if self.x_lines else 12000.0
        min_y = min([gl.coordinate for gl in self.y_lines]) if self.y_lines else 0.0
        max_y = max([gl.coordinate for gl in self.y_lines]) if self.y_lines else 12000.0

        ext = 2500.0
        # X grid lines run parallel to Y axis
        for gl in self.x_lines:
            sp = (self.origin_x + gl.coordinate, self.origin_y + min_y - ext, z)
            ep = (self.origin_x + gl.coordinate, self.origin_y + max_y + ext, z)
            lines.append({
                'start': sp,
                'end': ep,
                'label': gl.label,
                'direction': 'X',
                'is_major': True,
                'coordinate': gl.coordinate
            })

        # Y grid lines run parallel to X axis
        for gl in self.y_lines:
            sp = (self.origin_x + min_x - ext, self.origin_y + gl.coordinate, z)
            ep = (self.origin_x + max_x + ext, self.origin_y + gl.coordinate, z)
            lines.append({
                'start': sp,
                'end': ep,
                'label': gl.label,
                'direction': 'Y',
                'is_major': True,
                'coordinate': gl.coordinate
            })

        return lines
    
    @classmethod
    def create_rectangular_grid(cls, 
                                 x_count: int, x_spacing: float,
                                 y_count: int, y_spacing: float,
                                 x_labels: list[str] = None,
                                 y_labels: list[str] = None) -> GridSystem:
        """Factory method for regular rectangular grids.
        Default labels: X = ['A','B','C'...], Y = ['1','2','3'...]
        """
        grid = cls()
        if not x_labels:
            x_labels = [chr(ord('A') + i) for i in range(x_count)]
        if not y_labels:
            y_labels = [str(i + 1) for i in range(y_count)]
            
        x_spacings = [x_spacing] * (x_count - 1)
        y_spacings = [y_spacing] * (y_count - 1)
        
        grid.add_x_gridlines(x_labels[:x_count], x_spacings)
        grid.add_y_gridlines(y_labels[:y_count], y_spacings)
        return grid
    
    @classmethod
    def create_from_spacings(cls,
                              x_labels: list[str], x_spacings: list[float],
                              y_labels: list[str], y_spacings: list[float]) -> GridSystem:
        """Factory method from explicit spacings."""
        grid = cls()
        grid.add_x_gridlines(x_labels, x_spacings)
        grid.add_y_gridlines(y_labels, y_spacings)
        return grid

    def to_dict(self) -> dict:
        """Serialize grid system to dictionary."""
        return {
            'name': self.name,
            'origin_x': self.origin_x,
            'origin_y': self.origin_y,
            'origin_z': self.origin_z,
            'rotation': self.rotation,
            'x_lines': [
                {
                    'label': gl.label,
                    'coordinate': gl.coordinate,
                    'direction': gl.direction,
                    'extension_above': gl.extension_above,
                    'extension_below': gl.extension_below
                }
                for gl in self.x_lines
            ],
            'y_lines': [
                {
                    'label': gl.label,
                    'coordinate': gl.coordinate,
                    'direction': gl.direction,
                    'extension_above': gl.extension_above,
                    'extension_below': gl.extension_below
                }
                for gl in self.y_lines
            ],
            'elevations': [
                {
                    'label': el.label,
                    'elevation': el.elevation,
                    'description': el.description
                }
                for el in self.elevations
            ]
        }

    @classmethod
    def from_dict(cls, data: dict) -> GridSystem:
        """Deserialize grid system from dictionary."""
        grid = cls(name=data.get('name', 'Default Grid'))
        grid.origin_x = float(data.get('origin_x', 0.0))
        grid.origin_y = float(data.get('origin_y', 0.0))
        grid.origin_z = float(data.get('origin_z', 0.0))
        grid.rotation = float(data.get('rotation', 0.0))

        for xl in data.get('x_lines', []):
            gl = GridLine(xl['label'], float(xl['coordinate']), direction='X')
            gl.extension_above = float(xl.get('extension_above', 3000.0))
            gl.extension_below = float(xl.get('extension_below', 3000.0))
            grid.x_lines.append(gl)

        for yl in data.get('y_lines', []):
            gl = GridLine(yl['label'], float(yl['coordinate']), direction='Y')
            gl.extension_above = float(yl.get('extension_above', 3000.0))
            gl.extension_below = float(yl.get('extension_below', 3000.0))
            grid.y_lines.append(gl)

        for el in data.get('elevations', []):
            grid.elevations.append(Elevation(el['label'], float(el['elevation']), el.get('description', '')))

        return grid

    @classmethod
    def create_from_tekla_strings(
        cls,
        x_coords_str: str,
        y_coords_str: str,
        z_coords_str: str = "",
        x_labels_str: str = "",
        y_labels_str: str = "",
        z_labels_str: str = "",
        origin: tuple[float, float, float] = (0.0, 0.0, 0.0),
        ext_above: float = 2000.0,
        ext_below: float = 2000.0
    ) -> GridSystem:
        """
        Creates a GridSystem from Tekla-style space-delimited coordinate strings.
        Example:
            x_coords_str: "0.00 6000.00*3 8000.00"
            y_coords_str: "0.00 6000.00 8000.00"
            z_coords_str: "0.00 3600.00 7200.00"
            x_labels_str: "1 2 3 4 5"
            y_labels_str: "A B C"
            z_labels_str: "+0.000 +3.600 +7.200"
        """
        grid = cls()
        grid.origin_x, grid.origin_y, grid.origin_z = origin

        x_coords = parse_tekla_coordinate_string(x_coords_str)
        y_coords = parse_tekla_coordinate_string(y_coords_str)
        z_coords = parse_tekla_coordinate_string(z_coords_str) if z_coords_str else []

        x_labels = x_labels_str.strip().split() if x_labels_str.strip() else [str(i + 1) for i in range(len(x_coords))]
        y_labels = y_labels_str.strip().split() if y_labels_str.strip() else [chr(ord('A') + i) for i in range(len(y_coords))]
        z_labels = z_labels_str.strip().split() if z_labels_str.strip() else [f"+{c/1000.0:.3f}" for c in z_coords]

        for i, c in enumerate(x_coords):
            lbl = x_labels[i] if i < len(x_labels) else str(i + 1)
            gl = GridLine(lbl, c, direction='X')
            gl.extension_above = ext_above
            gl.extension_below = ext_below
            grid.x_lines.append(gl)

        for j, c in enumerate(y_coords):
            lbl = y_labels[j] if j < len(y_labels) else chr(ord('A') + j)
            gl = GridLine(lbl, c, direction='Y')
            gl.extension_above = ext_above
            gl.extension_below = ext_below
            grid.y_lines.append(gl)

        for k, c in enumerate(z_coords):
            lbl = z_labels[k] if k < len(z_labels) else f"+{c/1000.0:.3f}"
            grid.elevations.append(Elevation(lbl, c))

        return grid


def parse_tekla_coordinate_string(coord_str: str) -> list[float]:
    """
    Parses a Tekla Structures space-delimited coordinate string into cumulative coordinates.
    Supports multiplier syntax: '6000*3' or '3*6000'.
    The first token is the start coordinate; subsequent tokens are added cumulatively.
    Example:
        '0.00 6000.00*3 8000.00' -> [0.0, 6000.0, 12000.0, 18000.0, 26000.0]
    """
    tokens = coord_str.strip().split()
    if not tokens:
        return [0.0]

    coords: list[float] = []
    
    # First token is the start coordinate
    try:
        first_val = float(tokens[0])
        coords.append(first_val)
    except ValueError:
        coords.append(0.0)

    current_coord = coords[0]

    for token in tokens[1:]:
        if '*' in token:
            parts = token.split('*')
            if len(parts) == 2:
                try:
                    # Could be count*val or val*count
                    p0 = float(parts[0])
                    p1 = float(parts[1])
                    if p0.is_integer() and not p1.is_integer():
                        count, val = int(p0), p1
                    elif p1.is_integer() and not p0.is_integer():
                        val, count = p0, int(p1)
                    else:
                        # If both are integers or both floats, convention: smaller is count or 2nd is count
                        val, count = (p0, int(p1)) if p1 < 100 else (p1, int(p0))
                    
                    for _ in range(max(1, count)):
                        current_coord += val
                        coords.append(round(current_coord, 2))
                except ValueError:
                    pass
        else:
            try:
                val = float(token)
                current_coord += val
                coords.append(round(current_coord, 2))
            except ValueError:
                pass

    return coords


def format_tekla_coordinate_string(coords: list[float]) -> str:
    """
    Formats cumulative coordinates into a compact Tekla-style string with multipliers.
    Example:
        [0.0, 6000.0, 12000.0, 18000.0, 26000.0] -> '0.00 6000.00*3 8000.00'
    """
    if not coords:
        return "0.00"
    if len(coords) == 1:
        return f"{coords[0]:.2f}"

    spacings: list[float] = []
    for i in range(len(coords) - 1):
        spacings.append(round(coords[i+1] - coords[i], 2))

    # Group repeated consecutive spacings
    tokens = [f"{coords[0]:.2f}"]
    idx = 0
    while idx < len(spacings):
        val = spacings[idx]
        count = 1
        while idx + count < len(spacings) and math.isclose(spacings[idx + count], val, abs_tol=0.01):
            count += 1
        
        if count > 1:
            tokens.append(f"{val:.2f}*{count}")
        else:
            tokens.append(f"{val:.2f}")
        idx += count

    return " ".join(tokens)

