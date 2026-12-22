"""
tests/test_phase193_198_ifc4_certified_suite.py

Verification suite for Milestone M (Phases 193 - 198):
Tekla Structures 2022 Certified IFC4 & IFC2x3 Express Engine.
Covers ISO 10303-21 STEP physical file generation, swept solid representations,
standard PSets & Quantities (Qto_*), spatial structure hierarchy, STEP parsing,
and headless UI dialog.
Strictly adheres to Zero-Emoji Policy.
"""

import pytest
import os
from PySide6.QtWidgets import QApplication

from core.ifc4_certified_engine import (
    IfcExportEngine,
    IfcImportParser,
    IfcSchemaVersion,
    IfcModelContext,
    IfcStepEntity,
)
from gui.dialogs.ifc_export_dialog import IfcExportDialog


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance()
    if not app:
        app = QApplication([])
    return app


def test_phase193_ifc_step_header_and_schemas():
    """Phase 193: Verifies ISO 10303-21 header generation for IFC4 and IFC2X3."""
    engine4 = IfcExportEngine(schema=IfcSchemaVersion.IFC4, project_name="Test IFC4")
    out4 = engine4.export_model_to_step([])
    assert "ISO-10303-21;" in out4
    assert "FILE_SCHEMA(('IFC4'));" in out4
    assert "ViewDefinition [DesignTransferView_V1.0]" in out4

    engine2x3 = IfcExportEngine(schema=IfcSchemaVersion.IFC2X3, project_name="Test IFC2x3")
    out2x3 = engine2x3.export_model_to_step([])
    assert "FILE_SCHEMA(('IFC2X3'));" in out2x3


def test_phase194_ifc_swept_solid_geometry_and_profiles():
    """Phase 194: Verifies IfcExtrudedAreaSolid, IfcIShapeProfileDef, and IfcLocalPlacement."""
    engine = IfcExportEngine(schema=IfcSchemaVersion.IFC4)
    parts = [
        {
            "id": 101,
            "type": "BEAM",
            "profile": "HEA300",
            "material": "S355JR",
            "start_point": (0.0, 0.0, 0.0),
            "end_point": (6000.0, 0.0, 0.0),
        }
    ]
    step_out = engine.export_model_to_step(parts)

    assert "IFCISHAPEPROFILEDEF" in step_out
    assert "IFCEXTRUDEDAREASOLID" in step_out
    assert "IFCSHAPEREPRESENTATION" in step_out
    assert "IFCBEAM" in step_out


def test_phase195_ifc_property_sets_and_qto():
    """Phase 195: Verifies standard PSets (Pset_BeamCommon) and Qto base quantities."""
    engine = IfcExportEngine(schema=IfcSchemaVersion.IFC4)
    parts = [
        {
            "id": 201,
            "type": "BEAM",
            "profile": "IPE200",
            "material": "S235JR",
            "start_point": (0.0, 0.0, 0.0),
            "end_point": (4500.0, 0.0, 0.0),
        }
    ]
    step_out = engine.export_model_to_step(parts)

    assert "Pset_BeamCommon" in step_out
    assert "Qto_BeamBaseQuantities" in step_out
    assert "IFCQUANTITYLENGTH" in step_out
    assert "4500" in step_out
    assert "IFCRELDEFINESBYPROPERTIES" in step_out


def test_phase196_ifc_spatial_structure_hierarchy():
    """Phase 196: Verifies spatial containment hierarchy: Project -> Site -> Building -> Storey."""
    engine = IfcExportEngine(schema=IfcSchemaVersion.IFC4)
    parts = [
        {
            "id": 301,
            "type": "COLUMN",
            "profile": "HEB240",
            "material": "S355JR",
            "start_point": (0.0, 0.0, 0.0),
            "end_point": (0.0, 0.0, 3600.0),
        }
    ]
    step_out = engine.export_model_to_step(parts)

    assert "IFCPROJECT" in step_out
    assert "IFCSITE" in step_out
    assert "IFCBUILDING" in step_out
    assert "IFCBUILDINGSTOREY" in step_out
    assert "IFCRELAGGREGATES" in step_out
    assert "IFCRELCONTAINEDINSPATIALSTRUCTURE" in step_out


def test_phase197_ifc_step_parser_and_roundtrip():
    """Phase 197: Verifies STEP parser extraction and roundtrip type identification."""
    engine = IfcExportEngine(schema=IfcSchemaVersion.IFC4)
    parts = [
        {
            "id": 401,
            "type": "BEAM",
            "profile": "HEA200",
            "material": "S355JR",
            "start_point": (0.0, 0.0, 0.0),
            "end_point": (5000.0, 0.0, 0.0),
        },
        {
            "id": 402,
            "type": "COLUMN",
            "profile": "HEB200",
            "material": "S355JR",
            "start_point": (0.0, 0.0, 0.0),
            "end_point": (0.0, 0.0, 3000.0),
        }
    ]
    step_text = engine.export_model_to_step(parts)

    parser = IfcImportParser(step_text)
    assert parser.schema == "IFC4"

    beams = parser.get_elements_of_type("IFCBEAM")
    columns = parser.get_elements_of_type("IFCCOLUMN")

    assert len(beams) == 1
    assert len(columns) == 1


def test_phase198_ifc_export_dialog_headless(qapp):
    """Phase 198: Verifies headless IfcExportDialog preview generation and export signal."""
    parts = [
        {
            "id": 501,
            "type": "BEAM",
            "profile": "HEA300",
            "material": "S355JR",
            "start_point": (0.0, 0.0, 0.0),
            "end_point": (6000.0, 0.0, 0.0),
        }
    ]
    dlg = IfcExportDialog(parts_data=parts)
    assert dlg.tabs.count() == 3

    # Generate preview
    dlg._on_generate_preview()
    preview_txt = dlg.txt_preview.toPlainText()
    assert "ISO-10303-21" in preview_txt
    assert "IFCBEAM" in preview_txt

    # Export execution
    exported = []
    dlg.export_completed.connect(lambda txt: exported.append(txt))
    dlg._on_export()
    assert len(exported) == 1
    assert "FILE_SCHEMA(('IFC4'))" in exported[0]


def test_zero_emojis_in_source():
    """Enforces zero emojis in Milestone M source files."""
    files_to_check = [
        os.path.join(os.path.dirname(__file__), "..", "core", "ifc4_certified_engine.py"),
        os.path.join(os.path.dirname(__file__), "..", "gui", "dialogs", "ifc_export_dialog.py"),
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
