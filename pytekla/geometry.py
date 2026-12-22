"""
pytekla.geometry

Geometry primitives mirroring Tekla.Structures.Geometry3d for Python, Grasshopper, and automation scripts.
Strict zero-emoji compliance.
"""

from __future__ import annotations
import math
from typing import Tuple, Union, Sequence, Optional, List


class Vector:
    """Represents a 3D vector with mathematical operations."""

    def __init__(self, x: float = 0.0, y: float = 0.0, z: float = 0.0) -> None:
        self.X = float(x)
        self.Y = float(y)
        self.Z = float(z)

    def GetLength(self) -> float:
        return math.sqrt(self.X * self.X + self.Y * self.Y + self.Z * self.Z)

    def Length(self) -> float:
        return self.GetLength()

    def Normalize(self, tolerance: float = 1e-9) -> Vector:
        length = self.GetLength()
        if length > tolerance:
            return Vector(self.X / length, self.Y / length, self.Z / length)
        return Vector(0.0, 0.0, 0.0)

    @staticmethod
    def Dot(v1: Vector, v2: Vector) -> float:
        return v1.X * v2.X + v1.Y * v2.Y + v1.Z * v2.Z

    @staticmethod
    def Cross(v1: Vector, v2: Vector) -> Vector:
        return Vector(
            v1.Y * v2.Z - v1.Z * v2.Y,
            v1.Z * v2.X - v1.X * v2.Z,
            v1.X * v2.Y - v1.Y * v2.X
        )

    def Dot(self, other: Vector) -> float:
        return self.X * other.X + self.Y * other.Y + self.Z * other.Z

    def Cross(self, other: Vector) -> Vector:
        return Vector(
            self.Y * other.Z - self.Z * other.Y,
            self.Z * other.X - self.X * other.Z,
            self.X * other.Y - self.Y * other.X
        )

    def __add__(self, other: Union[Vector, Point]) -> Vector:
        return Vector(self.X + other.X, self.Y + other.Y, self.Z + other.Z)

    def __sub__(self, other: Vector) -> Vector:
        return Vector(self.X - other.X, self.Y - other.Y, self.Z - other.Z)

    def __mul__(self, scalar: float) -> Vector:
        return Vector(self.X * scalar, self.Y * scalar, self.Z * scalar)

    def __rmul__(self, scalar: float) -> Vector:
        return self.__mul__(scalar)

    def __truediv__(self, scalar: float) -> Vector:
        return Vector(self.X / scalar, self.Y / scalar, self.Z / scalar)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Vector):
            return False
        return (
            math.isclose(self.X, other.X, abs_tol=1e-6)
            and math.isclose(self.Y, other.Y, abs_tol=1e-6)
            and math.isclose(self.Z, other.Z, abs_tol=1e-6)
        )

    def __repr__(self) -> str:
        return f"Vector({self.X:g}, {self.Y:g}, {self.Z:g})"

    def to_list(self) -> list[float]:
        return [self.X, self.Y, self.Z]


class Distance:
    """Distance helper mirroring Tekla.Structures.Geometry3d.Distance."""

    @staticmethod
    def PointToPoint(p1: Point, p2: Point) -> float:
        return p1.DistanceTo(p2)


class Point:
    """Represents a 3D coordinate point mirroring Tekla.Structures.Geometry3d.Point."""

    @staticmethod
    def Distance(p1: Point, p2: Point) -> float:
        return p1.DistanceTo(p2)

    def __init__(self, x: float = 0.0, y: float = 0.0, z: float = 0.0) -> None:
        self.X = float(x)
        self.Y = float(y)
        self.Z = float(z)

    @classmethod
    def from_iterable(cls, coords: Sequence[float]) -> Point:
        c = list(coords)
        x = c[0] if len(c) > 0 else 0.0
        y = c[1] if len(c) > 1 else 0.0
        z = c[2] if len(c) > 2 else 0.0
        return cls(x, y, z)

    def DistanceTo(self, other: Point) -> float:
        dx = self.X - other.X
        dy = self.Y - other.Y
        dz = self.Z - other.Z
        return math.sqrt(dx * dx + dy * dy + dz * dz)

    def __add__(self, vec: Vector) -> Point:
        return Point(self.X + vec.X, self.Y + vec.Y, self.Z + vec.Z)

    def __sub__(self, other: Union[Point, Vector]) -> Union[Vector, Point]:
        if isinstance(other, Point):
            return Vector(self.X - other.X, self.Y - other.Y, self.Z - other.Z)
        return Point(self.X - other.X, self.Y - other.Y, self.Z - other.Z)

    def __getitem__(self, idx: int) -> float:
        if idx == 0:
            return self.X
        elif idx == 1:
            return self.Y
        elif idx == 2:
            return self.Z
        raise IndexError("Point index out of range (0-2)")

    def __len__(self) -> int:
        return 3

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Point):
            return False
        return (
            math.isclose(self.X, other.X, abs_tol=1e-6)
            and math.isclose(self.Y, other.Y, abs_tol=1e-6)
            and math.isclose(self.Z, other.Z, abs_tol=1e-6)
        )

    def __repr__(self) -> str:
        return f"Point({self.X:g}, {self.Y:g}, {self.Z:g})"

    def to_list(self) -> list[float]:
        return [self.X, self.Y, self.Z]


class GeometricPlane:
    """Represents a 3D plane mirroring Tekla.Structures.Geometry3d.GeometricPlane."""

    def __init__(
        self,
        origin: Optional[Point] = None,
        normal: Optional[Vector] = None,
        Origin: Optional[Point] = None,
        Normal: Optional[Vector] = None,
    ) -> None:
        self.Origin = Origin or origin or Point(0.0, 0.0, 0.0)
        self.Normal = (Normal or normal or Vector(0.0, 0.0, 1.0)).Normalize()

    def DistanceToPoint(self, pt: Point) -> float:
        vec = pt - self.Origin
        return abs(vec.Dot(self.Normal))

    def __repr__(self) -> str:
        return f"GeometricPlane(Origin={self.Origin}, Normal={self.Normal})"


class CoordinateSystem:
    """Represents a 3D Cartesian coordinate system mirroring Tekla.Structures.Geometry3d.CoordinateSystem."""

    def __init__(
        self,
        origin: Optional[Point] = None,
        axis_x: Optional[Vector] = None,
        axis_y: Optional[Vector] = None,
        Origin: Optional[Point] = None,
        AxisX: Optional[Vector] = None,
        AxisY: Optional[Vector] = None,
    ) -> None:
        self.Origin = Origin or origin or Point(0.0, 0.0, 0.0)
        self.AxisX = (AxisX or axis_x or Vector(1.0, 0.0, 0.0)).Normalize()
        self.AxisY = (AxisY or axis_y or Vector(0.0, 1.0, 0.0)).Normalize()

    @property
    def AxisZ(self) -> Vector:
        return self.AxisX.Cross(self.AxisY).Normalize()

    def __repr__(self) -> str:
        return f"CoordinateSystem(Origin={self.Origin}, AxisX={self.AxisX}, AxisY={self.AxisY})"


class Matrix:
    """4x4 transformation matrix mirroring Tekla.Structures.Geometry3d.Matrix."""

    def __init__(self, elements: Optional[List[List[float]]] = None) -> None:
        if elements:
            self._m = [list(r) for r in elements]
        else:
            self._m = [
                [1.0, 0.0, 0.0, 0.0],
                [0.0, 1.0, 0.0, 0.0],
                [0.0, 0.0, 1.0, 0.0],
                [0.0, 0.0, 0.0, 1.0],
            ]

    @classmethod
    def CreateTranslation(cls, dx: float, dy: float, dz: float) -> Matrix:
        m = cls()
        m._m[0][3] = dx
        m._m[1][3] = dy
        m._m[2][3] = dz
        return m

    @classmethod
    def CreateCoordinateSystemMapping(cls, cs: CoordinateSystem) -> Matrix:
        m = cls()
        z = cs.AxisZ
        m._m[0][0] = cs.AxisX.X
        m._m[0][1] = cs.AxisY.X
        m._m[0][2] = z.X
        m._m[0][3] = cs.Origin.X

        m._m[1][0] = cs.AxisX.Y
        m._m[1][1] = cs.AxisY.Y
        m._m[1][2] = z.Y
        m._m[1][3] = cs.Origin.Y

        m._m[2][0] = cs.AxisX.Z
        m._m[2][1] = cs.AxisY.Z
        m._m[2][2] = z.Z
        m._m[2][3] = cs.Origin.Z
        return m

    def Transform(self, pt: Point) -> Point:
        x = self._m[0][0] * pt.X + self._m[0][1] * pt.Y + self._m[0][2] * pt.Z + self._m[0][3]
        y = self._m[1][0] * pt.X + self._m[1][1] * pt.Y + self._m[1][2] * pt.Z + self._m[1][3]
        z = self._m[2][0] * pt.X + self._m[2][1] * pt.Y + self._m[2][2] * pt.Z + self._m[2][3]
        return Point(x, y, z)


class MatrixFactory:
    """Matrix helper factory mirroring Tekla.Structures.Geometry3d.MatrixFactory."""

    @staticmethod
    def ByCoordinateSystems(from_cs: CoordinateSystem, to_cs: CoordinateSystem) -> Matrix:
        return Matrix.CreateCoordinateSystemMapping(to_cs)

    @staticmethod
    def FromCoordinateSystem(cs: CoordinateSystem) -> Matrix:
        return Matrix.CreateCoordinateSystemMapping(cs)
