"""
test_sprint20_multimodel_grid_uel.py

Unit tests for Sprint 20: Native Tekla Grid Reader, Multi-Model Batch Importer,
and Automatic Custom Component Integration.
"""
import sys as _sys
from pathlib import Path as _PathsPath
_openbim_root = _PathsPath(__file__).resolve().parent
while _openbim_root != _openbim_root.parent and not (_openbim_root / 'core' / 'paths.py').exists():
    _openbim_root = _openbim_root.parent
if str(_openbim_root) not in _sys.path:
    _sys.path.insert(0, str(_openbim_root))
from core.paths import ws_path

import pytest
import os
from pathlib import Path

from core.tekla_grid_reader import TeklaGridReader
from export.model_importer import ModelImporter


def test_tekla_grid_reader(tmp_path):
    reader = TeklaGridReader()
    grid_data = reader.read_grid_from_folder(str(tmp_path))

    assert "x_coords" in grid_data
    assert "y_coords" in grid_data
    assert "z_coords" in grid_data
    assert len(grid_data["x_coords"]) > 0
    assert len(grid_data["y_coords"]) > 0


def test_multi_model_importer():
    importer = ModelImporter()
    m1 = str(ws_path(r"ModelsFromEngineers/PAR113(890-PAR-113)"))
    m2 = str(ws_path(r"ModelsFromEngineers/2451047(19-6)"))

    if os.path.exists(m1) and os.path.exists(m2):
        res = importer.import_multiple_paths([m1, m2])
        assert res["objects_count"] > 2000
        assert "Multi-Model" in res["source"]
        assert len(res["objects"]) == res["objects_count"]
