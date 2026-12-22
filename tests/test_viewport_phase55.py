"""
tests/test_viewport_phase55.py

Comprehensive Test Suite for Phase 55 Detailing & Viewport Parity:
1. Subsea Suction Pile Top Head Bulkhead & Padeye Mooring Hub (Tekla Component 1052 / Ctrl+Alt+Shift+C)
2. Offshore Wind Jacket Pile Sleeve & Grout Annulus Connection (Tekla Macro S44 / Ctrl+Alt+Shift+D)
3. Subsea Pipeline Pinhole / Enclosure Leak Repair Clamp (Tekla Component 1053 / Ctrl+Alt+Shift+E)
4. Offshore Topsides Helideck Support Truss Node & Vibration Damper Mount (Tekla Macro S42 / Ctrl+Alt+Shift+F)
"""

import os
import pytest
from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import QApplication

from core.connection_solver import TeklaComponentType

from core.subsea_suction_pile_head_engine import (
    SubseaSuctionPileHeadParameters, SubseaSuctionPileHeadReport,
    SubseaSuctionPileHeadEngine, SuctionHeadArrangement
)
from gui.dialogs.subsea_suction_pile_head_dialog import (
    SubseaSuctionPileHeadDialog, SubseaSuctionPileHeadPreviewWidget
)

from core.offshore_jacket_pile_sleeve_engine import (
    OffshoreJacketPileSleeveParameters, OffshoreJacketPileSleeveReport,
    OffshoreJacketPileSleeveEngine, PileSleeveArrangement
)
from gui.dialogs.offshore_jacket_pile_sleeve_dialog import (
    OffshoreJacketPileSleeveDialog, OffshoreJacketPileSleevePreviewWidget
)

from core.subsea_pipeline_leak_clamp_engine import (
    SubseaPipelineLeakClampParameters, SubseaPipelineLeakClampReport,
    SubseaPipelineLeakClampEngine, LeakClampEnclosureType
)
from gui.dialogs.subsea_pipeline_leak_clamp_dialog import (
    SubseaPipelineLeakClampDialog, SubseaPipelineLeakClampPreviewWidget
)

from core.offshore_helideck_support_node_engine import (
    OffshoreHelideckSupportNodeParameters, OffshoreHelideckSupportNodeReport,
    OffshoreHelideckSupportNodeEngine, HelideckMountArrangement
)
from gui.dialogs.offshore_helideck_support_node_dialog import (
    OffshoreHelideckSupportNodeDialog, OffshoreHelideckSupportNodePreviewWidget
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
# 1. SUBSEA SUCTION PILE TOP HEAD ENGINE (1052)
# ==============================================================================

def test_subsea_suction_pile_head_engine():
    """Verifies Component 1052 Subsea Suction Pile Top Head mechanics and 3D CAD element generation."""
    assert TeklaComponentType.SUBSEA_SUCTION_PILE_HEAD_1052 == 1052

    params = SubseaSuctionPileHeadParameters(
        arrangement=SuctionHeadArrangement.FLAT_BULKHEAD_RADIAL_STIFFENED,
        pile_outer_dia_mm=5500.0,
        pile_wall_thk_mm=35.0,
        head_plate_thk_mm=40.0,
        suction_differential_kpa=300.0,
        radial_stiffener_count=8,
        radial_stiffener_depth_mm=300.0,
        radial_stiffener_flange_w_mm=250.0,
        radial_stiffener_flange_t_mm=25.0,
        radial_stiffener_web_t_mm=16.0,
        mooring_padeye_load_kn=8500.0,
        mooring_padeye_angle_deg=35.0,
        mooring_padeye_main_thk_mm=90.0,
        mooring_padeye_cheek_thk_mm=35.0,
        mooring_padeye_pin_dia_mm=180.0,
        lifting_padeye_count=4,
        lifting_padeye_wll_kn=2500.0,
    )

    engine = SubseaSuctionPileHeadEngine(params)
    report = engine.calculate()

    assert isinstance(report, SubseaSuctionPileHeadReport)
    assert report.total_suction_underpressure_kn > 0.0
    assert report.bulkhead_radial_beam_moment_knm > 0.0
    assert report.radial_beam_bending_stress_mpa > 0.0
    assert report.mooring_padeye_bearing_stress_mpa > 0.0
    assert report.mooring_padeye_tearout_stress_mpa > 0.0
    assert report.shell_external_hoop_stress_mpa > 0.0
    assert report.lifting_padeye_bearing_stress_mpa > 0.0
    assert report.status == "PASS"
    assert report.overall_utilization <= 1.0

    # 3D CAD Elements Verification (>= 10 solid elements)
    elements = engine.generate_cad_elements((0.0, 0.0, 0.0), params)
    assert len(elements) >= 10
    required_keys = {"type", "name", "material", "dimensions", "position", "color"}
    for elem in elements:
        assert required_keys.issubset(elem.keys())


# ==============================================================================
# 2. OFFSHORE JACKET PILE SLEEVE ENGINE (S44)
# ==============================================================================

def test_offshore_jacket_pile_sleeve_engine():
    """Verifies Macro S44 Offshore Jacket Pile Sleeve mechanics and 3D CAD element generation."""
    assert TeklaComponentType.OFFSHORE_JACKET_PILE_SLEEVE_S44 == 44

    params = OffshoreJacketPileSleeveParameters(
        arrangement=PileSleeveArrangement.CORNER_SINGLE_BATTERED_SLEEVE,
        pile_outer_dia_mm=2400.0,
        pile_wall_thk_mm=50.0,
        sleeve_outer_dia_mm=2800.0,
        sleeve_wall_thk_mm=45.0,
        sleeve_length_mm=14000.0,
        grout_fck_mpa=130.0,
        shear_key_height_mm=12.0,
        shear_key_spacing_mm=250.0,
        extreme_pile_axial_load_kn=35000.0,
        extreme_pile_moment_knm=28000.0,
        connecting_diaphragm_plate_thk_mm=40.0,
    )

    engine = OffshoreJacketPileSleeveEngine(params)
    report = engine.calculate()

    assert isinstance(report, OffshoreJacketPileSleeveReport)
    assert report.grout_annulus_gap_mm > 0.0
    assert report.grout_bond_shear_stress_mpa > 0.0
    assert report.pile_steel_axial_stress_mpa > 0.0
    assert report.pile_steel_bending_stress_mpa > 0.0
    assert report.pile_combined_stress_mpa > 0.0
    assert report.sleeve_hoop_stress_mpa > 0.0
    assert report.connecting_diaphragm_shear_mpa > 0.0
    assert report.status == "PASS"
    assert report.overall_utilization <= 1.0

    # 3D CAD Elements Verification (>= 10 solid elements)
    elements = engine.generate_cad_elements((0.0, 0.0, 0.0), params)
    assert len(elements) >= 10
    required_keys = {"type", "name", "material", "dimensions", "position", "color"}
    for elem in elements:
        assert required_keys.issubset(elem.keys())


# ==============================================================================
# 3. SUBSEA PIPELINE LEAK CLAMP ENGINE (1053)
# ==============================================================================

def test_subsea_pipeline_leak_clamp_engine():
    """Verifies Component 1053 Subsea Pipeline Leak Repair Clamp mechanics and 3D CAD element generation."""
    assert TeklaComponentType.SUBSEA_PIPELINE_LEAK_CLAMP_1053 == 1053

    params = SubseaPipelineLeakClampParameters(
        enclosure_type=LeakClampEnclosureType.STRUCTURAL_BOLTED_SPLIT_SLEEVE,
        pipeline_outer_dia_mm=508.0,
        pipeline_wall_thk_mm=22.2,
        clamp_body_length_mm=1800.0,
        clamp_shell_outer_dia_mm=750.0,
        clamp_shell_thk_mm=45.0,
        design_internal_pressure_mpa=15.0,
        seal_gland_width_mm=35.0,
        stud_count_per_side=14,
        stud_diameter_mm=52.0,
        hinge_pin_diameter_mm=70.0,
    )

    engine = SubseaPipelineLeakClampEngine(params)
    report = engine.calculate()

    assert isinstance(report, SubseaPipelineLeakClampReport)
    assert report.pressure_separation_force_kn > 0.0
    assert report.gasket_seating_compression_kn > 0.0
    assert report.total_clamping_force_req_kn > 0.0
    assert report.bolt_tensile_stress_mpa > 0.0
    assert report.clamp_shell_hoop_stress_mpa > 0.0
    assert report.hinge_pin_shear_stress_mpa > 0.0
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
# 4. OFFSHORE HELIDECK SUPPORT NODE ENGINE (S42)
# ==============================================================================

def test_offshore_helideck_support_node_engine():
    """Verifies Macro S42 Offshore Helideck Support Node mechanics and 3D CAD element generation."""
    assert TeklaComponentType.OFFSHORE_HELIDECK_SUPPORT_NODE_S42 == 42

    params = OffshoreHelideckSupportNodeParameters(
        arrangement=HelideckMountArrangement.CANTILEVER_BOX_TRUNNION_CLEVIS,
        cantilever_box_length_mm=1400.0,
        cantilever_box_width_mm=1000.0,
        cantilever_box_height_mm=800.0,
        box_flange_thk_mm=30.0,
        box_web_thk_mm=20.0,
        raker_brace_dia_mm=508.0,
        raker_brace_thk_mm=25.0,
        raker_angle_deg=45.0,
        clevis_jaw_thk_mm=50.0,
        clevis_pin_dia_mm=160.0,
        damper_pad_length_mm=500.0,
        damper_pad_width_mm=500.0,
        damper_pad_thk_mm=120.0,
        helicopter_mtom_tonnes=14.6,
        emergency_landing_factor=2.5,
    )

    engine = OffshoreHelideckSupportNodeEngine(params)
    report = engine.calculate()

    assert isinstance(report, OffshoreHelideckSupportNodeReport)
    assert report.factored_vertical_landing_force_kn > 0.0
    assert report.raker_brace_axial_load_kn > 0.0
    assert report.raker_brace_compressive_stress_mpa > 0.0
    assert report.clevis_pin_shear_stress_mpa > 0.0
    assert report.clevis_jaw_bearing_stress_mpa > 0.0
    assert report.cantilever_box_bending_stress_mpa > 0.0
    assert report.damper_compression_stress_mpa > 0.0
    assert report.status == "PASS"
    assert report.overall_utilization <= 1.0

    # 3D CAD Elements Verification (>= 10 solid elements)
    elements = engine.generate_cad_elements((0.0, 0.0, 0.0), params)
    assert len(elements) >= 10
    required_keys = {"type", "name", "material", "dimensions", "position", "color"}
    for elem in elements:
        assert required_keys.issubset(elem.keys())


# ==============================================================================
# 5. SUBSEA SUCTION PILE TOP HEAD DIALOG (1052)
# ==============================================================================

def test_subsea_suction_pile_head_dialog(qapp):
    """Verifies Subsea Suction Pile Top Head interactive CAD dialog and live preview canvas."""
    params = SubseaSuctionPileHeadParameters()
    dlg = SubseaSuctionPileHeadDialog(params=params)

    assert dlg.tabs.count() == 3
    assert dlg.sb_pile_od.value() == params.pile_outer_dia_mm
    assert dlg.sb_pile_wt.value() == params.pile_wall_thk_mm
    assert dlg.sb_head_thk.value() == params.head_plate_thk_mm
    assert dlg.sb_moor_load.value() == params.mooring_padeye_load_kn

    applied_results = []
    dlg.applied.connect(lambda rep: applied_results.append(rep))
    dlg._on_apply_clicked()
    assert len(applied_results) == 1
    assert applied_results[0].status == "PASS"

    created_results = []
    dlg.create_elements_requested.connect(lambda rep: created_results.append(rep))
    dlg._on_create_clicked()
    assert len(created_results) == 1

    dlg.sb_suction_press.setValue(350.0)
    assert dlg.params.suction_differential_kpa == 350.0
    assert dlg.preview_widget.report.status in ("PASS", "FAIL")

    dlg.close()


# ==============================================================================
# 6. OFFSHORE JACKET PILE SLEEVE DIALOG (S44)
# ==============================================================================

def test_offshore_jacket_pile_sleeve_dialog(qapp):
    """Verifies Offshore Jacket Pile Sleeve interactive CAD dialog and live preview canvas."""
    params = OffshoreJacketPileSleeveParameters()
    dlg = OffshoreJacketPileSleeveDialog(params=params)

    assert dlg.tabs.count() == 3
    assert dlg.sb_sleeve_od.value() == params.sleeve_outer_dia_mm
    assert dlg.sb_sleeve_wt.value() == params.sleeve_wall_thk_mm
    assert dlg.sb_pile_od.value() == params.pile_outer_dia_mm
    assert dlg.sb_axial_p.value() == params.extreme_pile_axial_load_kn

    applied_results = []
    dlg.applied.connect(lambda rep: applied_results.append(rep))
    dlg._on_apply_clicked()
    assert len(applied_results) == 1
    assert applied_results[0].status == "PASS"

    created_results = []
    dlg.create_elements_requested.connect(lambda rep: created_results.append(rep))
    dlg._on_create_clicked()
    assert len(created_results) == 1

    dlg.sb_grout_fck.setValue(140.0)
    assert dlg.params.grout_fck_mpa == 140.0
    assert dlg.preview_widget.report.status in ("PASS", "FAIL")

    dlg.close()


# ==============================================================================
# 7. SUBSEA PIPELINE LEAK CLAMP DIALOG (1053)
# ==============================================================================

def test_subsea_pipeline_leak_clamp_dialog(qapp):
    """Verifies Subsea Pipeline Leak Repair Clamp interactive CAD dialog and live preview canvas."""
    params = SubseaPipelineLeakClampParameters()
    dlg = SubseaPipelineLeakClampDialog(params=params)

    assert dlg.tabs.count() == 3
    assert dlg.sb_pipe_od.value() == params.pipeline_outer_dia_mm
    assert dlg.sb_clamp_len.value() == params.clamp_body_length_mm
    assert dlg.sb_shell_od.value() == params.clamp_shell_outer_dia_mm
    assert dlg.sb_pressure.value() == params.design_internal_pressure_mpa

    applied_results = []
    dlg.applied.connect(lambda rep: applied_results.append(rep))
    dlg._on_apply_clicked()
    assert len(applied_results) == 1
    assert applied_results[0].status == "PASS"

    created_results = []
    dlg.create_elements_requested.connect(lambda rep: created_results.append(rep))
    dlg._on_create_clicked()
    assert len(created_results) == 1

    dlg.sb_pressure.setValue(18.0)
    assert dlg.params.design_internal_pressure_mpa == 18.0
    assert dlg.preview_widget.report.status in ("PASS", "FAIL")

    dlg.close()


# ==============================================================================
# 8. OFFSHORE HELIDECK SUPPORT NODE DIALOG (S42)
# ==============================================================================

def test_offshore_helideck_support_node_dialog(qapp):
    """Verifies Offshore Helideck Support Node interactive CAD dialog and live preview canvas."""
    params = OffshoreHelideckSupportNodeParameters()
    dlg = OffshoreHelideckSupportNodeDialog(params=params)

    assert dlg.tabs.count() == 3
    assert dlg.sb_box_len.value() == params.cantilever_box_length_mm
    assert dlg.sb_box_w.value() == params.cantilever_box_width_mm
    assert dlg.sb_raker_dia.value() == params.raker_brace_dia_mm
    assert dlg.sb_mtom.value() == params.helicopter_mtom_tonnes

    applied_results = []
    dlg.applied.connect(lambda rep: applied_results.append(rep))
    dlg._on_apply_clicked()
    assert len(applied_results) == 1
    assert applied_results[0].status == "PASS"

    created_results = []
    dlg.create_elements_requested.connect(lambda rep: created_results.append(rep))
    dlg._on_create_clicked()
    assert len(created_results) == 1

    dlg.sb_box_len.setValue(1600.0)
    assert dlg.params.cantilever_box_length_mm == 1600.0
    assert dlg.preview_widget.report.status == "PASS"

    dlg.close()


# ==============================================================================
# 9. VIEWPORT OPENERS, KEYPRESSEVENT SHORTCUTS & CONTEXT MENU
# ==============================================================================

def test_viewport_openers_and_shortcuts_phase55(qapp):
    """Verifies Viewport3D dialog openers, keyboard shortcuts, and context menu actions for Phase 55."""
    viewport = Viewport3D()

    # 1. Dialog Opener Invocations
    dlg1 = viewport.open_subsea_suction_pile_head_dialog()
    assert isinstance(dlg1, SubseaSuctionPileHeadDialog)
    assert hasattr(viewport, "_last_subsea_suction_pile_head_dlg")

    dlg2 = viewport.open_offshore_jacket_pile_sleeve_dialog()
    assert isinstance(dlg2, OffshoreJacketPileSleeveDialog)
    assert hasattr(viewport, "_last_offshore_jacket_pile_sleeve_dlg")

    dlg3 = viewport.open_subsea_pipeline_leak_clamp_dialog()
    assert isinstance(dlg3, SubseaPipelineLeakClampDialog)
    assert hasattr(viewport, "_last_subsea_pipeline_leak_clamp_dlg")

    dlg4 = viewport.open_offshore_helideck_support_node_dialog()
    assert isinstance(dlg4, OffshoreHelideckSupportNodeDialog)
    assert hasattr(viewport, "_last_offshore_helideck_support_node_dlg")

    # 2. KeyPressEvent: Ctrl+Alt+Shift+C (Subsea Suction Pile Head 1052)
    viewport._last_subsea_suction_pile_head_dlg = None
    event1 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_C, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.ShiftModifier)
    viewport.keyPressEvent(event1)
    assert viewport._last_subsea_suction_pile_head_dlg is not None

    # 3. KeyPressEvent: Ctrl+Alt+Shift+D (Offshore Jacket Pile Sleeve S44)
    viewport._last_offshore_jacket_pile_sleeve_dlg = None
    event2 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_D, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.ShiftModifier)
    viewport.keyPressEvent(event2)
    assert viewport._last_offshore_jacket_pile_sleeve_dlg is not None

    # 4. KeyPressEvent: Ctrl+Alt+Shift+E (Subsea Pipeline Leak Clamp 1053)
    viewport._last_subsea_pipeline_leak_clamp_dlg = None
    event3 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_E, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.ShiftModifier)
    viewport.keyPressEvent(event3)
    assert viewport._last_subsea_pipeline_leak_clamp_dlg is not None

    # 5. KeyPressEvent: Ctrl+Alt+Shift+F (Offshore Helideck Support Node S42)
    viewport._last_offshore_helideck_support_node_dlg = None
    event4 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_F, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.ShiftModifier)
    viewport.keyPressEvent(event4)
    assert viewport._last_offshore_helideck_support_node_dlg is not None

    # 6. Context Menu Actions
    menu = viewport.show_context_menu(QPointF(0, 0), exec_menu=False)
    actions = [a.text() for a in menu.actions() if a.text()]
    assert any("Subsea Suction Pile Top Head" in a and "Ctrl+Alt+Shift+C" in a for a in actions)
    assert any("Offshore Wind Jacket Pile Sleeve" in a and "Ctrl+Alt+Shift+D" in a for a in actions)
    assert any("Subsea Pipeline Leak Repair Clamp" in a and "Ctrl+Alt+Shift+E" in a for a in actions)
    assert any("Offshore Helideck Support Node" in a and "Ctrl+Alt+Shift+F" in a for a in actions)


# ==============================================================================
# 10. MAIN WINDOW RIBBON, DISPATCHER & CATALOG DOCK VERIFICATION
# ==============================================================================

def test_main_window_ribbon_and_catalog_phase55(qapp):
    """Verifies MainWindow Ribbon buttons, macro clean dispatcher, keywords, and ComponentsCatalogDock."""
    main_win = MainWindow()

    # 1. Macro clean dispatcher: "1052"
    main_win.viewport._last_subsea_suction_pile_head_dlg = None
    main_win._on_catalog_component_selected("1052")
    assert main_win.viewport._last_subsea_suction_pile_head_dlg is not None

    # 2. Macro clean dispatcher: "jacket_sleeve" / "s44"
    main_win.viewport._last_offshore_jacket_pile_sleeve_dlg = None
    main_win._on_catalog_component_selected("s44")
    assert main_win.viewport._last_offshore_jacket_pile_sleeve_dlg is not None

    # 3. Macro clean dispatcher: "1053"
    main_win.viewport._last_subsea_pipeline_leak_clamp_dlg = None
    main_win._on_catalog_component_selected("1053")
    assert main_win.viewport._last_subsea_pipeline_leak_clamp_dlg is not None

    # 4. Macro clean dispatcher: "helideck_node" / "s42"
    main_win.viewport._last_offshore_helideck_support_node_dlg = None
    main_win._on_catalog_component_selected("s42")
    assert main_win.viewport._last_offshore_helideck_support_node_dlg is not None

    # 5. Fallback keyword matching
    main_win.viewport._last_subsea_suction_pile_head_dlg = None
    main_win._on_catalog_component_selected({"name": "Subsea suction pile top head bulkhead & padeye hub (1052)", "category": "Steel-Specialized"})
    assert main_win.viewport._last_subsea_suction_pile_head_dlg is not None

    main_win.viewport._last_offshore_jacket_pile_sleeve_dlg = None
    main_win._on_catalog_component_selected({"name": "Offshore wind jacket pile sleeve & grout annulus (S44)", "category": "Steel-Specialized"})
    assert main_win.viewport._last_offshore_jacket_pile_sleeve_dlg is not None

    main_win.viewport._last_subsea_pipeline_leak_clamp_dlg = None
    main_win._on_catalog_component_selected({"name": "Subsea pipeline leak repair split-sleeve clamp (1053)", "category": "Steel-Specialized"})
    assert main_win.viewport._last_subsea_pipeline_leak_clamp_dlg is not None

    main_win.viewport._last_offshore_helideck_support_node_dlg = None
    main_win._on_catalog_component_selected({"name": "Offshore helideck support truss node & damper mount (S42)", "category": "Steel-Specialized"})
    assert main_win.viewport._last_offshore_helideck_support_node_dlg is not None

    # 6. Components Catalog Dock Tree Items
    dock = ComponentsCatalogDock()
    found_1052 = False
    found_s44 = False
    found_1053 = False
    found_s42 = False

    for i in range(dock.tree.topLevelItemCount()):
        top_item = dock.tree.topLevelItem(i)
        for j in range(top_item.childCount()):
            child = top_item.child(j)
            name_txt = child.text(0)
            if "1052" in name_txt or "suction pile" in name_txt.lower():
                found_1052 = True
            if "S44" in name_txt or "pile sleeve" in name_txt.lower():
                found_s44 = True
            if "1053" in name_txt or "leak repair" in name_txt.lower():
                found_1053 = True
            if "S42" in name_txt or "helideck support" in name_txt.lower():
                found_s42 = True

    assert found_1052, "1052 Subsea Suction Pile Head not found in catalog dock"
    assert found_s44, "S44 Offshore Jacket Pile Sleeve not found in catalog dock"
    assert found_1053, "1053 Subsea Pipeline Leak Clamp not found in catalog dock"
    assert found_s42, "S42 Offshore Helideck Support Node not found in catalog dock"

    main_win.close()
