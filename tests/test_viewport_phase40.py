"""
tests/test_viewport_phase40.py

Comprehensive Test Suite for Phase 40 Detailing & Viewport Parity:
1. Offshore Cantilever Truss Flare Boom & Kingpost (Tekla Macro S89 / API RP 2A / ISO 19902 / Alt+Shift+X)
2. Cantilever Helideck & Safety Mesh (Tekla Component 1094 / CAP 437 / ICAO Annex 14 / Alt+Shift+H)
3. Marine Jetty Loading Trestle Pipe Rack (Tekla Macro S85 / OCIMF / PIANC / BS 6349 / Alt+Shift+J)
4. Berthing Dolphin Catwalk Gangway (Tekla Component 1089 / PIANC / BS 6349 / Alt+Shift+G)
"""

import os
import pytest
from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QKeyEvent, QAction
from PySide6.QtWidgets import QApplication

from core.connection_solver import TeklaComponentType
from core.offshore_flare_boom_engine import (
    OffshoreFlareBoomParameters, OffshoreFlareBoomDesignReport, OffshoreFlareBoomEngine,
    BoomTrussGeometry
)
from gui.dialogs.offshore_flare_boom_dialog import (
    OffshoreFlareBoomDialog, OffshoreFlareBoomPreviewWidget
)

from core.cantilever_helideck_engine import (
    CantileverHelideckParameters, CantileverHelideckDesignReport, CantileverHelideckEngine,
    HelideckGeometry
)
from gui.dialogs.cantilever_helideck_dialog import (
    CantileverHelideckDialog, CantileverHelideckPreviewWidget
)

from core.marine_jetty_trestle_engine import (
    MarineJettyTrestleParameters, MarineJettyTrestleDesignReport, MarineJettyTrestleEngine,
    TrestleDeckType
)
from gui.dialogs.marine_jetty_trestle_dialog import (
    MarineJettyTrestleDialog, MarineJettyTrestlePreviewWidget
)

from core.dolphin_catwalk_engine import (
    DolphinCatwalkParameters, DolphinCatwalkDesignReport, DolphinCatwalkEngine,
    CatwalkTrussType
)
from gui.dialogs.dolphin_catwalk_dialog import (
    DolphinCatwalkDialog, DolphinCatwalkPreviewWidget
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
# 1. OFFSHORE FLARE BOOM & KINGPOST (MACRO S89 / API RP 2A / ISO 19902)
# ==============================================================================

def test_offshore_flare_boom_mechanics(qapp):
    """Verifies Macro S89 Offshore Flare Boom API RP 2A engineering calculations."""
    assert TeklaComponentType.OFFSHORE_FLARE_BOOM_S89 == 89

    params = OffshoreFlareBoomParameters(
        boom_cantilever_length_m=75.0,
        inclination_angle_deg=45.0,
        root_width_m=10.0,
        root_depth_m=8.0,
        tip_width_m=3.5,
        tip_depth_m=3.0,
        num_bays=10,
        geometry_type=BoomTrussGeometry.FOUR_CHORD_TRAPEZOIDAL,
        main_chord_outer_dia_mm=610.0,
        main_chord_wall_thk_mm=25.0,
        bracing_pipe_outer_dia_mm=323.8,
        bracing_pipe_wall_thk_mm=12.7,
        kingpost_pin_diameter_mm=220.0,
        flare_tip_payload_tonnes=14.0,
        wind_speed_ms=50.0
    )

    report = OffshoreFlareBoomEngine.calculate_design(params)
    assert isinstance(report, OffshoreFlareBoomDesignReport)
    assert report.horizontal_reach_m > 50.0
    assert report.vertical_tip_elevation_m > 50.0
    assert report.total_cantilever_weight_kn > 1000.0
    assert report.governing_root_moment_knm > 30000.0
    assert report.pin_shear_utilization < 1.0
    assert report.chord_axial_utilization < 1.0
    assert report.tip_vertical_sag_mm <= report.allowable_tip_sag_mm
    assert report.adequacy == "ADEQUATE"


def test_offshore_flare_boom_scene_generation(qapp):
    """Verifies Macro S89 3D CAD scene elements generation."""
    params = OffshoreFlareBoomParameters(boom_cantilever_length_m=60.0, num_bays=8)
    elements = OffshoreFlareBoomEngine.generate_scene_elements(params)
    assert len(elements) > 50

    elem_types = {e["type"] for e in elements}
    assert "KINGPOST_ROOT_HINGE" in elem_types
    assert "KINGPOST_TOP_BACKSTAY_LUG" in elem_types
    assert "FLARE_BOOM_CHORD" in elem_types
    assert "FLARE_BOOM_BRACE" in elem_types
    assert "FLARE_TIP_BURNER_DECK" in elem_types
    assert "FLARE_TIP_WINDSHIELD" in elem_types
    assert "FLARE_PILOT_IGNITION_LINE" in elem_types


def test_offshore_flare_boom_dialog_and_shortcuts(qapp):
    """Verifies OffshoreFlareBoomDialog interactive UI, canvas paint, and Alt+Shift+X trigger."""
    dlg = OffshoreFlareBoomDialog()
    assert dlg.windowTitle() == "Offshore Cantilever Truss Flare Boom & Kingpost (Macro S89)"
    assert dlg.preview_widget is not None

    # Paint event simulation
    dlg.preview_widget.resize(600, 350)
    dlg.preview_widget.update()
    dlg.preview_widget.repaint()

    # Parameter update trigger
    dlg.spn_length.setValue(80.0)
    dlg.spn_angle.setValue(50.0)
    dlg.spn_bays.setValue(12)
    assert dlg.params.boom_cantilever_length_m == 80.0
    assert dlg.params.inclination_angle_deg == 50.0
    assert dlg.report.adequacy == "ADEQUATE"

    # Modify / Apply emission test
    emitted = []
    dlg.boom_applied.connect(lambda data: emitted.append(data))
    dlg._on_apply()
    assert len(emitted) == 1
    assert emitted[0]["type"] == "OFFSHORE_FLARE_BOOM_S89"

    # Viewport opener and keyboard shortcut Alt+Shift+X
    viewport = Viewport3D()
    opened_dlg = viewport.open_offshore_flare_boom_dialog()
    assert opened_dlg is not None
    assert getattr(viewport, "_last_offshore_flare_boom_dlg", None) is opened_dlg

    # Keyboard shortcut Alt+Shift+X
    key_event = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_X, Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.ShiftModifier)
    viewport.keyPressEvent(key_event)
    assert getattr(viewport, "_last_offshore_flare_boom_dlg", None) is not None


# ==============================================================================
# 2. CANTILEVER HELIDECK & SAFETY MESH (COMPONENT 1094 / CAP 437)
# ==============================================================================

def test_cantilever_helideck_mechanics(qapp):
    """Verifies Component 1094 Cantilever Helideck CAP 437 engineering calculations."""
    assert TeklaComponentType.CANTILEVER_HELIDECK_1094 == 1094

    params = CantileverHelideckParameters(
        helicopter_type="Sikorsky S-92",
        d_value_m=22.2,
        mtom_tonnes=12.0,
        cantilever_reach_m=14.0,
        deck_geometry=HelideckGeometry.OCTAGONAL,
        num_cantilever_girders=4,
        girder_root_depth_mm=1400.0,
        girder_tip_depth_mm=600.0,
        raker_pipe_dia_mm=508.0,
        raker_pipe_thk_mm=20.0
    )

    report = CantileverHelideckEngine.calculate_design(params)
    assert isinstance(report, CantileverHelideckDesignReport)
    assert report.total_emergency_impact_load_kn > 250.0  # 2.5 * MTOM
    assert report.single_gear_punch_load_kn > 180.0       # 0.75 * F_impact
    assert report.plank_stress_utilization < 1.0
    assert report.girder_flexure_utilization < 1.0
    assert report.raker_buckling_utilization < 1.0
    assert report.tip_deflection_mm <= report.allowable_deflection_mm
    assert report.adequacy == "ADEQUATE"


def test_cantilever_helideck_scene_generation(qapp):
    """Verifies Component 1094 3D scene elements generation."""
    params = CantileverHelideckParameters(d_value_m=20.0, cantilever_reach_m=12.0)
    elements = CantileverHelideckEngine.generate_scene_elements(params)
    assert len(elements) > 40

    elem_types = {e["type"] for e in elements}
    assert "HELIDECK_CANTILEVER_GIRDER" in elem_types
    assert "HELIDECK_RAKER_STRUT" in elem_types
    assert "HELIDECK_OCTAGONAL_DECK_PLATE" in elem_types
    assert "HELIDECK_PERIMETER_RING_BEAM" in elem_types
    assert "SAFETY_NET_BRACKET" in elem_types
    assert "SAFETY_NET_OUTER_CABLE" in elem_types
    assert "HELIDECK_MARKING_H" in elem_types
    assert "HELIDECK_TDPC_RING" in elem_types
    assert "DIFFS_FOAM_NOZZLE" in elem_types
    assert "PERIMETER_HELIDECK_LIGHT" in elem_types


def test_cantilever_helideck_dialog_and_shortcuts(qapp):
    """Verifies CantileverHelideckDialog interactive UI, canvas paint, and Alt+Shift+H trigger."""
    dlg = CantileverHelideckDialog()
    assert dlg.windowTitle() == "Cantilever Helideck & Safety Mesh (Component 1094)"
    assert dlg.preview_widget is not None

    # Paint event simulation
    dlg.preview_widget.resize(600, 350)
    dlg.preview_widget.update()
    dlg.preview_widget.repaint()

    # Parameter update trigger
    dlg.spn_d_val.setValue(24.0)
    dlg.spn_mtom.setValue(14.0)
    dlg.spn_reach.setValue(16.0)
    assert dlg.params.d_value_m == 24.0
    assert dlg.params.mtom_tonnes == 14.0
    assert dlg.report.adequacy == "ADEQUATE"

    # Modify / Apply emission test
    emitted = []
    dlg.helideck_applied.connect(lambda data: emitted.append(data))
    dlg._on_apply()
    assert len(emitted) == 1
    assert emitted[0]["type"] == "CANTILEVER_HELIDECK_1094"

    # Viewport opener and keyboard shortcut Alt+Shift+H
    viewport = Viewport3D()
    opened_dlg = viewport.open_cantilever_helideck_dialog()
    assert opened_dlg is not None
    assert getattr(viewport, "_last_cantilever_helideck_dlg", None) is opened_dlg

    # Keyboard shortcut Alt+Shift+H
    key_event = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_H, Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.ShiftModifier)
    viewport.keyPressEvent(key_event)
    assert getattr(viewport, "_last_cantilever_helideck_dlg", None) is not None


# ==============================================================================
# 3. MARINE JETTY LOADING TRESTLE PIPE RACK (MACRO S85 / OCIMF / PIANC)
# ==============================================================================

def test_marine_jetty_trestle_mechanics(qapp):
    """Verifies Macro S85 Marine Jetty Trestle Morison wave and bent capacity calculations."""
    assert TeklaComponentType.MARINE_JETTY_TRESTLE_S85 == 85

    params = MarineJettyTrestleParameters(
        total_trestle_length_m=120.0,
        bent_span_m=24.0,
        bent_width_m=7.0,
        piles_per_bent=4,
        pile_outer_dia_mm=1067.0,
        pile_wall_thk_mm=25.4,
        water_depth_m=14.0,
        wave_height_h_m=4.5,
        wave_period_t_s=8.0,
        current_velocity_ms=1.8,
        pipe_dead_and_contents_kn_m=38.0
    )

    report = MarineJettyTrestleEngine.calculate_design(params)
    assert isinstance(report, MarineJettyTrestleDesignReport)
    assert report.total_lateral_wave_shear_per_bent_kn > 300.0  # Morison wave shear
    assert report.governing_pile_axial_compression_kn > 500.0
    assert report.pile_axial_utilization < 1.0
    assert report.pile_combined_interaction_ratio < 1.0
    assert report.girder_flexure_utilization < 1.0
    assert report.girder_midspan_deflection_mm <= report.allowable_deflection_mm
    assert report.adequacy == "ADEQUATE"


def test_marine_jetty_trestle_scene_and_viewport(qapp):
    """Verifies Macro S85 scene elements, dialog, and Alt+Shift+J trigger."""
    params = MarineJettyTrestleParameters(total_trestle_length_m=72.0, bent_span_m=24.0)
    elements = MarineJettyTrestleEngine.generate_scene_elements(params)
    assert len(elements) > 40

    elem_types = {e["type"] for e in elements}
    assert "SEABED_MUDLINE_PLANE" in elem_types
    assert "MEAN_SEA_LEVEL_WATER_PLANE" in elem_types
    assert "PILE_CAP_TRANSOM_BOX" in elem_types
    assert "MARINE_TUBULAR_PILE" in elem_types
    assert "TRESTLE_LONGITUDINAL_GIRDER" in elem_types
    assert "PIPE_RACK_TIER_BEAM" in elem_types
    assert "PROCESS_PRODUCT_PIPE" in elem_types
    assert "CATWALK_MAINTENANCE_GRATING" in elem_types
    assert "CATWALK_SAFETY_HANDRAIL" in elem_types

    # Dialog & Preview widget
    dlg = MarineJettyTrestleDialog()
    assert dlg.windowTitle() == "Marine Jetty Loading Trestle Pipe Rack (Macro S85)"
    dlg.preview_widget.resize(600, 350)
    dlg.preview_widget.update()
    dlg.preview_widget.repaint()

    emitted = []
    dlg.trestle_applied.connect(lambda data: emitted.append(data))
    dlg._on_apply()
    assert len(emitted) == 1
    assert emitted[0]["type"] == "MARINE_JETTY_TRESTLE_S85"

    # Viewport opener and shortcut Alt+Shift+J
    viewport = Viewport3D()
    opened_dlg = viewport.open_marine_jetty_trestle_dialog()
    assert opened_dlg is not None
    assert getattr(viewport, "_last_marine_jetty_trestle_dlg", None) is opened_dlg

    key_event = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_J, Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.ShiftModifier)
    viewport.keyPressEvent(key_event)
    assert getattr(viewport, "_last_marine_jetty_trestle_dlg", None) is not None


# ==============================================================================
# 4. BERTHING DOLPHIN CATWALK GANGWAY (COMPONENT 1089 / PIANC / BS 6349)
# ==============================================================================

def test_dolphin_catwalk_mechanics_and_scene(qapp):
    """Verifies Component 1089 Catwalk Gangway Warren truss and bearing calculations."""
    assert TeklaComponentType.DOLPHIN_CATWALK_1089 == 1089

    params = DolphinCatwalkParameters(
        walkway_span_m=30.0,
        walkway_clear_width_m=1.2,
        truss_height_m=1.4,
        num_panels=15,
        truss_type=CatwalkTrussType.WARREN_TRUSS,
        chord_width_mm=120.0,
        chord_thk_mm=8.0,
        pivot_pin_dia_mm=65.0,
        slot_clearance_mm=180.0,
        pedestrian_live_load_kpa=4.0
    )

    report = DolphinCatwalkEngine.calculate_design(params)
    assert isinstance(report, DolphinCatwalkDesignReport)
    assert report.total_gangway_mass_tonnes > 3.0
    assert report.end_reaction_kn > 60.0
    assert report.chord_utilization < 1.0
    assert report.midspan_deflection_mm <= report.allowable_deflection_mm
    assert report.pivot_pin_utilization < 1.0
    assert report.bearing_pressure_utilization < 1.0
    assert report.expansion_shoe_status == "ADEQUATE"
    assert report.adequacy == "ADEQUATE"

    # 3D Scene generation
    elements = DolphinCatwalkEngine.generate_scene_elements(params)
    assert len(elements) > 50

    elem_types = {e["type"] for e in elements}
    assert "DOLPHIN_ANCHOR_CONCRETE_BASE" in elem_types
    assert "FIXED_PIVOT_HINGE_LUG" in elem_types
    assert "EXPANSION_SLIDING_SHOE" in elem_types
    assert "CATWALK_BOTTOM_CHORD" in elem_types
    assert "CATWALK_TOP_CHORD_HANDRAIL" in elem_types
    assert "CATWALK_WARREN_DIAGONAL" in elem_types
    assert "CATWALK_TRANSVERSE_BEAM" in elem_types
    assert "FRP_GRATING_WALKWAY_DECK" in elem_types
    assert "CATWALK_TOE_KICKPLATE" in elem_types
    assert "SAFETY_LIFEBUOY_RING" in elem_types


def test_dolphin_catwalk_dialog_and_main_window_catalog_dispatch(qapp):
    """Verifies DolphinCatwalkDialog, Alt+Shift+G, and MainWindow catalog dispatchers for Phase 40."""
    dlg = DolphinCatwalkDialog()
    assert dlg.windowTitle() == "Berthing Dolphin Catwalk Gangway (Component 1089)"
    dlg.preview_widget.resize(600, 350)
    dlg.preview_widget.update()
    dlg.preview_widget.repaint()

    emitted = []
    dlg.catwalk_applied.connect(lambda data: emitted.append(data))
    dlg._on_apply()
    assert len(emitted) == 1
    assert emitted[0]["type"] == "DOLPHIN_CATWALK_1089"

    # Viewport opener and shortcut Alt+Shift+G
    viewport = Viewport3D()
    opened_dlg = viewport.open_dolphin_catwalk_dialog()
    assert opened_dlg is not None
    assert getattr(viewport, "_last_dolphin_catwalk_dlg", None) is opened_dlg

    key_event = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_G, Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.ShiftModifier)
    viewport.keyPressEvent(key_event)
    assert getattr(viewport, "_last_dolphin_catwalk_dlg", None) is not None

    # MainWindow Component Catalog Dispatching for all 4 Phase 40 components
    main_win = MainWindow()

    # 1. Macro S89 Flare Boom
    main_win._on_catalog_component_selected({"name": "Offshore cantilever flare boom & kingpost (S89)", "category": "Steel-Specialized"})
    assert getattr(main_win.viewport, "_last_offshore_flare_boom_dlg", None) is not None

    # 2. Component 1094 Helideck
    main_win._on_catalog_component_selected({"name": "Cantilever helideck & safety mesh (1094)", "category": "Steel-Specialized"})
    assert getattr(main_win.viewport, "_last_cantilever_helideck_dlg", None) is not None

    # 3. Macro S85 Jetty Trestle
    main_win._on_catalog_component_selected({"name": "Marine jetty loading trestle pipe rack (S85)", "category": "Steel-Specialized"})
    assert getattr(main_win.viewport, "_last_marine_jetty_trestle_dlg", None) is not None

    # 4. Component 1089 Dolphin Catwalk
    main_win._on_catalog_component_selected({"name": "Berthing dolphin catwalk gangway (1089)", "category": "Steel-Specialized"})
    assert getattr(main_win.viewport, "_last_dolphin_catwalk_dlg", None) is not None

    main_win.close()
