"""tests/test_phase161_166_drawing_presentation_suite.py
Comprehensive verification suite for Milestone G (Phases 161 - 166):
Drawing Views Presentation, Annotation & Collision Avoidance (Tekla.Structures.Drawing Parity).
Strictly adheres to Zero-Emoji Policy.
"""

import pytest
import os
import math
from PySide6.QtWidgets import QApplication

from core.drawing_projection_engine import (
    DrawingProjectionEngine,
    DrawingViewProjection,
    ProjectedLine,
    drawing_projection_engine,
)
from core.mark_placement_engine import (
    MarkPlacementEngine,
    DrawingMark,
    mark_placement_engine,
)
from core.associative_dimension_engine import (
    AssociativeDimensionEngine,
    StraightDimensionSet,
    AssociativeAnchorPoint,
    associative_dimension_engine,
)
from core.section_detail_engine import (
    SectionDetailEngine,
    SectionMark,
    DetailMark,
    section_detail_engine,
)
from core.drafting_symbols_engine import (
    DraftingSymbolsEngine,
    RevisionCloud,
    drafting_symbols_engine,
)
from gui.dialogs.drawing_layout_dialog import DrawingLayoutDialog

@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance()
    if not app:
        app = QApplication([])
    return app

def test_phase161_drawing_view_projections():
    """Verifies Phase 161: 3D to 2D orthographic (Front, Top, End) and axonometric Isometric projections."""
    engine = DrawingProjectionEngine()
    pt = (1000.0, 200.0, 3000.0)
    scale = 0.05  # 1:20
    
    # Front: U = X, V = Z
    front = engine.project_point_to_2d(pt, "FRONT", scale)
    assert front == (50.0, 150.0)
    
    # Top: U = X, V = Y
    top = engine.project_point_to_2d(pt, "TOP", scale)
    assert top == (50.0, 10.0)
    
    # Isometric: 30-degree rotation
    iso = engine.project_point_to_2d(pt, "ISOMETRIC", scale)
    assert iso[0] > 0 and iso[1] > 0
    
    # Bounding box 12-edge projection
    box = (0.0, 0.0, 0.0, 4000.0, 300.0, 400.0)
    lines = engine.project_part_bounding_box(box, "FRONT", scale)
    assert len(lines) >= 4

def test_phase162_mark_placement_and_collision_avoidance():
    """Verifies Phase 162: DrawingMark bounding boxes, leader lines, and collision resolution."""
    engine = MarkPlacementEngine()
    
    # Create two marks placed very close so they collide initially
    m1 = engine.create_mark(1, "PART_MARK", "[B101] HEA300", anchor_2d=(100.0, 100.0), preferred_offset=(10.0, 10.0))
    m2 = engine.create_mark(2, "PART_MARK", "[C201] HEB200", anchor_2d=(105.0, 102.0), preferred_offset=(10.0, 10.0))
    
    # Check initial overlap
    b1 = m1.bounds
    b2 = m2.bounds
    overlap_u = min(b1[2], b2[2]) - max(b1[0], b2[0])
    overlap_v = min(b1[3], b2[3]) - max(b1[1], b2[1])
    assert overlap_u > 0 and overlap_v > 0
    
    # Resolve collisions
    resolved = engine.resolve_mark_collisions([m1, m2])
    
    # Verify zero overlap after resolution
    rb1 = resolved[0].bounds
    rb2 = resolved[1].bounds
    new_overlap_u = min(rb1[2], rb2[2]) - max(rb1[0], rb2[0])
    new_overlap_v = min(rb1[3], rb2[3]) - max(rb1[1], rb2[1])
    assert not (new_overlap_u > 0 and new_overlap_v > 0)
    assert len(resolved[0].leader_points) >= 2

def test_phase163_associative_dimensions_and_updates():
    """Verifies Phase 163: chain and running dimensions with associative updates upon model edit."""
    engine = AssociativeDimensionEngine()
    engine.dimension_sets.clear()
    
    ds = engine.create_dimension_set(1, dim_type="CHAIN", orientation="HORIZONTAL", scale=0.05)
    
    # 3 points along a 6m beam: 0mm, 2500mm, 6000mm -> 2D coords: 0, 125, 300
    engine.add_anchor(1, "B1", "START", (0.0, 100.0))
    engine.add_anchor(1, "B1", "HOLE", (125.0, 100.0))
    engine.add_anchor(1, "B1", "END", (300.0, 100.0))
    
    assert len(ds.segments) == 2
    assert ds.segments[0].measured_length == 2500.0
    assert ds.segments[1].measured_length == 3500.0
    
    # Move the hole in 3D: from 2500mm to 3000mm (150mm in 2D)
    engine.update_object_position("B1", (150.0, 100.0), feature_type="HOLE")
    # Recalculated segments
    assert ds.segments[0].measured_length == 3000.0
    assert ds.segments[1].measured_length == 3000.0

def test_phase164_section_and_detail_marks():
    """Verifies Phase 164: section mark cutting line, arrows, and detail mark callouts."""
    engine = SectionDetailEngine()
    
    sm = engine.create_section_mark(1, "A", (50.0, 20.0), (50.0, 180.0), direction="LEFT")
    assert sm.title == "SECTION A-A"
    
    geom = engine.get_section_arrow_geometry(sm)
    assert "start_arrow" in geom
    assert "end_arrow" in geom
    assert geom["start_arrow"]["tip"] != geom["start_arrow"]["base"]
    
    dm = engine.create_detail_mark(2, "D", (120.0, 80.0), radius=20.0, detail_scale="1:5")
    assert dm.title == "DETAIL D (1:5)"
    assert dm.radius == 20.0

def test_phase165_drafting_revision_clouds_and_symbols():
    """Verifies Phase 165: revision cloud scallop arcs and level datum symbols."""
    engine = DraftingSymbolsEngine()
    
    poly = [(10.0, 10.0), (100.0, 10.0), (100.0, 60.0), (10.0, 60.0)]
    rc = engine.create_revision_cloud(1, "B", poly)
    arcs = rc.generate_scallop_arcs()
    assert len(arcs) >= 8  # multiple scallops per side
    assert "peak" in arcs[0]
    
    datum = engine.add_level_datum((200.0, 150.0), 3.500)
    assert datum["text"] == "+EL. 3.500"
    assert len(datum["triangle_pts"]) == 3

def test_phase166_drawing_layout_dialog_headless(qapp):
    """Verifies Phase 166: DrawingLayoutDialog headless initialization and table population."""
    dlg = DrawingLayoutDialog()
    assert dlg.windowTitle() == "Tekla Structures - Drawing Layout & Plotting"
    assert dlg.tab_widget.count() == 2
    assert dlg.table_drawings.rowCount() == 3
    assert "[B101]" in dlg.table_drawings.item(0, 1).text()

def test_zero_emojis_in_source():
    """Enforces zero emojis in all Milestone G source and test files."""
    files = [
        "core/drawing_projection_engine.py",
        "core/mark_placement_engine.py",
        "core/associative_dimension_engine.py",
        "core/section_detail_engine.py",
        "core/drafting_symbols_engine.py",
        "gui/dialogs/drawing_layout_dialog.py",
        "tests/test_phase161_166_drawing_presentation_suite.py",
    ]
    for rel_path in files:
        full_path = os.path.join(os.path.dirname(__file__), "..", rel_path)
        with open(full_path, "r", encoding="utf-8") as f:
            for line_no, line in enumerate(f, start=1):
                for ch in line:
                    code = ord(ch)
                    assert not (0x1F300 <= code <= 0x1FAFF or 0x2700 <= code <= 0x27BF), (
                        f"Emoji detected in {rel_path} line {line_no}: {ch!r} (U+{code:04X})"
                    )
