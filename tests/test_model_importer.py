import sys as _sys
from pathlib import Path as _PathsPath
_openbim_root = _PathsPath(__file__).resolve().parent
while _openbim_root != _openbim_root.parent and not (_openbim_root / 'core' / 'paths.py').exists():
    _openbim_root = _openbim_root.parent
if str(_openbim_root) not in _sys.path:
    _sys.path.insert(0, str(_openbim_root))
from core.paths import ws_path
import pytest
from export.model_importer import ModelImporter

def test_model_importer():
    importer = ModelImporter()
    res = importer.import_tekla_model_folder(str(ws_path(r"2022.0")))
    assert "source" in res
    assert "objects_count" in res
    assert res["objects_count"] > 0
