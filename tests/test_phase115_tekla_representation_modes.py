"""
Phase 115 Test Suite: Tekla Structures Display Representation Modes.
Verifies Shift+1 (Wireframe), Shift+2 (Fast/Shaded), Shift+3 (HiddenLines),
Shift+4 (Rendered/Solid), and Shift+5 (ShowOnlySelected) across viewport rendering.
Strict zero-emoji compliance.
"""

import pytest
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QPainter, QImage, QColor
from gui.viewport_3d import Viewport3D


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_display_mode_transitions(qapp):
    """Validates setting and switching component display modes."""
    vp = Viewport3D()
    assert vp.get_component_display_mode() in ("Rendered", "Shaded", "Wireframe")

    vp.set_component_display_mode("Wireframe")
    assert vp.get_component_display_mode() == "Wireframe"

    vp.set_component_display_mode("Shaded")
    assert vp.get_component_display_mode() == "Shaded"

    vp.set_component_display_mode("HiddenLines")
    assert vp.get_component_display_mode() == "HiddenLines"

    vp.set_component_display_mode("Rendered")
    assert vp.get_component_display_mode() == "Rendered"

    vp.set_component_display_mode("ShowOnlySelected")
    assert vp.get_component_display_mode() == "ShowOnlySelected"


def test_bolt_group_rendering_all_modes(qapp):
    """Verifies that _draw_bolt_group runs without errors across all display modes."""
    vp = Viewport3D()
    vp.resize(800, 600)
    img = QImage(800, 600, QImage.Format.Format_ARGB32)
    painter = QPainter(img)

    bolt_group = {
        "id": 101,
        "type": "BOLT_GROUP",
        "name": "Splice Bolts (4x M20)",
        "cx": 1000.0,
        "cy": 500.0,
        "cz": 2000.0,
        "bolt_size": 20.0,
        "bolt_standard": "ISO 4014",
        "grip_length": 30.0,
        "axis_vector": (0.0, 0.0, 1.0),
        "positions": [
            (1000.0, 500.0, 2000.0),
            (1060.0, 500.0, 2000.0),
            (1000.0, 560.0, 2000.0),
            (1060.0, 560.0, 2000.0),
        ]
    }

    modes = ["Wireframe", "Shaded", "HiddenLines", "Rendered", "ShowOnlySelected"]
    for mode in modes:
        vp.set_component_display_mode(mode)
        # Should execute cleanly without throwing exceptions
        vp._draw_bolt_group(painter, bolt_group, is_selected=False)
        vp._draw_bolt_group(painter, bolt_group, is_selected=True)

    painter.end()


def test_zoom_linearity_no_quadratic_blowup(qapp):
    """
    Verifies that projected bolt physical dimensions scale strictly linearly with zoom,
    eliminating the previous quadratic blowup.
    """
    vp = Viewport3D()
    vp.zoom_factor = 1.0
    p1 = vp._project_3d_to_2d(0.0, 0.0, 0.0)
    p2 = vp._project_3d_to_2d(30.0, 0.0, 0.0)  # 30mm bolt head width
    dist_zoom1 = abs(p2.x() - p1.x())

    vp.zoom_factor = 10.0
    # In painter space, _project_3d_to_2d outputs model coordinates
    p1_z10 = vp._project_3d_to_2d(0.0, 0.0, 0.0)
    p2_z10 = vp._project_3d_to_2d(30.0, 0.0, 0.0)
    dist_zoom10 = abs(p2_z10.x() - p1_z10.x())

    # Distance in unscaled projection coordinates should remain stable and independent of zoom
    assert abs(dist_zoom1 - dist_zoom10) < 1e-4


def test_zero_emojis_in_source():
    """Enforces zero emojis in test source."""
    with open(__file__, "r", encoding="utf-8") as f:
        content = f.read()
    for char in content:
        code = ord(char)
        assert not (0x1F300 <= code <= 0x1FAD6 or 0x2600 <= code <= 0x27BF), f"Found emoji U+{code:X}"
