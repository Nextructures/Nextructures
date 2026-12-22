"""
tests/test_phase70_assembly_auto_drawing.py

Comprehensive Automated Test Suite for Phase 70:
Automatic Drawing Generation System (Part 2) -- Automatic Assembly Drawing Generation (A-Drawings),
Multi-Part Views, BOM Parts List, Auto-Dimensioning & Weld/Bolt Callouts.

Verifies:
1. Multi-part assembly structure extraction: main chord/shaft + secondary attached fittings.
2. Default standard Tekla connection fittings generation (baseplates, cap plates, stiffeners, endplates).
3. Combined assembly weights, surface area, and Center of Gravity (CoG) calculation.
4. Orthographic multi-part view generation (FRONT, TOP, END) with attached secondary parts.
5. Hierarchical assembly auto-dimensioning: secondary part running chain, overall bounding dimension, section details.
6. Automatic Tekla-style assembly annotations: part marks (m1, p1, p2, st1), AWS/ISO weld callouts, and erection marks.
7. Assembly Bill of Materials (BOM) parts list table generation.
8. Automatic optimal layout, scale (1:10 to 1:50), and sheet size (A3 to A0) selection.
9. End-to-end drawing dictionary output and DrawingSheet integration.
10. ShopDrawingCanvasWidget and ShopDrawingCanvasDialog assembly rendering.
11. DrawingManagerDialog assembly integration.
12. Strict zero-emoji compliance across all CAD annotations, badges, and HUDs.
13. Backward compatibility with legacy AssemblyShopDrawing and AssemblyDrawingGenerator.
"""

import sys
import re
import pytest
from PySide6.QtWidgets import QApplication

from drawings.assembly_drawing import (
    AssemblyDrawingEngine,
    AssemblyData,
    SecondaryPartData,
    AssemblyShopDrawing,
)
from drawings.single_part_drawing import SinglePartData
from drawings.drawing_engine import (
    AssemblyDrawingGenerator,
    PaperSize,
    ViewType,
)
from drawings.drawing_manager import DrawingManagerDialog
from gui.dialogs.shop_drawing_canvas import (
    ShopDrawingCanvasWidget,
    ShopDrawingCanvasDialog,
)


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    return app


# ==============================================================================
# 1. Multi-Part Assembly Model Extraction Tests
# ==============================================================================

def test_assembly_extraction_column_with_default_fittings():
    """Verifies assembly structure extraction for standard column with baseplate, cap plate, and stiffeners."""
    engine = AssemblyDrawingEngine()
    column_obj = {
        "id": 10,
        "name": "COLUMN C1",
        "type": "COLUMN",
        "profile": "W14X82",
        "material": "A992",
        "dz": 4000.0,
        "dx": 363.0,
        "dy": 257.0,
    }

    ass = engine.extract_from_model_assembly(column_obj, assembly_mark="C1")
    assert ass.assembly_mark == "A-C1"
    assert ass.main_part.mark == "C1-1"
    assert ass.main_part.length == 4000.0
    assert ass.main_part.profile_type == "I"

    # Default column has baseplate, cap plate, and web stiffeners
    assert len(ass.secondary_parts) >= 3
    sec_names = [sp.name for sp in ass.secondary_parts]
    assert "BASEPLATE" in sec_names
    assert "CAP PLATE" in sec_names
    assert "WEB STIFFENER" in sec_names

    # Check total weight computation
    expected_wt = ass.main_part.weight_kg + sum(sp.weight_kg for sp in ass.secondary_parts)
    assert ass.total_weight_kg == pytest.approx(expected_wt, abs=0.5)

    # Check CoG along X
    assert 0.0 < ass.cog[0] < 4000.0


def test_assembly_extraction_beam_with_endplates():
    """Verifies assembly structure extraction for beam with endplates at both ends."""
    engine = AssemblyDrawingEngine()
    beam_obj = {
        "id": 20,
        "name": "BEAM B1",
        "type": "BEAM",
        "profile": "HEA300",
        "material": "S355JR",
        "dx": 6000.0,
        "dy": 300.0,
        "dz": 290.0,
    }

    ass = engine.extract_from_model_assembly(beam_obj, assembly_mark="B1")
    assert ass.assembly_mark == "A-B1"
    assert ass.main_part.mark == "B1-1"
    assert ass.main_part.length == 6000.0

    # Default beam has Endplate A (x=0) and Endplate B (x=L)
    assert len(ass.secondary_parts) == 2
    ep1, ep2 = ass.secondary_parts[0], ass.secondary_parts[1]
    assert ep1.mark == "p1"
    assert ep1.x_pos == 0.0
    assert ep2.mark == "p2"
    assert ep2.x_pos == 6000.0
    assert ep1.weld_type == "Continuous Fillet"


def test_assembly_extraction_with_custom_secondaries():
    """Verifies assembly extraction when explicit secondary parts are supplied."""
    engine = AssemblyDrawingEngine()
    main_obj = {
        "id": 30,
        "name": "CHORD CH1",
        "type": "BEAM",
        "profile": "HEA400",
        "material": "S355",
        "dx": 8000.0,
    }
    custom_secondaries = [
        {
            "id": 31,
            "name": "SHEAR TAB",
            "mark": "st1",
            "profile": "PL12*150*250",
            "material": "S275",
            "x": 2000.0,
            "y": 0.0,
            "length": 12.0,
            "width": 150.0,
            "height": 250.0,
            "thickness": 12.0,
            "weld_type": "Fillet",
            "weld_size": 6.0,
            "quantity": 2,
        },
        {
            "id": 32,
            "name": "SPLICE PLATE",
            "mark": "sp1",
            "profile": "PL20*300*600",
            "material": "S355",
            "x": 4000.0,
            "length": 20.0,
            "width": 300.0,
            "height": 600.0,
            "thickness": 20.0,
            "weld_type": "Full Pen Butt",
            "weld_size": 10.0,
            "quantity": 1,
        }
    ]

    ass = engine.extract_from_model_assembly(main_obj, secondaries=custom_secondaries, assembly_mark="CH1")
    assert len(ass.secondary_parts) == 2
    assert ass.secondary_parts[0].mark == "st1"
    assert ass.secondary_parts[0].quantity == 2
    assert ass.secondary_parts[1].mark == "sp1"
    assert ass.secondary_parts[1].x_pos == 4000.0


# ==============================================================================
# 2. Multi-Part View Generation Tests
# ==============================================================================

def test_assembly_views_generation():
    """Verifies generation of FRONT, TOP, and END views containing attached secondaries."""
    engine = AssemblyDrawingEngine()
    beam_obj = {
        "name": "BEAM B1",
        "type": "BEAM",
        "profile": "HEA300",
        "material": "S355",
        "dx": 6000.0,
    }
    ass = engine.extract_from_model_assembly(beam_obj, assembly_mark="B1")
    _, scale, origins = engine.calculate_optimal_layout(ass)
    views = engine.generate_views(ass, scale, origins)

    assert "front" in views
    assert "top" in views
    assert "end" in views

    front = views["front"]
    assert front["real_length"] == 6000.0
    assert front["length"] == pytest.approx(6000.0 * scale, abs=0.1)
    assert "secondaries" in front
    assert len(front["secondaries"]) == len(ass.secondary_parts)

    # Check that secondaries in front view have scaled coordinates
    sec0 = front["secondaries"][0]
    assert "x" in sec0
    assert "thickness" in sec0
    assert "weld_type" in sec0


# ==============================================================================
# 3. Hierarchical Dimensioning Tests
# ==============================================================================

def test_assembly_hierarchical_dimensions():
    """Verifies multi-tier dimensioning: running chain for secondaries, overall length, and section."""
    engine = AssemblyDrawingEngine()
    col_obj = {
        "name": "COLUMN C1",
        "type": "COLUMN",
        "profile": "W14X82",
        "dz": 4000.0,
    }
    ass = engine.extract_from_model_assembly(col_obj, assembly_mark="C1")
    _, scale, origins = engine.calculate_optimal_layout(ass)
    views = engine.generate_views(ass, scale, origins)
    dims = engine.generate_dimensions(ass, views)

    assert len(dims) >= 3

    # Look for overall length dimension
    overall_dims = [d for d in dims if "Total Length" in d["text"]]
    assert len(overall_dims) == 1
    assert "4000" in overall_dims[0]["text"]
    assert overall_dims[0]["offset"] == 45.0  # Outer tier

    # Look for secondary running chain dimensions
    sec_chain_dims = [d for d in dims if d.get("offset") == 25.0]
    assert len(sec_chain_dims) >= 2

    # Look for section end-view dimensions
    end_dims = [d for d in dims if "Baseplate" in d["text"] or "d=" in d["text"] or "bf=" in d["text"]]
    assert len(end_dims) >= 1


# ==============================================================================
# 4. Auto-Annotation & AWS Weld Callouts Tests
# ==============================================================================

def test_assembly_auto_annotations():
    """Verifies part marks, weld callouts, and erection marks with zero emojis."""
    engine = AssemblyDrawingEngine()
    col_obj = {
        "name": "COLUMN C1",
        "type": "COLUMN",
        "profile": "W14X82",
        "material": "A992",
        "dz": 4000.0,
    }
    ass = engine.extract_from_model_assembly(col_obj, assembly_mark="C1")
    _, scale, origins = engine.calculate_optimal_layout(ass)
    views = engine.generate_views(ass, scale, origins)
    part_marks, weld_callouts, extra_texts = engine.generate_annotations(ass, views)

    # 1. Main Part Mark
    assert len(part_marks) >= 1 + len(ass.secondary_parts)
    main_marks = [m for m in part_marks if "m1" in m["text"]]
    assert len(main_marks) == 1
    assert "W14X82" in main_marks[0]["text"]
    assert "A992" in main_marks[0]["text"]

    # 2. Secondary Part Marks
    sec_marks = [m for m in part_marks if "p1" in m["text"] or "p2" in m["text"]]
    assert len(sec_marks) >= 2

    # 3. Weld Callouts
    assert len(weld_callouts) >= len(ass.secondary_parts)
    for wc in weld_callouts:
        assert "a=" in wc["text"]
        assert "mm" in wc["text"]

    # 4. Erection / Reference Mark
    assert len(extra_texts) >= 1
    assert any("<-- REF END / BOTTOM" in t["text"] for t in extra_texts)
    assert any("ERECTION MARK: A-C1" in t["text"] for t in extra_texts)


# ==============================================================================
# 5. Bill of Materials (BOM) Parts List Tests
# ==============================================================================

def test_assembly_bom_table_generation():
    """Verifies complete BOM table generation with pos, mark, profile, length, qty, and weights."""
    engine = AssemblyDrawingEngine()
    beam_obj = {
        "name": "BEAM B1",
        "type": "BEAM",
        "profile": "HEA300",
        "material": "S355",
        "dx": 6000.0,
    }
    ass = engine.extract_from_model_assembly(beam_obj, assembly_mark="B1")
    bom = engine.generate_bom_table(ass)

    assert len(bom) == 1 + len(ass.secondary_parts)

    # Pos 1: Main Part
    pos1 = bom[0]
    assert pos1["pos"] == "1"
    assert pos1["mark"] == "B1-1"
    assert pos1["profile"] == "HEA300"
    assert pos1["length"] == 6000
    assert pos1["qty"] == 1
    assert pos1["material"] == "S355"
    assert pos1["weight_kg"] > 0

    # Pos 2..N: Secondary Parts
    for idx, row in enumerate(bom[1:], start=2):
        assert row["pos"] == str(idx)
        assert row["mark"].startswith("p")
        assert row["qty"] >= 1
        assert row["weight_kg"] > 0


# ==============================================================================
# 6. Optimal Layout & Scale Selection Tests
# ==============================================================================

def test_assembly_optimal_layout_and_scale():
    """Verifies CAD standard scale selection (1:10 to 1:50) and sheet sizing."""
    engine = AssemblyDrawingEngine()

    # Small assembly (2000mm beam)
    beam_small = {"name": "B_SMALL", "type": "BEAM", "profile": "IPE200", "dx": 2000.0}
    ass_small = engine.extract_from_model_assembly(beam_small)
    paper_s, scale_s, _ = engine.calculate_optimal_layout(ass_small)
    assert scale_s >= 1.0 / 25.0  # Should pick detail scale 1:10, 1:15, or 1:20
    assert paper_s in (PaperSize.A3, PaperSize.A2, PaperSize.A1)

    # Large assembly (12000mm transfer girder)
    beam_large = {"name": "GIRDER", "type": "BEAM", "profile": "W36X300", "dx": 12000.0}
    ass_large = engine.extract_from_model_assembly(beam_large)
    paper_l, scale_l, _ = engine.calculate_optimal_layout(ass_large, forced_paper="A1")
    assert scale_l <= 1.0 / 25.0  # On A1, must scale down to 1:30 or smaller
    assert paper_l == PaperSize.A1

    paper_unf, scale_unf, _ = engine.calculate_optimal_layout(ass_large)
    assert paper_unf in (PaperSize.A1, PaperSize.A0)
    assert scale_unf > 0


# ==============================================================================
# 7. End-to-End Drawing Generation Dictionary Tests
# ==============================================================================

def test_assembly_drawing_engine_generate_drawing():
    """Verifies end-to-end generate_drawing returns standard complete drawing dict."""
    engine = AssemblyDrawingEngine()
    col_obj = {
        "name": "COLUMN C1",
        "type": "COLUMN",
        "profile": "W14X82",
        "material": "A992",
        "dz": 4000.0,
    }
    dwg = engine.generate_drawing(col_obj, assembly_mark="C1")

    assert dwg["assembly_mark"] == "A-C1"
    assert dwg["drawing_number"] == "A-C1"
    assert dwg["type"] == "Assembly (A)"
    assert "views" in dwg
    assert "dimensions" in dwg
    assert "part_marks" in dwg
    assert "weld_callouts" in dwg
    assert "bom_table" in dwg
    assert "total_weight_kg" in dwg
    assert "cog_x_mm" in dwg
    assert len(dwg["bom_table"]) >= 3


# ==============================================================================
# 8. Canvas & Dialog Integration Tests
# ==============================================================================

def test_canvas_widget_renders_assembly(qapp):
    """Verifies ShopDrawingCanvasWidget renders assembly sheet with secondaries without errors."""
    engine = AssemblyDrawingEngine()
    col_obj = {
        "name": "COLUMN C1",
        "type": "COLUMN",
        "profile": "W14X82",
        "material": "A992",
        "dz": 4000.0,
    }
    dwg = engine.generate_drawing(col_obj, assembly_mark="C1")

    widget = ShopDrawingCanvasWidget()
    widget.load_drawing(dwg)

    # Verify scene items created
    items = widget.scene.items()
    assert len(items) > 20

    # Ensure paper size matches or can be toggled
    widget.set_paper_size("A2")
    assert widget.paper_size == "A2"


def test_shop_drawing_canvas_dialog_assembly_batch(qapp):
    """Verifies ShopDrawingCanvasDialog 1-click batch generation creates A-Drawings and W-Drawings."""
    elements = [
        {"id": 1, "name": "COLUMN C1", "type": "COLUMN", "profile": "W14X82", "material": "A992", "dz": 4000.0},
        {"id": 2, "name": "BEAM B1", "type": "BEAM", "profile": "HEA300", "material": "S355JR", "dx": 6000.0},
    ]

    dialog = ShopDrawingCanvasDialog(scene_objects=elements)
    dialog.batch_generate_drawings()

    drawings = dialog.generated_drawings
    assert len(drawings) >= 4  # 2 assembly + 2 single part

    # Check Assembly drawings
    assert "A-COLUMN" in drawings or "A-COLUMN_C1" in drawings or any(k.startswith("A-") for k in drawings)
    a_keys = [k for k in drawings if k.startswith("A-")]
    assert len(a_keys) >= 2

    a_dwg = drawings[a_keys[0]]
    assert a_dwg["type"] == "Assembly (A)"
    assert len(a_dwg["bom_table"]) >= 3
    assert "views" in a_dwg

    # Filter by Assembly Drawings (A)
    dialog.combo_filter.setCurrentText("Assembly Drawings (A)")
    assert dialog.table_drawings.rowCount() == len(a_keys)


def test_drawing_manager_dialog_assembly_integration(qapp):
    """Verifies DrawingManagerDialog dynamically loads assembly drawings with optimal scales."""
    elements = [
        {"id": 101, "name": "COLUMN C1", "type": "COLUMN", "profile": "W14X82", "dz": 4000.0},
        {"id": 102, "name": "BEAM B1", "type": "BEAM", "profile": "HEA300", "dx": 6000.0},
    ]

    dlg = DrawingManagerDialog(scene_objects=elements)
    dlg._load_dynamic_drawings()

    table = dlg.table
    assert table.rowCount() >= 4

    # Check for Assembly rows
    ass_rows = []
    for r in range(table.rowCount()):
        dtype = table.item(r, 1).text()
        if "Assembly" in dtype:
            mark = table.item(r, 0).text()
            scale = table.item(r, 4).text()
            size = table.item(r, 3).text()
            ass_rows.append((mark, scale, size))

    assert len(ass_rows) >= 2
    for mark, scale, size in ass_rows:
        assert mark.startswith("A-")
        assert scale.startswith("1:")
        assert size in ("A0", "A1", "A2", "A3", "A4")


# ==============================================================================
# 9. Strict Zero-Emoji Policy Compliance Tests
# ==============================================================================

def test_zero_emoji_assembly_compliance(qapp):
    """
    Scans generated assembly drawing texts, weld symbols, dimension strings,
    and UI dialog elements to guarantee zero emojis are present.
    """
    emoji_regex = re.compile(
        "[\U00010000-\U0010ffff\u2600-\u26ff\u2700-\u27bf\U0001f300-\U0001f5ff\U0001f600-\U0001f64f\U0001f680-\U0001f6ff]"
    )

    engine = AssemblyDrawingEngine()
    col_obj = {
        "name": "COLUMN C1",
        "type": "COLUMN",
        "profile": "W14X82",
        "material": "A992",
        "dz": 4000.0,
    }
    dwg = engine.generate_drawing(col_obj, assembly_mark="C1")

    # Check title, annotations, weld callouts, extra texts, BOM table
    assert not emoji_regex.search(dwg.get("title", ""))
    for m in dwg.get("part_marks", []):
        assert not emoji_regex.search(m.get("text", ""))
    for w in dwg.get("weld_callouts", []):
        assert not emoji_regex.search(w.get("text", ""))
    for e in dwg.get("extra_texts", []):
        assert not emoji_regex.search(e.get("text", ""))
    for d in dwg.get("dimensions", []):
        assert not emoji_regex.search(d.get("text", ""))
    for b in dwg.get("bom_table", []):
        for k, v in b.items():
            assert not emoji_regex.search(str(v))

    # Check ShopDrawingCanvasDialog UI labels and buttons
    dlg = ShopDrawingCanvasDialog(scene_objects=[col_obj])
    assert not emoji_regex.search(dlg.lbl_status.text())


# ==============================================================================
# 10. Backward Compatibility Tests
# ==============================================================================

def test_legacy_assembly_drawing_compatibility():
    """Verifies backward compatibility of AssemblyShopDrawing and AssemblyDrawingGenerator."""
    # 1. AssemblyShopDrawing
    legacy_shop_dwg = AssemblyShopDrawing("A-101", "COLUMN C1", "W14X82", 4000.0)
    assert legacy_shop_dwg.assembly_mark == "A-101"
    assert legacy_shop_dwg.length == 4000.0

    # 2. AssemblyDrawingGenerator delegation
    gen = AssemblyDrawingGenerator()
    col_obj = {
        "name": "COLUMN C1",
        "type": "COLUMN",
        "profile": "W14X82",
        "material": "A992",
        "dz": 4000.0,
    }
    dwg = gen.generate_assembly_drawing(col_obj, assembly_mark="C1")
    assert "A-C1" in dwg["drawing_number"]
    assert dwg["title"] == "FABRICATION ASSEMBLY DRAWING [A-C1]"
    assert dwg["assembly_mark"] == "A-C1"
    assert len(dwg["views"]) >= 3
    assert len(dwg["dimensions"]) >= 3
    assert len(dwg["bom_table"]) >= 3
