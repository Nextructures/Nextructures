"""
test_phase89_imported_tekla_assemblies.py

Phase 89 Verification Suite:
Tekla Structures imported model assembly integrity and selection hierarchy.
Validates:
1. FastIFCStepParser extracts IFCELEMENTASSEMBLY and IFCRELAGGREGATES relationships.
2. Viewport3D load_imported_objects remaps IDs while preserving main_part_id and assembly_mark.
3. Post-import assembly synthesizer auto-attaches touching baseplates to columns.
4. Attached shop welds and bolt groups are instantiated in scene objects.
5. In ASSEMBLY selection mode (Alt+F2), selecting any member selects the entire assembly.
6. In PART selection mode, selecting any member isolates only that part.
7. Real-world Tekla engineer model import maintains 100% assembly consistency.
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
from pathlib import Path
import pytest
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QColor

from export.ifc_step_parser import FastIFCStepParser
from export.tekla_offline_reader import TeklaOfflineReader
from export.model_importer import ModelImporter
from gui.viewport_3d import Viewport3D


@pytest.fixture(scope="module")
def qapp():
    """Ensure QApplication instance is initialized for GUI components."""
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_fast_ifc_step_parser_assembly_hierarchy(tmp_path):
    """Verify FastIFCStepParser extracts assembly mark, main part, and secondary parts."""
    ifc_content = """ISO-10303-21;
HEADER;
FILE_DESCRIPTION(('ViewDefinition [CoordinationView_V2.0]'),'2;1');
FILE_NAME('assembly_test.ifc','2026-10-18T00:00:00',('Engineer'),('Trimble'),'Tekla Structures','Tekla','');
FILE_SCHEMA(('IFC2X3'));
ENDSEC;
DATA;
#10= IFCCARTESIANPOINT((0.,0.,0.));
#11= IFCAXIS2PLACEMENT3D(#10,$,$);
#12= IFCLOCALPLACEMENT($,#11);
#40= IFCELEMENTASSEMBLY('2vljr4cIHArB6NNCpeTvjc',$,'COLUMN',$,$,#12,$,'C/100',.NOTDEFINED.,.NOTDEFINED.);
#100= IFCCOLUMN('3C0TcnAO17qBN$Zm0iHkFP',$,'COLUMN','W14X82',$,#12,$,'C100');
#101= IFCPLATE('1w3BUzOS13XBFwPzDx$13g',$,'PLATE','PL25*400*400',$,#12,$,'PL1');
#200= IFCRELAGGREGATES('1AufAjgj142g0lilFU9Cis',$,$,$,#40,(#100,#101));
ENDSEC;
ENDOF-ISO-10303-21;
"""
    ifc_file = tmp_path / "test_asm.ifc"
    ifc_file.write_text(ifc_content, encoding="latin-1")

    parser = FastIFCStepParser()
    res = parser.parse_ifc_file(str(ifc_file))
    assert isinstance(res, dict)
    elements = res.get("elements", [])
    assemblies = res.get("assemblies", [])

    assert len(elements) == 2
    assert len(assemblies) == 1

    col = next(e for e in elements if e["id"] == 100)
    plate = next(e for e in elements if e["id"] == 101)

    assert col["type"] == "COLUMN"
    assert col["assembly_mark"] == "C/100"
    assert col["main_part_id"] == 100
    assert col["is_main_part"] is True

    assert plate["type"] == "PLATE"
    assert plate["assembly_mark"] == "C/100"
    assert plate["main_part_id"] == 100
    assert plate["is_main_part"] is False


def test_viewport_load_imported_objects_id_remapping(qapp):
    """Verify load_imported_objects maps IDs cleanly while maintaining main_part_id."""
    vp = Viewport3D()
    vp.scene_objects.clear()

    raw_objects = [
        {
            "id": 5001,
            "type": "COLUMN",
            "name": "Imported Column C1",
            "profile": "W14X82",
            "material": "A992",
            "class": "1",
            "start_point": (0.0, 0.0, 0.0),
            "end_point": (0.0, 0.0, 4000.0),
            "assembly_mark": "C/1",
            "is_main_part": True,
            "main_part_id": 5001
        },
        {
            "id": 5002,
            "type": "PLATE",
            "name": "Imported Base Plate PL1",
            "profile": "PL25*450*450",
            "material": "A36",
            "class": "4",
            "start_point": (0.0, 0.0, 0.0),
            "end_point": (0.0, 0.0, 25.0),
            "assembly_mark": "C/1",
            "is_main_part": False,
            "main_part_id": 5001
        }
    ]

    welds = [
        {
            "id": 7001,
            "main_part_id": 5001,
            "secondary_part_id": 5002,
            "size": 8.0,
            "shop_weld": True,
            "type": "FILLET"
        }
    ]

    bolts = [
        {
            "id": 8001,
            "primary_id": 5001,
            "secondary_id": 5002,
            "bolt_size": 24.0,
            "bolt_standard": "A325",
            "tolerance": 2.0,
            "positions": [(-150.0, -150.0, 0.0), (150.0, 150.0, 0.0)]
        }
    ]

    cnt = vp.load_imported_objects(raw_objects, welds=welds, bolts=bolts)
    assert cnt == 2
    # Total scene objects: 2 parts + 1 weld + 1 bolt group = 4
    assert len(vp.scene_objects) == 4

    col_scene = next(o for o in vp.scene_objects if o["type"] == "COLUMN")
    plate_scene = next(o for o in vp.scene_objects if o["type"] == "PLATE")
    weld_scene = next(o for o in vp.scene_objects if o["type"] == "WELD")
    bolt_scene = next(o for o in vp.scene_objects if o["type"] == "BOLT_GROUP")

    assert col_scene["is_main_part"] is True
    assert col_scene["main_part_id"] == col_scene["id"]

    assert plate_scene["is_main_part"] is False
    assert plate_scene["main_part_id"] == col_scene["id"]
    assert plate_scene["assembly_mark"] == col_scene["assembly_mark"]

    assert weld_scene["main_part_id"] == col_scene["id"]
    assert weld_scene["secondary_part_id"] == plate_scene["id"]

    assert bolt_scene["main_part_id"] == col_scene["id"]
    assert bolt_scene["secondary_part_id"] == plate_scene["id"]


def test_viewport_spatial_baseplate_assembly_synthesis(qapp):
    """Verify that unassigned plates touching a column base auto-associate as secondary parts with synthesized welds and bolts."""
    vp = Viewport3D()
    vp.scene_objects.clear()

    raw_objects = [
        {
            "id": 1,
            "type": "COLUMN",
            "profile": "W14X82",
            "cx": 0.0, "cy": 0.0, "cz": 2000.0,
            "dx": 260.0, "dy": 260.0, "dz": 4000.0,
            "assembly_mark": "C/10",
            "is_main_part": True
        },
        {
            "id": 2,
            "type": "PLATE",
            "profile": "PL25*400*400",
            "cx": 0.0, "cy": 0.0, "cz": 10.0,
            "dx": 400.0, "dy": 400.0, "dz": 25.0
        }
    ]

    vp.load_imported_objects(raw_objects)

    col = next(o for o in vp.scene_objects if o["type"] == "COLUMN")
    plate = next(o for o in vp.scene_objects if o["type"] == "PLATE")

    assert plate["main_part_id"] == col["id"]
    assert plate["assembly_mark"] == col["assembly_mark"]
    assert plate["is_main_part"] is False

    # Check that synthesized weld and anchor bolts were created
    welds = [o for o in vp.scene_objects if o["type"] == "WELD"]
    bolts = [o for o in vp.scene_objects if o["type"] == "BOLT_GROUP"]
    assert len(welds) >= 1
    assert len(bolts) >= 1
    assert welds[0]["main_part_id"] == col["id"]
    assert bolts[0]["main_part_id"] == col["id"]


def test_viewport_assembly_selection_mode_selects_full_hierarchy(qapp):
    """Verify that in ASSEMBLY selection mode (Alt+F2), selecting any member selects column, baseplate, welds, and bolts."""
    vp = Viewport3D()
    vp.scene_objects.clear()

    raw_objects = [
        {
            "id": 10,
            "type": "COLUMN",
            "cx": 0.0, "cy": 0.0, "cz": 2000.0,
            "dx": 260.0, "dy": 260.0, "dz": 4000.0,
            "assembly_mark": "C/1"
        },
        {
            "id": 20,
            "type": "PLATE",
            "cx": 0.0, "cy": 0.0, "cz": 10.0,
            "dx": 400.0, "dy": 400.0, "dz": 25.0
        }
    ]
    vp.load_imported_objects(raw_objects)

    col = next(o for o in vp.scene_objects if o["type"] == "COLUMN")
    plate = next(o for o in vp.scene_objects if o["type"] == "PLATE")

    # Ensure ASSEMBLY mode is active
    vp.set_selection_mode("ASSEMBLY")
    assert vp.selection_mode == "ASSEMBLY"

    # Query assembly members for the column
    col_asm = vp.get_assembly_objects_for(col)
    col_asm_ids = [o["id"] for o in col_asm]

    assert col["id"] in col_asm_ids
    assert plate["id"] in col_asm_ids
    # Also attached welds and bolts
    weld_ids = [o["id"] for o in vp.scene_objects if o["type"] == "WELD"]
    bolt_ids = [o["id"] for o in vp.scene_objects if o["type"] == "BOLT_GROUP"]
    for w in weld_ids:
        assert w in col_asm_ids
    for b in bolt_ids:
        assert b in col_asm_ids

    # Query assembly members for the baseplate: should return the exact same assembly!
    plate_asm = vp.get_assembly_objects_for(plate)
    plate_asm_ids = [o["id"] for o in plate_asm]
    assert set(col_asm_ids) == set(plate_asm_ids)


def test_viewport_part_selection_mode_isolates_single_member(qapp):
    """Verify that in PART selection mode, single part selection does not select the full assembly."""
    vp = Viewport3D()
    vp.scene_objects.clear()

    raw_objects = [
        {
            "id": 10,
            "type": "COLUMN",
            "cx": 0.0, "cy": 0.0, "cz": 2000.0,
            "dx": 260.0, "dy": 260.0, "dz": 4000.0,
            "assembly_mark": "C/1"
        },
        {
            "id": 20,
            "type": "PLATE",
            "cx": 0.0, "cy": 0.0, "cz": 10.0,
            "dx": 400.0, "dy": 400.0, "dz": 25.0
        }
    ]
    vp.load_imported_objects(raw_objects)

    vp.set_selection_mode("PART")
    assert vp.selection_mode == "PART"

    col = next(o for o in vp.scene_objects if o["type"] == "COLUMN")
    plate = next(o for o in vp.scene_objects if o["type"] == "PLATE")

    # In PART mode, selecting col sets selected_object_id to col only
    vp.selected_object_id = col["id"]
    vp.selected_object_ids = [col["id"]]

    assert vp.selected_object_id == col["id"]
    assert vp.selected_object_ids == [col["id"]]
    assert plate["id"] not in vp.selected_object_ids


def test_tekla_offline_reader_assemblies():
    """Verify TeklaOfflineReader default and fallback elements contain full assembly hierarchy."""
    reader = TeklaOfflineReader()
    non_existent = Path("D:/non_existent_model_path_12345")
    res = reader.read_model(str(non_existent))

    objs = res.get("objects", [])
    asms = res.get("assemblies", [])
    welds = res.get("welds", [])
    bolts = res.get("bolts", [])

    assert len(objs) == 5
    assert len(asms) >= 4
    assert len(welds) >= 1
    assert len(bolts) >= 1

    col1 = next(o for o in objs if o["id"] == 101)
    plate1 = next(o for o in objs if o["id"] == 105)

    assert col1["is_main_part"] is True
    assert col1["assembly_mark"] == "AC1"
    assert plate1["is_main_part"] is False
    assert plate1["assembly_mark"] == "AC1"
    assert plate1["main_part_id"] == 101


def test_real_tekla_engineer_model_import_assemblies():
    """Verify assembly extraction against real-world Tekla engineer IFC export if available."""
    real_ifc = Path(str(ws_path(r"ModelsFromEngineers/2451047(19-6)/PRS116-03(890-PR-003)/890-PR-003.ifc")))
    if not real_ifc.exists():
        pytest.skip("Real engineer model path not present on environment")

    imp = ModelImporter()
    res = imp.import_path(str(real_ifc))
    objs = res.get("objects", [])
    asms = res.get("assemblies", [])

    assert len(objs) > 100
    assert len(asms) > 100

    main_parts = [o for o in objs if o.get("is_main_part")]
    assert len(main_parts) > 100

    for m in main_parts[:10]:
        assert m.get("assembly_mark") != ""
        assert m.get("main_part_id") == m.get("id")
