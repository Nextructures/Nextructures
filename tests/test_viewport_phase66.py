"""
tests/test_viewport_phase66.py

Comprehensive Test Suite for Phase 66:
- Subsea Pipeline Laydown Head & Rigging Bridle (Component 1026 / Ctrl+Shift+F9)
- Offshore WTG Tower Base Segmented L-Flange & Pre-Stressed Stud Connection (Macro S17 / Ctrl+Shift+F10)
- Subsea Wellhead Protective Debris Cap & API 17H ROV Receptacle (Component 1025 / Ctrl+Shift+F11)
- Offshore Topsides Cantilever Escape Chute & Lifeboat Muster Platform (Macro S16 / Ctrl+Shift+F12)
- Engines, Dialogs, Live 2D Preview Canvases, Viewport Openers, Shortcuts & MainWindow Catalog Integration.
"""

import os
import pytest
from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QKeyEvent, QPaintEvent, QRegion
from PySide6.QtWidgets import QApplication

from core.connection_solver import TeklaComponentType
from core.subsea_pipeline_laydown_head_engine import (
    SubseaPipelineLaydownHeadParameters, SubseaPipelineLaydownHeadEngine,
    SubseaPipelineLaydownHeadReport, LaydownHeadType
)
from core.offshore_turbine_tower_flange_engine import (
    OffshoreTurbineTowerFlangeParameters, OffshoreTurbineTowerFlangeEngine,
    OffshoreTurbineTowerFlangeReport, TowerFlangeGeometryType
)
from core.subsea_wellhead_debris_cap_engine import (
    SubseaWellheadDebrisCapParameters, SubseaWellheadDebrisCapEngine,
    SubseaWellheadDebrisCapReport, DebrisCapLockingMechanism
)
from core.offshore_escape_chute_platform_engine import (
    OffshoreEscapeChutePlatformParameters, OffshoreEscapeChutePlatformEngine,
    OffshoreEscapeChutePlatformReport, EscapeChuteDeployType
)

from gui.dialogs.subsea_pipeline_laydown_head_dialog import (
    SubseaPipelineLaydownHeadDialog, SubseaPipelineLaydownHeadPreviewWidget
)
from gui.dialogs.offshore_turbine_tower_flange_dialog import (
    OffshoreTurbineTowerFlangeDialog, OffshoreTurbineTowerFlangePreviewWidget
)
from gui.dialogs.subsea_wellhead_debris_cap_dialog import (
    SubseaWellheadDebrisCapDialog, SubseaWellheadDebrisCapPreviewWidget
)
from gui.dialogs.offshore_escape_chute_platform_dialog import (
    OffshoreEscapeChutePlatformDialog, OffshoreEscapeChutePlatformPreviewWidget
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

def test_enum_registration_phase66():
    """Verifies TeklaComponentType registration for all Phase 66 components."""
    assert TeklaComponentType.SUBSEA_PIPELINE_LAYDOWN_HEAD_1026 == 1026
    assert TeklaComponentType.OFFSHORE_TURBINE_TOWER_FLANGE_S17 == 17
    assert TeklaComponentType.SUBSEA_WELLHEAD_DEBRIS_CAP_1025 == 1025
    assert TeklaComponentType.OFFSHORE_ESCAPE_CHUTE_PLATFORM_S16 == 16


# ==============================================================================
# 2. Core Engineering Engines Tests
# ==============================================================================

def test_subsea_pipeline_laydown_head_engine_mechanics_and_solids():
    """Verifies Subsea Pipeline Laydown Head engine mechanics and CAD solids generation."""
    params = SubseaPipelineLaydownHeadParameters(
        carrier_pipe_od_mm=457.2,
        carrier_pipe_thk_mm=22.2,
        head_length_mm=3800.0,
        laydown_wire_tension_kn=1650.0,
        trunnion_pin_dia_mm=160.0,
        trunnion_boss_od_mm=360.0,
        cheek_thk_mm=75.0,
        bridle_wire_dia_mm=64.0,
        bridle_apex_angle_deg=60.0,
        design_pressure_mpa=24.0,
        head_type=LaydownHeadType.FORGED_BULLNOSE_BRIDLE,
    )
    engine = SubseaPipelineLaydownHeadEngine(params)
    report = engine.calculate()

    assert isinstance(report, SubseaPipelineLaydownHeadReport)
    assert report.pin_shear_stress_mpa > 0.0
    assert report.pin_shear_utilization <= 1.0
    assert report.trunnion_bearing_stress_mpa > 0.0
    assert report.trunnion_bearing_utilization <= 1.0
    assert report.cheek_net_tension_stress_mpa > 0.0
    assert report.cheek_tension_utilization <= 1.0
    assert report.hydrotest_hoop_stress_mpa > 0.0
    assert report.hydrotest_hoop_utilization <= 1.0
    assert report.bridle_sling_tension_kn > 0.0
    assert report.bridle_sling_utilization <= 1.0
    assert report.overall_utilization <= 1.0
    assert report.status == "PASS"
    assert report.governing_mode != ""

    solids = engine.generate_3d_solids()
    assert len(solids) >= 12
    assert engine.generate_cad_elements() == solids

    solid_names = " ".join(s.get("name", "") for s in solids).lower()
    assert "carrier" in solid_names and "pipe" in solid_names
    assert "reducer" in solid_names or "neck" in solid_names
    assert "barrel" in solid_names
    assert "bullnose" in solid_names
    assert "trunnion" in solid_names
    assert "sling" in solid_names
    assert "master link" in solid_names
    assert "skid" in solid_names
    assert "anode" in solid_names


def test_offshore_turbine_tower_flange_engine_mechanics_and_solids():
    """Verifies Offshore WTG Tower Base L-Flange engine mechanics and CAD solids generation."""
    params = OffshoreTurbineTowerFlangeParameters(
        tower_shell_od_mm=6500.0,
        tower_shell_thk_mm=45.0,
        flange_inner_dia_mm=6100.0,
        flange_thk_mm=140.0,
        taper_height_mm=350.0,
        bolt_count=128,
        bolt_pcd_mm=6300.0,
        stud_dia_mm=48.0,
        overturning_moment_knm=145000.0,
        axial_compression_kn=18000.0,
        flange_type=TowerFlangeGeometryType.INTERNAL_L_FLANGE,
    )
    engine = OffshoreTurbineTowerFlangeEngine(params)
    report = engine.calculate()

    assert isinstance(report, OffshoreTurbineTowerFlangeReport)
    assert report.stud_max_tension_kn > 0.0
    assert report.stud_tension_utilization <= 1.0
    assert report.flange_bending_stress_mpa > 0.0
    assert report.flange_bending_utilization <= 1.0
    assert report.gapping_ratio >= 0.0
    assert report.gapping_utilization <= 1.0
    assert report.shell_axial_stress_mpa > 0.0
    assert report.shell_stress_utilization <= 1.0
    assert report.weld_transition_stress_mpa > 0.0
    assert report.weld_transition_utilization <= 1.0
    assert report.overall_utilization <= 1.0
    assert report.status == "PASS"
    assert report.governing_mode != ""

    solids = engine.generate_3d_solids()
    assert len(solids) >= 12
    assert engine.generate_cad_elements() == solids

    solid_names = " ".join(s.get("name", "") for s in solids).lower()
    assert "tower" in solid_names and "shell" in solid_names
    assert "taper" in solid_names or "neck" in solid_names
    assert "flange" in solid_names
    assert "stud" in solid_names
    assert "grout" in solid_names or "weld" in solid_names


def test_subsea_wellhead_debris_cap_engine_mechanics_and_solids():
    """Verifies Subsea Wellhead Protective Debris Cap engine mechanics and CAD solids generation."""
    params = SubseaWellheadDebrisCapParameters(
        wellhead_housing_dia_mm=762.0,
        dome_shell_od_mm=850.0,
        dome_height_mm=650.0,
        dome_thk_mm=16.0,
        rov_mandrel_dia_mm=220.0,
        rov_mandrel_height_mm=400.0,
        rov_grab_bar_dia_mm=48.3,
        rov_cage_od_mm=1100.0,
        locking_dog_count=8,
        silt_drop_load_kn=25.0,
        rov_pull_load_kn=5.0,
        relief_valve_pressure_psi=15.0,
        locking_type=DebrisCapLockingMechanism.COLLET_LATCH_DOGS,
    )
    engine = SubseaWellheadDebrisCapEngine(params)
    report = engine.calculate()

    assert isinstance(report, SubseaWellheadDebrisCapReport)
    assert report.dome_crush_stress_mpa > 0.0
    assert report.dome_crush_utilization <= 1.0
    assert report.mandrel_pull_stress_mpa > 0.0
    assert report.mandrel_pull_utilization <= 1.0
    assert report.grab_bar_bending_stress_mpa > 0.0
    assert report.grab_bar_bending_utilization <= 1.0
    assert report.dog_shear_stress_mpa > 0.0
    assert report.dog_shear_utilization <= 1.0
    assert report.seal_contact_pressure_mpa > 0.0
    assert report.seal_contact_utilization <= 1.0
    assert report.overall_utilization <= 1.0
    assert report.status == "PASS"
    assert report.governing_mode != ""

    solids = engine.generate_3d_solids()
    assert len(solids) >= 12
    assert engine.generate_cad_elements() == solids

    solid_names = " ".join(s.get("name", "") for s in solids).lower()
    assert "wellhead" in solid_names and "housing" in solid_names
    assert "dome" in solid_names
    assert "running tool" in solid_names or "mandrel" in solid_names
    assert "grab" in solid_names
    assert "locking dog" in solid_names or "dog" in solid_names
    assert "wiper seal" in solid_names or "seal" in solid_names
    assert "relief valve" in solid_names or "valve" in solid_names
    assert "anode" in solid_names


def test_offshore_escape_chute_platform_engine_mechanics_and_solids():
    """Verifies Offshore Topsides Escape Chute Platform engine mechanics and solids generation."""
    params = OffshoreEscapeChutePlatformParameters(
        cantilever_length_mm=4500.0,
        platform_width_mm=3200.0,
        beam_depth_mm=300.0,
        beam_flange_w_mm=300.0,
        beam_flange_thk_mm=19.0,
        beam_web_thk_mm=11.0,
        raker_dia_mm=219.1,
        raker_thk_mm=16.0,
        chute_opening_dia_mm=1400.0,
        muster_live_load_kpa=5.0,
        chute_dynamic_load_kn=65.0,
        handrail_height_mm=1100.0,
        chute_type=EscapeChuteDeployType.VERTICAL_DROP_BARREL,
    )
    engine = OffshoreEscapeChutePlatformEngine(params)
    report = engine.calculate()

    assert isinstance(report, OffshoreEscapeChutePlatformReport)
    assert report.cantilever_bending_stress_mpa > 0.0
    assert report.cantilever_bending_utilization <= 1.0
    assert report.cantilever_shear_stress_mpa > 0.0
    assert report.cantilever_shear_utilization <= 1.0
    assert report.raker_compression_kn > 0.0
    assert report.raker_buckling_utilization <= 1.0
    assert report.tip_deflection_mm > 0.0
    assert report.deflection_utilization <= 1.0
    assert report.chute_rim_stress_mpa > 0.0
    assert report.chute_rim_utilization <= 1.0
    assert report.overall_utilization <= 1.0
    assert report.status == "PASS"
    assert report.governing_mode != ""

    solids = engine.generate_3d_solids()
    assert len(solids) >= 12
    assert engine.generate_cad_elements() == solids

    solid_names = " ".join(s.get("name", "") for s in solids).lower()
    assert "cantilever" in solid_names and "beam" in solid_names
    assert "header" in solid_names
    assert "raker" in solid_names
    assert "chute" in solid_names
    assert "storm hatch" in solid_names or "hatch" in solid_names
    assert "safety grating" in solid_names or "grating" in solid_names
    assert "handrail" in solid_names
    assert "life raft" in solid_names or "raft" in solid_names


# ==============================================================================
# 3. Interactive Dialogs & Real-Time QPainter Canvases
# ==============================================================================

def test_subsea_pipeline_laydown_head_dialog_and_preview(qapp):
    """Verifies Subsea Pipeline Laydown Head Dialog and Live 2D Canvas rendering."""
    dlg = SubseaPipelineLaydownHeadDialog()
    assert isinstance(dlg.preview, SubseaPipelineLaydownHeadPreviewWidget)

    # Modify parameters to safe operating envelope
    dlg.spin_pipe_od.setValue(508.0)
    dlg.spin_tension.setValue(1500.0)
    dlg._on_values_changed()

    assert dlg.params.carrier_pipe_od_mm == 508.0
    assert dlg.params.laydown_wire_tension_kn == 1500.0
    assert dlg.report.status == "PASS"
    assert dlg.report.overall_utilization <= 1.0

    # Trigger paintEvent on canvas
    event = QPaintEvent(QRegion(0, 0, 440, 420))
    dlg.preview.paintEvent(event)

    # Test apply emission
    received = []
    dlg.laydown_head_applied.connect(lambda d: received.append(d))
    dlg._on_apply_clicked()
    assert len(received) == 1
    assert isinstance(received[0], SubseaPipelineLaydownHeadParameters)

    dlg.close()


def test_offshore_turbine_tower_flange_dialog_and_preview(qapp):
    """Verifies Offshore WTG Tower Base L-Flange Dialog and Live 2D Canvas rendering."""
    dlg = OffshoreTurbineTowerFlangeDialog()
    assert isinstance(dlg.preview, OffshoreTurbineTowerFlangePreviewWidget)

    # Modify parameters
    dlg.spin_shell_od.setValue(7000.0)
    dlg.spin_flange_id.setValue(6500.0)
    dlg._on_values_changed()

    assert dlg.params.tower_shell_od_mm == 7000.0
    assert dlg.params.flange_inner_dia_mm == 6500.0
    assert dlg.report.status == "PASS"
    assert dlg.report.overall_utilization <= 1.0

    # Trigger paintEvent on canvas
    event = QPaintEvent(QRegion(0, 0, 440, 420))
    dlg.preview.paintEvent(event)

    # Test apply emission
    received = []
    dlg.tower_flange_applied.connect(lambda d: received.append(d))
    dlg._on_apply_clicked()
    assert len(received) == 1
    assert isinstance(received[0], OffshoreTurbineTowerFlangeParameters)

    dlg.close()


def test_subsea_wellhead_debris_cap_dialog_and_preview(qapp):
    """Verifies Subsea Wellhead Protective Debris Cap Dialog and Live 2D Canvas rendering."""
    dlg = SubseaWellheadDebrisCapDialog()
    assert isinstance(dlg.preview, SubseaWellheadDebrisCapPreviewWidget)

    # Modify parameters
    dlg.spin_dome_od.setValue(1000.0)
    dlg.spin_mandrel_dia.setValue(250.0)
    dlg._on_values_changed()

    assert dlg.params.dome_shell_od_mm == 1000.0
    assert dlg.params.rov_mandrel_dia_mm == 250.0
    assert dlg.report.status == "PASS"
    assert dlg.report.overall_utilization <= 1.0

    # Trigger paintEvent on canvas
    event = QPaintEvent(QRegion(0, 0, 440, 420))
    dlg.preview.paintEvent(event)

    # Test apply emission
    received = []
    dlg.debris_cap_applied.connect(lambda d: received.append(d))
    dlg._on_apply_clicked()
    assert len(received) == 1
    assert isinstance(received[0], SubseaWellheadDebrisCapParameters)

    dlg.close()


def test_offshore_escape_chute_platform_dialog_and_preview(qapp):
    """Verifies Offshore Topsides Escape Chute Platform Dialog and Live 2D Canvas rendering."""
    dlg = OffshoreEscapeChutePlatformDialog()
    assert isinstance(dlg.preview, OffshoreEscapeChutePlatformPreviewWidget)

    # Modify parameters
    dlg.spin_cant_len.setValue(5200.0)
    dlg.spin_plat_w.setValue(3800.0)
    dlg._on_values_changed()

    assert dlg.params.cantilever_length_mm == 5200.0
    assert dlg.params.platform_width_mm == 3800.0
    assert dlg.report.status == "PASS"
    assert dlg.report.overall_utilization <= 1.0

    # Trigger paintEvent on canvas
    event = QPaintEvent(QRegion(0, 0, 440, 420))
    dlg.preview.paintEvent(event)

    # Test apply emission
    received = []
    dlg.escape_chute_applied.connect(lambda d: received.append(d))
    dlg._on_apply_clicked()
    assert len(received) == 1
    assert isinstance(received[0], OffshoreEscapeChutePlatformParameters)

    dlg.close()


# ==============================================================================
# 4. Viewport3D, MainWindow & Catalog Dock Integration Tests
# ==============================================================================

def test_viewport_and_main_window_phase66_integration(qapp):
    """Verifies Viewport3D openers, shortcuts, context menus, and MainWindow catalog dispatchers."""
    os.environ["PYTEST_CURRENT_TEST"] = "1"
    viewport = Viewport3D()

    # 1. Opener calls
    dlg1 = viewport.open_subsea_pipeline_laydown_head_dialog({"carrier_pipe_od_mm": 457.2})
    assert isinstance(dlg1, SubseaPipelineLaydownHeadDialog)
    assert dlg1.params.carrier_pipe_od_mm == 457.2
    dlg1.close()

    dlg2 = viewport.open_offshore_turbine_tower_flange_dialog({"tower_shell_od_mm": 6500.0})
    assert isinstance(dlg2, OffshoreTurbineTowerFlangeDialog)
    assert dlg2.params.tower_shell_od_mm == 6500.0
    dlg2.close()

    dlg3 = viewport.open_subsea_wellhead_debris_cap_dialog({"wellhead_housing_dia_mm": 762.0})
    assert isinstance(dlg3, SubseaWellheadDebrisCapDialog)
    assert dlg3.params.wellhead_housing_dia_mm == 762.0
    dlg3.close()

    dlg4 = viewport.open_offshore_escape_chute_platform_dialog({"cantilever_length_mm": 4800.0})
    assert isinstance(dlg4, OffshoreEscapeChutePlatformDialog)
    assert dlg4.params.cantilever_length_mm == 4800.0
    dlg4.close()

    # 2. Keyboard shortcut simulation (Ctrl+Shift + F9/F10/F11/F12)
    modifiers = Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier

    # Key_F9 -> Subsea Pipeline Laydown Head 1026
    key_event_f9 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_F9, modifiers)
    viewport.keyPressEvent(key_event_f9)
    assert hasattr(viewport, "_last_subsea_pipeline_laydown_head_dlg")
    assert isinstance(viewport._last_subsea_pipeline_laydown_head_dlg, SubseaPipelineLaydownHeadDialog)

    # Key_F10 -> Offshore WTG Tower Base L-Flange S17
    key_event_f10 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_F10, modifiers)
    viewport.keyPressEvent(key_event_f10)
    assert hasattr(viewport, "_last_offshore_turbine_tower_flange_dlg")
    assert isinstance(viewport._last_offshore_turbine_tower_flange_dlg, OffshoreTurbineTowerFlangeDialog)

    # Key_F11 -> Subsea Wellhead Protective Debris Cap 1025
    key_event_f11 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_F11, modifiers)
    viewport.keyPressEvent(key_event_f11)
    assert hasattr(viewport, "_last_subsea_wellhead_debris_cap_dlg")
    assert isinstance(viewport._last_subsea_wellhead_debris_cap_dlg, SubseaWellheadDebrisCapDialog)

    # Key_F12 -> Offshore Topsides Escape Chute Platform S16
    key_event_f12 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_F12, modifiers)
    viewport.keyPressEvent(key_event_f12)
    assert hasattr(viewport, "_last_offshore_escape_chute_platform_dlg")
    assert isinstance(viewport._last_offshore_escape_chute_platform_dlg, OffshoreEscapeChutePlatformDialog)

    # 3. Context Menu Verification
    menu = viewport.show_context_menu(QPointF(100, 100), exec_menu=False)
    actions = [a.text() for a in menu.actions()]
    assert any("1026" in a and "Laydown Head" in a for a in actions)
    assert any("S17" in a and ("Tower" in a or "Flange" in a) for a in actions)
    assert any("1025" in a and "Debris Cap" in a for a in actions)
    assert any("S16" in a and "Escape Chute" in a for a in actions)

    # 4. MainWindow Integration & Macro Dispatch
    win = MainWindow()

    # Macro 1026
    win._on_catalog_component_selected("1026")
    assert hasattr(win.viewport, "_last_subsea_pipeline_laydown_head_dlg")

    # Macro S17
    win._on_catalog_component_selected("S17")
    assert hasattr(win.viewport, "_last_offshore_turbine_tower_flange_dlg")

    # Macro 1025
    win._on_catalog_component_selected("1025")
    assert hasattr(win.viewport, "_last_subsea_wellhead_debris_cap_dlg")

    # Macro S16
    win._on_catalog_component_selected("S16")
    assert hasattr(win.viewport, "_last_offshore_escape_chute_platform_dlg")

    # Fallback keyword search
    win._on_catalog_component_selected({"name": "Subsea pipeline laydown head & 4-leg rigging bridle (1026)", "category": "Steel-Specialized"})
    assert hasattr(win.viewport, "_last_subsea_pipeline_laydown_head_dlg")

    win._on_catalog_component_selected({"name": "Offshore WTG tower base segmented L-flange & pre-stressed studs (S17)", "category": "Steel-Specialized"})
    assert hasattr(win.viewport, "_last_offshore_turbine_tower_flange_dlg")

    win._on_catalog_component_selected({"name": "Subsea wellhead protective debris cap & API 17H ROV receptacle (1025)", "category": "Steel-Specialized"})
    assert hasattr(win.viewport, "_last_subsea_wellhead_debris_cap_dlg")

    win._on_catalog_component_selected({"name": "Offshore topsides cantilever escape chute & muster platform (S16)", "category": "Steel-Specialized"})
    assert hasattr(win.viewport, "_last_offshore_escape_chute_platform_dlg")

    # 5. Catalog Dock item presence
    catalog = ComponentsCatalogDock(win)
    items_text = []
    def _collect(item):
        items_text.append(item.text(0))
        for i in range(item.childCount()):
            _collect(item.child(i))
    for i in range(catalog.tree.topLevelItemCount()):
        _collect(catalog.tree.topLevelItem(i))

    assert any("1026" in t for t in items_text)
    assert any("S17" in t for t in items_text)
    assert any("1025" in t for t in items_text)
    assert any("S16" in t for t in items_text)

    viewport.close()
    win.close()
