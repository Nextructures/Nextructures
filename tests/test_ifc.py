import pytest

def test_ifc_exporter_initialization():
    ifcopenshell = pytest.importorskip("ifcopenshell")
    from export.ifc_exporter import IfcExporter
    exporter = IfcExporter()
    assert exporter.schema == 'IFC4'

def test_ifc_importer_initialization():
    ifcopenshell = pytest.importorskip("ifcopenshell")
    from export.ifc_importer import IfcImporter
    importer = IfcImporter()
    assert importer._elements == []
