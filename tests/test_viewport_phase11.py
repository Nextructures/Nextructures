"""
tests/test_viewport_phase11.py

Comprehensive Verification Suite for Phase 11 Tekla Structures 2022 Transformation Parity:
1. Copy Special > Rotate (radial multi-copy around 3D origin with dZ pitch).
2. Move Special > Rotate (in-place radial rotation around 3D origin).
3. Copy Special > Mirror (reflection across 2-point work plane line / vertical plane).
4. Move Special > Mirror (in-place reflection across 2-point line).
5. CopyRotateDialog (inputs, validation, pick origin signal, values extraction).
6. CopyMirrorDialog (2-point line inputs, pick line signal, values extraction).
7. Viewport3D context menu submenus (Copy Special and Move Special nested QMenu parity).
"""

import math
import pytest
from PySide6.QtWidgets import QApplication, QMenu
from PySide6.QtCore import Qt, QPointF

from gui.viewport_3d import Viewport3D
from gui.dialogs.copy_rotate_dialog import CopyRotateDialog
from gui.dialogs.copy_mirror_dialog import CopyMirrorDialog


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_copy_rotate(qapp):
    """Verifies copy_rotate creates radial copies around origin with exact trigonometry and dZ pitch."""
    vp = Viewport3D()
    vp.resize(800, 600)
    vp.scene_objects = [
        {
            "id": 1, "name": "Column C1", "type": "COLUMN",
            "cx": 1000.0, "cy": 0.0, "cz": 2000.0,
            "start_point": (1000.0, 0.0, 0.0),
            "end_point": (1000.0, 0.0, 4000.0),
            "rotation": 0.0,
            "visible": True
        }
    ]
    vp.selected_object_id = 1
    vp.selected_object_ids = [1]

    # Rotate 3 copies by 90 degrees around origin (0, 0, 0) with 500mm dZ pitch
    new_ids = vp.copy_rotate(origin=(0.0, 0.0, 0.0), angle_deg=90.0, copies=3, dz=500.0)

    assert len(new_ids) == 3
    assert len(vp.scene_objects) == 4

    c1 = next(o for o in vp.scene_objects if o["id"] == new_ids[0])
    c2 = next(o for o in vp.scene_objects if o["id"] == new_ids[1])
    c3 = next(o for o in vp.scene_objects if o["id"] == new_ids[2])

    # 90 deg: (1000, 0) -> (0, 1000)
    assert abs(c1["cx"] - 0.0) < 1e-3
    assert abs(c1["cy"] - 1000.0) < 1e-3
    assert abs(c1["cz"] - 2500.0) < 1e-3
    assert abs(c1["start_point"][0] - 0.0) < 1e-3
    assert abs(c1["start_point"][1] - 1000.0) < 1e-3
    assert abs(c1["start_point"][2] - 500.0) < 1e-3

    # 180 deg: (1000, 0) -> (-1000, 0)
    assert abs(c2["cx"] - (-1000.0)) < 1e-3
    assert abs(c2["cy"] - 0.0) < 1e-3
    assert abs(c2["cz"] - 3000.0) < 1e-3

    # 270 deg: (1000, 0) -> (0, -1000)
    assert abs(c3["cx"] - 0.0) < 1e-3
    assert abs(c3["cy"] - (-1000.0)) < 1e-3
    assert abs(c3["cz"] - 3500.0) < 1e-3


def test_move_rotate(qapp):
    """Verifies move_rotate rotates element in place around origin."""
    vp = Viewport3D()
    vp.scene_objects = [
        {
            "id": 1, "name": "Beam B1", "type": "BEAM",
            "cx": 2000.0, "cy": 0.0, "cz": 3000.0,
            "start_point": (1000.0, 0.0, 3000.0),
            "end_point": (3000.0, 0.0, 3000.0),
            "rotation": 0.0
        }
    ]
    vp.selected_object_id = 1
    vp.selected_object_ids = [1]

    # Rotate in place 90 degrees around origin (0, 0, 0)
    vp.move_rotate(origin=(0.0, 0.0, 0.0), angle_deg=90.0, dz=100.0)

    obj = vp.scene_objects[0]
    # (2000, 0) -> (0, 2000)
    assert abs(obj["cx"] - 0.0) < 1e-3
    assert abs(obj["cy"] - 2000.0) < 1e-3
    assert abs(obj["cz"] - 3100.0) < 1e-3

    # Start: (1000, 0, 3000) -> (0, 1000, 3100)
    assert abs(obj["start_point"][0] - 0.0) < 1e-3
    assert abs(obj["start_point"][1] - 1000.0) < 1e-3
    assert abs(obj["start_point"][2] - 3100.0) < 1e-3

    # End: (3000, 0, 3000) -> (0, 3000, 3100)
    assert abs(obj["end_point"][0] - 0.0) < 1e-3
    assert abs(obj["end_point"][1] - 3000.0) < 1e-3
    assert abs(obj["end_point"][2] - 3100.0) < 1e-3


def test_copy_mirror(qapp):
    """Verifies copy_mirror reflects element across 2-point line on work plane."""
    vp = Viewport3D()
    vp.scene_objects = [
        {
            "id": 1, "name": "Beam B1", "type": "BEAM",
            "cx": 1500.0, "cy": 2000.0, "cz": 0.0,
            "start_point": (1500.0, 0.0, 0.0),
            "end_point": (1500.0, 4000.0, 0.0),
            "rotation": 0.0,
            "visible": True
        }
    ]
    vp.selected_object_id = 1
    vp.selected_object_ids = [1]

    # Mirror across Y-axis: line from (0, 0, 0) to (0, 1000, 0)
    new_ids = vp.copy_mirror(p1=(0.0, 0.0, 0.0), p2=(0.0, 1000.0, 0.0), copies=1)

    assert len(new_ids) == 1
    assert len(vp.scene_objects) == 2

    mirrored = next(o for o in vp.scene_objects if o["id"] == new_ids[0])
    # X should reflect from +1500 to -1500, Y unchanged
    assert abs(mirrored["cx"] - (-1500.0)) < 1e-3
    assert abs(mirrored["cy"] - 2000.0) < 1e-3
    assert abs(mirrored["start_point"][0] - (-1500.0)) < 1e-3
    assert abs(mirrored["start_point"][1] - 0.0) < 1e-3
    assert abs(mirrored["end_point"][0] - (-1500.0)) < 1e-3
    assert abs(mirrored["end_point"][1] - 4000.0) < 1e-3


def test_move_mirror(qapp):
    """Verifies move_mirror reflects element in place across 2-point line."""
    vp = Viewport3D()
    vp.scene_objects = [
        {
            "id": 1, "name": "Col C1", "type": "COLUMN",
            "cx": 3000.0, "cy": 1000.0, "cz": 2000.0,
            "start_point": (3000.0, 1000.0, 0.0),
            "end_point": (3000.0, 1000.0, 4000.0),
            "rotation": 0.0
        }
    ]
    vp.selected_object_id = 1
    vp.selected_object_ids = [1]

    # Mirror across vertical line X = 1000: from (1000, 0, 0) to (1000, 5000, 0)
    # Distance from X=1000 is 2000. Mirrored X should be 1000 - 2000 = -1000.
    vp.move_mirror(p1=(1000.0, 0.0, 0.0), p2=(1000.0, 5000.0, 0.0))

    obj = vp.scene_objects[0]
    assert abs(obj["cx"] - (-1000.0)) < 1e-3
    assert abs(obj["cy"] - 1000.0) < 1e-3
    assert abs(obj["start_point"][0] - (-1000.0)) < 1e-3
    assert abs(obj["end_point"][0] - (-1000.0)) < 1e-3


def test_copy_rotate_dialog(qapp):
    """Verifies CopyRotateDialog inputs, setters, and apply signal."""
    dlg = CopyRotateDialog(mode="COPY")
    dlg.show()

    dlg.set_origin(1200.0, 2400.0, 0.0)
    assert dlg.get_origin() == (1200.0, 2400.0, 0.0)

    dlg.txt_angle.setText("30.0")
    assert dlg.get_angle() == 30.0

    dlg.txt_dz.setText("250.0")
    assert dlg.get_dz() == 250.0

    dlg.spin_copies.setValue(4)
    assert dlg.get_copies() == 4

    received = []
    dlg.apply_requested.connect(lambda org, ang, c, dz, m: received.append((org, ang, c, dz, m)))
    dlg._on_action_clicked()

    assert len(received) == 1
    assert received[0] == ((1200.0, 2400.0, 0.0), 30.0, 4, 250.0, "COPY")


def test_copy_mirror_dialog(qapp):
    """Verifies CopyMirrorDialog inputs, setters, and apply signal."""
    dlg = CopyMirrorDialog(mode="MOVE")
    dlg.show()

    dlg.set_line_points((500.0, 0.0, 0.0), (500.0, 6000.0, 0.0))
    p1, p2 = dlg.get_points()
    assert p1 == (500.0, 0.0, 0.0)
    assert p2 == (500.0, 6000.0, 0.0)

    received = []
    dlg.apply_requested.connect(lambda p1, p2, c, m: received.append((p1, p2, c, m)))
    dlg._on_action_clicked()

    assert len(received) == 1
    assert received[0] == ((500.0, 0.0, 0.0), (500.0, 6000.0, 0.0), 1, "MOVE")


def test_context_menu_submenus(qapp):
    """Verifies _show_tekla_context_menu builds nested Copy Special and Move Special submenus."""
    vp = Viewport3D()
    vp.resize(800, 600)
    vp.scene_objects = [
        {"id": 1, "name": "Col", "type": "COLUMN", "cx": 0.0, "cy": 0.0, "cz": 0.0}
    ]
    vp.selected_object_id = 1
    vp.selected_object_ids = [1]

    # Call _show_tekla_context_menu with exec_menu=False for headless verification
    main_menu = vp._show_tekla_context_menu(QPointF(100, 100), QPointF(100, 100), exec_menu=False)
    assert main_menu is not None

    action_titles = [a.text() for a in main_menu.actions()]
    # Verify submenus exist
    submenus = [a.menu() for a in main_menu.actions() if a.menu() is not None]
    submenu_titles = [m.title() for m in submenus]

    assert "Copy Special" in submenu_titles
    assert "Move Special" in submenu_titles

    copy_sub = next(m for m in submenus if m.title() == "Copy Special")
    copy_sub_titles = [a.text() for a in copy_sub.actions()]
    assert "Linear..." in copy_sub_titles
    assert "Rotate..." in copy_sub_titles
    assert "Mirror..." in copy_sub_titles

    move_sub = next(m for m in submenus if m.title() == "Move Special")
    move_sub_titles = [a.text() for a in move_sub.actions()]
    assert "Linear..." in move_sub_titles
    assert "Rotate..." in move_sub_titles
    assert "Mirror..." in move_sub_titles

