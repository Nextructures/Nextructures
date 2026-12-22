"""
tests/test_viewport_phase39.py

Comprehensive Test Suite for Phase 39 Detailing & Viewport Parity:
1. Horton Spherical Pressure Storage Vessel & Support Legs (Tekla Macro S97 / ASME BPVC VIII / Alt+Shift+S)
2. Cryogenic LNG Double-Wall Full-Containment Storage Tank & Suspended Deck (Tekla Component 1097 / API 620 App Q / Alt+Shift+C)
3. API 650 Welded Ground Storage Tank with Floating Roof & Pontoon Buoyancy (Tekla Macro S86 / API 650 / Alt+Shift+F)
4. Self-Supporting Reticulated Aluminum Geodesic Domed Roof (Tekla Component 1099 / API 650 App G / AA ADM / Alt+Shift+D)
"""

import os
import pytest
from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QKeyEvent, QAction
from PySide6.QtWidgets import QApplication

from core.connection_solver import TeklaComponentType
from core.horton_sphere_engine import (
    HortonSphereParameters, HortonSphereDesignReport, HortonSphereEngine,
    SphereSupportType
)
from gui.dialogs.horton_sphere_dialog import (
    HortonSphereDialog, HortonSpherePreviewWidget
)

from core.cryogenic_lng_tank_engine import (
    CryogenicLngTankParameters, CryogenicLngTankDesignReport, CryogenicLngTankEngine,
    ContainmentType
)
from gui.dialogs.cryogenic_lng_tank_dialog import (
    CryogenicLngTankDialog, CryogenicLngTankPreviewWidget
)

from core.api650_storage_tank_engine import (
    Api650StorageTankParameters, Api650StorageTankDesignReport, Api650StorageTankEngine,
    FloatingRoofType, ShellCourseInfo
)
from gui.dialogs.api650_storage_tank_dialog import (
    Api650StorageTankDialog, Api650StorageTankPreviewWidget
)

from core.aluminum_geodesic_dome_engine import (
    AluminumGeodesicDomeParameters, AluminumGeodesicDomeDesignReport, AluminumGeodesicDomeEngine,
    DomeHubType
)
from gui.dialogs.aluminum_geodesic_dome_dialog import (
    AluminumGeodesicDomeDialog, AluminumGeodesicDomePreviewWidget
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
# 1. HORTON SPHERE (MACRO S97 / ASME BPVC SEC VIII DIV 1)
# ==============================================================================

def test_horton_sphere_mechanics(qapp):
    """Verifies Macro S97 Horton Spherical Pressure Vessel ASME engineering calculations."""
    assert TeklaComponentType.HORTON_SPHERE_S97 == 97

    params = HortonSphereParameters(
        sphere_diameter_mm=16000.0,
        shell_thickness_mm=38.0,
        design_pressure_mpa=1.20,
        corrosion_allowance_mm=3.0,
        num_support_legs=10,
        leg_diameter_mm=762.0,
        leg_thickness_mm=18.0,
        leg_height_mm=9000.0,
        seismic_cross_tie_diameter_mm=60.0,
        operating_liquid_density_kg_m3=580.0,
        liquid_fill_ratio=0.85
    )

    report = HortonSphereEngine.calculate_design(params)
    assert isinstance(report, HortonSphereDesignReport)
    assert report.total_sphere_volume_m3 > 2000.0
    assert report.liquid_mass_tonnes > 1000.0
    assert report.asme_min_required_thickness_mm < 38.0
    assert report.shell_thickness_utilization <= 1.00
    assert report.membrane_hoop_stress_mpa <= report.allowable_stress_mpa
    assert report.leg_axial_utilization <= 1.00
    assert report.tie_rod_utilization <= 1.00
    assert report.adequacy == "ADEQUATE"


def test_horton_sphere_scene_and_dialog_preview(qapp):
    """Verifies Horton Sphere 3D scene elements, CAD dialog, preview widget, and signals."""
    params = HortonSphereParameters(sphere_diameter_mm=16000.0, num_support_legs=10)
    elements = HortonSphereEngine.generate_scene_elements(params)
    assert len(elements) >= 30
    types = [e["type"] for e in elements]
    assert "SPHERE_SHELL_EQUATOR" in types
    assert "HORTON_COLUMN_LEG" in types
    assert "LEG_REINFORCEMENT_PAD" in types
    assert "SEISMIC_CROSS_TIE" in types

    dlg = HortonSphereDialog(params=params)
    assert "Horton" in dlg.windowTitle() and "S97" in dlg.windowTitle()

    preview = dlg.preview_widget
    assert isinstance(preview, HortonSpherePreviewWidget)
    assert preview.params.sphere_diameter_mm == 16000.0
    assert preview.report is not None

    applied_data = {}
    def _slot(data):
        applied_data.update(data)

    dlg.sphere_applied.connect(_slot)
    dlg._on_apply()
    assert applied_data.get("diameter") == 16000.0
    assert applied_data.get("num_legs") == 10
    assert applied_data.get("adequacy") == "ADEQUATE"
    dlg.close()


# ==============================================================================
# 2. CRYOGENIC LNG FULL-CONTAINMENT TANK (COMPONENT 1097 / API 620 APP Q)
# ==============================================================================

def test_cryogenic_lng_tank_mechanics(qapp):
    """Verifies Component 1097 Cryogenic LNG Tank API 620 App Q & EN 14620 engineering."""
    assert TeklaComponentType.CRYOGENIC_LNG_TANK_1097 == 1097

    params = CryogenicLngTankParameters(
        inner_tank_diameter_mm=80000.0,
        inner_tank_height_mm=36000.0,
        inner_bottom_course_thickness_mm=32.0,
        design_liquid_level_mm=34000.0,
        lng_density_kg_m3=450.0,
        num_suspension_hanger_rods=160,
        hanger_rod_diameter_mm=24.0
    )

    report = CryogenicLngTankEngine.calculate_design(params)
    assert isinstance(report, CryogenicLngTankDesignReport)
    assert report.net_storage_capacity_m3 > 150000.0
    assert report.total_lng_mass_tonnes > 70000.0
    assert report.required_bottom_shell_thickness_mm <= 32.0
    assert report.shell_thickness_utilization <= 1.00
    assert report.thermal_radial_contraction_mm > 50.0
    assert report.annular_perlite_clearance_status == "ADEQUATE"
    assert report.hanger_rod_utilization <= 1.00
    assert report.freeboard_margin_status == "ADEQUATE"
    assert report.adequacy == "ADEQUATE"


def test_cryogenic_lng_tank_scene_and_dialog_preview(qapp):
    """Verifies Cryogenic LNG Tank 3D scene elements, CAD dialog, preview widget, and signals."""
    params = CryogenicLngTankParameters(inner_tank_diameter_mm=80000.0)
    elements = CryogenicLngTankEngine.generate_scene_elements(params)
    assert len(elements) >= 20
    types = [e["type"] for e in elements]
    assert "OUTER_CONCRETE_WALL" in types
    assert "INNER_9NI_TANK_SHELL" in types
    assert "SUSPENDED_ALUMINUM_DECK" in types
    assert "SUSPENSION_HANGER_ROD" in types

    dlg = CryogenicLngTankDialog(params=params)
    assert "Cryogenic" in dlg.windowTitle() and "1097" in dlg.windowTitle()

    preview = dlg.preview_widget
    assert isinstance(preview, CryogenicLngTankPreviewWidget)
    assert preview.params.inner_tank_diameter_mm == 80000.0
    assert preview.report is not None

    applied_data = {}
    def _slot(data):
        applied_data.update(data)

    dlg.tank_applied.connect(_slot)
    dlg._on_apply()
    assert applied_data.get("inner_diameter") == 80000.0
    assert applied_data.get("adequacy") == "ADEQUATE"
    dlg.close()


# ==============================================================================
# 3. API 650 GROUND STORAGE TANK & FLOATING ROOF (MACRO S86)
# ==============================================================================

def test_api650_storage_tank_mechanics(qapp):
    """Verifies Macro S86 API 650 storage tank 1-Foot Method and floating roof buoyancy."""
    assert TeklaComponentType.API650_FLOATING_ROOF_S86 == 86

    params = Api650StorageTankParameters(
        tank_diameter_mm=45000.0,
        tank_height_mm=18000.0,
        num_shell_courses=8,
        design_liquid_level_mm=17000.0,
        liquid_specific_gravity=0.85,
        pontoon_outer_rim_width_mm=2800.0,
        pontoon_rim_height_mm=950.0,
        num_pontoon_compartments=16
    )

    report = Api650StorageTankEngine.calculate_design(params)
    assert isinstance(report, Api650StorageTankDesignReport)
    assert len(report.course_schedule) == 8
    # Bottom course thicker than top course
    assert report.bottom_course_thickness_mm > report.top_course_thickness_mm
    assert report.course_schedule[0].nominal_thickness_mm >= report.course_schedule[0].required_thickness_design_mm
    assert report.punctured_case_buoyancy_reserve_factor >= 2.00
    assert report.buoyancy_reserve_status == "ADEQUATE"
    assert report.max_operating_ladder_angle_deg <= 50.0
    assert report.adequacy == "ADEQUATE"


def test_api650_storage_tank_scene_and_dialog_preview(qapp):
    """Verifies API 650 Tank 3D scene elements, CAD dialog, preview widget, and signals."""
    params = Api650StorageTankParameters(tank_diameter_mm=45000.0, num_shell_courses=8)
    elements = Api650StorageTankEngine.generate_scene_elements(params)
    assert len(elements) >= 20
    types = [e["type"] for e in elements]
    assert "SHELL_COURSE_CYLINDER" in types
    assert "TOP_WIND_GIRDER" in types
    assert "FLOATING_ROOF_PONTOON_RING" in types
    assert "ROLLING_LADDER_ASSEMBLY" in types

    dlg = Api650StorageTankDialog(params=params)
    assert "API 650" in dlg.windowTitle() and "S86" in dlg.windowTitle()

    preview = dlg.preview_widget
    assert isinstance(preview, Api650StorageTankPreviewWidget)
    assert preview.params.tank_diameter_mm == 45000.0
    assert preview.report is not None

    applied_data = {}
    def _slot(data):
        applied_data.update(data)

    dlg.tank_applied.connect(_slot)
    dlg._on_apply()
    assert applied_data.get("diameter") == 45000.0
    assert applied_data.get("courses") == 8
    assert applied_data.get("adequacy") == "ADEQUATE"
    dlg.close()


# ==============================================================================
# 4. ALUMINUM GEODESIC DOMED ROOF (COMPONENT 1099 / API 650 APP G)
# ==============================================================================

def test_aluminum_geodesic_dome_mechanics(qapp):
    """Verifies Component 1099 Aluminum Geodesic Dome API 650 App G & AA ADM engineering."""
    assert TeklaComponentType.ALUMINUM_GEODESIC_DOME_1099 == 1099

    params = AluminumGeodesicDomeParameters(
        dome_span_diameter_mm=45000.0,
        dome_rise_height_mm=7500.0,
        frequency_division=8,
        strut_depth_mm=180.0,
        strut_flange_width_mm=100.0,
        num_perimeter_support_shoes=24
    )

    report = AluminumGeodesicDomeEngine.calculate_design(params)
    assert isinstance(report, AluminumGeodesicDomeDesignReport)
    assert report.spherical_radius_mm > 35000.0
    assert report.global_buckling_factor_of_safety >= 1.00
    assert report.global_stability_status == "ADEQUATE"
    assert report.strut_buckling_utilization <= 1.00
    assert report.hub_connection_utilization <= 1.00
    assert report.thermal_breathing_status == "ADEQUATE"
    assert report.adequacy == "ADEQUATE"


def test_aluminum_geodesic_dome_scene_and_dialog_preview(qapp):
    """Verifies Aluminum Geodesic Dome 3D scene elements, CAD dialog, preview widget, and signals."""
    params = AluminumGeodesicDomeParameters(dome_span_diameter_mm=45000.0)
    elements = AluminumGeodesicDomeEngine.generate_scene_elements(params)
    assert len(elements) >= 30
    types = [e["type"] for e in elements]
    assert "PERIMETER_CURB_ANGLE_RING" in types
    assert "APEX_STAR_HUB" in types
    assert "GEODESIC_NODE_HUB" in types
    assert "GEODESIC_STRUT" in types
    assert "PERIMETER_SLIDING_SHOE" in types

    dlg = AluminumGeodesicDomeDialog(params=params)
    assert "Geodesic" in dlg.windowTitle() and "1099" in dlg.windowTitle()

    preview = dlg.preview_widget
    assert isinstance(preview, AluminumGeodesicDomePreviewWidget)
    assert preview.params.dome_span_diameter_mm == 45000.0
    assert preview.report is not None

    applied_data = {}
    def _slot(data):
        applied_data.update(data)

    dlg.dome_applied.connect(_slot)
    dlg._on_apply()
    assert applied_data.get("span_diameter") == 45000.0
    assert applied_data.get("adequacy") == "ADEQUATE"
    dlg.close()


# ==============================================================================
# 5. VIEWPORT3D INTEGRATION & KEYBOARD SHORTCUTS
# ==============================================================================

def test_phase39_viewport3d_integration_and_shortcuts(qapp):
    """Verifies Viewport3D dialog openers, Alt+Shift+S/C/F/D shortcuts, and context menu."""
    vp = Viewport3D()

    # 1. Direct Dialog Openers
    dlg_s = vp.open_horton_sphere_dialog({"dia": 18000.0})
    assert isinstance(dlg_s, HortonSphereDialog)
    dlg_s.close()

    dlg_c = vp.open_cryogenic_lng_tank_dialog({"inner_dia": 85000.0})
    assert isinstance(dlg_c, CryogenicLngTankDialog)
    dlg_c.close()

    dlg_f = vp.open_api650_storage_tank_dialog({"dia": 50000.0})
    assert isinstance(dlg_f, Api650StorageTankDialog)
    dlg_f.close()

    dlg_d = vp.open_aluminum_geodesic_dome_dialog({"span": 48000.0})
    assert isinstance(dlg_d, AluminumGeodesicDomeDialog)
    dlg_d.close()

    # 2. Keyboard Shortcuts via keyPressEvent (Alt+Shift modifiers)
    # Key_S -> Horton Sphere
    vp._last_horton_sphere_dlg = None
    ev_s = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_S, Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.ShiftModifier)
    vp.keyPressEvent(ev_s)
    assert vp._last_horton_sphere_dlg is not None
    assert isinstance(vp._last_horton_sphere_dlg, HortonSphereDialog)
    vp._last_horton_sphere_dlg.close()

    # Key_C -> Cryogenic LNG Tank
    vp._last_cryogenic_lng_tank_dlg = None
    ev_c = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_C, Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.ShiftModifier)
    vp.keyPressEvent(ev_c)
    assert vp._last_cryogenic_lng_tank_dlg is not None
    assert isinstance(vp._last_cryogenic_lng_tank_dlg, CryogenicLngTankDialog)
    vp._last_cryogenic_lng_tank_dlg.close()

    # Key_F -> API 650 Storage Tank
    vp._last_api650_storage_tank_dlg = None
    ev_f = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_F, Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.ShiftModifier)
    vp.keyPressEvent(ev_f)
    assert vp._last_api650_storage_tank_dlg is not None
    assert isinstance(vp._last_api650_storage_tank_dlg, Api650StorageTankDialog)
    vp._last_api650_storage_tank_dlg.close()

    # Key_D -> Aluminum Geodesic Dome
    vp._last_aluminum_geodesic_dome_dlg = None
    ev_d = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_D, Qt.KeyboardModifier.AltModifier | Qt.KeyboardModifier.ShiftModifier)
    vp.keyPressEvent(ev_d)
    assert vp._last_aluminum_geodesic_dome_dlg is not None
    assert isinstance(vp._last_aluminum_geodesic_dome_dlg, AluminumGeodesicDomeDialog)
    vp._last_aluminum_geodesic_dome_dlg.close()

    # 3. Context Menu Actions
    menu = vp._show_tekla_context_menu(QPointF(100, 100), QPointF(100, 100), exec_menu=False)
    actions = [a.text() for a in menu.actions()]
    assert any("Horton Spherical Pressure Vessel" in a and "S97" in a and "Alt+Shift+S" in a for a in actions)
    assert any("Cryogenic LNG Full-Containment Tank" in a and "1097" in a and "Alt+Shift+C" in a for a in actions)
    assert any("API 650 Storage Tank" in a and "S86" in a and "Alt+Shift+F" in a for a in actions)
    assert any("Aluminum Geodesic Domed Roof" in a and "1099" in a and "Alt+Shift+D" in a for a in actions)


# ==============================================================================
# 6. MAIN WINDOW RIBBON, DISPATCH & CATALOG DOCK INTEGRATION
# ==============================================================================

def test_phase39_main_window_and_catalog_dock(qapp):
    """Verifies MainWindow menus, ribbon buttons, catalog keyword dispatch, and catalog dock items."""
    mw = MainWindow()

    # 1. Tools Menu Actions & Shortcuts
    all_actions = [a.text() for a in mw.findChildren(QAction)]

    assert any("Horton Spherical Pressure Vessel" in a and "S97" in a for a in all_actions)
    assert any("Cryogenic LNG Full-Containment Tank" in a and "1097" in a for a in all_actions)
    assert any("API 650 Storage Tank" in a and "S86" in a for a in all_actions)
    assert any("Aluminum Geodesic Domed Roof" in a and "1099" in a for a in all_actions)

    # 2. Clean Macro Dispatch
    mw.viewport._last_horton_sphere_dlg = None
    mw._on_catalog_component_selected({"name": "Horton spherical pressure vessel & legs (S97)", "macro": "S97"})
    assert isinstance(mw.viewport._last_horton_sphere_dlg, HortonSphereDialog)
    mw.viewport._last_horton_sphere_dlg.close()

    mw.viewport._last_cryogenic_lng_tank_dlg = None
    mw._on_catalog_component_selected({"name": "Cryogenic LNG full-containment tank (1097)", "macro": "1097"})
    assert isinstance(mw.viewport._last_cryogenic_lng_tank_dlg, CryogenicLngTankDialog)
    mw.viewport._last_cryogenic_lng_tank_dlg.close()

    mw.viewport._last_api650_storage_tank_dlg = None
    mw._on_catalog_component_selected({"name": "API 650 storage tank & floating roof (S86)", "macro": "S86"})
    assert isinstance(mw.viewport._last_api650_storage_tank_dlg, Api650StorageTankDialog)
    mw.viewport._last_api650_storage_tank_dlg.close()

    mw.viewport._last_aluminum_geodesic_dome_dlg = None
    mw._on_catalog_component_selected({"name": "Aluminum geodesic domed roof (1099)", "macro": "1099"})
    assert isinstance(mw.viewport._last_aluminum_geodesic_dome_dlg, AluminumGeodesicDomeDialog)
    mw.viewport._last_aluminum_geodesic_dome_dlg.close()

    # 3. Keyword Dispatch
    mw.viewport._last_horton_sphere_dlg = None
    mw._on_catalog_component_selected({"name": "LPG Gas Horton Sphere with Cross-Ties", "macro": ""})
    assert isinstance(mw.viewport._last_horton_sphere_dlg, HortonSphereDialog)
    mw.viewport._last_horton_sphere_dlg.close()

    mw.viewport._last_cryogenic_lng_tank_dlg = None
    mw._on_catalog_component_selected({"name": "Cryogenic LNG Tank with 9% Ni Shell", "macro": ""})
    assert isinstance(mw.viewport._last_cryogenic_lng_tank_dlg, CryogenicLngTankDialog)
    mw.viewport._last_cryogenic_lng_tank_dlg.close()

    mw.viewport._last_api650_storage_tank_dlg = None
    mw._on_catalog_component_selected({"name": "Crude Oil Storage Tank with Floating Roof", "macro": ""})
    assert isinstance(mw.viewport._last_api650_storage_tank_dlg, Api650StorageTankDialog)
    mw.viewport._last_api650_storage_tank_dlg.close()

    mw.viewport._last_aluminum_geodesic_dome_dlg = None
    mw._on_catalog_component_selected({"name": "Aluminum Geodesic Dome Space Frame Roof", "macro": ""})
    assert isinstance(mw.viewport._last_aluminum_geodesic_dome_dlg, AluminumGeodesicDomeDialog)
    mw.viewport._last_aluminum_geodesic_dome_dlg.close()

    # 4. Catalog Dock Tree Items
    dock = ComponentsCatalogDock()
    all_dock_items = []

    def _collect_items(item):
        for i in range(item.childCount()):
            child = item.child(i)
            all_dock_items.append(child.text(0))
            _collect_items(child)

    root = dock.tree.invisibleRootItem()
    for i in range(root.childCount()):
        top_item = root.child(i)
        all_dock_items.append(top_item.text(0))
        _collect_items(top_item)

    assert any("Horton spherical pressure vessel" in t and "S97" in t for t in all_dock_items)
    assert any("Cryogenic LNG full-containment tank" in t and "1097" in t for t in all_dock_items)
    assert any("API 650 storage tank" in t and "S86" in t for t in all_dock_items)
    assert any("Aluminum geodesic domed roof" in t and "1099" in t for t in all_dock_items)
