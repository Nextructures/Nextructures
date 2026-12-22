"""
tests/test_phase199_204_brep_boolean_suite.py

Verification suite for Milestone N (Phases 199 - 204):
Tekla Structures 2022 Exact B-Rep Boolean Kernel & Solid Cut Resolver.
Covers B-Rep manifold topology, divergence-theorem volume and COG,
exact planar half-space cuts (CutPlane / Fitting), cylindrical hole subtraction,
and headless UI dialog.
Strictly adheres to Zero-Emoji Policy.
"""

import pytest
import os
import math
from PySide6.QtWidgets import QApplication

from core.brep_boolean_kernel import (
    BrepVertex,
    BrepEdge,
    BrepLoop,
    BrepFace,
    BrepSolid,
    BrepSolidFactory,
    BooleanCutResolver,
)
from gui.dialogs.solid_cut_dialog import SolidCutDialog


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance()
    if not app:
        app = QApplication([])
    return app


def test_phase199_brep_topology_creation():
    """Phase 199: Verifies creation of exact 6-face manifold box topology."""
    solid = BrepSolidFactory.create_box(0.0, 0.0, 0.0, 6000.0, 300.0, 400.0)
    assert len(solid.faces) == 6

    # Verify each face has a 4-vertex outer loop
    for f in solid.faces:
        assert len(f.outer_loop.vertices) == 4
        assert f.area() > 0.0


def test_phase200_exact_divergence_volume_and_cog():
    """Phase 200: Verifies divergence theorem volume and COG for 6000x300x400 prism."""
    solid = BrepSolidFactory.create_box(0.0, 0.0, 0.0, 6000.0, 300.0, 400.0)
    vol, cog = solid.compute_volume_and_cog()

    expected_vol = 6000.0 * 300.0 * 400.0  # 720,000,000 mm3
    assert math.isclose(vol, expected_vol, rel_tol=1e-5)

    # Expected COG is at midpoint: (3000, 150, 200)
    assert math.isclose(cog[0], 3000.0, abs_tol=1e-3)
    assert math.isclose(cog[1], 150.0, abs_tol=1e-3)
    assert math.isclose(cog[2], 200.0, abs_tol=1e-3)


def test_phase201_boolean_plane_cut_clipping():
    """Phase 201: Verifies clipping a solid at X=4500 with normal (1, 0, 0)."""
    solid = BrepSolidFactory.create_box(0.0, 0.0, 0.0, 6000.0, 300.0, 400.0)

    # Cut at X=4500, keeping X <= 4500
    cut_solid = BooleanCutResolver.apply_plane_cut(solid, (4500.0, 0.0, 0.0), (1.0, 0.0, 0.0))
    vol_cut, cog_cut = cut_solid.compute_volume_and_cog()

    expected_cut_vol = 4500.0 * 300.0 * 400.0  # 540,000,000 mm3
    assert math.isclose(vol_cut, expected_cut_vol, rel_tol=1e-4)

    # New COG X should be 2250.0
    assert math.isclose(cog_cut[0], 2250.0, abs_tol=1e-3)


def test_phase202_angled_miter_cut():
    """Phase 202: Verifies angled plane cut (45-degree bevel)."""
    solid = BrepSolidFactory.create_box(0.0, 0.0, 0.0, 1000.0, 200.0, 200.0)

    # Plane passing through (1000, 0, 0) with normal (1, 1, 0)
    cut_solid = BooleanCutResolver.apply_plane_cut(solid, (900.0, 0.0, 0.0), (1.0, 1.0, 0.0))
    vol_cut, _ = cut_solid.compute_volume_and_cog()

    orig_vol = 1000.0 * 200.0 * 200.0
    assert 0 < vol_cut < orig_vol


def test_phase203_bolt_hole_cylinder_subtraction():
    """Phase 203: Verifies cylindrical bolt hole volume reduction."""
    solid = BrepSolidFactory.create_box(0.0, 0.0, 0.0, 1000.0, 200.0, 20.0)
    res = BooleanCutResolver.subtract_bolt_hole(solid, (500.0, 100.0, 0.0), radius=11.0, depth=20.0)

    expected_hole_vol = math.pi * (11.0 ** 2) * 20.0
    assert math.isclose(res["hole_volume"], expected_hole_vol, rel_tol=1e-5)
    assert res["net_volume"] < 1000.0 * 200.0 * 20.0


def test_phase204_solid_cut_dialog_headless(qapp):
    """Phase 204: Verifies headless SolidCutDialog execution and signal emission."""
    solid = BrepSolidFactory.create_box(0.0, 0.0, 0.0, 5000.0, 200.0, 200.0)
    dlg = SolidCutDialog(solid=solid)

    assert dlg.tabs.count() == 2
    assert "mm^3" in dlg.lbl_volume.text()

    # Apply cut via UI
    dlg.spn_px.setValue(4000.0)
    dlg.spn_nx.setValue(1.0)
    dlg.spn_ny.setValue(0.0)
    dlg.spn_nz.setValue(0.0)

    cuts = []
    dlg.cut_applied.connect(lambda: cuts.append(True))
    dlg._on_apply_plane_cut()

    assert len(cuts) == 1
    new_vol, _ = dlg.solid.compute_volume_and_cog()
    assert math.isclose(new_vol, 4000.0 * 200.0 * 200.0, rel_tol=1e-4)


def test_zero_emojis_in_source():
    """Enforces zero emojis in Milestone N source files."""
    files_to_check = [
        os.path.join(os.path.dirname(__file__), "..", "core", "brep_boolean_kernel.py"),
        os.path.join(os.path.dirname(__file__), "..", "gui", "dialogs", "solid_cut_dialog.py"),
        os.path.abspath(__file__),
    ]
    for file_path in files_to_check:
        with open(file_path, "r", encoding="utf-8") as f:
            for line_no, line in enumerate(f, start=1):
                for ch in line:
                    code = ord(ch)
                    assert not (0x1F300 <= code <= 0x1FAFF or 0x2700 <= code <= 0x27BF), (
                        f"Emoji detected in {os.path.basename(file_path)} line {line_no}: {ch!r} (U+{code:04X})"
                    )
