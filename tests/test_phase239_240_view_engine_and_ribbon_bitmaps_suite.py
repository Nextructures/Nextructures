"""
test_phase239_240_view_engine_and_ribbon_bitmaps_suite.py

Comprehensive Certification Suite for:
1. Tekla Structures 2022 View & ViewHandler Architecture (core/view_engine.py).
2. Viewport3D View Synchronization & Visibility Settings.
3. Expanded Authentic Bitmaps Catalog across Ribbon Tools.
4. Strict Zero-Emoji Policy Enforcement.

Zero-Emoji Enforced.
"""

import os
import sys
import pytest

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QIcon, QColor, QPixmap
from PySide6.QtCore import Qt

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from core.view_engine import (
    ViewHandler, TeklaView, CoordinateSystem, AABB,
    ViewProjectionType, ViewRenderingType, ViewVisibilitySettings, DisplayType
)
from gui.viewport_3d import Viewport3D
from gui.ribbon_icons import RibbonIconPainter


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_view_engine_architecture():
    """Verifies Tekla.Structures.Model.UI.View and ViewHandler programmatic parity."""
    ViewHandler.reset()
    all_views = ViewHandler.get_all_views()
    assert len(all_views) >= 1
    default_v = ViewHandler.get_current_view()
    assert default_v is not None
    assert default_v.name == "Standard 3D View"
    assert default_v.is_visible is True
    assert default_v.is_permanent is True

    # Test Create View
    new_v = ViewHandler.create_view(
        name="Grid A Elevation",
        view_depth_up=1000.0,
        view_depth_down=1000.0,
        projection=ViewProjectionType.ORTHOGONAL
    )
    assert new_v.name == "Grid A Elevation"
    assert new_v.view_depth_up == 1000.0
    assert len(ViewHandler.get_all_views()) == 2

    # Test Show / Hide
    ViewHandler.hide_view(new_v)
    assert new_v.is_visible is False
    assert len(ViewHandler.get_visible_views()) == 1
    ViewHandler.show_view(new_v)
    assert new_v.is_visible is True
    assert ViewHandler.get_current_view().identifier == new_v.identifier

    # Test AABB & Zoom
    box = AABB(min_point=(-2000.0, -1000.0, 0.0), max_point=(8000.0, 5000.0, 4000.0))
    assert box.dx == 10000.0
    assert box.dy == 6000.0
    assert box.dz == 4000.0
    ViewHandler.zoom_to_bounding_box(new_v, box)
    assert new_v.work_area.min_point[0] < -2000.0
    assert new_v.work_area.max_point[0] > 8000.0


def test_viewport_view_synchronization(qapp):
    """Verifies Viewport3D synchronization with TeklaView and ViewHandler."""
    vp = Viewport3D()
    vp.resize(800, 600)

    # 1. Get active Tekla view
    active_v = vp.get_active_tekla_view()
    assert active_v is not None
    assert isinstance(active_v, TeklaView)

    # 2. Apply a new view
    custom_v = TeklaView(
        identifier=99,
        name="Iso Southeast",
        camera_pan=(120.0, -80.0),
        camera_rotation=(60.0, 45.0),
        zoom_factor=0.85,
        view_rendering=ViewRenderingType.WIREFRAME
    )
    vp.apply_tekla_view(custom_v)
    assert vp.camera_pan_x == 120.0
    assert vp.camera_pan_y == -80.0
    assert vp.camera_rot_x == 60.0
    assert vp.camera_rot_y == 45.0
    assert vp.zoom_factor == 0.85
    assert vp.display_mode == "Wireframe"

    # 3. View Visibility Settings
    settings = vp.get_view_visibility_settings()
    assert isinstance(settings, ViewVisibilitySettings)
    assert settings.parts is True
    assert settings.bolts is True
    settings.grids = False
    vp.apply_view_visibility_settings(settings)
    assert vp.show_grids is False

    # 4. Work Area Fitting
    vp.scene_objects = [
        {"id": 1, "type": "COLUMN", "cx": 0.0, "cy": 0.0, "cz": 2000.0, "dx": 400.0, "dy": 400.0, "dz": 4000.0},
        {"id": 2, "type": "BEAM", "cx": 3000.0, "cy": 0.0, "cz": 4000.0, "dx": 6000.0, "dy": 200.0, "dz": 400.0}
    ]
    vp.fit_work_area_to_entire_model()
    updated_v = vp.get_active_tekla_view()
    assert updated_v.work_area.min_point[0] < 0.0
    assert updated_v.work_area.max_point[0] > 3000.0


def test_expanded_authentic_bitmaps_ribbon_coverage(qapp):
    """Verifies that newly bridged authentic Tekla 2022 bitmaps load without error."""
    RibbonIconPainter.USE_AUTHENTIC_BITMAPS = True

    sample_tools = [
        # View Tools
        "view list", "new view", "clip plane", "work area", "redraw", "work plane",
        # Edit & Transforms
        "cut/fit", "b-rep cut", "copy special", "move special", "move/copy",
        # Macros & Connections
        "applications & components", "connections", "custom component",
        # Inquire & Quality
        "clash check", "inquire", "measure", "organizer",
        # Drawings & Output
        "document manager", "create ga drawing", "create fabrication drawing", "reports",
        # Numbering
        "perform numbering", "numbering settings",
        # Fasteners & Rebar
        "bar group", "rebar coupler", "slab/wall", "foundation", "embed plate"
    ]

    for tool in sample_tools:
        icon = RibbonIconPainter.get_icon(tool)
        assert isinstance(icon, QIcon), f"Expected QIcon for {tool}"
        assert not icon.isNull(), f"Icon for {tool} must not be null"
        sizes = [s.width() for s in icon.availableSizes()]
        assert len(sizes) > 0, f"Icon for {tool} must have valid sizes"


def test_zero_emojis_in_phase239_240_sources():
    """Strict verification of zero emojis across all newly touched files."""
    files_to_check = [
        os.path.join(os.path.dirname(__file__), "..", "core", "view_engine.py"),
        os.path.join(os.path.dirname(__file__), "..", "gui", "ribbon_icons.py"),
        os.path.join(os.path.dirname(__file__), "..", "gui", "viewport_3d.py"),
        __file__
    ]

    emoji_ranges = [
        (0x1F600, 0x1F64F),
        (0x1F300, 0x1F5FF),
        (0x1F680, 0x1F6FF),
        (0x1F700, 0x1F77F),
        (0x1F780, 0x1F7FF),
        (0x1F800, 0x1F8FF),
        (0x1F900, 0x1F9FF),
        (0x1FA00, 0x1FA6F),
        (0x1FA70, 0x1FAFF),
        (0x2600, 0x26FF),
        (0x2700, 0x27BF),
    ]

    for filepath in files_to_check:
        with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
            for lno, line in enumerate(f, 1):
                for char in line:
                    cp = ord(char)
                    for start, end in emoji_ranges:
                        assert not (start <= cp <= end), (
                            f"Emoji found in {filepath}:{lno}: character {char} (code {hex(cp)})"
                        )
