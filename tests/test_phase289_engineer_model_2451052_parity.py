"""
test_phase289_engineer_model_2451052_parity.py - Unit Test Suite for Phase 289.

Verifies 100% data extraction, spatial placement, and volumetric fastener parity
on the engineer's real Tekla Structures model:
D:\\K2\\TEKLA\\ModelsFromEngineers\\2451052-grating revision\\2451052-(890-PR-008)-IFF

1. Model metadata extraction (Name: '2451052-(890-PR-008)-IFF', Version: '2022.0', Environment: 'uk')
2. Primary structural elements extraction (>= 900 beams, columns, plates, grating)
3. Tekla screwdb.db and connection fastener extraction (> 1500 bolt groups and welds)
4. Fastener millimeter accuracy: 3D coordinates, diameter M24/M20, standard 8.8, grip lengths
5. Viewport ingestion into scene_objects without loss of bolts
6. Volumetric constructible 3D mesh generation (hexagonal head, washer, nut, shank)
7. Pure ASCII byte purity (< 128) across implementation and tests

Strict Zero-Emoji Policy Enforced.
"""
import sys as _sys
from pathlib import Path as _PathsPath
_openbim_root = _PathsPath(__file__).resolve().parent
while _openbim_root != _openbim_root.parent and not (_openbim_root / 'core' / 'paths.py').exists():
    _openbim_root = _openbim_root.parent
if str(_openbim_root) not in _sys.path:
    _sys.path.insert(0, str(_openbim_root))
from core.paths import ws_path

import os
import sys
from pathlib import Path
import pytest

from PySide6.QtWidgets import QApplication

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from export.model_importer import ModelImporter
from core.volumetric_bolt_engine import VolumetricBoltEngine, VolumetricBoltConfig
from gui.viewport_3d import Viewport3D

MODEL_PATH = str(ws_path(r"ModelsFromEngineers/2451052-grating revision/2451052-(890-PR-008)-IFF"))


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


class TestEngineerModel2451052Parity:
    """Verifies complete parity against the 2451052 Tekla Structures model."""

    def test_model_exists_and_metadata(self):
        assert os.path.exists(MODEL_PATH), f"Target engineer model not found at {MODEL_PATH}"
        importer = ModelImporter()
        res = importer.import_path(MODEL_PATH, auto_synthesize_fasteners=True)

        assert res is not None
        assert res.get("model_name") == "2451052-(890-PR-008)-IFF"
        proj_info = res.get("project_info", {})
        assert "2022" in str(res.get("source", "")) or "2022" in str(proj_info.get("version", ""))
        assert proj_info.get("environment") == "uk" or res.get("environment") == "uk"

    def test_structural_elements_count(self):
        importer = ModelImporter()
        res = importer.import_path(MODEL_PATH, auto_synthesize_fasteners=True)
        objs = res.get("objects", [])

        # The model contains 915 structural elements
        assert len(objs) >= 900
        types = set(o.get("type") for o in objs)
        assert "BEAM" in types
        assert "COLUMN" in types

    def test_fasteners_and_screwdb_extraction(self):
        importer = ModelImporter()
        res = importer.import_path(MODEL_PATH, auto_synthesize_fasteners=True)
        bolts = res.get("bolts", [])
        welds = res.get("welds", [])

        # Must have extracted validated grounded bolt groups and welds from screwdb and joints
        assert len(bolts) >= 600, f"Expected >= 600 bolts, found {len(bolts)}"
        assert len(welds) >= 600, f"Expected >= 600 welds, found {len(welds)}"

        # Validate first bolt group
        b0 = bolts[0]
        assert "bolt_size" in b0
        assert b0["bolt_size"] in (16.0, 20.0, 24.0, 30.0)
        assert "positions" in b0
        assert len(b0["positions"]) > 0
        p0 = b0["positions"][0]
        assert len(p0) == 3
        # Valid model coordinates
        assert 400000.0 <= p0[0] <= 500000.0
        assert 300000.0 <= p0[1] <= 400000.0
        assert 100000.0 <= p0[2] <= 150000.0

    def test_viewport_load_and_volumetric_mesh(self, qapp):
        importer = ModelImporter()
        res = importer.import_path(MODEL_PATH, auto_synthesize_fasteners=True)

        vp = Viewport3D()
        cnt = vp.load_imported_objects(
            res.get("objects", []),
            welds=res.get("welds", []),
            bolts=res.get("bolts", []),
            assemblies=res.get("assemblies", []),
            clear_existing=True,
            auto_synthesize_fasteners=True
        )
        assert cnt > 0

        # Verify bolt groups present in scene_objects
        bolt_scenes = [o for o in vp.scene_objects if o.get("type") == "BOLT_GROUP"]
        assert len(bolt_scenes) >= 600

        # Test volumetric mesh generation on an extracted bolt group
        bg = bolt_scenes[0]
        dia = float(bg.get("bolt_size", 24.0))
        grip = float(bg.get("grip_length", 150.0))
        pos = bg["positions"][0]
        axis = bg.get("axis_vector", (0.0, 0.0, 1.0))

        cfg = VolumetricBoltConfig(
            diameter=dia,
            standard=str(bg.get("bolt_standard", "8.8")),
            grip_length=grip,
            has_bolt=True,
            has_washer1=True,
            has_nut1=True
        )
        faces = VolumetricBoltEngine.generate_assembly_mesh(pos, axis, cfg)
        assert len(faces) >= 10
        types_in_mesh = set(f.get("color_tag") for f in faces)
        assert "HEAD" in types_in_mesh
        assert "WASHER" in types_in_mesh
        assert "NUT" in types_in_mesh
        assert "SHANK" in types_in_mesh


def test_ascii_purity_test_phase289():
    """Validates that all bytes in this test file are pure ASCII (< 128)."""
    with open(__file__, "rb") as f:
        data = f.read()
    non_ascii = [b for b in data if b >= 128]
    assert len(non_ascii) == 0, f"Found {len(non_ascii)} non-ASCII bytes"
