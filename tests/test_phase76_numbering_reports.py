"""
test_phase76_numbering_reports.py

Comprehensive Test Suite for Phase 76:
- Advanced Numbering Series Prefix & Range Allocation Manager
- Multi-Model Numbering Coordination & Collision Detection
- Organizer-Driven Fabrication Status & Material Takeoff Reports
- Interactive Numbering Series & Production Dashboard Dialog
- Zero-Emoji Policy Verification
"""

import os
import tempfile
import pytest
from PySide6.QtWidgets import QApplication

from core.numbering.legacy import NumberingEngine, PartGeometrySignature, PartType
from core.numbering.numbering_series import (
    NumberingPolicy, NumberingRange, RangeAllocationManager,
    AdvancedPositionMark, AdvancedNumberingSeries
)
from core.numbering.cross_model_numbering import (
    ConflictType, ModelNumberingRecord, CrossModelConflict,
    CrossModelNumberingLedger, CrossModelSyncEngine
)
from core.numbering.production_reports import (
    FabricationStatus, ProductionBOMRecord, OrganizerFilter, ProductionReportEngine
)
from gui.dialogs.numbering_series_dialog import NumberingSeriesDialog


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


# -----------------------------------------------------------------------------
# TASK 1: Numbering Series & Range Allocation Manager Tests
# -----------------------------------------------------------------------------
def test_numbering_range_capacity_and_exhaustion():
    nr = NumberingRange(
        range_id="RANGE-COL-TEST",
        prefix="C",
        start_number=100,
        end_number=105,
        assigned_to="Fabricator A"
    )
    assert nr.capacity == 6
    assert nr.used_count == 0
    assert nr.available_count == 6
    assert nr.utilization_ratio == 0.0
    assert not nr.is_exhausted
    assert nr.contains(103)
    assert not nr.contains(99)
    assert not nr.contains(106)

    # Allocate all numbers
    allocated = [nr.allocate_next() for _ in range(6)]
    assert allocated == [100, 101, 102, 103, 104, 105]
    assert nr.used_count == 6
    assert nr.available_count == 0
    assert nr.utilization_ratio == 1.0
    assert nr.is_exhausted

    # Overflow error when exhausted
    with pytest.raises(OverflowError):
        nr.allocate_next()


def test_range_allocation_manager_reservations_and_collision_detection():
    mgr = RangeAllocationManager()
    # Default ranges exist
    assert len(mgr.get_all_ranges()) >= 7

    # Reserve non-colliding custom range
    r1 = mgr.reserve_range("RANGE-B-SPECIAL", "B", 1500, 1999, "Yard 2", "Heavy trusses")
    assert r1.range_id == "RANGE-B-SPECIAL"
    assert mgr.get_range("RANGE-B-SPECIAL") is not None

    # Detect collisions: currently none for custom
    collisions_before = mgr.detect_range_collisions()
    assert len(collisions_before) == 0

    # Intentionally add overlapping range for prefix "B"
    # Existing default B is 500-999. Add 800-1200
    mgr.reserve_range("RANGE-B-OVERLAP", "B", 800, 1200, "Yard 3", "Overlapping batch")
    collisions = mgr.detect_range_collisions()
    assert len(collisions) >= 1
    assert any(c["prefix"] == "B" and c["overlap_span"] == (800, 999) for c in collisions)


def test_range_allocation_reuse_released_numbers():
    mgr = RangeAllocationManager()
    # Allocate 3 numbers for columns (prefix 'C', default 100-499)
    n1, rid1 = mgr.allocate_number("C")
    n2, rid2 = mgr.allocate_number("C")
    n3, rid3 = mgr.allocate_number("C")

    assert n1 == 100
    assert n2 == 101
    assert n3 == 102

    # Release number 101
    assert mgr.release_number("C", 101)

    # Allocate next with reuse_old=False -> should advance to 103
    n4, _ = mgr.allocate_number("C", reuse_old=False)
    assert n4 == 103

    # Allocate next with reuse_old=True -> should recycle 101
    n5, _ = mgr.allocate_number("C", reuse_old=True)
    assert n5 == 101


def test_numbering_policy_keep_existing_vs_force_sequential():
    series = AdvancedNumberingSeries()

    # Register two beams
    m1 = series.register_part(1, "BEAM", "W16X31", "A992", 6000.0)
    m2 = series.register_part(2, "BEAM", "W18X35", "A992", 7200.0)
    assert m1.mark == "B500"
    assert m2.mark == "B501"

    # Under KEEP_EXISTING_NUMBERS, renumbering unchanged parts retains their mark
    renumbered = series.renumber_all(NumberingPolicy.KEEP_EXISTING_NUMBERS)
    assert renumbered[1].mark == "B500"
    assert renumbered[2].mark == "B501"

    # Under FORCE_SEQUENTIAL, reset and renumber deterministically
    renumbered_seq = series.renumber_all(NumberingPolicy.FORCE_SEQUENTIAL)
    assert 1 in renumbered_seq and 2 in renumbered_seq
    # Beams renumbered starting from start number
    assert renumbered_seq[1].mark.startswith("B")
    assert renumbered_seq[2].mark.startswith("B")


def test_advanced_numbering_series_parts_and_assemblies():
    series = AdvancedNumberingSeries(length_tolerance=1.0)

    # Register identical columns -> same mark, quantity 2
    c1 = series.register_part(10, "COLUMN", "W14X90", "A992", 4000.0)
    c2 = series.register_part(11, "COLUMN", "W14X90", "A992", 4000.4)  # within 1.0mm tolerance
    assert c1.mark == c2.mark
    assert c1.quantity == 2
    assert c1.part_ids == [10, 11]

    # Register assemblies
    ass1 = series.register_assembly(100, main_part_id=10, main_type="COLUMN")
    assert ass1.mark.startswith("C")
    assert ass1.mark_type == "ASSEMBLY"

    # BOM summary
    bom = series.get_bom_summary()
    assert len(bom) >= 2
    part_row = next(r for r in bom if r["mark_type"] == "PART")
    assert part_row["quantity"] == 2
    assert part_row["profile"] == "W14X90"


def test_geometry_hash_with_tolerance():
    series = AdvancedNumberingSeries(length_tolerance=2.0)
    h1 = series.compute_geometry_hash("W14X90", "A992", 6000.0)
    h2 = series.compute_geometry_hash("W14X90", "A992", 6000.8)  # within 2.0mm bin tolerance (rounds to 6000.0)
    h3 = series.compute_geometry_hash("W14X90", "A992", 6005.0)  # beyond tolerance (rounds to 6004.0)

    assert h1 == h2
    assert h1 != h3


# -----------------------------------------------------------------------------
# TASK 2: Multi-Model Coordination & Conflict Detection Tests
# -----------------------------------------------------------------------------
def test_cross_model_conflict_same_mark_diff_geometry():
    ledger = CrossModelNumberingLedger(project_id="AIRPORT_EXPANSION")

    # Model A: B101 is W24X68 L=9000
    rec_a = [ModelNumberingRecord("TERM_A", "Terminal A", "B101", "ASSEMBLY", "hash_w24x68_9000", "BEAM", "W24X68", "A992", 9000.0, 911.7, 10)]
    # Model B: B101 is W16X31 L=6000 (COLLISION!)
    rec_b = [ModelNumberingRecord("CONCOURSE", "Concourse B", "B101", "ASSEMBLY", "hash_w16x31_6000", "BEAM", "W16X31", "A992", 6000.0, 276.6, 15)]

    ledger.register_model("TERM_A", "Terminal A", rec_a)
    ledger.register_model("CONCOURSE", "Concourse B", rec_b)

    conflicts = ledger.detect_conflicts()
    assert len(conflicts) == 1
    c = conflicts[0]
    assert c.conflict_type == ConflictType.SAME_MARK_DIFFERENT_GEOMETRY
    assert c.severity == "CRITICAL"
    assert c.mark == "B101"
    assert set(c.models_involved) == {"TERM_A", "CONCOURSE"}


def test_cross_model_conflict_diff_mark_same_geometry():
    ledger = CrossModelNumberingLedger()

    # Identical geometry (hash_c1), but marked C101 in Model A and C205 in Model B
    rec_a = [ModelNumberingRecord("BLD_1", "Building 1", "C101", "ASSEMBLY", "hash_c1", "COLUMN", "W14X90", "A992", 4200.0, 562.8, 4)]
    rec_b = [ModelNumberingRecord("BLD_2", "Building 2", "C205", "ASSEMBLY", "hash_c1", "COLUMN", "W14X90", "A992", 4200.0, 562.8, 8)]

    ledger.register_model("BLD_1", "Building 1", rec_a)
    ledger.register_model("BLD_2", "Building 2", rec_b)

    conflicts = ledger.detect_conflicts()
    assert len(conflicts) == 1
    c = conflicts[0]
    assert c.conflict_type == ConflictType.DIFFERENT_MARK_SAME_GEOMETRY
    assert c.severity == "INFO"
    assert "C101" in c.mark and "C205" in c.mark


def test_cross_model_reconciliation_model_prefix():
    ledger = CrossModelNumberingLedger()
    rec_a = [ModelNumberingRecord("M1", "Sub-model 1", "B500", "ASSEMBLY", "hash_a", "BEAM", "W21X50", "A992", 8000.0, 595.0, 6)]
    rec_b = [ModelNumberingRecord("M2", "Sub-model 2", "B500", "ASSEMBLY", "hash_b", "BEAM", "W18X35", "A992", 7000.0, 364.0, 6)]
    ledger.register_model("M1", "Sub-model 1", rec_a)
    ledger.register_model("M2", "Sub-model 2", rec_b)

    sync_engine = CrossModelSyncEngine(ledger)
    modified = sync_engine.reconcile_with_model_prefix()
    assert modified == 2

    # Check updated marks
    m1_records = ledger.get_records_for_model("M1")
    m2_records = ledger.get_records_for_model("M2")
    assert m1_records[0].mark == "M1-B500"
    assert m2_records[0].mark == "M2-B500"

    # Conflicts should now be resolved
    conflicts_after = ledger.detect_conflicts()
    assert len(conflicts_after) == 0


def test_cross_model_reconciliation_unify_identical():
    ledger = CrossModelNumberingLedger()
    rec_a = [ModelNumberingRecord("M1", "Sub-model 1", "B500", "ASSEMBLY", "hash_same", "BEAM", "W21X50", "A992", 8000.0, 595.0, 6)]
    rec_b = [ModelNumberingRecord("M2", "Sub-model 2", "B600", "ASSEMBLY", "hash_same", "BEAM", "W21X50", "A992", 8000.0, 595.0, 4)]
    ledger.register_model("M1", "Sub-model 1", rec_a)
    ledger.register_model("M2", "Sub-model 2", rec_b)

    sync_engine = CrossModelSyncEngine(ledger)
    unified = sync_engine.unify_identical_geometry()
    assert unified == 1

    m2_records = ledger.get_records_for_model("M2")
    assert m2_records[0].mark == "B500"

    # Federated BOM should aggregate quantity: 6 + 4 = 10
    bom = ledger.get_federated_bom()
    assert len(bom) == 1
    assert bom[0]["mark"] == "B500"
    assert bom[0]["quantity"] == 10


def test_cross_model_ledger_json_roundtrip():
    ledger = CrossModelNumberingLedger(project_id="STADIUM_PROJ")
    recs = [ModelNumberingRecord("ZONE_1", "North Stand", "C1", "ASSEMBLY", "h1", "COLUMN", "W14X132", "A992", 5000.0, 982.0, 4)]
    ledger.register_model("ZONE_1", "North Stand", recs)

    json_str = ledger.to_json()
    assert "STADIUM_PROJ" in json_str
    assert "North Stand" in json_str

    restored = CrossModelNumberingLedger.from_json(json_str)
    assert restored.project_id == "STADIUM_PROJ"
    assert "ZONE_1" in restored.get_registered_models()
    assert len(restored.get_records_for_model("ZONE_1")) == 1


# -----------------------------------------------------------------------------
# TASK 3: Organizer & Production BOM Reports Tests
# -----------------------------------------------------------------------------
def test_production_reports_metrics_and_takeoff():
    engine = ProductionReportEngine()

    r1 = ProductionBOMRecord(
        mark="C101", mark_type="ASSEMBLY", name="Main Col", profile="W14X90", material="A992",
        quantity=4, length_mm=4000.0, width_mm=370.0, height_mm=356.0,
        unit_weight_kg=536.0, paint_code="FIREPROOF_120MIN", phase=1, status=FabricationStatus.FABRICATED
    )
    r2 = ProductionBOMRecord(
        mark="B501", mark_type="ASSEMBLY", name="Floor Girder", profile="W24X68", material="A992",
        quantity=10, length_mm=9000.0, width_mm=227.0, height_mm=603.0,
        unit_weight_kg=911.7, paint_code="PRIMER_60UM", phase=2, status=FabricationStatus.ERECTED
    )
    engine.add_records([r1, r2])

    summary = engine.compute_takeoff_summary()
    assert summary["total_elements"] == 14
    assert summary["total_assemblies"] == 14
    # Total weight: 4*536 + 10*911.7 = 2144 + 9117 = 11261 kg = 11.261 tonnes
    assert pytest.approx(summary["total_tonnes"], rel=1e-2) == 11.261
    assert pytest.approx(summary["total_linear_meters"], rel=1e-2) == (4*4.0 + 10*9.0)  # 106.0 m
    # Status progress
    assert summary["percent_fabricated"] == 100.0  # Both are fabricated or erected
    assert summary["percent_erected"] > 0.0


def test_production_reports_status_lifecycle_and_qr():
    engine = ProductionReportEngine()
    r = ProductionBOMRecord(mark="B101", quantity=2, profile="HEA300")
    engine.add_record(r)

    assert r.status == FabricationStatus.PLANNED
    assert "NEXTRUCTURES|ASSEMBLY|B101" in r.qr_data

    # Update status to SHIPPED
    updated = engine.update_status("B101", FabricationStatus.SHIPPED, sign_off_by="Dispatcher_Bob")
    assert updated == 1
    assert r.status == FabricationStatus.SHIPPED
    assert r.sign_off_by == "Dispatcher_Bob"
    assert "STATUS:SHIPPED" in r.qr_data


def test_production_reports_multi_format_exports():
    engine = ProductionReportEngine()
    r1 = ProductionBOMRecord("C101", "ASSEMBLY", "Corner Column", "W14X90", "A992", 2, 4000.0, unit_weight_kg=536.0, phase=1, status=FabricationStatus.FABRICATED)
    r2 = ProductionBOMRecord("B501", "ASSEMBLY", "Main Beam", "W24X68", "A992", 4, 8000.0, unit_weight_kg=810.0, phase=1, status=FabricationStatus.APPROVED)
    engine.add_records([r1, r2])

    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "report.csv")
        html_path = os.path.join(tmpdir, "report.html")
        txt_path = os.path.join(tmpdir, "report.txt")
        json_path = os.path.join(tmpdir, "report.json")

        # Export CSV
        engine.export_csv(csv_path)
        assert os.path.exists(csv_path)
        with open(csv_path, "r", encoding="utf-8") as f:
            csv_content = f.read()
            assert "Mark,Type,Name" in csv_content
            assert "C101,ASSEMBLY" in csv_content

        # Export HTML
        engine.export_html(html_path)
        assert os.path.exists(html_path)
        with open(html_path, "r", encoding="utf-8") as f:
            html_content = f.read()
            assert "<!DOCTYPE html>" in html_content
            assert "Total Structural Tonnage" in html_content
            assert "C101" in html_content

        # Export TXT
        engine.export_txt(txt_path)
        assert os.path.exists(txt_path)
        with open(txt_path, "r", encoding="utf-8") as f:
            txt_content = f.read()
            assert "NEXTRUCTURES PRODUCTION & FABRICATION TAKEOFF REPORT" in txt_content
            assert "C101" in txt_content

        # Export JSON
        engine.export_json(json_path)
        assert os.path.exists(json_path)
        with open(json_path, "r", encoding="utf-8") as f:
            json_content = f.read()
            assert "report_format_version" in json_content
            assert "records" in json_content


# -----------------------------------------------------------------------------
# TASK 4: Dialog UI & Zero-Emoji Policy Tests
# -----------------------------------------------------------------------------
def test_numbering_series_dialog_instantiation_and_zero_emojis(qapp):
    mock_scene = [
        {"id": 1, "name": "COL 1", "type": "COLUMN", "profile": "W14X90", "material": "A992", "dx": 370, "dy": 356, "dz": 4000, "phase": 1},
        {"id": 2, "name": "BEAM 1", "type": "BEAM", "profile": "W24X68", "material": "A992", "dx": 9000, "dy": 227, "dz": 603, "phase": 1}
    ]
    dlg = NumberingSeriesDialog(scene_objects=mock_scene)
    assert dlg.tabs.count() == 3
    assert dlg.tabs.tabText(0) == "Numbering Series and Ranges"
    assert dlg.tabs.tabText(1) == "Multi-Model Coordination"
    assert dlg.tabs.tabText(2) == "Production BOM and Takeoff"

    # Tab 1: Ranges table
    assert dlg.table_ranges.columnCount() == 9
    assert dlg.table_ranges.rowCount() >= 7

    # Tab 2: Conflicts table
    assert dlg.table_conflicts.columnCount() == 7

    # Tab 3: Production BOM table
    assert dlg.table_bom.columnCount() == 13
    assert dlg.table_bom.rowCount() >= 2

    # Verification of zero emojis across UI titles, labels, buttons, headers
    all_texts = [
        dlg.windowTitle(),
        dlg.tabs.tabText(0),
        dlg.tabs.tabText(1),
        dlg.tabs.tabText(2),
        dlg.status_lbl.text(),
        dlg.btn_run_numbering.text(),
        dlg.btn_reconcile_prefix.text(),
        dlg.btn_unify_identical.text(),
        dlg.btn_export_csv.text(),
        dlg.btn_export_html.text(),
        dlg.btn_export_txt.text()
    ]
    for text in all_texts:
        for ch in text:
            assert ord(ch) < 0x1F300 or ord(ch) > 0x1FAFF, f"Emoji detected in UI string: {text}"

    dlg.close()
