"""
tests/test_viewport_phase9.py

Comprehensive Automated Test Suite for Phase 9:
Real-World Production Model Pipeline & 2D Drawing Sheet Viewer Parity:
1. TeklaDrawingIndexer XML metadata parsing, type mapping, sheet sizing, and numbering history.
2. ModelImporter real model folder enrichment with drawings, numbering history, and model directory.
3. DocumentManagerDialog real drawings synchronization, category tree counts, and filtering.
4. ShopDrawingCanvasDialog custom drawing loading, dynamic ISO paper sizing (A0..A4), and BOM generation.
5. DrawingWorkspaceWindow full 2D CAD ribbon tools, live property inspector, and sheet fitting.
6. MainWindow Phase 9 wiring, menu actions, and Document Manager synchronization.
7. Real-world engineer model indexer performance test (P065703-17-7-2026).
"""
import sys as _sys
from pathlib import Path as _PathsPath
_openbim_root = _PathsPath(__file__).resolve().parent
while _openbim_root != _openbim_root.parent and not (_openbim_root / 'core' / 'paths.py').exists():
    _openbim_root = _openbim_root.parent
if str(_openbim_root) not in _sys.path:
    _sys.path.insert(0, str(_openbim_root))
from core.paths import ws_path

import os
import tempfile
import pytest
from pathlib import Path
from PySide6.QtWidgets import QApplication, QTreeWidget, QTreeWidgetItem
from PySide6.QtCore import Qt, QPointF

# Ensure single QApplication
app = QApplication.instance() or QApplication([])

from export.tekla_drawing_indexer import TeklaDrawingIndexer
from export.model_importer import ModelImporter
from gui.dialogs.document_manager_dialog import DocumentManagerDialog
from gui.dialogs.shop_drawing_canvas import ShopDrawingCanvasDialog, ShopDrawingCanvasWidget
from drawings.drawing_workspace_window import DrawingWorkspaceWindow, DrawingRibbonBar


def test_tekla_drawing_indexer_metadata_and_numbering(tmp_path: Path):
    """Verify TeklaDrawingIndexer parses XML metadata and numbering logs accurately."""
    # Create mock drawings folder with sample .dg.metadata files
    dwg_folder = tmp_path / "drawings"
    dwg_folder.mkdir()

    meta1 = """<DrawingVersionMetadata>
<DrawingGuid>guid-1111</DrawingGuid>
<MainObjectGuid>main-guid-1111</MainObjectGuid>
<Author>AICLP7009\\DEll</Author>
<Mark>[1038]</Mark>
<Name>COLUMN</Name>
<Title1>R1</Title1>
<DrawingType>2</DrawingType>
<Revision>1</Revision>
<Width>841</Width>
<Height>594</Height>
<ModifyDate>1785070913</ModifyDate>
<UpToDate>1</UpToDate>
<Lock>2</Lock>
</DrawingVersionMetadata>"""
    (dwg_folder / "D001.dg.metadata").write_text(meta1, encoding="utf-8")
    (dwg_folder / "D001.dg").write_bytes(b"dummy-dg-bytes")

    meta2 = """<DrawingVersionMetadata>
<DrawingGuid>guid-2222</DrawingGuid>
<Mark>w101</Mark>
<Name>PLATE</Name>
<Title1>PL12</Title1>
<DrawingType>1</DrawingType>
<Revision>0</Revision>
<Width>420</Width>
<Height>297</Height>
<ModifyDate>1785070913</ModifyDate>
<UpToDate>0</UpToDate>
<Lock>1</Lock>
</DrawingVersionMetadata>"""
    (dwg_folder / "D002.dg.metadata").write_text(meta2, encoding="utf-8")

    # Index drawings
    drawings = TeklaDrawingIndexer.index_model_drawings(str(tmp_path))
    assert len(drawings) == 2

    d1 = next(d for d in drawings if "[1038]" in d["mark"])
    assert d1["type"] == "Assembly (A)"
    assert d1["category"] == "Assembly"
    assert d1["size"] == "A1"
    assert d1["rev"] == "1"
    assert d1["locked"] is True
    assert d1["status"] == "Locked"
    assert d1["author"] == "AICLP7009\\DEll"
    assert d1["dg_path"].endswith("D001.dg")

    d2 = next(d for d in drawings if "w101" in d["mark"])
    assert d2["type"] == "Single-part (W)"
    assert d2["category"] == "Single-part"
    assert d2["size"] == "A3"
    assert d2["locked"] is False
    assert d2["status"] == "Modified"

    # Test numbering results parsing
    num_txt = """***NUMBERING_HISTORY Numbering (TestEngineer): Wed Aug 12 14:30:00 2026
NUMBERING_HISTORY Modified numbering
Numbering 1520 parts.
Part numbering done in 1s
Numbering 430 assemblies or assembly families
Assembly numbering done in 1s
"""
    (tmp_path / "numberingresults.txt").write_text(num_txt, encoding="utf-8")
    num_sum = TeklaDrawingIndexer.parse_numbering_summary(str(tmp_path))
    assert num_sum["parts_count"] == 1520
    assert num_sum["assemblies_count"] == 430
    assert num_sum["user"] == "TestEngineer"


def test_model_importer_enrichment(tmp_path: Path):
    """Verify ModelImporter attaches model_dir, drawings, and numbering_history."""
    dwg_folder = tmp_path / "drawings"
    dwg_folder.mkdir()
    meta = """<DrawingVersionMetadata>
<Mark>[B/1]</Mark>
<Name>ROOF BEAM</Name>
<DrawingType>2</DrawingType>
<Width>594</Width>
<Height>420</Height>
</DrawingVersionMetadata>"""
    (dwg_folder / "D_B1.dg.metadata").write_text(meta, encoding="utf-8")
    (tmp_path / "numberingresults.txt").write_text("***NUMBERING_HISTORY Numbering (Admin): Date\nNumbering 100 parts.\nNumbering 20 assemblies.", encoding="utf-8")

    importer = ModelImporter()
    base_res = {"source": "Test", "model_name": "TestModel", "objects": []}
    enriched = importer._enrich_with_tekla_folder_data(base_res, str(tmp_path))

    assert "model_dir" in enriched
    assert enriched["drawings_count"] == 1
    assert len(enriched["drawings"]) == 1
    assert enriched["drawings"][0]["mark"] == "[B/1]"
    assert enriched["drawings"][0]["size"] == "A2"
    assert "numbering_history" in enriched
    assert "Numbering 100 parts" in enriched["numbering_history"]


def test_document_manager_with_real_drawings():
    """Verify DocumentManagerDialog populates from provided drawings and updates categories/filters."""
    sample_drawings = [
        {"mark": "[C/1]", "type": "Assembly (A)", "name": "Column C1", "size": "A1", "scale": "1:20", "rev": "0", "date": "2026-07-29", "status": "Up to date", "changes": "-", "frozen": False, "locked": False, "category": "Assembly"},
        {"mark": "[B/1]", "type": "Assembly (A)", "name": "Girder B1", "size": "A2", "scale": "1:20", "rev": "1", "date": "2026-07-29", "status": "Locked", "changes": "-", "frozen": False, "locked": True, "category": "Assembly"},
        {"mark": "[w101]", "type": "Single-part (W)", "name": "Web Plate PL10", "size": "A4", "scale": "1:10", "rev": "0", "date": "2026-07-29", "status": "Frozen", "changes": "-", "frozen": True, "locked": False, "category": "Single-part"},
        {"mark": "[GA-01]", "type": "GA (G)", "name": "General Arrangement Plan", "size": "A1", "scale": "1:100", "rev": "0", "date": "2026-07-29", "status": "Issued", "changes": "-", "frozen": False, "locked": False, "category": "GA"},
        {"mark": "[CU-1]", "type": "Cast unit (C)", "name": "Foundation Pad", "size": "A3", "scale": "1:25", "rev": "0", "date": "2026-07-29", "status": "Up to date", "changes": "-", "frozen": False, "locked": False, "category": "Cast unit"},
    ]

    dlg = DocumentManagerDialog(drawings=sample_drawings)
    assert len(dlg._drawings) == 5

    # Check category item counts
    assert "All drawings (5)" in dlg.item_all.text(0)
    assert "Assembly drawings (A) (2)" in dlg.item_ass.text(0)
    assert "Single-part drawings (W) (1)" in dlg.item_part.text(0)
    assert "General arrangement drawings (G) (1)" in dlg.item_ga.text(0)
    assert "Cast unit drawings (C) (1)" in dlg.item_cast.text(0)
    assert "Frozen drawings (1)" in dlg.item_frozen.text(0)
    assert "Issued drawings (1)" in dlg.item_issued.text(0)

    # Verify filtering by category
    dlg.tree_categories.setCurrentItem(dlg.item_ass)
    assert len(dlg._current_filtered) == 2
    assert all(d["category"] == "Assembly" for d in dlg._current_filtered)

    # Verify search query matching
    dlg.tree_categories.setCurrentItem(dlg.item_all)
    dlg.txt_search.setText("Girder")
    assert len(dlg._current_filtered) == 1
    assert dlg._current_filtered[0]["mark"] == "[B/1]"

    dlg.txt_search.clear()
    dlg.combo_status.setCurrentText("Locked")
    assert len(dlg._current_filtered) == 1
    assert dlg._current_filtered[0]["status"] == "Locked"

    # Verify 2D CAD Editor button exists
    assert hasattr(dlg, "btn_workspace")
    assert hasattr(dlg, "_on_open_workspace_clicked")


def test_shop_drawing_canvas_custom_loading():
    """Verify ShopDrawingCanvasDialog and ShopDrawingCanvasWidget load specific drawing records and handle A0..A4."""
    canvas = ShopDrawingCanvasWidget()
    assert canvas.paper_size == "A1"
    assert canvas.sheet_rect_item is not None

    # Test paper size switching
    for size in ["A0", "A1", "A2", "A3", "A4"]:
        canvas.set_paper_size(size)
        assert canvas.paper_size == size
        w, h = canvas.SHEET_SIZES[size]
        assert canvas.sheet_rect_item.rect().width() == w
        assert canvas.sheet_rect_item.rect().height() == h

    # Test ShopDrawingCanvasDialog with custom drawing_data
    custom_dwg = {
        "mark": "[1045]",
        "type": "Assembly (A)",
        "name": "ROOF TRUSS T1",
        "size": "A1",
        "scale": "1:25",
        "rev": "2",
        "author": "ChiefEngineer",
        "date": "2026-08-01",
    }

    dlg = ShopDrawingCanvasDialog(drawing_data=custom_dwg)
    assert "[1045]" in dlg.generated_drawings
    loaded = dlg.generated_drawings["[1045]"]
    assert loaded["drawing_number"] == "[1045]"
    assert loaded["designer"] == "ChiefEngineer"
    assert loaded["revision"] == "2"
    assert len(loaded["bom_table"]) >= 1


def test_drawing_workspace_window():
    """Verify DrawingWorkspaceWindow ribbon controls, property inspector, and data loading."""
    win = DrawingWorkspaceWindow()
    assert win.ribbon is not None
    assert win.canvas_widget is not None
    assert win.property_dock is not None

    # Verify ribbon buttons
    assert hasattr(win.ribbon, "btn_zoom_fit")
    assert hasattr(win.ribbon, "btn_export_pdf")
    assert hasattr(win.ribbon, "btn_part_mark")
    assert hasattr(win.ribbon, "btn_dim_horiz")

    # Load drawing data and verify property list update
    sample_data = {
        "project_name": "Industrial Warehouse",
        "drawing_number": "A-G101",
        "title": "ROOF GIRDER FABRICATION",
        "scale": "1:20",
        "sheet_size": "A1",
        "revision": "1",
        "designer": "Senior Detailer",
        "date": "2026-07-28",
        "members": [
            {"start": (0, 0), "end": (6000, 0), "width": 300}
        ],
        "grid_lines": [],
        "dimensions": [
            {"start": (0, 0), "end": (6000, 0), "text": "6000 mm"}
        ]
    }

    win.load_drawing_data(sample_data)
    items_text = [win.property_list.item(i).text() for i in range(win.property_list.count())]
    assert any("A-G101" in t for t in items_text)
    assert any("ROOF GIRDER" in t for t in items_text)
    assert any("1:20" in t for t in items_text)
    assert any("Senior Detailer" in t for t in items_text)


def test_main_window_phase9_wiring():
    """Verify MainWindow has Phase 9 drawing workspace actions and model directory synchronization."""
    from gui.main_window import MainWindow
    win = MainWindow()

    assert hasattr(win, "_open_drawing_workspace")
    assert hasattr(win, "_open_document_manager")
    assert hasattr(win, "current_model_dir")

    # Verify Drawings menu contains 2D CAD Drawing Workspace Window
    from PySide6.QtWidgets import QMenu
    drawings_menu = next((m for m in win.findChildren(QMenu) if m.title() == "Drawings"), None)
    assert drawings_menu is not None
    action_texts = [a.text() for a in drawings_menu.actions()]
    assert any("Document Manager" in t for t in action_texts)
    assert any("2D CAD Drawing Workspace Window" in t for t in action_texts)


def test_production_model_indexing_performance():
    """Verify high-speed indexing on real engineer model P065703-17-7-2026 if present."""
    p = Path(str(ws_path(r"ModelsFromEngineers/P065703-17-7-2026")))
    if not p.exists():
        pytest.skip("Real model directory not found, skipping real model performance benchmark.")

    import time
    t0 = time.time()
    drawings = TeklaDrawingIndexer.index_model_drawings(str(p), max_count=500)
    elapsed = time.time() - t0

    assert len(drawings) >= 100, f"Expected at least 100 drawings, got {len(drawings)}"
    assert elapsed < 2.5, f"Indexing took {elapsed:.2f}s, expected < 2.5s"

    summary = TeklaDrawingIndexer.parse_numbering_summary(str(p))
    assert summary.get("parts_count") == 30895
    assert summary.get("assemblies_count") == 8043
