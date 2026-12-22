"""
Comprehensive Unit & Integration Test Suite for Phase 26:
Fabrication Detailing Automation & Advanced Production Tools.
Tests Plate Nesting (MaxRects BFD), Pure-Python Code 128 / QR Code Generators,
Assembly Barcode Tracker, Concrete Formwork Calculator, Macro 1060 Corner Chamfers,
Viewport3D tools/overlays, and MainWindow shortcuts/ribbons.
"""

import os
import pytest
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QKeyEvent, QPainter, QImage

from core.plate_nesting import (
    PlatePart, StockSheet, NestedPart, SheetNestingResult,
    NestingJobResult, PlateNestingEngine
)
from gui.dialogs.plate_nesting_dialog import PlateNestingDialog, NestingPreviewWidget

from core.barcode_tracker import (
    TrackingStatus, STATUS_COLORS, STATUS_SEQUENCE,
    AssemblyTrackingRecord, AssemblyTrackerEngine,
    Code128Generator, QRCodeGenerator
)
from gui.dialogs.barcode_tracking_dialog import BarcodeTrackingDialog, LabelPreviewWidget

from core.formwork_engine import (
    FormworkType, ElementFormworkItem, FormworkScheduleResult,
    FormworkCalculationEngine
)
from gui.dialogs.formwork_dialog import FormworkQuantityDialog, FormworkPreviewWidget

from core.connections import CornerSnip1060Connection
from core.connection_solver import TeklaComponentType
from gui.dialogs.corner_snip_dialog import CornerSnip1060Dialog, CornerSnipPreviewWidget

from gui.viewport_3d import Viewport3D
from gui.main_window import MainWindow


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance()
    if not app:
        app = QApplication([])
    return app


def test_plate_nesting_engine_maxrects_and_kpis(qapp):
    """Verifies 2D MaxRects bin packing, kerf allowance, scrap/utilization %, and DXF/SVG export."""
    parts = [
        PlatePart(id="p1", mark="BP1", width=400.0, length=500.0, thickness=20.0, quantity=2),
        PlatePart(id="p2", mark="ST1", width=150.0, length=300.0, thickness=20.0, quantity=4),
        PlatePart(id="p3", mark="GP1", width=600.0, length=800.0, thickness=20.0, quantity=1),
    ]

    res = PlateNestingEngine.pack_parts_into_sheets(
        parts=parts,
        default_stock_size=(3000.0, 1500.0),
        kerf_width=3.0,
        edge_margin=10.0,
        allow_rotation=True,
        thickness=20.0
    )

    assert isinstance(res, NestingJobResult)
    assert res.total_parts_nested == 7
    assert len(res.sheets) >= 1
    assert res.overall_utilization_pct > 0.0
    assert res.total_nested_weight_kg > 0.0
    assert res.total_cut_length_m > 0.0
    assert res.total_cutting_time_min > 0.0

    sheet1 = res.sheets[0]
    assert len(sheet1.nested_parts) == 7
    for np in sheet1.nested_parts:
        assert np.placed_width > 0.0
        assert np.placed_length > 0.0
        assert len(np.polygon) >= 4

    # DXF export verification
    dxf_text = PlateNestingEngine.export_dxf(res)
    assert "ENTITIES" in dxf_text
    assert "SHEET_BORDER" in dxf_text
    assert "PART_CUT" in dxf_text
    assert "EOF" in dxf_text

    # SVG export verification
    svg_text = PlateNestingEngine.export_svg(res, sheet_index=0)
    assert "<svg" in svg_text
    assert "</svg>" in svg_text
    assert "polygon" in svg_text

    # Report export verification
    rep = PlateNestingEngine.export_nesting_report(res)
    assert "TEKLA STRUCTURES PLATE NESTING" in rep
    assert "Total Sheets Used" in rep


def test_plate_nesting_dialog_and_model_extraction(qapp):
    """Verifies PlateNestingDialog lifecycle, preview widget, and model plate extraction."""
    dummy_scene = [
        {"id": "bp_1", "type": "BASE_PLATE", "name": "BP101", "width": 450.0, "length": 450.0, "thickness": 25.0},
        {"id": "st_1", "type": "STIFFENER", "name": "ST1", "width": 140.0, "length": 300.0, "thickness": 16.0},
        {"id": "beam_1", "type": "BEAM", "name": "B1", "length": 6000.0}
    ]

    extracted = PlateNestingEngine.extract_plates_from_scene(dummy_scene)
    assert len(extracted) == 2  # Only the 2 plate items
    assert extracted[0].mark == "BP101"

    dlg = PlateNestingDialog(scene_objects=dummy_scene)
    assert dlg.table_parts.rowCount() == 2

    # Change preset and add part
    dlg.cb_preset.setCurrentIndex(3)  # Medium format 3000 x 1500
    assert dlg.spin_sheet_l.value() == 3000.0
    assert dlg.spin_sheet_w.value() == 1500.0

    dlg._add_custom_part()
    assert dlg.table_parts.rowCount() == 3

    # Run auto nesting inside dialog
    dlg.run_nesting()
    assert dlg.nesting_job_result is not None
    assert dlg.preview_widget.sheet_result is not None

    dxf = dlg.export_dxf()
    assert len(dxf) > 50

    rep = dlg.export_report()
    assert len(rep) > 50


def test_pure_python_code128_generator():
    """Verifies pure-Python Code 128 (Subset B) barcode generation and checksum."""
    text = "TK:B101:PH1"
    bits = Code128Generator.encode_text_to_bits(text)
    assert isinstance(bits, str)
    assert set(bits).issubset({"0", "1"})
    assert bits.startswith("0000000000")  # Quiet zone
    assert bits.endswith("0000000000")    # Quiet zone

    svg = Code128Generator.generate_svg(text, width=280, height=60)
    assert "<svg" in svg
    assert text in svg
    assert "rect" in svg


def test_pure_python_qrcode_matrix_generator():
    """Verifies pure-Python ISO/IEC 18004 QR code matrix and SVG generation."""
    payload = "B101|PH1|UB457x191x82|1245kg|FABRICATED"
    matrix = QRCodeGenerator.generate_matrix(payload)
    assert isinstance(matrix, list)
    size = len(matrix)
    assert size in (21, 25, 29, 33)
    assert len(matrix[0]) == size

    # Finder patterns at 3 corners must have black center (3x3 black box inside 7x7)
    assert matrix[3][3] is True                 # Top-left center
    assert matrix[3][size - 4] is True          # Top-right center
    assert matrix[size - 4][3] is True          # Bottom-left center

    # Quiet separators must be light
    assert matrix[0][7] is False
    assert matrix[7][0] is False

    svg = QRCodeGenerator.generate_svg(payload, size_px=150)
    assert "<svg" in svg
    assert "</svg>" in svg
    assert 'width="150"' in svg


def test_assembly_tracker_engine_and_lifecycle():
    """Verifies 8-stage assembly production tracking, scan simulator, and label SVG."""
    dummy_scene = [
        {"id": "bm_1", "type": "BEAM", "name": "B101", "assembly_mark": "B101", "profile": "UB 457x191x82", "length": 7200.0, "weight": 590.0, "phase": 1},
        {"id": "col_1", "type": "COLUMN", "name": "C101", "assembly_mark": "C101", "profile": "UC 305x305x97", "length": 8500.0, "weight": 825.0, "phase": 1},
    ]

    tracker = AssemblyTrackerEngine(dummy_scene)
    assert len(tracker.assemblies) == 2
    assert "B101" in tracker.assemblies
    assert tracker.assemblies["B101"].current_status == TrackingStatus.PLANNED

    # Advance stage via scan code
    success, msg, rec = tracker.scan_code("B101")
    assert success is True
    assert rec.current_status == TrackingStatus.DETAILED

    # Explicit stage jump to FABRICATED
    success, msg, rec = tracker.scan_code("TK:B101:PH1", new_status=TrackingStatus.FABRICATED)
    assert success is True
    assert rec.current_status == TrackingStatus.FABRICATED

    # Advance to ERECTED
    tracker.set_status("B101", TrackingStatus.ERECTED)
    assert tracker.assemblies["B101"].current_status == TrackingStatus.ERECTED

    kpis = tracker.get_tracking_kpis()
    assert kpis["total_assemblies"] == 2
    assert kpis["pct_erected"] == 50.0

    # Printable shop-floor label SVG
    label_svg = AssemblyTrackerEngine.generate_printable_label_svg(tracker.assemblies["B101"])
    assert "B101" in label_svg
    assert "UB 457x191x82" in label_svg
    assert "ERECTED" in label_svg
    assert "<svg" in label_svg


def test_barcode_tracking_dialog(qapp):
    """Verifies BarcodeTrackingDialog UI, search filters, and scan simulator."""
    dlg = BarcodeTrackingDialog()
    assert dlg.table_assemblies.rowCount() > 0

    # Filter test
    dlg.cb_filter_phase.setCurrentText("Phase 1")
    assert dlg.table_assemblies.rowCount() > 0

    # Scan Simulator
    dlg.txt_scan_input.setText("C101")
    dlg._simulate_scan()
    assert dlg.tracker.assemblies["C101"].current_status == TrackingStatus.DETAILED

    # Advance stage
    dlg._advance_selected_stage()

    # CSV and SVG label exports
    csv = dlg.export_csv()
    assert "AssemblyMark,Phase" in csv
    assert "C101" in csv

    svg = dlg.export_label_svg()
    assert "<svg" in svg


def test_formwork_calculation_engine():
    """Verifies formwork 3D contact area calculation, junction deductions, and BOQ estimation."""
    scene = [
        {"id": "col_1", "type": "CONCRETE_COLUMN", "name": "C1", "width": 400.0, "depth": 400.0, "height": 3000.0},
        {"id": "beam_1", "type": "CONCRETE_BEAM", "name": "B1", "width": 300.0, "depth": 600.0, "length": 6000.0},
        {"id": "wall_1", "type": "WALL", "name": "W1", "length": 5000.0, "height": 3000.0, "thickness": 200.0, "openings": [{"width": 1000.0, "height": 2000.0}]},
        {"id": "slab_1", "type": "SLAB", "name": "S1", "length": 6000.0, "width": 4000.0, "thickness": 200.0},
        {"id": "ft_1", "type": "PAD_FOOTING", "name": "F1", "length": 2000.0, "width": 2000.0, "depth": 600.0},
        {"id": "pb_1", "type": "POUR_BREAK", "name": "PB1", "width": 4000.0, "depth": 200.0},
    ]

    res = FormworkCalculationEngine.calculate_formwork_from_scene(scene)
    assert isinstance(res, FormworkScheduleResult)
    assert res.total_net_m2 > 0.0
    assert res.wall_formwork_m2 > 0.0
    assert res.column_formwork_m2 > 0.0
    assert res.beam_formwork_m2 > 0.0
    assert res.slab_formwork_m2 > 0.0
    assert res.footing_formwork_m2 > 0.0
    assert res.bulkhead_formwork_m2 > 0.0
    assert res.total_plywood_sheets > 0
    assert res.total_props_count > 0

    csv = FormworkCalculationEngine.export_csv(res)
    assert "ElementID,Name,Category,Gross_m2" in csv
    assert "col_1" in csv
    assert "beam_1" in csv

    rep = FormworkCalculationEngine.export_report(res)
    assert "TEKLA STRUCTURES CONCRETE FORMWORK" in rep
    assert "Plywood Panels" in rep


def test_formwork_quantity_dialog(qapp):
    """Verifies FormworkQuantityDialog, preview widget, and face breakdown."""
    dlg = FormworkQuantityDialog()
    assert dlg.table_elements.rowCount() >= 5

    dlg.table_elements.selectRow(0)
    assert dlg.active_item is not None
    assert dlg.table_faces.rowCount() >= 1

    csv = dlg.export_csv()
    assert len(csv) > 20

    rep = dlg.export_report()
    assert len(rep) > 20


def test_corner_snip_macro1060_and_dialog(qapp):
    """Verifies Macro 1060 Corner Chamfers, AWS D1.1 fillet clearance, and NC1 AK block."""
    conn = CornerSnip1060Connection(
        cut_type="LINE_CUT",
        dx=35.0,
        dy=35.0,
        corners={"top_left": True, "bottom_left": True, "top_right": False, "bottom_right": False},
        plate_data={"width": 250.0, "length": 350.0, "thickness": 16.0}
    )
    assert conn.type == "CORNER_SNIP_1060"
    assert len(conn.polygon_vertices) == 6
    assert TeklaComponentType.CORNER_SNIP_1060.value == 1060

    dlg = CornerSnip1060Dialog()
    dlg.cb_type.setCurrentIndex(1)  # ARC_CUT
    assert dlg.spin_r.isEnabled() is True

    # Weld clearance calculation
    dlg.plate_data["parent_profile"] = "HEB 300"
    dlg._calc_weld_clearance()
    assert dlg.spin_dx.value() == 37.0  # r=27 + 10 = 37

    spec = dlg.apply_snips()
    assert spec["macro_number"] == 1060
    assert spec["plate_id"] == "PL101"

    ak = dlg.generate_nc1_ak()
    assert "AK" in ak
    assert "37.00" in ak


def test_viewport_and_mainwindow_phase26_integration(qapp):
    """Verifies Viewport3D dialog methods, overlays, shortcuts, ribbons, and catalog selection."""
    win = MainWindow()
    vp = win.viewport

    # 1. Viewport Dialog Methods
    dlg_nest = vp.open_plate_nesting_dialog()
    assert dlg_nest is not None

    dlg_bar = vp.open_barcode_tracker_dialog()
    assert dlg_bar is not None

    dlg_form = vp.open_formwork_dialog()
    assert dlg_form is not None

    dlg_snip = vp.open_corner_snip_dialog()
    assert dlg_snip is not None

    # 2. Apply corner snip 1060 to viewport scene
    prev_count = len(vp.scene_objects)
    vp.apply_corner_snip_1060({
        "plate_id": "PL_TEST",
        "width": 300.0,
        "length": 400.0,
        "cut_type": "LINE_CUT",
        "dx": 35.0,
        "dy": 35.0,
        "corners": {"top_left": True, "bottom_left": True, "top_right": False, "bottom_right": False}
    })
    assert len(vp.scene_objects) == prev_count + 1
    last_obj = vp.scene_objects[-1]
    assert last_obj["type"] == "COMPONENT_SYMBOL"
    assert last_obj["macro"] == "1060"

    # 3. Double click on Macro 1060
    vp.selected_object_id = last_obj["id"]
    ev_dbl = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_Return, Qt.KeyboardModifier.NoModifier)
    vp.open_corner_snip_dialog(last_obj)

    # 4. Rendering overlays test (paint onto QImage buffer)
    img = QImage(800, 600, QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(0)
    painter = QPainter(img)
    vp.show_barcode_tags = True
    vp.show_formwork_faces = True
    vp._draw_barcode_tags(painter)
    vp._draw_formwork_faces(painter)
    painter.end()

    # 5. KeyPressEvent shortcuts in Viewport3D
    ev_p = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_P, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier)
    vp.keyPressEvent(ev_p)

    ev_b = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_B, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier)
    vp.keyPressEvent(ev_b)

    ev_f = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_F, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier)
    vp.keyPressEvent(ev_f)

    # 6. MainWindow shortcuts check
    shortcut_seqs = [sc.key().toString() for sc in win._app_shortcuts]
    assert "Ctrl+Shift+P" in shortcut_seqs
    assert "Ctrl+Alt+B" in shortcut_seqs
    assert "Ctrl+Alt+F" in shortcut_seqs

    # 7. Component catalog dispatch for Macro 1060
    win._on_catalog_component_selected({"number": "1060", "name": "Corner Chamfers / Snips"})
