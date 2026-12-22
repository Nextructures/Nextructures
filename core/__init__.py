"""
OpenBIM Core Package
"""
from .structural_elements import (
    StructuralElement,
    StructuralBeam,
    StructuralColumn,
    ContourPlate,
    PolyBeam,
    Wall,
    Footing,
    Assembly,
    Point3D,
    Vector3D,
    CoordinateSystem
)
from .profiles import ProfileCatalog, ParametricProfile, ProfileDimensions
from .materials import MaterialCatalog, MaterialProperties
from .numbering import NumberingEngine, PartGeometrySignature, PartType, PositionMark
from .connections import Connection, Baseplate, Endplate, ShearTab, ClipAngle, GussetPlate, Stiffener, MomentEndplate, SpliceConnection
from .connection_solver import TeklaConnectionSolver, TeklaComponentType, GeneratedConnection, IntersectionType
from .wrench_clearance import WrenchClearanceValidator, WrenchClearanceReport, FastenerClearanceSpec
from .auto_connect import AutoConnectManager, AutoConnectRule, AutoConnectResult
from .uel_macro_parser import TeklaUELMacroParser
from .boolean_ops import BooleanOperation, LineCut, FittingPlane, CopeCut, Chamfer, BoltHoleArray, PolygonCut, WeldPrep
from .clash_detection import ClashDetector, AABB, ElementData, ClashResult, ClashType
from .grid_system import GridSystem, GridLine, Elevation
from .magnetic_grid import (
    MagneticGridManager,
    MagneticBinding,
    HandleType,
    GridAxis,
    GridMutationReport,
)
from .erection_phasing import (
    ErectionPhasingManager,
    ErectionTier,
    ErectionStatus,
    PhaseQuantityTakeoff,
    STATUS_COLOR_PALETTE,
    PHASE_PALETTE,
)
from .multiuser_lock_manager import (
    MultiUserLockManager,
    LockDomainType,
    DomainLockRecord,
    ConflictAlert,
)

__all__ = [
    'StructuralElement',
    'StructuralBeam',
    'StructuralColumn',
    'ContourPlate',
    'PolyBeam',
    'Wall',
    'Footing',
    'Assembly',
    'Point3D',
    'Vector3D',
    'CoordinateSystem',
    'ProfileCatalog',
    'ParametricProfile',
    'ProfileDimensions',
    'MaterialCatalog',
    'MaterialProperties',
    'NumberingEngine',
    'PartGeometrySignature',
    'PartType',
    'PositionMark',
    'Connection',
    'Baseplate',
    'Endplate',
    'ShearTab',
    'ClipAngle',
    'GussetPlate',
    'Stiffener',
    'MomentEndplate',
    'SpliceConnection',
    'WrenchClearanceValidator',
    'WrenchClearanceReport',
    'FastenerClearanceSpec',
    'AutoConnectManager',
    'AutoConnectRule',
    'AutoConnectResult',
    'TeklaConnectionSolver',
    'TeklaComponentType',
    'GeneratedConnection',
    'IntersectionType',
    'TeklaUELMacroParser',
    'BooleanOperation',
    'LineCut',
    'FittingPlane',
    'CopeCut',
    'Chamfer',
    'BoltHoleArray',
    'PolygonCut',
    'WeldPrep',
    'ClashDetector',
    'AABB',
    'ElementData',
    'ClashResult',
    'ClashType',
    'GridSystem',
    'GridLine',
    'Elevation',
    'MagneticGridManager',
    'MagneticBinding',
    'HandleType',
    'GridAxis',
    'GridMutationReport',
    'ErectionPhasingManager',
    'ErectionTier',
    'ErectionStatus',
    'PhaseQuantityTakeoff',
    'STATUS_COLOR_PALETTE',
    'PHASE_PALETTE',
    'MultiUserLockManager',
    'LockDomainType',
    'DomainLockRecord',
    'ConflictAlert',
]

