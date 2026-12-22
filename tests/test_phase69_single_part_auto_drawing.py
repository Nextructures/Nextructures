"""
tests/test_phase69_single_part_auto_drawing.py

Comprehensive Automated Test Suite for Phase 69:
Automatic Drawing Generation System (Part 1) -- Single-Part Detail Drawings (W-Drawings),
Orthographic Views, Auto-Dimensioning & Auto-Annotation.

Verifies:
1. SinglePartDrawingEngine model extraction for I-beams, Plates, Channels, Angles, and Hollow Sections.
2. Orthographic view creation (FRONT, TOP, END) with strict orthogonal coordinate alignment.
3. Hierarchical 2-tier auto-dimensioning (running hole pitch chains, overall length, depth, gauges).
4. Tekla-standard Part Mark badges, hole callouts, AWS weld symbols, and orientation marks.
5. Strict zero-emoji compliance across all CAD annotations and dimension labels.
6. Automatic optimal scale (1:5 to 1:50) and paper sheet size (A4 to A1) selection.
7. Conversion to DrawingEngine and DrawingSheet data structures.
8. Integration with ShopDrawingCanvasWidget, ShopDrawingCanvasDialog, and DrawingManagerDialog.
"""

import sys
import re
import pytest
from PySide6.QtWidgets import QApplication

from drawings.single_part_drawing import SinglePartDrawingEngine, SinglePartDrawing, SinglePartData
from drawings.dimensions import DimensionEngine, DimensionStyle, DimensionText
from drawings.annotations import AnnotationEngine
from drawings.drawing_engine import DrawingEngine, ViewType, PaperSize
from drawings.drawing_manager import DrawingManagerDialog
from gui.dialogs.shop_drawing_canvas import ShopDrawingCanvasWidget, ShopDrawingCanvasDialog


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    return app


# ==============================================================================
# 1. Model Extraction Tests
# ==============================================================================

def test_single_part_extraction_ibeam():
    """Verifies geometry and property extraction for standard I-beam / W-shape."""
    engine = SinglePartDrawingEngine()
    model_obj = {
        "id": 101,
        "name": "COLUMN C1",
        "type": "COLUMN",
        "profile": "W14X82",
        "material": "A992",
        "dz": 4200.0,
        "dx": 363.0,
        "dy": 257.0,
        "holes": [
            {"flank": "v", "x": 100.0, "y": 181.5, "diameter": 22.0},
            {"flank": "v", "x": 200.0, "y": 181.5, "diameter": 22.0},
            {"flank": "v", "x": 4000.0, "y": 181.5, "diameter": 22.0},
            {"flank": "v", "x": 4100.0, "y": 181.5, "diameter": 22.0},
        ],
    }

    data = engine.extract_from_model_object(model_obj)
    assert data.profile_type == "I"
    assert data.depth == pytest.approx(363.0, abs=1.0)
    assert data.flange_width == pytest.approx(257.0, abs=1.0)
    assert data.length == pytest.approx(4200.0, abs=1.0)
    assert data.weight_kg > 400.0  # W14X82 is ~122 kg/m * 4.2m ~ 512 kg
    assert len(data.holes) == 4
    assert data.drawing_number == "W-COLUMN"


def test_single_part_extraction_plate():
    """Verifies geometry extraction for structural steel connection plate / baseplate."""
    engine = SinglePartDrawingEngine()
    model_obj = {
        "id": 202,
        "name": "BASEPLATE PL1",
        "type": "BASEPLATE",
        "profile": "PL25*500*500",
        "material": "A36",
        "dx": 500.0,
        "dy": 500.0,
        "dz": 25.0,
    }

    data = engine.extract_from_model_object(model_obj)
    assert data.profile_type == "PLATE"
    assert data.length == pytest.approx(500.0, abs=1.0)
    assert data.depth == pytest.approx(500.0, abs=1.0)
    assert data.flange_thickness == pytest.approx(25.0, abs=1.0)
    assert len(data.holes) == 4  # Standard 4-corner hole array generated for plate
    assert data.weight_kg > 40.0  # 0.5 * 0.5 * 0.025 * 7850 ~ 49 kg


def test_single_part_extraction_channels_and_tubes():
    """Verifies profile type recognition for Channel, Angle, and Hollow Sections."""
    engine = SinglePartDrawingEngine()

    # Channel C-shape
    ch_obj = {"id": 1, "profile": "UPN200", "type": "BEAM", "dx": 3000.0}
    ch_data = engine.extract_from_model_object(ch_obj)
    assert ch_data.profile_type == "CHANNEL"
    assert ch_data.depth == pytest.approx(200.0, abs=5.0)

    # Angle L-shape
    ang_obj = {"id": 2, "profile": "L100*100*10", "type": "BRACE", "dx": 2500.0}
    ang_data = engine.extract_from_model_object(ang_obj)
    assert ang_data.profile_type == "ANGLE"
    assert ang_data.depth == pytest.approx(100.0, abs=5.0)

    # Hollow Rectangular Tube
    rhs_obj = {"id": 3, "profile": "HSS200*100*8", "type": "BEAM", "dx": 4000.0}
    rhs_data = engine.extract_from_model_object(rhs_obj)
    assert rhs_data.profile_type == "RHS"
    assert rhs_data.depth == pytest.approx(200.0, abs=5.0)


# ==============================================================================
# 2. View Generation & Orthogonal Alignment Tests
# ==============================================================================

def test_single_part_view_generation_and_orthogonal_alignment():
    """
    Verifies that Front, Top, and End views are generated and strictly aligned:
    - Top view center X must equal Front view center X.
    - End view center Y must equal Front view center Y.
    - Scale must be identical across all views on the sheet.
    """
    engine = SinglePartDrawingEngine()
    model_obj = {
        "id": 10,
        "name": "BEAM B1",
        "profile": "HEA300",
        "material": "S355JR",
        "dx": 6000.0,
    }

    dwg = engine.generate_drawing(model_obj)
    views = dwg["views"]

    assert "front" in views
    assert "top" in views
    assert "end" in views

    front = views["front"]
    top = views["top"]
    end = views["end"]

    # 1. Scale consistency
    assert front["scale"] == top["scale"]
    assert front["scale"] == end["scale"]
    assert front["scale"] > 0.0

    # 2. Orthogonal Alignment:
    # Top view aligned horizontally with Front view
    assert top["cx"] == pytest.approx(front["cx"], abs=1e-3)
    # Top view placed above Front view (lower Y in screen coords)
    assert top["cy"] < front["cy"]

    # End view aligned vertically with Front view
    assert end["cy"] == pytest.approx(front["cy"], abs=1e-3)
    # End view placed to the right of Front view (greater X)
    assert end["cx"] > front["cx"]

    # 3. Geometric Proportions
    scale = front["scale"]
    assert front["length"] == pytest.approx(6000.0 * scale, abs=0.5)
    assert top["length"] == pytest.approx(6000.0 * scale, abs=0.5)


# ==============================================================================
# 3. Hierarchical Auto-Dimensioning Tests
# ==============================================================================

def test_hierarchical_auto_dimensioning_chains():
    """
    Verifies 2-tier dimension placement:
    - Tier 1: running hole pitch chain (0 -> h1 -> h2 ... -> L).
    - Tier 2: overall bounding dimension (Length L) placed at outer offset.
    - Depth and flange width dimensions.
    """
    engine = SinglePartDrawingEngine()
    model_obj = {
        "id": 15,
        "name": "BEAM B2",
        "profile": "HEA300",
        "dx": 5000.0,
        "holes": [
            {"flank": "v", "x": 100.0, "y": 145.0, "diameter": 22.0},
            {"flank": "v", "x": 200.0, "y": 145.0, "diameter": 22.0},
            {"flank": "v", "x": 4800.0, "y": 145.0, "diameter": 22.0},
            {"flank": "v", "x": 4900.0, "y": 145.0, "diameter": 22.0},
        ]
    }

    dwg = engine.generate_drawing(model_obj)
    dims = dwg["dimensions"]
    assert len(dims) >= 6

    # Verify overall length dimension exists and has outer offset
    overall_dims = [d for d in dims if "Overall Length" in str(d.get("text", ""))]
    assert len(overall_dims) == 1
    assert overall_dims[0]["offset"] == pytest.approx(42.0, abs=1.0)
    assert "5000 mm" in overall_dims[0]["text"]

    # Verify running hole pitch dimensions exist
    pitch_texts = [d["text"] for d in dims if d.get("offset") == 22.0]
    assert "100" in pitch_texts  # 0 -> 100
    assert "4600" in pitch_texts  # 200 -> 4800

    # Verify overall depth dimension
    depth_dims = [d for d in dims if d.get("offset") == -30.0]
    assert len(depth_dims) >= 1
    assert "290 mm" in depth_dims[0]["text"]


# ==============================================================================
# 4. Auto-Annotation & Zero-Emoji Compliance Tests
# ==============================================================================

def test_auto_annotations_and_zero_emoji_policy():
    """
    Verifies:
    1. Part Mark badge format: '[mark] profile material (L=...)'.
    2. Hole callout e.g. 'Nx \u00d8D HOLES'.
    3. AWS D1.1 / ISO 2553 weld callouts.
    4. Orientation mark e.g. '<-- REF END / TOP'.
    5. STRICT ZERO EMOJIS across all text annotations.
    """
    engine = SinglePartDrawingEngine()
    model_obj = {
        "id": 20,
        "name": "BEAM B3",
        "part_mark": "w20",
        "profile": "HEA300",
        "material": "S355JR",
        "dx": 5500.0,
        "holes": [
            {"flank": "v", "x": 100.0, "y": 145.0, "diameter": 22.0},
            {"flank": "v", "x": 200.0, "y": 145.0, "diameter": 22.0},
        ],
        "welds": [
            {"size": 8.0, "type": "Fillet", "field": False}
        ]
    }

    dwg = engine.generate_drawing(model_obj)

    # 1. Part Mark badge
    part_marks = dwg["part_marks"]
    assert len(part_marks) >= 2  # Member badge + Hole callout
    badge_text = part_marks[0]["text"]
    assert "[w20]" in badge_text
    assert "HEA300" in badge_text
    assert "S355JR" in badge_text
    assert "L=5500" in badge_text

    # 2. Hole callout
    hole_callout = part_marks[1]["text"]
    assert "2x \u00d822 HOLES" in hole_callout

    # 3. Weld callout
    weld_callouts = dwg["weld_callouts"]
    assert len(weld_callouts) >= 1
    assert "a=8" in weld_callouts[0]["text"]
    assert "Fillet" in weld_callouts[0]["text"]

    # 4. Orientation mark
    extra_texts = dwg["extra_texts"]
    assert any("REF END" in t["text"] for t in extra_texts)

    # 5. Strict Zero-Emoji Policy Verification
    emoji_regex = re.compile(r"[\U00010000-\U0010ffff\u2600-\u26ff\u2700-\u27bf\u2300-\u23ff]")
    all_strings = []
    for pm in part_marks:
        all_strings.append(pm["text"])
    for wc in weld_callouts:
        all_strings.append(wc["text"])
    for et in extra_texts:
        all_strings.append(et["text"])
    for dim in dwg["dimensions"]:
        all_strings.append(dim["text"])

    for s in all_strings:
        assert not emoji_regex.search(s), f"Zero-emoji policy violation in string: '{s}'"


# ==============================================================================
# 5. Optimal Layout & Scale Selection Tests
# ==============================================================================

def test_optimal_layout_and_scale_selection():
    """
    Verifies automatic scaling and paper sheet selection for diverse part sizes:
    - Small plate (500mm) should select 1:5 scale on A4 or A3.
    - Long beam (12000mm) should select 1:30 or 1:50 scale on A2 or A1.
    """
    engine = SinglePartDrawingEngine()

    # Small plate
    small_plate = {"name": "PL1", "type": "PLATE", "profile": "PL20*300*300", "dx": 300.0, "dy": 300.0}
    dwg_small = engine.generate_drawing(small_plate)
    assert dwg_small["size"] in ("A4", "A3")
    scale_val = float(eval(dwg_small["scale"].replace(":", "/")))
    assert scale_val >= 1.0 / 10.0  # Detailed close-up scale

    # Extra long girder
    long_girder = {"name": "GIRDER G1", "profile": "W36X194", "dx": 12000.0}
    dwg_long = engine.generate_drawing(long_girder)
    assert dwg_long["size"] in ("A2", "A1")
    scale_val_long = float(eval(dwg_long["scale"].replace(":", "/")))
    assert scale_val_long <= 1.0 / 25.0  # Compact overview scale


# ==============================================================================
# 6. DrawingEngine Integration & Backward Compatibility Tests
# ==============================================================================

def test_to_drawing_engine_and_backward_compatibility():
    """
    Verifies that SinglePartDrawingEngine integrates cleanly with core DrawingEngine
    and preserves backward compatibility with SinglePartDrawing.
    """
    model_obj = {
        "name": "COLUMN C1",
        "profile": "HEA300",
        "material": "S355JR",
        "dx": 4000.0,
    }

    # Test modern to_drawing_engine
    engine = SinglePartDrawingEngine()
    dwg_engine = engine.to_drawing_engine(model_obj)
    assert isinstance(dwg_engine, DrawingEngine)
    assert len(dwg_engine.views) == 3
    view_types = [v.view_type for v in dwg_engine.views]
    assert ViewType.FRONT in view_types
    assert ViewType.TOP in view_types
    assert ViewType.END in view_types

    # Test backward-compatible SinglePartDrawing class
    sp = SinglePartDrawing("output.dwg", model_obj)
    views_dict = sp.generate_views()
    assert "front" in views_dict
    assert "top" in views_dict
    assert "end" in views_dict

    rendered = sp.render()
    assert "drawing_number" in rendered
    assert "bom_table" in rendered


# ==============================================================================
# 7. GUI Canvas & Drawing List Manager Integration Tests
# ==============================================================================

def test_shop_drawing_canvas_and_dialog_integration(qapp):
    """
    Verifies ShopDrawingCanvasWidget and ShopDrawingCanvasDialog:
    1. Batch generation produces real SinglePartDrawingEngine W-drawings.
    2. ShopDrawingCanvasWidget successfully renders real holes, profile polygons, and extra texts.
    """
    scene_objects = [
        {"id": 1, "name": "COLUMN C1", "type": "COLUMN", "profile": "W14X82", "material": "A992", "dz": 4000.0},
        {"id": 2, "name": "BEAM B1", "type": "BEAM", "profile": "HEA300", "material": "S355JR", "dx": 6000.0},
    ]

    # Test Dialog batch generation
    dlg = ShopDrawingCanvasDialog(scene_objects=scene_objects)
    assert len(dlg.generated_drawings) >= 4  # 2 Assembly (A) + 2 Single-Part (W)

    w_drawings = [d for k, d in dlg.generated_drawings.items() if k.startswith("W-")]
    assert len(w_drawings) == 2
    for w_dwg in w_drawings:
        assert "part_data" in w_dwg
        assert "views" in w_dwg
        assert "dimensions" in w_dwg
        assert "part_marks" in w_dwg

    # Test Widget loading and rendering
    canvas = ShopDrawingCanvasWidget()
    canvas.load_drawing(w_drawings[0])
    assert canvas.scene.items()  # Canvas items rendered on QGraphicsScene
    assert len(canvas.scene.items()) > 20  # Sheet, title block, BOM, views, dimensions, annotations


def test_drawing_manager_dialog_integration(qapp):
    """
    Verifies DrawingManagerDialog populates W-drawings with computed paper sizes and scales.
    """
    scene_objects = [
        {"id": 1, "name": "COLUMN C1", "type": "COLUMN", "profile": "W14X82", "dz": 4000.0},
        {"id": 2, "name": "BEAM B1", "type": "BEAM", "profile": "HEA300", "dx": 6000.0},
    ]

    dm = DrawingManagerDialog(scene_objects=scene_objects)
    assert dm.table.rowCount() >= 4

    # Check for W-drawings in table
    found_w = False
    for r in range(dm.table.rowCount()):
        mark = dm.table.item(r, 0).text()
        dtype = dm.table.item(r, 1).text()
        size = dm.table.item(r, 3).text()
        scale = dm.table.item(r, 4).text()
        if "Single Part" in dtype:
            found_w = True
            assert size in ("A4", "A3", "A2", "A1")
            assert "1:" in scale
    assert found_w
