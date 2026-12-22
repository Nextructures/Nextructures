"""
drawings package.

Structural 2D shop drawings, General Arrangement (GA) drawings,
Hidden Line Removal (HLR) projection, dynamic section cut engine,
title blocks, and sheet layout management.
"""

from .drawing_engine import (
    DrawingEngine,
    DrawingSheet,
    DrawingSheetData,
    DrawingViewSpot,
    ViewProjection,
    ViewType,
    PaperSize,
    PrintableRect,
    PAPER_DIMENSIONS,
    GADrawingGenerator,
    AssemblyDrawingGenerator,
    resolve_mark_overlaps,
)

from .hlr_engine import (
    HLREngine,
    HLREdge,
    HLRResult,
    EdgeVisibility,
    LineStyle,
    Point2D,
    Point3D,
    ViewFace,
    ViewEdge3D,
)

from .section_cut_engine import (
    SectionCutEngine,
    SectionCutDefinition,
    SectionCutResult,
)

from .title_block_editor import (
    SheetBorder,
    ParametricTitleBlock,
    TitleBlockPreset,
    SheetSizePreset,
    RevisionRecord,
    STANDARD_SHEET_DIMENSIONS,
)

from .title_block import TitleBlock

__all__ = [
    # Drawing Engine Core
    "DrawingEngine",
    "DrawingSheet",
    "DrawingSheetData",
    "DrawingViewSpot",
    "ViewProjection",
    "ViewType",
    "PaperSize",
    "PrintableRect",
    "PAPER_DIMENSIONS",
    "GADrawingGenerator",
    "AssemblyDrawingGenerator",
    "resolve_mark_overlaps",

    # HLR
    "HLREngine",
    "HLREdge",
    "HLRResult",
    "EdgeVisibility",
    "LineStyle",
    "Point2D",
    "Point3D",
    "ViewFace",
    "ViewEdge3D",

    # Section Cut
    "SectionCutEngine",
    "SectionCutDefinition",
    "SectionCutResult",

    # Title Block & Borders
    "SheetBorder",
    "ParametricTitleBlock",
    "TitleBlockPreset",
    "SheetSizePreset",
    "RevisionRecord",
    "STANDARD_SHEET_DIMENSIONS",
    "TitleBlock",
]
