"""
Phase 114 Test Suite: 3D Volumetric Constructible Bolt Mesh Generation.
Verifies complete polygonal 3D mesh faces for head, washer, cylindrical shank,
hex nut, and thread protrusion, as well as fast crosshair lines.
Strict zero-emoji compliance.
"""

import math
import pytest
from core.fastener_geometry import FastenerGeometryEngine


def test_volumetric_mesh_generation_components():
    """Validates that generate_bolt_assembly_mesh outputs faces for all assembly components."""
    faces = FastenerGeometryEngine.generate_bolt_assembly_mesh(
        origin=(100.0, 200.0, 300.0),
        axis_vector=(0.0, 0.0, 1.0),
        diameter=20.0,
        standard="ISO 4014",
        grip_length=40.0,
        has_head_washer=True,
        has_nut_washer=True,
        segments=12
    )

    assert len(faces) > 50

    components = {f["component"] for f in faces}
    assert "HEAD" in components
    assert "WASHER_HEAD" in components
    assert "SHANK" in components
    assert "WASHER_NUT" in components
    assert "NUT" in components
    assert "THREAD" in components


def test_mesh_vertices_and_normals():
    """Validates that each face has valid 3D vertices (>=3) and a normalized normal vector."""
    faces = FastenerGeometryEngine.generate_bolt_assembly_mesh(
        origin=(0.0, 0.0, 0.0),
        axis_vector=(1.0, 0.0, 0.0),  # Horizontal bolt along X
        diameter=24.0,
        grip_length=50.0,
        segments=8
    )

    for idx, face in enumerate(faces):
        verts = face["vertices"]
        assert len(verts) >= 3, f"Face {idx} has fewer than 3 vertices"
        for v in verts:
            assert len(v) == 3
            assert not math.isnan(v[0]) and not math.isnan(v[1]) and not math.isnan(v[2])

        norm = face["normal"]
        mag = math.sqrt(norm[0]**2 + norm[1]**2 + norm[2]**2)
        assert abs(mag - 1.0) < 1e-4, f"Face {idx} has non-unit normal: {norm}"


def test_fast_crosshair_lines_generation():
    """Validates 3D crosshair line segment generation for Tekla Shift+2 fast display."""
    lines = FastenerGeometryEngine.generate_fast_crosshair_lines(
        origin=(500.0, 500.0, 1000.0),
        axis_vector=(0.0, 0.0, 1.0),
        diameter=20.0,
        grip_length=35.0
    )

    # 1 centerline + 2 head cross lines + 2 nut cross lines = 5 line segments
    assert len(lines) == 5
    for p_start, p_end in lines:
        assert len(p_start) == 3
        assert len(p_end) == 3
        # Length of each segment should be non-zero
        dx = p_end[0] - p_start[0]
        dy = p_end[1] - p_start[1]
        dz = p_end[2] - p_start[2]
        length = math.sqrt(dx*dx + dy*dy + dz*dz)
        assert length > 1.0


def test_zero_emojis_in_source():
    """Enforces zero emojis in test source."""
    with open(__file__, "r", encoding="utf-8") as f:
        content = f.read()
    for char in content:
        code = ord(char)
        assert not (0x1F300 <= code <= 0x1FAD6 or 0x2600 <= code <= 0x27BF), f"Found emoji U+{code:X}"
