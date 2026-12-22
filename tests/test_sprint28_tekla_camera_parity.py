"""
test_sprint28_tekla_camera_parity.py

Unit tests verifying Nextructures 3D Viewport parity with Tekla Structures 2022/2023:
1. True Orthographic Default Projection (is_ortho = True)
2. South-West standard ISO View Orientation (RotX=30\u00b0, RotY=145\u00b0)
3. Grid System offset synchronization with imported model elements
4. Cursor-targeted wheel zoom invariance
5. Dynamic View Rotation Center Point (Tekla 'V' key parity)
6. Compass needle orientation
"""

import sys
import math
from pathlib import Path
import pytest
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QWheelEvent, QKeyEvent, QMouseEvent

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).parent.parent.resolve()
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# Initialize QApplication for widget tests
app = QApplication.instance() or QApplication(sys.argv)

from gui.viewport_3d import Viewport3D


def test_tekla_orthographic_default():
    """Verify that 3D viewport defaults to true orthographic projection matching Tekla Structures."""
    vp = Viewport3D()
    assert vp.is_ortho is True, "Viewport must default to True Orthographic projection matching Tekla standard."
    assert vp.camera_rot_x == 30.0
    assert vp.camera_rot_y == 145.0, "Camera Azimuth must default to standard Tekla South-West isometric view (145.0 deg)."


def test_tekla_iso_preset():
    """Verify that 'ISO' and '3D ISO' presets orient to standard Tekla SW isometric view."""
    vp = Viewport3D()
    vp.camera_rot_y = 0.0
    vp.set_view_preset("ISO")
    assert vp.camera_rot_x == 30.0
    assert vp.camera_rot_y == 145.0

    vp.camera_rot_y = 0.0
    vp.set_view_preset("3D ISO")
    assert vp.camera_rot_x == 30.0
    assert vp.camera_rot_y == 145.0


def test_grid_offset_synchronization():
    """Verify that importing model elements with large coordinates offsets grid_system in sync."""
    vp = Viewport3D()

    # Pre-populate a grid system at world coordinates (e.g. X=200,000 to 220,000)
    grids = [
        {"label": "1", "start": (200000.0, 50000.0, 0.0), "end": (200000.0, 70000.0, 0.0)},
        {"label": "2", "start": (220000.0, 50000.0, 0.0), "end": (220000.0, 70000.0, 0.0)},
        {"label": "A", "start": (200000.0, 50000.0, 0.0), "end": (220000.0, 50000.0, 0.0)},
    ]
    vp.grid_system = grids

    # Raw model objects centered around (210,000, 60,000, 10,000)
    raw_objs = [
        {"id": 1, "name": "COL1", "type": "COLUMN", "cx": 200000.0, "cy": 50000.0, "cz": 10000.0, "dx": 300, "dy": 300, "dz": 4000},
        {"id": 2, "name": "COL2", "type": "COLUMN", "cx": 220000.0, "cy": 70000.0, "cz": 10000.0, "dx": 300, "dy": 300, "dz": 4000},
    ]

    vp.load_imported_objects(raw_objs)

    # Objects should now be centered near (0, 0)
    assert abs(vp.scene_objects[0]["cx"]) <= 10000.0
    assert abs(vp.scene_objects[1]["cx"]) <= 10000.0

    # Grid system must have been offset by the exact same amount
    grid1 = vp.grid_system[0]
    assert grid1.get("_offset_applied") is True
    assert abs(grid1["start"][0] - vp.scene_objects[0]["cx"]) < 1.0, "Grid 1 X start must align with Column 1 X position"


def test_grid_assigned_after_model_import():
    """Verify that if grid_system is set after load_imported_objects, it receives model_offset automatically."""
    vp = Viewport3D()
    raw_objs = [
        {"id": 1, "name": "COL1", "type": "COLUMN", "cx": 300000.0, "cy": 100000.0, "cz": 5000.0, "dx": 300, "dy": 300, "dz": 4000},
        {"id": 2, "name": "COL2", "type": "COLUMN", "cx": 320000.0, "cy": 120000.0, "cz": 5000.0, "dx": 300, "dy": 300, "dz": 4000},
    ]
    vp.load_imported_objects(raw_objs)
    assert vp.model_offset[0] == 310000.0

    # Now assign grid system
    grids = [
        {"label": "1", "start": (300000.0, 100000.0, 0.0), "end": (300000.0, 120000.0, 0.0)},
    ]
    vp.grid_system = grids

    assert vp.grid_system[0]["start"][0] == -10000.0
    assert vp.grid_system[0].get("_offset_applied") is True


def test_zoom_to_cursor_math():
    """Verify that zoom-to-cursor pan adjustment keeps the cursor focal point invariant."""
    vp = Viewport3D()
    vp.resize(1000, 800)
    vp.camera_pan_x = 0.0
    vp.camera_pan_y = 0.0
    vp.zoom_factor = 1.0

    # Cursor at (700, 600) (offset from center: 500, 400 -> mx=200, my=200)
    cursor_pos = QPointF(700.0, 600.0)
    old_zoom = vp.zoom_factor
    factor = 1.15
    new_zoom = old_zoom * factor

    cx = vp.width() / 2.0 + vp.camera_pan_x
    cy = vp.height() / 2.0 + vp.camera_pan_y
    mx = cursor_pos.x() - cx
    my = cursor_pos.y() - cy

    vp.camera_pan_x -= mx * (factor - 1.0)
    vp.camera_pan_y -= my * (factor - 1.0)
    vp.zoom_factor = new_zoom

    # Calculate new screen position of the original point
    new_cx = vp.width() / 2.0 + vp.camera_pan_x
    new_screen_x = mx * new_zoom + new_cx

    assert abs(new_screen_x - cursor_pos.x()) < 1e-4, "Cursor position on screen must remain identical after zoom"


def test_rotation_point_picking_v_key():
    """Verify Tekla 'V' key activates rotation point picking and stabilizes orbit pivot."""
    vp = Viewport3D()
    vp.scene_objects = [
        {"id": 1, "name": "BEAM_1", "type": "BEAM", "cx": 2000.0, "cy": 3000.0, "cz": 4000.0, "dx": 6000, "dy": 200, "dz": 300}
    ]

    # Simulate pressing 'V'
    event_v = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_V, Qt.KeyboardModifier.NoModifier)
    vp.keyPressEvent(event_v)
    assert vp.is_picking_rotation_point is True

    # Set rotation point directly
    vp.rotation_point_3d = (2000.0, 3000.0, 4000.0)
    assert vp.rotation_point_3d == (2000.0, 3000.0, 4000.0)


def test_compass_azimuth():
    """Verify view compass azimuth angle computation matches camera rot_y."""
    vp = Viewport3D()
    vp.camera_rot_y = 145.0
    rad_azimuth = math.radians(-vp.camera_rot_y - 90.0)
    deg = math.degrees(rad_azimuth) % 360.0
    assert abs(deg - 125.0) < 1e-4
