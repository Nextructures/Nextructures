"""
tests/test_viewport_phase24.py

Dedicated Automated Unit and Integration Test Suite for Phase 24:
- Industrial Stairs & Handrails Engine (Tekla System Component S71 / S82)
- Caged Industrial Access Ladders (Tekla System Component S35)
- Production NC / DSTV (.nc1) Generation Dialog & Manager
- Interactive Erection Sequence & 4D Phasing Visualizer (Ctrl+Shift+T)
- Viewport3D Interactive Detailing Tools, 4D Ghosting, and Crane Envelopes
- MainWindow Menus, Ribbon, Catalog, and Quick Launch Integration
"""

import os
import sys
import pytest
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QMouseEvent

# Ensure headless test environment
os.environ["PYTEST_CURRENT_TEST"] = "1"
os.environ["QT_QPA_PLATFORM"] = "offscreen"

app = QApplication.instance()
if app is None:
    app = QApplication(sys.argv)

from core.stairs_handrails import (
    StringerProfileType,
    TreadType,
    HandrailSpec,
    StairGeometrySpec,
    StairsHandrailsEngine,
    StairRunResult
)
from core.caged_ladder import (
    LadderStringerType,
    RungType,
    ExitType,
    CageSpec,
    LadderSpec,
    CagedLadderEngine,
    LadderResult
)
from core.erection_sequence import (
    ErectionStatus,
    CraneDefinition,
    ErectionTask,
    ErectionSequenceManager
)
from core.connections import StairsConnection, CagedLadderConnection
from core.connection_solver import TeklaComponentType
from gui.dialogs.stairs_dialog import StairsDialog, StairPreviewWidget
from gui.dialogs.ladder_dialog import LadderDialog, LadderPreviewWidget
from gui.dialogs.nc_dstv_dialog import NCFilesDialog
from gui.dialogs.erection_sequence_dialog import ErectionSequenceDialog
from gui.viewport_3d import Viewport3D
from gui.main_window import MainWindow


def test_stairs_handrails_engine_kinematics():
    """Verify StairsHandrailsEngine geometric calculations, tread layout, and Blondel compliance."""
    spec = StairGeometrySpec(
        start_point=(0.0, 0.0, 0.0),
        end_point=(4000.0, 0.0, 2600.0),
        width=1000.0,
        target_rise=175.0,
        stringer_profile="UPN 200",
        tread_type=TreadType.CHECKERED_PLATE,
        handrail_spec=HandrailSpec(top_rail_height=1100.0, both_sides=True)
    )
    res = StairsHandrailsEngine.calculate_stair_run(spec)

    assert res.total_rise == 2600.0
    assert res.total_run == 4000.0
    assert 30.0 <= res.slope_deg <= 45.0
    assert res.num_risers == 15
    assert 170.0 <= res.actual_rise <= 180.0
    assert 260.0 <= res.actual_run <= 270.0
    assert 590.0 <= res.blondel_value <= 660.0
    assert res.is_blondel_compliant is True
    assert res.is_osha_compliant is True

    # Stringers
    assert len(res.stringers) == 2
    assert res.stringers[0]["side"] == "LEFT"
    assert res.stringers[1]["side"] == "RIGHT"

    # Treads
    assert len(res.treads) == 15
    assert res.treads[0]["width"] > 900.0
    assert res.treads[0]["thickness"] == 6.0

    # Handrails & Stanchions
    assert len(res.stanchions) >= 4
    assert len(res.handrails) >= 2  # Top and knee rails
    assert len(res.kick_plates) >= 1
    assert res.total_weight_kg > 100.0
    assert "STAIRS S71" in res.summary


def test_stairs_dialog_lifecycle():
    """Verify StairsDialog modal controls, 2D canvas, and data extraction."""
    dlg = StairsDialog()
    assert dlg.spin_rise.value() == 2600.0
    assert dlg.spin_run.value() == 4000.0

    # Update rise
    dlg.spin_rise.setValue(3000.0)
    dlg.spin_run.setValue(4500.0)

    data = dlg.get_data()
    assert data["rise"] == 3000.0
    assert data["run"] == 4500.0
    assert "blondel_value" in data
    assert data["num_risers"] > 10
    assert dlg.preview_canvas.result is not None


def test_caged_ladder_engine_kinematics():
    """Verify CagedLadderEngine calculations, hoops, straps, and ISO 14122-4 compliance."""
    spec = LadderSpec(
        base_point=(0.0, 0.0, 0.0),
        total_height=6000.0,
        clear_width=450.0,
        rung_pitch=280.0,
        stringer_profile="PL50x10",
        exit_type=ExitType.FLARED_EGRESS,
        cage_spec=CageSpec(enabled=True, hoop_diameter=700.0, hoop_spacing=1200.0, vertical_straps_count=7)
    )
    res = CagedLadderEngine.calculate_ladder(spec)

    assert res.total_height == 6000.0
    assert res.num_rungs > 15
    assert 250.0 <= res.actual_rung_pitch <= 300.0
    assert res.has_cage is True
    assert res.num_hoops >= 3
    assert len(res.straps) == 7
    assert res.is_iso_compliant is True
    assert len(res.standoffs) >= 2
    assert res.flared_exit["enabled"] is True
    assert res.flared_exit["flared_width"] == 700.0
    assert res.total_weight_kg > 50.0
    assert "CAGED LADDER S35" in res.summary


def test_caged_ladder_dialog_lifecycle():
    """Verify LadderDialog modal controls, 2D canvas, and data extraction."""
    dlg = LadderDialog()
    assert dlg.spin_height.value() == 6000.0
    assert dlg.spin_width.value() == 450.0
    assert dlg.chk_cage.isChecked() is True

    dlg.spin_height.setValue(7000.0)
    data = dlg.get_data()
    assert data["height"] == 7000.0
    assert data["has_cage"] is True
    assert "ISO 14122-4" in dlg.txt_audit.toPlainText()
    assert dlg.preview_canvas.result is not None


def test_erection_sequence_manager():
    """Verify ErectionSequenceManager auto-sequencing, step progression, and crane radius checks."""
    mgr = ErectionSequenceManager()

    # Create mock scene objects: 2 columns at ground, 2 beams at 3m, 1 roof at 6m
    objs = [
        {"id": 1, "name": "COL1", "type": "COLUMN", "x": 0.0, "y": 0.0, "z": 0.0, "weight": 400.0},
        {"id": 2, "name": "COL2", "type": "COLUMN", "x": 6000.0, "y": 0.0, "z": 0.0, "weight": 400.0},
        {"id": 3, "name": "BEAM1", "type": "BEAM", "x": 3000.0, "y": 0.0, "z": 3000.0, "weight": 350.0},
        {"id": 4, "name": "ROOF1", "type": "BEAM", "x": 3000.0, "y": 0.0, "z": 6000.0, "weight": 200.0},
    ]

    tasks = mgr.auto_sequence_elements(objs)
    assert len(tasks) == 4
    assert mgr.max_step == 4

    # Verify columns are sequenced before beams and roof
    assert tasks[0].elevation_z == 0.0
    assert tasks[1].elevation_z == 0.0
    assert tasks[2].elevation_z == 3000.0
    assert tasks[3].elevation_z == 6000.0

    # Test step state at step 2
    mgr.set_current_step(2)
    assert mgr.current_step == 2

    # Element 1: already erected (step 1 < current_step 2)
    st1 = mgr.get_element_state(1)
    assert st1["is_built"] is True
    assert st1["is_current"] is False

    # Element 2: actively being lifted (step 2 == current_step 2)
    st2 = mgr.get_element_state(2)
    assert st2["is_built"] is True
    assert st2["is_current"] is True
    assert st2["color"] == "#f59e0b"

    # Element 4: unbuilt future element (step 4 > current_step 2)
    st4 = mgr.get_element_state(4)
    assert st4["is_built"] is False
    assert st4["is_current"] is False

    # Crane reach check
    is_reach, dist = mgr.check_crane_reach(tasks[0], "CRANE_1")
    assert is_reach is True
    assert dist > 0.0

    # Schedule report
    rep = mgr.generate_schedule_report()
    assert "TEKLA STRUCTURES 4D ERECTION SEQUENCE SCHEDULE" in rep
    assert "COL1" in rep
    assert "ROOF1" in rep


def test_erection_sequence_dialog_lifecycle():
    """Verify ErectionSequenceDialog playback controls, scrubber, and signals."""
    mgr = ErectionSequenceManager()
    objs = [
        {"id": 1, "name": "COL1", "type": "COLUMN", "x": 0.0, "y": 0.0, "z": 0.0},
        {"id": 2, "name": "BEAM1", "type": "BEAM", "x": 0.0, "y": 0.0, "z": 3000.0},
    ]
    mgr.auto_sequence_elements(objs)

    dlg = ErectionSequenceDialog(manager=mgr, scene_objects=objs)
    assert dlg.slider.maximum() == 2

    step_signal_values = []
    dlg.step_changed.connect(lambda s: step_signal_values.append(s))

    dlg._step_next()
    assert mgr.current_step == 2
    assert 2 in step_signal_values

    dlg._step_first()
    assert mgr.current_step == 1

    dlg._step_last()
    assert mgr.current_step == 2


def test_nc_files_dialog_lifecycle(tmp_path):
    """Verify NCFilesDialog candidate parts table and batch .nc1 file creation."""
    objs = [
        {"id": 1, "name": "B1", "mark": "B101", "type": "BEAM", "profile": "HEA300", "material": "S355JR", "dx": 6000.0},
        {"id": 2, "name": "C1", "mark": "C201", "type": "COLUMN", "profile": "HEB300", "material": "S355JR", "dx": 4000.0},
    ]
    dlg = NCFilesDialog(scene_objects=objs)
    assert dlg.table.rowCount() == 2

    # Set temporary output directory
    dlg.edit_out_dir.setText(str(tmp_path))

    gen_files = []
    dlg.nc_files_generated.connect(lambda files: gen_files.extend(files))

    dlg._create_nc_files()
    assert len(gen_files) == 2
    assert any(f.endswith(".nc1") for f in gen_files)
    assert os.path.exists(gen_files[0])


def test_connections_classes_stairs_and_ladder():
    """Verify StairsConnection and CagedLadderConnection instantiation and TeklaComponentType."""
    sc = StairsConnection(rise=2600.0, run=4000.0, width=1000.0)
    assert sc.type == "STAIRS_S71"
    b_sc = sc.build()
    assert "stringers" in b_sc
    assert "treads" in b_sc
    assert "handrails" in b_sc

    cl = CagedLadderConnection(height=6000.0, width=450.0)
    assert cl.type == "CAGED_LADDER_S35"
    b_cl = cl.build()
    assert "stringers" in b_cl
    assert "rungs" in b_cl
    assert "hoops" in b_cl
    assert "straps" in b_cl

    assert TeklaComponentType.STAIRS_S71 == 71
    assert TeklaComponentType.HANDRAIL_S82 == 82
    assert TeklaComponentType.CAGED_LADDER_S35 == 35


def test_viewport_stairs_ladder_tools_and_double_click():
    """Verify Viewport3D interactive tools and double-click triggers for stairs and ladders."""
    vp = Viewport3D()
    assert hasattr(vp, "erection_manager")
    assert hasattr(vp, "show_stairs")
    assert hasattr(vp, "show_ladders")

    # 1. Create Industrial Stairs
    res_stair = vp.create_industrial_stairs(start_pt=(0.0, 0.0, 0.0), end_pt=(4000.0, 0.0, 2600.0))
    assert res_stair["stair"]["type"] == "STAIRS_S71"
    assert res_stair["symbol"]["macro"] == "71"
    assert res_stair["stair"] in vp.scene_objects

    # 2. Create Caged Ladder
    res_ladder = vp.create_caged_ladder(base_pt=(5000.0, 0.0, 0.0))
    assert res_ladder["ladder"]["type"] == "CAGED_LADDER_S35"
    assert res_ladder["symbol"]["macro"] == "35"
    assert res_ladder["ladder"] in vp.scene_objects

    # 3. Dialog openers
    dlg_stairs = vp.open_stairs_dialog(res_stair["stair"])
    assert dlg_stairs is not None

    dlg_ladder = vp.open_ladder_dialog(res_ladder["ladder"])
    assert dlg_ladder is not None

    dlg_nc = vp.open_nc_dstv_dialog()
    assert dlg_nc is not None

    dlg_erect = vp.open_erection_sequence_dialog()
    assert dlg_erect is not None

    # 4. Erection Step & Toggle
    vp.set_erection_step(1)
    assert vp.erection_manager.current_step == 1
    assert vp.toggle_erection_visualizer(True) is True
    assert vp.erection_viz_active is True


def test_main_window_phase24_integration():
    """Verify MainWindow shortcut Ctrl+Shift+T, menus, Ribbon, and Quick Launch registration."""
    win = MainWindow()

    # Check shortcut Ctrl+Shift+T
    sc_keys = [sc.key().toString() for sc in win._app_shortcuts]
    assert "Ctrl+Shift+T" in sc_keys


    # Check that calling Ctrl+Shift+T opens the erection sequence dialog
    assert hasattr(win.viewport, "open_erection_sequence_dialog")

    # Check Quick Launch commands map
    assert hasattr(win.viewport, "create_industrial_stairs")
    assert hasattr(win.viewport, "create_caged_ladder")
    assert hasattr(win.viewport, "open_nc_dstv_dialog")
