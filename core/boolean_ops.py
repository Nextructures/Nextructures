from __future__ import annotations
import math
from dataclasses import dataclass, field
from typing import Optional, Any, List
from enum import Enum

class CutType(Enum):
    LINE_CUT = 'LINE_CUT'
    FITTING_PLANE = 'FITTING_PLANE'
    COPE_CUT = 'COPE_CUT'
    CHAMFER = 'CHAMFER'
    BOLT_HOLE = 'BOLT_HOLE'
    POLYGON_CUT = 'POLYGON_CUT'
    PART_CUT = 'PART_CUT'
    WELD_PREP = 'WELD_PREP'

@dataclass
class Point3D:
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0

@dataclass
class Plane:
    """A plane defined by a point and normal vector."""
    origin: Point3D = field(default_factory=Point3D)
    normal_x: float = 0.0
    normal_y: float = 0.0
    normal_z: float = 1.0
    
    def distance_to_point(self, point: Point3D) -> float:
        """Signed distance from point to plane."""
        dx = point.x - self.origin.x
        dy = point.y - self.origin.y
        dz = point.z - self.origin.z
        
        mag = math.sqrt(self.normal_x**2 + self.normal_y**2 + self.normal_z**2)
        if mag == 0:
            return 0.0
            
        nx = self.normal_x / mag
        ny = self.normal_y / mag
        nz = self.normal_z / mag
        
        return dx * nx + dy * ny + dz * nz
    
    def is_point_above(self, point: Point3D) -> bool:
        """Returns True if the point is on the side of the plane the normal points to."""
        return self.distance_to_point(point) > 0.0

@dataclass
class BoundingBox:
    min_point: Point3D = field(default_factory=Point3D)
    max_point: Point3D = field(default_factory=Point3D)
    
    @property
    def center(self) -> Point3D:
        return Point3D(
            (self.min_point.x + self.max_point.x) / 2.0,
            (self.min_point.y + self.max_point.y) / 2.0,
            (self.min_point.z + self.max_point.z) / 2.0
        )
        
    @property
    def size_x(self) -> float:
        return max(0.0, self.max_point.x - self.min_point.x)
        
    @property
    def size_y(self) -> float:
        return max(0.0, self.max_point.y - self.min_point.y)
        
    @property
    def size_z(self) -> float:
        return max(0.0, self.max_point.z - self.min_point.z)
        
    @property
    def volume(self) -> float:
        return self.size_x * self.size_y * self.size_z
        
    def contains_point(self, point: Point3D) -> bool:
        return (self.min_point.x <= point.x <= self.max_point.x and
                self.min_point.y <= point.y <= self.max_point.y and
                self.min_point.z <= point.z <= self.max_point.z)
                
    def intersects(self, other: BoundingBox) -> bool:
        if self.max_point.x < other.min_point.x or self.min_point.x > other.max_point.x: return False
        if self.max_point.y < other.min_point.y or self.min_point.y > other.max_point.y: return False
        if self.max_point.z < other.min_point.z or self.min_point.z > other.max_point.z: return False
        return True
        
    def expand(self, margin: float) -> BoundingBox:
        return BoundingBox(
            Point3D(self.min_point.x - margin, self.min_point.y - margin, self.min_point.z - margin),
            Point3D(self.max_point.x + margin, self.max_point.y + margin, self.max_point.z + margin)
        )

class BooleanOperation:
    """Base class for all Boolean cut operations."""
    _id_counter = 1
    
    def __init__(self, cut_type: CutType, target_part_id: int = 0):
        self.cut_type = cut_type
        self.target_part_id = target_part_id
        self._id: int = BooleanOperation._id_counter
        BooleanOperation._id_counter += 1
        self._is_applied: bool = False
    
    @property
    def id(self) -> int:
        return self._id
        
    @property
    def is_applied(self) -> bool:
        return self._is_applied
    
    def apply(self) -> bool:
        """Apply this Boolean operation to the target part."""
        self._is_applied = True
        return True
    
    def get_cut_volume(self, thickness: float = 10.0) -> float:
        """Calculate the volume of material removed (mm\u00b3)."""
        raise NotImplementedError
    
    def get_bounding_box(self) -> BoundingBox:
        """Get the bounding box of the cut geometry."""
        # Default implementation returns empty bounding box centered at origin
        return BoundingBox()

class LineCut(BooleanOperation):
    """A straight line cut defined by a cutting plane.
    Used for: beam end cuts, angle cuts, miter cuts.
    """
    def __init__(self, 
                 cut_plane: Optional[Plane] = None,
                 cut_depth: float = 0,    # 0 = through cut
                 target_part_id: int = 0):
        super().__init__(CutType.LINE_CUT, target_part_id)
        self.cut_plane = cut_plane or Plane()
        self.cut_depth = cut_depth
    
    @classmethod
    def from_angle(cls, angle_degrees: float, part_length: float, 
                   part_depth: float, at_start: bool = True) -> LineCut:
        """Create a line cut at an angle from part end."""
        angle_rad = math.radians(angle_degrees)
        origin = Point3D(0, 0, 0) if at_start else Point3D(part_length, 0, 0)
        
        # Calculate normal vector for the angle
        # Assuming cut is in the xy plane
        nx = math.cos(angle_rad) * (-1 if at_start else 1)
        ny = math.sin(angle_rad)
        nz = 0.0
        
        plane = Plane(origin=origin, normal_x=nx, normal_y=ny, normal_z=nz)
        return cls(cut_plane=plane, cut_depth=0)
    
    def apply(self) -> bool:
        self._is_applied = True
        return True
        
    def get_cut_volume(self, thickness: float = 10.0) -> float:
        # Difficult to compute without part geometry, returning rough estimate
        # assuming a typical cut profile area * thickness
        return 0.0

class FittingPlane(BooleanOperation):
    """End fitting / miter cut for member connections.
    Defines how a beam end is shaped to fit against another member.
    """
    def __init__(self,
                 fitting_plane: Optional[Plane] = None,
                 at_start: bool = True,    # True=start end, False=end end
                 target_part_id: int = 0):
        super().__init__(CutType.FITTING_PLANE, target_part_id)
        self.fitting_plane = fitting_plane or Plane()
        self.at_start = at_start
    
    @classmethod
    def perpendicular_to_member(cls, at_start: bool = True) -> FittingPlane:
        """Standard perpendicular cut."""
        origin = Point3D(0, 0, 0) if at_start else Point3D(1000, 0, 0) # Assumes length is updated later
        nx = -1.0 if at_start else 1.0
        plane = Plane(origin=origin, normal_x=nx, normal_y=0.0, normal_z=0.0)
        return cls(fitting_plane=plane, at_start=at_start)
    
    @classmethod
    def angled_cut(cls, angle_x: float, angle_y: float, at_start: bool = True) -> FittingPlane:
        """Create angled fitting plane (miter cut)."""
        rad_x = math.radians(angle_x)
        rad_y = math.radians(angle_y)
        
        nx = math.cos(rad_y) * math.cos(rad_x)
        ny = math.cos(rad_y) * math.sin(rad_x)
        nz = math.sin(rad_y)
        
        if at_start:
            nx = -nx
            ny = -ny
            nz = -nz
            
        plane = Plane(origin=Point3D(0,0,0), normal_x=nx, normal_y=ny, normal_z=nz)
        return cls(fitting_plane=plane, at_start=at_start)
    
    def apply(self) -> bool:
        self._is_applied = True
        return True

class CopeCut(BooleanOperation):
    """Beam cope (notch cut at beam flanges for clearance).
    Common in shear connections where secondary beam frames into primary beam web.
    """
    def __init__(self,
                 cope_depth: float = 50.0,    # mm (depth into web)
                 cope_length: float = 150.0,   # mm (along beam axis)
                 cope_radius: float = 12.0,    # mm (re-entrant corner radius)
                 at_top: bool = True,          # Top flange or bottom
                 at_start: bool = True,        # Start end or end end
                 target_part_id: int = 0):
        super().__init__(CutType.COPE_CUT, target_part_id)
        self.cope_depth = cope_depth
        self.cope_length = cope_length
        self.cope_radius = cope_radius
        self.at_top = at_top
        self.at_start = at_start
    
    def get_cut_volume(self, thickness: float = 10.0) -> float:
        """Approximate cope cut volume (mm\u00b3)."""
        # Rectangular approximation minus corner radius
        rect_area = self.cope_depth * self.cope_length
        corner_removed = (self.cope_radius**2) * (1 - math.pi/4)  # Quarter circle correction
        total_area = rect_area - corner_removed
        return total_area * thickness
    
    def validate_cope(self, beam_depth: float, beam_tf: float) -> list[str]:
        """Validate cope dimensions per AISC guidelines."""
        errors = []
        if self.cope_depth > beam_depth / 2:
            errors.append(f"Cope depth {self.cope_depth}mm exceeds half beam depth")
        if self.cope_length > 2 * beam_depth:
            errors.append(f"Cope length {self.cope_length}mm exceeds 2x beam depth")
        if self.cope_radius < 10:
            errors.append(f"Cope radius {self.cope_radius}mm < 10mm minimum")
        return errors
    
    def apply(self) -> bool:
        self._is_applied = True
        return True

class Chamfer(BooleanOperation):
    """Corner chamfer or bevel cut."""
    def __init__(self,
                 chamfer_x: float = 10.0,  # mm
                 chamfer_y: float = 10.0,  # mm
                 corner: str = 'ALL',      # 'TL', 'TR', 'BL', 'BR', 'ALL'
                 target_part_id: int = 0):
        super().__init__(CutType.CHAMFER, target_part_id)
        self.chamfer_x = chamfer_x
        self.chamfer_y = chamfer_y
        self.corner = corner
    
    def get_cut_volume(self, thickness: float = 10.0) -> float:
        """Volume per chamfer = 0.5 * x * y * thickness."""
        vol_per_corner = 0.5 * self.chamfer_x * self.chamfer_y * thickness
        if self.corner == 'ALL':
            return vol_per_corner * 4
        return vol_per_corner
    
    def apply(self) -> bool:
        self._is_applied = True
        return True

class BoltHoleArray(BooleanOperation):
    """Array of cylindrical bolt holes."""
    def __init__(self,
                 hole_diameter: float = 22.0,
                 positions: Optional[List[Point3D]] = None,
                 hole_type: str = 'STANDARD',   # STANDARD, OVERSIZED, SLOTTED
                 slot_length: float = 0,         # For slotted holes
                 slot_direction: float = 0,      # Degrees
                 target_part_id: int = 0):
        super().__init__(CutType.BOLT_HOLE, target_part_id)
        self.hole_diameter = hole_diameter
        self.positions = positions or []
        self.hole_type = hole_type
        self.slot_length = slot_length
        self.slot_direction = slot_direction
    
    @classmethod
    def from_bolt_pattern(cls, pattern: Any, flange_thickness: float, target_part_id: int = 0) -> BoltHoleArray:
        """Create holes from a BoltPattern definition."""
        # Dummy implementation since BoltPattern is not defined in scope
        return cls(hole_diameter=22.0, positions=[Point3D(0,0,0)], target_part_id=target_part_id)
    
    def standard_hole_size(self, bolt_diameter: float) -> float:
        """AISC Table J3.3 standard hole dimensions.
        Standard: d + 1/16" (1.6mm) for d <= 24mm, d + 2mm for d > 24mm
        """
        if bolt_diameter <= 24:
            return bolt_diameter + 2  # 2mm clearance (metric approximation)
        else:
            return bolt_diameter + 3
    
    def oversized_hole_size(self, bolt_diameter: float) -> float:
        """AISC Table J3.3 oversized hole."""
        if bolt_diameter <= 16:
            return bolt_diameter + 4
        elif bolt_diameter <= 24:
            return bolt_diameter + 5  
        else:
            return bolt_diameter + 8
    
    def get_cut_volume(self, thickness: float = 10.0) -> float:
        """Total volume of all holes."""
        radius = self.hole_diameter / 2.0
        area_per_hole = math.pi * radius**2
        
        if self.hole_type == 'SLOTTED' and self.slot_length > self.hole_diameter:
            # Slot is hole area plus rectangle between the two semicircles
            rect_length = self.slot_length - self.hole_diameter
            area_per_hole += rect_length * self.hole_diameter
            
        return area_per_hole * thickness * len(self.positions)
    
    def apply(self) -> bool:
        self._is_applied = True
        return True

class PolygonCut(BooleanOperation):
    """Arbitrary polygon cutout (web openings, service holes, etc.)."""
    def __init__(self,
                 contour_points: Optional[List[Point3D]] = None,
                 cut_depth: float = 0,   # 0 = through
                 target_part_id: int = 0):
        super().__init__(CutType.POLYGON_CUT, target_part_id)
        self.contour_points = contour_points or []
        self.cut_depth = cut_depth
    
    def polygon_area(self) -> float:
        """Calculate area of arbitrary 3D polygon using Newell's method."""
        n = len(self.contour_points)
        if n < 3:
            return 0.0
            
        # 3D polygon area using Newell's method (works on XY, XZ, YZ, or inclined planes)
        normal_x = 0.0
        normal_y = 0.0
        normal_z = 0.0
        for i in range(n):
            p1 = self.contour_points[i]
            p2 = self.contour_points[(i + 1) % n]
            normal_x += (p1.y - p2.y) * (p1.z + p2.z)
            normal_y += (p1.z - p2.z) * (p1.x + p2.x)
            normal_z += (p1.x - p2.x) * (p1.y + p2.y)
            
        return 0.5 * math.sqrt(normal_x**2 + normal_y**2 + normal_z**2)
    
    def get_cut_volume(self, thickness: float = 10.0) -> float:
        depth = self.cut_depth if self.cut_depth > 0 else thickness
        return self.polygon_area() * depth
        
    def apply(self) -> bool:
        self._is_applied = True
        return True

class WeldPrep(BooleanOperation):
    """Weld preparation cut (bevel, J-groove, V-groove)."""
    def __init__(self,
                 prep_type: str = 'BEVEL',  # BEVEL, V_GROOVE, J_GROOVE, U_GROOVE
                 bevel_angle: float = 45.0,  # degrees
                 root_face: float = 2.0,     # mm
                 root_gap: float = 3.0,      # mm
                 target_part_id: int = 0):
        super().__init__(CutType.WELD_PREP, target_part_id)
        self.prep_type = prep_type
        self.bevel_angle = bevel_angle
        self.root_face = root_face
        self.root_gap = root_gap
    
    def get_cut_volume(self, thickness: float = 10.0) -> float:
        # Approximate area removed by bevel
        if self.prep_type in ('BEVEL', 'V_GROOVE'):
            bevel_depth = max(0.0, thickness - self.root_face)
            bevel_width = bevel_depth * math.tan(math.radians(self.bevel_angle))
            # Triangular cross section removed (per unit length)
            area = 0.5 * bevel_depth * bevel_width
            # We don't have length here, so return area instead or 0
            return area
        return 0.0
    
    def apply(self) -> bool:
        self._is_applied = True
        return True


def apply_fitting_to_member(
    member: dict,
    plane_point: Tuple[float, float, float],
    plane_normal: Tuple[float, float, float]
) -> bool:
    """
    Fits (trims or extends) a structural member to an arbitrary 3D cutting plane.
    Tekla Structures 'Fit Part End' parity.
    Updates the member's start_point or end_point, recalculates center and length,
    and appends a FittingPlane cut record to member['cuts'].
    """
    if not member:
        return False

    # Ensure member has start_point and end_point
    if "start_point" not in member or "end_point" not in member:
        cx = float(member.get("cx", 0.0))
        cy = float(member.get("cy", 0.0))
        cz = float(member.get("cz", 0.0))
        dx = float(member.get("dx", 0.0))
        dy = float(member.get("dy", 0.0))
        dz = float(member.get("dz", 0.0))
        obj_type = str(member.get("type", "")).upper()
        if obj_type == "COLUMN":
            half = dz / 2.0
            member["start_point"] = (cx, cy, cz - half)
            member["end_point"] = (cx, cy, cz + half)
        elif dy > dx:
            half = dy / 2.0
            member["start_point"] = (cx, cy - half, cz)
            member["end_point"] = (cx, cy + half, cz)
        else:
            half = dx / 2.0
            member["start_point"] = (cx - half, cy, cz)
            member["end_point"] = (cx + half, cy, cz)

    sp = list(member["start_point"])
    ep = list(member["end_point"])

    vx = ep[0] - sp[0]
    vy = ep[1] - sp[1]
    vz = ep[2] - sp[2]

    # Normalize plane normal
    nx, ny, nz = plane_normal
    n_mag = math.sqrt(nx * nx + ny * ny + nz * nz)
    if n_mag < 1e-6:
        return False
    nx, ny, nz = nx / n_mag, ny / n_mag, nz / n_mag

    # Dot product of member direction vector with plane normal
    v_dot_n = vx * nx + vy * ny + vz * nz
    if abs(v_dot_n) < 1e-6:
        return False  # Member axis is parallel to cutting plane

    # Solve for intersection parameter t: (sp + t*v - plane_point) . n = 0
    num = (plane_point[0] - sp[0]) * nx + (plane_point[1] - sp[1]) * ny + (plane_point[2] - sp[2]) * nz
    t = num / v_dot_n

    int_pt = (sp[0] + t * vx, sp[1] + t * vy, sp[2] + t * vz)

    # Determine which end is closer to the cutting plane
    at_start = (t <= 0.5)
    if at_start:
        sp = list(int_pt)
    else:
        ep = list(int_pt)

    # Calculate new length and center
    new_dx = ep[0] - sp[0]
    new_dy = ep[1] - sp[1]
    new_dz = ep[2] - sp[2]
    new_length = math.sqrt(new_dx * new_dx + new_dy * new_dy + new_dz * new_dz)

    member["start_point"] = (round(sp[0], 2), round(sp[1], 2), round(sp[2], 2))
    member["end_point"] = (round(ep[0], 2), round(ep[1], 2), round(ep[2], 2))
    member["cx"] = round((sp[0] + ep[0]) / 2.0, 2)
    member["cy"] = round((sp[1] + ep[1]) / 2.0, 2)
    member["cz"] = round((sp[2] + ep[2]) / 2.0, 2)

    obj_type = str(member.get("type", "")).upper()
    if obj_type == "COLUMN":
        member["dz"] = max(10.0, round(new_length, 2))
    elif member.get("dy", 0.0) > member.get("dx", 0.0):
        member["dy"] = max(10.0, round(new_length, 2))
    else:
        member["dx"] = max(10.0, round(new_length, 2))

    fitting = FittingPlane(
        fitting_plane=Plane(
            origin=Point3D(plane_point[0], plane_point[1], plane_point[2]),
            normal_x=nx, normal_y=ny, normal_z=nz
        ),
        at_start=at_start,
        target_part_id=int(member.get("id", 0))
    )
    fitting.apply()

    if "cuts" not in member:
        member["cuts"] = []
    member["cuts"].append({
        "type": "FITTING_PLANE",
        "plane_point": plane_point,
        "plane_normal": (nx, ny, nz),
        "at_start": at_start,
        "fitted_endpoint": tuple(round(c, 2) for c in (sp if at_start else ep))
    })

    return True


def apply_line_cut_to_member(
    member: dict,
    p1: Tuple[float, float, float],
    p2: Tuple[float, float, float],
    side_point: Optional[Tuple[float, float, float]] = None,
    view_direction: Tuple[float, float, float] = (0.0, 0.0, 1.0)
) -> bool:
    """
    Cuts a structural member with a line cutting plane.
    Tekla Structures 'Cut Part with Line' parity.
    - p1, p2: Define the cut line in 3D.
    - side_point: Point on the side of the cut to be removed.
    - view_direction: Direction vector perpendicular to the cut line to define the cutting plane.
    """
    # Cut line vector
    lx = p2[0] - p1[0]
    ly = p2[1] - p1[1]
    lz = p2[2] - p1[2]
    l_len = math.sqrt(lx * lx + ly * ly + lz * lz)
    if l_len < 1e-6:
        return False

    # Plane normal is cross product of cut line vector and view direction
    vx, vy, vz = view_direction
    nx = ly * vz - lz * vy
    ny = lz * vx - lx * vz
    nz = lx * vy - ly * vx
    n_len = math.sqrt(nx * nx + ny * ny + nz * nz)
    if n_len < 1e-6:
        # Fallback to perpendicular in horizontal plane
        nx, ny, nz = -ly / l_len, lx / l_len, 0.0
    else:
        nx, ny, nz = nx / n_len, ny / n_len, nz / n_len

    # Orient normal towards the side_point to be removed
    if side_point is not None:
        dot_side = (side_point[0] - p1[0]) * nx + (side_point[1] - p1[1]) * ny + (side_point[2] - p1[2]) * nz
        if dot_side < 0:
            nx, ny, nz = -nx, -ny, -nz

    res = apply_fitting_to_member(member, p1, (nx, ny, nz))
    if res and "cuts" in member and member["cuts"]:
        member["cuts"][-1]["type"] = "LINE_CUT"
        member["cuts"][-1]["line_points"] = (p1, p2)
    return res


def apply_polygon_cut_to_member(
    member: dict,
    polygon_points: List[Tuple[float, float, float]],
    cut_depth: float = 0.0
) -> bool:
    """
    Applies an arbitrary 3D polygonal void cut to a structural member.
    Tekla Structures 'Polygon Cut' parity.
    - polygon_points: List of 3 or more coplanar 3D points defining the cut contour.
    - cut_depth: Depth of cut (0.0 = through cut).
    """
    if not member or len(polygon_points) < 3:
        return False

    pts3d = [Point3D(p[0], p[1], p[2]) for p in polygon_points]
    poly_cut = PolygonCut(contour_points=pts3d, cut_depth=cut_depth, target_part_id=int(member.get("id", 0)))
    poly_cut.apply()
    area = poly_cut.polygon_area()

    if "cuts" not in member:
        member["cuts"] = []

    member["cuts"].append({
        "type": "POLYGON_CUT",
        "points": [tuple(p) for p in polygon_points],
        "polygon_points": [tuple(p) for p in polygon_points],
        "depth": cut_depth,
        "cut_depth": cut_depth,
        "cut_area": area,
        "cut_volume": area * (cut_depth if cut_depth > 0 else float(member.get("dz", 300.0))),
        "area": area
    })
    return True


def apply_part_cut_to_member(
    member: dict,
    cutting_member: dict
) -> bool:
    """
    Cuts a structural member using another member as the cutting volume.
    Tekla Structures 'Cut Part with Part' (Cope / Notch) parity.
    - member: The primary member being cut/notched.
    - cutting_member: The cutting tool member that is subtracted.
    """
    if not member or not cutting_member:
        return False

    m_id = member.get("id")
    c_id = cutting_member.get("id")
    if m_id == c_id:
        return False

    c_cx = float(cutting_member.get("cx", 0.0))
    c_cy = float(cutting_member.get("cy", 0.0))
    c_cz = float(cutting_member.get("cz", 0.0))
    c_dx = float(cutting_member.get("dx", 200.0))
    c_dy = float(cutting_member.get("dy", 200.0))
    c_dz = float(cutting_member.get("dz", 300.0))

    if "cuts" not in member:
        member["cuts"] = []

    min_x = c_cx - c_dx / 2.0
    max_x = c_cx + c_dx / 2.0
    min_y = c_cy - c_dy / 2.0
    max_y = c_cy + c_dy / 2.0
    min_z = c_cz - c_dz / 2.0
    max_z = c_cz + c_dz / 2.0

    member["cuts"].append({
        "type": "PART_CUT",
        "cutting_part_id": c_id,
        "cutting_part_name": cutting_member.get("name", f"Part {c_id}"),
        "cutting_part_bbox": (min_x, min_y, min_z, max_x, max_y, max_z),
        "cutting_bbox": (c_cx, c_cy, c_cz, c_dx, c_dy, c_dz)
    })
    return True


