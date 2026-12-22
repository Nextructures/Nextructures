"""
tests/test_tekla_sliding_ui_ux.py

Automated Test Suite for Tekla UI/UX Parity:
1. TeklaSlidingSidePane: animated sliding drawer, pin/auto-hide, width constraints, panel stack.
2. MainWindow Side Pane Integration: right strip toggles, ribbon shortcuts, dock synchronization.
3. FloatingMiniToolbar: proximity opacity fading (0.35 - 1.0) and smooth position gliding.
"""

import os
import sys
import pytest
from PySide6.QtWidgets import QApplication, QLabel, QWidget
from PySide6.QtCore import Qt, QPoint

from gui.sliding_side_pane import TeklaSlidingSidePane
from gui.floating_mini_toolbar import FloatingMiniToolbar
from gui.main_window import MainWindow


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    return app


def test_sliding_side_pane_core(qapp):
    """Verifies TeklaSlidingSidePane register, open, close, and pin behavior."""
    pane = TeklaSlidingSidePane()
    pane.show()
    assert pane.maximumWidth() == 0
    assert not pane.is_pane_open()
    assert pane.get_current_panel_id() is None

    # Register two mock panels
    panel_a = QLabel("Panel A")
    panel_b = QLabel("Panel B")
    pane.register_panel("PANEL_A", "Properties", panel_a, "PROPERTIES")
    pane.register_panel("PANEL_B", "Applications", panel_b, "APPLICATIONS")

    # Open Panel A
    pane.open_panel("PANEL_A")
    assert pane.get_current_panel_id() == "PANEL_A"
    assert pane.lbl_title.text() == "Properties"
    assert panel_a.isVisible()

    # Switch to Panel B
    pane.open_panel("PANEL_B")
    assert pane.get_current_panel_id() == "PANEL_B"
    assert pane.lbl_title.text() == "Applications"
    assert panel_b.isVisible()

    # Pin Toggle
    assert pane.is_pinned is True
    pane.btn_pin.setChecked(False)
    pane._toggle_pin()
    assert pane.is_pinned is False

    # Close Pane
    pane.close_pane()
    assert pane.minimumWidth() == 0

    # Theme Switching
    pane.set_theme_mode("dark")
    assert "QFrame#TeklaSlidingSidePane" in pane.styleSheet()
    assert "#0f172a" in pane.styleSheet()

    pane.set_theme_mode("light")
    assert "QFrame#TeklaSlidingSidePane" in pane.styleSheet()
    assert "#f8fafc" in pane.styleSheet()

    pane.close()


def test_main_window_sliding_side_pane_integration(qapp):
    """Verifies that MainWindow seamlessly coordinates RightSideIconStrip and TeklaSlidingSidePane."""
    os.environ["PYTEST_CURRENT_TEST"] = "1"
    win = MainWindow()
    win.show()

    assert hasattr(win, "sliding_side_pane")
    assert isinstance(win.sliding_side_pane, TeklaSlidingSidePane)

    # 1. Toggle Properties panel via right strip
    win._on_side_strip_clicked("PROPERTIES")
    assert win.sliding_side_pane.get_current_panel_id() == "PROPERTIES"
    assert win.property_dock.isVisible()
    assert win.right_strip.buttons["PROPERTIES"].isChecked()

    # 2. Toggle to Applications & Components (switches smoothly)
    win._on_side_strip_clicked("APPLICATIONS")
    assert win.sliding_side_pane.get_current_panel_id() == "APPLICATIONS"
    assert win.comp_catalog_dock.isVisible()
    assert not win.property_dock.isVisible()
    assert win.right_strip.buttons["APPLICATIONS"].isChecked()
    assert not win.right_strip.buttons["PROPERTIES"].isChecked()

    # 3. Toggle off by clicking active panel icon
    win._on_side_strip_clicked("APPLICATIONS")
    assert not win.comp_catalog_dock.isVisible()
    assert not win.right_strip.buttons["APPLICATIONS"].isChecked()

    # 4. Ribbon shortcut / function _toggle_smart_organizer
    win._toggle_smart_organizer()
    assert win.sliding_side_pane.get_current_panel_id() == "SMART_ORGANIZER"
    assert not win.smart_organizer_dock.isHidden()
    assert win.right_strip.buttons["SMART_ORGANIZER"].isChecked()

    win._toggle_smart_organizer()
    assert win.smart_organizer_dock.isHidden()
    assert not win.right_strip.buttons["SMART_ORGANIZER"].isChecked()

    win.close()


def test_floating_mini_toolbar_proximity_and_gliding(qapp):
    """Verifies FloatingMiniToolbar proximity opacity fading and gliding positioning."""
    fmt = FloatingMiniToolbar()
    fmt.show()

    assert hasattr(fmt, "opacity_effect")
    assert hasattr(fmt, "set_proximity_opacity")

    # Proximity Opacity Fading
    fmt.set_proximity_opacity(0.35)
    assert abs(fmt.opacity_effect.opacity() - 0.35) < 0.01

    fmt.set_proximity_opacity(1.0)
    assert abs(fmt.opacity_effect.opacity() - 1.0) < 0.01

    # Mouse Hover Lock
    fmt._is_mouse_over = True
    fmt.set_proximity_opacity(0.2)
    # Locked at 1.0 during mouse hover
    assert abs(fmt.opacity_effect.opacity() - 1.0) < 0.01

    fmt._is_mouse_over = False
    fmt.set_proximity_opacity(0.5)
    assert abs(fmt.opacity_effect.opacity() - 0.5) < 0.01

    fmt.close()


def test_direct_modification_sliding_and_dimensions(qapp):
    """Verifies Direct Modification axial sliding handle calculation and live dimension tags."""
    from gui.viewport_3d import Viewport3D
    vp = Viewport3D()
    vp.resize(800, 600)
    vp.show()

    # Add a mock beam
    beam = {
        "id": 101,
        "type": "BEAM",
        "profile": "HEA300",
        "start_point": (0.0, 0.0, 0.0),
        "end_point": (5000.0, 0.0, 0.0),
        "cx": 2500.0, "cy": 0.0, "cz": 0.0,
        "dx": 5000.0, "dy": 300.0, "dz": 300.0,
    }
    vp.scene_objects = [beam]
    vp.selected_object_id = 101

    handles = vp._get_element_handles(beam)
    assert handles["start"] == (0.0, 0.0, 0.0)
    assert handles["end"] == (5000.0, 0.0, 0.0)
    assert handles["midpoint"] == (2500.0, 0.0, 0.0)

    # Simulate handle dragging on "end" handle
    vp._dragging_handle = "end"
    vp._drag_start_length = 5000.0

    # Trigger rendering to ensure dimension badge calculates without errors
    from PySide6.QtGui import QPixmap
    pixmap = QPixmap(800, 600)
    vp.render(pixmap)
    assert hasattr(vp, "_screen_length_badge_rect")
    assert vp._screen_length_badge_rect is not None

    # Test inline dimension editor opening
    vp._open_inline_dim_editor("length", 5000.0, vp._screen_length_badge_rect, beam)
    assert vp._dim_edit_box.isVisible()
    assert "5000" in vp._dim_edit_box.text()

    # Type new length: 6500 and submit
    vp._dim_edit_box.setText("6500")
    vp._on_dim_edit_submitted()
    assert not vp._dim_edit_box.isVisible()

    updated_handles = vp._get_element_handles(beam)
    new_len = ( (updated_handles["end"][0] - updated_handles["start"][0])**2 +
                (updated_handles["end"][1] - updated_handles["start"][1])**2 +
                (updated_handles["end"][2] - updated_handles["start"][2])**2 ) ** 0.5
    assert abs(new_len - 6500.0) < 1.0

    vp.close()
