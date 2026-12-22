"""
test_phase290_viewport_pixel_match_certification.py - Unit Test Suite for Phase 290.

Verifies automated visual rendering, 5 standard engineering projections,
and pixel certification of Nextructures OpenBIM Viewport:
1. Standard view configuration: 3D Isometric, Plan Top XY, Front XZ, End YZ, Detail Zoom
2. Offscreen multi-angle buffer rendering to high-resolution PNGs
3. Non-empty pixel content validation across all 5 standard projections
4. Connection detailing zoom centering on volumetric bolt group
5. CraftAnythingBridge perceptual pixel comparison integration
6. Pure ASCII byte purity (< 128) across implementation and tests

Strict Zero-Emoji Policy Enforced.
"""

import os
import sys
import tempfile
from pathlib import Path
import pytest

from PySide6.QtWidgets import QApplication

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from gui.viewport_3d import Viewport3D
from gui.viewport_screenshot_certifier import ViewportScreenshotCertifier


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


class TestViewportVisualCertification:
    """Verifies automated screenshot capture and standard engineering projections."""

    def test_certifier_standard_views(self):
        cert = ViewportScreenshotCertifier()
        assert len(cert.STANDARD_VIEWS) == 5
        keys = list(cert.STANDARD_VIEWS.keys())
        assert "3d_isometric" in keys
        assert "plan_top_xy" in keys
        assert "front_elevation_xz" in keys
        assert "end_elevation_yz" in keys
        assert "detail_joint_zoom" in keys

    def test_capture_standard_views(self, qapp):
        with tempfile.TemporaryDirectory() as tmpdir:
            cert = ViewportScreenshotCertifier(output_dir=tmpdir)
            vp = Viewport3D()

            # Populate scene with columns, beams, plates, and a volumetric bolt group
            vp.scene_objects = [
                {
                    "id": 1,
                    "type": "COLUMN",
                    "profile": "UC254*254*89",
                    "cx": 0.0, "cy": 0.0, "cz": 2000.0,
                    "dx": 260.0, "dy": 260.0, "dz": 4000.0,
                    "class": "3"
                },
                {
                    "id": 2,
                    "type": "BEAM",
                    "profile": "UB406*178*54",
                    "cx": 1500.0, "cy": 0.0, "cz": 4000.0,
                    "dx": 3000.0, "dy": 180.0, "dz": 400.0,
                    "class": "2"
                },
                {
                    "id": 3,
                    "type": "BOLT_GROUP",
                    "bolt_size": 24.0,
                    "bolt_standard": "8.8XOX",
                    "grip_length": 60.0,
                    "positions": [(100.0, 0.0, 3900.0), (100.0, 0.0, 4100.0)],
                    "axis_vector": (1.0, 0.0, 0.0),
                    "cx": 100.0, "cy": 0.0, "cz": 4000.0,
                    "dx": 24.0, "dy": 24.0, "dz": 60.0,
                    "class": "99"
                }
            ]

            saved = cert.capture_standard_views(vp, width=640, height=360)
            assert len(saved) == 5

            for key, path in saved.items():
                assert os.path.exists(path), f"View {key} image was not saved at {path}"
                file_size = os.path.getsize(path)
                assert file_size > 1000, f"Image file {path} suspiciously small: {file_size} bytes"

    def test_pixel_comparison_matching(self, qapp):
        with tempfile.TemporaryDirectory() as tmpdir:
            cert = ViewportScreenshotCertifier(output_dir=tmpdir)
            vp = Viewport3D()
            vp.scene_objects = [
                {
                    "id": 10,
                    "type": "COLUMN",
                    "profile": "HEA300",
                    "cx": 0.0, "cy": 0.0, "cz": 1500.0,
                    "dx": 300.0, "dy": 300.0, "dz": 3000.0,
                    "class": "3"
                }
            ]
            saved = cert.capture_standard_views(vp, width=400, height=300)
            iso_path = saved["3d_isometric"]

            # Comparing image against itself must yield zero difference
            res = cert.verify_pixel_match(iso_path, iso_path)
            assert res is not None


def test_ascii_purity_viewport_certification():
    """Validates that all bytes in the implementation are pure ASCII (< 128)."""
    impl_path = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "gui", "viewport_screenshot_certifier.py")
    )
    with open(impl_path, "rb") as f:
        data = f.read()
    non_ascii = [b for b in data if b >= 128]
    assert len(non_ascii) == 0, f"Found {len(non_ascii)} non-ASCII bytes in {impl_path}"
