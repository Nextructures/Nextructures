"""
test_sprint29_tekla_interaction_performance.py

Unit and performance benchmark tests for Sprint 29:
- Tekla Structures Interaction Parity (no intrusive popup editor on click, docked property updates)
- Contextual toolbar toggle via Ctrl+K
- Double-click element focusing
- Zero idle CPU continuous redraw loop (anim_timer inactive)
- High-performance 3D spatial raycast selection (< 10ms for 10,000+ objects)
- Sub-pixel LOD and profile catalog caching
- Tekla Right-Click context menu actions (fit to selected, delete, etc.)
"""

import time
import pytest
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt, QPointF, QPoint
from PySide6.QtGui import QKeyEvent, QMouseEvent

from gui.viewport_3d import Viewport3D
from gui.main_window import MainWindow


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_popup_editor_disabled_by_default(qapp):
    """Verify popup mini-toolbar is disabled by default to eliminate selection lag."""
    viewport = Viewport3D()
    viewport.resize(1000, 700)
    viewport.show()

    assert getattr(viewport, "show_contextual_toolbar", True) is False
    assert viewport.mini_toolbar is not None
    assert not viewport.mini_toolbar.isVisible()

    # Load sample scene
    viewport.load_sample_scene()
    assert len(viewport.scene_objects) > 0

    # Raycast select element #1
    target = viewport.scene_objects[0]
    proj = viewport._project_3d_to_2d(target["cx"], target["cy"], target["cz"])
    cx = viewport.width() / 2.0 + viewport.camera_pan_x
    cy = viewport.height() / 2.0 + viewport.camera_pan_y
    screen_pos = QPointF(cx + proj.x() * viewport.zoom_factor, cy + proj.y() * viewport.zoom_factor)

    viewport._raycast_select(screen_pos)

    # Selected successfully
    assert viewport.selected_object_id == target["id"]
    # But mini toolbar MUST NOT be visible (no popup blocking model)
    assert not viewport.mini_toolbar.isVisible()

    viewport.close()


def test_ctrl_k_toggles_contextual_toolbar(qapp):
    """Verify Ctrl+K toggles the contextual mini toolbar matching Tekla Structures."""
    viewport = Viewport3D()
    viewport.resize(1000, 700)
    viewport.show()
    viewport.load_sample_scene()

    assert not viewport.show_contextual_toolbar

    # Trigger Ctrl+K
    key_event = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_K, Qt.KeyboardModifier.ControlModifier)
    viewport.keyPressEvent(key_event)

    assert viewport.show_contextual_toolbar is True
    assert viewport.mini_toolbar.isVisible()

    # Trigger Ctrl+K again to toggle off
    viewport.keyPressEvent(key_event)
    assert viewport.show_contextual_toolbar is False
    assert not viewport.mini_toolbar.isVisible()

    viewport.close()


def test_zero_idle_cpu_loop(qapp):
    """Verify anim_timer continuous idle redraw loop is disabled for 0% idle CPU."""
    viewport = Viewport3D()
    assert hasattr(viewport, "anim_timer")
    # Must NOT be running continuously in idle state
    assert not viewport.anim_timer.isActive()
    viewport.close()


def test_double_click_focuses_property_pane(qapp):
    """Verify double-clicking an element emits element_double_clicked."""
    viewport = Viewport3D()
    viewport.resize(1000, 700)
    viewport.load_sample_scene()

    target = viewport.scene_objects[0]
    proj = viewport._project_3d_to_2d(target["cx"], target["cy"], target["cz"])
    cx = viewport.width() / 2.0 + viewport.camera_pan_x
    cy = viewport.height() / 2.0 + viewport.camera_pan_y
    screen_pos = QPointF(cx + proj.x() * viewport.zoom_factor, cy + proj.y() * viewport.zoom_factor)

    clicked_objs = []
    viewport.element_double_clicked.connect(lambda obj: clicked_objs.append(obj))

    event = QMouseEvent(
        QMouseEvent.Type.MouseButtonDblClick,
        screen_pos,
        screen_pos,
        Qt.MouseButton.LeftButton,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier
    )
    viewport.mouseDoubleClickEvent(event)

    assert len(clicked_objs) == 1
    assert clicked_objs[0]["id"] == target["id"]

    viewport.close()


def test_raycast_selection_performance_large_model(qapp):
    """Verify 3D spatial raycast selection completes in < 10ms on a 10,000 element model."""
    viewport = Viewport3D()
    viewport.resize(1200, 800)

    # Generate 10,000 mock elements
    mock_objects = []
    for i in range(1, 10001):
        x = (i % 50) * 1000.0 - 25000.0
        y = ((i // 50) % 50) * 1000.0 - 25000.0
        z = (i // 2500) * 3000.0
        mock_objects.append({
            "id": i,
            "name": f"BEAM_{i}",
            "type": "BEAM",
            "profile": "W12X53",
            "material": "A992",
            "class": str(i % 14),
            "cx": x,
            "cy": y,
            "cz": z,
            "dx": 1000.0,
            "dy": 300.0,
            "dz": 300.0,
            "start_point": (x - 500.0, y, z),
            "end_point": (x + 500.0, y, z),
            "faces_3d": []
        })

    viewport.scene_objects = mock_objects
    viewport.spatial_index.build_index(mock_objects)

    # Pick a target element
    target = mock_objects[5000]
    proj = viewport._project_3d_to_2d(target["cx"], target["cy"], target["cz"])
    cx = viewport.width() / 2.0 + viewport.camera_pan_x
    cy = viewport.height() / 2.0 + viewport.camera_pan_y
    screen_pos = QPointF(cx + proj.x() * viewport.zoom_factor, cy + proj.y() * viewport.zoom_factor)

    t0 = time.perf_counter()
    viewport._raycast_select(screen_pos)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    assert viewport.selected_object_id == target["id"]
    # Performance assertion: raycast selection on 10,000 objects must finish in under 10ms!
    assert elapsed_ms < 10.0, f"Raycast took {elapsed_ms:.2f}ms, expected < 10.0ms"

    viewport.close()


def test_fit_work_area_to_selected(qapp):
    """Verify fit_work_area_to_selected centers viewport on target element."""
    viewport = Viewport3D()
    viewport.load_sample_scene()

    target = viewport.scene_objects[0]
    viewport.selected_object_id = target["id"]

    viewport.camera_pan_x = 500.0
    viewport.camera_pan_y = -300.0

    viewport.fit_work_area_to_selected()

    proj = viewport._project_3d_to_2d(target["cx"], target["cy"], target["cz"])
    expected_pan_x = -proj.x() * viewport.zoom_factor
    expected_pan_y = -proj.y() * viewport.zoom_factor

    assert abs(viewport.camera_pan_x - expected_pan_x) < 1e-3
    assert abs(viewport.camera_pan_y - expected_pan_y) < 1e-3
    assert viewport.rotation_point_3d == (target["cx"], target["cy"], target["cz"])

    viewport.close()


def test_delete_selected_object(qapp):
    """Verify delete_selected_object removes element and clears selection."""
    viewport = Viewport3D()
    viewport.load_sample_scene()
    initial_count = len(viewport.scene_objects)

    target = viewport.scene_objects[0]
    viewport.selected_object_id = target["id"]

    viewport.delete_selected_object()

    assert len(viewport.scene_objects) == initial_count - 1
    assert target not in viewport.scene_objects
    assert viewport.selected_object_id is None
    assert viewport.selected_object_ids == []

    viewport.close()
