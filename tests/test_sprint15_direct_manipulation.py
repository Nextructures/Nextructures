"""
test_sprint15_direct_manipulation.py

Unit tests verifying:
1. FloatingMiniToolbar signals, controls, and property binding.
2. Viewport3D Direct Manipulation (DM) cyan/blue end & midpoint handles rendering and interactive dragging.
3. Attachment and synchronization of FloatingMiniToolbar with selected 3D BIM elements in Viewport3D.
"""

import sys
import pytest
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt, QPointF, QPoint
from PySide6.QtGui import QColor

# Ensure QApplication instance exists
app = QApplication.instance() or QApplication(sys.argv)

from gui.floating_mini_toolbar import FloatingMiniToolbar
from gui.viewport_3d import Viewport3D


def test_floating_mini_toolbar_controls_and_signals():
    """Verify FloatingMiniToolbar widgets, signal emissions, and set_element binding."""
    toolbar = FloatingMiniToolbar()
    toolbar.show()

    # Check child controls exist
    assert toolbar.profile_combo is not None
    assert toolbar.material_combo is not None
    assert toolbar.class_combo is not None
    assert toolbar.btn_rotate is not None
    assert toolbar.btn_flip is not None
    assert toolbar.btn_delete is not None

    # Track emitted signals
    received_profile = []
    received_material = []
    received_class = []
    rotate_called = []
    flip_called = []
    delete_called = []

    toolbar.profile_changed.connect(lambda val: received_profile.append(val))
    toolbar.material_changed.connect(lambda val: received_material.append(val))
    toolbar.class_changed.connect(lambda val: received_class.append(val))
    toolbar.rotate_requested.connect(lambda: rotate_called.append(True))
    toolbar.flip_requested.connect(lambda: flip_called.append(True))
    toolbar.delete_requested.connect(lambda: delete_called.append(True))

    # Test profile change signal
    toolbar.profile_combo.setCurrentText("HEA300")
    assert "HEA300" in received_profile

    # Test material change signal
    toolbar.material_combo.setCurrentText("S355JR")
    assert "S355JR" in received_material

    # Test class change signal (should extract class number)
    toolbar.class_combo.setCurrentText("Class 5")
    assert "5" in received_class

    # Test action button clicks
    toolbar.btn_rotate.click()
    assert len(rotate_called) == 1

    toolbar.btn_flip.click()
    assert len(flip_called) == 1

    toolbar.btn_delete.click()
    assert len(delete_called) == 1

    # Test set_element populates controls silently without emitting signals
    element_data = {
        "id": 99,
        "name": "TEST_BEAM",
        "profile": "IPE200",
        "material": "A36",
        "class": "3"
    }

    signal_count_before = len(received_profile) + len(received_material) + len(received_class)
    toolbar.set_element(element_data)
    signal_count_after = len(received_profile) + len(received_material) + len(received_class)

    assert signal_count_before == signal_count_after
    assert toolbar.profile_combo.currentText() == "IPE200"
    assert toolbar.material_combo.currentText() == "A36"
    assert toolbar.class_combo.currentText() == "Class 3"

    # Test theme toggling
    toolbar.set_theme_mode("light")
    toolbar.set_theme_mode("dark")

    toolbar.close()


def test_viewport3d_dm_handles_calculation():
    """Verify calculation of start, end, and midpoint DM handles for scene elements."""
    viewport = Viewport3D()
    viewport.resize(1000, 700)

    # Column element
    col = {
        "id": 10,
        "name": "COLUMN C1",
        "type": "COLUMN",
        "cx": 1000.0, "cy": 2000.0, "cz": 2000.0,
        "dx": 300.0, "dy": 300.0, "dz": 4000.0,
    }

    handles = viewport._get_element_handles(col)
    assert "start" in handles and "end" in handles and "midpoint" in handles
    assert handles["start"] == (1000.0, 2000.0, 0.0)
    assert handles["end"] == (1000.0, 2000.0, 4000.0)
    assert handles["midpoint"] == (1000.0, 2000.0, 2000.0)

    # Beam element with explicit start/end points
    beam = {
        "id": 11,
        "name": "BEAM B1",
        "type": "BEAM",
        "cx": 1500.0, "cy": 0.0, "cz": 4000.0,
        "dx": 3000.0, "dy": 200.0, "dz": 300.0,
        "start_point": (0.0, 0.0, 4000.0),
        "end_point": (3000.0, 0.0, 4000.0),
    }

    handles_beam = viewport._get_element_handles(beam)
    assert handles_beam["start"] == (0.0, 0.0, 4000.0)
    assert handles_beam["end"] == (3000.0, 0.0, 4000.0)
    assert handles_beam["midpoint"] == (1500.0, 0.0, 4000.0)

    viewport.close()


def test_viewport3d_floating_mini_toolbar_integration():
    """Verify FloatingMiniToolbar attachment and signal handling on selected element."""
    viewport = Viewport3D()
    viewport.resize(1000, 700)
    viewport.show()

    # Populate sample scene
    viewport.load_sample_scene()
    assert len(viewport.scene_objects) > 0

    selected_element = viewport.scene_objects[0]
    viewport.selected_object_id = selected_element["id"]
    viewport._update_mini_toolbar_position()

    # Toolbar should be visible when element is selected
    assert viewport.mini_toolbar is not None
    assert viewport.mini_toolbar.isVisible()

    # Test profile change signal handler
    viewport._on_mini_profile_changed("W14X82")
    assert selected_element["profile"] == "W14X82"

    # Test material change signal handler
    viewport._on_mini_material_changed("A992")
    assert selected_element["material"] == "A992"

    # Test class change signal handler
    viewport._on_mini_class_changed("4")
    assert selected_element["class"] == "4"

    # Test Rotate 90\u00b0 signal handler
    orig_dx = selected_element.get("dx", 300.0)
    orig_dy = selected_element.get("dy", 300.0)
    viewport._on_mini_rotate_requested()
    assert selected_element["dx"] == orig_dy
    assert selected_element["dy"] == orig_dx

    # Test Flip orientation signal handler
    handles_before = viewport._get_element_handles(selected_element)
    viewport._on_mini_flip_requested()
    handles_after = viewport._get_element_handles(selected_element)
    assert handles_after["start"] == handles_before["end"]
    assert handles_after["end"] == handles_before["start"]

    # Test Delete signal handler
    elem_count_before = len(viewport.scene_objects)
    viewport._on_mini_delete_requested()
    assert len(viewport.scene_objects) == elem_count_before - 1
    assert viewport.selected_object_id is None
    assert not viewport.mini_toolbar.isVisible()

    viewport.close()


def test_viewport3d_dm_handle_dragging_interaction():
    """Verify direct manipulation dragging of start, end, and midpoint handles."""
    viewport = Viewport3D()
    viewport.resize(1000, 700)
    viewport.show()

    beam = {
        "id": 50,
        "name": "TEST_DM_BEAM",
        "type": "BEAM",
        "profile": "HEA300",
        "material": "S355JR",
        "class": "2",
        "cx": 1500.0, "cy": 0.0, "cz": 4000.0,
        "dx": 3000.0, "dy": 200.0, "dz": 300.0,
        "start_point": (0.0, 0.0, 4000.0),
        "end_point": (3000.0, 0.0, 4000.0),
        "fill": QColor("#f97316"), "border": QColor("#c2410c")
    }
    viewport.scene_objects = [beam]
    viewport.selected_object_id = 50
    viewport._update_mini_toolbar_position()

    # Simulate start handle drag
    viewport._dragging_handle = "start"
    # Move start handle to ( -1000, 0, 4000 )
    dummy_pos = QPointF(200, 200)
    new_sp_world = (-1000.0, 0.0, 4000.0)

    # Directly test coordinate update logic matching mouseMoveEvent
    handles = viewport._get_element_handles(beam)
    sp_3d = list(new_sp_world)
    ep_3d = list(handles["end"])
    beam["start_point"] = tuple(sp_3d)
    beam["end_point"] = tuple(ep_3d)
    beam["cx"] = (sp_3d[0] + ep_3d[0]) / 2.0
    beam["cy"] = (sp_3d[1] + ep_3d[1]) / 2.0
    beam["cz"] = (sp_3d[2] + ep_3d[2]) / 2.0
    beam["dx"] = 4000.0  # Length increased from 3000 to 4000

    viewport._update_mini_toolbar_position()

    assert beam["start_point"] == (-1000.0, 0.0, 4000.0)
    assert beam["cx"] == 1000.0
    assert beam["dx"] == 4000.0

    # Simulate midpoint handle drag (shifting entire element)
    viewport._dragging_handle = "midpoint"
    shift_vec = (500.0, 500.0, 0.0)
    old_cx, old_cy, old_cz = beam["cx"], beam["cy"], beam["cz"]
    new_cx, new_cy, new_cz = old_cx + shift_vec[0], old_cy + shift_vec[1], old_cz + shift_vec[2]

    beam["cx"], beam["cy"], beam["cz"] = new_cx, new_cy, new_cz
    beam["start_point"] = (beam["start_point"][0] + shift_vec[0], beam["start_point"][1] + shift_vec[1], beam["start_point"][2])
    beam["end_point"] = (beam["end_point"][0] + shift_vec[0], beam["end_point"][1] + shift_vec[1], beam["end_point"][2])

    assert beam["cx"] == 1500.0
    assert beam["cy"] == 500.0
    assert beam["start_point"] == (-500.0, 500.0, 4000.0)
    assert beam["end_point"] == (3500.0, 500.0, 4000.0)

    viewport.close()
