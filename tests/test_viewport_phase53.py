"""
tests/test_viewport_phase53.py

Comprehensive Test Suite for Phase 53 Detailing & Viewport Parity:
1. Subsea Pipeline Emergency Repair System (EPRS) Clamp & Hydraulic Gripper (Tekla Component 1058 / Ctrl+Alt+Shift+5)
2. Offshore Heavy Lift Modular Spreader Frame & Corner Shackle Box (Tekla Component 1057 / Ctrl+Alt+Shift+6)
3. Marine Floating Production Semi-Submersible Pontoon Bracing Cast K-Node (Tekla Macro S48 / Ctrl+Alt+Shift+7)
4. Offshore Wind Monopile Internal Cable Hang-Off Deck Node & Air Seal Collar (Tekla Macro S47 / Ctrl+Alt+Shift+8)
"""

import os
import pytest
from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import QApplication

from core.connection_solver import TeklaComponentType

from core.subsea_eprs_repair_clamp_engine import (
    SubseaEprsRepairClampParameters, SubseaEprsRepairClampReport,
    SubseaEprsRepairClampEngine, EprsClampSealingPattern
)
from gui.dialogs.subsea_eprs_repair_clamp_dialog import (
    SubseaEprsRepairClampDialog, SubseaEprsRepairClampPreviewWidget
)

from core.offshore_modular_spreader_frame_engine import (
    OffshoreModularSpreaderFrameParameters, OffshoreModularSpreaderFrameReport,
    OffshoreModularSpreaderFrameEngine, SpreaderFrameConfiguration
)
from gui.dialogs.offshore_modular_spreader_frame_dialog import (
    OffshoreModularSpreaderFrameDialog, OffshoreModularSpreaderFramePreviewWidget
)

from core.offshore_semi_bracing_knode_engine import (
    OffshoreSemiBracingKNodeParameters, OffshoreSemiBracingKNodeReport,
    OffshoreSemiBracingKNodeEngine, SemiKNodeCastStyle
)
from gui.dialogs.offshore_semi_bracing_knode_dialog import (
    OffshoreSemiBracingKNodeDialog, OffshoreSemiBracingKNodePreviewWidget
)

from core.offshore_monopile_cable_hangoff_engine import (
    OffshoreMonopileCableHangoffParameters, OffshoreMonopileCableHangoffReport,
    OffshoreMonopileCableHangoffEngine, CableHangoffArrangement
)
from gui.dialogs.offshore_monopile_cable_hangoff_dialog import (
    OffshoreMonopileCableHangoffDialog, OffshoreMonopileCableHangoffPreviewWidget
)

from gui.viewport_3d import Viewport3D
from gui.main_window import MainWindow
from gui.components_catalog_dock import ComponentsCatalogDock


@pytest.fixture(scope="module")
def qapp():
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    yield app


# ==============================================================================
# 1. SUBSEA EPRS REPAIR CLAMP ENGINE (1058)
# ==============================================================================

def test_subsea_eprs_repair_clamp_engine():
    """Verifies Component 1058 Subsea EPRS Repair Clamp mechanics and 3D CAD element generation."""
    assert TeklaComponentType.SUBSEA_EPRS_REPAIR_CLAMP_1058 == 1058

    params = SubseaEprsRepairClampParameters(
        clamp_pattern=EprsClampSealingPattern.DUAL_BARRIER_COMPRESSION_PACKING,
        pipeline_od_mm=711.2,
        pipeline_wt_mm=25.4,
        clamp_body_length_mm=3800.0,
        clamp_body_od_mm=950.0,
        clamp_shell_thk_mm=65.0,
        collet_segment_count=24,
        collet_wedge_angle_deg=14.0,
        bolt_count=20,
        bolt_dia_mm=56.0,
        bolt_preload_kn=650.0,
        design_pressure_mpa=22.0,
    )

    engine = SubseaEprsRepairClampEngine(params)
    report = engine.calculate()

    assert isinstance(report, SubseaEprsRepairClampReport)
    assert report.clamp_shell_hoop_stress_mpa > 0.0
    assert report.bolt_tensile_stress_mpa > 0.0
    assert report.collet_axial_retention_capacity_kn > 0.0
    assert report.seal_contact_pressure_mpa > 0.0
    assert report.status == "PASS"
    assert report.overall_utilization <= 1.0

    # 3D CAD Elements Verification (>= 10 solid elements)
    elements = engine.generate_cad_elements((0.0, 0.0, 0.0), params)
    assert len(elements) >= 10
    required_keys = {"type", "name", "material", "dimensions", "position", "color"}
    for elem in elements:
        assert required_keys.issubset(elem.keys())


# ==============================================================================
# 2. OFFSHORE MODULAR SPREADER FRAME ENGINE (1057)
# ==============================================================================

def test_offshore_modular_spreader_frame_engine():
    """Verifies Component 1057 Offshore Modular Spreader Frame mechanics and 3D CAD element generation."""
    assert TeklaComponentType.OFFSHORE_MODULAR_SPREADER_FRAME_1057 == 1057

    params = OffshoreModularSpreaderFrameParameters(
        config=SpreaderFrameConfiguration.RECTANGULAR_MODULAR_4_POINT,
        frame_length_mm=14000.0,
        frame_width_mm=9000.0,
        wll_tonnes=2000.0,
        consequence_factor=1.30,
        dynamic_amplification_factor=1.25,
        longitudinal_beam_od_mm=1200.0,
        longitudinal_beam_wt_mm=40.0,
        transverse_beam_od_mm=914.0,
        transverse_beam_wt_mm=32.0,
        shackle_pin_dia_mm=180.0,
        corner_padeye_main_thk_mm=100.0,
        corner_padeye_cheek_thk_mm=40.0,
        corner_splice_bolt_count=24,
        corner_splice_bolt_dia_mm=42.0,
    )

    engine = OffshoreModularSpreaderFrameEngine(params)
    report = engine.calculate()

    assert isinstance(report, OffshoreModularSpreaderFrameReport)
    assert report.longitudinal_beam_stress_mpa > 0.0
    assert report.transverse_beam_stress_mpa > 0.0
    assert report.padeye_bearing_stress_mpa > 0.0
    assert report.padeye_tearout_stress_mpa > 0.0
    assert report.corner_splice_bolt_stress_mpa > 0.0
    assert report.design_factored_load_kn > 0.0
    assert report.status == "PASS"
    assert report.overall_utilization <= 1.0

    # 3D CAD Elements Verification (>= 10 solid elements)
    elements = engine.generate_cad_elements((0.0, 0.0, 0.0), params)
    assert len(elements) >= 10
    required_keys = {"type", "name", "material", "dimensions", "position", "color"}
    for elem in elements:
        assert required_keys.issubset(elem.keys())


# ==============================================================================
# 3. OFFSHORE SEMI-SUBMERSIBLE BRACING K-NODE ENGINE (S48)
# ==============================================================================

def test_offshore_semi_bracing_knode_engine():
    """Verifies Macro S48 Semi-Submersible Bracing K-Node mechanics and 3D CAD element generation."""
    assert TeklaComponentType.OFFSHORE_SEMI_BRACING_KNODE_S48 == 48

    params = OffshoreSemiBracingKNodeParameters(
        cast_style=SemiKNodeCastStyle.CAST_INTEGRAL_CROTCH_RADII,
        pontoon_width_mm=8500.0,
        pontoon_height_mm=7000.0,
        pontoon_shell_thk_mm=35.0,
        brace_od_mm=2200.0,
        brace_wt_mm=32.0,
        brace_angle_deg=45.0,
        cast_node_wall_thk_mm=75.0,
        cast_crotch_radius_mm=1200.0,
        ring_diaphragm_width_mm=1400.0,
        ring_diaphragm_thk_mm=35.0,
        brace_axial_storm_force_kn=24000.0,
        brace_in_plane_moment_knm=18000.0,
    )

    engine = OffshoreSemiBracingKNodeEngine(params)
    report = engine.calculate()

    assert isinstance(report, OffshoreSemiBracingKNodeReport)
    assert report.cast_node_von_mises_stress_mpa > 0.0
    assert report.brace_punching_shear_mpa > 0.0
    assert report.ring_diaphragm_stress_mpa > 0.0
    assert report.crotch_fillet_fatigue_stress_range_mpa > 0.0
    assert report.status == "PASS"
    assert report.overall_utilization <= 1.0

    # 3D CAD Elements Verification (>= 10 solid elements)
    elements = engine.generate_cad_elements((0.0, 0.0, 0.0), params)
    assert len(elements) >= 10
    required_keys = {"type", "name", "material", "dimensions", "position", "color"}
    for elem in elements:
        assert required_keys.issubset(elem.keys())


# ==============================================================================
# 4. OFFSHORE MONOPILE CABLE HANG-OFF ENGINE (S47)
# ==============================================================================

def test_offshore_monopile_cable_hangoff_engine():
    """Verifies Macro S47 Offshore Monopile Cable Hang-Off mechanics and 3D CAD element generation."""
    assert TeklaComponentType.OFFSHORE_MONOPILE_CABLE_HANGOFF_S47 == 47

    params = OffshoreMonopileCableHangoffParameters(
        arrangement=CableHangoffArrangement.SPLIT_CONE_ARMOR_COLLET,
        monopile_id_mm=7200.0,
        deck_plate_thk_mm=18.0,
        deck_live_load_kpa=5.0,
        radial_beam_count=8,
        radial_beam_depth_mm=280.0,
        radial_beam_flange_w_mm=280.0,
        cable_od_mm=180.0,
        cable_hangoff_flange_dia_mm=800.0,
        cable_hangoff_flange_thk_mm=45.0,
        cable_design_tension_kn=250.0,
        cable_armor_wire_count=42,
        armor_wire_dia_mm=6.0,
        wedge_taper_angle_deg=8.0,
        gas_seal_pressure_kpa=150.0,
        bolt_count=12,
        bolt_dia_mm=36.0,
        bolt_preload_kn=350.0,
    )

    engine = OffshoreMonopileCableHangoffEngine(params)
    report = engine.calculate()

    assert isinstance(report, OffshoreMonopileCableHangoffReport)
    assert report.hangoff_flange_bending_stress_mpa > 0.0
    assert report.armor_collet_slip_capacity_kn > 0.0
    assert report.deck_radial_beam_bending_stress_mpa > 0.0
    assert report.deck_plate_stress_mpa > 0.0
    assert report.gas_seal_contact_pressure_mpa > 0.0
    assert report.status == "PASS"
    assert report.overall_utilization <= 1.0

    # 3D CAD Elements Verification (>= 10 solid elements)
    elements = engine.generate_cad_elements((0.0, 0.0, 0.0), params)
    assert len(elements) >= 10
    required_keys = {"type", "name", "material", "dimensions", "position", "color"}
    for elem in elements:
        assert required_keys.issubset(elem.keys())


# ==============================================================================
# 5. SUBSEA EPRS REPAIR CLAMP DIALOG (1058)
# ==============================================================================

def test_subsea_eprs_repair_clamp_dialog(qapp):
    """Verifies Subsea EPRS Repair Clamp interactive CAD dialog and live preview canvas."""
    params = SubseaEprsRepairClampParameters()
    dlg = SubseaEprsRepairClampDialog(params=params)

    assert dlg.tabs.count() == 3
    assert dlg.sb_body_len.value() == params.clamp_body_length_mm
    assert dlg.sb_body_od.value() == params.clamp_body_od_mm
    assert dlg.sb_bolt_count.value() == params.bolt_count
    assert dlg.sb_bolt_dia.value() == params.bolt_dia_mm

    applied_results = []
    dlg.applied.connect(lambda rep: applied_results.append(rep))
    dlg._on_apply_clicked()
    assert len(applied_results) == 1
    assert applied_results[0].status == "PASS"

    created_results = []
    dlg.create_elements_requested.connect(lambda rep: created_results.append(rep))
    dlg._on_create_clicked()
    assert len(created_results) == 1

    dlg.sb_pressure.setValue(25.0)
    assert dlg.params.design_pressure_mpa == 25.0
    assert dlg.preview_widget.report.status in ("PASS", "FAIL")

    dlg.close()


# ==============================================================================
# 6. OFFSHORE MODULAR SPREADER FRAME DIALOG (1057)
# ==============================================================================

def test_offshore_modular_spreader_frame_dialog(qapp):
    """Verifies Offshore Modular Spreader Frame interactive CAD dialog and live preview canvas."""
    params = OffshoreModularSpreaderFrameParameters()
    dlg = OffshoreModularSpreaderFrameDialog(params=params)

    assert dlg.tabs.count() == 3
    assert dlg.sb_length.value() == params.frame_length_mm
    assert dlg.sb_width.value() == params.frame_width_mm
    assert dlg.sb_wll.value() == params.wll_tonnes
    assert dlg.sb_pin_dia.value() == params.shackle_pin_dia_mm

    applied_results = []
    dlg.applied.connect(lambda rep: applied_results.append(rep))
    dlg._on_apply_clicked()
    assert len(applied_results) == 1
    assert applied_results[0].status == "PASS"

    created_results = []
    dlg.create_elements_requested.connect(lambda rep: created_results.append(rep))
    dlg._on_create_clicked()
    assert len(created_results) == 1

    dlg.sb_wll.setValue(2200.0)
    assert dlg.params.wll_tonnes == 2200.0
    assert dlg.preview_widget.report.status in ("PASS", "FAIL")

    dlg.close()


# ==============================================================================
# 7. OFFSHORE SEMI-SUBMERSIBLE BRACING K-NODE DIALOG (S48)
# ==============================================================================

def test_offshore_semi_bracing_knode_dialog(qapp):
    """Verifies Semi-Submersible Bracing K-Node interactive CAD dialog and live preview canvas."""
    params = OffshoreSemiBracingKNodeParameters()
    dlg = OffshoreSemiBracingKNodeDialog(params=params)

    assert dlg.tabs.count() == 3
    assert dlg.sb_brace_od.value() == params.brace_od_mm
    assert dlg.sb_pont_w.value() == params.pontoon_width_mm
    assert dlg.sb_cast_thk.value() == params.cast_node_wall_thk_mm
    assert dlg.sb_crotch_r.value() == params.cast_crotch_radius_mm

    applied_results = []
    dlg.applied.connect(lambda rep: applied_results.append(rep))
    dlg._on_apply_clicked()
    assert len(applied_results) == 1
    assert applied_results[0].status == "PASS"

    created_results = []
    dlg.create_elements_requested.connect(lambda rep: created_results.append(rep))
    dlg._on_create_clicked()
    assert len(created_results) == 1

    dlg.sb_brace_od.setValue(2400.0)
    assert dlg.params.brace_od_mm == 2400.0
    assert dlg.preview_widget.report.status == "PASS"

    dlg.close()


# ==============================================================================
# 8. OFFSHORE MONOPILE CABLE HANG-OFF DIALOG (S47)
# ==============================================================================

def test_offshore_monopile_cable_hangoff_dialog(qapp):
    """Verifies Offshore Monopile Cable Hang-Off interactive CAD dialog and live preview canvas."""
    params = OffshoreMonopileCableHangoffParameters()
    dlg = OffshoreMonopileCableHangoffDialog(params=params)

    assert dlg.tabs.count() == 3
    assert dlg.sb_monopile_id.value() == params.monopile_id_mm
    assert dlg.sb_cable_od.value() == params.cable_od_mm
    assert dlg.sb_flange_dia.value() == params.cable_hangoff_flange_dia_mm
    assert dlg.sb_cable_tension.value() == params.cable_design_tension_kn

    applied_results = []
    dlg.applied.connect(lambda rep: applied_results.append(rep))
    dlg._on_apply_clicked()
    assert len(applied_results) == 1
    assert applied_results[0].status == "PASS"

    created_results = []
    dlg.create_elements_requested.connect(lambda rep: created_results.append(rep))
    dlg._on_create_clicked()
    assert len(created_results) == 1

    dlg.sb_monopile_id.setValue(7500.0)
    assert dlg.params.monopile_id_mm == 7500.0
    assert dlg.preview_widget.report.status == "PASS"

    dlg.close()


# ==============================================================================
# 9. VIEWPORT OPENERS, KEYPRESSEVENT SHORTCUTS & CONTEXT MENU
# ==============================================================================

def test_viewport_openers_and_shortcuts_phase53(qapp):
    """Verifies Viewport3D dialog openers, keyboard shortcuts, and context menu actions for Phase 53."""
    viewport = Viewport3D()

    # 1. Dialog Opener Invocations
    dlg1 = viewport.open_subsea_eprs_repair_clamp_dialog()
    assert isinstance(dlg1, SubseaEprsRepairClampDialog)
    assert hasattr(viewport, "_last_subsea_eprs_repair_clamp_dlg")

    dlg2 = viewport.open_offshore_modular_spreader_frame_dialog()
    assert isinstance(dlg2, OffshoreModularSpreaderFrameDialog)
    assert hasattr(viewport, "_last_offshore_modular_spreader_frame_dlg")

    dlg3 = viewport.open_offshore_semi_bracing_knode_dialog()
    assert isinstance(dlg3, OffshoreSemiBracingKNodeDialog)
    assert hasattr(viewport, "_last_offshore_semi_bracing_knode_dlg")

    dlg4 = viewport.open_offshore_monopile_cable_hangoff_dialog()
    assert isinstance(dlg4, OffshoreMonopileCableHangoffDialog)
    assert hasattr(viewport, "_last_offshore_monopile_cable_hangoff_dlg")

    # 2. KeyPressEvent: Ctrl+Alt+Shift+5 (Subsea EPRS Repair Clamp 1058)
    viewport._last_subsea_eprs_repair_clamp_dlg = None
    event1 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_5, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.ShiftModifier)
    viewport.keyPressEvent(event1)
    assert viewport._last_subsea_eprs_repair_clamp_dlg is not None

    # 3. KeyPressEvent: Ctrl+Alt+Shift+6 (Offshore Modular Spreader Frame 1057)
    viewport._last_offshore_modular_spreader_frame_dlg = None
    event2 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_6, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.ShiftModifier)
    viewport.keyPressEvent(event2)
    assert viewport._last_offshore_modular_spreader_frame_dlg is not None

    # 4. KeyPressEvent: Ctrl+Alt+Shift+7 (Offshore Semi-Submersible Bracing K-Node S48)
    viewport._last_offshore_semi_bracing_knode_dlg = None
    event3 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_7, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.ShiftModifier)
    viewport.keyPressEvent(event3)
    assert viewport._last_offshore_semi_bracing_knode_dlg is not None

    # 5. KeyPressEvent: Ctrl+Alt+Shift+8 (Offshore Monopile Cable Hang-Off S47)
    viewport._last_offshore_monopile_cable_hangoff_dlg = None
    event4 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_8, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.ShiftModifier)
    viewport.keyPressEvent(event4)
    assert viewport._last_offshore_monopile_cable_hangoff_dlg is not None

    # 6. Context Menu Actions
    menu = viewport.show_context_menu(QPointF(0, 0), exec_menu=False)
    actions = [a.text() for a in menu.actions() if a.text()]
    assert any("Subsea EPRS Repair Clamp" in a and "Ctrl+Alt+Shift+5" in a for a in actions)
    assert any("Offshore Modular Spreader Frame" in a and "Ctrl+Alt+Shift+6" in a for a in actions)
    assert any("Offshore Semi-Submersible Bracing K-Node" in a and "Ctrl+Alt+Shift+7" in a for a in actions)
    assert any("Offshore Monopile Cable Hang-Off" in a and "Ctrl+Alt+Shift+8" in a for a in actions)


# ==============================================================================
# 10. MAIN WINDOW RIBBON, DISPATCHER & CATALOG DOCK VERIFICATION
# ==============================================================================

def test_main_window_ribbon_and_catalog_phase53(qapp):
    """Verifies MainWindow Ribbon buttons, macro clean dispatcher, keywords, and ComponentsCatalogDock."""
    main_win = MainWindow()

    # 1. Macro clean dispatcher: "1058"
    main_win.viewport._last_subsea_eprs_repair_clamp_dlg = None
    main_win._on_catalog_component_selected("1058")
    assert main_win.viewport._last_subsea_eprs_repair_clamp_dlg is not None

    # 2. Macro clean dispatcher: "spreader_frame"
    main_win.viewport._last_offshore_modular_spreader_frame_dlg = None
    main_win._on_catalog_component_selected("spreader_frame")
    assert main_win.viewport._last_offshore_modular_spreader_frame_dlg is not None

    # 3. Macro clean dispatcher: "48" / "s48"
    main_win.viewport._last_offshore_semi_bracing_knode_dlg = None
    main_win._on_catalog_component_selected("s48")
    assert main_win.viewport._last_offshore_semi_bracing_knode_dlg is not None

    # 4. Macro clean dispatcher: "47" / "s47"
    main_win.viewport._last_offshore_monopile_cable_hangoff_dlg = None
    main_win._on_catalog_component_selected("s47")
    assert main_win.viewport._last_offshore_monopile_cable_hangoff_dlg is not None

    # 5. Fallback keyword matching
    main_win.viewport._last_subsea_eprs_repair_clamp_dlg = None
    main_win._on_catalog_component_selected({"name": "Subsea pipeline emergency repair system (EPRS) clamp (1058)", "category": "Steel-Specialized"})
    assert main_win.viewport._last_subsea_eprs_repair_clamp_dlg is not None

    main_win.viewport._last_offshore_modular_spreader_frame_dlg = None
    main_win._on_catalog_component_selected({"name": "Offshore heavy lift modular spreader frame & shackle box (1057)", "category": "Steel-Specialized"})
    assert main_win.viewport._last_offshore_modular_spreader_frame_dlg is not None

    main_win.viewport._last_offshore_semi_bracing_knode_dlg = None
    main_win._on_catalog_component_selected({"name": "Offshore semi-submersible pontoon bracing cast K-node (S48)", "category": "Steel-Specialized"})
    assert main_win.viewport._last_offshore_semi_bracing_knode_dlg is not None

    main_win.viewport._last_offshore_monopile_cable_hangoff_dlg = None
    main_win._on_catalog_component_selected({"name": "Offshore wind monopile internal cable hang-off deck node (S47)", "category": "Steel-Specialized"})
    assert main_win.viewport._last_offshore_monopile_cable_hangoff_dlg is not None

    # 6. Components Catalog Dock Tree Items
    dock = ComponentsCatalogDock()
    found_1058 = False
    found_1057 = False
    found_s48 = False
    found_s47 = False

    for i in range(dock.tree.topLevelItemCount()):
        top_item = dock.tree.topLevelItem(i)
        for j in range(top_item.childCount()):
            child = top_item.child(j)
            name_txt = child.text(0)
            if "1058" in name_txt or "eprs" in name_txt.lower():
                found_1058 = True
            if "1057" in name_txt or "spreader frame" in name_txt.lower():
                found_1057 = True
            if "S48" in name_txt or "semi-submersible" in name_txt.lower():
                found_s48 = True
            if "S47" in name_txt or "cable hang-off" in name_txt.lower():
                found_s47 = True

    assert found_1058, "1058 Subsea EPRS Repair Clamp not found in catalog dock"
    assert found_1057, "1057 Offshore Modular Spreader Frame not found in catalog dock"
    assert found_s48, "S48 Offshore Semi Bracing K-Node not found in catalog dock"
    assert found_s47, "S47 Offshore Monopile Cable Hang-Off not found in catalog dock"

    main_win.close()
