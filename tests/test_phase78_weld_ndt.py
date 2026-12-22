"""
test_phase78_weld_ndt.py

Automated Test Suite for Phase 78:
Site Weld Inspection, Non-Destructive Testing (NDT) & Quality Assurance Tracking.
Full commercial parity with Tekla Structures 2024/2025.
Strict Zero-Emoji Policy.
"""
import pathlib as _OpenbimPathlib
_OPENBIM_ROOT = _OpenbimPathlib.Path(__file__).resolve().parents[1]

import os
import sys
import tempfile
import pytest
from pathlib import Path

# Ensure OpenBIM is in PYTHONPATH
sys.path.insert(0, str(Path(__file__).parent.parent))

from core.welding.ndt_engine import (
    NdtMethod, ExecutionClass, Iso5817QualityLevel, WeldDefectType,
    InspectionDecision, WeldDefectIndication, NdtEvaluationResult, NdtAcceptanceEngine
)
from core.welding.weld_inspection_ledger import (
    InspectionStatus, WeldRepairRecord, WeldInspectionRecord, WeldInspectionLedger
)


@pytest.fixture
def qapp():
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    return app


def test_ndt_methods_and_execution_classes():
    """Verify all international NDT methods and execution classes are defined."""
    methods = [m.value for m in NdtMethod]
    for required in ["VT", "MT", "PT", "UT", "RT", "PAUT", "TOFD"]:
        assert required in methods

    classes = [c.value for c in ExecutionClass]
    for req_cls in ["EXC1", "EXC2", "EXC3", "EXC4"]:
        assert req_cls in classes


def test_defect_types_and_quality_levels():
    """Verify ISO 5817 quality levels and defect types."""
    levels = [l.value for l in Iso5817QualityLevel]
    assert "LEVEL_B" in levels
    assert "LEVEL_C" in levels
    assert "LEVEL_D" in levels

    defects = [d.value for d in WeldDefectType]
    for d in ["CRACK", "LACK_OF_FUSION", "INCOMPLETE_PENETRATION", "POROSITY", "UNDERCUT"]:
        assert d in defects

    # Test mapping
    assert NdtAcceptanceEngine.map_execution_class_to_iso5817(ExecutionClass.EXC4) == Iso5817QualityLevel.LEVEL_B
    assert NdtAcceptanceEngine.map_execution_class_to_iso5817(ExecutionClass.EXC3) == Iso5817QualityLevel.LEVEL_B
    assert NdtAcceptanceEngine.map_execution_class_to_iso5817(ExecutionClass.EXC2) == Iso5817QualityLevel.LEVEL_C
    assert NdtAcceptanceEngine.map_execution_class_to_iso5817(ExecutionClass.EXC1) == Iso5817QualityLevel.LEVEL_D


def test_weld_defect_indication_creation():
    """Verify creation and attributes of WeldDefectIndication."""
    indication = WeldDefectIndication(
        defect_type=WeldDefectType.POROSITY,
        location_station_mm=125.0,
        length_mm=4.0,
        depth_mm=1.2,
        width_mm=1.5,
        description="Gas pore in root pass"
    )
    assert indication.defect_type == WeldDefectType.POROSITY
    assert indication.location_station_mm == 125.0
    assert indication.length_mm == 4.0
    assert indication.depth_mm == 1.2
    assert indication.width_mm == 1.5
    assert indication.description == "Gas pore in root pass"


def test_acceptance_sound_weld_no_defects():
    """Evaluate sound weld with zero defects -> PASS."""
    res = NdtAcceptanceEngine.evaluate_weld(
        weld_thickness_mm=10.0,
        weld_length_mm=300.0,
        defects=[],
        execution_class=ExecutionClass.EXC2
    )
    assert res.decision == InspectionDecision.PASS
    assert res.is_passed is True
    assert any("sound" in f.lower() for f in res.defect_findings)
    assert "None" in res.repair_recommendation or "accepted" in res.repair_recommendation.lower()


def test_crack_defect_strictly_rejected():
    """Verify that any crack indication results in immediate REPAIR_REQUIRED."""
    crack = WeldDefectIndication(
        defect_type=WeldDefectType.CRACK,
        location_station_mm=50.0,
        length_mm=5.0,
        depth_mm=1.0,
        description="Crater crack at termination"
    )
    res = NdtAcceptanceEngine.evaluate_weld(
        weld_thickness_mm=12.0,
        weld_length_mm=400.0,
        defects=[crack],
        execution_class=ExecutionClass.EXC2
    )
    assert res.decision == InspectionDecision.REPAIR_REQUIRED
    assert res.is_passed is False
    assert any("CRACK detected" in f for f in res.defect_findings)
    assert "gouge" in res.repair_recommendation.lower()


def test_lack_of_fusion_rejection():
    """Verify that lack of fusion is rejected for EXC2/EXC3."""
    lof = WeldDefectIndication(
        defect_type=WeldDefectType.LACK_OF_FUSION,
        location_station_mm=80.0,
        length_mm=15.0,
        depth_mm=2.0
    )
    res = NdtAcceptanceEngine.evaluate_weld(
        weld_thickness_mm=16.0,
        weld_length_mm=350.0,
        defects=[lof],
        execution_class=ExecutionClass.EXC3
    )
    assert res.decision == InspectionDecision.REPAIR_REQUIRED
    assert res.is_passed is False
    assert any("LACK OF FUSION" in f for f in res.defect_findings)


def test_undercut_acceptance_and_rejection():
    """Verify undercut acceptance threshold against code limits."""
    # Throat t = 10mm. In Level C, max undercut = 1.0mm.
    minor_undercut = WeldDefectIndication(
        defect_type=WeldDefectType.UNDERCUT,
        location_station_mm=60.0,
        length_mm=20.0,
        depth_mm=0.8
    )
    res_pass = NdtAcceptanceEngine.evaluate_weld(
        weld_thickness_mm=10.0,
        weld_length_mm=300.0,
        defects=[minor_undercut],
        execution_class=ExecutionClass.EXC2
    )
    assert res_pass.is_passed is True

    # Undercut exceeding 1.0mm in Level C -> REPAIR_REQUIRED
    severe_undercut = WeldDefectIndication(
        defect_type=WeldDefectType.UNDERCUT,
        location_station_mm=60.0,
        length_mm=20.0,
        depth_mm=1.5
    )
    res_fail = NdtAcceptanceEngine.evaluate_weld(
        weld_thickness_mm=10.0,
        weld_length_mm=300.0,
        defects=[severe_undercut],
        execution_class=ExecutionClass.EXC2
    )
    assert res_fail.decision == InspectionDecision.REPAIR_REQUIRED
    assert res_fail.is_passed is False


def test_porosity_acceptance_limits():
    """Verify porosity size limits based on weld throat thickness."""
    # Throat t = 10mm. In Level B (EXC3), max pore dia = min(2.0, 0.2*10) = 2.0mm.
    small_pore = WeldDefectIndication(
        defect_type=WeldDefectType.POROSITY,
        location_station_mm=40.0,
        length_mm=1.5,
        depth_mm=1.5,
        width_mm=1.5
    )
    res_pass = NdtAcceptanceEngine.evaluate_weld(
        weld_thickness_mm=10.0,
        weld_length_mm=200.0,
        defects=[small_pore],
        execution_class=ExecutionClass.EXC3
    )
    assert res_pass.is_passed is True

    # Pore exceeding 2.0mm in Level B
    large_pore = WeldDefectIndication(
        defect_type=WeldDefectType.POROSITY,
        location_station_mm=40.0,
        length_mm=2.8,
        depth_mm=2.8,
        width_mm=2.8
    )
    res_fail = NdtAcceptanceEngine.evaluate_weld(
        weld_thickness_mm=10.0,
        weld_length_mm=200.0,
        defects=[large_pore],
        execution_class=ExecutionClass.EXC3
    )
    assert res_fail.decision == InspectionDecision.REPAIR_REQUIRED


def test_cyclically_loaded_stringent_evaluation():
    """Verify that is_cyclically_loaded enforces Level B limits even for EXC2."""
    undercut = WeldDefectIndication(
        defect_type=WeldDefectType.UNDERCUT,
        location_station_mm=100.0,
        length_mm=15.0,
        depth_mm=0.8
    )
    # Under static EXC2 (Level C, limit 1.0mm) -> Pass
    res_static = NdtAcceptanceEngine.evaluate_weld(
        weld_thickness_mm=10.0,
        weld_length_mm=300.0,
        defects=[undercut],
        execution_class=ExecutionClass.EXC2,
        is_cyclically_loaded=False
    )
    assert res_static.is_passed is True

    # Under cyclic EXC2 (Level B, limit 0.5mm) -> Repair required
    res_cyclic = NdtAcceptanceEngine.evaluate_weld(
        weld_thickness_mm=10.0,
        weld_length_mm=300.0,
        defects=[undercut],
        execution_class=ExecutionClass.EXC2,
        is_cyclically_loaded=True
    )
    assert res_cyclic.decision == InspectionDecision.REPAIR_REQUIRED


def test_weld_inspection_record_lifecycle():
    """Verify lifecycle of a weld record from PENDING to evaluated status."""
    record = WeldInspectionRecord(
        weld_id="W-101",
        assembly_mark="C101",
        throat_size_mm=8.0,
        weld_length_mm=300.0,
        execution_class=ExecutionClass.EXC2,
        ndt_method=NdtMethod.VT
    )
    assert record.status == InspectionStatus.PENDING

    # Evaluate with no defects -> PASSED
    record.evaluate_acceptance()
    assert record.status == InspectionStatus.PASSED

    # Add a crack defect -> REPAIR_REQUIRED
    record.add_defect(
        defect_type=WeldDefectType.CRACK,
        station_mm=50.0,
        length_mm=8.0,
        depth_mm=1.5
    )
    record.evaluate_acceptance()
    assert record.status == InspectionStatus.REPAIR_REQUIRED


def test_weld_repair_lifecycle_and_reinspection():
    """Verify recording a repair and re-inspection status transition."""
    record = WeldInspectionRecord(
        weld_id="W-202",
        assembly_mark="B501",
        throat_size_mm=10.0,
        weld_length_mm=250.0,
        execution_class=ExecutionClass.EXC3,
        ndt_method=NdtMethod.UT,
        status=InspectionStatus.REPAIR_REQUIRED
    )
    record.add_defect(
        defect_type=WeldDefectType.LACK_OF_FUSION,
        station_mm=100.0,
        length_mm=20.0,
        depth_mm=2.5
    )

    # Perform repair and re-NDT passing
    record.record_repair(
        repair_id="REP-202-01",
        repair_welder_id="W-104",
        procedure="Gouge out defect, re-weld FCAW, preheat 120C",
        re_ndt_method=NdtMethod.UT,
        re_ndt_passed=True,
        inspector_signature="CWI #9981"
    )

    assert record.status == InspectionStatus.RE_INSPECTED_PASSED
    assert len(record.repairs) == 1
    assert len(record.defects) == 0  # cleared/rectified
    assert record.repairs[0].repair_welder_id == "W-104"
    assert record.repairs[0].re_ndt_passed is True


def test_weld_repair_failure_retains_repair_required():
    """Verify that a failed re-inspection keeps the weld in REPAIR_REQUIRED status."""
    record = WeldInspectionRecord(
        weld_id="W-203",
        assembly_mark="B502",
        throat_size_mm=12.0,
        weld_length_mm=300.0,
        status=InspectionStatus.REPAIR_REQUIRED
    )
    record.record_repair(
        repair_id="REP-203-01",
        repair_welder_id="W-101",
        procedure="Grind and cap weld",
        re_ndt_method=NdtMethod.MT,
        re_ndt_passed=False,
        inspector_signature="CWI #9981"
    )
    assert record.status == InspectionStatus.REPAIR_REQUIRED
    assert record.repairs[0].re_ndt_passed is False


def test_weld_inspection_ledger_add_and_filter():
    """Verify master ledger filtering capabilities."""
    ledger = WeldInspectionLedger(project_name="Test Tower")
    w1 = WeldInspectionRecord("W-01", "C1", status=InspectionStatus.PASSED, welder_stencil_id="W-101", ndt_method=NdtMethod.VT)
    w2 = WeldInspectionRecord("W-02", "C1", status=InspectionStatus.REPAIR_REQUIRED, welder_stencil_id="W-101", ndt_method=NdtMethod.UT)
    w3 = WeldInspectionRecord("W-03", "B1", status=InspectionStatus.PENDING, welder_stencil_id="W-108", ndt_method=NdtMethod.MT)

    ledger.add_welds([w1, w2, w3])
    assert len(ledger.get_all_welds()) == 3

    # Filter by status
    passed = ledger.filter_welds(status=InspectionStatus.PASSED)
    assert len(passed) == 1
    assert passed[0].weld_id == "W-01"

    # Filter by welder
    w101 = ledger.filter_welds(welder_id="W-101")
    assert len(w101) == 2

    # Filter by NDT method
    ut_welds = ledger.filter_welds(ndt_method=NdtMethod.UT)
    assert len(ut_welds) == 1
    assert ut_welds[0].weld_id == "W-02"

    # Filter by assembly
    c1_welds = ledger.filter_welds(assembly_mark="C1")
    assert len(c1_welds) == 2


def test_weld_inspection_ledger_qa_metrics():
    """Verify rollup metrics and welder audit calculations."""
    ledger = WeldInspectionLedger()
    w1 = WeldInspectionRecord("W-01", "C1", throat_size_mm=10.0, weld_length_mm=500.0, status=InspectionStatus.PASSED, welder_stencil_id="W-101", ndt_method=NdtMethod.VT)
    w2 = WeldInspectionRecord("W-02", "C1", throat_size_mm=10.0, weld_length_mm=500.0, status=InspectionStatus.RE_INSPECTED_PASSED, welder_stencil_id="W-101", ndt_method=NdtMethod.UT)
    w3 = WeldInspectionRecord("W-03", "B1", throat_size_mm=8.0, weld_length_mm=400.0, status=InspectionStatus.REPAIR_REQUIRED, welder_stencil_id="W-104", ndt_method=NdtMethod.MT)
    w4 = WeldInspectionRecord("W-04", "B1", throat_size_mm=8.0, weld_length_mm=600.0, status=InspectionStatus.PENDING, welder_stencil_id="W-104", ndt_method=NdtMethod.VT)

    ledger.add_welds([w1, w2, w3, w4])
    metrics = ledger.compute_qa_metrics()

    assert metrics["total_welds"] == 4
    assert metrics["total_weld_length_m"] == 2.0  # 500+500+400+600 = 2000mm = 2.0m
    assert metrics["inspected_count"] == 3
    assert metrics["inspected_pct"] == 75.0
    assert metrics["passed_count"] == 2
    assert metrics["repair_count"] == 1
    assert metrics["first_time_pass_rate_pct"] == pytest.approx(33.3, 0.1)
    assert metrics["overall_pass_rate_pct"] == pytest.approx(66.7, 0.1)

    # Welder audit
    welders = metrics["welder_performance"]
    assert "W-101" in welders
    assert welders["W-101"]["total_welds"] == 2
    assert welders["W-101"]["passed"] == 2
    assert welders["W-101"]["repair_rate_pct"] == 0.0

    assert "W-104" in welders
    assert welders["W-104"]["total_welds"] == 2
    assert welders["W-104"]["repairs"] == 1
    assert welders["W-104"]["repair_rate_pct"] == 50.0


def test_weld_inspection_ledger_exports():
    """Verify CSV, HTML, and JSON report exports."""
    ledger = WeldInspectionLedger("Harbor Bay Bridge")
    w1 = WeldInspectionRecord("W-01", "C101", throat_size_mm=10.0, weld_length_mm=500.0, status=InspectionStatus.PASSED, welder_stencil_id="W-101")
    w2 = WeldInspectionRecord("W-02", "B501", throat_size_mm=8.0, weld_length_mm=400.0, status=InspectionStatus.REPAIR_REQUIRED, welder_stencil_id="W-104")
    ledger.add_welds([w1, w2])

    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "weld_log.csv")
        html_path = os.path.join(tmpdir, "weld_report.html")
        json_path = os.path.join(tmpdir, "weld_ledger.json")

        # Test CSV export
        ledger.export_csv(csv_path)
        assert os.path.exists(csv_path)
        with open(csv_path, "r", encoding="utf-8") as f:
            csv_content = f.read()
            assert "Weld_ID" in csv_content
            assert "W-01" in csv_content
            assert "W-101" in csv_content

        # Test HTML export
        ledger.export_html_report(html_path)
        assert os.path.exists(html_path)
        with open(html_path, "r", encoding="utf-8") as f:
            html_content = f.read()
            assert "<!DOCTYPE html>" in html_content
            assert "W-01" in html_content
            assert "PASSED" in html_content
            assert "W-104" in html_content

        # Test JSON export
        ledger.export_json(json_path)
        assert os.path.exists(json_path)
        with open(json_path, "r", encoding="utf-8") as f:
            json_content = f.read()
            assert "Harbor Bay Bridge" in json_content
            assert "W-01" in json_content


def test_weld_inspection_dialog_init_and_tabs(qapp):
    """Verify PySide6 dialog initialization, tabs, and table population."""
    from gui.dialogs.weld_inspection_dialog import WeldInspectionDialog
    dlg = WeldInspectionDialog()
    assert dlg.windowTitle().startswith("Weld Quality Inspection")
    assert dlg.tab_widget.count() == 3

    # Table rows should match populated demo welds
    assert dlg.table_welds.rowCount() >= 5

    # Switch tabs
    dlg.tab_widget.setCurrentIndex(1)
    assert dlg.tab_widget.currentIndex() == 1
    dlg.tab_widget.setCurrentIndex(2)
    assert dlg.tab_widget.currentIndex() == 2

    dlg.close()


def test_weld_defect_scan_widget_rendering(qapp):
    """Verify 2D CAD canvas renders without errors."""
    from gui.dialogs.weld_inspection_dialog import WeldDefectScanWidget
    from PySide6.QtGui import QPixmap

    widget = WeldDefectScanWidget()
    defect = WeldDefectIndication(
        defect_type=WeldDefectType.CRACK,
        location_station_mm=100.0,
        length_mm=10.0,
        depth_mm=1.5
    )
    widget.update_weld(
        weld_id="W-TEST-01",
        throat_size_mm=12.0,
        weld_length_mm=400.0,
        ndt_method=NdtMethod.PAUT,
        defects=[defect],
        status=InspectionStatus.REPAIR_REQUIRED
    )

    # Render offscreen
    pixmap = QPixmap(500, 300)
    widget.render(pixmap)
    assert not pixmap.isNull()
    assert pixmap.width() == 500
    assert pixmap.height() == 300


def test_zero_emoji_compliance():
    """Verify strict Zero-Emoji Policy across all Phase 78 files."""
    phase78_files = [
        Path(str(_OPENBIM_ROOT / "core/welding/ndt_engine.py")),
        Path(str(_OPENBIM_ROOT / "core/welding/weld_inspection_ledger.py")),
        Path(str(_OPENBIM_ROOT / "core/welding/__init__.py")),
        Path(str(_OPENBIM_ROOT / "gui/dialogs/weld_inspection_dialog.py")),
    ]

    for p in phase78_files:
        full_path = Path(__file__).parent.parent / p.relative_to(str(_OPENBIM_ROOT))
        assert full_path.exists(), f"File {full_path} missing"
        content = full_path.read_text(encoding="utf-8")
        for char in content:
            code_point = ord(char)
            # Standard emoji ranges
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
