"""
test_sprint27_direct_manipulation_workplane.py

Unit tests for Sprint 27: Tekla Structures 2022-grade Interactive Detailing Parity:
1. Work Plane (U, V, W) local coordinate system, 3-point construction & ray intersections
2. Fitting Plane & Line Cut member execution in core/boolean_ops.py
3. Viewport3D Direct Modification ('D'), inline dimension box editing (Gap & Length)
4. FloatingMiniToolbar Fit, Cut, and Work Plane action triggers
"""

import math
import sys
import pytest
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt, QPointF, QRectF

app = QApplication.instance() or QApplication(sys.argv)

from core.work_plane import WorkPlane
from core.boolean_ops import apply_fitting_to_member, apply_line_cut_to_member
from gui.floating_mini_toolbar import FloatingMiniToolbar
from gui.viewport_3d import Viewport3D


# =============================================================================
# 1. Work Plane Core & 3D Transformation Tests
# =============================================================================

def test_work_plane_global_defaults():
    """Verify standard global work plane behavior."""
    wp = WorkPlane.global_plane()
    assert wp.is_global is True
    assert wp.origin == (0.0, 0.0, 0.0)
    assert wp.u_axis == (1.0, 0.0, 0.0)
    assert wp.v_axis == (0.0, 1.0, 0.0)
    assert wp.w_normal == (0.0, 0.0, 1.0)

    # Local <-> Global roundtrip
    p_world = (1500.0, 2500.0, 4000.0)
    p_loc = wp.to_local(*p_world)
    assert p_loc == p_world
    p_glob = wp.to_global(*p_loc)
    assert p_glob == p_world


def test_work_plane_from_3_points_sloped_rafter():
    """Verify work plane defined by 3 points on a sloped roof rafter."""
    p0 = (0.0, 0.0, 4000.0)
    # Sloped rafter rising 1000mm over 5000mm run (~11.3 deg)
    p1 = (5000.0, 0.0, 5000.0)
    # Point along building depth (+Y)
    p2 = (0.0, 6000.0, 4000.0)

    wp = WorkPlane.from_3_points(p0, p1, p2, name="Sloped Roof Rafter Plane")
    assert wp.is_global is False
    assert wp.name == "Sloped Roof Rafter Plane"
    assert wp.origin == (0.0, 0.0, 4000.0)

    # Check orthonormal properties:
    ux, uy, uz = wp.u_axis
    vx, vy, vz = wp.v_axis
    wx, wy, wz = wp.w_normal

    # U, V, W unit lengths
    assert abs(math.sqrt(ux*ux + uy*uy + uz*uz) - 1.0) < 1e-6
    assert abs(math.sqrt(vx*vx + vy*vy + vz*vz) - 1.0) < 1e-6
    assert abs(math.sqrt(wx*wx + wy*wy + wz*wz) - 1.0) < 1e-6

    # Orthogonality (dot products == 0)
    assert abs(ux*vx + uy*vy + uz*vz) < 1e-6
    assert abs(ux*wx + uy*wy + uz*wz) < 1e-6
    assert abs(vx*wx + vy*wy + vz*wz) < 1e-6

    # Test local-to-global transformation of origin
    assert wp.to_global(0, 0, 0) == (0.0, 0.0, 4000.0)

    # Test point along U axis
    len_u = math.sqrt(5000**2 + 1000**2)
    p_end_glob = wp.to_global(len_u, 0, 0)
    assert abs(p_end_glob[0] - 5000.0) < 0.1
    assert abs(p_end_glob[1] - 0.0) < 0.1
    assert abs(p_end_glob[2] - 5000.0) < 0.1

    # Test roundtrip
    p_test = (2500.0, 3000.0, 4500.0)
    u, v, w = wp.to_local(*p_test)
    assert abs(w) < 1e-4  # Point lies on the rafter plane
    p_back = wp.to_global(u, v, w)
    assert abs(p_back[0] - p_test[0]) < 0.1
    assert abs(p_back[1] - p_test[1]) < 0.1
    assert abs(p_back[2] - p_test[2]) < 0.1


def test_work_plane_ray_intersection():
    """Verify ray-plane intersection for mouse unprojection onto sloped work plane."""
    p0 = (0.0, 0.0, 4000.0)
    p1 = (6000.0, 0.0, 4000.0)
    p2 = (0.0, 6000.0, 4000.0)
    wp = WorkPlane.from_3_points(p0, p1, p2)

    # Ray shot vertically down from (2000, 3000, 10000)
    ray_origin = (2000.0, 3000.0, 10000.0)
    ray_dir = (0.0, 0.0, -1.0)

    hit = wp.ray_plane_intersection(ray_origin, ray_dir)
    assert hit is not None
    assert abs(hit[0] - 2000.0) < 1e-4
    assert abs(hit[1] - 3000.0) < 1e-4
    assert abs(hit[2] - 4000.0) < 1e-4


# =============================================================================
# 2. Member Fitting & Line Cut Operations Tests
# =============================================================================

def test_apply_fitting_to_member_end():
    """Verify Tekla Fit Part End trims member end to cutting plane."""
    beam = {
        "id": 101,
        "name": "Beam B1",
        "type": "BEAM",
        "profile": "IPE300",
        "start_point": (0.0, 0.0, 4000.0),
        "end_point": (6000.0, 0.0, 4000.0),
        "cx": 3000.0, "cy": 0.0, "cz": 4000.0,
        "dx": 6000.0, "dy": 150.0, "dz": 300.0
    }

    # Cutting plane at X = 5850mm with normal pointing +X
    plane_pt = (5850.0, 0.0, 4000.0)
    plane_normal = (1.0, 0.0, 0.0)

    res = apply_fitting_to_member(beam, plane_pt, plane_normal)
    assert res is True
    assert abs(beam["end_point"][0] - 5850.0) < 0.1
    assert abs(beam["start_point"][0] - 0.0) < 0.1
    assert abs(beam["dx"] - 5850.0) < 0.1
    assert abs(beam["cx"] - 2925.0) < 0.1
    assert len(beam["cuts"]) == 1
    assert beam["cuts"][0]["type"] == "FITTING_PLANE"


def test_apply_fitting_to_member_start():
    """Verify Tekla Fit Part End trims member start when closer to plane."""
    beam = {
        "id": 102,
        "name": "Beam B2",
        "type": "BEAM",
        "profile": "IPE300",
        "start_point": (0.0, 0.0, 4000.0),
        "end_point": (6000.0, 0.0, 4000.0),
        "cx": 3000.0, "cy": 0.0, "cz": 4000.0,
        "dx": 6000.0, "dy": 150.0, "dz": 300.0
    }

    # Cutting plane at X = 150mm
    plane_pt = (150.0, 0.0, 4000.0)
    plane_normal = (-1.0, 0.0, 0.0)

    res = apply_fitting_to_member(beam, plane_pt, plane_normal)
    assert res is True
    assert abs(beam["start_point"][0] - 150.0) < 0.1
    assert abs(beam["end_point"][0] - 6000.0) < 0.1
    assert abs(beam["dx"] - 5850.0) < 0.1


def test_apply_line_cut_to_member():
    """Verify Tekla Cut Part with Line trims end based on 2 line points and side point."""
    beam = {
        "id": 103,
        "name": "Beam B3",
        "type": "BEAM",
        "profile": "IPE300",
        "start_point": (0.0, 0.0, 4000.0),
        "end_point": (6000.0, 0.0, 4000.0),
        "cx": 3000.0, "cy": 0.0, "cz": 4000.0,
        "dx": 6000.0, "dy": 150.0, "dz": 300.0
    }

    # Cut line crossing the beam at X=5500mm
    p1 = (5500.0, -1000.0, 4000.0)
    p2 = (5500.0, 1000.0, 4000.0)
    side_remove = (6000.0, 0.0, 4000.0)

    res = apply_line_cut_to_member(beam, p1, p2, side_remove)
    assert res is True
    assert abs(beam["end_point"][0] - 5500.0) < 0.1
    assert abs(beam["dx"] - 5500.0) < 0.1
    assert beam["cuts"][-1]["type"] == "LINE_CUT"


# =============================================================================
# 3. Floating Mini Toolbar Fit, Cut, and Work Plane Signals
# =============================================================================

def test_floating_mini_toolbar_new_actions():
    """Verify FloatingMiniToolbar has Fit, Cut, and Work Plane buttons and signals."""
    toolbar = FloatingMiniToolbar()
    toolbar.show()

    assert hasattr(toolbar, "btn_fit_end")
    assert hasattr(toolbar, "btn_line_cut")
    assert hasattr(toolbar, "btn_work_plane")

    fit_fired = []
    toolbar.fit_end_requested.connect(lambda: fit_fired.append(True))
    toolbar.btn_fit_end.click()
    assert fit_fired == [True]

    cut_fired = []
    toolbar.line_cut_requested.connect(lambda: cut_fired.append(True))
    toolbar.btn_line_cut.click()
    assert cut_fired == [True]

    wp_fired = []
    toolbar.work_plane_requested.connect(lambda: wp_fired.append(True))
    toolbar.btn_work_plane.click()
    assert wp_fired == [True]


# =============================================================================
# 4. Viewport3D Direct Modification & Inline Dimension Editor Tests
# =============================================================================

def test_viewport_direct_modification_toggle():
    """Verify 'D' key shortcut toggles Direct Modification mode in Viewport3D."""
    vp = Viewport3D()
    vp.resize(800, 600)
    assert vp.direct_modification_enabled is True

    # Simulate 'D' keypress
    from PySide6.QtGui import QKeyEvent
    event_d = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_D, Qt.KeyboardModifier.NoModifier)
    vp.keyPressEvent(event_d)
    assert vp.direct_modification_enabled is False

    vp.keyPressEvent(event_d)
    assert vp.direct_modification_enabled is True


def test_viewport_work_plane_preset_switching():
    """Verify Viewport3D sets and resets Work Plane via preset codes."""
    vp = Viewport3D()
    assert vp.active_work_plane.is_global is True

    p0 = (0, 0, 4000)
    p1 = (6000, 0, 5000)
    p2 = (0, 6000, 4000)
    vp.set_work_plane_by_3_points(p0, p1, p2, name="Roof Plane")

    assert vp.active_work_plane.is_global is False
    assert vp.active_work_plane.name == "Roof Plane"

    # Reset to global via preset
    vp.set_view_preset("GLOBAL")
    assert vp.active_work_plane.is_global is True


def test_viewport_inline_dim_editor_gap_adjustment():
    """Verify typing new gap value in inline dimension editor adjusts gap distance."""
    vp = Viewport3D()
    vp.resize(800, 600)
    vp.load_sample_scene()
    vp.show()

    vp.selected_object_ids = [1, 2]
    vp._update_mini_toolbar_position()
    assert vp.active_gap_info is not None

    rect = QRectF(200, 200, 100, 30)
    vp._open_inline_dim_editor("gap", 50.0, rect)
    assert not vp._dim_edit_box.isHidden()

    # Enter new gap: 10.0mm
    vp._dim_edit_box.setText("10.0")
    vp._on_dim_edit_submitted()

    assert vp._dim_edit_box.isHidden()
    assert vp.active_gap_info is not None
    assert abs(vp.active_gap_info["gap_distance"] - 10.0) < 0.1


def test_viewport_inline_dim_editor_member_length():
    """Verify Direct Modification inline length editing adjusts member length accurately."""
    vp = Viewport3D()
    vp.resize(800, 600)
    vp.load_sample_scene()
    vp.show()

    obj = vp.get_object_by_id(2)
    assert obj is not None
    old_len = obj.get("dx", 0)

    rect = QRectF(300, 300, 110, 25)
    vp._open_inline_dim_editor("length", old_len, rect, obj)
    assert not vp._dim_edit_box.isHidden()

    # Enter new length: 7200.0mm
    vp._dim_edit_box.setText("7200.0")
    vp._on_dim_edit_submitted()

    assert not vp._dim_edit_box.isVisible()
    assert abs(obj["dx"] - 7200.0) < 0.1
    # Check end point moved
    sp = obj["start_point"]
    ep = obj["end_point"]
    dist = math.dist(sp, ep)
    assert abs(dist - 7200.0) < 0.1
