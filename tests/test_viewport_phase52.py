"""
tests/test_viewport_phase52.py

Comprehensive Test Suite for Phase 52 Detailing & Viewport Parity:
1. Subsea Pig Receiver Skid & Dual Y-Piece Manifold (Tekla Component 1061 / Ctrl+Alt+Shift+1)
2. Offshore TLP Pontoon-to-Column Ring Diaphragm Joint (Tekla Macro S53 / Ctrl+Alt+Shift+2)
3. Marine Floating WEC Oscillating Water Column Substructure (Tekla Component 1059 / Ctrl+Alt+Shift+3)
4. Offshore Jacket J-Tube Guide Clamp & Bellmouth Node (Tekla Macro S51 / Ctrl+Alt+Shift+4)
"""

import os
import pytest
from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import QApplication

from core.connection_solver import TeklaComponentType

from core.subsea_pig_receiver_skid_engine import (
    SubseaPigReceiverSkidParameters, SubseaPigReceiverSkidReport,
    SubseaPigReceiverSkidEngine, PigTrapReceiverPattern
)
from gui.dialogs.subsea_pig_receiver_skid_dialog import (
    SubseaPigReceiverSkidDialog, SubseaPigReceiverSkidPreviewWidget
)

from core.offshore_tlp_column_pontoon_node_engine import (
    OffshoreTlpColumnPontoonNodeParameters, OffshoreTlpColumnPontoonNodeReport,
    OffshoreTlpColumnPontoonNodeEngine, TlpJointGeometryType
)
from gui.dialogs.offshore_tlp_column_pontoon_node_dialog import (
    OffshoreTlpColumnPontoonNodeDialog, OffshoreTlpColumnPontoonNodePreviewWidget
)

from core.floating_wec_owc_substructure_engine import (
    FloatingWecOwcSubstructureParameters, FloatingWecOwcSubstructureReport,
    FloatingWecOwcSubstructureEngine, OwcChamberPattern
)
from gui.dialogs.floating_wec_owc_substructure_dialog import (
    FloatingWecOwcSubstructureDialog, FloatingWecOwcSubstructurePreviewWidget
)

from core.offshore_jacket_jtube_bellmouth_engine import (
    OffshoreJacketJTubeBellmouthParameters, OffshoreJacketJTubeBellmouthReport,
    OffshoreJacketJTubeBellmouthEngine, JTubeClampArrangement
)
from gui.dialogs.offshore_jacket_jtube_bellmouth_dialog import (
    OffshoreJacketJTubeBellmouthDialog, OffshoreJacketJTubeBellmouthPreviewWidget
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
# 1. SUBSEA PIG RECEIVER SKID ENGINE (1061)
# ==============================================================================

def test_subsea_pig_receiver_skid_engine():
    """Verifies Component 1061 Subsea Pig Receiver Skid mechanics and 3D CAD element generation."""
    assert TeklaComponentType.SUBSEA_PIG_RECEIVER_SKID_1061 == 1061

    params = SubseaPigReceiverSkidParameters(
        receiver_pattern=PigTrapReceiverPattern.HORIZONTAL_DUAL_Y_BYPASS,
        skid_length_mm=8400.0,
        skid_width_mm=4800.0,
        skirt_depth_mm=500.0,
        barrel_od_mm=762.0,
        barrel_wt_mm=32.0,
        nominal_pipe_od_mm=609.6,
        nominal_pipe_wt_mm=25.4,
        y_branch_od_mm=406.4,
        kicker_line_od_mm=219.1,
        design_pressure_mpa=25.0,
    )

    engine = SubseaPigReceiverSkidEngine(params)
    report = engine.calculate()

    assert isinstance(report, SubseaPigReceiverSkidReport)
    assert report.barrel_hoop_stress_mpa > 0.0
    assert report.mudmat_bearing_pressure_kpa > 0.0
    assert report.mudmat_sliding_resistance_kn > 0.0
    assert report.y_piece_stress_mpa > 0.0
    assert report.status == "PASS"
    assert report.overall_utilization <= 1.0

    # 3D CAD Elements Verification (>= 10 solid elements)
    elements = engine.generate_cad_elements((0.0, 0.0, 0.0), params)
    assert len(elements) >= 10
    names = [el.get("name", "") for el in elements]
    assert any("Mudmat" in n for n in names)
    assert any("Barrel" in n for n in names)
    assert any("Reducer" in n for n in names)
    assert any("Closure" in n or "Bandlock" in n for n in names)
    assert any("Manifold" in n or "Y-Piece" in n for n in names)
    assert any("Kicker" in n for n in names)
    assert any("Signaller" in n or "Sensor" in n for n in names)
    assert any("Saddle" in n or "Slider" in n for n in names)
    assert any("Crash Cage" in n or "Cage" in n for n in names)
    assert any("Anode" in n for n in names)


# ==============================================================================
# 2. OFFSHORE TLP COLUMN-TO-PONTOON NODE ENGINE (S53)
# ==============================================================================

def test_offshore_tlp_column_pontoon_node_engine():
    """Verifies Macro S53 Offshore TLP Pontoon-to-Column Ring Diaphragm Joint mechanics and 3D CAD element generation."""
    assert TeklaComponentType.OFFSHORE_TLP_COLUMN_PONTOON_NODE_S53 == 53

    params = OffshoreTlpColumnPontoonNodeParameters(
        joint_geometry=TlpJointGeometryType.ROUNDED_CORNER_CYLINDRICAL_COLUMN,
        column_diameter_mm=16000.0,
        column_shell_thk_mm=45.0,
        pontoon_width_mm=10000.0,
        pontoon_height_mm=8000.0,
        pontoon_shell_thk_mm=35.0,
        ring_diaphragm_spacing_mm=2400.0,
        ring_diaphragm_width_mm=1800.0,
        ring_diaphragm_thk_mm=40.0,
        tendon_doubler_thk_mm=60.0,
        corner_knuckle_radius_mm=1500.0,
        knuckle_thk_mm=65.0,
    )

    engine = OffshoreTlpColumnPontoonNodeEngine(params)
    report = engine.calculate()

    assert isinstance(report, OffshoreTlpColumnPontoonNodeReport)
    assert report.column_hydrostatic_hoop_stress_mpa > 0.0
    assert report.pontoon_bending_stress_mpa > 0.0
    assert report.ring_diaphragm_stress_mpa > 0.0
    assert report.tendon_doubler_punching_stress_mpa > 0.0
    assert report.bulkhead_plate_stress_mpa > 0.0
    assert report.status == "PASS"
    assert report.overall_utilization <= 1.0

    # 3D CAD Elements Verification (>= 10 solid elements)
    elements = engine.generate_cad_elements((0.0, 0.0, 0.0), params)
    assert len(elements) >= 10
    names = [el.get("name", "") for el in elements]
    assert any("Column" in n for n in names)
    assert any("Pontoon" in n for n in names)
    assert any("Ring Diaphragm" in n for n in names)
    assert any("Bulkhead" in n for n in names)
    assert any("Doubler" in n for n in names)
    assert any("Knuckle" in n for n in names)
    assert any("Bracket" in n or "Web" in n for n in names)
    assert any("Stringer" in n for n in names)
    assert any("Manway" in n or "Manhole" in n for n in names)
    assert any("Tendon Porch" in n or "Porch" in n for n in names)
    assert any("Anode" in n for n in names)


# ==============================================================================
# 3. MARINE FLOATING WEC OWC SUBSTRUCTURE ENGINE (1059)
# ==============================================================================

def test_floating_wec_owc_substructure_engine():
    """Verifies Component 1059 Floating WEC OWC Substructure mechanics and 3D CAD element generation."""
    assert TeklaComponentType.FLOATING_WEC_OWC_SUBSTRUCTURE_1059 == 1059

    params = FloatingWecOwcSubstructureParameters(
        chamber_type=OwcChamberPattern.ASYMMETRIC_FORWARD_FACING_LIP,
        chamber_length_mm=12000.0,
        chamber_width_mm=10000.0,
        chamber_height_mm=16000.0,
        wall_thk_mm=400.0,
        submerged_lip_depth_mm=4500.0,
        duct_diameter_mm=1800.0,
        outrigger_length_mm=22000.0,
        outrigger_width_mm=5000.0,
        max_internal_air_pressure_kpa=85.0,
        rated_pneumatic_power_kw=750.0,
    )

    engine = FloatingWecOwcSubstructureEngine(params)
    report = engine.calculate()

    assert isinstance(report, FloatingWecOwcSubstructureReport)
    assert report.chamber_wall_bending_stress_mpa > 0.0
    assert report.duct_air_velocity_m_s > 0.0
    assert report.buoyancy_reserve_ratio >= 1.2
    assert report.submerged_lip_bending_stress_mpa > 0.0
    assert report.mooring_tension_kn > 0.0
    assert report.status == "PASS"
    assert report.overall_utilization <= 1.0

    # 3D CAD Elements Verification (>= 10 solid elements)
    elements = engine.generate_cad_elements((0.0, 0.0, 0.0), params)
    assert len(elements) >= 10
    names = [el.get("name", "") for el in elements]
    assert any("Chamber" in n for n in names)
    assert any("Skirt" in n or "Lip" in n for n in names)
    assert any("Plenum" in n or "Nozzle" in n for n in names)
    assert any("Turbine" in n or "Flange" in n for n in names)
    assert any("Outrigger" in n or "Pontoon" in n for n in names)
    assert any("Buoyancy" in n or "EPS" in n or "Foam" in n for n in names)
    assert any("Fairlead" in n for n in names)
    assert any("Baffle" in n for n in names)
    assert any("Walkway" in n or "Handrail" in n or "Deck" in n for n in names)
    assert any("Anode" in n for n in names)


# ==============================================================================
# 4. OFFSHORE JACKET J-TUBE & BELLMOUTH NODE ENGINE (S51)
# ==============================================================================

def test_offshore_jacket_jtube_bellmouth_engine():
    """Verifies Macro S51 Offshore Jacket J-Tube & Bellmouth Node mechanics and 3D CAD element generation."""
    assert TeklaComponentType.OFFSHORE_JACKET_JTUBE_BELLMOUTH_S51 == 51

    params = OffshoreJacketJTubeBellmouthParameters(
        clamp_type=JTubeClampArrangement.SPLIT_COLLAR_BAND_WITH_NEOPRENE,
        jtube_od_mm=508.0,
        jtube_wt_mm=22.2,
        jtube_bend_radius_mm=3500.0,
        bellmouth_exit_dia_mm=950.0,
        clamp_count=4,
        clamp_collar_width_mm=600.0,
        clamp_collar_thk_mm=40.0,
        neoprene_sleeve_thk_mm=25.0,
        bolt_preload_kn=550.0,
        cable_pull_in_tension_kn=450.0,
        jacket_leg_od_mm=2200.0,
    )

    engine = OffshoreJacketJTubeBellmouthEngine(params)
    report = engine.calculate()

    assert isinstance(report, OffshoreJacketJTubeBellmouthReport)
    assert report.jtube_bending_stress_mpa > 0.0
    assert report.jtube_ovalization_pct <= 3.0
    assert report.bellmouth_hoop_stress_mpa > 0.0
    assert report.clamp_bolt_stress_mpa > 0.0
    assert report.clamp_frictional_slip_capacity_kn > 0.0
    assert report.status == "PASS"
    assert report.overall_utilization <= 1.0

    # 3D CAD Elements Verification (>= 10 solid elements)
    elements = engine.generate_cad_elements((0.0, 0.0, 0.0), params)
    assert len(elements) >= 10
    names = [el.get("name", "") for el in elements]
    assert any("J-Tube" in n for n in names)
    assert any("Bellmouth" in n for n in names)
    assert any("Clamp" in n for n in names)
    assert any("Neoprene" in n for n in names)
    assert any("Stud" in n or "Bolt" in n for n in names)
    assert any("Centralizer" in n for n in names)
    assert any("Wrapper" in n or "Doubler" in n or "Pad" in n for n in names)
    assert any("Shear Pin" in n or "Key" in n for n in names)
    assert any("Jumper" in n or "Bonding" in n for n in names)
    assert any("Standoff" in n or "Gusset" in n for n in names)
    assert any("Anode" in n for n in names)


# ==============================================================================
# 5. SUBSEA PIG RECEIVER SKID DIALOG
# ==============================================================================

def test_subsea_pig_receiver_skid_dialog(qapp):
    """Verifies SubseaPigReceiverSkidDialog tabs, inputs, preview rendering and signals."""
    dlg = SubseaPigReceiverSkidDialog()
    assert dlg.tabs.count() >= 3

    # Preview canvas
    preview = dlg.preview_widget
    assert isinstance(preview, SubseaPigReceiverSkidPreviewWidget)
    preview.repaint()

    # Signals
    emitted = []
    dlg.pig_receiver_applied.connect(lambda p: emitted.append("pig_receiver_applied"))
    dlg.receiver_applied.connect(lambda p: emitted.append("receiver_applied"))
    dlg.applied.connect(lambda p: emitted.append("applied"))
    dlg.create_elements_requested.connect(lambda p: emitted.append("create_elements_requested"))

    dlg._apply()
    assert "pig_receiver_applied" in emitted
    assert "receiver_applied" in emitted
    assert "applied" in emitted

    dlg._create_3d()
    assert "create_elements_requested" in emitted
    dlg.close()


# ==============================================================================
# 6. OFFSHORE TLP COLUMN-TO-PONTOON NODE DIALOG
# ==============================================================================

def test_offshore_tlp_column_pontoon_node_dialog(qapp):
    """Verifies OffshoreTlpColumnPontoonNodeDialog tabs, inputs, preview rendering and signals."""
    dlg = OffshoreTlpColumnPontoonNodeDialog()
    assert dlg.tabs.count() >= 3

    # Preview canvas
    preview = dlg.preview_widget
    assert isinstance(preview, OffshoreTlpColumnPontoonNodePreviewWidget)
    preview.repaint()

    # Signals
    emitted = []
    dlg.tlp_joint_applied.connect(lambda p: emitted.append("tlp_joint_applied"))
    dlg.column_pontoon_applied.connect(lambda p: emitted.append("column_pontoon_applied"))
    dlg.applied.connect(lambda p: emitted.append("applied"))
    dlg.create_elements_requested.connect(lambda p: emitted.append("create_elements_requested"))

    dlg._apply()
    assert "tlp_joint_applied" in emitted
    assert "column_pontoon_applied" in emitted
    assert "applied" in emitted

    dlg._create_3d()
    assert "create_elements_requested" in emitted
    dlg.close()


# ==============================================================================
# 7. FLOATING WEC OWC SUBSTRUCTURE DIALOG
# ==============================================================================

def test_floating_wec_owc_substructure_dialog(qapp):
    """Verifies FloatingWecOwcSubstructureDialog tabs, inputs, preview rendering and signals."""
    dlg = FloatingWecOwcSubstructureDialog()
    assert dlg.tabs.count() >= 3

    # Preview canvas
    preview = dlg.preview_widget
    assert isinstance(preview, FloatingWecOwcSubstructurePreviewWidget)
    preview.repaint()

    # Signals
    emitted = []
    dlg.wec_applied.connect(lambda p: emitted.append("wec_applied"))
    dlg.owc_applied.connect(lambda p: emitted.append("owc_applied"))
    dlg.applied.connect(lambda p: emitted.append("applied"))
    dlg.create_elements_requested.connect(lambda p: emitted.append("create_elements_requested"))

    dlg._apply()
    assert "wec_applied" in emitted
    assert "owc_applied" in emitted
    assert "applied" in emitted

    dlg._create_3d()
    assert "create_elements_requested" in emitted
    dlg.close()


# ==============================================================================
# 8. OFFSHORE JACKET J-TUBE & BELLMOUTH NODE DIALOG
# ==============================================================================

def test_offshore_jacket_jtube_bellmouth_dialog(qapp):
    """Verifies OffshoreJacketJTubeBellmouthDialog tabs, inputs, preview rendering and signals."""
    dlg = OffshoreJacketJTubeBellmouthDialog()
    assert dlg.tabs.count() >= 3

    # Preview canvas
    preview = dlg.preview_widget
    assert isinstance(preview, OffshoreJacketJTubeBellmouthPreviewWidget)
    preview.repaint()

    # Signals
    emitted = []
    dlg.jtube_applied.connect(lambda p: emitted.append("jtube_applied"))
    dlg.bellmouth_applied.connect(lambda p: emitted.append("bellmouth_applied"))
    dlg.applied.connect(lambda p: emitted.append("applied"))
    dlg.create_elements_requested.connect(lambda p: emitted.append("create_elements_requested"))

    dlg._apply()
    assert "jtube_applied" in emitted
    assert "bellmouth_applied" in emitted
    assert "applied" in emitted

    dlg._create_3d()
    assert "create_elements_requested" in emitted
    dlg.close()


# ==============================================================================
# 9. VIEWPORT SHORTCUTS & ACTIONS VERIFICATION
# ==============================================================================

def test_viewport_shortcuts_and_actions_phase52(qapp):
    """Verifies keyboard shortcuts (Ctrl+Alt+Shift+1..4) and dialog openers in Viewport3D."""
    viewport = Viewport3D()

    # 1. Dialog Opener Invocations
    dlg1 = viewport.open_subsea_pig_receiver_skid_dialog()
    assert isinstance(dlg1, SubseaPigReceiverSkidDialog)
    assert hasattr(viewport, "_last_subsea_pig_receiver_skid_dlg")

    dlg2 = viewport.open_offshore_tlp_column_pontoon_node_dialog()
    assert isinstance(dlg2, OffshoreTlpColumnPontoonNodeDialog)
    assert hasattr(viewport, "_last_offshore_tlp_column_pontoon_node_dlg")

    dlg3 = viewport.open_floating_wec_owc_substructure_dialog()
    assert isinstance(dlg3, FloatingWecOwcSubstructureDialog)
    assert hasattr(viewport, "_last_floating_wec_owc_substructure_dlg")

    dlg4 = viewport.open_offshore_jacket_jtube_bellmouth_dialog()
    assert isinstance(dlg4, OffshoreJacketJTubeBellmouthDialog)
    assert hasattr(viewport, "_last_offshore_jacket_jtube_bellmouth_dlg")

    # 2. KeyPressEvent: Ctrl+Alt+Shift+1 (Subsea Pig Receiver Skid 1061)
    viewport._last_subsea_pig_receiver_skid_dlg = None
    event1 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_1, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.ShiftModifier)
    viewport.keyPressEvent(event1)
    assert viewport._last_subsea_pig_receiver_skid_dlg is not None

    # 3. KeyPressEvent: Ctrl+Alt+Shift+2 (Offshore TLP Pontoon-Column Node S53)
    viewport._last_offshore_tlp_column_pontoon_node_dlg = None
    event2 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_2, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.ShiftModifier)
    viewport.keyPressEvent(event2)
    assert viewport._last_offshore_tlp_column_pontoon_node_dlg is not None

    # 4. KeyPressEvent: Ctrl+Alt+Shift+3 (Floating WEC OWC Substructure 1059)
    viewport._last_floating_wec_owc_substructure_dlg = None
    event3 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_3, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.ShiftModifier)
    viewport.keyPressEvent(event3)
    assert viewport._last_floating_wec_owc_substructure_dlg is not None

    # 5. KeyPressEvent: Ctrl+Alt+Shift+4 (Offshore Jacket J-Tube Bellmouth S51)
    viewport._last_offshore_jacket_jtube_bellmouth_dlg = None
    event4 = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_4, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.ShiftModifier)
    viewport.keyPressEvent(event4)
    assert viewport._last_offshore_jacket_jtube_bellmouth_dlg is not None

    # 6. Context Menu Actions
    menu = viewport.show_context_menu(QPointF(0, 0), exec_menu=False)
    actions = [a.text() for a in menu.actions() if a.text()]
    assert any("Subsea Pig Receiver Skid" in a and "Ctrl+Alt+Shift+1" in a for a in actions)
    assert any("Offshore TLP Pontoon-Column Node" in a and "Ctrl+Alt+Shift+2" in a for a in actions)
    assert any("Floating WEC OWC Substructure" in a and "Ctrl+Alt+Shift+3" in a for a in actions)
    assert any("Offshore Jacket J-Tube Bellmouth" in a and "Ctrl+Alt+Shift+4" in a for a in actions)


# ==============================================================================
# 10. MAIN WINDOW RIBBON, DISPATCHER & CATALOG DOCK VERIFICATION
# ==============================================================================

def test_main_window_ribbon_and_catalog_phase52(qapp):
    """Verifies MainWindow Ribbon buttons, macro clean dispatcher, keywords, and ComponentsCatalogDock."""
    main_win = MainWindow()

    # 1. Macro clean dispatcher: "1061"
    main_win.viewport._last_subsea_pig_receiver_skid_dlg = None
    main_win._on_catalog_component_selected("1061")
    assert main_win.viewport._last_subsea_pig_receiver_skid_dlg is not None

    # 2. Macro clean dispatcher: "tlp_node"
    main_win.viewport._last_offshore_tlp_column_pontoon_node_dlg = None
    main_win._on_catalog_component_selected("tlp_node")
    assert main_win.viewport._last_offshore_tlp_column_pontoon_node_dlg is not None

    # 3. Macro clean dispatcher: "1059"
    main_win.viewport._last_floating_wec_owc_substructure_dlg = None
    main_win._on_catalog_component_selected("1059")
    assert main_win.viewport._last_floating_wec_owc_substructure_dlg is not None

    # 4. Macro clean dispatcher: "51" / "s51"
    main_win.viewport._last_offshore_jacket_jtube_bellmouth_dlg = None
    main_win._on_catalog_component_selected("s51")
    assert main_win.viewport._last_offshore_jacket_jtube_bellmouth_dlg is not None

    # 5. Fallback keyword matching
    main_win.viewport._last_subsea_pig_receiver_skid_dlg = None
    main_win._on_catalog_component_selected({"name": "Subsea pig receiver skid & dual Y-piece manifold (1061)", "category": "Steel-Specialized"})
    assert main_win.viewport._last_subsea_pig_receiver_skid_dlg is not None

    main_win.viewport._last_offshore_tlp_column_pontoon_node_dlg = None
    main_win._on_catalog_component_selected({"name": "Offshore TLP pontoon-to-column ring diaphragm node (S53)", "category": "Steel-Specialized"})
    assert main_win.viewport._last_offshore_tlp_column_pontoon_node_dlg is not None

    main_win.viewport._last_floating_wec_owc_substructure_dlg = None
    main_win._on_catalog_component_selected({"name": "Marine floating WEC oscillating water column substructure (1059)", "category": "Steel-Specialized"})
    assert main_win.viewport._last_floating_wec_owc_substructure_dlg is not None

    main_win.viewport._last_offshore_jacket_jtube_bellmouth_dlg = None
    main_win._on_catalog_component_selected({"name": "Offshore jacket J-tube guide clamp & bellmouth node (S51)", "category": "Steel-Specialized"})
    assert main_win.viewport._last_offshore_jacket_jtube_bellmouth_dlg is not None

    # 6. Components Catalog Dock Tree Items
    dock = ComponentsCatalogDock()
    found_1061 = False
    found_s53 = False
    found_1059 = False
    found_s51 = False

    for i in range(dock.tree.topLevelItemCount()):
        top_item = dock.tree.topLevelItem(i)
        for j in range(top_item.childCount()):
            child = top_item.child(j)
            name_txt = child.text(0)
            if "1061" in name_txt or "pig receiver" in name_txt.lower():
                found_1061 = True
            if "S53" in name_txt or "tlp pontoon" in name_txt.lower():
                found_s53 = True
            if "1059" in name_txt or "floating wec" in name_txt.lower():
                found_1059 = True
            if "S51" in name_txt or "j-tube" in name_txt.lower():
                found_s51 = True

    assert found_1061, "1061 Subsea Pig Receiver Skid not found in catalog dock"
    assert found_s53, "S53 Offshore TLP Column Pontoon Node not found in catalog dock"
    assert found_1059, "1059 Floating WEC OWC Substructure not found in catalog dock"
    assert found_s51, "S51 Offshore Jacket J-Tube Bellmouth not found in catalog dock"

    main_win.close()
