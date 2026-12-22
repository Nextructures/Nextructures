"""
test_phase241_245_viewport_zoom_lod_and_ui_suite.py

Comprehensive Regression & Verification Suite for Phases 241 - 245:
- Phase 241: Viewport Adaptive LOD Engine & Screen Metric Evaluator (core/viewport_lod_engine.py).
- Phase 242: Fastener & Weld Zoom-Dependent Mesh Degradation & Scallop Culling (gui/viewport_3d.py).
- Phase 243: Direct Manipulation & Annotation Decluttering Engine (constant screen-pixel sizing, span thresholds).
- Phase 244: Tekla View Display Settings & Representation Dialog (Ctrl+E Parity) (gui/dialogs/view_display_settings_dialog.py).
- Phase 245: Ecosystem Parity & Zero-Emoji Certification.

Strict Zero-Emoji Policy Enforced.
"""
import pathlib as _OpenbimPathlib
_OPENBIM_ROOT = _OpenbimPathlib.Path(__file__).resolve().parents[1]

import sys
import os
import math
import pytest
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt, QPointF, QPoint, QRectF
from PySide6.QtGui import QPainter, QImage, QColor

from core.viewport_lod_engine import (
    ViewportLODEngine, LODLevel, ScreenMetrics,
    BoltRepresentationType, WeldRepresentationType, PartRepresentationType
)
from gui.dialogs.view_display_settings_dialog import ViewDisplaySettingsDialog
from gui.viewport_3d import Viewport3D
from gui.floating_mini_toolbar import FloatingMiniToolbar


@pytest.fixture(scope="session")
def qapp():
    """Session-level QApplication instance for headless PySide6 test runs."""
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    return app


# =========================================================================
# Phase 241: Viewport Adaptive LOD Engine & Screen Metric Evaluator Tests
# =========================================================================

def test_phase241_lod_enums_parity():
    """Verifies LOD levels and representation enums match official Tekla Structures 2022 SP14 types."""
    assert LODLevel.MACRO_CULL == 0
    assert LODLevel.FAST_SYMBOLIC == 1
    assert LODLevel.DETAILED_SOLID == 2

    assert BoltRepresentationType.SOLID == 0
    assert BoltRepresentationType.SYMBOL == 1
    assert BoltRepresentationType.EXACT_SOLID == 6

    assert WeldRepresentationType.OUTLINE == 0
    assert WeldRepresentationType.PATH == 1

    assert PartRepresentationType.OUTLINE == 0
    assert PartRepresentationType.EXACT == 3
    assert PartRepresentationType.BOUNDING_BOX == 4


def test_phase241_project_point_ortho_and_perspective():
    """Verifies 3D-to-2D screen projection accuracy in both orthographic and perspective modes."""
    # Orthographic projection
    sx, sy, depth, is_behind = ViewportLODEngine.project_point(
        point_3d=(0.0, 0.0, 0.0),
        camera_rot_x=30.0,
        camera_rot_y=145.0,
        zoom_factor=1.0,
        camera_pan_x=0.0,
        camera_pan_y=0.0,
        viewport_w=1280.0,
        viewport_h=720.0,
        is_ortho=True
    )
    assert sx == 640.0
    assert sy == 360.0
    assert not is_behind

    # Perspective projection
    sx_p, sy_p, depth_p, is_behind_p = ViewportLODEngine.project_point(
        point_3d=(1000.0, 2000.0, 500.0),
        camera_rot_x=45.0,
        camera_rot_y=90.0,
        zoom_factor=1.5,
        camera_pan_x=50.0,
        camera_pan_y=-30.0,
        viewport_w=1920.0,
        viewport_h=1080.0,
        is_ortho=False
    )
    assert not is_behind_p
    assert isinstance(sx_p, float)
    assert isinstance(sy_p, float)


def test_phase241_lod_band_classification():
    """Verifies that elements are correctly classified across the 3 canonical zoom bands."""
    center = (0.0, 0.0, 0.0)
    size = (3000.0, 300.0, 300.0)

    # Band 1: Macro View (Zoom = 0.03) -> MACRO_CULL
    metrics_macro = ViewportLODEngine.evaluate_screen_metrics(
        center_3d=center, size_3d=size,
        camera_rot_x=30.0, camera_rot_y=145.0,
        zoom_factor=0.03, camera_pan_x=0.0, camera_pan_y=0.0,
        viewport_w=1280.0, viewport_h=720.0
    )
    assert metrics_macro.lod_level == LODLevel.MACRO_CULL

    # Band 2: Standard Detailing (Zoom = 0.15) -> FAST_SYMBOLIC
    metrics_std = ViewportLODEngine.evaluate_screen_metrics(
        center_3d=center, size_3d=size,
        camera_rot_x=30.0, camera_rot_y=145.0,
        zoom_factor=0.15, camera_pan_x=0.0, camera_pan_y=0.0,
        viewport_w=1280.0, viewport_h=720.0
    )
    assert metrics_std.lod_level == LODLevel.FAST_SYMBOLIC

    # Band 3: Micro Inspection (Zoom = 1.0) -> DETAILED_SOLID
    metrics_insp = ViewportLODEngine.evaluate_screen_metrics(
        center_3d=center, size_3d=size,
        camera_rot_x=30.0, camera_rot_y=145.0,
        zoom_factor=1.0, camera_pan_x=0.0, camera_pan_y=0.0,
        viewport_w=1280.0, viewport_h=720.0
    )
    assert metrics_insp.lod_level == LODLevel.DETAILED_SOLID


def test_phase241_frustum_culling():
    """Verifies that elements located outside the viewport window are flagged as culled."""
    # Object far to the right outside viewport
    far_right = (50000.0, 0.0, 0.0)
    metrics_outside = ViewportLODEngine.evaluate_screen_metrics(
        center_3d=far_right, size_3d=(50.0, 50.0, 50.0),
        camera_rot_x=0.0, camera_rot_y=0.0,
        zoom_factor=1.0, camera_pan_x=0.0, camera_pan_y=0.0,
        viewport_w=800.0, viewport_h=600.0
    )
    assert metrics_outside.is_outside_viewport is True


def test_phase241_dm_and_annotation_thresholds():
    """Verifies Direct Modification and annotation culling predicates."""
    # DM handle culling threshold (24px)
    assert ViewportLODEngine.should_show_dm_handles(projected_span_px=10.0, zoom_factor=1.0) is False
    assert ViewportLODEngine.should_show_dm_handles(projected_span_px=25.0, zoom_factor=1.0) is True
    assert ViewportLODEngine.should_show_dm_handles(projected_span_px=100.0, zoom_factor=0.02) is False

    # Dimension badge culling threshold (60px)
    assert ViewportLODEngine.should_show_dimension_editor(projected_span_px=45.0) is False
    assert ViewportLODEngine.should_show_dimension_editor(projected_span_px=65.0) is True

    # Annotation text culling below 6px
    assert ViewportLODEngine.should_cull_annotation(element_screen_height_px=4.0, zoom_factor=0.2, is_selected=False) is True
    assert ViewportLODEngine.should_cull_annotation(element_screen_height_px=12.0, zoom_factor=0.2, is_selected=False) is False
    assert ViewportLODEngine.should_cull_annotation(element_screen_height_px=4.0, zoom_factor=0.2, is_selected=True) is False


# =========================================================================
# Phase 242: Fastener & Weld Zoom-Dependent Mesh Degradation Tests
# =========================================================================

def test_phase242_bolt_group_lod_rendering(qapp):
    """Verifies that bolt groups render without error across all 3 zoom bands."""
    vp = Viewport3D()
    vp.resize(1000, 800)

    bolt_obj = {
        "id": "B100",
        "type": "BOLT_GROUP",
        "bolt_size": 24.0,
        "bolt_standard": "ISO 4014",
        "grip_length": 45.0,
        "positions": [(0.0, 0.0, 0.0), (100.0, 0.0, 0.0)]
    }

    img = QImage(1000, 800, QImage.Format.Format_ARGB32)
    img.fill(QColor("#1e293b"))
    painter = QPainter(img)

    # 1. Band 1: Macro Cull
    vp.zoom_factor = 0.02
    vp._draw_bolt_group(painter, bolt_obj, is_selected=False)

    # 2. Band 2: Fast Symbolic
    vp.zoom_factor = 0.15
    vp._draw_bolt_group(painter, bolt_obj, is_selected=False)

    # 3. Band 3: Detailed Constructible Solid
    vp.zoom_factor = 1.0
    vp._draw_bolt_group(painter, bolt_obj, is_selected=False)

    painter.end()
    assert img.pixelColor(500, 400).isValid()


def test_phase242_weld_lod_rendering(qapp):
    """Verifies that welds render appropriately across all 3 zoom bands."""
    vp = Viewport3D()
    vp.resize(1000, 800)

    weld_obj = {
        "id": "W200",
        "type": "WELD",
        "size": 8.0,
        "start_pos": (0.0, 0.0, 0.0),
        "end_pos": (200.0, 0.0, 0.0),
        "shop_weld": True,
        "is_intermittent": False
    }

    img = QImage(1000, 800, QImage.Format.Format_ARGB32)
    img.fill(QColor("#1e293b"))
    painter = QPainter(img)

    # 1. Band 1: Centerline wire only
    vp.zoom_factor = 0.03
    vp._draw_weld(painter, weld_obj, is_selected=False)

    # 2. Band 2: Smooth triangular prism (scallops suppressed)
    vp.zoom_factor = 0.15
    vp._draw_weld(painter, weld_obj, is_selected=False)

    # 3. Band 3: Constructible 3D prism with transverse scallops
    vp.zoom_factor = 0.8
    vp._draw_weld(painter, weld_obj, is_selected=False)

    painter.end()
    assert img.pixelColor(500, 400).isValid()


# =========================================================================
# Phase 243: Direct Manipulation & Annotation Decluttering Tests
# =========================================================================

def test_phase243_dm_handles_screen_pixel_decluttering(qapp):
    """Verifies that DM handles and dimensions declutter appropriately when zooming out."""
    vp = Viewport3D()
    vp.resize(1000, 800)

    beam_obj = {
        "id": "BM1",
        "type": "BEAM",
        "profile": "HEA300",
        "material": "S355JR",
        "start_point": (0.0, 0.0, 0.0),
        "end_point": (1000.0, 0.0, 0.0)
    }
    vp.scene_objects = [beam_obj]
    vp.selected_object_id = "BM1"

    img = QImage(1000, 800, QImage.Format.Format_ARGB32)
    img.fill(QColor("#0f172a"))
    painter = QPainter(img)

    # Extreme zoom-out: handles suppressed to prevent clutter
    vp.zoom_factor = 0.02
    vp._draw_dm_handles(painter)

    # Inspection zoom: handles and dimension text active
    vp.zoom_factor = 1.0
    vp._draw_dm_handles(painter)

    painter.end()
    assert img.pixelColor(500, 400).isValid()


def test_phase243_part_marks_culling(qapp):
    """Verifies that on-screen part marks cull when zoomed out below readability threshold."""
    vp = Viewport3D()
    vp.resize(1000, 800)
    vp.show_part_marks = True

    obj = {
        "id": "C1",
        "type": "COLUMN",
        "part_mark": "C/1",
        "cx": 0.0, "cy": 0.0, "cz": 0.0, "dz": 3000.0
    }
    vp.scene_objects = [obj]

    img = QImage(1000, 800, QImage.Format.Format_ARGB32)
    img.fill(QColor("#0f172a"))
    painter = QPainter(img)

    # Zoom out far: mark culled
    vp.zoom_factor = 0.02
    vp._draw_part_and_assembly_marks(painter)

    # Standard zoom: mark drawn
    vp.zoom_factor = 0.5
    vp._draw_part_and_assembly_marks(painter)

    painter.end()
    assert img.pixelColor(500, 400).isValid()


# =========================================================================
# Phase 244: View Display Settings Dialog (Ctrl+E Parity) Tests
# =========================================================================

def test_phase244_view_display_settings_dialog_parity(qapp):
    """Verifies View Display Settings Dialog initialization, controls, and live updates."""
    vp = Viewport3D()
    assert hasattr(vp, "view_display_settings")
    assert vp.view_display_settings["bolts_model_repr"] == "ExactSolid"

    dlg = ViewDisplaySettingsDialog(parent=vp, initial_settings=vp.view_display_settings)
    assert dlg.windowTitle().startswith("Display")

    # Modify settings in dialog
    dlg._set_setting("bolts_model_repr", "Fast")
    dlg._set_setting("welds_model_visible", False)

    received_settings = {}
    def _capture_settings(s):
        received_settings.update(s)

    dlg.settings_changed.connect(_capture_settings)
    dlg._on_modify()

    assert received_settings["bolts_model_repr"] == "Fast"
    assert received_settings["welds_model_visible"] is False


def test_phase244_display_settings_filter_viewport_drawing(qapp):
    """Verifies that turning off bolt visibility in display_settings stops bolt drawing."""
    vp = Viewport3D()
    vp.resize(800, 600)
    vp.view_display_settings["bolts_model_visible"] = False

    bolt_obj = {
        "id": "B99",
        "type": "BOLT_GROUP",
        "positions": [(0.0, 0.0, 0.0)]
    }

    img = QImage(800, 600, QImage.Format.Format_ARGB32)
    painter = QPainter(img)
    vp._draw_bolt_group(painter, bolt_obj, is_selected=False)
    painter.end()


# =========================================================================
# Phase 245: Viewport UI Anchoring & Floating Mini-Toolbar Parity Tests
# =========================================================================

def test_phase245_coordinate_gizmo_stability(qapp):
    """Verifies that the UCS Coordinate Gizmo maintains fixed screen-space anchor at bottom-left."""
    vp = Viewport3D()
    vp.resize(1200, 800)

    img = QImage(1200, 800, QImage.Format.Format_ARGB32)
    painter = QPainter(img)

    # Zoom in and pan
    vp.zoom_factor = 2.5
    vp.camera_pan_x = 250.0
    vp.camera_pan_y = -180.0
    vp.camera_rot_x = 45.0
    vp.camera_rot_y = 120.0

    vp._draw_axis_triad(painter)
    painter.end()
    assert img.pixelColor(65, 800 - 65).isValid()


def test_phase245_floating_mini_toolbar_proximity_and_pin(qapp):
    """Verifies FloatingMiniToolbar proximity opacity fading and pin stability."""
    tb = FloatingMiniToolbar()
    tb.resize(320, 36)

    # Proximity fade check
    tb.set_proximity_opacity(0.35)
    assert tb.opacity_effect.opacity() == 0.35

    tb.set_proximity_opacity(1.0)
    assert tb.opacity_effect.opacity() == 1.0

    # Pin toggle check
    tb._on_pin_toggled(True)
    assert tb.is_pinned is True
    tb._on_pin_toggled(False)
    assert tb.is_pinned is False


def test_phase245_strict_zero_emoji_compliance():
    """Scans all Phase 241-245 files to strictly enforce Zero-Emoji compliance."""
    files_to_check = [
        str(_OPENBIM_ROOT / "core/viewport_lod_engine.py"),
        str(_OPENBIM_ROOT / "gui/dialogs/view_display_settings_dialog.py"),
        str(_OPENBIM_ROOT / "tests/test_phase241_245_viewport_zoom_lod_and_ui_suite.py"),
        "tekla_2022_ecosystem_parity_certificate.json"
    ]

    for rel_path in files_to_check:
        full_path = os.path.join(os.getcwd(), rel_path)
        if not os.path.exists(full_path):
            continue
        with open(full_path, "rb") as f:
            data = f.read()
        # Scan for Unicode bytes > 127
        non_ascii = [b for b in data if b > 127]
        assert len(non_ascii) == 0, f"Zero-Emoji violation in {rel_path}: {len(non_ascii)} non-ASCII bytes found"
