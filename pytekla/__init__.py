"""
pytekla

Pythonic Open API mirroring Tekla Structures Open API.
Enables structural engineers, computational designers, Grasshopper scripts, and automation tools
to interact seamlessly with OpenBIM and Tekla Structures models.
Strict zero-emoji compliance.
"""

from .geometry import (
    Point,
    Vector,
    GeometricPlane,
    CoordinateSystem,
    Matrix,
    MatrixFactory,
    Distance,
)
from .model_objects import (
    Identifier,
    NumberingSeries,
    Offset,
    DeformingData,
    Position,
    ModelObject,
    Part,
    Profile,
    Material,
    Beam,
    Column,
    PolyBeam,
    ContourPoint,
    Contour,
    ContourPlate,
    BoltArray,
    Weld,
    Assembly,
    CutPlane,
    Fitting,
)
from .model import (
    Model,
    ModelInfo,
    ProjectInfo,
    WorkPlaneHandler,
    ModelObjectEnumerator,
    ModelObjectSelector,
)
from .drawing import (
    DrawingObject,
    ContainerView,
    Text,
    Line,
    StraightDimensionSet,
    Drawing,
    GADrawing,
    AssemblyDrawing,
    CastUnitDrawing,
    SinglePartDrawing,
    DrawingEnumerator,
    DrawingHandler,
)
from .livelink import TeklaLiveLink

__all__ = [
    "Point",
    "Vector",
    "GeometricPlane",
    "CoordinateSystem",
    "Matrix",
    "Identifier",
    "Position",
    "ModelObject",
    "Part",
    "Beam",
    "Column",
    "PolyBeam",
    "ContourPoint",
    "Contour",
    "ContourPlate",
    "BoltArray",
    "Weld",
    "Assembly",
    "CutPlane",
    "Fitting",
    "Model",
    "ModelInfo",
    "ProjectInfo",
    "WorkPlaneHandler",
    "ModelObjectEnumerator",
    "ModelObjectSelector",
    "DrawingObject",
    "ContainerView",
    "Text",
    "Line",
    "StraightDimensionSet",
    "Drawing",
    "GADrawing",
    "AssemblyDrawing",
    "CastUnitDrawing",
    "SinglePartDrawing",
    "DrawingEnumerator",
    "DrawingHandler",
    "TeklaLiveLink",
]
