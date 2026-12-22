"""
test_phase80_production_mis.py

Automated Test Suite for Phase 80:
Production Automation, MIS/ERP Integration & Fabrication Waste Optimization.
Full commercial parity with Tekla Structures 2024/2025.
Strict Zero-Emoji Policy.
"""
import pathlib as _OpenbimPathlib
_OPENBIM_ROOT = _OpenbimPathlib.Path(__file__).resolve().parents[1]

import os
import sys
import tempfile
import xml.etree.ElementTree as ET
import pytest
from pathlib import Path

# Ensure OpenBIM is in PYTHONPATH
sys.path.insert(0, str(Path(__file__).parent.parent))

from core.production.mis_export_engine import (
    MisPartRecord, MisAssemblyRecord, MisProjectPackage, MisExportEngine
)
from core.production.nesting_optimization_engine import (
    RemnantClassification, PlateRemnant, GuillotineCut, NestingWasteAnalysis,
    RemnantInventoryManager, NestingOptimizationEngine
)
from core.plate_nesting import (
    StockSheet, NestedPart, SheetNestingResult
)


@pytest.fixture
def qapp():
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    return app


def test_mis_part_and_assembly_models():
    """Verify MIS part and assembly records and package rollups."""
    p1 = MisPartRecord(
        piece_mark="p101",
        main_mark="C101",
        quantity=2,
        profile="PL20x300",
        length_mm=400.0,
        width_mm=300.0,
        thickness_mm=20.0,
        weight_kg=18.84
    )
    a1 = MisAssemblyRecord(
        assembly_mark="C101",
        quantity=3,
        profile="W14X120",
        length_mm=6000.0,
        weight_kg=1071.4,
        material="A992"
    )
    a1.add_part(p1)

    pkg = MisProjectPackage(
        project_number="P-2026",
        project_name="Commercial Tower"
    )
    pkg.add_assembly(a1)

    assert pkg.total_weight_kg() == pytest.approx(3 * 1071.4, 0.1)
    assert pkg.total_parts_count() == 3 * 1  # 3 assemblies x 1 part type


def test_kiss_kss_export_syntax():
    """Verify AISC KISS (.kss) text format export."""
    pkg = MisProjectPackage(project_number="P-101", project_name="Stadium")
    a1 = MisAssemblyRecord("B501", 2, "W24X68", 8000.0, 810.0, "A992", drawing_number="D-501")
    p1 = MisPartRecord("p501", "B501", 2, "PL12x200", 300.0, 200.0, 12.0, "A36", 5.65)
    a1.add_part(p1)
    pkg.add_assembly(a1)

    with tempfile.TemporaryDirectory() as tmpdir:
        kss_path = os.path.join(tmpdir, "test.kss")
        MisExportEngine.export_kiss_kss(pkg, kss_path)

        assert os.path.exists(kss_path)
        with open(kss_path, "r", encoding="utf-8") as f:
            lines = [l.strip() for l in f.readlines() if l.strip()]

        assert any(l.startswith("*H,P-101,Stadium") for l in lines)
        assert any(l.startswith("*D,D-501") for l in lines)
        assert any(l.startswith("*A,B501,2,W24X68") for l in lines)
        assert any(l.startswith("*B,p501,B501,2,PL12x200") for l in lines)


def test_fabsuite_xml_export_syntax():
    """Verify Trimble FabSuite / Steel Projects PLM XML export."""
    pkg = MisProjectPackage(project_number="P-102", project_name="Hospital")
    a1 = MisAssemblyRecord("C201", 1, "W14X90", 5000.0, 670.0, "A992")
    p1 = MisPartRecord("p201", "C201", 4, "PL16x150", 250.0, 150.0, 16.0, "A572-50", 4.71)
    a1.add_part(p1)
    pkg.add_assembly(a1)

    with tempfile.TemporaryDirectory() as tmpdir:
        xml_path = os.path.join(tmpdir, "fabsuite.xml")
        MisExportEngine.export_fabsuite_xml(pkg, xml_path)

        assert os.path.exists(xml_path)
        tree = ET.parse(xml_path)
        root = tree.getroot()

        assert root.tag == "FabSuiteImport"
        assert root.find("Project/Number").text == "P-102"
        assert root.find("Assemblies/Assembly/Mark").text == "C201"
        assert root.find("Assemblies/Assembly/Parts/Part/Mark").text == "p201"


def test_strumis_xml_export_syntax():
    """Verify STRUMIS ERP XML package export."""
    pkg = MisProjectPackage(contract_number="C-990", project_name="Warehouse")
    a1 = MisAssemblyRecord("TR1", 2, "HSS8X8X1/2", 6000.0, 420.0, "A500-B")
    pkg.add_assembly(a1)

    with tempfile.TemporaryDirectory() as tmpdir:
        xml_path = os.path.join(tmpdir, "strumis.xml")
        MisExportEngine.export_strumis_xml(pkg, xml_path)

        assert os.path.exists(xml_path)
        tree = ET.parse(xml_path)
        root = tree.getroot()

        assert root.tag == "StrumisImportData"
        assert root.find("Contract/ContractNumber").text == "C-990"
        assert root.find("ItemData/AssemblyItem/AssemblyMark").text == "TR1"
        ops = [op.text for op in root.findall("ItemData/AssemblyItem/Operations/OpCode")]
        assert "SAW_CUT" in ops
        assert "WELD_INSPECT" in ops


def test_mis_summary_html_export():
    """Verify HTML fabrication BOM summary export."""
    pkg = MisProjectPackage(project_number="P-301", project_name="Airport Pier")
    a1 = MisAssemblyRecord("G101", 2, "W36X150", 12000.0, 2680.0, "A992")
    pkg.add_assembly(a1)

    with tempfile.TemporaryDirectory() as tmpdir:
        html_path = os.path.join(tmpdir, "bom_summary.html")
        MisExportEngine.export_summary_html(pkg, html_path)

        assert os.path.exists(html_path)
        with open(html_path, "r", encoding="utf-8") as f:
            content = f.read()
            assert "<!DOCTYPE html>" in content
            assert "Airport Pier" in content
            assert "G101" in content
            assert "Total Tonnage" in content


def test_plate_remnant_creation_and_properties():
    """Verify attributes and area/weight calculations of PlateRemnant."""
    rem = PlateRemnant(
        remnant_id="REM-PL25-01",
        parent_sheet_id="SH-01",
        width_mm=1200.0,
        length_mm=2500.0,
        thickness_mm=25.0,
        material="S355JR"
    )
    assert rem.remnant_id == "REM-PL25-01"
    assert rem.area_m2 == pytest.approx(1.2 * 2.5, 0.001)
    # Weight = 3.0 m2 * 25 mm * 7.850 = 588.75 kg
    assert rem.weight_kg == pytest.approx(588.75, 0.1)
    assert rem.classification == RemnantClassification.REUSABLE_REMNANT
    assert rem.is_claimed is False


def test_guillotine_cut_specification():
    """Verify GuillotineCut attributes."""
    cut = GuillotineCut(
        cut_id="CUT-01",
        orientation="VERTICAL",
        coord_mm=2400.0,
        start_mm=0.0,
        end_mm=2000.0,
        kerf_mm=3.0
    )
    assert cut.cut_id == "CUT-01"
    assert cut.orientation == "VERTICAL"
    assert cut.coord_mm == 2400.0
    assert cut.kerf_mm == 3.0


def test_nesting_waste_analysis_full_drop():
    """Verify single full remnant plate when sheet has zero nested parts."""
    sheet = StockSheet(
        sheet_id="SH-EMPTY",
        length=6000.0,
        width=2000.0,
        thickness=20.0,
        material="A992"
    )
    sheet_res = SheetNestingResult(sheet=sheet, nested_parts=[])
    remnants, cuts, waste = NestingOptimizationEngine.analyze_sheet_waste(sheet_res)

    assert len(remnants) == 1
    assert remnants[0].remnant_id == "REM-SH-EMPTY-FULL"
    assert remnants[0].classification == RemnantClassification.REUSABLE_REMNANT
    assert len(cuts) == 0
    assert waste.gross_utilization_pct == 0.0
    assert waste.effective_utilization_with_remnant_pct == 100.0
    assert waste.scrap_weight_kg == 0.0


def test_nesting_waste_analysis_with_nested_parts():
    """Verify remnant extraction, scrap loss, and financial calculations."""
    sheet = StockSheet(
        sheet_id="SH-01",
        length=6000.0,
        width=2000.0,
        thickness=20.0,
        material="A992",
        kerf_width=3.0,
        edge_margin=10.0
    )
    # Two parts nested in left 2000mm, leaving 4000mm drop on the right
    p1 = NestedPart("p1", "PL1", sheet.sheet_id, 20.0, 20.0, 1800.0, 800.0, False, [], 1440000.0, 226.0, 20.0, "A992")
    p2 = NestedPart("p2", "PL2", sheet.sheet_id, 20.0, 850.0, 1800.0, 800.0, False, [], 1440000.0, 226.0, 20.0, "A992")

    sheet_res = SheetNestingResult(sheet=sheet, nested_parts=[p1, p2])
    remnants, cuts, waste = NestingOptimizationEngine.analyze_sheet_waste(sheet_res)

    assert len(remnants) >= 1
    # Right drop length ~ 6000 - 1820 - 3 - 10 = 4167mm >= 1000mm threshold
    assert any(r.origin_x > 1800.0 for r in remnants)
    assert len(cuts) >= 1
    assert any(c.orientation == "VERTICAL" for c in cuts)

    assert waste.gross_sheet_weight_kg > 1800.0
    assert waste.nested_parts_weight_kg == pytest.approx(452.0, 0.1)
    assert waste.reusable_remnant_weight_kg > 0.0
    assert waste.effective_utilization_with_remnant_pct > waste.gross_utilization_pct
    assert waste.raw_plate_cost > 0.0


def test_remnant_inventory_manager_add_and_query():
    """Verify adding remnants to RemnantInventoryManager and querying available ones."""
    mgr = RemnantInventoryManager()
    r1 = PlateRemnant("REM-01", "SH-1", 1000.0, 2000.0, 20.0, "A992", classification=RemnantClassification.REUSABLE_REMNANT)
    r2 = PlateRemnant("REM-02", "SH-2", 400.0, 600.0, 20.0, "A992", classification=RemnantClassification.SCRAP_SKELETON)

    mgr.add_remnant(r1)
    mgr.add_remnant(r2)

    assert len(mgr.get_all_remnants()) == 2
    available = mgr.get_available_remnants()
    assert len(available) == 1
    assert available[0].remnant_id == "REM-01"


def test_remnant_inventory_manager_best_fit():
    """Verify Best-Fit algorithm selecting smallest compatible remnant."""
    mgr = RemnantInventoryManager()
    # Large remnant (3000 x 1500)
    r_large = PlateRemnant("REM-LG", "SH-1", 1500.0, 3000.0, 16.0, "A992")
    # Small remnant (1200 x 800)
    r_small = PlateRemnant("REM-SM", "SH-2", 800.0, 1200.0, 16.0, "A992")
    mgr.add_remnant(r_large)
    mgr.add_remnant(r_small)

    # Request a part (600 x 1000 mm, 16mm thk) -> should pick r_small
    best = mgr.find_best_remnant(600.0, 1000.0, 16.0, "A992")
    assert best is not None
    assert best.remnant_id == "REM-SM"

    # Request a part (1200 x 2000 mm, 16mm thk) -> should pick r_large
    best2 = mgr.find_best_remnant(1200.0, 2000.0, 16.0, "A992")
    assert best2 is not None
    assert best2.remnant_id == "REM-LG"

    # Request incompatible thickness (25mm) -> None
    assert mgr.find_best_remnant(500.0, 500.0, 25.0, "A992") is None


def test_remnant_inventory_manager_claim():
    """Verify claiming a remnant removes it from available candidates."""
    mgr = RemnantInventoryManager()
    r1 = PlateRemnant("REM-01", "SH-1", 1000.0, 2000.0, 20.0, "A992")
    mgr.add_remnant(r1)

    assert mgr.find_best_remnant(800.0, 1500.0, 20.0, "A992") is not None
    claimed = mgr.claim_remnant("REM-01")
    assert claimed is True
    assert mgr.find_best_remnant(800.0, 1500.0, 20.0, "A992") is None


def test_remnant_inventory_manager_export_csv():
    """Verify remnant inventory CSV export."""
    mgr = RemnantInventoryManager()
    mgr.add_remnant(PlateRemnant("REM-01", "SH-1", 1200.0, 2400.0, 25.0, "S355"))

    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "remnants.csv")
        mgr.export_csv(csv_path)

        assert os.path.exists(csv_path)
        with open(csv_path, "r", encoding="utf-8") as f:
            content = f.read()
            assert "Remnant_ID" in content
            assert "REM-01" in content
            assert "S355" in content


def test_production_mis_dialog_init_and_tabs(qapp):
    """Verify PySide6 dialog initialization, 3 tabs, and table populations."""
    from gui.dialogs.production_mis_dialog import ProductionMisDialog
    dlg = ProductionMisDialog()
    assert dlg.windowTitle().startswith("Fabrication MIS/ERP Studio")
    assert dlg.tab_widget.count() == 3

    # Check assemblies and remnants populated
    assert dlg.table_assemblies.rowCount() >= 3
    assert dlg.table_remnants.rowCount() >= 1

    # Switch tabs
    dlg.tab_widget.setCurrentIndex(1)
    assert dlg.tab_widget.currentIndex() == 1
    dlg.tab_widget.setCurrentIndex(2)
    assert dlg.tab_widget.currentIndex() == 2

    dlg.close()


def test_nesting_remnant_canvas_rendering(qapp):
    """Verify 2D CAD nesting canvas renders cleanly to QPixmap."""
    from gui.dialogs.production_mis_dialog import NestingRemnantCanvasWidget
    from PySide6.QtGui import QPixmap

    canvas = NestingRemnantCanvasWidget()
    part = NestedPart("p1", "G1", "SH-01", 10.0, 10.0, 1000.0, 500.0, False, [], 500000.0, 78.5, 20.0, "A992")
    rem = PlateRemnant("REM-01", "SH-01", 2000.0, 3000.0, 20.0, "A992", origin_x=2500.0)
    cut = GuillotineCut("CUT-1", "VERTICAL", 2200.0, 0.0, 2000.0)

    canvas.update_layout("SH-01", 6000.0, 2000.0, 20.0, [part], [rem], [cut])

    pixmap = QPixmap(500, 300)
    canvas.render(pixmap)
    assert not pixmap.isNull()
    assert pixmap.width() == 500
    assert pixmap.height() == 300


def test_main_window_mis_wiring():
    """Verify MainWindow wiring for MIS/ERP studio."""
    from gui.main_window import MainWindow
    assert hasattr(MainWindow, "_open_production_mis_dialog")


def test_zero_emoji_compliance_phase80():
    """Verify strict Zero-Emoji Policy across all Phase 80 source files."""
    phase80_files = [
        Path(str(_OPENBIM_ROOT / "core/production/mis_export_engine.py")),
        Path(str(_OPENBIM_ROOT / "core/production/nesting_optimization_engine.py")),
        Path(str(_OPENBIM_ROOT / "core/production/__init__.py")),
        Path(str(_OPENBIM_ROOT / "gui/dialogs/production_mis_dialog.py")),
    ]

    for p in phase80_files:
        full_path = Path(__file__).parent.parent / p.relative_to(str(_OPENBIM_ROOT))
        assert full_path.exists(), f"File {full_path} missing"
        content = full_path.read_text(encoding="utf-8")
        for char in content:
            code_point = ord(char)
            is_emoji = (
                0x1F600 <= code_point <= 0x1F64F or  # Emoticons
                0x1F300 <= code_point <= 0x1F5FF or  # Misc Symbols and Pictographs
                0x1F680 <= code_point <= 0x1F6FF or  # Transport and Map
                0x1F700 <= code_point <= 0x1F77F or  # Alchemical Symbols
                0x1F780 <= code_point <= 0x1F7FF or  # Geometric Shapes Extended
                0x1F800 <= code_point <= 0x1F8FF or  # Supplemental Arrows-C
                0x1F900 <= code_point <= 0x1F9FF or  # Supplemental Symbols and Pictographs
                0x1FA00 <= code_point <= 0x1FA6F or  # Chess Symbols
                0x1FA70 <= code_point <= 0x1FAFF or  # Symbols and Pictographs Extended-A
                0x2600 <= code_point <= 0x26FF or    # Misc symbols
                0x2700 <= code_point <= 0x27BF       # Dingbats
            )
            assert not is_emoji, f"Emoji character U+{code_point:04X} detected in {p}"
