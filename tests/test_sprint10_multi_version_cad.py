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

from export.tekla_multi_version_reader import TeklaMultiVersionReader, TeklaVersionDetector
from export.dwg_dxf_importer import DWGDXFImporter
from export.skp_importer import SKPImporter
from bridge.plugin_runner import TeklaPluginRunner, TeklaPluginInfo

app = QApplication.instance() or QApplication(sys.argv)

def test_tekla_version_detection():
    detector = TeklaVersionDetector()
    info = detector.detect_version(str(ws_path(r"TeklaStructuresModels/New model 99")))
    assert "version" in info
    assert "display_version" in info
    assert info["year"] == 2022

def test_multi_version_tekla_reader():
    reader = TeklaMultiVersionReader()
    res = reader.read_model(str(ws_path(r"TeklaStructuresModels/New model 99")))
    assert "objects" in res
    assert res["objects_count"] > 0
    assert "tekla_version" in res

def test_dwg_dxf_importer():
    importer = DWGDXFImporter()
    res = importer.import_file("dummy.dxf")
    assert "objects" in res
    assert "source" in res

def test_skp_importer():
    importer = SKPImporter()
    res = importer.import_file("dummy.skp")
    assert "objects" in res
    assert "source" in res

def test_plugin_version_protection():
    runner = TeklaPluginRunner()
    plugin = TeklaPluginInfo(
        name="Endplate 144",
        dll_path="C:/dummy.dll",
        class_name="Endplate144",
        version="1.0",
        author="Trimble",
        description="Endplate",
        target_tekla_version="Tekla 2022"
    )
    is_compat, msg = runner.check_version_compatibility(plugin, "Tekla 2022")
    assert is_compat is True
    assert "Exact Match" in msg

    is_compat_old, msg_old = runner.check_version_compatibility(plugin, "Tekla 2016")
    assert "Mismatch Warning" in msg_old
