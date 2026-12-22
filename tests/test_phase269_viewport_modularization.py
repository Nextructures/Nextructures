"""
test_phase269_viewport_modularization.py - Test Suite for Viewport Architecture Modularization.

Verifies modular decomposition under gui/viewport/:
- ViewportCamera: Dynamic unbounded zoom [0.01, 1000.0], dynamic near-clip, projection, unprojection, frustum culling.
- ViewportToolController: Tool state machine, snapping switches, ortho lock, direct numeric distance tracking input.
- DirectManipulationController: 3D handles, constant screen-pixel sizing, dimension badges, dragging kinematics.
- ViewportRenderer: Multi-pass constructive geometry rendering.
- Viewport3D: 100% backward compatibility and sub-controller delegation.

Strict Zero-Emoji Policy Enforced.
"""

import sys
import os
import math
import pytest
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QPainter, QImage, QColor
from PySide6.QtCore import Qt, QPointF

from gui.viewport.camera import ViewportCamera
from gui.viewport.tool_controller import (
    ViewportToolController, ToolMode, SnapType, SnapCandidate
)
from gui.viewport.direct_manipulation import (
    DirectManipulationController, DMHandle, DMHandleType, DMDimensionBadge
)
from gui.viewport.representation_controller import (
    RepresentationController, RepresentationTier
)
from gui.viewport.renderer import ViewportRenderer
from gui.viewport_3d import Viewport3D


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


# -----------------------------------------------------------------------------
# 1. ViewportCamera Tests
# -----------------------------------------------------------------------------

def test_camera_zoom_unbounded_and_clamping():
    """Validates zoom factor bounds and dynamic scaling."""
    cam = ViewportCamera()
    assert cam.zoom_factor == 1.0

    # Zoom in
    cam.zoom_in(2.0)
    assert cam.zoom_factor == 2.0

    # Zoom out
    cam.zoom_out(4.0)
    assert cam.zoom_factor == 0.5

    # Clamping bounds [0.01, 1000.0]
    cam.set_zoom(5000.0)
    assert cam.zoom_factor == 1000.0

    cam.set_zoom(0.0001)
    assert cam.zoom_factor == 0.01


def test_camera_dynamic_near_clipping():
    """Verifies that dynamic near clipping scales down when zoomed in closely to prevent clipping bolt heads."""
    cam = ViewportCamera()
    cam.set_zoom(1.0)
    assert cam.near_clip == 10.0

    # Zoom in closely (e.g. 50x)
    cam.set_zoom(50.0)
    assert cam.near_clip < 5.0
    assert cam.near_clip >= 0.1

    # Zoom in to max 1000x
    cam.set_zoom(1000.0)
    assert cam.near_clip == 0.1


def test_camera_projection_and_unprojection():
    """Validates that 3D world coordinate unprojects accurately back to workplane."""
    cam = ViewportCamera(rot_x=-35.0, rot_y=45.0, pan_x=0.0, pan_y=0.0, zoom_factor=1.0)
    vp_w, vp_h = 1000.0, 800.0

    world_x, world_y, world_z = 2500.0, 1500.0, 0.0
    screen_x, screen_y = cam.project_to_screen(world_x, world_y, world_z, vp_w, vp_h)

    # Inverse unproject back to Z=0.0 plane
    rec_x, rec_y, rec_z = cam.unproject_plane(screen_x, screen_y, vp_w, vp_h, target_z=0.0)

    assert abs(rec_x - world_x) < 1e-2
    assert abs(rec_y - world_y) < 1e-2
    assert abs(rec_z - world_z) < 1e-4


def test_camera_frustum_culling():
    """Validates 2D screen-space bounding box frustum culling."""
    cam = ViewportCamera(rot_x=-35.0, rot_y=45.0)
    vp_w, vp_h = 800.0, 600.0

    # Box at origin should be visible
    box_inside = ((-500.0, -500.0, 0.0), (500.0, 500.0, 1000.0))
    assert cam.is_box_visible(box_inside[0], box_inside[1], vp_w, vp_h)

    # Box 100 meters away off-screen should be culled
    box_outside = ((100000.0, 100000.0, 0.0), (102000.0, 102000.0, 1000.0))
    assert not cam.is_box_visible(box_outside[0], box_outside[1], vp_w, vp_h)


# -----------------------------------------------------------------------------
# 2. ViewportToolController Tests
# -----------------------------------------------------------------------------

def test_tool_controller_modes_and_switches():
    """Validates tool controller state machine and snapping switches."""
    tc = ViewportToolController()
    assert tc.get_tool() == ToolMode.SELECT

    tc.set_tool(ToolMode.CREATE_BEAM)
    assert tc.get_tool() == ToolMode.CREATE_BEAM

    # Snapping switches
    assert tc.snap_to_points is True
    tc.set_snap_switch("points", False)
    assert tc.snap_to_points is False

    tc.set_snap_switch("points", True)
    assert tc.snap_to_points is True


def test_direct_numeric_distance_input():
    """Validates direct numeric typing (e.g. '6000' + Enter) and target point calculation."""
    tc = ViewportToolController()
    assert not tc.numeric_input_active

    # Type "6000"
    for c in "6000":
        tc.append_numeric_input(c)
    assert tc.numeric_input_active is True
    assert tc.numeric_input_buffer == "6000"
    assert tc.evaluate_numeric_distance() == 6000.0

    # Compute target along vector
    base_pt = (0.0, 0.0, 0.0)
    cursor_pt = (100.0, 0.0, 0.0)
    target = tc.compute_numeric_target_point(base_pt, cursor_pt)
    assert target is not None
    assert abs(target[0] - 6000.0) < 1e-4
    assert abs(target[1] - 0.0) < 1e-4
    assert abs(target[2] - 0.0) < 1e-4

    # Backspace and cancel
    tc.backspace_numeric_input()
    assert tc.numeric_input_buffer == "600"
    tc.cancel_numeric_input()
    assert not tc.numeric_input_active
    assert tc.numeric_input_buffer == ""


def test_ortho_constraint_locking():
    """Validates orthogonal lock (Tekla F8 key parity) along X, Y, Z cardinal axes."""
    tc = ViewportToolController()
    assert not tc.ortho_enabled
    tc.toggle_ortho()
    assert tc.ortho_enabled is True

    start_pt = (0.0, 0.0, 0.0)
    # Move mostly in X direction
    curr_pt = (4000.0, 500.0, 20.0)
    constrained = tc.apply_ortho_constraint(start_pt, curr_pt)
    assert constrained == (4000.0, 0.0, 0.0)

    # Move mostly in Z direction
    curr_pt_z = (200.0, 100.0, 3600.0)
    constrained_z = tc.apply_ortho_constraint(start_pt, curr_pt_z)
    assert constrained_z == (0.0, 0.0, 3600.0)


# -----------------------------------------------------------------------------
# 3. DirectManipulationController Tests
# -----------------------------------------------------------------------------

def test_dm_handles_generation_and_hit_test():
    """Validates 3D handles generation, constant screen hit testing, and dragging."""
    dm = DirectManipulationController()
    beam_obj = {
        "id": 501,
        "type": "BEAM",
        "cx": 3000.0, "cy": 0.0, "cz": 0.0,
        "dx": 6000.0, "dy": 300.0, "dz": 500.0,
        "start_point": (0.0, 0.0, 0.0),
        "end_point": (6000.0, 0.0, 0.0)
    }

    handles = dm.generate_part_handles(beam_obj)
    assert len(handles) == 3
    assert "501_start" in dm.handles
    assert "501_end" in dm.handles
    assert "501_mid" in dm.handles

    # Check dimension badge
    assert "501_len" in dm.dimension_badges
    badge = dm.dimension_badges["501_len"]
    assert badge.dimension_value == 6000.0
    assert badge.get_formatted_text() == "6000 mm"

    # Simulate handle screen coordinates
    dm.handles["501_start"].screen_pt = (200.0, 300.0)
    hit = dm.hit_test_handle((203.0, 302.0))
    assert hit is not None
    assert hit.handle_id == "501_start"

    # Start and update drag
    dm.start_drag(hit, (0.0, 0.0, 0.0))
    delta = dm.update_drag((500.0, 0.0, 0.0))
    assert delta == (500.0, 0.0, 0.0)

    # End drag
    res = dm.end_drag()
    assert res is not None
    h_dragged, final_delta = res
    assert h_dragged.handle_id == "501_start"
    assert final_delta == (500.0, 0.0, 0.0)


# -----------------------------------------------------------------------------
# 4. ViewportRenderer & Viewport3D Modular Integration Tests
# -----------------------------------------------------------------------------

def test_viewport_renderer_full_pass(qapp):
    """Verifies that ViewportRenderer executes all 6 passes without exceptions."""
    cam = ViewportCamera()
    rep = RepresentationController()
    tool = ViewportToolController()
    dm = DirectManipulationController()
    renderer = ViewportRenderer(cam, rep, tool, dm)

    img = QImage(800, 600, QImage.Format.Format_ARGB32)
    painter = QPainter(img)

    scene = [
        {"id": 1, "type": "COLUMN", "cx": 0.0, "cy": 0.0, "cz": 1800.0, "dx": 400.0, "dy": 400.0, "dz": 3600.0},
        {"id": 2, "type": "BEAM", "cx": 3000.0, "cy": 0.0, "cz": 3600.0, "dx": 6000.0, "dy": 300.0, "dz": 500.0},
        {"id": 3, "type": "BOLT_GROUP", "cx": 1000.0, "cy": 0.0, "cz": 3600.0, "bolt_size": 20.0, "grip_length": 30.0},
        {"id": 4, "type": "WELD", "start_point": (0.0, 0.0, 3600.0), "end_point": (300.0, 0.0, 3600.0), "size": 6.0},
    ]

    renderer.render_scene(painter, 800.0, 600.0, scene, selected_ids=[1])
    painter.end()


def test_viewport_3d_backward_compatibility(qapp):
    """Verifies that Viewport3D properly delegates to modular sub-controllers while preserving all properties."""
    vp = Viewport3D()
    assert hasattr(vp, "camera_ctrl")
    assert hasattr(vp, "rep_controller")
    assert hasattr(vp, "tool_controller")
    assert hasattr(vp, "dm_controller")
    assert hasattr(vp, "viewport_renderer")

    # Display mode setting delegating to rep_controller
    vp.set_display_mode("Wireframe")
    assert vp.get_display_mode() == "Wireframe"
    assert vp.rep_controller.get_part_tier() == RepresentationTier.WIREFRAME

    vp.set_component_display_mode("HiddenLines")
    assert vp.get_component_display_mode() == "HiddenLines"
    assert vp.rep_controller.get_component_tier() == RepresentationTier.GRAYSCALE


def test_strict_zero_emoji_compliance():
    """Enforces zero emojis in test source."""
    with open(__file__, "r", encoding="utf-8") as f:
        content = f.read()
    for char in content:
        code = ord(char)
        assert not (0x1F300 <= code <= 0x1FAD6 or 0x2600 <= code <= 0x27BF), f"Found emoji U+{code:X}"
