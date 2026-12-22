from __future__ import annotations
import math
from dataclasses import dataclass, field
from typing import Optional
from enum import Enum

class ClashType(Enum):
    HARD = 'HARD'           # Solid penetration
    SOFT = 'SOFT'           # Clearance violation
    DUPLICATE = 'DUPLICATE' # Identical overlapping elements
    CLEARANCE = 'CLEARANCE' # Minimum distance warning

class ClashSeverity(Enum):
    CRITICAL = 'CRITICAL'
    WARNING = 'WARNING'
    INFO = 'INFO'

@dataclass
class Point3D:
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0
    def distance_to(self, other: Point3D) -> float:
        return math.sqrt((self.x-other.x)**2 + (self.y-other.y)**2 + (self.z-other.z)**2)

@dataclass
class AABB:
    """Axis-Aligned Bounding Box."""
    min_x: float = 0.0
    min_y: float = 0.0
    min_z: float = 0.0
    max_x: float = 0.0
    max_y: float = 0.0
    max_z: float = 0.0
    
    @classmethod
    def from_beam(cls, start: Point3D, end: Point3D, depth: float, width: float) -> AABB:
        """Create AABB from beam endpoints and cross-section dimensions."""
        margin = max(depth, width) / 2
        return cls(
            min_x=min(start.x, end.x) - margin,
            min_y=min(start.y, end.y) - margin,
            min_z=min(start.z, end.z) - margin,
            max_x=max(start.x, end.x) + margin,
            max_y=max(start.y, end.y) + margin,
            max_z=max(start.z, end.z) + margin,
        )
    
    @classmethod
    def from_plate(cls, contour_points: list[Point3D], thickness: float) -> AABB:
        if not contour_points:
            return cls()
        margin = thickness / 2
        return cls(
            min_x=min(p.x for p in contour_points) - margin,
            min_y=min(p.y for p in contour_points) - margin,
            min_z=min(p.z for p in contour_points) - margin,
            max_x=max(p.x for p in contour_points) + margin,
            max_y=max(p.y for p in contour_points) + margin,
            max_z=max(p.z for p in contour_points) + margin,
        )
    
    def intersects(self, other: AABB) -> bool:
        """Test if two AABBs overlap."""
        return (self.min_x <= other.max_x and self.max_x >= other.min_x) and \
               (self.min_y <= other.max_y and self.max_y >= other.min_y) and \
               (self.min_z <= other.max_z and self.max_z >= other.min_z)
    
    def contains(self, point: Point3D) -> bool:
        return (self.min_x <= point.x <= self.max_x) and \
               (self.min_y <= point.y <= self.max_y) and \
               (self.min_z <= point.z <= self.max_z)
    
    def expand(self, clearance: float) -> AABB:
        """Expand AABB by clearance distance (for soft clash detection)."""
        return AABB(
            min_x=self.min_x - clearance,
            min_y=self.min_y - clearance,
            min_z=self.min_z - clearance,
            max_x=self.max_x + clearance,
            max_y=self.max_y + clearance,
            max_z=self.max_z + clearance,
        )
    
    @property
    def center(self) -> Point3D:
        return Point3D(
            (self.min_x + self.max_x) / 2.0,
            (self.min_y + self.max_y) / 2.0,
            (self.min_z + self.max_z) / 2.0,
        )
    
    @property
    def volume(self) -> float:
        return max(0.0, self.max_x - self.min_x) * \
               max(0.0, self.max_y - self.min_y) * \
               max(0.0, self.max_z - self.min_z)
    
    def overlap_volume(self, other: AABB) -> float:
        """Calculate overlap volume between two AABBs."""
        if not self.intersects(other):
            return 0.0
            
        ox = max(0.0, min(self.max_x, other.max_x) - max(self.min_x, other.min_x))
        oy = max(0.0, min(self.max_y, other.max_y) - max(self.min_y, other.min_y))
        oz = max(0.0, min(self.max_z, other.max_z) - max(self.min_z, other.min_z))
        
        return ox * oy * oz

@dataclass
class ElementData:
    """Lightweight element representation for clash detection."""
    element_id: int = 0
    element_type: str = ''
    name: str = ''
    profile: str = ''
    material: str = ''
    phase: int = 1
    aabb: AABB = field(default_factory=AABB)
    part_mark: str = ''

@dataclass
class ClashResult:
    """Result of a clash detection test."""
    clash_type: ClashType = ClashType.HARD
    severity: ClashSeverity = ClashSeverity.WARNING
    element_a: ElementData = field(default_factory=ElementData)
    element_b: ElementData = field(default_factory=ElementData)
    clash_point: Point3D = field(default_factory=Point3D)
    penetration_depth: float = 0.0
    clearance_distance: float = 0.0
    description: str = ''
    is_approved: bool = False
    
    @property
    def clash_id(self) -> str:
        """Unique identifier for this clash pair."""
        ids = sorted([self.element_a.element_id, self.element_b.element_id])
        return f"{ids[0]}-{ids[1]}"

class SpatialHash:
    """Spatial hash grid for broad-phase collision detection.
    Divides 3D space into cells, each cell tracks which elements overlap it.
    """
    def __init__(self, cell_size: float = 1000.0):  # mm
        self.cell_size = cell_size
        self._grid: dict[tuple[int,int,int], list[ElementData]] = {}
    
    def _cell_key(self, x: float, y: float, z: float) -> tuple[int,int,int]:
        return (
            int(math.floor(x / self.cell_size)),
            int(math.floor(y / self.cell_size)),
            int(math.floor(z / self.cell_size))
        )
    
    def insert(self, element: ElementData) -> None:
        """Insert element into all cells it overlaps."""
        min_cell = self._cell_key(element.aabb.min_x, element.aabb.min_y, element.aabb.min_z)
        max_cell = self._cell_key(element.aabb.max_x, element.aabb.max_y, element.aabb.max_z)
        
        for x in range(min_cell[0], max_cell[0] + 1):
            for y in range(min_cell[1], max_cell[1] + 1):
                for z in range(min_cell[2], max_cell[2] + 1):
                    key = (x, y, z)
                    if key not in self._grid:
                        self._grid[key] = []
                    self._grid[key].append(element)
    
    def query(self, aabb: AABB) -> list[ElementData]:
        """Get all elements that could potentially overlap with this AABB."""
        min_cell = self._cell_key(aabb.min_x, aabb.min_y, aabb.min_z)
        max_cell = self._cell_key(aabb.max_x, aabb.max_y, aabb.max_z)
        
        result = {}
        for x in range(min_cell[0], max_cell[0] + 1):
            for y in range(min_cell[1], max_cell[1] + 1):
                for z in range(min_cell[2], max_cell[2] + 1):
                    key = (x, y, z)
                    if key in self._grid:
                        for elem in self._grid[key]:
                            result[elem.element_id] = elem
        return list(result.values())
    
    def clear(self) -> None:
        self._grid.clear()

class ClashDetector:
    """Main clash detection engine."""
    
    def __init__(self, 
                 hard_clash_tolerance: float = 1.0,    # mm
                 soft_clash_clearance: float = 25.0,    # mm
                 cell_size: float = 1000.0):            # mm
        self.hard_clash_tolerance = hard_clash_tolerance
        self.soft_clash_clearance = soft_clash_clearance
        self._spatial_hash = SpatialHash(cell_size)
        self._elements: list[ElementData] = []
        self._clashes: list[ClashResult] = []
        self._approved_clashes: set[str] = set()
    
    def add_element(self, element: ElementData) -> None:
        """Add element to the detection pool."""
        self._elements.append(element)
        self._spatial_hash.insert(element)
    
    def add_elements(self, elements: list[ElementData]) -> None:
        for el in elements:
            self.add_element(el)
    
    def run_detection(self, check_clearance: bool = True) -> list[ClashResult]:
        """Run full clash detection. Returns list of ClashResults."""
        self._clashes.clear()
        checked_pairs = set()
        
        for element in self._elements:
            neighbors = self._spatial_hash.query(element.aabb.expand(self.soft_clash_clearance if check_clearance else 0))
            for neighbor in neighbors:
                if element.element_id == neighbor.element_id:
                    continue
                
                pair_id = tuple(sorted([element.element_id, neighbor.element_id]))
                if pair_id in checked_pairs:
                    continue
                checked_pairs.add(pair_id)
                
                # Check duplication
                duplicate_res = self._check_duplicate(element, neighbor)
                if duplicate_res:
                    self._add_clash(duplicate_res)
                    continue
                
                # Check hard clash
                hard_res = self._check_hard_clash(element, neighbor)
                if hard_res:
                    self._add_clash(hard_res)
                    continue
                    
                # Check soft clash
                if check_clearance:
                    soft_res = self._check_soft_clash(element, neighbor)
                    if soft_res:
                        self._add_clash(soft_res)
        
        return self._clashes

    def _add_clash(self, clash: ClashResult) -> None:
        if clash.clash_id in self._approved_clashes:
            clash.is_approved = True
        self._clashes.append(clash)
    
    def _check_hard_clash(self, a: ElementData, b: ElementData) -> Optional[ClashResult]:
        """Check for hard (solid) clash between two elements."""
        if not a.aabb.intersects(b.aabb):
            return None
            
        overlap_vol = a.aabb.overlap_volume(b.aabb)
        if overlap_vol > (self.hard_clash_tolerance ** 3):
            overlap_aabb = AABB(
                max(a.aabb.min_x, b.aabb.min_x),
                max(a.aabb.min_y, b.aabb.min_y),
                max(a.aabb.min_z, b.aabb.min_z),
                min(a.aabb.max_x, b.aabb.max_x),
                min(a.aabb.max_y, b.aabb.max_y),
                min(a.aabb.max_z, b.aabb.max_z)
            )
            return ClashResult(
                clash_type=ClashType.HARD,
                severity=ClashSeverity.CRITICAL,
                element_a=a,
                element_b=b,
                clash_point=overlap_aabb.center,
                penetration_depth=overlap_vol ** (1/3),
                description=f"Hard clash between {a.name} and {b.name}"
            )
        return None
    
    def _check_soft_clash(self, a: ElementData, b: ElementData) -> Optional[ClashResult]:
        """Check for soft (clearance) clash."""
        expanded_a = a.aabb.expand(self.soft_clash_clearance)
        if expanded_a.intersects(b.aabb):
            return ClashResult(
                clash_type=ClashType.SOFT,
                severity=ClashSeverity.WARNING,
                element_a=a,
                element_b=b,
                clash_point=a.aabb.center,
                clearance_distance=a.aabb.center.distance_to(b.aabb.center),
                description=f"Clearance violation between {a.name} and {b.name}"
            )
        return None
    
    def _check_duplicate(self, a: ElementData, b: ElementData) -> Optional[ClashResult]:
        """Check for duplicate/overlapping elements."""
        if a.element_type == b.element_type and a.profile == b.profile:
            overlap = a.aabb.overlap_volume(b.aabb)
            if overlap > 0 and overlap >= min(a.aabb.volume, b.aabb.volume) * 0.95:
                return ClashResult(
                    clash_type=ClashType.DUPLICATE,
                    severity=ClashSeverity.WARNING,
                    element_a=a,
                    element_b=b,
                    clash_point=a.aabb.center,
                    description=f"Duplicate elements detected: {a.element_id} and {b.element_id}"
                )
        return None
    
    def approve_clash(self, clash_id: str) -> None:
        """Mark a clash as approved/accepted."""
        self._approved_clashes.add(clash_id)
        for clash in self._clashes:
            if clash.clash_id == clash_id:
                clash.is_approved = True
    
    def get_clashes(self, severity: ClashSeverity = None, 
                    clash_type: ClashType = None) -> list[ClashResult]:
        """Filter clashes by severity and/or type."""
        results = self._clashes
        if severity:
            results = [c for c in results if c.severity == severity]
        if clash_type:
            results = [c for c in results if c.clash_type == clash_type]
        return results
    
    def get_summary(self) -> dict:
        """Return clash detection summary."""
        summary = {
            "total_elements": len(self._elements),
            "total_clashes": len(self._clashes),
            "approved_clashes": sum(1 for c in self._clashes if c.is_approved),
            "by_type": {t.name: 0 for t in ClashType},
            "by_severity": {s.name: 0 for s in ClashSeverity}
        }
        for clash in self._clashes:
            summary["by_type"][clash.clash_type.name] += 1
            summary["by_severity"][clash.severity.name] += 1
        return summary
    
    def export_report(self) -> list[dict]:
        """Export clashes as list of dicts for reporting."""
        return [
            {
                "clash_id": c.clash_id,
                "type": c.clash_type.name,
                "severity": c.severity.name,
                "element_a_id": c.element_a.element_id,
                "element_a_name": c.element_a.name,
                "element_b_id": c.element_b.element_id,
                "element_b_name": c.element_b.name,
                "clash_point": {"x": c.clash_point.x, "y": c.clash_point.y, "z": c.clash_point.z},
                "is_approved": c.is_approved,
                "description": c.description
            }
            for c in self._clashes
        ]

class ClearanceChecker:
    """Specialized checker for construction clearances."""
    
    def __init__(self):
        self.bolt_wrench_clearance: float = 25.0  # mm
        self.erection_clearance: float = 50.0      # mm
        self.fireproofing_clearance: float = 25.0  # mm
        self.min_bolt_edge: float = 30.0           # mm
    
    def check_bolt_access(self, bolt_position: Point3D, 
                          nearby_elements: list[ElementData]) -> list[str]:
        """Check if there's enough wrench access to install a bolt."""
        issues = []
        bolt_aabb = AABB(
            bolt_position.x - self.bolt_wrench_clearance,
            bolt_position.y - self.bolt_wrench_clearance,
            bolt_position.z - self.bolt_wrench_clearance,
            bolt_position.x + self.bolt_wrench_clearance,
            bolt_position.y + self.bolt_wrench_clearance,
            bolt_position.z + self.bolt_wrench_clearance
        )
        for elem in nearby_elements:
            if elem.aabb.intersects(bolt_aabb):
                issues.append(f"Bolt at {bolt_position} lacks wrench access due to element {elem.element_id}")
        return issues
    
    def check_erection_clearance(self, element: ElementData,
                                  adjacent: list[ElementData]) -> list[str]:
        """Check if there's enough clearance for crane/erection access."""
        issues = []
        erection_aabb = element.aabb.expand(self.erection_clearance)
        for adj in adjacent:
            if adj.element_id != element.element_id and erection_aabb.intersects(adj.aabb):
                issues.append(f"Element {element.element_id} lacks erection clearance with {adj.element_id}")
        return issues


def calculate_element_gap(elem_a: dict, elem_b: dict) -> dict:
    """
    Tekla Structures-grade 3D Minimum Distance & Gap Measurement (Inquire Minimum Distance).
    Calculates exact 3D clearance gap between two elements, their closest surface points,
    orthogonal vector offsets (dx, dy, dz), and flags clashing/penetration status.
    """
    def _get_bounds(elem: dict):
        cx = float(elem.get("cx", 0.0))
        cy = float(elem.get("cy", 0.0))
        cz = float(elem.get("cz", 0.0))
        dx = float(elem.get("dx", 100.0))
        dy = float(elem.get("dy", 100.0))
        dz = float(elem.get("dz", 100.0))
        sp = elem.get("start_point")
        ep = elem.get("end_point")
        if sp and ep:
            x_span = abs(sp[0] - ep[0])
            y_span = abs(sp[1] - ep[1])
            z_span = abs(sp[2] - ep[2])

            margin_x = 0.0 if x_span > 1.0 else dx / 2.0
            margin_y = 0.0 if y_span > 1.0 else dy / 2.0
            margin_z = 0.0 if z_span > 1.0 else dz / 2.0

            min_x = min(sp[0], ep[0]) - margin_x
            max_x = max(sp[0], ep[0]) + margin_x
            min_y = min(sp[1], ep[1]) - margin_y
            max_y = max(sp[1], ep[1]) + margin_y
            min_z = min(sp[2], ep[2]) - margin_z
            max_z = max(sp[2], ep[2]) + margin_z
        else:
            min_x, max_x = cx - dx / 2.0, cx + dx / 2.0
            min_y, max_y = cy - dy / 2.0, cy + dy / 2.0
            min_z, max_z = cz - dz / 2.0, cz + dz / 2.0
        return min_x, max_x, min_y, max_y, min_z, max_z

    a_min_x, a_max_x, a_min_y, a_max_y, a_min_z, a_max_z = _get_bounds(elem_a)
    b_min_x, b_max_x, b_min_y, b_max_y, b_min_z, b_max_z = _get_bounds(elem_b)

    def _axis_dist(a_min, a_max, b_min, b_max):
        if a_max < b_min:
            return b_min - a_max, a_max, b_min
        elif b_max < a_min:
            return a_min - b_max, a_min, b_max
        else:
            overlap_center = (max(a_min, b_min) + min(a_max, b_max)) / 2.0
            return 0.0, overlap_center, overlap_center

    dx, p1_x, p2_x = _axis_dist(a_min_x, a_max_x, b_min_x, b_max_x)
    dy, p1_y, p2_y = _axis_dist(a_min_y, a_max_y, b_min_y, b_max_y)
    dz, p1_z, p2_z = _axis_dist(a_min_z, a_max_z, b_min_z, b_max_z)

    gap_3d = math.sqrt(dx**2 + dy**2 + dz**2)
    is_clash = (dx == 0.0 and dy == 0.0 and dz == 0.0)
    penetration = 0.0
    if is_clash:
        overlap_x = min(a_max_x, b_max_x) - max(a_min_x, b_min_x)
        overlap_y = min(a_max_y, b_max_y) - max(a_min_y, b_min_y)
        overlap_z = min(a_max_z, b_max_z) - max(a_min_z, b_min_z)
        penetration = max(0.0, min(overlap_x, overlap_y, overlap_z))

    return {
        "gap_distance": round(gap_3d, 2),
        "point_a": (round(p1_x, 2), round(p1_y, 2), round(p1_z, 2)),
        "point_b": (round(p2_x, 2), round(p2_y, 2), round(p2_z, 2)),
        "dx": round(dx, 2),
        "dy": round(dy, 2),
        "dz": round(dz, 2),
        "is_clashing": is_clash,
        "penetration": round(penetration, 2),
        "elem_a_id": elem_a.get("id"),
        "elem_b_id": elem_b.get("id")
    }
