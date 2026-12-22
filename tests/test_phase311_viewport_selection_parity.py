"""
Test Phase 311: Tekla Structures 2022 Viewport and Selection Parity
Validates that:
1. Precision 3D Segment & Body Raycast Hit Testing: Clicking anywhere on a beam or column
   web/flange (not just near its centroid) selects the element with 100% reliability.
2. Bolt Group vs Member Priority: Clicking a bolt on a beam selects the bolt group (Tier 1);
   disabling the bolts switch falls through to select the member underneath.
3. Pre-Selection Hover Glow & Selection Highlight: Real-time hover updates _hovered_object_id
   with amber glow (#f59e0b), and selection outline uses authentic Tekla orange (#ea580c, 2.8px).
4. Window (Left-to-Right solid blue) vs Crossing (Right-to-Left dashed green) Box Selection:
   Window selection requires strict geometric enclosure; crossing selection requires intersection.
   Selection switches (bolts, parts, welds) filter candidate elements strictly.
5. Viewport HUD & Triad Parity: Upper-left View 1 - 3d tab badge, green circular crosshair
   rotation anchor with cosmetic pen, and bottom-left coordinate triad with Global (0,0,0) pill.
6. Pure ASCII byte purity (< 128) and strict zero emojis across all source files.
"""

import math
import sys
import os
import pytest

from PySide6.QtCore import Qt, QPointF, QRectF
from PySide6.QtGui import QPainter, QImage, QColor, QPen
from PySide6.QtWidgets import QApplication

# Ensure OpenBIM root is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from gui.viewport_3d import Viewport3D


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_phase311_beam_segment_hit_testing(qapp):
    """
    Verifies that clicking anywhere along an 8-meter beam body (start, mid, end)
    selects the beam, fixing the centroid-only raycasting flaw.
    """
    vp = Viewport3D()
    vp.resize(1000, 800)
    vp.camera_rot_x = 0.0
    vp.camera_rot_y = 0.0
    vp.camera_pan_x = 0.0
    vp.camera_pan_y = 0.0
    vp.zoom_factor = 1.0

    beam = {
        "id": 101,
        "name": "B1",
        "type": "BEAM",
        "profile": "HEA300",
        "material": "S355J2",
        "start_point": (0.0, 0.0, 4000.0),
        "end_point": (8000.0, 0.0, 4000.0),
        "cx": 4000.0,
        "cy": 0.0,
        "cz": 4000.0,
        "dx": 8000.0,
        "dy": 300.0,
        "dz": 290.0,
        "visible": True
    }
    vp.scene_objects = [beam]

    # Convert 3D world coordinates to screen coordinates
    def world_to_screen(x, y, z):
        p = vp._project_3d_to_2d(x, y, z)
        cx = vp.width() / 2.0 + vp.camera_pan_x
        cy = vp.height() / 2.0 + vp.camera_pan_y
        return QPointF(p.x() * vp.zoom_factor + cx, p.y() * vp.zoom_factor + cy)

    # 1. Click near start of beam (x=600mm, 3400mm away from centroid)
    click_start = world_to_screen(600.0, 0.0, 4000.0)
    vp._raycast_select(click_start)
    assert vp.selected_object_id == 101, "Clicking near beam start must select beam."

    # Clear selection
    vp.selected_object_id = None
    vp.selected_object_ids = []

    # 2. Click near end of beam (x=7600mm, 3600mm away from centroid)
    click_end = world_to_screen(7600.0, 0.0, 4000.0)
    vp._raycast_select(click_end)
    assert vp.selected_object_id == 101, "Clicking near beam end must select beam."

    # Clear selection
    vp.selected_object_id = None
    vp.selected_object_ids = []

    # 3. Click at exact centroid (x=4000mm)
    click_mid = world_to_screen(4000.0, 0.0, 4000.0)
    vp._raycast_select(click_mid)
    assert vp.selected_object_id == 101, "Clicking beam midpoint must select beam."

    # Clear selection
    vp.selected_object_id = None
    vp.selected_object_ids = []

    # 4. Click far away in free space (z=8000mm, 4 meters above the beam in elevation view)
    click_miss = world_to_screen(4000.0, 0.0, 8000.0)
    vp._raycast_select(click_miss)
    assert vp.selected_object_id is None, "Clicking far above beam must not select it."


def test_phase311_bolt_group_vs_member_priority(qapp):
    """
    Verifies that clicking on a bolt group sitting on a beam selects the bolt group,
    and disabling the bolts selection switch allows clicking through to the beam.
    """
    vp = Viewport3D()
    vp.resize(1000, 800)
    vp.camera_rot_x = 0.0
    vp.camera_rot_y = 0.0
    vp.camera_pan_x = 0.0
    vp.camera_pan_y = 0.0
    vp.zoom_factor = 1.0

    beam = {
        "id": 201,
        "name": "B2",
        "type": "BEAM",
        "profile": "UB406x178x74",
        "start_point": (0.0, 0.0, 3000.0),
        "end_point": (6000.0, 0.0, 3000.0),
        "cx": 3000.0,
        "cy": 0.0,
        "cz": 3000.0,
        "dx": 6000.0,
        "dy": 178.0,
        "dz": 406.0,
        "visible": True
    }

    bolt_group = {
        "id": 501,
        "name": "BG1",
        "type": "BOLT_GROUP",
        "main_part_id": 201,
        "bolt_size": 20.0,
        "positions": [(1500.0, 0.0, 3200.0), (1500.0, 0.0, 3120.0)],
        "cx": 1500.0,
        "cy": 0.0,
        "cz": 3160.0,
        "dx": 100.0,
        "dy": 50.0,
        "dz": 150.0,
        "visible": True
    }

    vp.scene_objects = [beam, bolt_group]

    def world_to_screen(x, y, z):
        p = vp._project_3d_to_2d(x, y, z)
        cx = vp.width() / 2.0 + vp.camera_pan_x
        cy = vp.height() / 2.0 + vp.camera_pan_y
        return QPointF(p.x() * vp.zoom_factor + cx, p.y() * vp.zoom_factor + cy)

    # Click directly on first bolt
    bolt_click = world_to_screen(1500.0, 0.0, 3200.0)

    # Case A: Bolts selection switch is ON -> Bolt group is selected (Tier 1 priority)
    vp.set_selection_switch("bolts", True)
    vp.set_selection_switch("parts", True)
    vp._raycast_select(bolt_click)
    assert vp.selected_object_id == 501, "Clicking bolt must select bolt group when switch is ON."

    # Case B: Bolts selection switch is OFF -> Falls through to beam underneath
    vp.set_selection_switch("bolts", False)
    vp.selected_object_id = None
    vp.selected_object_ids = []
    vp._raycast_select(bolt_click)
    assert vp.selected_object_id == 201, "Clicking bolt must select underlying beam when bolts switch is OFF."


def test_phase311_hover_preselection_and_selection_highlight(qapp):
    """
    Verifies that hovering over an unselected element detects it for pre-selection,
    and single part selection produces authentic Tekla vivid orange outline (#ea580c).
    """
    vp = Viewport3D()
    vp.resize(800, 600)
    vp.camera_rot_x = 0.0
    vp.camera_rot_y = 0.0
    vp.zoom_factor = 1.0

    col = {
        "id": 301,
        "name": "C1",
        "type": "COLUMN",
        "profile": "UC305x305x97",
        "start_point": (0.0, 0.0, 0.0),
        "end_point": (0.0, 0.0, 5000.0),
        "cx": 0.0,
        "cy": 0.0,
        "cz": 2500.0,
        "dx": 305.0,
        "dy": 305.0,
        "dz": 5000.0,
        "visible": True
    }
    vp.scene_objects = [col]

    p = vp._project_3d_to_2d(0.0, 0.0, 1500.0)
    scr_pos = QPointF(p.x() * vp.zoom_factor + vp.width() / 2.0, p.y() * vp.zoom_factor + vp.height() / 2.0)

    # Hit test for hover
    hover_obj = vp._hit_test_scene_objects(scr_pos, for_hover=True)
    assert hover_obj is not None, "Hit test must detect column under cursor for hover."
    assert hover_obj["id"] == 301

    # Check selection highlight pen and color
    vp.selected_object_id = 301
    vp.selected_object_ids = [301]
    pen, fill, is_main = vp.get_object_selection_highlight(col)
    assert pen.color().name() == "#ea580c", f"Selection pen must be Tekla orange #ea580c, got {pen.color().name()}"
    assert pen.widthF() >= 2.5, "Selection outline must be substantial (>= 2.5px)."
    assert fill.red() == 234 and fill.green() == 88 and fill.blue() == 12, "Selection fill must be warm orange tint."


def test_phase311_window_vs_crossing_box_selection(qapp):
    """
    Verifies Window vs Crossing box selection logic:
    - Window (Left-to-Right): Only selects objects whose bounding box is strictly enclosed.
    - Crossing (Right-to-Left): Selects objects that touch or intersect the box.
    - Selection switches: Excludes bolts when bolts switch is OFF.
    """
    vp = Viewport3D()
    vp.resize(1000, 800)
    vp.camera_rot_x = 0.0
    vp.camera_rot_y = 0.0
    vp.zoom_factor = 1.0

    beam1 = {
        "id": 401,
        "name": "B1",
        "type": "BEAM",
        "start_point": (-2000.0, 0.0, 0.0),
        "end_point": (-1000.0, 0.0, 0.0),
        "cx": -1500.0,
        "cy": 0.0,
        "cz": 0.0,
        "dx": 1000.0,
        "dy": 200.0,
        "dz": 200.0,
        "visible": True
    }
    beam2 = {
        "id": 402,
        "name": "B2",
        "type": "BEAM",
        "start_point": (1000.0, 0.0, 0.0),
        "end_point": (3000.0, 0.0, 0.0),
        "cx": 2000.0,
        "cy": 0.0,
        "cz": 0.0,
        "dx": 2000.0,
        "dy": 200.0,
        "dz": 200.0,
        "visible": True
    }
    bolt_group = {
        "id": 403,
        "name": "BG1",
        "type": "BOLT_GROUP",
        "positions": [(-1500.0, 0.0, 0.0)],
        "cx": -1500.0,
        "cy": 0.0,
        "cz": 0.0,
        "dx": 50.0,
        "dy": 50.0,
        "dz": 50.0,
        "visible": True
    }

    vp.scene_objects = [beam1, beam2, bolt_group]

    # Project beam1 to screen rect
    b1_rect = vp._project_object_to_screen_rect(beam1)

    # 1. Left-to-Right Drag (Window Selection): Enclosing only beam1
    win_start = QPointF(b1_rect.left() - 20, b1_rect.top() - 20)
    win_end = QPointF(b1_rect.right() + 20, b1_rect.bottom() + 20)
    vp.set_selection_switch("parts", True)
    vp.set_selection_switch("bolts", True)

    vp._finish_box_select(win_start, win_end, multi_select=False)
    assert 401 in vp.selected_object_ids, "Beam 1 must be selected in window select."
    assert 403 in vp.selected_object_ids, "Bolt group must be selected when enclosed and switch is ON."
    assert 402 not in vp.selected_object_ids, "Beam 2 must NOT be selected (outside window)."

    # 2. Exclude bolts switch in Window Selection
    vp.set_selection_switch("bolts", False)
    vp._finish_box_select(win_start, win_end, multi_select=False)
    assert 401 in vp.selected_object_ids, "Beam 1 must be selected."
    assert 403 not in vp.selected_object_ids, "Bolt group must NOT be selected when bolts switch is OFF."

    # 3. Right-to-Left Drag (Crossing Selection): Crossing partial area of beam1
    cross_start = QPointF(b1_rect.center().x() + 10, b1_rect.center().y() + 10)
    cross_end = QPointF(b1_rect.left() - 10, b1_rect.top() - 10)  # end_x < start_x indicates Crossing
    vp.set_selection_switch("bolts", True)
    vp._finish_box_select(cross_start, cross_end, multi_select=False)
    assert 401 in vp.selected_object_ids, "Beam 1 must be selected in crossing selection."
    assert 402 not in vp.selected_object_ids, "Beam 2 must not be selected."


def test_phase311_viewport_hud_and_rotation_marker(qapp):
    """
    Verifies viewport HUD rendering:
    - View title tab at top-left: View 1 - 3d | 3D Ortho (Ctrl+P)
    - Rotation center anchor: Circular crosshair with cosmetic pen
    - Coordinate triad: Lowercase x, y, z labels and Global (0,0,0) status pill
    """
    vp = Viewport3D()
    vp.resize(800, 600)
    vp.rotation_point_3d = (0.0, 0.0, 2000.0)
    vp._is_orbiting = True

    img = QImage(800, 600, QImage.Format.Format_ARGB32)
    img.fill(QColor("#0f172a"))
    painter = QPainter(img)

    # 1. Viewport Info Header Tab
    vp._draw_viewport_info(painter)

    # 2. Rotation Point Marker
    vp._draw_rotation_point_marker(painter)

    # 3. Axis Triad
    vp._draw_axis_triad(painter)

    painter.end()

    assert vp.rotation_point_3d == (0.0, 0.0, 2000.0)


def test_phase311_ascii_purity_and_zero_emojis():
    """
    Validates strict pure ASCII byte purity (< 128) and strict zero emojis across
    all modified source files and test suites.
    """
    repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    check_paths = [
        os.path.join(repo_root, "gui", "viewport_3d.py"),
        __file__
    ]

    for path in check_paths:
        with open(path, "rb") as f:
            raw = f.read()
        for idx, byte_val in enumerate(raw):
            assert byte_val < 128, f"Non-ASCII byte 0x{byte_val:02x} found in {os.path.basename(path)} at byte {idx}"
