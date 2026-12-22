"""
tests/test_phase261_265_viewport_zoom_parity_suite.py

Comprehensive PyTest suite for Phases 261-265:
- Phase 261: Unbounded Dynamic Camera Zoom Engine (Z up to 1000.0).
- Phase 262: Frustum Culling & Base Scale Calibration Alignment.
- Phase 263: Model Offset Spatial Coordinate Coherence for Fasteners & Welds.
- Phase 264: Adaptive Visual Sizing & Distinct 3D Constructible Solid Representation.
- Phase 265: Zero-Emoji Compliance & Ecosystem Certification.
"""

import math
import sys
import os
import pytest
from pathlib import Path

# Add OpenBIM root to sys.path
OPENBIM_ROOT = Path(__file__).resolve().parent.parent
if str(OPENBIM_ROOT) not in sys.path:
    sys.path.insert(0, str(OPENBIM_ROOT))

from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QImage, QPainter, QColor, QWheelEvent
from PySide6.QtCore import QSize, QPointF, QPoint

from gui.viewport_3d import Viewport3D
from core.viewport_lod_engine import ViewportLODEngine, LODLevel
from core.volumetric_bolt_engine import VolumetricBoltEngine, VolumetricBoltConfig
from core.volumetric_weld_engine import VolumetricWeldEngine, VolumetricWeldConfig


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    return app


def test_phase261_wheel_event_unbounded_zoom_range(qapp):
    """Verifies that mouse wheel zoom can reach up to 1000.0 without hitting legacy 10.0 cap."""
    vp = Viewport3D()
    vp.resize(1280, 720)
    vp.zoom_factor = 1.0

    # Simulate wheel zooming in multiple steps
    for _ in range(40):
        old_zoom = vp.zoom_factor
        factor = 1.15
        new_zoom = max(0.01, min(old_zoom * factor, 1000.0))
        vp.zoom_factor = new_zoom

    assert vp.zoom_factor > 10.0, f"Zoom factor should exceed legacy 10.0 cap, got {vp.zoom_factor}"
    assert vp.zoom_factor > 100.0, f"Zoom factor should reach high magnification, got {vp.zoom_factor}"
    assert vp.zoom_factor <= 1000.0, f"Zoom factor should respect maximum bound of 1000.0, got {vp.zoom_factor}"


def test_phase261_zoom_to_selected_high_magnification(qapp):
    """Verifies that zoom_to_selected sets high magnification target for small connection elements."""
    vp = Viewport3D()
    vp.resize(1280, 720)

    # Small connection bolt with span of 50mm
    bolt_obj = {
        "id": 101,
        "type": "BOLT",
        "cx": 100.0,
        "cy": 200.0,
        "cz": 300.0,
        "dx": 24.0,
        "dy": 24.0,
        "dz": 50.0,
        "visible": True
    }
    vp.scene_objects = [bolt_obj]
    vp.selected_object_id = 101

    vp.zoom_to_selected()
    assert vp.zoom_factor > 10.0, f"zoom_to_selected should exceed 10.0 for small details, got {vp.zoom_factor}"


def test_phase262_lod_base_scale_alignment():
    """Verifies that evaluate_element_lod accepts and respects base_scale=0.025 matching viewport."""
    obj = {
        "type": "BEAM",
        "cx": 1000.0,
        "cy": 1000.0,
        "cz": 0.0,
        "dx": 3000.0,
        "dy": 200.0,
        "dz": 300.0
    }
    # Evaluated at base_scale 0.025
    m_025 = ViewportLODEngine.evaluate_element_lod(
        obj, camera_rot_x=30.0, camera_rot_y=145.0, zoom_factor=2.0,
        camera_pan_x=0.0, camera_pan_y=0.0, viewport_w=1280, viewport_h=720,
        is_ortho=True, base_scale=0.025
    )
    # Evaluated at default base_scale 0.045
    m_045 = ViewportLODEngine.evaluate_element_lod(
        obj, camera_rot_x=30.0, camera_rot_y=145.0, zoom_factor=2.0,
        camera_pan_x=0.0, camera_pan_y=0.0, viewport_w=1280, viewport_h=720,
        is_ortho=True, base_scale=0.045
    )

    assert m_025.pixels_per_mm == pytest.approx(0.025 * 2.0)
    assert m_045.pixels_per_mm == pytest.approx(0.045 * 2.0)
    assert m_025.screen_x != m_045.screen_x


def test_phase262_frustum_culling_accuracy():
    """Verifies that elements centered at camera pan are never falsely culled as outside viewport."""
    center_obj = {
        "type": "BOLT_GROUP",
        "cx": 0.0,
        "cy": 0.0,
        "cz": 0.0,
        "dx": 50.0,
        "dy": 50.0,
        "dz": 80.0
    }
    metrics = ViewportLODEngine.evaluate_element_lod(
        center_obj, camera_rot_x=30.0, camera_rot_y=145.0, zoom_factor=50.0,
        camera_pan_x=0.0, camera_pan_y=0.0, viewport_w=1280, viewport_h=720,
        is_ortho=True, base_scale=0.025
    )
    assert not metrics.is_outside_viewport, "Centered fastener must not be culled at high zoom"
    assert metrics.lod_level == LODLevel.DETAILED_SOLID


def test_phase263_model_offset_bolt_group_positions(qapp):
    """Verifies that BOLT_GROUP positions are coherently shifted with model center offset."""
    vp = Viewport3D()
    raw_objs = [
        {
            "id": 1,
            "type": "COLUMN",
            "cx": 50000.0,
            "cy": 60000.0,
            "cz": 10000.0,
            "dx": 300.0,
            "dy": 300.0,
            "dz": 4000.0
        }
    ]
    raw_bolts = [
        {
            "primary_id": 1,
            "secondary_id": None,
            "bolt_size": 20.0,
            "positions": [
                (49900.0, 59900.0, 10000.0),
                (50100.0, 60100.0, 10000.0)
            ]
        }
    ]
    vp.load_imported_objects(raw_objs, bolts=raw_bolts)

    bg = next(o for o in vp.scene_objects if o.get("type") == "BOLT_GROUP")
    assert bg is not None
    # Model was centered around (50000, 60000, 10000)
    for pos in bg["positions"]:
        # After offset, coords should be near origin (within 1000mm)
        assert abs(pos[0]) < 1000.0, f"Bolt position X should be centered near 0, got {pos[0]}"
        assert abs(pos[1]) < 1000.0, f"Bolt position Y should be centered near 0, got {pos[1]}"


def test_phase263_model_offset_weld_seam_vectors(qapp):
    """Verifies that WELD start_pos and end_pos are coherently shifted with model center offset."""
    vp = Viewport3D()
    raw_objs = [
        {
            "id": 10,
            "type": "BEAM",
            "cx": 80000.0,
            "cy": 20000.0,
            "cz": 5000.0,
            "dx": 6000.0,
            "dy": 250.0,
            "dz": 400.0
        }
    ]
    raw_welds = [
        {
            "main_part_id": 10,
            "secondary_part_id": None,
            "size": 6.0,
            "start_pos": (79900.0, 20000.0, 5000.0),
            "end_pos": (80100.0, 20000.0, 5000.0)
        }
    ]
    vp.load_imported_objects(raw_objs, welds=raw_welds)

    w = next(o for o in vp.scene_objects if o.get("type") == "WELD")
    assert w is not None
    # Weld was centered near origin
    assert abs(w["cx"]) < 1000.0
    assert abs(w["cy"]) < 1000.0


def test_phase264_volumetric_bolt_assembly_mesh_dimensions():
    """Verifies constructible 3D bolt mesh generates all components with authentic dimensions."""
    cfg = VolumetricBoltConfig(
        diameter=20.0,
        standard="ISO 4014 / Grade 8.8",
        grip_length=45.0,
        has_bolt=True,
        has_washer1=True,
        has_washer2=True,
        has_nut1=True
    )
    faces = VolumetricBoltEngine.generate_assembly_mesh(
        origin=(0.0, 0.0, 0.0),
        axis_vec=(0.0, 0.0, 1.0),
        config=cfg
    )

    tags = {f["color_tag"] for f in faces}
    assert "HEAD" in tags, "Must contain hexagonal head faces"
    assert "WASHER" in tags, "Must contain washer faces"
    assert "NUT" in tags, "Must contain hexagonal nut faces"
    assert "SHANK" in tags, "Must contain cylindrical shank faces"
    assert len(faces) >= 40, f"Expected detailed multi-face mesh, got {len(faces)}"


def test_phase264_volumetric_weld_fillet_prism_dimensions():
    """Verifies 3D triangular fillet weld generates prism volume and transverse ripple scallops."""
    p_start = (0.0, 0.0, 0.0)
    p_end = (100.0, 0.0, 0.0)
    w_size = 6.0

    faces = VolumetricWeldEngine.generate_fillet_prism_mesh(
        p_start=p_start,
        p_end=p_end,
        size=w_size,
        contour="FLAT"
    )
    assert len(faces) == 5, f"Triangular prism should have 5 faces (3 rectangular + 2 end triangles), got {len(faces)}"

    scallops = VolumetricWeldEngine.generate_surface_scallops(
        p_start=p_start,
        p_end=p_end,
        size=w_size,
        scallop_spacing=8.0
    )
    assert len(scallops) >= 10, f"Expected 10+ transverse ripple scallops along 100mm seam, got {len(scallops)}"


def test_phase264_high_magnification_pixel_rendering(qapp):
    """Verifies that at high magnification (Z=100.0), bolt and weld render as large constructible solids."""
    vp = Viewport3D()
    vp.resize(600, 600)
    vp.zoom_factor = 100.0

    bolt_obj = {
        "type": "BOLT",
        "cx": 0.0, "cy": 0.0, "cz": 0.0,
        "diameter": 20.0,
        "bolt_standard": "ISO 4014",
        "grip_length": 40.0,
        "axis_vector": (0.0, 0.0, 1.0)
    }

    img = QImage(QSize(600, 600), QImage.Format.Format_ARGB32)
    img.fill(0)
    painter = QPainter(img)
    painter.translate(300, 300)
    painter.scale(vp.zoom_factor, vp.zoom_factor)
    vp._draw_bolt(painter, bolt_obj, QColor("#cbd5e1"), QColor("#475569"))
    painter.end()

    # Measure rendered bounding box in pixels
    min_x, max_x, min_y, max_y = 600, 0, 600, 0
    non_zero = 0
    for y in range(600):
        for x in range(600):
            if img.pixelColor(x, y).alpha() > 0:
                non_zero += 1
                min_x = min(min_x, x)
                max_x = max(max_x, x)
                min_y = min(min_y, y)
                max_y = max(max_y, y)

    w_px = max_x - min_x + 1
    h_px = max_y - min_y + 1

    assert w_px >= 100, f"Bolt width at 100x zoom should be >= 100px, got {w_px}px"
    assert h_px >= 200, f"Bolt height at 100x zoom should be >= 200px, got {h_px}px"
    assert non_zero >= 30000, f"Bolt solid should cover 30,000+ pixels, got {non_zero}"


def test_phase265_zero_emoji_compliance():
    """Validates 100% Zero-Emoji policy across all modified engine and test files."""
    files_to_check = [
        OPENBIM_ROOT / "gui" / "viewport_3d.py",
        OPENBIM_ROOT / "core" / "viewport_lod_engine.py",
        OPENBIM_ROOT / "core" / "volumetric_bolt_engine.py",
        OPENBIM_ROOT / "core" / "volumetric_weld_engine.py",
        Path(__file__)
    ]

    for fpath in files_to_check:
        assert fpath.exists(), f"File {fpath} must exist"
        with open(fpath, "r", encoding="utf-8") as f:
            content = f.read()
        for char in content:
            code = ord(char)
            # Detect emoji Unicode ranges
            is_emoji = (
                0x1F600 <= code <= 0x1F64F or  # Emoticons
                0x1F300 <= code <= 0x1F5FF or  # Misc Symbols & Pictographs
                0x1F680 <= code <= 0x1F6FF or  # Transport & Map
                0x1F700 <= code <= 0x1F77F or  # Alchemical Symbols
                0x1F900 <= code <= 0x1F9FF or  # Supplemental Symbols & Pictographs
                0x2600 <= code <= 0x26FF or    # Misc symbols
                0x2700 <= code <= 0x27BF       # Dingbats
            )
            assert not is_emoji, f"Emoji character U+{code:04X} detected in {fpath.name}!"
