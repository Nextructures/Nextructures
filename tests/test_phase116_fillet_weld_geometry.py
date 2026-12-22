"""
Phase 116 Test Suite: 3D Constructible Fillet Weld Beads & Scaled Annotations.
Verifies triangular fillet weld prism mesh generation, shop/site color parity,
and clutter-free adaptive AWS/ISO weld annotation gating.
Strict zero-emoji compliance.
"""

import math
import pytest
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QPainter, QImage
from core.weld_geometry import WeldGeometryEngine
from gui.viewport_3d import Viewport3D


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_fillet_weld_mesh_structure():
    """Validates that generate_fillet_weld_mesh outputs exactly 5 prism faces."""
    p_start = (0.0, 0.0, 0.0)
    p_end = (200.0, 0.0, 0.0)
    faces = WeldGeometryEngine.generate_fillet_weld_mesh(p_start, p_end, size=8.0, is_shop_weld=True)

    assert len(faces) == 5
    face_names = {f["name"] for f in faces}
    assert "WELD_FACE" in face_names
    assert "LEG1_FACE" in face_names
    assert "LEG2_FACE" in face_names
    assert "START_CAP" in face_names
    assert "END_CAP" in face_names


def test_weld_colors_and_standards():
    """Validates authentic Tekla colors for shop vs field welds."""
    shop_fill, shop_border = WeldGeometryEngine.get_default_weld_colors(is_shop_weld=True)
    site_fill, site_border = WeldGeometryEngine.get_default_weld_colors(is_shop_weld=False)

    assert "00bcd4" in shop_fill.lower()  # Cyan
    assert "f59e0b" in site_fill.lower()  # Amber / Yellow


def test_annotation_suppression_gating():
    """Validates that annotations are suppressed when zoomed out or unselected to avoid clutter."""
    # Far zoom (< 0.20) should never render annotations
    assert not WeldGeometryEngine.should_render_annotation(is_selected=False, is_hovered=False, zoom_factor=0.10)
    assert not WeldGeometryEngine.should_render_annotation(is_selected=True, is_hovered=False, zoom_factor=0.10)

    # Moderate zoom, unselected: should suppress by default
    assert not WeldGeometryEngine.should_render_annotation(is_selected=False, is_hovered=False, zoom_factor=0.35, show_all_annotations=False)

    # Selected or hovered at readable zoom: should render
    assert WeldGeometryEngine.should_render_annotation(is_selected=True, is_hovered=False, zoom_factor=0.35)
    assert WeldGeometryEngine.should_render_annotation(is_selected=False, is_hovered=True, zoom_factor=0.35)


def test_weld_rendering_in_viewport(qapp):
    """Verifies that _draw_weld and _draw_weld_symbols execute cleanly in Viewport3D."""
    vp = Viewport3D()
    vp.resize(800, 600)
    img = QImage(800, 600, QImage.Format.Format_ARGB32)
    painter = QPainter(img)

    weld_obj = {
        "id": 201,
        "type": "WELD",
        "name": "Beam Flange Fillet Weld",
        "cx": 500.0,
        "cy": 200.0,
        "cz": 1000.0,
        "size": 6.0,
        "shop_weld": True,
        "is_shop_weld": True,
        "weld_type": "FILLET",
        "start_pos": (400.0, 200.0, 1000.0),
        "end_pos": (600.0, 200.0, 1000.0),
    }
    vp.scene_objects = [weld_obj]

    # Draw unselected
    vp._draw_weld(painter, weld_obj, is_selected=False)
    vp._draw_weld_symbols(painter)

    # Draw selected
    vp._draw_weld(painter, weld_obj, is_selected=True)
    vp.selected_object_id = 201
    vp._draw_weld_symbols(painter)

    painter.end()


def test_zero_emojis_in_source():
    """Enforces zero emojis in core/weld_geometry.py and test."""
    for path in ["core/weld_geometry.py", __file__]:
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()
        for char in content:
            code = ord(char)
            assert not (0x1F300 <= code <= 0x1FAD6 or 0x2600 <= code <= 0x27BF), f"Found emoji U+{code:X} in {path}"
