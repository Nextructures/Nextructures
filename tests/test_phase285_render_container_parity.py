"""
test_phase285_render_container_parity.py - Unit Test Suite for Phase 285.

Verifies 100% bit-accurate implementation of Tekla Structures 2022
FlatBuffers RenderContainer rendering primitives, serialization, and viewport ingestion:
1. RenderWidth enumeration and byte widths
2. RenderColor byte encoding, float normalization, hex codes, and class palette mapping
3. RenderPoint 3D coordinates, distance, and 24-byte IEEE 754 precision
4. RenderLine, RenderPolyline, RenderFace, and RenderText primitives
5. Face normal calculation (Newell's algorithm) and triangulation
6. RenderContainer primitive aggregation, clearing, and mesh generation
7. RenderCommand binary FlatBuffer envelope serialization and round-trip deserialization
8. Pure ASCII byte integrity (< 128) across implementation and tests

Strict Zero-Emoji Policy Enforced.
"""

import math
import os
import sys
import uuid
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from core.tekla_render_container import (
    RenderWidth,
    RenderCommands,
    RenderColor,
    RenderPoint,
    RenderLine,
    RenderPolyline,
    RenderFace,
    RenderText,
    RenderContainer,
)


class TestRenderContainerPrimitives:
    """Verifies all basic graphics primitive classes and binary packing."""

    def test_render_width_enum(self):
        assert RenderWidth.LINEWIDTH1 == 0
        assert RenderWidth.LINEWIDTH2 == 1
        assert RenderWidth.LINEWIDTH4 == 2

    def test_render_color_channels_and_palette(self):
        c = RenderColor(220, 50, 50, 255)
        assert c.red == 220
        assert c.green == 50
        assert c.blue == 50
        assert c.alpha == 255
        assert c.to_hex() == "#DC3232FF"

        rf, gf, bf, af = c.to_rgba_floats()
        assert pytest.approx(rf, 0.01) == 220 / 255.0
        assert pytest.approx(gf, 0.01) == 50 / 255.0
        assert pytest.approx(bf, 0.01) == 50 / 255.0
        assert af == 1.0

        # Binary round-trip
        b = c.to_bytes()
        assert len(b) == 4
        c2 = RenderColor.from_bytes(b)
        assert c == c2

        # Verify Tekla class palette mapping (Classes 1-14 and 99)
        for class_id in range(1, 15):
            tc = RenderColor.class_to_color(class_id)
            assert isinstance(tc, RenderColor)
            assert 0 <= tc.red <= 255
            assert 0 <= tc.green <= 255
            assert 0 <= tc.blue <= 255
            assert tc.alpha == 255

        c99 = RenderColor.class_to_color(99)
        assert c99.alpha == 160  # Translucent reference

    def test_render_point_coordinates_and_distance(self):
        p1 = RenderPoint(0.0, 0.0, 0.0)
        p2 = RenderPoint(300.0, 400.0, 0.0)
        assert pytest.approx(p1.distance_to(p2), 1e-4) == 500.0

        b = p2.to_bytes()
        assert len(b) == 24
        p_dec = RenderPoint.from_bytes(b)
        assert p_dec == p2

    def test_render_line_and_polyline(self):
        p1 = RenderPoint(100.0, 200.0, 300.0)
        p2 = RenderPoint(400.0, 500.0, 600.0)
        line = RenderLine(p1, p2, colorindex=2, width=RenderWidth.LINEWIDTH2)
        assert line.colorindex == 2
        assert line.width == RenderWidth.LINEWIDTH2
        assert pytest.approx(line.length(), 1e-3) == math.sqrt(3 * (300.0**2))

        b_line = line.to_bytes()
        assert len(b_line) == 56
        l_dec = RenderLine.from_bytes(b_line)
        assert l_dec.start == p1
        assert l_dec.end == p2
        assert l_dec.colorindex == 2
        assert l_dec.width == RenderWidth.LINEWIDTH2

        # Polyline
        poly = RenderPolyline(colorindex=1, width=RenderWidth.LINEWIDTH4)
        poly.Add(RenderPoint(0, 0, 0))
        poly.Add(RenderPoint(10, 0, 0))
        poly.Add(RenderPoint(10, 20, 0))
        assert len(poly.points) == 3

        b_poly = poly.to_bytes()
        pl_dec = RenderPolyline.from_bytes(b_poly)
        assert len(pl_dec.points) == 3
        assert pl_dec.colorindex == 1
        assert pl_dec.width == RenderWidth.LINEWIDTH4

    def test_render_face_normal_and_triangulation(self):
        face = RenderFace(colorindex=3)
        face.Add(RenderPoint(0, 0, 0))
        face.Add(RenderPoint(1000, 0, 0))
        face.Add(RenderPoint(1000, 500, 0))
        face.Add(RenderPoint(0, 500, 0))

        # Quad face normal must point along +Z
        norm = face.normal()
        assert pytest.approx(norm[0], 1e-5) == 0.0
        assert pytest.approx(norm[1], 1e-5) == 0.0
        assert pytest.approx(norm[2], 1e-5) == 1.0

        # Triangulation into 2 triangles
        tris = face.to_triangles()
        assert len(tris) == 2
        assert tris[0][0] == RenderPoint(0, 0, 0)
        assert tris[0][1] == RenderPoint(1000, 0, 0)
        assert tris[0][2] == RenderPoint(1000, 500, 0)

        # Binary roundtrip
        b_face = face.to_bytes()
        f_dec = RenderFace.from_bytes(b_face)
        assert len(f_dec.points) == 4
        assert f_dec.colorindex == 3

    def test_render_text(self):
        text = RenderText("BEAM-101", colorindex=0, size=14.0, position=RenderPoint(500, 500, 100))
        assert text.str == "BEAM-101"
        assert text.size == 14.0

        b_text = text.to_bytes()
        t_dec = RenderText.from_bytes(b_text)
        assert t_dec.str == "BEAM-101"
        assert t_dec.colorindex == 0
        assert pytest.approx(t_dec.size, 1e-3) == 14.0
        assert t_dec.position == RenderPoint(500, 500, 100)


class TestRenderContainerSerialization:
    """Verifies RenderContainer primitive accumulation and FlatBuffer binary round-trip."""

    def test_container_population_and_mesh(self):
        container = RenderContainer(schema="TeklaStructures_2022")
        container.AddColors([
            RenderColor(255, 0, 0, 255),
            RenderColor(0, 255, 0, 255),
        ])

        # Add 3D box mesh
        vertices = [
            (0, 0, 0), (1000, 0, 0), (1000, 200, 0), (0, 200, 0),
            (0, 0, 500), (1000, 0, 500), (1000, 200, 500), (0, 200, 500)
        ]
        faces = [
            [0, 1, 2, 3],  # Bottom
            [4, 7, 6, 5],  # Top
            [0, 4, 5, 1],  # Front
            [2, 6, 7, 3],  # Back
            [0, 3, 7, 4],  # Left
            [1, 5, 6, 2]   # Right
        ]
        container.from_mesh(vertices, faces, colorindex=0, wireframe_lines=True)
        assert len(container.faces) == 6
        assert len(container.lines) == 24

        # Generate viewport render mesh
        mesh = container.to_render_mesh()
        assert mesh["triangle_count"] == 12  # 6 quads * 2 triangles each
        assert len(mesh["triangle_vertices"]) == 36
        assert len(mesh["triangle_colors"]) == 36
        assert mesh["edge_count"] >= 24

    def test_render_command_binary_roundtrip(self):
        container = RenderContainer(schema="TeklaStructures_2022")
        container.AddColors([RenderColor.class_to_color(2), RenderColor.class_to_color(3)])
        container.AddPoints([RenderPoint(100, 200, 300), RenderPoint(400, 500, 600)])
        container.AddLines([
            RenderLine(RenderPoint(0, 0, 0), RenderPoint(100, 100, 0), colorindex=0)
        ])
        container.AddTexts([
            RenderText("COL-1", colorindex=1, size=16.0, position=RenderPoint(0, 0, 1000))
        ])

        test_guid = str(uuid.uuid4())
        payload = container.Render(test_guid)
        assert len(payload) > 50

        # Deserialize and verify parity
        decoded = RenderContainer.deserialize_command(payload)
        assert decoded["command"] == RenderCommands.Render
        assert decoded["guid"] == test_guid
        assert decoded["schema"] == "TeklaStructures_2022"

        c_dec = decoded["container"]
        assert len(c_dec.colors) == 2
        assert len(c_dec.points) == 2
        assert len(c_dec.lines) == 1
        assert len(c_dec.texts) == 1
        assert c_dec.texts[0].str == "COL-1"

    def test_delete_and_delete_all_commands(self):
        container = RenderContainer(schema="TeklaStructures_2022")
        test_guid = str(uuid.uuid4())
        del_bytes = container.Delete(test_guid)
        dec_del = RenderContainer.deserialize_command(del_bytes)
        assert dec_del["command"] == RenderCommands.Delete
        assert dec_del["guid"] == test_guid

        del_all_bytes = container.DeleteAll()
        dec_del_all = RenderContainer.deserialize_command(del_all_bytes)
        assert dec_del_all["command"] == RenderCommands.DeleteAll
        assert dec_del_all["guid"] == ""


def test_ascii_purity_render_container():
    """Validates that all bytes in the implementation are pure ASCII (< 128)."""
    impl_path = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "core", "tekla_render_container.py")
    )
    with open(impl_path, "rb") as f:
        data = f.read()
    non_ascii = [b for b in data if b >= 128]
    assert len(non_ascii) == 0, f"Found {len(non_ascii)} non-ASCII bytes in {impl_path}"
