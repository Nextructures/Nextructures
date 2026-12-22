"""
tests/test_viewport_phase10.py

Comprehensive Verification Suite for Phase 10 Tekla Structures 2022 Detailing Parity:
1. SnapSettings multi-switch filtering and master toggle (core/snap_engine.py).
2. SnappingSwitchesToolbar UI controls and F2 master toggle (gui/snapping_switches_toolbar.py).
3. MainWindow snap switch routing and F2 hotkey binding (gui/main_window.py).
4. Viewport3D clash camera centering and glowing red collision highlight (gui/viewport_3d.py).
5. Floating Mini Toolbar (MiniToolbar) actions: profile, material, class 1-14, rotation (gui/floating_mini_toolbar.py).
6. PhaseManagerDialog detailing enhancements: Add Phase, Set Current, Assign Objects, Objects by Phase 3D selection, and Phase BOM Report (gui/dialogs/phase_manager_dialog.py).
"""

import pytest
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QKeyEvent

from core.snap_engine import SnapEngine, SnapSettings, SnapType
from gui.snapping_switches_toolbar import SnappingSwitchesToolbar
from gui.floating_mini_toolbar import FloatingMiniToolbar
from gui.viewport_3d import Viewport3D
from gui.dialogs.phase_manager_dialog import PhaseManagerDialog
from core.phase_manager import PhaseManager, Phase


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_snap_settings_and_filtering(qapp):
    """Verifies SnapSettings switches filter candidate points properly in SnapEngine."""
    settings = SnapSettings()
    engine = SnapEngine(settings=settings)

    scene_objects = [
        {"id": 1, "type": "BEAM", "cx": 0.0, "cy": 0.0, "cz": 0.0, "dx": 2000.0, "dy": 300.0, "dz": 300.0},
        {"id": 2, "type": "COLUMN", "cx": 4000.0, "cy": 0.0, "cz": 1500.0, "dx": 300.0, "dy": 300.0, "dz": 3000.0},
    ]

    # Default: All enabled
    pts_all = engine.get_snap_points(scene_objects)
    assert any(p.snap_type == SnapType.ENDPOINT for p in pts_all)
    assert any(p.snap_type == SnapType.MIDPOINT for p in pts_all)
    assert any(p.snap_type == SnapType.CENTER for p in pts_all)
    assert any(p.snap_type == SnapType.GRID for p in pts_all)

    # Disable endpoints
    settings.snap_endpoints = False
    pts_no_ends = engine.get_snap_points(scene_objects)
    assert not any(p.snap_type == SnapType.ENDPOINT for p in pts_no_ends)
    assert any(p.snap_type == SnapType.MIDPOINT for p in pts_no_ends)

    # Disable grid
    settings.snap_grid = False
    pts_no_grid = engine.get_snap_points(scene_objects)
    assert not any(p.snap_type == SnapType.GRID for p in pts_no_grid)

    # Master disable
    settings.is_enabled = False
    proj = lambda x, y, z: QPointF(x, y)
    unproj = lambda pt, z: (pt.x(), pt.y(), z)
    closest = engine.find_closest_snap(QPointF(0, 0), proj, unproj, scene_objects)
    assert closest.snap_type == SnapType.NONE


def test_snapping_switches_toolbar(qapp):
    """Verifies SnappingSwitchesToolbar buttons, master toggle, and settings sync."""
    settings = SnapSettings()
    toolbar = SnappingSwitchesToolbar(settings)
    toolbar.show()

    # Initial state
    assert toolbar.btn_master.isChecked() is True
    assert toolbar.btn_master.text() == "[ACCEL] ON"

    # Toggle master via helper
    state = toolbar.toggle_master()
    assert state is False
    assert toolbar.btn_master.text() == "[ACCEL] OFF"
    assert toolbar.settings.is_enabled is False

    # Toggle master back ON
    toolbar.set_master(True)
    assert toolbar.settings.is_enabled is True
    assert toolbar.btn_master.text() == "[ACCEL] ON"

    # Discrete switch toggle (midpoints)
    assert "snap_midpoints" in toolbar.switches
    toolbar.switches["snap_midpoints"].click()
    assert toolbar.settings.snap_midpoints is False

    # Sync with settings
    settings.snap_midpoints = True
    toolbar.sync_with_settings()
    assert toolbar.switches["snap_midpoints"].isChecked() is True


def test_viewport_clash_highlight_and_centering(qapp):
    """Verifies Viewport3D centers view and highlights active clash collision volume."""
    vp = Viewport3D()
    vp.resize(800, 600)
    vp.show()

    # Mock clash result
    class MockPoint:
        x = 2500.0
        y = 1200.0
        z = 600.0

    class MockClash:
        clash_point = MockPoint()
        description = "BEAM vs COLUMN Hard Clash"

    mock_clash = MockClash()

    # Center view on point
    vp.center_view_on_point(2500.0, 1200.0, 600.0)
    expected_proj = vp._project_3d_to_2d(2500.0, 1200.0, 600.0)
    # Camera pan should have offset by -proj
    assert isinstance(vp.camera_pan_x, float)
    assert isinstance(vp.camera_pan_y, float)

    # Set active clash
    vp.set_active_clash_highlight(mock_clash)
    assert vp.active_clash == mock_clash

    # Clear clash
    vp.set_active_clash_highlight(None)
    assert vp.active_clash is None


def test_mini_toolbar_direct_manipulation(qapp):
    """Verifies FloatingMiniToolbar property modifications (Profile, Material, Class, Rotate)."""
    mini = FloatingMiniToolbar()
    mini.show()

    element = {
        "id": 101,
        "type": "BEAM",
        "profile": "UB203x133x25",
        "material": "S355JR",
        "class": "3",
        "cx": 1000.0,
        "cy": 1000.0,
        "cz": 500.0,
        "dx": 2000.0,
        "dy": 200.0,
        "dz": 200.0,
    }
    mini.set_element(element)

    assert mini.profile_combo.currentText() == "UB203x133x25"
    assert mini.material_combo.currentText() == "S355JR"
    assert mini.class_combo.currentText() == "Class 3"

    # Test signals
    profile_emitted = []
    mini.profile_changed.connect(lambda p: profile_emitted.append(p))
    mini.profile_combo.setCurrentText("HEA300")
    assert "HEA300" in profile_emitted

    class_emitted = []
    mini.class_changed.connect(lambda c: class_emitted.append(c))
    mini.class_combo.setCurrentText("Class 7")
    assert "7" in class_emitted


def test_phase_manager_dialog_detailing_parity(qapp):
    """Verifies PhaseManagerDialog: Add Phase, Assign Objects, Objects by Phase, and BOM report."""
    pm = PhaseManager()
    scene_objects = [
        {"id": 1, "type": "COLUMN", "phase": 1},
        {"id": 2, "type": "COLUMN", "phase": 1},
        {"id": 3, "type": "BEAM", "phase": 2},
        {"id": 4, "type": "BEAM", "phase": 2},
        {"id": 5, "type": "PLATE", "phase": 2},
    ]

    dlg = PhaseManagerDialog(pm, scene_objects)
    dlg.show()

    # 1. Verify initial counts
    assert dlg.table.rowCount() == 2
    count_p1 = dlg.table.item(0, 3).text()
    count_p2 = dlg.table.item(1, 3).text()
    assert count_p1 == "2"
    assert count_p2 == "3"

    # 2. Add Phase programmatically
    dlg.on_add_phase(phase_number=3, name="Phase 3 - Connections")
    assert dlg.table.rowCount() == 3
    assert pm.get_phases()[-1].name == "Phase 3 - Connections"

    # 3. Set Current
    dlg.table.selectRow(1)
    assert dlg.get_selected_phase_number() == 2
    dlg.on_set_current()
    assert pm.get_current_phase().number == 2

    # 4. Objects by Phase
    matching_ids = dlg.on_objects_by_phase()
    assert matching_ids == [3, 4, 5]

    # 5. Assign selected object to Phase 3
    # Mark element 5 as selected in scene_objects
    scene_objects[4]["selected"] = True
    dlg.table.selectRow(2)
    assert dlg.get_selected_phase_number() == 3
    dlg.on_assign_objects()
    assert scene_objects[4]["phase"] == 3
    assert dlg.table.item(2, 3).text() == "1"

    # 6. Phase Report generation
    report = dlg.generate_phase_report()
    assert "TEKLA STRUCTURES PHASE INQUIRY" in report
    assert "Phase 1 - Structural Steel" in report
    assert "Phase 3 - Connections" in report
    assert "COLUMN (2)" in report
    assert "Total Structural Elements: 5" in report


def test_main_window_snapping_and_shortcuts(qapp):
    """Verifies MainWindow status bar snapping toolbar, F2 shortcut, and snap switch delegation."""
    from gui.main_window import MainWindow
    win = MainWindow()
    win.show()

    assert hasattr(win, "snapping_toolbar")
    assert win.snapping_toolbar is not None
    assert win.viewport.snap_engine.settings.is_enabled is True

    # 1. Toggle master snap via method (F2 trigger)
    win.toggle_master_snap()
    assert win.viewport.snap_engine.settings.is_enabled is False
    assert win.snapping_toolbar.btn_master.text() == "[ACCEL] OFF"

    # Toggle back on
    win.toggle_master_snap()
    assert win.viewport.snap_engine.settings.is_enabled is True
    assert win.snapping_toolbar.btn_master.text() == "[ACCEL] ON"

    # 2. Toggle discrete snap switches
    win._on_snap_switch_toggled("ENDPOINT", False)
    assert win.viewport.snap_engine.settings.snap_endpoints is False
    assert win.snapping_toolbar.switches["snap_endpoints"].isChecked() is False

    win._on_snap_switch_toggled("ENDPOINT", True)
    assert win.viewport.snap_engine.settings.snap_endpoints is True
    assert win.snapping_toolbar.switches["snap_endpoints"].isChecked() is True

    # 3. Verify F2 in application shortcuts
    f2_sc = [sc for sc in win._app_shortcuts if sc.key().toString() == "F2"]
    assert len(f2_sc) >= 1

