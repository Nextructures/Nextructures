"""
test_viewport_phase8.py

Automated test suite for Tekla Structures Viewport & Detailing Parity (Phase 8):
1. Tekla Diagnostic Numbering Results Dialog (NumberingResultsDialog, numberingresults.txt format).
2. Numbering Setup & Settings Dialog (NumberingSettingsDialog, prefixes, start numbers, tolerances).
3. Document Manager Dialog (DocumentManagerDialog, Ctrl+L, category filters, freeze/lock/issue lifecycle).
4. On-Screen 3D Part Mark & Assembly Mark Badges (Shift+M cycle toggle, visual rendering).
5. 3D Cut & Fitting Markers Rendering (Line Cut #ef4444 scissors, Fitting Plane #ea580c).
6. Interactive Fit Part End & Line Cut Workflows (step-by-step picking, adaptive prompts, geometry reversion).
7. Main Window Integration & Shortcut Bindings (Ctrl+L, Ctrl+Shift+N, Shift+M).
"""

import sys
import os
import pytest
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QKeyEvent, QPixmap, QPainter

from gui.viewport_3d import Viewport3D
from gui.dialogs.numbering_results_dialog import NumberingResultsDialog
from gui.dialogs.numbering_settings_dialog import NumberingSettingsDialog
from gui.dialogs.document_manager_dialog import DocumentManagerDialog
from core.assembly_numbering import AssemblyNumberingEngine


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    return app


def test_numbering_results_dialog(qapp):
    """Verifies NumberingResultsDialog generates Tekla diagnostic format output."""
    part_map = {1: "w1", 2: "w2", 3: "p1", 4: "p1"}
    ass_map = {1: "C1", 2: "B1", 3: "C1", 4: "C1"}
    bom_summary = [
        {
            "mark": "C1",
            "quantity": 1,
            "mark_type": "ASSEMBLY",
            "name": "Column Assembly",
            "profile": "W14X82",
            "material": "A992",
            "length": 6000.0,
            "unit_weight": 732.0,
            "total_weight": 732.0,
            "main_part_mark": "w1",
            "components_summary": {"w1": 1, "p1": 2},
        },
        {
            "mark": "B1",
            "quantity": 1,
            "mark_type": "ASSEMBLY",
            "name": "Beam Assembly",
            "profile": "HEA300",
            "material": "S355JR",
            "length": 8000.0,
            "unit_weight": 706.4,
            "total_weight": 706.4,
            "main_part_mark": "w2",
            "components_summary": {"w2": 1},
        },
        {
            "mark": "w1",
            "quantity": 1,
            "mark_type": "PART",
            "name": "Column Shaft",
            "profile": "W14X82",
            "material": "A992",
            "length": 6000.0,
            "unit_weight": 732.0,
            "total_weight": 732.0,
            "main_part_mark": "w1",
            "components_summary": {},
        },
        {
            "mark": "p1",
            "quantity": 2,
            "mark_type": "PART",
            "name": "Base Plate",
            "profile": "PL25*500*500",
            "material": "S355JR",
            "length": 500.0,
            "unit_weight": 49.1,
            "total_weight": 98.2,
            "main_part_mark": "p1",
            "components_summary": {},
        }
    ]

    dlg = NumberingResultsDialog(part_map, ass_map, bom_summary)
    report_text = dlg.txt_report.toPlainText()

    assert "NUMBERING RESULTS (Tekla Structures 2022 Parity Engine)" in report_text
    assert "Part marks allocated:" in report_text
    assert "Assembly marks:" in report_text
    assert "w1" in report_text
    assert "p1" in report_text
    assert "Total Fabrication Net Weight" in report_text
    assert "C1" in report_text
    assert "B1" in report_text
    dlg.close()


def test_numbering_settings_dialog(qapp):
    """Verifies NumberingSettingsDialog allows configuring prefixes, starts, and tolerances."""
    initial_settings = {
        "part_prefixes": {"BEAM": "bm", "COLUMN": "col"},
        "length_tolerance": 2.5,
    }
    dlg = NumberingSettingsDialog(current_settings=initial_settings)
    assert dlg.spin_tol.value() == 2.5
    assert dlg._part_prefix_inputs["BEAM"].text() == "bm"
    assert dlg._part_prefix_inputs["COLUMN"].text() == "col"

    # Modify settings
    dlg.spin_tol.setValue(1.5)
    dlg._part_prefix_inputs["PLATE"].setText("pl_custom")
    dlg._assembly_prefix_inputs["COLUMN"].setText("COL_ASS")
    dlg.chk_reuse.setChecked(False)

    dlg._apply_and_accept()
    new_settings = dlg.get_settings()
    assert new_settings["length_tolerance"] == 1.5
    assert new_settings["part_prefixes"]["PLATE"] == "pl_custom"
    assert new_settings["assembly_prefixes"]["COLUMN"] == "COL_ASS"
    assert new_settings["reuse_numbers"] is False

    # Test apply to engine
    engine = AssemblyNumberingEngine()
    dlg.apply_to_engine(engine)
    assert engine.length_tolerance == 1.5
    assert engine.part_prefixes["PLATE"] == "pl_custom"
    assert engine.assembly_prefixes["COLUMN"] == "COL_ASS"
    dlg.close()


def test_document_manager_dialog(qapp, monkeypatch):
    """Verifies DocumentManagerDialog category filtering and drawing lifecycle actions."""
    from PySide6.QtWidgets import QMessageBox
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **kw: None)
    monkeypatch.setattr(QMessageBox, "information", lambda *a, **kw: None)
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **kw: QMessageBox.StandardButton.Yes)

    mock_scene = [
        {"id": 101, "type": "COLUMN", "name": "Main Column", "profile": "W14X82", "cx": 0, "cy": 0, "cz": 3000, "dx": 300, "dy": 300, "dz": 6000},
        {"id": 102, "type": "BEAM", "name": "Main Girder", "profile": "HEA300", "cx": 3000, "cy": 0, "cz": 6000, "dx": 6000, "dy": 300, "dz": 300},
    ]
    dlg = DocumentManagerDialog(scene_objects=mock_scene)
    assert dlg.table.rowCount() >= 3  # GAs + Assembly + Single-part

    # 1. Category filtering
    dlg._selected_category = "GA"
    dlg._filter_table()
    assert dlg.table.rowCount() >= 2

    dlg._selected_category = "Assembly"
    dlg._filter_table()
    for row in range(dlg.table.rowCount()):
        assert "Assembly" in dlg.table.item(row, 1).text()

    # 2. Search query filtering
    dlg._selected_category = "All drawings"
    dlg.txt_search.setText("GA-01")
    dlg._filter_table()
    assert dlg.table.rowCount() == 1
    assert "GA-01" in dlg.table.item(0, 0).text()
    dlg.txt_search.clear()

    # 3. Freeze toggle
    dlg.table.setCurrentCell(0, 0)
    dwg = dlg._get_selected_drawing()
    assert dwg is not None
    orig_frozen = dwg.get("frozen", False)
    dlg._on_toggle_freeze()
    assert dwg.get("frozen") != orig_frozen
    assert dwg.get("status") == "Frozen"

    # 4. Lock toggle
    dlg._on_toggle_lock()
    assert dwg.get("locked") is True
    assert dwg.get("status") == "Locked"

    # 5. Issue Revision
    rev_before = int(dwg.get("rev", "0"))
    dlg._on_issue_revision()
    assert int(dwg.get("rev")) == rev_before + 1
    assert dwg.get("status") == "Issued"

    # 6. Delete drawing
    count_before = len(dlg._drawings)
    dlg._on_delete_drawing()
    assert len(dlg._drawings) == count_before - 1
    dlg.close()


def test_viewport_marks_display_toggle(qapp):
    """Verifies Shift+M mark display cycling in Viewport3D."""
    vp = Viewport3D()
    assert vp.mark_display_mode == 0
    assert vp.show_part_marks is False
    assert vp.show_assembly_marks is False

    # Cycle 1: Part Marks
    vp.cycle_marks_display()
    assert vp.mark_display_mode == 1
    assert vp.show_part_marks is True
    assert vp.show_assembly_marks is False

    # Cycle 2: Assembly Marks
    vp.cycle_marks_display()
    assert vp.mark_display_mode == 2
    assert vp.show_part_marks is False
    assert vp.show_assembly_marks is True

    # Cycle 3: Both
    vp.cycle_marks_display()
    assert vp.mark_display_mode == 3
    assert vp.show_part_marks is True
    assert vp.show_assembly_marks is True

    # Cycle 4: Off
    vp.cycle_marks_display()
    assert vp.mark_display_mode == 0
    assert vp.show_part_marks is False
    assert vp.show_assembly_marks is False

    # Test Shift+M keyboard event
    ev = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_M, Qt.KeyboardModifier.ShiftModifier)
    vp.keyPressEvent(ev)
    assert vp.mark_display_mode == 1
    assert vp.show_part_marks is True


def test_viewport_render_marks_and_cuts(qapp):
    """Verifies that on-screen marks and cut planes render without exception."""
    vp = Viewport3D()
    vp.resize(800, 600)
    vp.scene_objects = [
        {
            "id": 1,
            "type": "BEAM",
            "name": "Girder 1",
            "profile": "HEA300",
            "cx": 0, "cy": 0, "cz": 0,
            "dx": 4000, "dy": 300, "dz": 300,
            "start_point": (-2000, 0, 0),
            "end_point": (2000, 0, 0),
            "part_mark": "w1",
            "assembly_mark": "B1",
            "cuts": [
                {
                    "type": "LINE_CUT",
                    "line_points": ((-1000, -200, 0), (-1000, 200, 0)),
                    "plane_point": (-1000, 0, 0),
                },
                {
                    "type": "FITTING_PLANE",
                    "plane_point": (1900, 0, 0),
                    "plane_normal": (1.0, 0.0, 0.0),
                }
            ]
        }
    ]

    vp.show_part_marks = True
    vp.show_assembly_marks = True

    pix = QPixmap(800, 600)
    painter = QPainter(pix)
    vp._draw_object_cuts(painter)
    vp._draw_part_and_assembly_marks(painter)
    painter.end()
    assert not pix.isNull()


def test_fitting_and_line_cut_workflows(qapp):
    """Verifies fitting plane and line cut tools: interactive picking, geometry cut, and undo."""
    vp = Viewport3D()
    vp.resize(800, 600)
    beam = {
        "id": 55,
        "type": "BEAM",
        "name": "Test Beam",
        "profile": "HEA300",
        "cx": 0, "cy": 0, "cz": 0,
        "dx": 4000.0, "dy": 300.0, "dz": 300.0,
        "start_point": (-2000.0, 0.0, 0.0),
        "end_point": (2000.0, 0.0, 0.0),
    }
    vp.scene_objects = [beam]
    vp.select_object_by_id(55)

    # 1. Test FIT_PART_END
    vp.set_tool("FIT_PART_END")
    assert vp.active_tool == "FIT_PART_END"

    # Pick point 1
    p1 = QPointF(400, 300)
    vp._handle_fit_part_end_click(p1)
    assert len(vp.fitting_pick_points) == 1

    # Pick point 2
    p2 = QPointF(400, 320)
    vp._handle_fit_part_end_click(p2)
    assert len(vp.fitting_pick_points) == 0
    assert vp.active_tool == "SELECT"
    assert "cuts" in beam
    assert len(beam["cuts"]) == 1
    assert beam["cuts"][0]["type"] == "FITTING_PLANE"

    # Revert cut
    res = vp.remove_last_cut(beam)
    assert res is True
    assert len(beam["cuts"]) == 0
    assert beam["dx"] == 4000.0

    # 2. Test LINE_CUT
    vp.select_object_by_id(55)
    vp.set_tool("LINE_CUT")
    assert vp.active_tool == "LINE_CUT"

    # Pick point 1
    vp._handle_line_cut_click(QPointF(400, 300))
    assert len(vp.line_cut_pick_points) == 1

    # Pick point 2
    vp._handle_line_cut_click(QPointF(400, 320))
    assert len(vp.line_cut_pick_points) == 2

    # Pick point 3 (side)
    vp._handle_line_cut_click(QPointF(450, 310))
    assert len(vp.line_cut_pick_points) == 0
    assert vp.active_tool == "SELECT"
    assert len(beam["cuts"]) == 1
    assert beam["cuts"][0]["type"] == "LINE_CUT"

    # Revert cut
    res = vp.remove_last_cut(beam)
    assert res is True
    assert len(beam["cuts"]) == 0


def test_main_window_phase8_wiring(qapp):
    """Verifies MainWindow shortcuts and action methods for Phase 8."""
    from gui.main_window import MainWindow
    win = MainWindow()

    # Verify methods exist
    assert hasattr(win, "_run_numbering")
    assert hasattr(win, "_open_numbering_settings")
    assert hasattr(win, "_open_document_manager")
    assert hasattr(win.viewport, "cycle_marks_display")

    # Run numbering without modal dialog
    win._run_numbering(show_dialog=False)
    # Check that parts now have marks
    for obj in win.viewport.scene_objects:
        assert "part_mark" in obj
        assert "assembly_mark" in obj

    win.close()
