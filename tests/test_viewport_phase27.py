"""
Comprehensive Unit & Integration Test Suite for Phase 27:
Fabrication Automation & Advanced Detailing Parity.
Tests Automated CNC DSTV Sawing & Bevel Cut Angle Engine,
Shipping Container & Flatbed Truck Packing Optimizer,
Component 1047 Anchor Bolt Group & Template Layout Generator,
Component 74 Sag Rods & Anti-Sag Purlin Bracing System,
Viewport3D tools/shortcuts, and MainWindow integration.
"""

import os
import pytest
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QKeyEvent, QPainter, QImage

from core.saw_cutting import (
    SawMachineSpec, SawCutParameters, SawCutResult, SawCuttingEngine
)
from gui.dialogs.saw_cutting_dialog import SawCuttingDialog, SawCutPreviewWidget

from core.truck_packing import (
    STANDARD_VEHICLES, VehicleSpecification, CargoPackage,
    PackedCargoItem, TruckLoadResult, TruckPackingOptimizer
)
from gui.dialogs.truck_packing_dialog import TruckPackingDialog, TruckTrailerCanvas

from core.connections import AnchorBolt1047Connection, SagRod74Connection
from core.connection_solver import TeklaComponentType
from gui.dialogs.anchor_bolt_dialog import AnchorBoltCageDialog, AnchorBoltPreviewWidget
from gui.dialogs.sag_rod_dialog import SagRodDialog, SagRodPreviewWidget

from gui.viewport_3d import Viewport3D
from gui.main_window import MainWindow


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance()
    if not app:
        app = QApplication([])
    return app


def test_saw_cutting_engine_and_kpis(qapp):
    """Verifies compound miter & bevel cuts, 3D vertices, machine envelope check, and DSTV NC1 KA blocks."""
    params = SawCutParameters(
        member_id="B1",
        member_mark="B101",
        profile_name="IPE300",
        total_length=6000.0,
        depth=300.0,
        flange_width=150.0,
        web_thickness=7.1,
        flange_thickness=10.7,
        start_miter_deg=15.0,
        start_bevel_deg=10.0,
        start_clearance=5.0,
        end_miter_deg=-15.0,
        end_bevel_deg=0.0,
        end_clearance=5.0
    )

    machine = SawMachineSpec(model_name="Kaltenbach KBS 620 DG")
    res = SawCuttingEngine.calculate_saw_cut(params, machine)

    assert isinstance(res, SawCutResult)
    assert res.effective_length < 6000.0
    assert res.effective_length > 5800.0
    assert len(res.start_cut_vertices) == 4
    assert len(res.end_cut_vertices) == 4
    assert res.developed_cut_length_start > 0.0
    assert res.developed_cut_length_end > 0.0
    assert res.cut_cross_section_area_mm2 > 0.0
    assert res.estimated_saw_time_min > 0.0
    assert res.is_feasible is True
    assert "FEASIBLE" in res.feasibility_notes[0]

    # Verify DSTV KA block structure
    assert "KA" in res.dstv_ka_block
    assert "v" in res.dstv_ka_block
    assert "h" in res.dstv_ka_block
    assert "EN" in res.dstv_ka_block

    # Verify full DSTV NC1 output
    assert "ST" in res.full_dstv_nc1
    assert "IPE300" in res.full_dstv_nc1
    assert "B101" in res.full_dstv_nc1

    # Verify Machine Capacity Exceeded branch
    extreme_params = SawCutParameters(
        member_id="B2",
        profile_name="HEB1000",
        flange_width=800.0,  # Exceeds max 620 mm
        start_miter_deg=75.0 # Exceeds max 60 deg
    )
    res_extreme = SawCuttingEngine.calculate_saw_cut(extreme_params, machine)
    assert res_extreme.is_feasible is False
    assert any("exceeds machine limit" in n for n in res_extreme.feasibility_notes)
    assert any("exceeds saw vise" in n for n in res_extreme.feasibility_notes)

    # Scene extraction test
    dummy_scene = [
        {"id": "BEAM_1", "type": "BEAM", "dx": 5000.0, "dy": 150.0, "dz": 300.0, "start_point": (0, 0, 0), "end_point": (5000, 0, 1000)},
        {"id": "COL_1", "type": "COLUMN", "dx": 4000.0, "dy": 300.0, "dz": 300.0}
    ]
    extracted = SawCuttingEngine.extract_saw_cuts_from_scene(dummy_scene)
    assert len(extracted) == 2
    assert extracted[0].start_miter_deg != 0.0  # Sloped rafter detection


def test_saw_cutting_dialog_and_preview(qapp):
    """Verifies SawCuttingDialog controls, parameter updates, CAD canvas paintEvent, and apply signal."""
    dlg = SawCuttingDialog()
    assert dlg.windowTitle() == "CNC DSTV Sawing & Bevel Cut Angle Engine"

    # Test profile change
    dlg.combo_profile.setCurrentText("IPE400")
    assert dlg.spin_depth.value() == 400.0

    # Test angular modification
    dlg.spin_a1.setValue(20.0)
    dlg.spin_b1.setValue(5.0)
    dlg.spin_a2.setValue(-20.0)
    assert dlg.result is not None
    assert dlg.result.start_miter_deg == 20.0

    # Test SawCutPreviewWidget paintEvent offscreen
    img = QImage(500, 300, QImage.Format.Format_ARGB32)
    img.fill(Qt.GlobalColor.black)
    painter = QPainter(img)
    dlg.preview_canvas.paintEvent(None)
    painter.end()

    # Test signal emission
    received = []
    dlg.saw_cuts_applied.connect(lambda data: received.append(data))
    dlg._on_apply()
    assert len(received) == 1
    assert "effective_length" in received[0]


def test_truck_packing_optimizer_and_manifest(qapp):
    """Verifies 3D shipping container & trailer packing, CoG calculation, axle weight split, and manifest CSV."""
    packages = [
        CargoPackage("PKG_1", "COL_C1", 6000.0, 300.0, 300.0, 850.0, quantity=4, phase=1),
        CargoPackage("PKG_2", "BEAM_B1", 8000.0, 200.0, 400.0, 620.0, quantity=6, phase=2),
        CargoPackage("PKG_3", "RAFTER_R1", 7500.0, 250.0, 350.0, 540.0, quantity=4, phase=2),
    ]

    veh = STANDARD_VEHICLES["FLATBED_13_6M"]
    res = TruckPackingOptimizer.pack_transport(packages=packages, vehicle=veh, pack_by_phase=True)

    assert isinstance(res, TruckLoadResult)
    assert len(res.packed_items) == 14  # 4 + 6 + 4
    assert len(res.unpacked_items) == 0
    assert res.total_cargo_weight_kg > 5000.0
    assert res.payload_utilization_pct > 0.0
    assert res.volume_utilization_pct > 0.0

    # Verify CoG within trailer wheelbase
    assert res.cog_x_mm > 0.0
    assert res.cog_x_mm < veh.internal_length_mm

    # Verify Axle load split
    assert res.kingpin_load_kg > 0.0
    assert res.bogie_load_kg > 0.0
    assert res.kingpin_load_kg <= veh.max_kingpin_load_kg
    assert res.bogie_load_kg <= veh.max_bogie_load_kg
    assert res.axle_balance_status == "BALANCED"

    # Verify Manifest CSV and text summary
    assert "Index,PackageID,Mark" in res.manifest_csv
    assert "COL_C1" in res.manifest_csv
    assert "BEAM_B1" in res.manifest_csv
    assert "TEKLA STRUCTURES SHIPPING & TRUCK PACKING" in res.summary_text

    # Verify Scene extraction
    dummy_scene = [
        {"id": "C101", "name": "COLUMN_C1", "type": "COLUMN", "dx": 300.0, "dy": 300.0, "dz": 6000.0, "phase": 1},
        {"id": "B201", "name": "BEAM_B1", "type": "BEAM", "dx": 8000.0, "dy": 200.0, "dz": 400.0, "phase": 2}
    ]
    extracted = TruckPackingOptimizer.extract_assemblies_for_transport(dummy_scene)
    assert len(extracted) == 2
    assert extracted[0].length_mm == 6000.0
    assert extracted[1].length_mm == 8000.0


def test_truck_packing_dialog_and_canvas(qapp):
    """Verifies TruckPackingDialog vehicle switching, CAD canvas rendering (Plan & Elevation), and apply signal."""
    dlg = TruckPackingDialog()
    assert "Shipping Container & Flatbed Truck Packing" in dlg.windowTitle()

    # Switch vehicle to ISO 40ft
    dlg.combo_vehicle.setCurrentIndex(1) # ISO_40FT
    assert dlg.result is not None
    assert dlg.result.vehicle.vehicle_type == "ISO_40FT"

    # Test Canvas paintEvent
    img = QImage(650, 300, QImage.Format.Format_ARGB32)
    img.fill(Qt.GlobalColor.black)
    painter = QPainter(img)
    dlg.canvas.paintEvent(None)
    painter.end()

    # Verify Manifest table row count
    assert dlg.table.rowCount() == len(dlg.result.packed_items)

    # Test signal emission
    received = []
    dlg.load_plan_applied.connect(lambda data: received.append(data))
    dlg._on_apply()
    assert len(received) == 1
    assert "total_weight_kg" in received[0]


def test_anchor_bolt_1047_connection_and_capacity(qapp):
    """Verifies Component 1047 Anchor Bolt Group, positioning template, leveling nuts, and EN 1992-4 breakout."""
    conn = AnchorBolt1047Connection(
        bolt_type="L_BOLT",
        bolt_diameter=24.0,
        bolt_grade="8.8",
        num_bolts_x=2,
        num_bolts_y=2,
        spacing_x=250.0,
        spacing_y=350.0,
        embedment_depth=500.0,
        hook_length=120.0,
        projection=150.0,
        grout_thickness=30.0,
        has_template=True,
        template_type="STEEL",
        template_thickness=8.0,
        fck_concrete=30.0
    )

    data = conn.build()
    assert data["macro_number"] == 1047
    assert len(conn.bolts_data) == 4
    for b in conn.bolts_data:
        assert b["diameter"] == 24.0
        assert b["top_z"] == 150.0
        assert b["bottom_z"] == -(30.0 + 500.0)
        assert b["hook_length"] == 120.0
        assert b["leveling_nut_z"] == -15.0

    # Verify Positioning Template Plate
    assert len(conn.plates) == 1
    tmpl = conn.plates[0]
    assert tmpl["thickness"] == 8.0
    assert len(tmpl["hole_positions"]) == 4
    assert len(tmpl["tie_wire_holes"]) == 4

    # Verify EN 1992-4 structural capacity report
    cap = conn.capacity_report
    assert cap["num_bolts"] == 4
    assert cap["steel_tension_kn"] > 0.0
    assert cap["concrete_breakout_kn"] > 0.0
    assert cap["design_tension_kn"] > 0.0
    assert cap["total_weight_kg"] > 0.0

    # Check Enum Parity
    assert TeklaComponentType.ANCHOR_BOLT_1047 == 1047


def test_anchor_bolt_dialog_and_preview(qapp):
    """Verifies AnchorBoltCageDialog parameter spinboxes, 2D elevation/plan canvas rendering, and apply signal."""
    dlg = AnchorBoltCageDialog()
    assert "Anchor Bolt Group" in dlg.windowTitle()

    # Modify parameters
    dlg.combo_size.setCurrentText("M30")
    dlg.spin_hef.setValue(600.0)
    dlg.spin_nx.setValue(2)
    dlg.spin_ny.setValue(3)

    assert dlg.connection is not None
    assert len(dlg.connection.bolts_data) == 6

    # Test Canvas paintEvent offscreen
    img = QImage(500, 300, QImage.Format.Format_ARGB32)
    img.fill(Qt.GlobalColor.black)
    painter = QPainter(img)
    dlg.preview_canvas.paintEvent(None)
    painter.end()

    # Test apply signal
    received = []
    dlg.anchor_applied.connect(lambda data: received.append(data))
    dlg._on_apply()
    assert len(received) == 1
    assert received[0]["macro"] == 1047
    assert len(received[0]["bolts"]) == 6


def test_sag_rod_74_connection_and_patterns(qapp):
    """Verifies Component 74 Sag Rods, multiple line patterns, apex ties, fly bracings, and BOM."""
    conn = SagRod74Connection(
        rod_diameter=16.0,
        rod_pattern="TWO_ROWS",
        bay_length=6000.0,
        purlin_spacing=1400.0,
        num_purlin_lines=5,
        has_apex_tie=True,
        has_fly_bracing=True
    )

    data = conn.build()
    assert data["macro_number"] == 74
    assert data["num_rod_lines"] == 2  # TWO_ROWS = 2 lines (at L/3 and 2L/3)
    # 2 lines * (5 purlins - 1 spaces) = 8 sag rods
    assert len(conn.sag_rods) == 8
    assert len(conn.apex_ties) == 4    # 2 pairs of diagonal ties
    assert len(conn.fly_braces) > 0
    assert conn.total_weight_kg > 0.0

    # Test THREE_ROWS pattern
    conn3 = SagRod74Connection(rod_pattern="THREE_ROWS", num_purlin_lines=4)
    data3 = conn3.build()
    assert data3["num_rod_lines"] == 3
    assert len(conn3.sag_rods) == 9    # 3 lines * 3 spaces

    # Check Enum Parity
    assert TeklaComponentType.SAG_ROD_74 == 74


def test_sag_rod_dialog_and_preview(qapp):
    """Verifies SagRodDialog controls, purlin bay schematic preview canvas, and apply signal."""
    dlg = SagRodDialog()
    assert "Sag Rods & Anti-Sag" in dlg.windowTitle()

    # Modify parameters
    dlg.spin_bay.setValue(7500.0)
    dlg.combo_pat.setCurrentIndex(1) # TWO_ROWS
    dlg.spin_np.setValue(5)

    assert dlg.connection is not None
    assert dlg.connection.bay_length == 7500.0
    assert dlg.connection.rod_pattern == "TWO_ROWS"

    # Test Canvas paintEvent offscreen
    img = QImage(550, 300, QImage.Format.Format_ARGB32)
    img.fill(Qt.GlobalColor.black)
    painter = QPainter(img)
    dlg.preview_canvas.paintEvent(None)
    painter.end()

    # Test apply signal
    received = []
    dlg.sag_rod_applied.connect(lambda data: received.append(data))
    dlg._on_apply()
    assert len(received) == 1
    assert received[0]["macro"] == 74
    assert len(received[0]["sag_rods"]) > 0


def test_viewport_phase27_integration_and_shortcuts(qapp):
    """Verifies Viewport3D dialog openers, scene application, double-click dispatchers, and Ctrl+Alt+T / Ctrl+Alt+S shortcuts."""
    vp = Viewport3D()

    # 1. Saw cutting dialog opener
    saw_dlg = vp.open_saw_cutting_dialog()
    assert saw_dlg is not None
    assert isinstance(saw_dlg, SawCuttingDialog)

    # 2. Truck packing dialog opener
    truck_dlg = vp.open_truck_packing_dialog()
    assert truck_dlg is not None
    assert isinstance(truck_dlg, TruckPackingDialog)

    # 3. Anchor bolt dialog opener and scene applicator
    anchor_dlg = vp.open_anchor_bolt_dialog()
    assert anchor_dlg is not None
    assert isinstance(anchor_dlg, AnchorBoltCageDialog)

    init_cnt = len(vp.scene_objects)
    vp.apply_anchor_bolt_1047({
        "bolt_type": "L_BOLT",
        "bolt_diameter": 24.0,
        "num_bolts_x": 2,
        "num_bolts_y": 2,
        "spacing_x": 200.0,
        "spacing_y": 200.0,
        "embedment_depth": 400.0
    })
    assert len(vp.scene_objects) == init_cnt + 1
    added_anchor = vp.scene_objects[-1]
    assert added_anchor["type"] == "COMPONENT_SYMBOL"
    assert added_anchor["macro"] == "1047"

    # 4. Sag rod dialog opener and scene applicator
    sag_dlg = vp.open_sag_rod_dialog()
    assert sag_dlg is not None
    assert isinstance(sag_dlg, SagRodDialog)

    vp.apply_sag_rod_74({
        "rod_diameter": 16.0,
        "rod_pattern": "ONE_ROW",
        "bay_length": 6000.0,
        "purlin_spacing": 1400.0,
        "num_purlin_lines": 4
    })
    assert len(vp.scene_objects) == init_cnt + 2
    added_sag = vp.scene_objects[-1]
    assert added_sag["type"] == "COMPONENT_SYMBOL"
    assert added_sag["macro"] == "74"

    # 5. Keyboard shortcuts: Ctrl+Alt+T and Ctrl+Alt+S
    vp._last_truck_dlg = None
    vp._last_saw_dlg = None

    ev_truck = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_T, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier)
    vp.keyPressEvent(ev_truck)
    assert getattr(vp, "_last_truck_dlg", None) is not None

    ev_saw = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_S, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier)
    vp.keyPressEvent(ev_saw)
    assert getattr(vp, "_last_saw_dlg", None) is not None

    # 6. Context menu validation
    menu = vp._show_tekla_context_menu(QPointF(100, 100), QPointF(100, 100), exec_menu=False)
    action_texts = [a.text() for a in menu.actions()]
    assert any("Saw Cutting" in t for t in action_texts)
    assert any("Truck Packing" in t for t in action_texts)
    assert any("Anchor Bolt Group (1047)" in t for t in action_texts)
    assert any("Anti-Sag Rods & Bracing (74)" in t for t in action_texts)


def test_main_window_phase27_integration(qapp):
    """Verifies MainWindow menus, ribbons, _app_shortcuts, and Component Catalog dispatchers for Phase 27."""
    mw = MainWindow()

    # Check _app_shortcuts
    shortcut_seqs = [sc.key().toString() for sc in mw._app_shortcuts]
    assert "Ctrl+Alt+T" in shortcut_seqs
    assert "Ctrl+Alt+S" in shortcut_seqs

    # Check Component Catalog dispatcher for Macro 1047 and 74
    mw.viewport._last_anchor_dlg = None
    mw.viewport._last_sag_dlg = None

    mw._on_catalog_component_selected({"number": "1047", "name": "Anchor Bolt Group"})
    assert getattr(mw.viewport, "_last_anchor_dlg", None) is not None

    mw._on_catalog_component_selected({"number": "74", "name": "Sag Rods & Bracing"})
    assert getattr(mw.viewport, "_last_sag_dlg", None) is not None

    mw.close()
