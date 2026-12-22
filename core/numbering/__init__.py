"""
core.numbering package

Advanced Numbering Series, Multi-Model Coordination & Production Reports
Provides full commercial parity with Tekla Structures 2024/2025.
"""

from .legacy import (
    PartType,
    NumberingSeries,
    PartGeometrySignature,
    PositionMark,
    NumberingEngine,
    GeometricHash
)

from .numbering_series import (
    NumberingPolicy,
    PartTypeEnum,
    NumberingRange,
    NumberingSeriesConfig,
    RangeAllocationManager,
    AdvancedPositionMark,
    AdvancedNumberingSeries
)

from .cross_model_numbering import (
    ConflictType,
    ModelNumberingRecord,
    CrossModelConflict,
    CrossModelNumberingLedger,
    CrossModelSyncEngine
)

from .production_reports import (
    FabricationStatus,
    ProductionBOMRecord,
    OrganizerFilter,
    ProductionReportEngine
)

__all__ = [
    # Legacy interfaces
    "PartType",
    "NumberingSeries",
    "PartGeometrySignature",
    "PositionMark",
    "NumberingEngine",
    "GeometricHash",

    # Advanced numbering series
    "NumberingPolicy",
    "PartTypeEnum",
    "NumberingRange",
    "NumberingSeriesConfig",
    "RangeAllocationManager",
    "AdvancedPositionMark",
    "AdvancedNumberingSeries",

    # Cross-model coordination
    "ConflictType",
    "ModelNumberingRecord",
    "CrossModelConflict",
    "CrossModelNumberingLedger",
    "CrossModelSyncEngine",

    # Production reports & fabrication
    "FabricationStatus",
    "ProductionBOMRecord",
    "OrganizerFilter",
    "ProductionReportEngine",
]
