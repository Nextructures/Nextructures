"""
test_sprint24_elevation_slice_viewport.py

Unit tests for Sprint 24:
- ElevationSliceManager (gui/elevation_slice_manager.py)
- 2D Floor Elevation Slicing in Viewport3D (gui/viewport_3d.py)
- Authentic Tekla Display Representation Modes & Hotkeys (Ctrl+1, Ctrl+2, Ctrl+4)
- Dynamic 3D Tekla Grid Lines with Circular Balloons & Level Datum Callouts
"""

import sys
import pytest
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QKeyEvent, QColor

from gui.elevation_slice_manager import ElevationSliceManager, DEFAULT_ELEVATION_LEVELS
from gui.viewport_3d import Viewport3D
from core.grid_system import GridSystem

app = QApplication.instance() or QApplication(sys.argv)


def test_elevation_slice_manager_defaults():
    """Verify default elevation levels, active elevation, and view depth range."""
    mgr = ElevationSliceManager()
    
    # Check default levels
    levels = mgr.get_levels()
    assert 0.0 in levels
    assert 4000.0 in levels
    assert 8000.0 in levels
    assert 12000.0 in levels
    assert 18000.0 in levels
    assert 25000.0 in levels
    assert 32000.0 in levels
    assert levels == sorted(levels)

    # Check default active elevation and view depth range
    assert mgr.get_active_elevation() == 0.0
    z_min, z_max = mgr.get_view_depth_range()
    assert z_min == -500.0
    assert z_max == 1500.0

    # Test custom elevation depth range
    mgr.set_active_elevation(4000.0)
    z_min, z_max = mgr.get_view_depth_range()
    assert z_min == 3500.0
    assert z_max == 5500.0

    # Check formatted labels
    assert mgr.get_active_level_label() == "+4000"
    labels = mgr.get_level_labels()
    assert "+0" in labels
    assert "+4000" in labels
    assert "+32000" in labels


def test_elevation_slice_manager_navigation():
    """Verify level navigation stepping up/down."""
    mgr = ElevationSliceManager(levels=[0.0, 3500.0, 7000.0, 10500.0], active_elevation=0.0)
    assert mgr.get_active_level_index() == 0

    # Step up
    next_elev = mgr.next_level()
    assert next_elev == 3500.0
    assert mgr.get_active_elevation() == 3500.0
    assert mgr.get_active_level_index() == 1

    # Step up again
    assert mgr.next_level() == 7000.0
    assert mgr.next_level() == 10500.0
    assert mgr.next_level() == 10500.0  # Clamped at top

    # Step down
    assert mgr.prev_level() == 7000.0
    assert mgr.prev_level() == 3500.0
    assert mgr.prev_level() == 0.0
    assert mgr.prev_level() == 0.0  # Clamped at bottom


def test_elevation_slice_filtering_logic():
    """Verify scene object depth filtering at different floor elevations."""
    mgr = ElevationSliceManager(active_elevation=4000.0)

    # Scene elements at different heights
    baseplate = {"id": 1, "name": "BP1", "type": "BASEPLATE", "cx": 0, "cy": 0, "cz": 0, "dz": 25}
    col_full = {"id": 2, "name": "C1", "type": "COLUMN", "cx": 0, "cy": 0, "cz": 2000, "dz": 4000}
    beam_lvl1 = {"id": 3, "name": "B_L1", "type": "BEAM", "cx": 1500, "cy": 0, "cz": 4000, "dz": 300}
    beam_lvl2 = {"id": 4, "name": "B_L2", "type": "BEAM", "cx": 1500, "cy": 0, "cz": 8000, "dz": 300}
    roof_beam = {"id": 5, "name": "B_ROOF", "type": "BEAM", "cx": 1500, "cy": 0, "cz": 12000, "dz": 300}

    objects = [baseplate, col_full, beam_lvl1, beam_lvl2, roof_beam]

    # Filter for Level 1 (+4000 mm): Range [3500, 5500]
    filtered_l1 = mgr.filter_objects(objects, target_z=4000.0)
    assert beam_lvl1 in filtered_l1
    assert col_full in filtered_l1  # Column spans Z 0 to 4000, intersects 3500..5500
    assert beam_lvl2 not in filtered_l1  # Z=8000 is excluded
    assert roof_beam not in filtered_l1  # Z=12000 is excluded
    assert baseplate not in filtered_l1  # Z=0 is excluded

    # Filter for Ground Level (+0 mm): Range [-500, 1500]
    filtered_l0 = mgr.filter_objects(objects, target_z=0.0)
    assert baseplate in filtered_l0
    assert col_full in filtered_l0
    assert beam_lvl1 not in filtered_l0
    assert beam_lvl2 not in filtered_l0

    # Filter for Level 2 (+8000 mm): Range [7500, 9500]
    filtered_l2 = mgr.filter_objects(objects, target_z=8000.0)
    assert beam_lvl2 in filtered_l2
    assert beam_lvl1 not in filtered_l2
    assert baseplate not in filtered_l2

    # When disabled, all objects are returned
    mgr.set_enabled(False)
    assert len(mgr.filter_objects(objects)) == len(objects)


def test_elevation_auto_detection():
    """Verify dynamic detection of levels from scene objects and GridSystem."""
    mgr = ElevationSliceManager()

    # Objects with varied elevations
    test_objects = [
        {"cx": 0, "cy": 0, "cz": 0, "dz": 20},
        {"cx": 0, "cy": 0, "cz": 2500, "dz": 5000, "start_point": (0, 0, 0), "end_point": (0, 0, 5000)},
        {"cx": 2000, "cy": 0, "cz": 5000, "dz": 300, "start_point": (0, 0, 5000), "end_point": (4000, 0, 5000)},
        {"cx": 2000, "cy": 0, "cz": 10000, "dz": 300, "start_point": (0, 0, 10000), "end_point": (4000, 0, 10000)},
    ]

    detected = mgr.detect_levels_from_objects(test_objects)
    assert 0.0 in detected
    assert 5000.0 in detected
    assert 10000.0 in detected

    # Detect from GridSystem
    grid = GridSystem()
    grid.add_elevation("+0", 0.0)
    grid.add_elevation("+4500", 4500.0)
    grid.add_elevation("+9000", 9000.0)
    grid_detected = mgr.detect_levels_from_grid(grid)
    assert grid_detected == [0.0, 4500.0, 9000.0]


def test_viewport_3d_elevation_slicing_integration():
    """Verify Viewport3D 2D Plan View elevation slicing integration."""
    vp = Viewport3D()
    vp.resize(800, 600)
    vp.show()

    # Populate multiple floor levels
    vp.scene_objects = [
        {"id": 1, "name": "BASE 1", "type": "BASEPLATE", "cx": 0, "cy": 0, "cz": 0, "dx": 400, "dy": 400, "dz": 25, "class": "4"},
        {"id": 2, "name": "COL 1", "type": "COLUMN", "cx": 0, "cy": 0, "cz": 2000, "dx": 260, "dy": 260, "dz": 4000, "class": "1"},
        {"id": 3, "name": "BEAM L1", "type": "BEAM", "cx": 1500, "cy": 0, "cz": 4000, "dx": 3000, "dy": 200, "dz": 300, "class": "2"},
        {"id": 4, "name": "BEAM L2", "type": "BEAM", "cx": 1500, "cy": 0, "cz": 8000, "dx": 3000, "dy": 200, "dz": 300, "class": "2"},
        {"id": 5, "name": "BEAM ROOF", "type": "BEAM", "cx": 1500, "cy": 0, "cz": 12000, "dx": 3000, "dy": 200, "dz": 300, "class": "2"},
    ]

    assert hasattr(vp, 'slice_mgr')
    assert isinstance(vp.slice_mgr, ElevationSliceManager)

    # 1. 3D Isometric View: camera_rot_x <= 80 deg -> Plan slicing inactive
    vp.set_view_preset("ISO")
    assert vp.camera_rot_x < 80.0
    assert not vp.is_plan_view()

    # 2. 2D Top / Plan View: camera_rot_x > 80 deg -> Plan slicing active
    vp.set_view_preset("TOP")
    assert vp.camera_rot_x > 80.0
    assert vp.is_plan_view()

    # Slicing at Level 1 (+4000 mm)
    vp.set_active_elevation(4000.0)
    assert vp.get_active_elevation() == 4000.0
    filtered = vp.slice_mgr.filter_objects(vp.scene_objects)
    names = [o["name"] for o in filtered]
    assert "BEAM L1" in names
    assert "COL 1" in names
    assert "BEAM L2" not in names
    assert "BEAM ROOF" not in names
    assert "BASE 1" not in names

    # Slicing at Level 2 (+8000 mm)
    vp.set_active_elevation(8000.0)
    filtered = vp.slice_mgr.filter_objects(vp.scene_objects)
    names = [o["name"] for o in filtered]
    assert "BEAM L2" in names
    assert "BEAM L1" not in names
    assert "BASE 1" not in names

    vp.close()


def test_viewport_3d_display_modes_and_hotkeys():
    """Verify display representation modes and Ctrl+1, Ctrl+2, Ctrl+4 hotkeys."""
    vp = Viewport3D()
    vp.show()

    # Test direct mode setting
    vp.set_display_mode("Wireframe")
    assert vp.get_display_mode() == "Wireframe"

    vp.set_display_mode("Shaded")
    assert vp.get_display_mode() == "Shaded"

    vp.set_display_mode("Rendered")
    assert vp.get_display_mode() == "Rendered"
    assert vp.color_by_class is True

    # Test hotkey Ctrl+1 (Wireframe)
    event_ctrl1 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_1, Qt.KeyboardModifier.ControlModifier)
    vp.keyPressEvent(event_ctrl1)
    assert vp.display_mode == "Wireframe"

    # Test hotkey Ctrl+2 (X-Ray Shaded)
    event_ctrl2 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_2, Qt.KeyboardModifier.ControlModifier)
    vp.keyPressEvent(event_ctrl2)
    assert vp.display_mode == "Shaded"

    # Test hotkey Ctrl+4 (Color Rendered)
    event_ctrl4 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_4, Qt.KeyboardModifier.ControlModifier)
    vp.keyPressEvent(event_ctrl4)
    assert vp.display_mode == "Rendered"

    # Test elevation level hotkeys: Ctrl+Up / Ctrl+Down
    vp.slice_mgr.set_levels([0.0, 4000.0, 8000.0, 12000.0])
    vp.set_active_elevation(0.0)

    event_up = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_Up, Qt.KeyboardModifier.ControlModifier)
    vp.keyPressEvent(event_up)
    assert vp.get_active_elevation() == 4000.0

    vp.keyPressEvent(event_up)
    assert vp.get_active_elevation() == 8000.0

    event_down = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_Down, Qt.KeyboardModifier.ControlModifier)
    vp.keyPressEvent(event_down)
    assert vp.get_active_elevation() == 4000.0

    vp.close()
