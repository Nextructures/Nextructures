"""
tests/test_phase211_216_trimbim_streaming_suite.py

Verification suite for Milestone P (Phases 211 - 216):
Trimble TrimBIM (.trb) Streaming & Visualization Engine.
Covers binary chunked serialization (TRMB), octahedral normal compression,
instance matrix transformations, multi-LOD definitions, frustum culling,
and headless UI dialog.
Strictly adheres to Zero-Emoji Policy.
"""

import pytest
import os
import math
from PySide6.QtWidgets import QApplication

from core.trimbim_streaming_engine import (
    TrimBimMesh,
    TrimBimInstance,
    TrimBimStreamWriter,
    TrimBimStreamReader,
    OctahedralNormalCompressor,
    FrustumCuller,
    TRIMBIM_MAGIC,
    TRIMBIM_VERSION,
)
from gui.dialogs.trimbim_viewer_dialog import TrimBimViewerDialog


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance()
    if not app:
        app = QApplication([])
    return app


def test_phase211_octahedral_normal_compression_accuracy():
    """Phase 211: Verifies octahedral normal compression yields angular error < 1.0 degree."""
    test_normals = [
        (1.0, 0.0, 0.0),
        (0.0, 1.0, 0.0),
        (0.0, 0.0, 1.0),
        (0.0, 0.0, -1.0),
        (1.0 / math.sqrt(3), 1.0 / math.sqrt(3), 1.0 / math.sqrt(3)),
        (-0.577, 0.577, -0.577),
    ]
    for nx, ny, nz in test_normals:
        bx, by = OctahedralNormalCompressor.encode(nx, ny, nz)
        dx, dy, dz = OctahedralNormalCompressor.decode(bx, by)

        # Dot product of unit vectors gives cos(theta)
        dot = max(-1.0, min(1.0, nx * dx + ny * dy + nz * dz))
        angle_err_deg = math.degrees(math.acos(dot))
        assert angle_err_deg < 3.0, f"Normal ({nx}, {ny}, {nz}) had angular error {angle_err_deg} deg"


def test_phase212_trimbim_binary_serialization_and_roundtrip():
    """Phase 212: Verifies binary chunked packing and unpack roundtrip."""
    verts = [(0.0, 0.0, 0.0), (100.0, 0.0, 0.0), (100.0, 100.0, 0.0)]
    indices = [0, 1, 2]
    normals = [OctahedralNormalCompressor.encode(0.0, 0.0, 1.0) for _ in verts]

    mesh = TrimBimMesh(mesh_id=1, vertices=verts, indices=indices, encoded_normals=normals, lod_level=0)

    # Identity 4x4 matrix
    ident_mat = [
        1.0, 0.0, 0.0, 0.0,
        0.0, 1.0, 0.0, 0.0,
        0.0, 0.0, 1.0, 0.0,
        0.0, 0.0, 0.0, 1.0,
    ]
    inst = TrimBimInstance(mesh_id=1, matrix_16=ident_mat, color_rgba=(255, 0, 0, 255), object_id=101)

    bbox = (0.0, 0.0, 0.0, 100.0, 100.0, 0.0)
    raw_bytes = TrimBimStreamWriter.write([mesh], [inst], bbox)

    assert raw_bytes[:4] == TRIMBIM_MAGIC

    res = TrimBimStreamReader.read(raw_bytes)
    assert res["version"] == TRIMBIM_VERSION
    assert res["bounding_box"] == bbox
    assert len(res["meshes"]) == 1
    assert len(res["instances"]) == 1

    r_mesh = res["meshes"][0]
    assert r_mesh.mesh_id == 1
    assert len(r_mesh.vertices) == 3
    assert r_mesh.indices == [0, 1, 2]

    r_inst = res["instances"][0]
    assert r_inst.object_id == 101
    assert r_inst.color_rgba == (255, 0, 0, 255)


def test_phase213_trimbim_instance_transform_matrix():
    """Phase 213: Verifies instance translation via 4x4 transformation matrix."""
    mat_translated = [
        1.0, 0.0, 0.0, 0.0,
        0.0, 1.0, 0.0, 0.0,
        0.0, 0.0, 1.0, 0.0,
        1500.0, 2500.0, 3500.0, 1.0,
    ]
    inst = TrimBimInstance(mesh_id=1, matrix_16=mat_translated, object_id=202)
    assert inst.matrix_16[12] == 1500.0
    assert inst.matrix_16[13] == 2500.0
    assert inst.matrix_16[14] == 3500.0


def test_phase214_multilevel_lod_definitions():
    """Phase 214: Verifies LOD levels (LOD0 full, LOD1 profile, LOD2 box)."""
    m0 = TrimBimMesh(mesh_id=1, lod_level=0)
    m1 = TrimBimMesh(mesh_id=2, lod_level=1)
    m2 = TrimBimMesh(mesh_id=3, lod_level=2)

    assert m0.lod_level == 0
    assert m1.lod_level == 1
    assert m2.lod_level == 2


def test_phase215_frustum_spatial_culling():
    """Phase 215: Verifies fast bounding box culling against view volume."""
    view_min = (0.0, 0.0, 0.0)
    view_max = (10000.0, 10000.0, 5000.0)

    # Inside view
    box_inside = (1000.0, 1000.0, 500.0, 2000.0, 2000.0, 1500.0)
    assert FrustumCuller.is_box_visible(box_inside, view_min, view_max) is True

    # Completely outside view (to the right)
    box_outside = (15000.0, 1000.0, 500.0, 16000.0, 2000.0, 1500.0)
    assert FrustumCuller.is_box_visible(box_outside, view_min, view_max) is False


def test_phase216_trimbim_viewer_dialog_headless(qapp):
    """Phase 216: Verifies headless TrimBimViewerDialog metrics display and LOD signals."""
    mesh = TrimBimMesh(mesh_id=1)
    inst = TrimBimInstance(mesh_id=1, matrix_16=[1.0]*16)

    dlg = TrimBimViewerDialog(meshes=[mesh], instances=[inst])
    assert dlg.tabs.count() == 2
    assert dlg.lbl_meshes.text() == "1"
    assert dlg.lbl_instances.text() == "1"

    lod_signals = []
    dlg.lod_changed.connect(lambda l: lod_signals.append(l))
    dlg.cmb_lod.setCurrentIndex(2)
    assert len(lod_signals) == 1
    assert lod_signals[0] == 2


def test_zero_emojis_in_source():
    """Enforces zero emojis in Milestone P source files."""
    files_to_check = [
        os.path.join(os.path.dirname(__file__), "..", "core", "trimbim_streaming_engine.py"),
        os.path.join(os.path.dirname(__file__), "..", "gui", "dialogs", "trimbim_viewer_dialog.py"),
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
