"""
test_phase81_precast_specialty.py

Comprehensive Test Suite for Phase 81:
- Precast Concrete CAD-CAM Automation (Unitechnik 5.2/6.0 & Progress XML PXML 2.3)
- Pallet Arrangement & Shuttering Robot Magnet Allocation
- Pure-Python ISO 32000-1 Interactive 3D Vector PDF & U3D Bitstream Exporter
- Precast & 3D PDF Studio Dialog & 2D Pallet Canvas
- MainWindow Ribbon, Menu & Shortcut Wiring
- Strict Zero-Emoji Policy Compliance Verification
"""

from __future__ import annotations
import os
import sys
import tempfile
import xml.etree.ElementTree as ET
import pytest

from core.precast.unitechnik_export_engine import (
    PrecastElementType, ShutteringType, MountpartType, UnitechnikVersion,
    ContourPoint, PrecastCutout, PrecastRebar, PrecastMesh, PrecastLatticeGirder,
    PrecastMountpart, PrecastElementRecord, PalletLayout,
    UnitechnikExporter, PxmlExporter
)
from core.export.interactive_3d_pdf import (
    Pdf3DVertex, Pdf3DTriangle, Pdf3DMaterial, Pdf3DMesh, Pdf3DView,
    U3DBitstreamBuilder, Interactive3DPdfExporter
)


@pytest.fixture(scope="module")
def qapp():
    """Initializes offscreen QApplication for GUI testing."""
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    os.environ["PYTEST_CURRENT_TEST"] = "1"
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    yield app


def test_precast_element_record_creation_and_properties():
    """Tests precast element geometric and mass property calculations."""
    elem = PrecastElementRecord(
        element_mark="SLAB-201",
        length_mm=6000.0,
        width_mm=2500.0,
        thickness_mm=200.0,
        concrete_grade="C35/45",
        density_kg_m3=2500.0,
        cutouts=[
            PrecastCutout("CUT-1", 1000.0, 1000.0, 500.0, 400.0)
        ],
        meshes=[
            PrecastMesh("MESH-1", "B1", 10.0, 10.0, 150.0, 150.0, length_mm=5900.0, width_mm=2400.0)
        ],
        rebars=[
            PrecastRebar("R1", 16.0, "B500B", (0.0, 0.0, 30.0), (5900.0, 0.0, 30.0))
        ],
        lattice_girders=[
            PrecastLatticeGirder("KT800", 120.0, 5800.0, weight_kg_per_m=3.85)
        ],
        mountparts=[
            PrecastMountpart("LIFT-1", MountpartType.LIFTING_ANCHOR, "DEHA-2.5T", 1000.0, 1250.0, weight_kg=2.5)
        ]
    )

    # Gross area = 6.0 * 2.5 = 15.0 m2
    assert pytest.approx(elem.gross_area_m2, rel=1e-3) == 15.0
    # Cutout area = 0.5 * 0.4 = 0.2 m2
    assert pytest.approx(elem.cutout_area_m2, rel=1e-3) == 0.2
    # Net area = 15.0 - 0.2 = 14.8 m2
    assert pytest.approx(elem.net_area_m2, rel=1e-3) == 14.8
    # Net volume = 14.8 * 0.2 = 2.96 m3
    assert pytest.approx(elem.net_volume_m3, rel=1e-3) == 2.96
    # Concrete weight = 2.96 * 2500 = 7400 kg
    assert pytest.approx(elem.concrete_weight_kg, rel=1e-3) == 7400.0

    # Total weight includes concrete, mesh, rebar, girder, mountpart
    assert elem.rebar_weight_kg > 0.0
    assert elem.total_weight_kg > elem.concrete_weight_kg


def test_unitechnik_v52_export_blocks():
    """Validates Unitechnik 5.2 format syntax and block hierarchy."""
    elem = PrecastElementRecord("TEST-SLAB-01", length_mm=5000.0, width_mm=2000.0, thickness_mm=180.0)
    exporter = UnitechnikExporter(version=UnitechnikVersion.V5_2)
    uni_text = exporter.export_unitechnik(elem)

    # Verify standard block headers and termination
    assert "HEADER" in uni_text
    assert "VERSION: 5.2" in uni_text
    assert "END_HEADER" in uni_text

    assert "SLABDATE" in uni_text
    assert "SLAB_NAME: TEST-SLAB-01" in uni_text
    assert "THICKNESS: 180.0" in uni_text
    assert "END_SLABDATE" in uni_text

    assert "CONTOUR" in uni_text
    assert "NUM_VERTICES: 4" in uni_text
    assert "SHUTTERING=" in uni_text
    assert "END_CONTOUR" in uni_text

    assert "END_UNITECHNIK" in uni_text


def test_unitechnik_v60_export_blocks():
    """Validates Unitechnik 6.0 format with cutouts and mountparts."""
    elem = PrecastElementRecord(
        "TEST-WALL-02",
        element_type=PrecastElementType.DOUBLE_WALL_LEAF1,
        cutouts=[PrecastCutout("CUT-WINDOW", 500.0, 500.0, 800.0, 1200.0)],
        mountparts=[PrecastMountpart("EMB-1", MountpartType.GROUT_COUPLER, "PEIKKO", 300.0, 300.0)]
    )
    exporter = UnitechnikExporter(version=UnitechnikVersion.V6_0)
    uni_text = exporter.export_unitechnik(elem)

    assert "VERSION: 6.0" in uni_text
    assert "PRODUCT_TYPE: DOUBLE_WALL_LEAF1" in uni_text
    assert "CUTOUT 01" in uni_text
    assert "ID: CUT-WINDOW" in uni_text
    assert "MOUNTPART" in uni_text
    assert "TYPE=GROUT_COUPLER" in uni_text


def test_unitechnik_file_export_roundtrip():
    """Tests writing Unitechnik .uni file to disk."""
    elem = PrecastElementRecord("SLAB-DISK-01")
    exporter = UnitechnikExporter()
    with tempfile.TemporaryDirectory() as tmp_dir:
        out_path = os.path.join(tmp_dir, "slab_export.uni")
        saved = exporter.export_file(elem, out_path)
        assert os.path.exists(saved)
        with open(saved, "r", encoding="utf-8") as f:
            content = f.read()
        assert "HEADER" in content
        assert "SLABDATE" in content


def test_pxml_exporter_xml_structure():
    """Validates Progress XML (PXML 2.3) schema conformance and tags."""
    elem = PrecastElementRecord(
        "SLAB-PXML-01",
        cutouts=[PrecastCutout("C1", 100.0, 100.0, 400.0, 400.0)],
        meshes=[PrecastMesh("M1", "B1", 8.0, 8.0, 150.0, 150.0)],
        rebars=[PrecastRebar("B1", 12.0, "B500B", (0.0, 0.0, 0.0), (3000.0, 0.0, 0.0))],
        lattice_girders=[PrecastLatticeGirder("KT800", 120.0, 4000.0)],
        mountparts=[PrecastMountpart("MP1", MountpartType.ELECTRICAL_BOX, "BOX-68", 500.0, 500.0)]
    )
    pal = PalletLayout(pallet_id="PAL-01")
    pal.elements.append((elem, 200.0, 200.0, 0.0))
    pal.calculate_robot_magnets()

    exporter = PxmlExporter()
    xml_str = exporter.export_pxml(elem, pallet=pal)

    # Ensure valid XML syntax
    root = ET.fromstring(xml_str)
    assert root.tag == "PXML"
    assert root.attrib.get("version") == "2.3"

    # Check child nodes
    header = root.find("Header")
    assert header is not None
    assert header.find("Project") is not None

    product = root.find("Product")
    assert product is not None
    assert product.attrib.get("id") == "SLAB-PXML-01"

    outline = product.find("Outline")
    assert outline is not None
    assert len(outline.findall("Point")) >= 4

    cutouts = product.find("Cutouts")
    assert cutouts is not None
    assert len(cutouts.findall("Cutout")) == 1

    reinf = product.find("Reinforcement")
    assert reinf is not None
    assert reinf.find("Meshes") is not None
    assert reinf.find("Bars") is not None
    assert reinf.find("LatticeGirders") is not None

    mps = product.find("MountParts")
    assert mps is not None
    assert len(mps.findall("MountPart")) == 1

    pallet_el = root.find("PalletLayout")
    assert pallet_el is not None
    assert pallet_el.attrib.get("palletId") == "PAL-01"
    assert pallet_el.find("RobotMagnets") is not None


def test_pallet_layout_utilization_and_robot_magnets():
    """Tests circulation pallet placement and automated robot magnet spacing."""
    pallet = PalletLayout(
        pallet_id="PALLET_CAROUSEL_01",
        pallet_length_mm=12000.0,
        pallet_width_mm=3500.0,
        margin_mm=150.0
    )
    elem1 = PrecastElementRecord("SLAB-A", length_mm=5500.0, width_mm=3000.0)
    elem2 = PrecastElementRecord("SLAB-B", length_mm=5500.0, width_mm=3000.0)

    pallet.elements.append((elem1, 200.0, 250.0, 0.0))
    pallet.elements.append((elem2, 6000.0, 250.0, 0.0))

    # Pallet total area = 12 * 3.5 = 42 m2
    assert pytest.approx(pallet.total_pallet_area_m2, rel=1e-3) == 42.0
    # Occupied = 2 * (5.5 * 3.0) = 33.0 m2
    assert pytest.approx(pallet.occupied_area_m2, rel=1e-3) == 33.0
    # Utilization = 33 / 42 * 100 = 78.57%
    assert pytest.approx(pallet.utilization_pct, rel=1e-2) == 78.57

    # Calculate magnets
    magnets = pallet.calculate_robot_magnets(max_spacing_mm=600.0, corner_offset_mm=100.0)
    assert len(magnets) > 10
    # All magnet coords must be within pallet bounds
    for mx, my, tag in magnets:
        assert 0.0 <= mx <= 12000.0
        assert 0.0 <= my <= 3500.0


def test_3d_pdf_geometry_models_and_u3d_stream():
    """Tests 3D mesh building and pure-Python U3D binary bitstream generation."""
    box_mesh = Pdf3DMesh.create_box("SteelBeam", 0, 0, 0, 6000, 300, 500)
    assert len(box_mesh.vertices) == 8
    assert len(box_mesh.triangles) == 12

    cyl_mesh = Pdf3DMesh.create_cylinder("RebarRod", (0, 0, 0), (6000, 0, 0), radius=10.0, segments=8)
    assert len(cyl_mesh.vertices) == 16
    assert len(cyl_mesh.triangles) == 16

    builder = U3DBitstreamBuilder()
    u3d_data = builder.build_u3d([box_mesh, cyl_mesh])

    assert len(u3d_data) > 200
    # Header block starts with U3D identifier (0x00443355)
    block_type = int.from_bytes(u3d_data[:4], byteorder="little")
    assert block_type == 0x00443355


def test_interactive_3d_pdf_generation_iso32000():
    """Tests ISO 32000-1 3D vector PDF generation and internal stream objects."""
    exporter = Interactive3DPdfExporter()
    mesh = Pdf3DMesh.create_box("Column_C1", 0, 0, 0, 400, 400, 3500)
    exporter.add_mesh(mesh)

    pdf_bytes = exporter.generate_pdf(
        project_name="Phase 81 Verification",
        drawing_title="Column 3D Interactive Model",
        include_bom_page=False
    )

    # Valid PDF signature
    assert pdf_bytes.startswith(b"%PDF-1.7")
    assert pdf_bytes.rstrip().endswith(b"%%EOF")

    # 3D Annotations and streams
    assert b"/Subtype /3D" in pdf_bytes
    assert b"/Subtype /U3D" in pdf_bytes
    assert b"/3DView" in pdf_bytes
    assert b"/3DA" in pdf_bytes
    assert b"xref" in pdf_bytes
    assert b"trailer" in pdf_bytes
    assert b"startxref" in pdf_bytes


def test_3d_pdf_multi_page_bom_schedule():
    """Tests multi-page 3D PDF with Page 2 BOM schedule table."""
    exporter = Interactive3DPdfExporter()
    mesh = Pdf3DMesh.create_box("Slab", 0, 0, 0, 6000, 2400, 200)
    exporter.add_mesh(mesh)

    exporter.add_part_record("SLAB-01", "PRECAST_200MM", 6000.0, 1, 7200.0, "C30/37")
    exporter.add_part_record("B101", "W24X68", 9000.0, 2, 912.4, "A992")

    pdf_bytes = exporter.generate_pdf(
        project_name="BOM Schedule Test",
        include_bom_page=True
    )

    # Should have 2 pages in Pages tree
    assert b"/Count 2" in pdf_bytes
    assert b"NexTructures Structural Takeoff & Fabrication Schedule" in pdf_bytes
    assert b"PIECE MARK" in pdf_bytes
    assert b"SLAB-01" in pdf_bytes
    assert b"B101" in pdf_bytes


def test_3d_pdf_export_file_creation():
    """Tests saving 3D PDF to physical file."""
    exporter = Interactive3DPdfExporter()
    exporter.add_mesh(Pdf3DMesh.create_box("TestCube", 0, 0, 0, 100, 100, 100))

    with tempfile.TemporaryDirectory() as tmp_dir:
        out_pdf = os.path.join(tmp_dir, "interactive_test.pdf")
        saved = exporter.export_file(out_pdf, project_name="Temp Test")
        assert os.path.exists(saved)
        assert os.path.getsize(saved) > 1000


def test_precast_export_dialog_init_and_tabs(qapp):
    """Verifies PrecastExportDialog initialization and tab hierarchy."""
    from gui.dialogs.precast_export_dialog import PrecastExportDialog
    dlg = PrecastExportDialog()

    assert dlg.windowTitle() == "Precast Concrete CAD-CAM & 3D Interactive PDF Studio"
    assert dlg.tabs.count() == 3
    assert dlg.tabs.tabText(0) == "Unitechnik & PXML Automation"
    assert dlg.tabs.tabText(1) == "3D Interactive Vector PDF"
    assert dlg.tabs.tabText(2) == "Pallet Shuttering Layout"

    # Elements table
    assert dlg.table_elements.rowCount() >= 2
    assert dlg.table_elements.item(0, 0).text() == "SLAB-101"


def test_precast_export_dialog_actions(qapp):
    """Tests dialog export actions and file outputs."""
    from gui.dialogs.precast_export_dialog import PrecastExportDialog
    with tempfile.TemporaryDirectory() as tmp_dir:
        dlg = PrecastExportDialog()
        dlg.edit_output_dir.setText(tmp_dir)
        dlg.edit_pdf_output.setText(os.path.join(tmp_dir, "test_3d.pdf"))

        dlg._export_unitechnik()
        dlg._export_pxml()
        dlg._export_all_precast()
        dlg._export_3d_pdf()

        files = os.listdir(tmp_dir)
        assert any(f.endswith(".uni") for f in files)
        assert any(f.endswith(".xml") for f in files)
        assert any(f.endswith(".pdf") for f in files)


def test_pallet_canvas_widget_rendering(qapp):
    """Tests PrecastPalletCanvasWidget custom paintEvent execution."""
    from gui.dialogs.precast_export_dialog import PrecastPalletCanvasWidget
    from PySide6.QtGui import QPixmap, QPainter

    canvas = PrecastPalletCanvasWidget()
    canvas.resize(600, 350)

    pixmap = QPixmap(600, 350)
    canvas.render(pixmap)

    assert not pixmap.isNull()
    assert pixmap.width() == 600
    assert pixmap.height() == 350


def test_main_window_precast_wiring(qapp):
    """Verifies MainWindow menu, ribbon, and shortcut connections."""
    from gui.main_window import MainWindow
    win = MainWindow()

    # Check method existence
    assert hasattr(win, "_open_precast_export_dialog")

    # Check that ribbon has Unitechnik / PXML and 3D PDF
    found_uni_btn = False
    found_3d_btn = False
    for i in range(win.ribbon_tabs.count()):
        tab_name = win.ribbon_tabs.tabText(i)
        tab_widget = win.ribbon_tabs.widget(i)
        for child in tab_widget.findChildren(object):
            btn_text = getattr(child, "text", lambda: "")()
            if "Unitechnik" in btn_text:
                found_uni_btn = True
            if "3D PDF" in btn_text:
                found_3d_btn = True

    assert found_uni_btn
    assert found_3d_btn

    win.close()


def test_zero_emoji_compliance_phase81():
    """Scans all Phase 81 code files to ensure strict zero-emoji policy."""
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    target_files = [
        os.path.join(base_dir, "core", "precast", "unitechnik_export_engine.py"),
        os.path.join(base_dir, "core", "export", "interactive_3d_pdf.py"),
        os.path.join(base_dir, "gui", "dialogs", "precast_export_dialog.py"),
    ]

    for filepath in target_files:
        assert os.path.exists(filepath), f"Missing target file: {filepath}"
        with open(filepath, "r", encoding="utf-8") as f:
            content = f.read()
        # Scan for any character with ord > 0x1F000 (typical emojis)
        emoji_chars = [c for c in content if ord(c) >= 0x1F300]
        assert len(emoji_chars) == 0, f"Found emojis in {filepath}: {emoji_chars}"
