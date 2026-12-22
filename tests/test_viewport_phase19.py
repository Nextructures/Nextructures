"""
tests/test_viewport_phase19.py

Test Suite for Phase 19 Tekla Structures Detailing & Diagnostics Parity:
1. ReferenceModelsDialog & ReferenceModelManager (IFC/DWG overlays, opacity, color tint, clash toggling)
2. BoltClearanceChecker (AISC 360 Chapter J & Eurocode 3 edge distance & spacing compliance)
3. InquireDialog unified diagnostics (Shift+I Part, Shift+A Assembly, Shift+C Cast Unit, Shift+W Weld)
4. Viewport3D Pour Breaks (CREATE_POUR_BREAK tool, 3D construction joints) & Bolt Clearances audit
5. MainWindow ribbon, menu, shortcuts (Shift+C, Shift+W, Ctrl+Shift+R), and Quick Launch wiring
"""

import pytest
import os
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QPointF, Qt

from core.reference_model import ReferenceModelManager, ReferenceModel
from core.bolt_clearance_checker import BoltClearanceChecker
from gui.dialogs.reference_models_dialog import ReferenceModelsDialog
from gui.dialogs.inquire_dialog import InquireDialog
from gui.viewport_3d import Viewport3D
from gui.main_window import MainWindow


@pytest.fixture
def qapp():
    app = QApplication.instance()
    if not app:
        app = QApplication([])
    return app


def test_reference_model_manager_and_dialog(qapp):
    """Verify ReferenceModelManager tracking, opacity, color tint, and ReferenceModelsDialog UI."""
    mgr = ReferenceModelManager()
    m1 = ReferenceModel(
        id=1,
        name="ARCH_REV_01.ifc",
        filepath="C:/Models/ARCH_REV_01.ifc",
        visible=True,
        opacity=0.6,
        color_tint="#06b6d4",
        include_in_clash=True,
        objects=[
            {"id": 101, "name": "ARCH_WALL", "cx": 0, "cy": 0, "cz": 1500, "dx": 200, "dy": 6000, "dz": 3000}
        ]
    )
    mgr.add_reference_model(m1)
    assert len(mgr.reference_models) == 1

    # Active objects extraction
    active_objs = mgr.get_active_reference_objects()
    assert len(active_objs) == 1
    assert active_objs[0]["is_reference"] is True
    assert active_objs[0]["opacity"] == 0.6
    assert active_objs[0]["color_tint"] == "#06b6d4"

    # Dialog interaction
    dlg = ReferenceModelsDialog(mgr)
    assert dlg.tbl_models.rowCount() == 1
    assert dlg.tbl_models.item(0, 1).text() == "ARCH_REV_01.ifc"

    # Reload model
    reloaded = mgr.reload_reference_model(1)
    assert reloaded is not None
    assert reloaded.name == "ARCH_REV_01.ifc"

    # Remove model
    mgr.remove_reference_model(1)
    assert len(mgr.reference_models) == 0


def test_bolt_clearance_checker_rules():
    """Verify BoltClearanceChecker AISC 360 & Eurocode 3 edge distance and spacing math."""
    # M20 Bolt
    # AISC: Min edge = 28mm (Table J3.4), Min spacing = 2.67 * 20 = 53.4mm
    assert BoltClearanceChecker.get_min_edge_distance(20.0, "AISC_360") == 28.0
    assert abs(BoltClearanceChecker.get_min_bolt_spacing(20.0, "AISC_360") - 53.4) < 0.1

    # Eurocode 3: d0 = 20 + 2 = 22mm; e1 >= 1.2 * 22 = 26.4mm; p1 >= 2.2 * 22 = 48.4mm
    assert abs(BoltClearanceChecker.get_min_edge_distance(20.0, "EUROCODE_3") - 26.4) < 0.1
    assert abs(BoltClearanceChecker.get_min_bolt_spacing(20.0, "EUROCODE_3") - 48.4) < 0.1

    # Test compliant bolt group
    good_bg = {
        "id": "BG_OK",
        "type": "BOLT_GROUP",
        "bolt_size": 20.0,
        "pitch": 75.0,
        "gauge": 75.0,
        "edge_distance_x": 35.0,
        "edge_distance_y": 35.0,
    }
    res_good = BoltClearanceChecker.check_bolt_group(good_bg, "AISC_360")
    assert res_good["passed"] is True
    assert len(res_good["violations"]) == 0

    # Test violating bolt group (insufficient edge distance and spacing)
    bad_bg = {
        "id": "BG_FAIL",
        "type": "BOLT_GROUP",
        "bolt_size": 20.0,
        "pitch": 40.0,          # 40 < 53.4mm
        "gauge": 40.0,
        "edge_distance_x": 20.0, # 20 < 28mm
        "edge_distance_y": 20.0,
    }
    res_bad = BoltClearanceChecker.check_bolt_group(bad_bg, "AISC_360")
    assert res_bad["passed"] is False
    assert len(res_bad["violations"]) >= 2

    # Model-level audit
    model_audit = BoltClearanceChecker.check_model_bolts([good_bg, bad_bg], "AISC_360")
    assert model_audit["total_groups"] == 2
    assert model_audit["passed_count"] == 1
    assert model_audit["failed_count"] == 1
    assert model_audit["compliance_pct"] == 50.0


def test_inquire_diagnostics_dialog(qapp):
    """Verify InquireDialog reports across all 4 modes (Part, Assembly, Cast Unit, Weld)."""
    part_elem = {
        "id": 10,
        "name": "STEEL_GIRDER_G1",
        "type": "BEAM",
        "profile": "W24X68",
        "material": "A992",
        "class": "2",
        "phase": 1,
        "length": 6000.0,
        "dx": 6000.0, "dy": 250.0, "dz": 600.0,
        "assembly_mark": "B/10",
        "part_mark": "m/10"
    }

    dlg = InquireDialog(part_elem, initial_tab="part")
    assert dlg.tabs.count() == 4
    assert dlg.tabs.currentIndex() == 0

    # Report text generated
    part_text = dlg.txt_part.toPlainText()
    assert "INQUIRE PART REPORT" in part_text
    assert "STEEL_GIRDER_G1" in part_text
    assert "W24X68" in part_text
    assert "A992" in part_text

    # Switch tab to Cast Unit
    dlg.switch_tab("cast_unit")
    assert dlg.tabs.currentIndex() == 2
    cu_text = dlg.txt_cast.toPlainText()
    assert "INQUIRE CAST UNIT REPORT" in cu_text

    # Switch tab to Weld
    dlg.switch_tab("weld")
    assert dlg.tabs.currentIndex() == 3
    weld_text = dlg.txt_weld.toPlainText()
    assert "INQUIRE WELD REPORT" in weld_text


def test_viewport_pour_breaks_and_bolt_clearances(qapp):
    """Verify Viewport3D pour break creation lifecycle and bolt clearances check."""
    vp = Viewport3D()
    assert len(vp.pour_breaks) == 0

    # Activate pour break tool
    vp.set_tool("CREATE_POUR_BREAK")
    assert vp.active_tool == "CREATE_POUR_BREAK"

    # Click first point
    vp._handle_pour_break_click((0.0, 0.0, 0.0))
    assert len(vp._pour_break_points) == 1

    # Click second point
    vp._handle_pour_break_click((4000.0, 0.0, 0.0))
    assert len(vp._pour_break_points) == 0
    assert len(vp.pour_breaks) == 1
    assert vp.pour_breaks[0]["id"] == "PB_1"
    assert vp.active_tool == "SELECT"

    # Bolt clearances audit on viewport objects
    vp.scene_objects = [
        {
            "id": 50,
            "type": "BOLT_GROUP",
            "bolt_size": 24.0,
            "pitch": 80.0,
            "gauge": 80.0,
            "edge_distance_x": 40.0,
            "edge_distance_y": 40.0,
        }
    ]
    res = vp.check_bolt_clearances("AISC_360")
    assert res["total_groups"] == 1
    assert res["passed_count"] == 1
    assert res["compliance_pct"] == 100.0

    # Inquire cast unit and weld methods
    vp.inquire_selected_cast_unit()
    assert hasattr(vp, "_last_inquire_dlg")
    assert vp._last_inquire_dlg.tabs.currentIndex() == 2

    vp.inquire_selected_weld()
    assert vp._last_inquire_dlg.tabs.currentIndex() == 3


def test_main_window_phase19_wiring(qapp):
    """Verify MainWindow shortcuts, menus, and Quick Launch wiring for Phase 19."""
    win = MainWindow()

    # Check methods exist
    assert hasattr(win, "_open_reference_models_dialog")
    assert hasattr(win.viewport, "check_bolt_clearances")
    assert hasattr(win.viewport, "inquire_selected_cast_unit")
    assert hasattr(win.viewport, "inquire_selected_weld")

    # Check shortcuts
    sc_keys = [sc.key().toString() for sc in win._app_shortcuts]
    assert "Shift+C" in sc_keys
    assert "Shift+W" in sc_keys
    assert "Ctrl+Shift+R" in sc_keys

    # Check context menu
    from PySide6.QtGui import QAction
    menu = win.viewport.show_context_menu(QPointF(50, 50), exec_menu=False)
    actions = [a.text() for a in menu.findChildren(QAction)]
    assert any("Inquire Cast Unit" in a for a in actions)
    assert any("Inquire Weld" in a for a in actions)
    assert any("Create Pour Break" in a for a in actions)
    assert any("Check Bolt Clearances" in a for a in actions)
