"""
tests/test_viewport_phase64.py

Comprehensive Test Suite for Phase 64:
- Subsea Pipeline Inline Sled (ILS) & Branch Tee Module (Component 1030 / Ctrl+Shift+F1)
- Offshore Jacket Grout Monitoring Sensor Bracket & Infill Tubing Clamp (Macro S23 / Ctrl+Shift+F2)
- Subsea Production Manifold Multipath Choke Valve Skid (Component 1029 / Ctrl+Shift+F3)
- Offshore Wind Monopile Seabed Scour Protection Collar & Frond Mat Flange (Macro S21 / Ctrl+Shift+F4)
- Engines, Dialogs, Live 2D Preview Canvases, Viewport Openers, Shortcuts & MainWindow Catalog Integration.
"""

import os
import pytest
from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QKeyEvent, QPaintEvent, QRegion
from PySide6.QtWidgets import QApplication

from core.connection_solver import TeklaComponentType
from core.subsea_inline_sled_tee_engine import (
    SubseaInlineSledTeeParameters, SubseaInlineSledTeeEngine,
    SubseaInlineSledTeeReport, TeeBarredType
)
from core.offshore_jacket_grout_sensor_engine import (
    OffshoreJacketGroutSensorParameters, OffshoreJacketGroutSensorEngine,
    OffshoreJacketGroutSensorReport, GroutSensorTechnology
)
from core.subsea_choke_valve_skid_engine import (
    SubseaChokeValveSkidParameters, SubseaChokeValveSkidEngine,
    SubseaChokeValveSkidReport, ChokeTrimType
)
from core.offshore_monopile_scour_collar_engine import (
    OffshoreMonopileScourCollarParameters, OffshoreMonopileScourCollarEngine,
    OffshoreMonopileScourCollarReport, ScourCollarProfileType
)

from gui.dialogs.subsea_inline_sled_tee_dialog import (
    SubseaInlineSledTeeDialog, SubseaInlineSledTeePreviewWidget
)
from gui.dialogs.offshore_jacket_grout_sensor_dialog import (
    OffshoreJacketGroutSensorDialog, OffshoreJacketGroutSensorPreviewWidget
)
from gui.dialogs.subsea_choke_valve_skid_dialog import (
    SubseaChokeValveSkidDialog, SubseaChokeValveSkidPreviewWidget
)
from gui.dialogs.offshore_monopile_scour_collar_dialog import (
    OffshoreMonopileScourCollarDialog, OffshoreMonopileScourCollarPreviewWidget
)

from gui.viewport_3d import Viewport3D
from gui.main_window import MainWindow
from gui.components_catalog_dock import ComponentsCatalogDock


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


# ==============================================================================
# 1. Enum Registration Test
# ==============================================================================

def test_enum_registration_phase64():
    """Verifies TeklaComponentType registration for all Phase 64 components."""
    assert TeklaComponentType.SUBSEA_INLINE_SLED_TEE_1030 == 1030
    assert TeklaComponentType.OFFSHORE_JACKET_GROUT_SENSOR_S23 == 23
    assert TeklaComponentType.SUBSEA_CHOKE_VALVE_SKID_1029 == 1029
    assert TeklaComponentType.OFFSHORE_MONOPILE_SCOUR_COLLAR_S21 == 21


# ==============================================================================
# 2. Core Engineering Engines Tests
# ==============================================================================

def test_subsea_inline_sled_tee_engine_mechanics_and_solids():
    """Verifies Subsea Inline Sled & Branch Tee engine mechanics and CAD solids generation."""
    params = SubseaInlineSledTeeParameters(
        main_pipe_od_mm=610.0,
        main_pipe_wall_thk_mm=31.8,
        branch_tee_od_mm=323.9,
        branch_wall_thk_mm=25.4,
        tee_type=TeeBarredType.WELDED_EXTRUDED_BARRED,
        sled_length_mm=6500.0,
        sled_width_mm=3200.0,
        mudmat_bearing_capacity_kpa=85.0,
        design_pressure_mpa=27.5,
    )
    engine = SubseaInlineSledTeeEngine(params)
    report = engine.calculate()

    assert isinstance(report, SubseaInlineSledTeeReport)
    assert report.main_pipe_hoop_stress_mpa > 0.0
    assert report.main_pipe_stress_utilization <= 1.0
    assert report.branch_tee_hoop_stress_mpa > 0.0
    assert report.branch_tee_stress_utilization <= 1.0
    assert report.sled_bearing_pressure_kpa > 0.0
    assert report.bearing_utilization <= 1.0
    assert report.thermal_sliding_resistance_kn > 0.0
    assert report.sliding_utilization <= 1.0
    assert report.overall_utilization <= 1.0
    assert report.status == "PASS"
    assert report.governing_mode != ""

    solids = engine.generate_3d_solids()
    assert len(solids) >= 12
    assert engine.generate_cad_elements() == solids

    solid_names = " ".join(s.get("name", "") for s in solids).lower()
    assert "pipe" in solid_names
    assert "tee" in solid_names
    assert "valve" in solid_names
    assert "flange" in solid_names
    assert "mudmat" in solid_names
    assert "skirt" in solid_names
    assert "rail" in solid_names
    assert "cage" in solid_names
    assert "trunnion" in solid_names
    assert "anode" in solid_names


def test_offshore_jacket_grout_sensor_engine_mechanics_and_solids():
    """Verifies Offshore Jacket Grout Monitoring Sensor engine mechanics and CAD solids."""
    params = OffshoreJacketGroutSensorParameters(
        pile_sleeve_od_mm=3200.0,
        bracket_standoff_mm=450.0,
        bracket_height_mm=1400.0,
        grout_infill_pipe_od_mm=114.3,
        backup_infill_pipe_od_mm=88.9,
        grouting_pressure_mpa=4.5,
        sensor_count=3,
        sensor_type=GroutSensorTechnology.ACOUSTIC_DENSITY_ARRAY,
    )
    engine = OffshoreJacketGroutSensorEngine(params)
    report = engine.calculate()

    assert isinstance(report, OffshoreJacketGroutSensorReport)
    assert report.bracket_bending_stress_mpa > 0.0
    assert report.bracket_flexure_utilization <= 1.0
    assert report.bracket_weld_stress_mpa > 0.0
    assert report.bracket_weld_utilization <= 1.0
    assert report.grout_pipe_hoop_stress_mpa > 0.0
    assert report.grout_pipe_utilization <= 1.0
    assert report.clamp_bolt_tensile_stress_mpa > 0.0
    assert report.clamp_bolt_utilization <= 1.0
    assert report.overall_utilization <= 1.0
    assert report.status == "PASS"
    assert report.governing_mode != ""

    solids = engine.generate_3d_solids()
    assert len(solids) >= 12
    assert engine.generate_cad_elements() == solids

    solid_names = " ".join(s.get("name", "") for s in solids).lower()
    assert "pile_sleeve" in solid_names
    assert "baseplate" in solid_names
    assert "cantilever" in solid_names
    assert "pipe" in solid_names
    assert "clamp" in solid_names
    assert "sensor" in solid_names
    assert "shroud" in solid_names
    assert "anode" in solid_names


def test_subsea_choke_valve_skid_engine_mechanics_and_solids():
    """Verifies Subsea Choke Valve Skid engine mechanics and CAD solids generation."""
    params = SubseaChokeValveSkidParameters(
        choke_bore_dia_mm=152.4,
        design_pressure_mpa=69.0,
        skid_length_mm=3200.0,
        skid_width_mm=2200.0,
        trim_type=ChokeTrimType.EXTERNAL_SLEEVE,
    )
    engine = SubseaChokeValveSkidEngine(params)
    report = engine.calculate()

    assert isinstance(report, SubseaChokeValveSkidReport)
    assert report.choke_body_hoop_stress_mpa > 0.0
    assert report.choke_body_stress_utilization <= 1.0
    assert report.flange_bolt_tensile_stress_mpa > 0.0
    assert report.flange_bolt_utilization <= 1.0
    assert report.sand_probe_nozzle_stress_mpa > 0.0
    assert report.sand_probe_utilization <= 1.0
    assert report.skid_frame_bending_stress_mpa > 0.0
    assert report.skid_frame_utilization <= 1.0
    assert report.overall_utilization <= 1.0
    assert report.status == "PASS"
    assert report.governing_mode != ""

    solids = engine.generate_3d_solids()
    assert len(solids) >= 12
    assert engine.generate_cad_elements() == solids

    solid_names = " ".join(s.get("name", "") for s in solids).lower()
    assert "choke" in solid_names
    assert "flange" in solid_names
    assert "actuator" in solid_names
    assert "probe" in solid_names
    assert "skid" in solid_names
    assert "stanchion" in solid_names
    assert "grab_rail" in solid_names
    assert "anode" in solid_names



def test_offshore_monopile_scour_collar_engine_mechanics_and_solids():
    """Verifies Offshore Monopile Scour Protection Collar engine mechanics and solids."""
    params = OffshoreMonopileScourCollarParameters(
        monopile_dia_mm=8000.0,
        collar_outer_dia_mm=12000.0,
        collar_plate_thk_mm=40.0,
        radial_gusset_count=16,
        current_scour_velocity_ms=2.8,
        wave_orbital_velocity_ms=1.9,
        seabed_hydrodynamic_lift_kn=450.0,
    )
    engine = OffshoreMonopileScourCollarEngine(params)
    report = engine.calculate()

    assert isinstance(report, OffshoreMonopileScourCollarReport)
    assert report.scour_dynamic_pressure_kpa > 0.0
    assert report.collar_plate_bending_stress_mpa > 0.0
    assert report.collar_plate_utilization <= 1.0
    assert report.gusset_von_mises_stress_mpa > 0.0
    assert report.gusset_utilization <= 1.0
    assert report.doubler_weld_shear_stress_mpa > 0.0
    assert report.doubler_weld_utilization <= 1.0
    assert "PASS" in report.frond_mat_tether_check
    assert report.overall_utilization <= 1.0
    assert report.status == "PASS"
    assert report.governing_mode != ""

    solids = engine.generate_3d_solids()
    assert len(solids) >= 12
    assert engine.generate_cad_elements() == solids

    solid_names = " ".join(s.get("name", "") for s in solids).lower()
    assert "monopile" in solid_names
    assert "doubler" in solid_names
    assert "collar" in solid_names
    assert "gusset" in solid_names
    assert "frond" in solid_names
    assert "deflector" in solid_names
    assert "trunnion" in solid_names
    assert "anode" in solid_names


# ==============================================================================
# 3. Interactive Dialogs & Real-Time QPainter Canvases
# ==============================================================================

def test_subsea_inline_sled_tee_dialog_and_preview(qapp):
    """Verifies Subsea Inline Sled & Branch Tee Dialog and Live 2D Canvas rendering."""
    dlg = SubseaInlineSledTeeDialog()
    assert isinstance(dlg.preview, SubseaInlineSledTeePreviewWidget)

    # Modify parameters
    dlg.spin_pipe_od.setValue(650.0)
    dlg.spin_sled_l.setValue(7000.0)
    dlg._on_param_changed()

    assert dlg.params.main_pipe_od_mm == 650.0
    assert dlg.params.sled_length_mm == 7000.0
    assert "PASS" in dlg.lbl_status.text() or "UTIL" in dlg.lbl_status.text()

    # Trigger paintEvent on canvas
    event = QPaintEvent(QRegion(0, 0, 440, 420))
    dlg.preview.paintEvent(event)

    # Test apply emission
    received = []
    dlg.sled_applied.connect(lambda d: received.append(d))
    dlg._on_apply_clicked()
    assert len(received) == 1
    assert received[0]["params"].main_pipe_od_mm == 650.0

    dlg.close()


def test_offshore_jacket_grout_sensor_dialog_and_preview(qapp):
    """Verifies Offshore Jacket Grout Sensor Dialog and Live 2D Canvas rendering."""
    dlg = OffshoreJacketGroutSensorDialog()
    assert isinstance(dlg.preview, OffshoreJacketGroutSensorPreviewWidget)

    # Modify parameters
    dlg.spin_sleeve_od.setValue(3500.0)
    dlg.spin_standoff.setValue(500.0)
    dlg._on_param_changed()

    assert dlg.params.pile_sleeve_od_mm == 3500.0
    assert dlg.params.bracket_standoff_mm == 500.0
    assert "PASS" in dlg.lbl_status.text() or "UTIL" in dlg.lbl_status.text()

    # Trigger paintEvent on canvas
    event = QPaintEvent(QRegion(0, 0, 440, 420))
    dlg.preview.paintEvent(event)

    # Test apply emission
    received = []
    dlg.sensor_applied.connect(lambda d: received.append(d))
    dlg._on_apply_clicked()
    assert len(received) == 1
    assert received[0]["params"].pile_sleeve_od_mm == 3500.0

    dlg.close()


def test_subsea_choke_valve_skid_dialog_and_preview(qapp):
    """Verifies Subsea Choke Valve Skid Dialog and Live 2D Canvas rendering."""
    dlg = SubseaChokeValveSkidDialog()
    assert isinstance(dlg.preview, SubseaChokeValveSkidPreviewWidget)

    # Modify parameters
    dlg.spin_bore.setValue(180.0)
    dlg.spin_skid_l.setValue(3500.0)
    dlg._on_param_changed()

    assert dlg.params.choke_bore_dia_mm == 180.0
    assert dlg.params.skid_length_mm == 3500.0
    assert "PASS" in dlg.lbl_status.text() or "UTIL" in dlg.lbl_status.text()

    # Trigger paintEvent on canvas
    event = QPaintEvent(QRegion(0, 0, 440, 420))
    dlg.preview.paintEvent(event)

    # Test apply emission
    received = []
    dlg.choke_applied.connect(lambda d: received.append(d))
    dlg._on_apply_clicked()
    assert len(received) == 1
    assert received[0]["params"].choke_bore_dia_mm == 180.0

    dlg.close()


def test_offshore_monopile_scour_collar_dialog_and_preview(qapp):
    """Verifies Offshore Monopile Scour Collar Dialog and Live 2D Canvas rendering."""
    dlg = OffshoreMonopileScourCollarDialog()
    assert isinstance(dlg.preview, OffshoreMonopileScourCollarPreviewWidget)

    # Modify parameters
    dlg.spin_monopile_dia.setValue(8500.0)
    dlg.spin_collar_dia.setValue(13000.0)
    dlg._on_values_changed()

    assert dlg.params.monopile_dia_mm == 8500.0
    assert dlg.params.collar_outer_dia_mm == 13000.0

    # Trigger paintEvent on canvas
    event = QPaintEvent(QRegion(0, 0, 440, 420))
    dlg.preview.paintEvent(event)

    # Test apply emission
    received = []
    dlg.scour_collar_applied.connect(lambda d: received.append(d))
    dlg._on_apply_clicked()
    assert len(received) == 1
    assert received[0].status == "PASS"

    dlg.close()


# ==============================================================================
# 4. Viewport3D, MainWindow & Catalog Dock Integration Tests
# ==============================================================================

def test_viewport_and_main_window_phase64_integration(qapp):
    """Verifies Viewport3D openers, shortcuts, context menus, and MainWindow catalog dispatchers."""
    os.environ["PYTEST_CURRENT_TEST"] = "1"
    viewport = Viewport3D()

    # 1. Opener calls
    dlg1 = viewport.open_subsea_inline_sled_tee_dialog({"main_pipe_od_mm": 610.0})
    assert isinstance(dlg1, SubseaInlineSledTeeDialog)
    assert dlg1.params.main_pipe_od_mm == 610.0
    dlg1.close()

    dlg2 = viewport.open_offshore_jacket_grout_sensor_dialog({"pile_sleeve_od_mm": 3200.0})
    assert isinstance(dlg2, OffshoreJacketGroutSensorDialog)
    assert dlg2.params.pile_sleeve_od_mm == 3200.0
    dlg2.close()

    dlg3 = viewport.open_subsea_choke_valve_skid_dialog({"choke_bore_dia_mm": 152.4})
    assert isinstance(dlg3, SubseaChokeValveSkidDialog)
    assert dlg3.params.choke_bore_dia_mm == 152.4
    dlg3.close()

    dlg4 = viewport.open_offshore_monopile_scour_collar_dialog({"monopile_dia_mm": 8000.0})
    assert isinstance(dlg4, OffshoreMonopileScourCollarDialog)
    assert dlg4.params.monopile_dia_mm == 8000.0
    dlg4.close()

    # 2. Keyboard shortcut simulation (Ctrl+Shift + F1/F2/F3/F4)
    modifiers = Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier

    # Key_F1 -> Subsea Inline Sled & Branch Tee 1030
    key_event_f1 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_F1, modifiers)
    viewport.keyPressEvent(key_event_f1)
    assert hasattr(viewport, "_last_subsea_inline_sled_tee_dlg")
    assert isinstance(viewport._last_subsea_inline_sled_tee_dlg, SubseaInlineSledTeeDialog)

    # Key_F2 -> Offshore Jacket Grout Sensor S23
    key_event_f2 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_F2, modifiers)
    viewport.keyPressEvent(key_event_f2)
    assert hasattr(viewport, "_last_offshore_jacket_grout_sensor_dlg")
    assert isinstance(viewport._last_offshore_jacket_grout_sensor_dlg, OffshoreJacketGroutSensorDialog)

    # Key_F3 -> Subsea Choke Valve Skid 1029
    key_event_f3 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_F3, modifiers)
    viewport.keyPressEvent(key_event_f3)
    assert hasattr(viewport, "_last_subsea_choke_valve_skid_dlg")
    assert isinstance(viewport._last_subsea_choke_valve_skid_dlg, SubseaChokeValveSkidDialog)

    # Key_F4 -> Offshore Monopile Scour Collar S21
    key_event_f4 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_F4, modifiers)
    viewport.keyPressEvent(key_event_f4)
    assert hasattr(viewport, "_last_offshore_monopile_scour_collar_dlg")
    assert isinstance(viewport._last_offshore_monopile_scour_collar_dlg, OffshoreMonopileScourCollarDialog)

    # 3. Context Menu Verification
    menu = viewport.show_context_menu(QPointF(100, 100), exec_menu=False)
    actions = [a.text() for a in menu.actions()]
    assert any("1030" in a and "Inline Sled" in a for a in actions)
    assert any("S23" in a and "Grout Monitoring" in a for a in actions)
    assert any("1029" in a and "Choke Valve" in a for a in actions)
    assert any("S21" in a and "Scour Protection Collar" in a for a in actions)

    # 4. MainWindow Integration & Macro Dispatch
    win = MainWindow()

    # Macro 1030
    win._on_catalog_component_selected("1030")
    assert hasattr(win.viewport, "_last_subsea_inline_sled_tee_dlg")

    # Macro S23
    win._on_catalog_component_selected("S23")
    assert hasattr(win.viewport, "_last_offshore_jacket_grout_sensor_dlg")

    # Macro 1029
    win._on_catalog_component_selected("1029")
    assert hasattr(win.viewport, "_last_subsea_choke_valve_skid_dlg")

    # Macro S21
    win._on_catalog_component_selected("S21")
    assert hasattr(win.viewport, "_last_offshore_monopile_scour_collar_dlg")

    # Fallback keyword search
    win._on_catalog_component_selected({"name": "Subsea pipeline inline sled (ILS) & branch tee module (1030)", "category": "Steel-Specialized"})
    assert hasattr(win.viewport, "_last_subsea_inline_sled_tee_dlg")

    win._on_catalog_component_selected({"name": "Offshore jacket grout monitoring sensor bracket & infill tubing clamp (S23)", "category": "Steel-Specialized"})
    assert hasattr(win.viewport, "_last_offshore_jacket_grout_sensor_dlg")

    win._on_catalog_component_selected({"name": "Subsea production manifold multipath choke valve skid (1029)", "category": "Steel-Specialized"})
    assert hasattr(win.viewport, "_last_subsea_choke_valve_skid_dlg")

    win._on_catalog_component_selected({"name": "Offshore wind monopile seabed scour protection collar & frond mat flange (S21)", "category": "Steel-Specialized"})
    assert hasattr(win.viewport, "_last_offshore_monopile_scour_collar_dlg")

    # 5. Catalog Dock item presence
    catalog = ComponentsCatalogDock(win)
    items_text = []
    def _collect(item):
        items_text.append(item.text(0))
        for i in range(item.childCount()):
            _collect(item.child(i))
    for i in range(catalog.tree.topLevelItemCount()):
        _collect(catalog.tree.topLevelItem(i))

    assert any("1030" in t for t in items_text)
    assert any("S23" in t for t in items_text)
    assert any("1029" in t for t in items_text)
    assert any("S21" in t for t in items_text)

    viewport.close()
    win.close()
