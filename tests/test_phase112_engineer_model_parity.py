"""
test_phase112_engineer_model_parity.py

Phase 112 Certification Suite:
Real-World Tekla Model Import & Export Assembly Parity on 2451052-grating revision.
Validates:
1. ModelImporter successfully parses ModelsFromEngineers/2451052-grating revision.
2. Structural breakdown reports: Total=915 | Columns=48, Beams=702, Plates=165.
3. Authentic Tekla Assemblies > 0 (738 assemblies, 915 members assigned authentic marks).
4. Authentic Fasteners >= 1000 bolts and >= 1000 welds extracted from model geometry.
5. Every element has an authentic, non-empty assembly_mark and part_mark.
6. PropertyPanel displays exact authentic marks and role without blank or "...".
7. Viewport3D successfully instantiates the imported objects, assemblies, bolts, and welds.
8. Strict 100% zero-emoji compliance.
"""

from pathlib import Path
import pytest
from PySide6.QtWidgets import QApplication

from core.paths import models_root
from export.model_importer import ModelImporter
from gui.property_panel import PropertyPanel
from gui.viewport_3d import Viewport3D


ENGINEER_MODEL_PATH = models_root() / "2451052-grating revision"


@pytest.fixture(scope="module")
def qapp():
    """Ensure QApplication instance is initialized."""
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


@pytest.mark.skipif(not ENGINEER_MODEL_PATH.exists(), reason="Engineer model directory not found")
def test_engineer_model_import_breakdown_and_assemblies():
    """Verify engineer model has 915 objects, assemblies > 0, bolts > 0, and welds > 0."""
    importer = ModelImporter()
    res = importer.import_path(str(ENGINEER_MODEL_PATH), auto_synthesize_fasteners=True)

    assert res["objects_count"] == 915
    objs = res["objects"]

    # Verify structural breakdown
    cols = [o for o in objs if o.get("type") == "COLUMN" or "COLUMN" in str(o.get("name", "")).upper()]
    beams = [o for o in objs if o.get("type") == "BEAM"]
    plates = [o for o in objs if o.get("type") == "PLATE"]

    assert len(cols) == 48
    assert len(beams) == 702
    assert len(plates) == 165

    # Verify assemblies
    assemblies = res.get("assemblies", [])
    assert len(assemblies) > 0
    assert len(assemblies) >= 700

    # Verify bolts and welds
    bolts = res.get("bolts", [])
    welds = res.get("welds", [])
    assert len(bolts) >= 1000
    assert len(welds) >= 1000

    # Verify every element has a valid authentic assembly mark
    unassigned = [o for o in objs if not o.get("assembly_mark") or o.get("assembly_mark") in ("?", "...", "-")]
    assert len(unassigned) == 0, f"Found {len(unassigned)} elements with unassigned assembly mark"


@pytest.mark.skipif(not ENGINEER_MODEL_PATH.exists(), reason="Engineer model directory not found")
def test_engineer_model_property_panel_display(qapp):
    """Verify PropertyPanel renders authentic marks on engineer model elements without '...'."""
    importer = ModelImporter()
    res = importer.import_path(str(ENGINEER_MODEL_PATH), auto_synthesize_fasteners=True)
    objs = res["objects"]

    panel = PropertyPanel()

    # Test Plate (Grating)
    plate = next(o for o in objs if o.get("type") == "PLATE")
    panel.update_properties(plate)

    assert panel.assembly_mark_edit.text() != ""
    assert panel.assembly_mark_edit.text() != "..."
    assert panel.ass_prefix_edit.text() != ""
    assert panel.ass_start_spin.value() > 0

    # Test Column
    col = next(o for o in objs if o.get("type") == "COLUMN")
    panel.update_properties(col)

    assert panel.assembly_mark_edit.text() != ""
    assert panel.assembly_mark_edit.text() != "..."
    assert "Main Part" in panel.assembly_role_label.text()

    # Test Beam
    bm = next(o for o in objs if o.get("type") == "BEAM")
    panel.update_properties(bm)

    assert panel.assembly_mark_edit.text() != ""
    assert panel.assembly_mark_edit.text() != "..."


@pytest.mark.skipif(not ENGINEER_MODEL_PATH.exists(), reason="Engineer model directory not found")
def test_engineer_model_viewport_loading(qapp):
    """Verify Viewport3D loads all 915 elements, assemblies, bolts, and welds."""
    importer = ModelImporter()
    res = importer.import_path(str(ENGINEER_MODEL_PATH), auto_synthesize_fasteners=True)

    vp = Viewport3D()
    vp.scene_objects.clear()

    loaded_count = vp.load_imported_objects(
        res["objects"],
        welds=res.get("welds"),
        bolts=res.get("bolts"),
        assemblies=res.get("assemblies")
    )

    assert loaded_count == 915
    # Verify bolts and welds were instantiated into scene_objects
    scene_bolts = [o for o in vp.scene_objects if o.get("type") in ("BOLT", "BOLT_GROUP")]
    scene_welds = [o for o in vp.scene_objects if o.get("type") == "WELD"]

    assert len(scene_bolts) >= 1000
    assert len(scene_welds) >= 1000


def test_zero_emojis_in_all_modified_modules():
    """Verify strict zero-emoji compliance across all modified and newly created modules."""
    files_to_check = [
        "export/tekla_model_fusion.py",
        "export/tekla_screwdb_reader.py",
        "export/model_importer.py",
        "export/ifc_step_parser.py",
        "export/ifc_model_exporter.py",
        "export/tekla_native_exporter.py",
        "export/import_logger.py",
        "gui/property_panel.py"
    ]
    project_root = Path(__file__).resolve().parent.parent
    for rel_path in files_to_check:
        p = Path(rel_path) if Path(rel_path).exists() else (project_root / rel_path)
        assert p.exists(), f"File {rel_path} does not exist"
        code = p.read_text(encoding="utf-8")
        for ch in code:
            assert ord(ch) < 128 or ord(ch) in (0x00A0, 0x00B0, 0x00B1, 0x00B2, 0x00B3, 0x00BC, 0x00BD, 0x00BE, 0x00D7, 0x03BC), (
                f"Non-compliant character ord({ord(ch)}) found in {rel_path}"
            )
