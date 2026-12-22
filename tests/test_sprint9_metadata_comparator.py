import sys as _sys
from pathlib import Path as _PathsPath
_openbim_root = _PathsPath(__file__).resolve().parent
while _openbim_root != _openbim_root.parent and not (_openbim_root / 'core' / 'paths.py').exists():
    _openbim_root = _openbim_root.parent
if str(_openbim_root) not in _sys.path:
    _sys.path.insert(0, str(_openbim_root))
from core.paths import ws_path
import pytest
from PySide6.QtWidgets import QApplication
import sys

from export.metadata_analyzer import ModelMetadataAnalyzer

app = QApplication.instance() or QApplication(sys.argv)

def test_metadata_extraction():
    analyzer = ModelMetadataAnalyzer()
    meta = analyzer.extract_metadata(str(ws_path(r"TeklaStructuresModels/New model 99")))
    assert "model_name" in meta
    assert "objects_count" in meta
    assert meta["model_name"] == "New model 99"

def test_metadata_comparison():
    analyzer = ModelMetadataAnalyzer()
    res = analyzer.compare_models(
        str(ws_path(r"TeklaStructuresModels/New model 99")),
        str(ws_path(r"TeklaStructuresModels/New model"))
    )
    assert "summary" in res
    assert "parity_score" in res["summary"]
    assert "field_diffs" in res
    assert len(res["field_diffs"]) > 0
