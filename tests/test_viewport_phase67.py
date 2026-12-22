"""
tests/test_viewport_phase67.py

Comprehensive Test Suite for Phase 67:
- Subsea Pipeline Pre-Commissioning Acoustic Transponder Skid & Frame (Component 1024 / Ctrl+Alt+Shift+F1)
- Offshore WTG Monopile Internal Suspended Transformer Deck & Elastomeric Shear Mounts (Macro S15 / Ctrl+Alt+Shift+F2)
- Subsea Flowline ROV Direct-Drive Rotary Valve Actuator Interface Receptacle (Component 1023 / Ctrl+Alt+Shift+F3)
- Offshore Topsides Cantilever Workboat Mooring Boom & Lazy-Guy Tieback Stanchion (Macro S14 / Ctrl+Alt+Shift+F4)
- Engines, Dialogs, Live 2D Preview Canvases, Viewport Openers, Shortcuts & MainWindow Catalog Integration.
"""

import os
import pytest
from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QKeyEvent, QPaintEvent, QRegion
from PySide6.QtWidgets import QApplication

from core.connection_solver import TeklaComponentType
from core.subsea_acoustic_transponder_skid_engine import (
    SubseaAcousticTransponderSkidParameters, SubseaAcousticTransponderSkidEngine,
    SubseaAcousticTransponderSkidReport, TransponderFrameType
)
from core.offshore_turbine_transformer_deck_engine import (
    OffshoreTurbineTransformerDeckParameters, OffshoreTurbineTransformerDeckEngine,
    OffshoreTurbineTransformerDeckReport, TransformerDeckSupportType
)
from core.subsea_rov_rotary_actuator_bucket_engine import (
    SubseaRovRotaryActuatorBucketParameters, SubseaRovRotaryActuatorBucketEngine,
    SubseaRovRotaryActuatorBucketReport, RovInterfaceClass
)
from core.offshore_workboat_mooring_boom_engine import (
    OffshoreWorkboatMooringBoomParameters, OffshoreWorkboatMooringBoomEngine,
    OffshoreWorkboatMooringBoomReport, MooringBoomMountType
)

from gui.dialogs.subsea_acoustic_transponder_skid_dialog import (
    SubseaAcousticTransponderSkidDialog, SubseaAcousticTransponderSkidPreviewWidget
)
from gui.dialogs.offshore_turbine_transformer_deck_dialog import (
    OffshoreTurbineTransformerDeckDialog, OffshoreTurbineTransformerDeckPreviewWidget
)
from gui.dialogs.subsea_rov_rotary_actuator_bucket_dialog import (
    SubseaRovRotaryActuatorBucketDialog, SubseaRovRotaryActuatorBucketPreviewWidget
)
from gui.dialogs.offshore_workboat_mooring_boom_dialog import (
    OffshoreWorkboatMooringBoomDialog, OffshoreWorkboatMooringBoomPreviewWidget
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

def test_enum_registration_phase67():
    """Verifies TeklaComponentType registration for all Phase 67 components."""
    assert TeklaComponentType.SUBSEA_ACOUSTIC_TRANSPONDER_SKID_1024 == 1024
    assert TeklaComponentType.OFFSHORE_TURBINE_TRANSFORMER_DECK_S15 == 15
    assert TeklaComponentType.SUBSEA_ROV_ROTARY_ACTUATOR_BUCKET_1023 == 1023
    assert TeklaComponentType.OFFSHORE_WORKBOAT_MOORING_BOOM_S14 == 14


# ==============================================================================
# 2. Core Engineering Engines Tests
# ==============================================================================

def test_subsea_acoustic_transponder_skid_engine_mechanics_and_solids():
    """Verifies Subsea Acoustic Transponder Skid engine mechanics and CAD solids generation."""
    params = SubseaAcousticTransponderSkidParameters(
        skid_width_mm=2400.0,
        skid_length_mm=2400.0,
        skid_height_mm=2200.0,
        leg_outer_dia_mm=114.3,
        leg_thk_mm=8.6,
        transponder_canister_dia_mm=250.0,
        transponder_length_mm=1200.0,
        transponder_mass_dry_kg=65.0,
        mudmat_pad_size_mm=600.0,
        current_velocity_m_s=1.8,
        seabed_shear_strength_su_kpa=15.0,
        frame_type=TransponderFrameType.PYRAMID_TRIPOD_STAND,
    )
    engine = SubseaAcousticTransponderSkidEngine(params)
    report = engine.calculate()

    assert isinstance(report, SubseaAcousticTransponderSkidReport)
    assert report.total_dry_mass_kg > 0.0
    assert report.seabed_bearing_pressure_kpa > 0.0
    assert report.bearing_utilization <= 1.0
    assert report.clamp_grip_capacity_kn > 0.0
    assert report.clamp_grip_utilization <= 1.0
    assert report.leg_combined_stress_mpa > 0.0
    assert report.leg_stress_utilization <= 1.0
    assert report.sliding_resistance_kn > 0.0
    assert report.sliding_utilization <= 1.0
    assert report.overall_utilization <= 1.0
    assert report.max_utilization == report.overall_utilization
    assert report.status == "PASS"
    assert report.governing_mode != ""

    solids = engine.generate_3d_solids()
    assert len(solids) == 14
    assert engine.generate_cad_elements() == solids

    solid_names = " ".join(s.get("name", "") for s in solids).lower()
    assert "leg" in solid_names or "frame" in solid_names
    assert "mudmat" in solid_names
    assert "canister" in solid_names
    assert "clamp" in solid_names or "collar" in solid_names
    assert "grab" in solid_names
    assert "anode" in solid_names


def test_offshore_turbine_transformer_deck_engine_mechanics_and_solids():
    """Verifies Offshore WTG Monopile Transformer Deck engine mechanics and CAD solids generation."""
    params = OffshoreTurbineTransformerDeckParameters(
        monopile_inner_dia_mm=7200.0,
        deck_length_mm=4400.0,
        deck_width_mm=3600.0,
        transformer_operating_mass_tonnes=28.0,
        transformer_oil_volume_liters=4500.0,
        coaming_curb_height_mm=350.0,
        main_girder_profile="HE 400 B",
        girder_depth_mm=400.0,
        girder_flange_w_mm=300.0,
        girder_flange_thk_mm=24.0,
        girder_web_thk_mm=13.5,
        isolator_count=4,
        isolator_stiffness_kn_per_mm=14.0,
        support_type=TransformerDeckSupportType.SUSPENDED_RING_HANGERS,
    )
    engine = OffshoreTurbineTransformerDeckEngine(params)
    report = engine.calculate()

    assert isinstance(report, OffshoreTurbineTransformerDeckReport)
    assert report.total_deck_dead_weight_kn > 0.0
    assert report.dynamic_vertical_load_kn > 0.0
    assert report.girder_bending_stress_mpa > 0.0
    assert report.girder_bending_utilization <= 1.0
    assert report.girder_deflection_mm > 0.0
    assert report.deflection_utilization <= 1.0
    assert report.vibration_isolation_efficiency > 90.0
    assert report.vibration_utilization <= 1.0
    assert report.oil_bund_capacity_liters >= 4500.0
    assert report.oil_bund_utilization <= 1.0
    assert report.overall_utilization <= 1.0
    assert report.max_utilization == report.overall_utilization
    assert report.status == "PASS"
    assert report.governing_mode != ""

    solids = engine.generate_3d_solids()
    assert len(solids) == 14
    assert engine.generate_cad_elements() == solids

    solid_names = " ".join(s.get("name", "") for s in solids).lower()
    assert "girder" in solid_names
    assert "bund" in solid_names or "plate" in solid_names
    assert "curb" in solid_names or "coaming" in solid_names
    assert "isolator" in solid_names or "mount" in solid_names
    assert "transformer" in solid_names
    assert "hanger" in solid_names
    assert "handrail" in solid_names


def test_subsea_rov_rotary_actuator_bucket_engine_mechanics_and_solids():
    """Verifies Subsea ROV Direct-Drive Rotary Valve Actuator Bucket engine mechanics and CAD solids generation."""
    params = SubseaRovRotaryActuatorBucketParameters(
        interface_class=RovInterfaceClass.API_17H_CLASS_4,
        funnel_outer_dia_mm=380.0,
        funnel_length_mm=420.0,
        funnel_thk_mm=12.0,
        drive_stem_dia_mm=38.1,
        drive_stem_length_mm=280.0,
        max_breakout_torque_nm=2711.0,
        torque_reaction_key_width_mm=38.0,
        torque_reaction_key_depth_mm=30.0,
        torque_reaction_pcd_mm=280.0,
        mounting_flange_dia_mm=420.0,
        mounting_flange_thk_mm=32.0,
        mounting_bolt_count=8,
        mounting_bolt_pcd_mm=360.0,
        mounting_bolt_dia_mm=20.0,
    )
    engine = SubseaRovRotaryActuatorBucketEngine(params)
    report = engine.calculate()

    assert isinstance(report, SubseaRovRotaryActuatorBucketReport)
    assert report.total_receptacle_mass_kg > 0.0
    assert report.drive_stem_torsion_shear_mpa > 0.0
    assert report.stem_torsion_utilization <= 1.0
    assert report.reaction_key_shear_stress_mpa > 0.0
    assert report.key_shear_utilization <= 1.0
    assert report.reaction_key_bearing_stress_mpa > 0.0
    assert report.key_bearing_utilization <= 1.0
    assert report.flange_bolt_shear_stress_mpa > 0.0
    assert report.bolt_shear_utilization <= 1.0
    assert report.funnel_hoop_stress_mpa > 0.0
    assert report.funnel_hoop_utilization <= 1.0
    assert report.overall_utilization <= 1.0
    assert report.max_utilization == report.overall_utilization
    assert report.status == "PASS"
    assert report.governing_mode != ""

    solids = engine.generate_3d_solids()
    assert len(solids) == 14
    assert engine.generate_cad_elements() == solids

    solid_names = " ".join(s.get("name", "") for s in solids).lower()
    assert "funnel" in solid_names
    assert "barrel" in solid_names
    assert "key" in solid_names
    assert "stem" in solid_names
    assert "pointer" in solid_names
    assert "dial" in solid_names
    assert "flange" in solid_names
    assert "handle" in solid_names


def test_offshore_workboat_mooring_boom_engine_mechanics_and_solids():
    """Verifies Offshore Topsides Workboat Mooring Boom engine mechanics and CAD solids generation."""
    params = OffshoreWorkboatMooringBoomParameters(
        mount_type=MooringBoomMountType.CELLAR_DECK_UNDERHUNG,
        boom_length_mm=8000.0,
        boom_pipe_od_mm=323.9,
        boom_pipe_thk_mm=16.0,
        design_bollard_pull_kn=250.0,
        stay_cable_dia_mm=38.0,
        stay_anchor_spread_mm=4500.0,
        root_pin_dia_mm=90.0,
        root_clevis_thk_mm=40.0,
        fairlead_sheave_dia_mm=350.0,
        boom_elevation_angle_deg=5.0,
    )
    engine = OffshoreWorkboatMooringBoomEngine(params)
    report = engine.calculate()

    assert isinstance(report, OffshoreWorkboatMooringBoomReport)
    assert report.total_boom_assembly_mass_kg > 0.0
    assert report.boom_axial_thrust_kn > 0.0
    assert report.boom_bending_stress_mpa > 0.0
    assert report.boom_stress_utilization <= 1.0
    assert report.stay_cable_tension_kn > 0.0
    assert report.stay_cable_utilization <= 1.0
    assert report.root_pin_shear_stress_mpa > 0.0
    assert report.pin_shear_utilization <= 1.0
    assert report.clevis_bearing_stress_mpa > 0.0
    assert report.clevis_bearing_utilization <= 1.0
    assert report.boom_tip_deflection_mm > 0.0
    assert report.deflection_utilization <= 1.0
    assert report.overall_utilization <= 1.0
    assert report.max_utilization == report.overall_utilization
    assert report.status == "PASS"
    assert report.governing_mode != ""

    solids = engine.generate_3d_solids()
    assert len(solids) == 14
    assert engine.generate_cad_elements() == solids

    solid_names = " ".join(s.get("name", "") for s in solids).lower()
    assert "boom" in solid_names
    assert "clevis" in solid_names
    assert "pin" in solid_names
    assert "stay" in solid_names or "rope" in solid_names
    assert "turnbuckle" in solid_names
    assert "sheave" in solid_names
    assert "cleat" in solid_names or "horn" in solid_names
    assert "walkway" in solid_names


# ==============================================================================
# 3. Interactive Dialogs & Live 2D CAD Canvas Tests
# ==============================================================================

def test_subsea_acoustic_transponder_skid_dialog_and_preview(qapp):
    """Verifies Subsea Acoustic Transponder Skid Dialog and Live 2D Canvas rendering."""
    dlg = SubseaAcousticTransponderSkidDialog()
    assert isinstance(dlg.preview, SubseaAcousticTransponderSkidPreviewWidget)

    # Modify parameters
    dlg.spin_skid_len.setValue(2600.0)
    dlg.spin_skid_w.setValue(2600.0)
    dlg._on_values_changed()

    assert dlg.params.skid_length_mm == 2600.0
    assert dlg.params.skid_width_mm == 2600.0
    assert dlg.report.status == "PASS"
    assert dlg.report.overall_utilization <= 1.0

    # Trigger paintEvent on canvas
    event = QPaintEvent(QRegion(0, 0, 440, 420))
    dlg.preview.paintEvent(event)

    # Test apply emission
    received = []
    dlg.transponder_skid_applied.connect(lambda d: received.append(d))
    dlg._on_apply_clicked()
    assert len(received) == 1
    assert isinstance(received[0], SubseaAcousticTransponderSkidParameters)

    dlg.close()


def test_offshore_turbine_transformer_deck_dialog_and_preview(qapp):
    """Verifies Offshore WTG Monopile Transformer Deck Dialog and Live 2D Canvas rendering."""
    dlg = OffshoreTurbineTransformerDeckDialog()
    assert isinstance(dlg.preview, OffshoreTurbineTransformerDeckPreviewWidget)

    # Modify parameters
    dlg.spin_mono_dia.setValue(7500.0)
    dlg.spin_deck_len.setValue(4600.0)
    dlg._on_values_changed()

    assert dlg.params.monopile_inner_dia_mm == 7500.0
    assert dlg.params.deck_length_mm == 4600.0
    assert dlg.report.status == "PASS"
    assert dlg.report.overall_utilization <= 1.0

    # Trigger paintEvent on canvas
    event = QPaintEvent(QRegion(0, 0, 440, 420))
    dlg.preview.paintEvent(event)

    # Test apply emission
    received = []
    dlg.transformer_deck_applied.connect(lambda d: received.append(d))
    dlg._on_apply_clicked()
    assert len(received) == 1
    assert isinstance(received[0], OffshoreTurbineTransformerDeckParameters)

    dlg.close()


def test_subsea_rov_rotary_actuator_bucket_dialog_and_preview(qapp):
    """Verifies Subsea ROV Rotary Actuator Bucket Dialog and Live 2D Canvas rendering."""
    dlg = SubseaRovRotaryActuatorBucketDialog()
    assert isinstance(dlg.preview, SubseaRovRotaryActuatorBucketPreviewWidget)

    # Modify parameters
    dlg.spin_funnel_od.setValue(400.0)
    dlg.spin_stem_dia.setValue(38.1)
    dlg._on_values_changed()

    assert dlg.params.funnel_outer_dia_mm == 400.0
    assert dlg.params.drive_stem_dia_mm == 38.1
    assert dlg.report.status == "PASS"
    assert dlg.report.overall_utilization <= 1.0

    # Trigger paintEvent on canvas
    event = QPaintEvent(QRegion(0, 0, 440, 420))
    dlg.preview.paintEvent(event)

    # Test apply emission
    received = []
    dlg.rov_actuator_bucket_applied.connect(lambda d: received.append(d))
    dlg._on_apply_clicked()
    assert len(received) == 1
    assert isinstance(received[0], SubseaRovRotaryActuatorBucketParameters)

    dlg.close()


def test_offshore_workboat_mooring_boom_dialog_and_preview(qapp):
    """Verifies Offshore Topsides Workboat Mooring Boom Dialog and Live 2D Canvas rendering."""
    dlg = OffshoreWorkboatMooringBoomDialog()
    assert isinstance(dlg.preview, OffshoreWorkboatMooringBoomPreviewWidget)

    # Modify parameters
    dlg.spin_boom_len.setValue(8500.0)
    dlg.spin_stay_dia.setValue(38.0)
    dlg._on_values_changed()

    assert dlg.params.boom_length_mm == 8500.0
    assert dlg.params.stay_cable_dia_mm == 38.0
    assert dlg.report.status == "PASS"
    assert dlg.report.overall_utilization <= 1.0

    # Trigger paintEvent on canvas
    event = QPaintEvent(QRegion(0, 0, 440, 420))
    dlg.preview.paintEvent(event)

    # Test apply emission
    received = []
    dlg.mooring_boom_applied.connect(lambda d: received.append(d))
    dlg._on_apply_clicked()
    assert len(received) == 1
    assert isinstance(received[0], OffshoreWorkboatMooringBoomParameters)

    dlg.close()


# ==============================================================================
# 4. Viewport3D, MainWindow & Catalog Dock Integration Tests
# ==============================================================================

def test_viewport_and_main_window_phase67_integration(qapp):
    """Verifies Viewport3D openers, shortcuts, context menus, and MainWindow catalog dispatchers."""
    os.environ["PYTEST_CURRENT_TEST"] = "1"
    viewport = Viewport3D()

    # 1. Opener calls
    dlg1 = viewport.open_subsea_acoustic_transponder_skid_dialog({"skid_length_mm": 2400.0})
    assert isinstance(dlg1, SubseaAcousticTransponderSkidDialog)
    assert dlg1.params.skid_length_mm == 2400.0
    dlg1.close()

    dlg2 = viewport.open_offshore_turbine_transformer_deck_dialog({"monopile_inner_dia_mm": 7200.0})
    assert isinstance(dlg2, OffshoreTurbineTransformerDeckDialog)
    assert dlg2.params.monopile_inner_dia_mm == 7200.0
    dlg2.close()

    dlg3 = viewport.open_subsea_rov_rotary_actuator_bucket_dialog({"funnel_outer_dia_mm": 380.0})
    assert isinstance(dlg3, SubseaRovRotaryActuatorBucketDialog)
    assert dlg3.params.funnel_outer_dia_mm == 380.0
    dlg3.close()

    dlg4 = viewport.open_offshore_workboat_mooring_boom_dialog({"boom_length_mm": 8000.0})
    assert isinstance(dlg4, OffshoreWorkboatMooringBoomDialog)
    assert dlg4.params.boom_length_mm == 8000.0
    dlg4.close()

    # 2. Keyboard shortcut simulation (Ctrl+Alt+Shift + F1/F2/F3/F4)
    modifiers = Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.ShiftModifier

    # Key_F1 -> Subsea Acoustic Transponder Skid 1024
    key_event_f1 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_F1, modifiers)
    viewport.keyPressEvent(key_event_f1)
    assert hasattr(viewport, "_last_subsea_acoustic_transponder_skid_dlg")
    assert isinstance(viewport._last_subsea_acoustic_transponder_skid_dlg, SubseaAcousticTransponderSkidDialog)

    # Key_F2 -> Offshore WTG Monopile Transformer Deck S15
    key_event_f2 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_F2, modifiers)
    viewport.keyPressEvent(key_event_f2)
    assert hasattr(viewport, "_last_offshore_turbine_transformer_deck_dlg")
    assert isinstance(viewport._last_offshore_turbine_transformer_deck_dlg, OffshoreTurbineTransformerDeckDialog)

    # Key_F3 -> Subsea ROV Rotary Actuator Bucket 1023
    key_event_f3 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_F3, modifiers)
    viewport.keyPressEvent(key_event_f3)
    assert hasattr(viewport, "_last_subsea_rov_rotary_actuator_bucket_dlg")
    assert isinstance(viewport._last_subsea_rov_rotary_actuator_bucket_dlg, SubseaRovRotaryActuatorBucketDialog)

    # Key_F4 -> Offshore Workboat Mooring Boom S14
    key_event_f4 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_F4, modifiers)
    viewport.keyPressEvent(key_event_f4)
    assert hasattr(viewport, "_last_offshore_workboat_mooring_boom_dlg")
    assert isinstance(viewport._last_offshore_workboat_mooring_boom_dlg, OffshoreWorkboatMooringBoomDialog)

    # 3. Context Menu Actions Check
    ctx_menu = viewport.show_context_menu(QPointF(100, 100), exec_menu=False)
    actions = [a.text() for a in ctx_menu.actions()]
    assert any("1024" in a and "Acoustic Transponder" in a for a in actions)
    assert any("S15" in a and "Transformer Deck" in a for a in actions)
    assert any("1023" in a and "ROV" in a and "Actuator" in a for a in actions)
    assert any("S14" in a and "Mooring Boom" in a for a in actions)

    # 4. MainWindow Component Runner Dispatch Checks
    win = MainWindow()

    win._on_catalog_component_selected("1024")
    assert hasattr(win.viewport, "_last_subsea_acoustic_transponder_skid_dlg")

    win._on_catalog_component_selected("S15")
    assert hasattr(win.viewport, "_last_offshore_turbine_transformer_deck_dlg")

    win._on_catalog_component_selected("1023")
    assert hasattr(win.viewport, "_last_subsea_rov_rotary_actuator_bucket_dlg")

    win._on_catalog_component_selected("S14")
    assert hasattr(win.viewport, "_last_offshore_workboat_mooring_boom_dlg")

    # Keyword fallback dispatches
    win._on_catalog_component_selected({"name": "Subsea pipeline pre-commissioning acoustic transponder skid & frame (1024)", "category": "Steel-Specialized"})
    assert hasattr(win.viewport, "_last_subsea_acoustic_transponder_skid_dlg")

    win._on_catalog_component_selected({"name": "Offshore WTG monopile internal suspended transformer deck & shear mounts (S15)", "category": "Steel-Specialized"})
    assert hasattr(win.viewport, "_last_offshore_turbine_transformer_deck_dlg")

    win._on_catalog_component_selected({"name": "Subsea flowline ROV direct-drive rotary valve actuator receptacle (1023)", "category": "Steel-Specialized"})
    assert hasattr(win.viewport, "_last_subsea_rov_rotary_actuator_bucket_dlg")

    win._on_catalog_component_selected({"name": "Offshore topsides cantilever workboat mooring boom & lazy-guy stanchion (S14)", "category": "Steel-Specialized"})
    assert hasattr(win.viewport, "_last_offshore_workboat_mooring_boom_dlg")

    # 5. ComponentsCatalogDock Parity Verification
    catalog = ComponentsCatalogDock(win)
    items_text = []
    def _collect(item):
        items_text.append(item.text(0))
        for i in range(item.childCount()):
            _collect(item.child(i))
    for i in range(catalog.tree.topLevelItemCount()):
        _collect(catalog.tree.topLevelItem(i))

    assert any("1024" in t for t in items_text)
    assert any("S15" in t for t in items_text)
    assert any("1023" in t for t in items_text)
    assert any("S14" in t for t in items_text)

    viewport.close()
    win.close()
