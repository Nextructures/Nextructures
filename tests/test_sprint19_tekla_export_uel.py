"""
test_sprint19_tekla_export_uel.py

Unit tests for Sprint 19: Native Tekla Exporter, C# Open API Macro Generator,
Tekla .uel Custom Component Macro Engine, and 3D Spatial R-Tree Indexing.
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

from export.tekla_native_exporter import TeklaNativeExporter
from core.uel_macro_parser import TeklaUELMacroParser
from gui.spatial_index import SpatialRTreeIndex


def test_tekla_native_exporter_csharp_script(tmp_path):
    exporter = TeklaNativeExporter()
    scene_objects = [
        {"id": 1, "name": "Column C1", "type": "COLUMN", "profile": "W14X82", "material": "A992", "class": "1", "cx": 0, "cy": 0, "cz": 2000, "dx": 260, "dy": 260, "dz": 4000},
        {"id": 2, "name": "Beam B1", "type": "BEAM", "profile": "HEA300", "material": "S355JR", "class": "2", "cx": 3000, "cy": 0, "cz": 4000, "dx": 6000, "dy": 200, "dz": 300},
        {"id": 3, "name": "Plate PL1", "type": "PLATE", "profile": "PL25*400*400", "material": "S275JR", "class": "4", "cx": 0, "cy": 0, "cz": 0, "dx": 400, "dy": 400, "dz": 25}
    ]

    cs_file = str(tmp_path / "NexTructures_Macro.cs")
    res_path = exporter.export_to_csharp_script(scene_objects, cs_file)

    assert os.path.exists(res_path)
    content = Path(res_path).read_text(encoding="utf-8")
    assert "namespace Tekla.Structures.UserMode" in content
    assert "Column col1 = new Column();" in content
    assert "ProfileString = \"HEA300\"" in content
    assert "ContourPlate plt3 = new ContourPlate();" in content


def test_tekla_native_exporter_folder_bundle(tmp_path):
    exporter = TeklaNativeExporter()
    scene_objects = [
        {"id": 101, "name": "Column C1", "type": "COLUMN", "profile": "W14X82", "material": "A992", "class": "1", "cx": 0, "cy": 0, "cz": 2000, "dx": 260, "dy": 260, "dz": 4000}
    ]

    target_folder = str(tmp_path / "Tekla_Project_Export")
    res_folder = exporter.export_to_tekla_folder(scene_objects, target_folder, model_name="TestExportModel")

    assert os.path.exists(res_folder)
    assert os.path.exists(os.path.join(res_folder, "TeklaStructuresModel.xml"))
    assert os.path.exists(os.path.join(res_folder, "options_model.db"))
    assert os.path.exists(os.path.join(res_folder, "TestExportModel.db1"))


def test_tekla_uel_macro_parser(tmp_path):
    uel_file = str(ws_path(r"ModelsFromEngineers/PAR113(890-PAR-113)/2451_GratingTread.uel"))
    if os.path.exists(uel_file):
        parser = TeklaUELMacroParser()
        res = parser.parse_uel_file(uel_file)

        assert res["component_name"] == "2451_GratingTread"
        assert res["macro_type"] == "GRATING_TREAD"
        assert res["parameters_count"] > 0

        target_member = {"id": 10, "name": "Column C10", "type": "COLUMN", "cx": 0, "cy": 0, "cz": 2000, "dx": 260, "dy": 260, "dz": 4000}
        subs = parser.apply_macro_to_member(res, target_member)
        assert len(subs) > 0


def test_spatial_rtree_index():
    index = SpatialRTreeIndex(grid_cell_size=5000.0)
    objects = [
        {"id": 1, "name": "Column 1", "cx": 0, "cy": 0, "cz": 2000},
        {"id": 2, "name": "Beam 1", "cx": 6000, "cy": 0, "cz": 4000},
        {"id": 3, "name": "Column 2", "cx": 12000, "cy": 0, "cz": 2000}
    ]

    index.build_index(objects)

    pick = index.pick_closest_to_point(6100, 50, 4000)
    assert pick is not None
    assert pick["id"] == 2

    boxed = index.search_box(-1000, -1000, 0, 7000, 1000, 5000)
    assert len(boxed) == 2
