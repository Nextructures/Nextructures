import sys as _sys
from pathlib import Path as _PathsPath
_openbim_root = _PathsPath(__file__).resolve().parent
while _openbim_root != _openbim_root.parent and not (_openbim_root / 'core' / 'paths.py').exists():
    _openbim_root = _openbim_root.parent
if str(_openbim_root) not in _sys.path:
    _sys.path.insert(0, str(_openbim_root))
from core.paths import ws_path
# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path
import pytest

from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QColor

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from gui.viewport_3d import Viewport3D
from gui.main_window import MainWindow
from export.model_importer import ModelImporter
from export.tekla_offline_reader import TeklaOfflineReader

ENGINEER_MODEL_PATH = Path(str(ws_path(r"ModelsFromEngineers/2451052-grating revision/2451052-(890-PR-008)-IFF")))


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_reset_viewport_and_project_state(qapp):
    """Verify that _reset_viewport_and_project_state cleanly flushes all viewport, grid, and project metadata."""
    win = MainWindow()
    vp = win.viewport

    # Simulate dirty active project state
    vp.scene_objects = [
        {"id": 101, "type": "COLUMN", "cx": 100.0, "cy": 200.0, "cz": 300.0, "dx": 300.0, "dy": 300.0, "dz": 4000.0}
    ]
    vp.model_offset = (450000.0, 320000.0, 5000.0)
    vp.work_area = (0.0, 0.0, 0.0, 10000.0, 10000.0, 5000.0)
    vp.rotation_point_3d = (5000.0, 5000.0, 2500.0)
    vp.selected_object_ids = [101]
    vp.selected_object_id = 101
    vp.grid_system = [{"label": "A", "start": (0, 0, 0), "end": (10000, 0, 0)}]
    win._project_properties = {"project_name": "Old Project", "job_number": "OLD-001"}
    win.current_project_name = "Old Project"
    win.current_filepath = "D:/Old/model.db1"

    # Execute comprehensive reset
    win._reset_viewport_and_project_state()

    assert len(vp.scene_objects) == 0
    assert vp.model_offset == (0.0, 0.0, 0.0)
    assert vp.work_area is None
    assert vp.rotation_point_3d == (0.0, 0.0, 0.0)
    assert vp.selected_object_ids == []
    assert vp.selected_object_id is None
    assert vp.grid_system == []
    assert win._project_properties == {}
    assert win.current_project_name == ""
    assert win.current_filepath is None


def test_import_model_with_existing_project_open_centers_cleanly(qapp):
    """Verify that loading a new model when a project is already open resets offset and centers new model."""
    vp = Viewport3D()

    # Model 1 is open at large coordinate cluster
    model1_objs = [
        {"id": 1, "type": "COLUMN", "cx": 100000.0, "cy": 100000.0, "cz": 5000.0, "dx": 300, "dy": 300, "dz": 4000},
        {"id": 2, "type": "COLUMN", "cx": 120000.0, "cy": 120000.0, "cz": 5000.0, "dx": 300, "dy": 300, "dz": 4000},
    ]
    vp.load_imported_objects(model1_objs, clear_existing=True)
    assert vp.model_offset[0] == 110000.0

    # Model 2 is imported into the session at a completely different site coordinate cluster
    model2_objs = [
        {"id": 10, "type": "COLUMN", "cx": 500000.0, "cy": 400000.0, "cz": 1000.0, "dx": 400, "dy": 400, "dz": 6000},
        {"id": 20, "type": "COLUMN", "cx": 520000.0, "cy": 420000.0, "cz": 1000.0, "dx": 400, "dy": 400, "dz": 6000},
    ]
    # Import Model 2 with clear_existing=True (standard model opening behavior)
    vp.load_imported_objects(model2_objs, clear_existing=True)

    # Offset must now be recalculated purely from Model 2 (510000, 410000, 1000)
    assert vp.model_offset[0] == 510000.0
    assert vp.model_offset[1] == 410000.0
    assert vp.model_offset[2] == 1000.0

    # Scene objects must contain only Model 2 objects centered around (0, 0)
    assert len(vp.scene_objects) == 2
    assert vp.scene_objects[0]["cx"] == -10000.0
    assert vp.scene_objects[1]["cx"] == 10000.0


def test_import_cad_drawing_into_existing_project_maintains_alignment(qapp):
    """Verify that importing CAD drawing with clear_existing=False aligns newly added entities to active project offset."""
    vp = Viewport3D()

    # Active Project has model offset (100000, 200000, 5000)
    active_project_objs = [
        {"id": 1, "type": "COLUMN", "cx": 100000.0, "cy": 200000.0, "cz": 5000.0, "dx": 300, "dy": 300, "dz": 4000}
    ]
    vp.load_imported_objects(active_project_objs, clear_existing=True)
    assert vp.model_offset == (100000.0, 200000.0, 5000.0)
    assert vp.scene_objects[0]["cx"] == 0.0

    # User imports CAD reference model at raw site coordinate (105000, 205000, 5000)
    cad_reference_objs = [
        {"id": 999, "type": "BEAM", "cx": 105000.0, "cy": 205000.0, "cz": 5000.0, "dx": 5000, "dy": 200, "dz": 300}
    ]
    vp.load_imported_objects(cad_reference_objs, clear_existing=False)

    # Total scene objects should now be 2
    assert len(vp.scene_objects) == 2

    # Existing object was NOT shifted or disrupted
    assert vp.scene_objects[0]["cx"] == 0.0

    # CAD object was shifted by active project's model_offset to sit at (+5000, +5000, 0)
    cad_scene = next(o for o in vp.scene_objects if o["original_id"] == 999)
    assert cad_scene["cx"] == 5000.0
    assert cad_scene["cy"] == 5000.0
    assert cad_scene["cz"] == 0.0


def test_fit_work_area_full_extents_without_clipping(qapp):
    """Verify that fit_work_area_to_entire_model calculates bounds covering full start/end points and extents."""
    vp = Viewport3D()
    vp.resize(1920, 1080)

    # A girder from (0, 0, 0) to (20000, 0, 0) centered at (10000, 0, 0)
    # A column from (0, 0, 0) to (0, 0, 12000) centered at (0, 0, 6000)
    objs = [
        {
            "id": 1,
            "type": "BEAM",
            "cx": 10000.0, "cy": 0.0, "cz": 0.0,
            "dx": 20000.0, "dy": 300.0, "dz": 600.0,
            "start_point": (0.0, 0.0, 0.0),
            "end_point": (20000.0, 0.0, 0.0)
        },
        {
            "id": 2,
            "type": "COLUMN",
            "cx": 0.0, "cy": 0.0, "cz": 6000.0,
            "dx": 400.0, "dy": 400.0, "dz": 12000.0,
            "start_point": (0.0, 0.0, 0.0),
            "end_point": (0.0, 0.0, 12000.0)
        }
    ]
    vp.load_imported_objects(objs, clear_existing=True)
    vp.fit_work_area_to_entire_model(update_view=False)

    assert vp.work_area is not None
    min_x, min_y, min_z, max_x, max_y, max_z = vp.work_area

    # Check that work area fully bounds the 20m girder and 12m column with padding
    for o in vp.scene_objects:
        if o.get("start_point") and o.get("end_point"):
            sp = o["start_point"]
            ep = o["end_point"]
            assert min_x <= sp[0] <= max_x
            assert min_x <= ep[0] <= max_x
            assert min_z <= sp[2] <= max_z
            assert min_z <= ep[2] <= max_z


def test_default_import_does_not_synthesize_fake_anchor_bolts(qapp):
    """Verify that auto_synthesize_fasteners=False prevents fake anchor bolts and welds on plates."""
    vp = Viewport3D()
    raw_objs = [
        {
            "id": 1,
            "type": "COLUMN",
            "cx": 0.0, "cy": 0.0, "cz": 2000.0,
            "dx": 300.0, "dy": 300.0, "dz": 4000.0,
            "start_point": (0.0, 0.0, 0.0),
            "end_point": (0.0, 0.0, 4000.0),
            "assembly_mark": "C/1",
            "is_main_part": True
        },
        {
            "id": 2,
            "type": "PLATE",
            "cx": 0.0, "cy": 0.0, "cz": 10.0,
            "dx": 500.0, "dy": 500.0, "dz": 20.0,
            "start_point": (0.0, 0.0, 0.0),
            "end_point": (0.0, 0.0, 20.0),
            "assembly_mark": None,
            "main_part_id": None
        }
    ]
    # Default import: auto_synthesize_fasteners is False
    vp.load_imported_objects(raw_objs, clear_existing=True, auto_synthesize_fasteners=False)

    bolt_groups = [o for o in vp.scene_objects if o.get("type") == "BOLT_GROUP"]
    welds = [o for o in vp.scene_objects if o.get("type") == "WELD"]

    assert len(bolt_groups) == 0, "Fake anchor bolt groups must never be synthesized by default"
    assert len(welds) == 0, "Fake shop welds must never be synthesized by default"


def test_tekla_project_info_metadata_parity():
    """Verify that TeklaOfflineReader and ModelImporter parse authentic project info from TeklaStructuresModel.xml."""
    assert ENGINEER_MODEL_PATH.exists()

    reader = TeklaOfflineReader()
    model_data = reader.read_model(str(ENGINEER_MODEL_PATH))

    assert "project_info" in model_data
    pinfo = model_data["project_info"]
    assert pinfo["project_name"] == "2451052-(890-PR-008)-IFF"
    assert pinfo["engineer"] == "PKG1"
    assert pinfo["version"] == "2022 Service Pack 14"
    assert pinfo["environment"] == "uk"

    importer = ModelImporter()
    res = importer.import_path(str(ENGINEER_MODEL_PATH))
    assert "project_info" in res
    assert res["project_info"]["project_name"] == "2451052-(890-PR-008)-IFF"
    assert res["project_info"]["engineer"] == "PKG1"


def test_strict_zero_emoji_and_ascii_purity():
    """Verify zero emoji and pure ASCII bytes (< 128) across all updated source files."""
    files_to_check = [
        PROJECT_ROOT / "gui" / "viewport_3d.py",
        PROJECT_ROOT / "gui" / "main_window.py",
        PROJECT_ROOT / "export" / "tekla_offline_reader.py",
        PROJECT_ROOT / "export" / "model_importer.py",
        PROJECT_ROOT / "NexTructures.py",
        Path(__file__)
    ]
    for p in files_to_check:
        with open(p, "rb") as f:
            raw = f.read()
        for idx, b in enumerate(raw):
            assert b < 128, f"Non-ASCII byte {b} at index {idx} in {p.name}"
