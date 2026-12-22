"""
tests/test_phase3_drawing_drafting_depth.py

Comprehensive Automated Test Suite for Phase 3: Drawing Drafting Depth (Shop Drawing Engine).
Verifies:
1. Pure-Python Hidden Line Removal (HLR) Engine (drawings/hlr_engine.py):
   - 3D to 2D view projections (TOP, FRONT, END, ISOMETRIC, SECTION).
   - Analytical line-against-polygon occlusion and depth comparison.
   - Splitting partially occluded edges into visible solid lines and hidden dashed lines.
   - Discrete dash segment generation for CAD/DXF compatibility.
2. Dynamic 2D Section Cut View Generator (drawings/section_cut_engine.py):
   - Vertical cutting plane slicing through 3D structural members.
   - Extraction of sliced profile geometry (I-beams, channels, plates) with perimeter CUT lines.
   - ANSI31 45-degree steel cross-hatching generation.
   - Background member projection within viewing depth (D_view) and exclusion outside depth.
   - Directional callout symbols (\u25c4\u2500\u2500 [A] ... [A] \u2500\u2500\u25ba) on the parent plan drawing.
3. Title Block & Drawing Sheet Border Template Editor (drawings/title_block_editor.py):
   - Standard sheet border margins (20mm binding margin, 10mm margins).
   - Alphanumeric grid zones (1..8, A..F) and tick marks.
   - Multi-cell parametric title block with project metadata and engineering specs.
   - Associative revision history log table.
   - Template presets (STANDARD_A1, FABRICATION_SHOP_A3, GA_PLAN_A0, AISC_24x36).
   - JSON export and import round-trip.
4. Integrated DrawingEngine workflow:
   - End-to-end rendering of complete shop drawing sheets containing borders, title blocks,
     HLR projected views, and associative section cuts.
"""

import math
import os
import tempfile
import pytest

from drawings.drawing_engine import (
    DrawingEngine,
    DrawingSheet,
    ViewProjection,
    ViewType,
    PaperSize,
    PrintableRect,
)
from drawings.hlr_engine import (
    HLREngine,
    HLREdge,
    HLRResult,
    EdgeVisibility,
    LineStyle,
    ViewFace,
)
from drawings.section_cut_engine import (
    SectionCutEngine,
    SectionCutDefinition,
    SectionCutResult,
)
from drawings.title_block_editor import (
    SheetBorder,
    ParametricTitleBlock,
    TitleBlockPreset,
    SheetSizePreset,
    RevisionRecord,
)


# ==============================================================================
# 1. Hidden Line Removal (HLR) Engine Tests
# ==============================================================================

def test_hlr_projection_and_visibility_basic():
    """Verify basic orthographic projection and visible edge classification for an isolated member."""
    hlr = HLREngine()

    # Single beam along X axis: length 2000mm, width 200mm, height 300mm
    beam = {
        "id": "B1",
        "name": "B1",
        "start_point": (0.0, 0.0, 0.0),
        "end_point": (2000.0, 0.0, 0.0),
        "width": 200.0,
        "height": 300.0,
    }

    res = hlr.compute_view([beam], view_type="TOP", include_hidden=True)
    assert len(res.visible_edges) > 0

    # In an isolated member, outer silhouette edges must be VISIBLE and SOLID
    for edge in res.visible_edges:
        assert edge.visibility == EdgeVisibility.VISIBLE
        assert edge.line_style == LineStyle.SOLID
        assert edge.line_width == 0.35
        assert edge.layer == "VISIBLE"


def test_hlr_occlusion_and_edge_splitting():
    """
    Verify that an edge occluded by a closer solid face is split into visible solid
    and hidden dashed segments.
    """
    hlr = HLREngine()

    # Member 1: Lower horizontal beam at Z=0 running from X=-1000 to X=1000, Y=0
    # dy=200, dz=100 -> Z ranges [-50, 50], Y ranges [-100, 100]
    beam = {
        "id": "LOWER_BEAM",
        "name": "LOWER_BEAM",
        "start_point": (-1000.0, 0.0, 0.0),
        "end_point": (1000.0, 0.0, 0.0),
        "width": 200.0,
        "height": 100.0,
    }

    # Member 2: Upper wide plate at Z=300 (above beam) covering X in [-200, 200] and Y in [-300, 300]
    # dz=50 -> Z ranges [275, 325]
    plate = {
        "id": "UPPER_PLATE",
        "name": "UPPER_PLATE",
        "start_point": (-200.0, 0.0, 300.0),
        "end_point": (200.0, 0.0, 300.0),
        "width": 600.0,
        "height": 50.0,
    }

    # View from TOP looking down -Z:
    # Upper plate is closer to viewer (Z=300 -> depth = -300), lower beam is farther (Z=0 -> depth = 0)
    res = hlr.compute_view([beam, plate], view_type="TOP", include_hidden=True)

    assert len(res.visible_edges) > 0
    assert len(res.hidden_edges) > 0

    # Check that we have hidden edges belonging to LOWER_BEAM
    beam_hidden = [e for e in res.hidden_edges if e.source_id == "LOWER_BEAM"]
    assert len(beam_hidden) > 0
    for e in beam_hidden:
        assert e.visibility == EdgeVisibility.HIDDEN
        assert e.line_style == LineStyle.DASHED
        assert e.layer == "HIDDEN"
        assert e.line_width == 0.18

    # Top edges of LOWER_BEAM (at depth = -50) occluded by the plate must fall within [-200, 200]
    top_hidden = [e for e in beam_hidden if math.isclose(e.depth, -50.0, abs_tol=1e-2)]
    assert len(top_hidden) > 0
    for e in top_hidden:
        min_x = min(e.p1[0], e.p2[0])
        max_x = max(e.p1[0], e.p2[0])
        assert min_x >= -205.0
        assert max_x <= 205.0

    # Also verify that LOWER_BEAM has visible top edges outside the plate zone (X in [-1000, -200] and [200, 1000])
    beam_visible = [e for e in res.visible_edges if e.source_id == "LOWER_BEAM"]
    assert len(beam_visible) > 0
    top_visible = [e for e in beam_visible if math.isclose(e.depth, -50.0, abs_tol=1e-2)]
    assert len(top_visible) >= 2
    assert any(min(e.p1[0], e.p2[0]) <= -990.0 for e in top_visible)
    assert any(max(e.p1[0], e.p2[0]) >= 990.0 for e in top_visible)


def test_hlr_dashed_segment_generator():
    """Verify conversion of continuous dashed lines into discrete dash segments."""
    edge = HLREdge(
        p1=(0.0, 0.0),
        p2=(30.0, 0.0),
        visibility=EdgeVisibility.HIDDEN,
        line_style=LineStyle.DASHED,
        line_width=0.18,
    )

    # Total length 30mm. Dash cycle = 3.0mm dash + 1.5mm gap = 4.5mm
    segments = edge.generate_dashed_segments(dash_len=3.0, gap_len=1.5)
    assert len(segments) >= 6

    # Each dash segment should have length <= 3.0mm
    for p_start, p_end in segments:
        seg_len = math.hypot(p_end[0] - p_start[0], p_end[1] - p_start[1])
        assert seg_len <= 3.01
        assert seg_len > 0.1


def test_hlr_orthographic_and_isometric_projections():
    """Verify coordinate transformation across TOP, FRONT, END, and ISOMETRIC views."""
    pt = (1000.0, 2000.0, 3000.0)

    # TOP: u=x, v=y
    u_top, v_top, _ = HLREngine.project_point(pt, "TOP")
    assert u_top == 1000.0
    assert v_top == 2000.0

    # FRONT: u=x, v=z
    u_front, v_front, _ = HLREngine.project_point(pt, "FRONT")
    assert u_front == 1000.0
    assert v_front == 3000.0

    # END: u=y, v=z
    u_end, v_end, _ = HLREngine.project_point(pt, "END")
    assert u_end == 2000.0
    assert v_end == 3000.0

    # ISOMETRIC: 30 degree projection
    u_iso, v_iso, _ = HLREngine.project_point(pt, "ISOMETRIC")
    cos30 = math.cos(math.radians(30.0))
    sin30 = math.sin(math.radians(30.0))
    assert math.isclose(u_iso, (1000.0 - 2000.0) * cos30, rel_tol=1e-3)
    assert math.isclose(v_iso, 3000.0 - (1000.0 + 2000.0) * sin30, rel_tol=1e-3)


# ==============================================================================
# 2. Dynamic 2D Section Cut View Generator Tests
# ==============================================================================

def test_section_cut_slicing_portal_frame():
    """
    Verify slicing through a 3D portal frame:
    - Roof beam intersecting the cutting plane is sliced with I-beam contour and hatching.
    - Background column within view depth is projected as background geometry.
    - Far column outside view depth or in front is excluded.
    """
    engine = SectionCutEngine()

    # 3D Portal Frame:
    # Column 1: at X=0, Y=0, Z in [0, 4000]
    col1 = {
        "id": "C1",
        "name": "C1",
        "profile": "HEA300",
        "start_point": (0.0, 0.0, 0.0),
        "end_point": (0.0, 0.0, 4000.0),
        "width": 300.0,
        "height": 300.0,
    }
    # Column 2: at X=6000, Y=0, Z in [0, 4000]
    col2 = {
        "id": "C2",
        "name": "C2",
        "profile": "HEA300",
        "start_point": (6000.0, 0.0, 0.0),
        "end_point": (6000.0, 0.0, 4000.0),
        "width": 300.0,
        "height": 300.0,
    }
    # Roof Beam: spanning from (0, 0, 4000) to (6000, 0, 4000)
    beam = {
        "id": "B1",
        "name": "B1",
        "profile": "IPE300",
        "start_point": (0.0, 0.0, 4000.0),
        "end_point": (6000.0, 0.0, 4000.0),
        "width": 150.0,
        "height": 300.0,
    }

    # Cut Definition: Vertical cut at X=2500 across Y in [-1000, 1000]
    # View direction = +1 (looking along +X towards Column 2 at X=6000)
    # Distance to Column 2 is 6000 - 2500 = 3500mm
    cut_def = SectionCutDefinition(
        name="A-A",
        start_point=(2500.0, -1000.0),
        end_point=(2500.0, 1000.0),
        view_direction=-1,      # looking towards +X (Column 2)
        view_depth=4000.0,      # includes Column 2 (dist=3500mm)
        scale=1.0 / 20.0,
        title="SECTION A-A",
        hatch_spacing=5.0,
    )

    result = engine.create_section_cut([col1, col2, beam], cut_def)

    # 1. Check sliced members
    assert len(result.sliced_members) == 1
    assert result.sliced_members[0]["id"] == "B1"

    # 2. Check CUT edges (perimeter of sliced I-beam)
    assert len(result.cut_edges) > 0
    for edge in result.cut_edges:
        assert edge.visibility == EdgeVisibility.CUT_EDGE
        assert edge.line_style == LineStyle.SOLID
        assert edge.line_width == 0.50
        assert edge.layer == "CUT"

    # 3. Check ANSI31 steel cross-hatching
    assert len(result.hatch_lines) > 0
    for h in result.hatch_lines:
        assert h["layer"] == "HATCH"
        assert "start" in h and "end" in h

    # 4. Check background members
    # Column 2 (at X=6000) is in the background (dist=3500mm <= 4000mm)
    assert any(m["id"] == "C2" for m in result.background_members)
    # Column 1 (at X=0) is in front of the viewing plane, so it should NOT be in background
    assert not any(m["id"] == "C1" for m in result.background_members)

    # 5. Check generated ViewProjection
    assert result.view_projection is not None
    assert result.view_projection.view_type == ViewType.SECTION
    assert result.view_projection.scale == 1.0 / 20.0
    assert len(result.view_projection.lines) > 0


def test_section_cut_plan_callout_graphics():
    """Verify the generation of plan view callout symbols with directional viewing arrows."""
    engine = SectionCutEngine()

    cut_def = SectionCutDefinition(
        name="B-B",
        start_point=(0.0, 3000.0),
        end_point=(6000.0, 3000.0),
        view_direction=1,
        title="SECTION B-B",
    )

    result = engine.create_section_cut([], cut_def)

    # Should contain callout lines (cut line + arrow stems + arrow wings)
    assert len(result.callout_lines) >= 6
    cut_line = [l for l in result.callout_lines if l.get("style") == "DASHDOT"]
    assert len(cut_line) == 1
    assert cut_line[0]["layer"] == "SECTION_CALLOUT"

    # Should contain text callouts for [B] at both ends
    assert len(result.callout_texts) == 2
    assert all(t["text"] == "[B]" for t in result.callout_texts)


# ==============================================================================
# 3. Title Block & Drawing Sheet Border Template Editor Tests
# ==============================================================================

def test_sheet_border_margins_and_grid_zones():
    """Verify sheet border printable bounds, margins, and alphanumeric grid zones."""
    # A1 Landscape: 841 x 594 mm
    border = SheetBorder(
        size_preset=SheetSizePreset.A1,
        landscape=True,
        binding_margin=20.0,
        top_margin=10.0,
        right_margin=10.0,
        bottom_margin=10.0,
        grid_zones_x=8,
        grid_zones_y=6,
    )

    assert border.sheet_width == 841.0
    assert border.sheet_height == 594.0

    pr = border.printable_rect()
    assert pr.left() == 20.0
    assert pr.top() == 10.0
    assert pr.width() == 841.0 - 30.0  # 811.0mm
    assert pr.height() == 594.0 - 20.0  # 574.0mm
    assert pr.right() == 831.0
    assert pr.bottom() == 584.0

    lines, texts = border.generate_elements()
    assert len(lines) > 0
    assert len(texts) > 0

    # Grid texts must contain zones 1..8 and A..F
    grid_texts = [t["text"] for t in texts if t.get("layer") == "BORDER_GRID"]
    for i in range(1, 9):
        assert str(i) in grid_texts
    for char in ["A", "B", "C", "D", "E", "F"]:
        assert char in grid_texts


def test_parametric_title_block_multi_table_and_revisions():
    """Verify title block multi-cell layout, steel specs, and stacked revision table."""
    border = SheetBorder(size_preset=SheetSizePreset.A1)
    tb = ParametricTitleBlock.from_preset(
        TitleBlockPreset.STANDARD_A1,
        project_name="High-Rise Steel Tower Phase 2",
        drawing_number="A-201",
        drawing_title="COLUMN C101 FABRICATION DETAIL",
        steel_grade="S355JR",
        bolt_grade="Grade 8.8",
    )

    # Add revisions
    tb.add_revision(rev="C", desc="FROZEN FOR PRODUCTION", date="2026-09-20", by="DET")

    lines, texts = tb.generate_elements(border)
    assert len(lines) > 0
    assert len(texts) > 0

    # Check key text labels
    text_contents = [t["text"] for t in texts]
    assert any("A-201" in t for t in text_contents)
    assert any("COLUMN C101" in t for t in text_contents)
    assert any("S355JR" in t for t in text_contents)
    assert any("FROZEN FOR PRODUCTION" in t for t in text_contents)
    assert any("C" in t for t in text_contents)


def test_title_block_presets_and_json_serialization():
    """Verify preset switching and JSON template serialization / deserialization round-trip."""
    tb_shop = ParametricTitleBlock.from_preset(
        TitleBlockPreset.FABRICATION_SHOP_A3,
        drawing_number="W-PL01",
        client="Heavy Fab Inc."
    )
    assert tb_shop.sheet_size == "A3"
    assert tb_shop.drawing_type == "ASSEMBLY SHOP DRAWING"

    tb_aisc = ParametricTitleBlock.from_preset(
        TitleBlockPreset.AISC_24x36,
        drawing_number="S-301"
    )
    assert tb_aisc.steel_grade == "ASTM A992 Gr 50 / A36"

    # Test JSON round-trip
    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as tmp:
        tmp_path = tmp.name

    try:
        tb_shop.export_template_json(tmp_path)
        assert os.path.exists(tmp_path)

        loaded_tb = ParametricTitleBlock.import_template_json(tmp_path)
        assert loaded_tb.drawing_number == "W-PL01"
        assert loaded_tb.client == "Heavy Fab Inc."
        assert loaded_tb.sheet_size == "A3"
        assert len(loaded_tb.revisions) == len(tb_shop.revisions)
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)


# ==============================================================================
# 4. Integrated DrawingEngine End-to-End Workflow Tests
# ==============================================================================

def test_drawing_engine_end_to_end_shop_drawing():
    """
    Verify complete integrated drawing drafting workflow:
    - SheetBorder + ParametricTitleBlock attached to DrawingEngine
    - Top view generated with HLREngine (visible solid + hidden dashed)
    - Associative Section Cut view generated and attached
    - Serialized render() output verification
    """
    engine = DrawingEngine(output_path="drawings/output/A-C101.dwg")
    engine.sheet = DrawingSheet(size=PaperSize.A1, landscape=True)

    # 1. Apply Title Block & Border
    tb = ParametricTitleBlock.from_preset(
        TitleBlockPreset.STANDARD_A1,
        drawing_number="A-C101",
        drawing_title="PORTAL FRAME ASSEMBLY & SECTION"
    )
    engine.apply_title_block(tb)

    # 2. Add HLR Top View of two overlapping members
    scene_objects = [
        {
            "id": "COL1",
            "name": "COL1",
            "start_point": (0.0, 0.0, 0.0),
            "end_point": (0.0, 0.0, 4000.0),
            "width": 300.0,
            "height": 300.0,
        },
        {
            "id": "BEAM1",
            "name": "BEAM1",
            "start_point": (0.0, 0.0, 4000.0),
            "end_point": (6000.0, 0.0, 4000.0),
            "width": 200.0,
            "height": 300.0,
        }
    ]

    hlr_view = engine.create_hlr_view(
        scene_objects=scene_objects,
        view_type=ViewType.FRONT,
        scale=1.0 / 20.0,
        name="FRONT ELEVATION"
    )
    assert len(hlr_view.lines) > 0

    # 3. Add Dynamic Section Cut
    sec_engine = SectionCutEngine()
    cut_def = SectionCutDefinition(
        name="A-A",
        start_point=(3000.0, -500.0),
        end_point=(3000.0, 500.0),
        view_direction=1,
        view_depth=2000.0,
        scale=1.0 / 10.0,
        title="SECTION A-A"
    )
    cut_res = sec_engine.create_section_cut(scene_objects, cut_def)
    engine.add_section_cut(cut_res)

    # 4. Render drawing sheet
    rendered = engine.render()
    assert rendered["sheet_width"] == 841.0
    assert rendered["sheet_height"] == 594.0
    assert rendered["views_count"] >= 3

    # Verify line styles and layers present in the rendered document
    all_lines = []
    for v in rendered["views"]:
        all_lines.extend(v.get("lines", []))

    styles = {l.get("style") for l in all_lines if l.get("style")}
    layers = {l.get("layer") for l in all_lines if l.get("layer")}

    assert "SOLID" in styles
    assert "CUT" in layers or any(l.get("visibility") == "CUT_EDGE" for l in all_lines)
    assert "BORDER_INNER" in layers
    assert "TITLE_BLOCK_BORDER" in layers
