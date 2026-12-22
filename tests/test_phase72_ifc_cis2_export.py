"""
tests/test_phase72_ifc_cis2_export.py

Comprehensive Automated Test Suite for Phase 72:
- Pure-Python IFC 2x3 & IFC4 ISO-10303-21 STEP physical model generation
- Spatial hierarchy (IfcProject -> IfcSite -> IfcBuilding -> IfcBuildingStorey)
- Profile definitions (I-shape, hollow, plate) and SweptSolid / FacetedBrep geometries
- Assemblies (IfcElementAssembly + IfcRelAggregates) and Spatial Containment
- Standard Property Sets (Pset_*Common) and Tekla UDAs (Phase, Class, Marks)
- FastIFCStepParser round-trip model extraction
- AISC CIS/2 (CIMsteel Integration Standards Release 1.1) Detailing Export
- German BVBS 2D/3D CNC Rebar cutting & bending machine exchange
- Interactive CAD ExportModelDialog UI, tab switching, filtering, and signals
- MainWindow Ribbon EXPORT tab and Backstage menu integration
- Strict zero-emoji compliance verification
"""

import os
import re
import pytest
from pathlib import Path
from PySide6.QtWidgets import QApplication

from export.ifc_model_exporter import IfcModelExporter, compress_guid
from export.cis2_exporter import CIS2Exporter
from export.rebar_bvbs_exporter import RebarBVBSExporter, RebarBar
from export.ifc_step_parser import FastIFCStepParser
from gui.dialogs.export_model_dialog import ExportModelDialog
from core.structural_elements import (
    StructuralBeam, StructuralColumn, ContourPlate, Assembly, Point3D
)


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_ifc2x3_step_header_and_spatial_structure(tmp_path):
    exporter = IfcModelExporter(schema="IFC2X3")
    elements = [
        {
            "id": 1, "name": "COL_1", "type": "COLUMN", "profile": "HEA300",
            "material": "S355JR", "start_point": (0, 0, 0), "end_point": (0, 0, 4000),
            "part_mark": "c1", "assembly_number": "A-C1"
        }
    ]
    out_file = str(tmp_path / "test_model_2x3.ifc")
    ifc_str = exporter.export_model(
        elements,
        file_path=out_file,
        schema="IFC2X3",
        project_name="Warehouse Phase 1",
        site_name="North Site",
        building_name="Plant Building",
        storey_name="Ground Floor",
        storey_elevation=0.0
    )

    assert os.path.exists(out_file)
    assert "ISO-10303-21;" in ifc_str
    assert "HEADER;" in ifc_str
    assert "FILE_SCHEMA(('IFC2X3'));" in ifc_str
    assert "ViewDefinition [CoordinationView_V2.0]" in ifc_str
    assert "IFCPROJECT" in ifc_str
    assert "IFCSITE" in ifc_str
    assert "IFCBUILDING" in ifc_str
    assert "IFCBUILDINGSTOREY" in ifc_str
    assert "IFCRELAGGREGATES" in ifc_str
    assert "IFCUNITASSIGNMENT" in ifc_str
    assert "END-ISO-10303-21;" in ifc_str


def test_ifc4_profile_and_swept_solid_generation(tmp_path):
    exporter = IfcModelExporter(schema="IFC4")
    elements = [
        {
            "id": 10, "name": "ROOF_BEAM", "type": "BEAM", "profile": "IPE400",
            "material": "S355JR", "start_point": (0, 0, 4000), "end_point": (9000, 0, 4000),
            "part_mark": "b10", "assembly_number": "A-B10"
        },
        {
            "id": 11, "name": "MAIN_COL", "type": "COLUMN", "profile": "W14X90",
            "material": "A992", "start_point": (0, 0, 0), "end_point": (0, 0, 4000),
            "part_mark": "c10", "assembly_number": "A-C10"
        }
    ]
    out_file = str(tmp_path / "test_model_ifc4.ifc")
    ifc_str = exporter.export_model(elements, file_path=out_file, schema="IFC4")

    assert "FILE_SCHEMA(('IFC4'));" in ifc_str
    assert "IFCBEAM" in ifc_str
    assert ".BEAM." in ifc_str
    assert "IFCCOLUMN" in ifc_str
    assert ".COLUMN." in ifc_str
    assert "IFCISHAPEPROFILEDEF" in ifc_str
    assert "IFCEXTRUDEDAREASOLID" in ifc_str
    assert "IFCSHAPEREPRESENTATION" in ifc_str
    assert "IFCLOCALPLACEMENT" in ifc_str


def test_ifc_faceted_brep_plate_generation(tmp_path):
    exporter = IfcModelExporter(schema="IFC2X3")
    elements = [
        {
            "id": 20, "name": "BASE_PLATE", "type": "PLATE", "profile": "PL25*400*400",
            "material": "S275JR",
            "contour_points": [
                (-200.0, -200.0, 0.0),
                (200.0, -200.0, 0.0),
                (200.0, 200.0, 0.0),
                (-200.0, 200.0, 0.0)
            ],
            "part_mark": "p1", "assembly_number": "A-C1"
        }
    ]
    out_file = str(tmp_path / "test_plate.ifc")
    ifc_str = exporter.export_model(elements, file_path=out_file)

    assert "IFCPLATE" in ifc_str
    assert "IFCFACETEDBREP" in ifc_str
    assert "IFCCLOSEDSHELL" in ifc_str
    assert "IFCFACE" in ifc_str
    assert "IFCPOLYLOOP" in ifc_str


def test_ifc_assemblies_and_aggregates(tmp_path):
    exporter = IfcModelExporter()
    elements = [
        {
            "id": 1, "name": "COL_SHAFT", "type": "COLUMN", "profile": "HEA300",
            "material": "S355JR", "start_point": (0, 0, 0), "end_point": (0, 0, 4000),
            "part_mark": "m1", "assembly_number": "A-C1"
        },
        {
            "id": 2, "name": "BASEPLATE", "type": "PLATE", "profile": "PL20*350",
            "material": "S275JR", "contour_points": [(-175, -175, 0), (175, -175, 0), (175, 175, 0), (-175, 175, 0)],
            "part_mark": "p1", "assembly_number": "A-C1"
        }
    ]
    ifc_str = exporter.export_model(elements)

    assert "IFCELEMENTASSEMBLY" in ifc_str
    assert "'A-C1'" in ifc_str
    assert ".ASSEMBLY." in ifc_str
    assert "IFCRELAGGREGATES" in ifc_str
    assert "IFCRELCONTAINEDINSPATIALSTRUCTURE" in ifc_str


def test_ifc_property_sets_and_udas(tmp_path):
    exporter = IfcModelExporter()
    elements = [
        {
            "id": 1, "name": "BEAM_1", "type": "BEAM", "profile": "HEA300",
            "material": "S355JR", "start_point": (0, 0, 4000), "end_point": (6000, 0, 4000),
            "part_mark": "bm1", "assembly_number": "A-B1", "phase": 2, "class": "3"
        }
    ]
    ifc_str = exporter.export_model(elements, include_psets=True, include_udas=True)

    assert "Pset_BeamCommon" in ifc_str
    assert "Tekla Common" in ifc_str
    assert "IFCPROPERTYSINGLEVALUE('Reference'" in ifc_str
    assert "IFCPROPERTYSINGLEVALUE('LoadBearing'" in ifc_str
    assert "IFCPROPERTYSINGLEVALUE('Phase'" in ifc_str
    assert "IFCPROPERTYSINGLEVALUE('PartMark'" in ifc_str
    assert "IFCRELDEFINESBYPROPERTIES" in ifc_str


def test_ifc_roundtrip_with_fast_step_parser(tmp_path):
    """Verify that our generated IFC file round-trips 100% cleanly into FastIFCStepParser."""
    exporter = IfcModelExporter(schema="IFC2X3")
    elements = [
        {
            "id": 101, "name": "COLUMN_C1", "type": "COLUMN", "profile": "HEA300",
            "material": "S355JR", "start_point": (0, 0, 0), "end_point": (0, 0, 4000),
            "part_mark": "c1", "assembly_number": "A-C1"
        },
        {
            "id": 102, "name": "BEAM_B1", "type": "BEAM", "profile": "IPE400",
            "material": "S355JR", "start_point": (0, 0, 4000), "end_point": (6000, 0, 4000),
            "part_mark": "b1", "assembly_number": "A-B1"
        },
        {
            "id": 103, "name": "BASE_PLATE", "type": "PLATE", "profile": "PL20*350",
            "material": "S275JR", "contour_points": [(-175, -175, 0), (175, -175, 0), (175, 175, 0), (-175, 175, 0)],
            "part_mark": "p1", "assembly_number": "A-C1"
        }
    ]
    out_ifc = str(tmp_path / "roundtrip.ifc")
    exporter.export_model(elements, file_path=out_ifc)

    parser = FastIFCStepParser()
    res = parser.parse_ifc_file(out_ifc)
    parsed_elems = res.get("elements", [])

    assert len(parsed_elems) == 3
    types = [e["type"] for e in parsed_elems]
    assert "COLUMN" in types
    assert "BEAM" in types
    assert "PLATE" in types

    col = next(e for e in parsed_elems if e["type"] == "COLUMN")
    assert col["assembly_mark"] == "A-C1"


def test_cis2_step_generation(tmp_path):
    exporter = CIS2Exporter()
    elements = [
        {
            "name": "COL_1", "type": "COLUMN", "profile": "W14X90", "material": "A992",
            "start_point": (0, 0, 0), "end_point": (0, 0, 4000),
            "part_mark": "c1", "assembly_number": "A-C1"
        },
        {
            "name": "BEAM_1", "type": "BEAM", "profile": "W16X40", "material": "A992",
            "start_point": (0, 0, 4000), "end_point": (6000, 0, 4000),
            "part_mark": "b1", "assembly_number": "A-B1"
        }
    ]
    out_stp = str(tmp_path / "model.stp")
    stp_str = exporter.export_cis2(elements, file_path=out_stp, model_name="Industrial_Portal_Frame")

    assert os.path.exists(out_stp)
    assert "FILE_SCHEMA(('STRUCTURAL_FRAME_SCHEMA'));" in stp_str
    assert "CIMsteel Integration Standards (CIS/2) Release 1.1" in stp_str
    assert "SECTION_PROFILE_I" in stp_str
    assert "DESIGN_PART" in stp_str
    assert "LOCATED_PART" in stp_str
    assert "ASSEMBLY" in stp_str
    assert "STRUCTURAL_FRAME" in stp_str
    assert "END-ISO-10303-21;" in stp_str


def test_bvbs_rebar_generation_and_checksum(tmp_path):
    exporter = RebarBVBSExporter()
    bars = [
        exporter.create_straight_bar("B101", 16.0, 6000.0, quantity=30),
        exporter.create_l_bar("L102", 12.0, leg1=500.0, leg2=1500.0, quantity=20),
        exporter.create_u_stirrup("S103", 10.0, width=350.0, height=650.0, quantity=50),
        exporter.create_closed_tie("T104", 12.0, width=400.0, height=400.0, quantity=40)
    ]

    out_abs = str(tmp_path / "rebar_schedule.abs")
    bvbs_str = exporter.export_bvbs(bars, project_name="Pier_Foundation", file_path=out_abs)

    assert os.path.exists(out_abs)
    assert "BF2D" in bvbs_str
    assert "p@B101@" in bvbs_str
    assert "p@L102@" in bvbs_str
    assert "p@S103@" in bvbs_str
    assert "p@T104@" in bvbs_str
    assert "v@6000@" in bvbs_str
    assert "w@90@" in bvbs_str
    assert "w@135@" in bvbs_str
    assert "C@" in bvbs_str


def test_export_model_dialog_ui_and_filtering(qapp, tmp_path):
    elements = [
        {"id": 1, "type": "COLUMN", "profile": "HEA300", "name": "C1"},
        {"id": 2, "type": "BEAM", "profile": "IPE400", "name": "B1"},
        {"id": 3, "type": "PLATE", "profile": "PL20", "name": "P1"}
    ]
    dlg = ExportModelDialog(scene_objects=elements)

    # Initial state
    assert dlg.tab_widget.count() == 3
    assert dlg.tab_widget.tabText(0) == "IFC Model (.ifc)"
    assert dlg.tab_widget.tabText(1) == "CIS/2 Steel (.stp)"
    assert dlg.tab_widget.tabText(2) == "BVBS Rebar (.abs)"

    # Test tab switching updates destination file extension
    dlg.tab_widget.setCurrentIndex(1)
    assert dlg.txt_dest.text().endswith(".stp")

    dlg.tab_widget.setCurrentIndex(2)
    assert dlg.txt_dest.text().endswith(".abs")

    dlg.tab_widget.setCurrentIndex(0)
    assert dlg.txt_dest.text().endswith(".ifc")

    # Test element filtering
    dlg.chk_cols.setChecked(False)
    filtered = dlg._filter_elements()
    assert len(filtered) == 2
    assert not any(e["type"] == "COLUMN" for e in filtered)

    dlg.chk_cols.setChecked(True)
    dlg.close()


def test_export_dialog_execution_ifc_and_cis2(qapp, tmp_path):
    elements = [
        {
            "id": 1, "name": "COL_1", "type": "COLUMN", "profile": "HEA300",
            "material": "S355JR", "start_point": (0, 0, 0), "end_point": (0, 0, 4000),
            "part_mark": "c1", "assembly_number": "A-C1"
        }
    ]
    dlg = ExportModelDialog(scene_objects=elements)

    # Export IFC
    target_ifc = str(tmp_path / "dialog_export.ifc")
    dlg.txt_dest.setText(target_ifc)
    dlg.tab_widget.setCurrentIndex(0)

    emitted = []
    dlg.export_completed.connect(lambda p, f: emitted.append((p, f)))

    res_path = dlg.execute_export()
    assert res_path == target_ifc
    assert os.path.exists(target_ifc)
    assert len(emitted) == 1
    assert emitted[0][1] in ("IFC2X3", "IFC4")

    # Export CIS/2
    target_stp = str(tmp_path / "dialog_export.stp")
    dlg.txt_dest.setText(target_stp)
    dlg.tab_widget.setCurrentIndex(1)
    res_stp = dlg.execute_export()
    assert res_stp == target_stp
    assert os.path.exists(target_stp)
    assert len(emitted) == 2
    assert emitted[1][1] == "CIS/2"

    dlg.close()


def test_structural_elements_object_input_direct(tmp_path):
    """Test exporting directly from core.structural_elements classes."""
    b = StructuralBeam(Point3D(0, 0, 4000), Point3D(6000, 0, 4000))
    b.name = "MAIN_GIRDER"
    b.profile_string = "IPE450"
    b.material_string = "S355JR"
    b.set_part_mark("mg1")

    c = StructuralColumn(Point3D(0, 0, 0), Point3D(0, 0, 4000))
    c.name = "COLUMN_C1"
    c.profile_string = "HEA300"
    c.material_string = "S355JR"
    c.set_part_mark("col1")

    p = ContourPlate()
    p.name = "CAP_PLATE"
    p.profile_string = "PL20*300"
    p.material_string = "S275JR"
    p.add_contour_point(Point3D(-150, -150, 4000))
    p.add_contour_point(Point3D(150, -150, 4000))
    p.add_contour_point(Point3D(150, 150, 4000))
    p.add_contour_point(Point3D(-150, 150, 4000))
    p.set_part_mark("cp1")

    assy = Assembly(id=1, name="COLUMN_ASSEMBLY")
    assy.set_assembly_mark("A-COL1")
    assy.set_main_part(c)
    assy.add_secondary(p)

    exporter = IfcModelExporter(schema="IFC2X3")
    out_file = str(tmp_path / "native_objects.ifc")
    ifc_str = exporter.export_model([c, b, p], file_path=out_file)

    assert os.path.exists(out_file)
    assert "IFCBEAM" in ifc_str
    assert "IFCCOLUMN" in ifc_str
    assert "IFCPLATE" in ifc_str
    assert "IFCELEMENTASSEMBLY" in ifc_str
    assert "'A-COL1'" in ifc_str


def test_main_window_export_integration(qapp):
    from gui.main_window import MainWindow
    win = MainWindow()

    assert hasattr(win, "_open_export_manager_dialog")
    assert hasattr(win, "_export_ifc_dialog")
    assert hasattr(win, "_export_cis2_dialog")
    assert hasattr(win, "_export_bvbs_dialog")

    # Check Ribbon tab EXPORT exists
    tab_titles = [win.ribbon_tabs.tabText(i) for i in range(win.ribbon_tabs.count())]
    assert "EXPORT" in tab_titles

    win.close()


def test_zero_emoji_compliance_phase72():
    """Verify strict zero-emoji policy across all Phase 72 modules."""
    files_to_check = [
        Path("export/ifc_model_exporter.py"),
        Path("export/cis2_exporter.py"),
        Path("export/rebar_bvbs_exporter.py"),
        Path("gui/dialogs/export_model_dialog.py"),
        Path("core/export/__init__.py")
    ]

    emoji_pattern = re.compile(
        r'[\U00010000-\U0010ffff]|'
        r'[\u2600-\u26ff]|'
        r'[\u2700-\u27bf]|'
        r'[\u2300-\u23ff]|'
        r'[\u2b50-\u2b55]'
    )

    for fpath in files_to_check:
        assert fpath.exists(), f"File {fpath} does not exist"
        content = fpath.read_text(encoding="utf-8")
        matches = emoji_pattern.findall(content)
        assert len(matches) == 0, f"Found emojis {matches} in {fpath}"
