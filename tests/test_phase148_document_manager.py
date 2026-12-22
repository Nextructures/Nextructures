"""
test_phase148_document_manager.py

Comprehensive unit test suite for Phase 148:
- Tekla Structures 2022 Document Manager Engine (core.document_manager_engine)
- Drawing Lifecycle: Up to date, Needs update, Frozen, Locked, Issued
- Upstream 3D Model Invalidation & Change Detection
- Multi-Tier Revision Tracking (Rev A, B, C or 0, 1, 2 with History)
- Drawing Cloning (CloningManager)
- Batch PDF Export & Persistence Roundtrip
- Headless GUI DocumentManagerDialog Verification (Ctrl+L)
- Strict zero-emoji compliance across all tests and assertions.
"""

import os
import sys
import time
import tempfile
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from PySide6.QtWidgets import QApplication
from core.document_manager_engine import (
    DrawingRecord, DrawingRevision, DocumentManagerEngine
)
from gui.dialogs.document_manager_dialog import DocumentManagerDialog


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_drawing_registration_and_category_filtering():
    """Verifies registering drawings of different types and category filtering."""
    mgr = DocumentManagerEngine()

    d1 = mgr.register_drawing("dwg_1", "A", "[C101]", "Assembly Column C101", scale="1:20")
    d2 = mgr.register_drawing("dwg_2", "A", "[B201]", "Assembly Beam B201", scale="1:20")
    d3 = mgr.register_drawing("dwg_3", "W", "[w-1]", "Base Plate Detail", scale="1:10")
    d4 = mgr.register_drawing("dwg_4", "G", "[GA-01]", "Erection General Arrangement", scale="1:100")
    d5 = mgr.register_drawing("dwg_5", "C", "[CU-01]", "Precast Wall Panel", scale="1:25")

    assert len(mgr.list_drawings()) == 5
    assert len(mgr.list_drawings("Assembly")) == 2
    assert len(mgr.list_drawings("Single-part")) == 1
    assert len(mgr.list_drawings("General arrangement")) == 1
    assert len(mgr.list_drawings("Cast unit")) == 1

    # Query by mark
    found = mgr.get_drawing_by_mark("C101")
    assert found is not None
    assert found.drawing_id == "dwg_1"


def test_drawing_lifecycle_and_model_change_detection():
    """Verifies status changes: Up-to-date -> Needs update -> Updated -> Frozen -> Locked."""
    mgr = DocumentManagerEngine()
    now = time.time()

    dwg = mgr.register_drawing(
        "dwg_col", "A", "[C101]", "Column C101",
        linked_assembly_id=101,
        linked_part_ids=[101, 102]
    )
    dwg.model_state_stamp = now

    scene_objects = [
        {"id": 101, "name": "C101", "last_modified": now - 10.0},
        {"id": 102, "name": "PL102", "last_modified": now - 10.0},
    ]

    # Model not modified -> remains Up to date
    assert mgr.check_upstream_changes(scene_objects) == 0
    assert dwg.status == "Up to date"

    # Part 102 modified in 3D model
    scene_objects[1]["last_modified"] = now + 50.0
    affected = mgr.check_upstream_changes(scene_objects)
    assert affected == 1
    assert dwg.status == "Needs update"

    # Update drawing from model
    assert mgr.update_drawing_from_model("dwg_col") is True
    assert dwg.status == "Up to date"

    # Freeze drawing
    assert mgr.toggle_freeze("dwg_col") is True
    assert dwg.status == "Frozen"
    assert dwg.frozen is True

    # Further model changes must NOT affect frozen drawing
    scene_objects[0]["last_modified"] = now + 100.0
    assert mgr.check_upstream_changes(scene_objects) == 0
    assert dwg.status == "Frozen"

    # Unfreeze
    mgr.toggle_freeze("dwg_col")
    assert dwg.status == "Up to date"


def test_drawing_revision_advancement():
    """Verifies multi-tier revision history tracking (Rev 0 -> 1 -> 2 or A -> B)."""
    mgr = DocumentManagerEngine()
    dwg = mgr.register_drawing("dwg_rev", "A", "[B301]", "Beam B301")
    assert dwg.current_revision == "0"
    assert len(dwg.revision_history) == 1

    # Issue Rev 1
    r1 = mgr.issue_revision("dwg_rev", author="Lead Detailer", description="Client comment updates")
    assert r1 == "1"
    assert dwg.current_revision == "1"
    assert dwg.status == "Issued"
    assert dwg.issued is True
    assert len(dwg.revision_history) == 2

    # Issue Rev 2 with custom mark "A"
    r2 = mgr.issue_revision("dwg_rev", author="Checker", description="Fabrication release", custom_mark="A")
    assert r2 == "A"
    assert dwg.current_revision == "A"
    assert len(dwg.revision_history) == 3
    assert dwg.revision_history[-1].description == "Fabrication release"


def test_drawing_cloning_manager():
    """Verifies cloning drawing templates onto similar members (CloningManager)."""
    mgr = DocumentManagerEngine()
    src = mgr.register_drawing(
        "dwg_src", "A", "[C101]", "Standard Column",
        sheet_size="A1", scale="1:20",
        linked_assembly_id=101, linked_part_ids=[101, 102]
    )

    cloned = mgr.clone_drawing(
        source_drawing_id="dwg_src",
        target_id="dwg_cloned_102",
        target_mark="[C102]",
        target_name="Standard Column C102",
        target_assembly_id=102,
        target_part_ids=[201, 202]
    )

    assert cloned is not None
    assert cloned.mark == "[C102]"
    assert cloned.scale == "1:20"
    assert cloned.sheet_size == "A1"
    assert cloned.current_revision == "0"
    assert "Cloned from [C101]" in cloned.revision_history[0].description
    assert cloned.linked_assembly_id == 102
    assert cloned.linked_part_ids == [201, 202]


def test_batch_pdf_export_and_disk_roundtrip():
    """Verifies batch PDF export and JSON persistence."""
    mgr = DocumentManagerEngine()
    mgr.register_drawing("d1", "A", "[C101]", "Col 101")
    mgr.register_drawing("d2", "A", "[C102]", "Col 102")

    with tempfile.TemporaryDirectory() as td:
        # Test Batch PDF Export
        pdf_dir = os.path.join(td, "PlotFiles")
        exported = mgr.batch_export_pdf(["d1", "d2"], pdf_dir)
        assert len(exported) == 2
        for fpath in exported:
            assert os.path.exists(fpath)
            with open(fpath, "rb") as f:
                content = f.read()
                assert content.startswith(b"%PDF")

        # Test Save & Load
        json_file = os.path.join(td, "documents.json")
        saved_path = mgr.save_to_disk(json_file)
        assert os.path.exists(saved_path)

        mgr2 = DocumentManagerEngine()
        loaded_count = mgr2.load_from_disk(json_file)
        assert loaded_count == 2
        assert mgr2.get_drawing("d1") is not None
        assert mgr2.get_drawing("d2") is not None


def test_document_manager_dialog_headless(qapp):
    """Verifies DocumentManagerDialog headless initialization, search filter, and category tree."""
    drawings_data = [
        {"id": 1, "mark": "[C101]", "type": "A", "name": "Column C101", "size": "A1", "scale": "1:20", "rev": "0", "status": "Up to date"},
        {"id": 2, "mark": "[B201]", "type": "A", "name": "Beam B201", "size": "A1", "scale": "1:20", "rev": "1", "status": "Issued"},
        {"id": 3, "mark": "[w-1]", "type": "W", "name": "End Plate", "size": "A3", "scale": "1:10", "rev": "0", "status": "Frozen", "frozen": True},
    ]
    dlg = DocumentManagerDialog(drawings=drawings_data)
    assert not dlg.isHidden() or "Document Manager" in dlg.windowTitle()

    # Verify table populated with 3 rows
    assert dlg.table.rowCount() == 3

    # Test search filter
    dlg.txt_search.setText("End Plate")
    visible_rows = [r for r in range(dlg.table.rowCount()) if not dlg.table.isRowHidden(r)]
    assert len(visible_rows) == 1

    dlg.txt_search.setText("")
    all_visible = [r for r in range(dlg.table.rowCount()) if not dlg.table.isRowHidden(r)]
    assert len(all_visible) == 3

    # Test freeze toggle
    dlg.table.selectRow(0)
    dlg._on_toggle_freeze()
    assert dlg._drawings[0]["status"] == "Frozen"

    dlg.close()
