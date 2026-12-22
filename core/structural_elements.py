from __future__ import annotations
import uuid
import math
from dataclasses import dataclass, field
from typing import Optional, Any
from enum import Enum


class ElementType(Enum):
    BEAM = 'BEAM'
    COLUMN = 'COLUMN'
    PLATE = 'PLATE'
    WALL = 'WALL'
    FOOTING = 'FOOTING'
    POLYBEAM = 'POLYBEAM'
    BRACE = 'BRACE'


@dataclass
class Point3D:
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0
    
    def distance_to(self, other: Point3D) -> float:
        return math.sqrt((self.x - other.x)**2 + (self.y - other.y)**2 + (self.z - other.z)**2)
        
    def __add__(self, other: Point3D) -> Point3D:
        return Point3D(self.x + other.x, self.y + other.y, self.z + other.z)
        
    def __sub__(self, other: Point3D) -> Point3D:
        return Point3D(self.x - other.x, self.y - other.y, self.z - other.z)
        
    def to_tuple(self) -> tuple[float, float, float]:
        return (self.x, self.y, self.z)


@dataclass
class Vector3D:
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0
    
    def normalize(self) -> Vector3D:
        l = self.length
        if l == 0:
            return Vector3D(0, 0, 0)
        return Vector3D(self.x / l, self.y / l, self.z / l)
        
    def cross(self, other: Vector3D) -> Vector3D:
        return Vector3D(
            self.y * other.z - self.z * other.y,
            self.z * other.x - self.x * other.z,
            self.x * other.y - self.y * other.x
        )
        
    def dot(self, other: Vector3D) -> float:
        return self.x * other.x + self.y * other.y + self.z * other.z
        
    @property
    def length(self) -> float:
        return math.sqrt(self.x**2 + self.y**2 + self.z**2)


@dataclass 
class CoordinateSystem:
    origin: Point3D = field(default_factory=Point3D)
    x_axis: Vector3D = field(default_factory=lambda: Vector3D(1, 0, 0))
    y_axis: Vector3D = field(default_factory=lambda: Vector3D(0, 1, 0))


@dataclass
class NumberingSeries:
    prefix: str = 'P'
    start_number: int = 1


@dataclass
class Position:
    depth: str = 'MIDDLE'  # FRONT, MIDDLE, BEHIND
    plane: str = 'MIDDLE'  # LEFT, MIDDLE, RIGHT
    rotation: str = 'FRONT' # FRONT, TOP, BACK, BELOW
    depth_offset: float = 0.0
    plane_offset: float = 0.0
    rotation_offset: float = 0.0


class StructuralElement:
    """Base class for all structural elements."""
    # Class-level counter for simulating a database sequence
    _id_sequence = 1
    
    def __init__(self):
        self._id: int = 0
        self._guid: str = str(uuid.uuid4())
        self.name: str = ''
        self.profile_string: str = ''
        self.material_string: str = ''
        self.class_attr: str = '0'
        self.finish: str = ''
        self.phase: int = 1
        self.part_number: NumberingSeries = NumberingSeries('P', 1)
        self.assembly_number: NumberingSeries = NumberingSeries('A', 1)
        self.position: Position = Position()
        self._element_type: ElementType = ElementType.BEAM
        
        # Internal state to mock Tekla Open API style behavior
        self._is_inserted: bool = False
        self._user_properties: dict[str, Any] = {}
        self._report_properties: dict[str, Any] = {}
        self._parent_assembly: Optional[Assembly] = None
        self._part_mark: str = ""
        
    @property
    def id(self) -> int:
        return self._id
        
    @property
    def guid(self) -> str:
        return self._guid
        
    @property
    def element_type(self) -> ElementType:
        return self._element_type
    
    def insert(self) -> bool:
        if self._is_inserted:
            return False
        self._id = StructuralElement._id_sequence
        StructuralElement._id_sequence += 1
        self._is_inserted = True
        return True
        
    def modify(self) -> bool:
        return self._is_inserted
        
    def delete(self) -> bool:
        if not self._is_inserted:
            return False
        self._is_inserted = False
        return True
        
    def select(self) -> bool:
        return self._is_inserted
        
    def get_solid(self) -> Any:
        # Returns a mock solid or boundary representation
        return None
        
    def get_assembly(self) -> Optional[Assembly]:
        return self._parent_assembly
        
    def _set_assembly(self, assembly: Optional[Assembly]) -> None:
        self._parent_assembly = assembly
        
    def get_part_mark(self) -> str:
        return self._part_mark
        
    def set_part_mark(self, mark: str) -> None:
        self._part_mark = mark
        
    def get_report_property(self, name: str) -> Any:
        return self._report_properties.get(name)
        
    def set_report_property(self, name: str, value: Any) -> None:
        self._report_properties[name] = value
        
    def get_user_property(self, name: str) -> Any:
        return self._user_properties.get(name)
        
    def set_user_property(self, name: str, value: Any) -> bool:
        self._user_properties[name] = value
        return True


class StructuralBeam(StructuralElement):
    def __init__(self, start_point: Optional[Point3D] = None, end_point: Optional[Point3D] = None):
        super().__init__()
        self.start_point: Point3D = start_point or Point3D()
        self.end_point: Point3D = end_point or Point3D()
        self._element_type = ElementType.BEAM
    
    @property
    def length(self) -> float:
        return self.start_point.distance_to(self.end_point)

    def get_solid(self) -> Any:
        from core.occt_kernel import OCCTGeometryKernel
        kernel = OCCTGeometryKernel()
        sp = self.start_point.to_tuple()
        ep = self.end_point.to_tuple()
        length = self.length or 6000.0
        return kernel.create_i_profile_solid(
            profile_name=self.profile_string or "HEA300",
            length=length,
            start_point=sp,
            end_point=ep
        )


class StructuralColumn(StructuralBeam):
    """Column is a vertical beam."""
    def __init__(self, start_point: Optional[Point3D] = None, end_point: Optional[Point3D] = None):
        super().__init__(start_point, end_point)
        self._element_type = ElementType.COLUMN


class ContourPlate(StructuralElement):
    def __init__(self):
        super().__init__()
        self.contour_points: list[Point3D] = []
        self._element_type = ElementType.PLATE
        
    def add_contour_point(self, point: Point3D) -> None:
        self.contour_points.append(point)

    def get_solid(self) -> Any:
        from core.occt_kernel import OCCTGeometryKernel
        kernel = OCCTGeometryKernel()
        pts = [p.to_tuple() for p in self.contour_points] if self.contour_points else [(0, 0, 0), (500, 0, 0), (500, 500, 0), (0, 500, 0)]
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        zs = [p[2] for p in pts]
        dx = max(10.0, max(xs) - min(xs))
        dy = max(10.0, max(ys) - min(ys))
        dz = 20.0
        cx = (max(xs) + min(xs)) / 2.0
        cy = (max(ys) + min(ys)) / 2.0
        cz = (max(zs) + min(zs)) / 2.0
        return kernel.create_box_solid(dx, dy, dz, center=(cx, cy, cz))


class PolyBeam(StructuralElement):
    def __init__(self):
        super().__init__()
        self.contour_points: list[Point3D] = []
        self._element_type = ElementType.POLYBEAM
        
    def add_contour_point(self, point: Point3D) -> None:
        self.contour_points.append(point)


class Wall(StructuralElement):
    def __init__(self):
        super().__init__()
        self._element_type = ElementType.WALL


class Footing(StructuralElement):
    def __init__(self):
        super().__init__()
        self._element_type = ElementType.FOOTING


@dataclass
class Assembly:
    id: int = 0
    guid: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ''
    assembly_number: NumberingSeries = field(default_factory=lambda: NumberingSeries('A', 1))
    main_part: Optional[StructuralElement] = None
    secondaries: list[StructuralElement] = field(default_factory=list)
    sub_assemblies: list[Assembly] = field(default_factory=list)
    
    _assembly_mark: str = ""
    
    def set_main_part(self, element: StructuralElement) -> bool:
        self.main_part = element
        element._set_assembly(self)
        return True
    
    def add_secondary(self, element: StructuralElement) -> bool:
        if element not in self.secondaries:
            self.secondaries.append(element)
            element._set_assembly(self)
            return True
        return False
        
    def remove_secondary(self, element: StructuralElement) -> bool:
        if element in self.secondaries:
            self.secondaries.remove(element)
            element._set_assembly(None)
            return True
        return False
        
    def get_assembly_type(self) -> str:
        # Typically STEEL, CONCRETE, TIMBER
        if self.main_part:
            mat = self.main_part.material_string.lower()
            if 'concrete' in mat or 'c' in mat:
                return "CONCRETE"
            elif 'timber' in mat or 'wood' in mat:
                return "TIMBER"
        return "STEEL"
        
    def get_assembly_mark(self) -> str:
        return self._assembly_mark
        
    def set_assembly_mark(self, mark: str) -> None:
        self._assembly_mark = mark
