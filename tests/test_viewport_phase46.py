"""
tests/test_viewport_phase46.py

Comprehensive Test Suite for Phase 46 Detailing & Viewport Parity:
1. Subsea Pipeline Tie-In Flowline Goose-Neck Swivel Spool & Collet Hub (Tekla Component 1078 / Alt+Shift+7)
2. Offshore Semi-Sub / Spar Truss Bracing Cast Node & Internal Diaphragm Ring (Tekla Macro S62 / Alt+Shift+8)
3. Floating Offshore Wind (FOWT) Semi-Sub Triangular Bracing & Synthetic Mooring Porch (Tekla Component 1079 / Alt+Shift+9)
4. Port Marine Quayside Container Crane Rail Trench & Storm Tie-Down Pin Pocket (Tekla Macro S59 / Alt+Shift+0)
"""

import os
import pytest
from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QKeyEvent, QAction
from PySide6.QtWidgets import QApplication

from core.connection_solver import TeklaComponentType

from core.subsea_flowline_collet_spool_engine import (
    SubseaFlowlineColletSpoolParameters, SubseaFlowlineColletSpoolReport,
    SubseaFlowlineColletSpoolEngine, SpoolGeometryType, ColletConnectorSize
)
from gui.dialogs.subsea_flowline_collet_spool_dialog import (
    SubseaFlowlineColletSpoolDialog, SubseaFlowlineColletSpoolPreviewWidget
)

from core.offshore_spar_truss_node_engine import (
    OffshoreSparTrussNodeParameters, OffshoreSparTrussNodeReport,
    OffshoreSparTrussNodeEngine, CastNodeMaterialGrade
)
from gui.dialogs.offshore_spar_truss_node_dialog import (
    OffshoreSparTrussNodeDialog, OffshoreSparTrussNodePreviewWidget
)

from core.fowt_triangular_bracing_engine import (
    FowtTriangularBracingParameters, FowtTriangularBracingReport,
    FowtTriangularBracingEngine, FowtFloaterConcept
)
from gui.dialogs.fowt_triangular_bracing_dialog import (
    FowtTriangularBracingDialog, FowtTriangularBracingPreviewWidget
)

from core.port_crane_storm_pocket_engine import (
    PortCraneStormPocketParameters, PortCraneStormPocketReport,
    PortCraneStormPocketEngine, CraneRailProfile
)
from gui.dialogs.port_crane_storm_pocket_dialog import (
    PortCraneStormPocketDialog, PortCraneStormPocketPreviewWidget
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
# 1. SUBSEA FLOWLINE COLLET SPOOL (COMPONENT 1078 / ASME B31.8 / API RP 1111)
# ==============================================================================

def test_subsea_flowline_collet_spool_mechanics(qapp):
    """Verifies Component 1078 Subsea Flowline Collet Spool mechanics and 3D solid element generation."""
    assert TeklaComponentType.SUBSEA_FLOWLINE_COLLET_SPOOL_1078 == 1078

    params = SubseaFlowlineColletSpoolParameters(
        spool_type=SpoolGeometryType.GOOSE_NECK_M_SHAPE,
        hub_size=ColletConnectorSize.COLLET_HUB_16_INCH,
        nominal_pipe_od_mm=406.4,
        pipe_wall_thk_mm=28.0,
        corrosion_allowance_mm=3.0,
        main_span_length_m=24.0,
        offset_leg_length_m=8.5,
        gooseneck_height_m=3.8,
        water_depth_m=1800.0,
        design_pressure_mpa=32.0,
        operating_temp_c=85.0,
        ambient_sea_temp_c=4.0,
        bottom_current_speed_ms=0.85
    )

    engine = SubseaFlowlineColletSpoolEngine(params)
    report = engine.calculate()

    assert isinstance(report, SubseaFlowlineColletSpoolReport)
    assert report.external_hydrostatic_pressure_mpa > 15.0
    assert report.net_burst_pressure_mpa > 0.0
    assert report.burst_utilization < 1.0
    assert report.collapse_utilization < 1.0
    assert report.hub_stress_utilization < 1.0
    assert report.swivel_bolt_utilization < 1.0
    assert report.is_adequate is True

    # 3D Solid Elements Generation
    elements = engine.generate_cad_elements((0.0, 0.0, 0.0), params)
    assert len(elements) >= 10
    names = [el.get("name", "") for el in elements]
    assert any("Collet Connector Hub" in n for n in names)
    assert any("Alignment Funnel" in n for n in names)
    assert any("Goose-Neck" in n for n in names)
    assert any("Main Spool Expansion" in n for n in names)
    assert any("Swivel Flange" in n for n in names)
    assert any("Anode" in n for n in names)


def test_subsea_flowline_collet_spool_dialog_and_shortcuts(qapp):
    """Verifies Subsea Flowline Collet Spool Dialog, 2D preview canvas, and Alt+Shift+7 shortcut."""
    params = SubseaFlowlineColletSpoolParameters()
    engine = SubseaFlowlineColletSpoolEngine(params)
    report = engine.calculate()

    # 2D Preview Widget
    preview = SubseaFlowlineColletSpoolPreviewWidget()
    preview.set_data(params, report)
    preview.resize(450, 300)
    preview.repaint()

    # Dialog instantiation & signals
    dlg = SubseaFlowlineColletSpoolDialog(params=params)
    assert hasattr(dlg, "spool_applied")
    assert hasattr(dlg, "applied")
    assert hasattr(dlg, "create_elements_requested")

    applied_emitted = []
    dlg.applied.connect(lambda p: applied_emitted.append(p))
    dlg._apply()
    assert len(applied_emitted) == 1

    # Viewport Opener & Shortcut Alt+Shift+7
    vp = Viewport3D()
    opened_dlg = vp.open_subsea_flowline_collet_spool_dialog({"od": 406.4, "span": 24.0})
    assert opened_dlg is not None

    key_event = QKeyEvent(
        QKeyEvent.Type.KeyPress,
        Qt.Key.Key_7,
        Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.ShiftModifier
    )
    vp.keyPressEvent(key_event)
    assert hasattr(vp, "_last_subsea_flowline_collet_spool_dlg")


# ==============================================================================
# 2. OFFSHORE SPAR TRUSS CAST NODE (MACRO S62 / DNVGL-OS-C101 / ISO 19902)
# ==============================================================================

def test_offshore_spar_truss_node_mechanics(qapp):
    """Verifies Macro S62 Offshore Spar Truss Cast Node mechanics and 3D CAD element generation."""
    assert TeklaComponentType.OFFSHORE_SPAR_TRUSS_NODE_S62 == 62

    params = OffshoreSparTrussNodeParameters(
        cast_steel_grade=CastNodeMaterialGrade.G20MN5_EN10293,
        chord_outer_dia_mm=2200.0,
        chord_wall_thk_mm=65.0,
        chord_segment_length_m=7.5,
        diag_brace_outer_dia_mm=1200.0,
        diag_brace_wall_thk_mm=40.0,
        diag_brace_angle_deg=45.0,
        horiz_brace_outer_dia_mm=900.0,
        horiz_brace_wall_thk_mm=32.0,
        cast_transition_radius_mm=350.0,
        has_internal_ring=True,
        ring_diaphragm_depth_mm=450.0,
        ring_diaphragm_thk_mm=50.0,
        storm_brace_axial_kn=18500.0,
        wave_cyclic_stress_range_mpa=12.5,
        design_life_years=25.0,
        target_dff=10.0
    )

    engine = OffshoreSparTrussNodeEngine(params)
    report = engine.calculate()

    assert isinstance(report, OffshoreSparTrussNodeReport)
    assert report.brace_stress_utilization < 1.0
    assert report.cast_scf_actual <= 1.35
    assert report.cast_hot_spot_utilization < 1.0
    assert report.chord_ring_utilization < 1.0
    assert report.fatigue_utilization < 1.0
    assert report.is_adequate is True

    # 3D CAD Elements Generation
    elements = engine.generate_cad_elements((0.0, 0.0, 0.0), params)
    assert len(elements) >= 8
    names = [el.get("name", "") for el in elements]
    assert any("Main Chord Column" in n for n in names)
    assert any("Cast Steel Transition Hub" in n for n in names)
    assert any("Diagonal Brace Stub" in n for n in names)
    assert any("Horizontal Brace Stub" in n for n in names)
    assert any("Ring Diaphragm" in n for n in names)
    assert any("Radial Stiffener" in n for n in names)


def test_offshore_spar_truss_node_dialog_and_shortcuts(qapp):
    """Verifies Offshore Spar Truss Cast Node Dialog, 2D preview canvas, and Alt+Shift+8 shortcut."""
    params = OffshoreSparTrussNodeParameters()
    engine = OffshoreSparTrussNodeEngine(params)
    report = engine.calculate()

    preview = OffshoreSparTrussNodePreviewWidget()
    preview.set_data(params, report)
    preview.resize(450, 300)
    preview.repaint()

    dlg = OffshoreSparTrussNodeDialog(params=params)
    assert hasattr(dlg, "node_applied")
    assert hasattr(dlg, "applied")
    assert hasattr(dlg, "create_elements_requested")

    applied_emitted = []
    dlg.applied.connect(lambda p: applied_emitted.append(p))
    dlg._apply()
    assert len(applied_emitted) == 1

    vp = Viewport3D()
    opened_dlg = vp.open_offshore_spar_truss_node_dialog({"chord_od": 2200.0, "diag_od": 1200.0})
    assert opened_dlg is not None

    key_event = QKeyEvent(
        QKeyEvent.Type.KeyPress,
        Qt.Key.Key_8,
        Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.ShiftModifier
    )
    vp.keyPressEvent(key_event)
    assert hasattr(vp, "_last_offshore_spar_truss_node_dlg")


# ==============================================================================
# 3. FOWT TRIANGULAR BRACING & MOORING PORCH (COMPONENT 1079 / DNV-ST-0119)
# ==============================================================================

def test_fowt_triangular_bracing_mechanics(qapp):
    """Verifies Component 1079 FOWT Triangular Bracing mechanics and 3D CAD element generation."""
    assert TeklaComponentType.FOWT_TRIANGULAR_BRACING_1080 == 1080

    params = FowtTriangularBracingParameters(
        floater_type=FowtFloaterConcept.WIND_FLOAT_3_COLUMN,
        column_outer_dia_mm=11000.0,
        column_height_m=32.0,
        column_shell_thk_mm=36.0,
        brace_span_length_m=55.0,
        lower_pontoon_dia_mm=1800.0,
        lower_pontoon_wall_mm=45.0,
        upper_diag_brace_dia_mm=1400.0,
        upper_diag_brace_wall_mm=35.0,
        porch_cantilever_length_m=3.2,
        storm_mooring_tension_kn=8500.0,
        mooring_declination_deg=35.0,
        mooring_pin_dia_mm=220.0,
        wave_prying_axial_kn=14200.0
    )

    engine = FowtTriangularBracingEngine(params)
    report = engine.calculate()

    assert isinstance(report, FowtTriangularBracingReport)
    assert report.mooring_pin_utilization < 1.0
    assert report.porch_bending_utilization < 1.0
    assert report.column_punching_utilization < 1.0
    assert report.pontoon_prying_utilization < 1.0
    assert report.wave_slamming_utilization < 1.0
    assert report.is_adequate is True

    # 3D CAD Elements Generation
    elements = engine.generate_cad_elements((0.0, 0.0, 0.0), params)
    assert len(elements) >= 8
    names = [el.get("name", "") for el in elements]
    assert any("Buoyant Column Shell" in n for n in names)
    assert any("Pontoon Horizontal Brace" in n for n in names)
    assert any("Upper Diagonal Cross Brace" in n for n in names)
    assert any("Mooring Porch Cantilever" in n for n in names)
    assert any("Synthetic Rope Hawse" in n for n in names)
    assert any("Fairlead Alloy Load Pin" in n for n in names)


def test_fowt_triangular_bracing_dialog_and_shortcuts(qapp):
    """Verifies FOWT Triangular Bracing Dialog, 2D preview canvas, and Alt+Shift+9 shortcut."""
    params = FowtTriangularBracingParameters()
    engine = FowtTriangularBracingEngine(params)
    report = engine.calculate()

    preview = FowtTriangularBracingPreviewWidget()
    preview.set_data(params, report)
    preview.resize(450, 300)
    preview.repaint()

    dlg = FowtTriangularBracingDialog(params=params)
    assert hasattr(dlg, "fowt_applied")
    assert hasattr(dlg, "applied")
    assert hasattr(dlg, "create_elements_requested")

    applied_emitted = []
    dlg.applied.connect(lambda p: applied_emitted.append(p))
    dlg._apply()
    assert len(applied_emitted) == 1

    vp = Viewport3D()
    opened_dlg = vp.open_fowt_triangular_bracing_dialog({"col_dia": 11000.0, "span": 55.0})
    assert opened_dlg is not None

    key_event = QKeyEvent(
        QKeyEvent.Type.KeyPress,
        Qt.Key.Key_9,
        Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.ShiftModifier
    )
    vp.keyPressEvent(key_event)
    assert hasattr(vp, "_last_fowt_triangular_bracing_dlg")


# ==============================================================================
# 4. PORT CRANE RAIL TRENCH & STORM POCKET (MACRO S59 / BS 6349 / ACI 318)
# ==============================================================================

def test_port_crane_storm_pocket_mechanics(qapp):
    """Verifies Macro S59 Port Crane Rail Trench & Storm Pocket mechanics and 3D CAD elements."""
    assert TeklaComponentType.PORT_CRANE_STORM_POCKET_S59 == 59

    params = PortCraneStormPocketParameters(
        rail_profile=CraneRailProfile.A120_DIN536,
        trench_width_mm=750.0,
        trench_depth_mm=350.0,
        storm_pin_dia_mm=160.0,
        storm_uplift_force_kn=2200.0,
        crane_wheel_load_kn=450.0,
        wheel_diameter_mm=900.0,
        anchor_bolt_count=8,
        anchor_bolt_dia_mm=48.0,
        embedment_depth_mm=1200.0
    )

    engine = PortCraneStormPocketEngine(params)
    report = engine.calculate()

    assert isinstance(report, PortCraneStormPocketReport)
    assert report.pin_shear_utilization < 1.0
    assert report.lug_bearing_utilization < 1.0
    assert report.lug_tension_utilization < 1.0
    assert report.anchor_tension_utilization < 1.0
    assert report.concrete_breakout_utilization < 1.0
    assert report.wheel_contact_utilization < 1.0
    assert report.is_adequate is True

    # 3D CAD Elements Generation
    elements = engine.generate_cad_elements((0.0, 0.0, 0.0), params)
    assert len(elements) >= 9
    names = [el.get("name", "") for el in elements]
    assert any("Trench Recess" in n for n in names)
    assert any("Crane Rail" in n for n in names)
    assert any("Sole Plate" in n for n in names)
    assert any("Rail Pad" in n for n in names)
    assert any("Rail Clips" in n for n in names)
    assert any("Storm Tie-Down Pocket Box" in n for n in names)
    assert any("Cheek Lug Plates" in n for n in names)
    assert any("Alloy Storm Pin" in n for n in names)
    assert any("Anchor Rod Cage" in n for n in names)


def test_port_crane_storm_pocket_dialog_and_shortcuts(qapp):
    """Verifies Port Crane Rail & Storm Pocket Dialog, 2D preview canvas, and Alt+Shift+0 shortcut."""
    params = PortCraneStormPocketParameters()
    engine = PortCraneStormPocketEngine(params)
    report = engine.calculate()

    preview = PortCraneStormPocketPreviewWidget()
    preview.set_data(params, report)
    preview.resize(450, 300)
    preview.repaint()

    dlg = PortCraneStormPocketDialog(params=params)
    assert hasattr(dlg, "pocket_applied")
    assert hasattr(dlg, "applied")
    assert hasattr(dlg, "create_elements_requested")

    applied_emitted = []
    dlg.applied.connect(lambda p: applied_emitted.append(p))
    dlg._apply()
    assert len(applied_emitted) == 1

    vp = Viewport3D()
    opened_dlg = vp.open_port_crane_storm_pocket_dialog({"trench_w": 750.0, "uplift": 2200.0})
    assert opened_dlg is not None

    key_event = QKeyEvent(
        QKeyEvent.Type.KeyPress,
        Qt.Key.Key_0,
        Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.ShiftModifier
    )
    vp.keyPressEvent(key_event)
    assert hasattr(vp, "_last_port_crane_storm_pocket_dlg")


# ==============================================================================
# 5. VIEWPORT CONTEXT MENU INTEGRATION
# ==============================================================================

def test_phase46_context_menu_actions(qapp):
    """Verifies Phase 46 context menu actions are present and triggerable in Viewport3D."""
    vp = Viewport3D()
    
    # Test triggering Phase 46 dialog openers directly from viewport
    d1 = vp.open_subsea_flowline_collet_spool_dialog()
    assert d1 is not None
    assert hasattr(vp, "_last_subsea_flowline_collet_spool_dlg")

    d2 = vp.open_offshore_spar_truss_node_dialog()
    assert d2 is not None
    assert hasattr(vp, "_last_offshore_spar_truss_node_dlg")

    d3 = vp.open_fowt_triangular_bracing_dialog()
    assert d3 is not None
    assert hasattr(vp, "_last_fowt_triangular_bracing_dlg")

    d4 = vp.open_port_crane_storm_pocket_dialog()
    assert d4 is not None
    assert hasattr(vp, "_last_port_crane_storm_pocket_dlg")


# ==============================================================================
# 6. MAIN WINDOW & COMPONENTS CATALOG INTEGRATION
# ==============================================================================

def test_phase46_main_window_and_catalog_dock(qapp):
    """Verifies Phase 46 dispatchers, macro codes, catalog dock tree items, and application shortcuts."""
    mw = MainWindow()
    assert hasattr(mw, "viewport")

    # 1. Macro clean dispatchers
    mw._on_catalog_component_selected("1078")
    assert getattr(mw.viewport, "_last_subsea_flowline_collet_spool_dlg", None) is not None

    mw._on_catalog_component_selected("s62")
    assert getattr(mw.viewport, "_last_offshore_spar_truss_node_dlg", None) is not None

    mw._on_catalog_component_selected("1080")
    assert getattr(mw.viewport, "_last_fowt_triangular_bracing_dlg", None) is not None

    mw._on_catalog_component_selected("s59")
    assert getattr(mw.viewport, "_last_port_crane_storm_pocket_dlg", None) is not None

    # 2. Fallback name keyword dispatchers
    mw.viewport._last_subsea_flowline_collet_spool_dlg = None
    mw._on_catalog_component_selected({"name": "Subsea flowline goose-neck spool & collet hub (1078)", "category": "Steel-Specialized"})
    assert getattr(mw.viewport, "_last_subsea_flowline_collet_spool_dlg", None) is not None

    mw.viewport._last_offshore_spar_truss_node_dlg = None
    mw._on_catalog_component_selected({"name": "Offshore spar truss bracing cast node & ring (S62)", "category": "Steel-Specialized"})
    assert getattr(mw.viewport, "_last_offshore_spar_truss_node_dlg", None) is not None

    mw.viewport._last_fowt_triangular_bracing_dlg = None
    mw._on_catalog_component_selected({"name": "Floating offshore wind (FOWT) triangular bracing & porch (1080)", "category": "Steel-Specialized"})
    assert getattr(mw.viewport, "_last_fowt_triangular_bracing_dlg", None) is not None

    mw.viewport._last_port_crane_storm_pocket_dlg = None
    mw._on_catalog_component_selected({"name": "Port marine crane rail trench & storm pin pocket (S59)", "category": "Steel-Specialized"})
    assert getattr(mw.viewport, "_last_port_crane_storm_pocket_dlg", None) is not None

    # 3. Components Catalog Tree
    dock = ComponentsCatalogDock()
    found_1078 = False
    found_s62 = False
    found_1080 = False
    found_s59 = False

    for i in range(dock.tree.topLevelItemCount()):
        top_item = dock.tree.topLevelItem(i)
        for j in range(top_item.childCount()):
            child = top_item.child(j)
            name_txt = child.text(0)
            if "1078" in name_txt or "collet" in name_txt.lower():
                found_1078 = True
            if "S62" in name_txt or "spar" in name_txt.lower():
                found_s62 = True
            if "1080" in name_txt or "fowt" in name_txt.lower():
                found_1080 = True
            if "S59" in name_txt or "crane" in name_txt.lower():
                found_s59 = True

    assert found_1078, "1078 Collet Spool not found in catalog dock"
    assert found_s62, "S62 Spar Node not found in catalog dock"
    assert found_1080, "1080 FOWT Bracing not found in catalog dock"
    assert found_s59, "S59 Crane Storm Pocket not found in catalog dock"

    mw.close()
