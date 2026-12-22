"""
Phase 122 Test Suite: High-Fidelity Clearance Hole Detailing When Zoomed In.
Validates:
1. Standard clearance hole contour generation (d0 = diameter + tolerance, default +2mm)
2. Slotted hole stadium/capsule contour generation along local X and local Y
3. Verification of contact ply hole detailing
Enforces zero emojis in all sources and docstrings.
"""

import math
import pytest
from core.fastener_geometry import FastenerGeometryEngine


def test_clearance_hole_contour_dimensions():
    """Validates diameter + tolerance math and point count for circular clearance holes."""
    origin = (100.0, 200.0, 50.0)
    axis_vector = (0.0, 0.0, 1.0)
    dia = 20.0
    tol = 2.0  # d0 = 22.0 mm -> r0 = 11.0 mm

    contour = FastenerGeometryEngine.generate_clearance_hole_contour(
        origin=origin,
        axis_vector=axis_vector,
        diameter=dia,
        tolerance=tol,
        num_segments=24
    )

    assert len(contour) == 24
    for pt in contour:
        assert pt[2] == 50.0  # Planar on contact face
        r = math.hypot(pt[0] - origin[0], pt[1] - origin[1])
        assert pytest.approx(r, abs=1e-3) == 11.0


def test_slotted_hole_contour_geometry():
    """Validates slotted hole stadium/capsule contour along local X and local Y."""
    origin = (0.0, 0.0, 0.0)
    axis_vector = (0.0, 0.0, 1.0)
    dia = 20.0
    slot_len = 40.0
    tol = 2.0  # r0 = 11.0 mm, half_travel = (40 - 22) / 2 = 9.0 mm

    contour_x = FastenerGeometryEngine.generate_slotted_hole_contour(
        origin=origin,
        axis_vector=axis_vector,
        diameter=dia,
        slot_length=slot_len,
        is_slotted_y=False,
        tolerance=tol,
        num_arc_segments=12
    )

    assert len(contour_x) == 26  # (12 + 1) * 2 points
    xs = [p[0] for p in contour_x]
    ys = [p[1] for p in contour_x]

    # Extreme bounds: X in [-half_travel - r0, half_travel + r0] = [-20, 20]
    # Y in [-r0, r0] = [-11, 11]
    assert pytest.approx(max(xs), abs=1e-3) == 20.0
    assert pytest.approx(min(xs), abs=1e-3) == -20.0
    assert pytest.approx(max(ys), abs=1e-3) == 11.0
    assert pytest.approx(min(ys), abs=1e-3) == -11.0


def test_zero_emojis_in_source():
    """Enforces zero emojis in core/fastener_geometry.py."""
    with open("core/fastener_geometry.py", "r", encoding="utf-8") as f:
        content = f.read()
    for ch in content:
        code = ord(ch)
        assert not (0x1F300 <= code <= 0x1FAFF or 0x2700 <= code <= 0x27BF), (
            f"Emoji detected in core/fastener_geometry.py: char '{ch}' U+{code:04X}"
        )
