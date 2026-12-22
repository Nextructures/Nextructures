"""
tests/test_viewport_phase36.py

Comprehensive Automated Test Suite for Phase 36:
1. Overland & Plant Belt Conveyor Truss Gallery & Bents (Tekla Macro S95 / CEMA / ISO 5048 / DIN 22101 / Ctrl+Shift+M)
2. Heavy Bulk Material Transfer Chute with Replaceable Wear Liners (Tekla Component 1072 / AS 3990 / CEMA / Ctrl+Shift+H)
3. Radial Stacker & Reclaimer Boom Luffing Pivot Hinge & Slewing Bearing (Tekla Component 1084 / DIN 22261 / AS 4324.1 / Ctrl+Shift+Y)
4. Vibrating Screen & Crusher Heavy Support Skid with Spring Isolators (Tekla Macro S88 / ISO 10816 / DIN 4024 / Ctrl+Shift+V)
5. GUI Dialogs, Live 2D CAD Preview Widgets, Vector Scene Generation, Shortcuts & Catalog Integration
"""

import sys
import os
import math
import pytest

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QImage, QPainter, QKeyEvent, QAction

from core.connection_solver import TeklaComponentType
from core.conveyor_gallery_engine import (
    GalleryCrossSectionType, BentSupportType, ConveyorGalleryParameters,
    ConveyorGalleryDesignReport, ConveyorGalleryEngine
)
from gui.dialogs.conveyor_gallery_dialog import (
    ConveyorGalleryDialog, ConveyorGalleryPreviewWidget
)
from core.transfer_chute_engine import (
    LinerMaterialType, ChuteConfiguration, TransferChuteParameters,
    TransferChuteDesignReport, TransferChuteEngine
)
from gui.dialogs.transfer_chute_dialog import (
    TransferChuteDialog, TransferChutePreviewWidget
)
from core.stacker_luffing_hinge_engine import (
    LuffingDriveType, BushingType, StackerLuffingHingeParameters,
    StackerLuffingHingeDesignReport, StackerLuffingHingeEngine
)
from gui.dialogs.stacker_luffing_hinge_dialog import (
    StackerLuffingHingeDialog, StackerLuffingHingePreviewWidget
)
from core.vibrating_screen_skid_engine import (
    IsolatorMountType, SkidBeamProfile, VibratingScreenSkidParameters,
    VibratingScreenSkidDesignReport, VibratingScreenSkidEngine
)
from gui.dialogs.vibrating_screen_skid_dialog import (
    VibratingScreenSkidDialog, VibratingScreenSkidPreviewWidget
)
from gui.viewport_3d import Viewport3D
from gui.main_window import MainWindow
from gui.components_catalog_dock import ComponentsCatalogDock


@pytest.fixture(scope="session")
def qapp():
    os.environ["PYTEST_CURRENT_TEST"] = "1"
    app = QApplication.instance()
    if not app:
        app = QApplication(sys.argv)
    return app


def test_conveyor_gallery_mechanics(qapp):
    """Verifies Macro S95 Overland Conveyor Truss Gallery & Bents engineering calculations."""
    assert TeklaComponentType.CONVEYOR_GALLERY_S95 == 95

    params = ConveyorGalleryParameters(
        name="OVERLAND-S95",
        gallery_cross_section=GalleryCrossSectionType.ENCLOSED_BOX_TRUSS,
        gallery_span_m=36.0,
        gallery_width_m=3.20,
        gallery_height_m=2.80,
        conveyor_capacity_tph=3500.0,
        belt_speed_m_s=4.50,
        bulk_material_density_t_m3=1.60,
        chord_area_cm2=65.0,
        steel_yield_mpa=355.0,
    )

    report = ConveyorGalleryEngine.calculate_design(params)
    assert isinstance(report, ConveyorGalleryDesignReport)

    assert report.material_linear_load_kn_per_m > 0.0
    assert report.total_factored_vertical_load_kn_per_m > 5.0
    assert report.lateral_wind_load_kn_per_m > 0.0
    assert report.gallery_max_moment_knm > 100.0
    assert report.chord_axial_force_kn > 0.0
    assert report.chord_capacity_kn > report.chord_axial_force_kn
    assert report.chord_stress_ratio < 1.0
    assert report.chord_stress_ok is True
    assert report.midspan_deflection_mm < report.allowable_deflection_mm
    assert report.deflection_ok is True
    assert report.bent_axial_compression_kn > 0.0
    assert report.bent_stability_ok is True
    assert report.is_overall_ok is True
    assert "ADEQUATE" in report.status_summary


def test_conveyor_gallery_scene_and_dialog_preview(qapp):
    """Verifies Conveyor Gallery S95 3D scene elements, CAD dialog, preview widget, and signals."""
    params = ConveyorGalleryParameters(gallery_span_m=30.0, conveyor_capacity_tph=2500.0)
    elements = ConveyorGalleryEngine.generate_scene_elements(params)
    assert len(elements) > 20
    parts = [e["part"] for e in elements]
    assert any("CHORD" in p for p in parts)
    assert any("BENT" in p for p in parts)
    assert any("CONVEYOR_BELT" in p for p in parts)

    report = ConveyorGalleryEngine.calculate_design(params)
    dlg = ConveyorGalleryDialog(params=params)
    assert "Conveyor" in dlg.windowTitle() and "S95" in dlg.windowTitle()

    # Live 2D CAD Preview Widget paint event
    preview = dlg.preview_widget
    assert isinstance(preview, ConveyorGalleryPreviewWidget)
    img = QImage(520, 280, QImage.Format.Format_ARGB32_Premultiplied)
    painter = QPainter(img)
    preview.paintEvent(None)
    painter.end()

    applied_data = {}
    def _slot(data):
        applied_data.update(data)
    dlg.conveyor_gallery_applied.connect(_slot)
    dlg._on_apply()

    assert applied_data.get("name") == params.name
    assert applied_data.get("span_m") == params.gallery_span_m
    assert applied_data.get("is_overall_ok") is True
    dlg.close()


def test_transfer_chute_mechanics(qapp):
    """Verifies Component 1072 Heavy Transfer Chute with Replaceable Wear Liners engineering."""
    assert TeklaComponentType.TRANSFER_CHUTE_1072 == 1072

    params = TransferChuteParameters(
        name="CHUTE-1072",
        chute_config=ChuteConfiguration.ROCK_BOX_SHELF,
        conveyor_throughput_tph=4500.0,
        drop_height_m=6.50,
        max_lump_size_mm=250.0,
        material_bulk_density_t_m3=1.85,
        hood_width_mm=1600.0,
        hood_depth_mm=1400.0,
        liner_type=LinerMaterialType.HARDOX_500_STEEL,
        liner_thickness_mm=25.0,
    )

    report = TransferChuteEngine.calculate_design(params)
    assert isinstance(report, TransferChuteDesignReport)

    assert report.impact_velocity_m_s > 5.0
    assert report.single_lump_impact_energy_j > 100.0
    assert report.volumetric_flow_rate_m3_s > 0.0
    assert report.stream_cross_section_m2 > 0.0
    assert report.chute_cross_section_m2 > report.stream_cross_section_m2
    assert report.choke_ratio > 2.0
    assert report.flow_choke_ok is True
    assert report.liner_dynamic_stress_mpa > 0.0
    assert report.liner_impact_ok is True
    assert report.estimated_wear_life_months > 0.0
    assert report.is_overall_ok is True
    assert "ADEQUATE" in report.status_summary


def test_transfer_chute_scene_and_dialog_preview(qapp):
    """Verifies Transfer Chute 1072 3D scene elements, CAD dialog, preview canvas, and signals."""
    params = TransferChuteParameters(drop_height_m=5.0, conveyor_throughput_tph=3000.0)
    elements = TransferChuteEngine.generate_scene_elements(params)
    assert len(elements) >= 8
    parts = [e["part"] for e in elements]
    assert any("HOOD" in p for p in parts)
    assert any("ROCK_BOX" in p for p in parts)
    assert any("SKIRT" in p for p in parts)

    report = TransferChuteEngine.calculate_design(params)
    dlg = TransferChuteDialog(params=params)
    assert "Transfer Chute" in dlg.windowTitle() and "1072" in dlg.windowTitle()

    # Live 2D CAD Preview Widget paint event
    preview = dlg.preview_widget
    assert isinstance(preview, TransferChutePreviewWidget)
    img = QImage(520, 280, QImage.Format.Format_ARGB32_Premultiplied)
    painter = QPainter(img)
    preview.paintEvent(None)
    painter.end()

    applied_data = {}
    def _slot(data):
        applied_data.update(data)
    dlg.transfer_chute_applied.connect(_slot)
    dlg._on_apply()

    assert applied_data.get("name") == params.name
    assert applied_data.get("drop_height_m") == params.drop_height_m
    assert applied_data.get("is_overall_ok") is True
    dlg.close()


def test_stacker_luffing_hinge_mechanics(qapp):
    """Verifies Component 1084 Stacker Boom Luffing Hinge & Slewing Bearing engineering."""
    assert TeklaComponentType.STACKER_LUFFING_HINGE_1084 == 1084

    params = StackerLuffingHingeParameters(
        name="STACKER-HINGE-1084",
        boom_length_m=45.0,
        boom_width_at_pivot_mm=3000.0,
        pin_diameter_mm=240.0,
        pin_length_mm=750.0,
        pin_material_grade="42CrMo4-QT",
        pin_yield_strength_mpa=750.0,
        bushing_type=BushingType.ALUMINUM_BRONZE_BUSHING,
        clevis_ear_thk_mm=65.0,
        center_lug_thk_mm=120.0,
        lug_edge_distance_mm=280.0,
        slewing_ring_dia_m=4.20,
        num_slewing_bolts=72,
        slewing_bolt_dia_mm=36.0,
    )

    report = StackerLuffingHingeEngine.calculate_design(params)
    assert isinstance(report, StackerLuffingHingeDesignReport)

    assert report.total_vertical_reaction_kn > 1000.0
    assert report.resultant_radial_force_per_hinge_kn > 500.0
    assert report.pin_shear_stress_mpa < report.pin_allowable_shear_mpa
    assert report.pin_shear_ok is True
    assert report.pin_bending_stress_mpa < report.parameters.pin_yield_strength_mpa * 0.90
    assert report.pin_bending_ok is True
    assert report.bushing_contact_pressure_mpa <= report.bushing_allowable_pressure_mpa
    assert report.bushing_bearing_ok is True
    assert report.clevis_tear_out_stress_mpa <= report.clevis_tear_out_allowable_mpa
    assert report.clevis_tear_out_ok is True
    assert report.max_slewing_bolt_tension_kn <= report.slewing_bolt_capacity_kn
    assert report.slewing_bolts_ok is True
    assert report.is_overall_ok is True
    assert "ADEQUATE" in report.status_summary


def test_stacker_luffing_hinge_scene_and_dialog_preview(qapp):
    """Verifies Stacker Luffing Hinge 1084 scene generation, CAD dialog, preview, and signals."""
    params = StackerLuffingHingeParameters(pin_diameter_mm=220.0, boom_length_m=40.0)
    elements = StackerLuffingHingeEngine.generate_scene_elements(params)
    assert len(elements) >= 12
    parts = [e["part"] for e in elements]
    assert any("SLEWING" in p for p in parts)
    assert any("LUFFING_PIN" in p for p in parts)
    assert any("BOOM_CLEVIS_EAR" in p for p in parts)
    assert any("HYDRAULIC_LUFFING_CYLINDER" in p for p in parts)

    report = StackerLuffingHingeEngine.calculate_design(params)
    dlg = StackerLuffingHingeDialog(params=params)
    assert dlg.windowTitle() == "Stacker / Reclaimer Boom Luffing Hinge & Slewing Bearing (Component 1084)"

    # Live 2D CAD Preview Widget paint event
    preview = dlg.preview_widget
    assert isinstance(preview, StackerLuffingHingePreviewWidget)
    img = QImage(520, 280, QImage.Format.Format_ARGB32_Premultiplied)
    painter = QPainter(img)
    preview.paintEvent(None)
    painter.end()

    applied_data = {}
    def _slot(data):
        applied_data.update(data)
    dlg.stacker_luffing_hinge_applied.connect(_slot)
    dlg._on_apply()

    assert applied_data.get("name") == params.name
    assert applied_data.get("pin_diameter_mm") == params.pin_diameter_mm
    assert applied_data.get("is_overall_ok") is True
    dlg.close()


def test_vibrating_screen_skid_mechanics(qapp):
    """Verifies Macro S88 Vibrating Screen Heavy Skid & Spring Isolators engineering."""
    assert TeklaComponentType.VIBRATING_SCREEN_SKID_S88 == 88

    params = VibratingScreenSkidParameters(
        name="SCREEN-SKID-S88",
        skid_length_m=7.50,
        skid_width_m=3.60,
        beam_profile=SkidBeamProfile.W14X90_HEAVY_BEAM,
        beam_depth_mm=360.0,
        operating_frequency_hz=16.0,
        dynamic_unbalance_force_kn=120.0,
        machine_mass_tonnes=24.0,
        skid_steel_mass_tonnes=8.5,
        mount_type=IsolatorMountType.HELICAL_STEEL_COILS,
        num_spring_mounts=6,
        individual_spring_stiffness_kn_per_mm=1.80,
        damping_ratio_zeta=0.05,
    )

    report = VibratingScreenSkidEngine.calculate_design(params)
    assert isinstance(report, VibratingScreenSkidDesignReport)

    assert report.total_isolated_mass_tonnes == 32.5
    assert report.total_suspension_stiffness_kn_per_mm == 10.8
    assert report.static_deflection_mm > 15.0
    assert report.natural_frequency_hz > 0.0
    assert report.tuning_frequency_ratio >= 2.50
    assert report.tuning_ratio_ok is True
    assert report.transmissibility_ratio <= 0.12
    assert report.isolation_efficiency_pct >= 88.0
    assert report.transmissibility_ok is True
    assert report.transmitted_dynamic_force_kn < report.parameters.dynamic_unbalance_force_kn
    assert report.peak_dynamic_stress_in_skid_mpa < report.parameters.steel_yield_mpa * 0.55
    assert report.skid_stress_ok is True
    assert report.is_overall_ok is True
    assert "ADEQUATE" in report.status_summary


def test_vibrating_screen_skid_scene_and_dialog_preview(qapp):
    """Verifies Vibrating Screen Skid S88 scene generation, CAD dialog, preview, and signals."""
    params = VibratingScreenSkidParameters(skid_length_m=8.0, num_spring_mounts=6)
    elements = VibratingScreenSkidEngine.generate_scene_elements(params)
    assert len(elements) >= 16
    parts = [e["part"] for e in elements]
    assert any("SKID_LONGITUDINAL_BEAM" in p for p in parts)
    assert any("SKID_TRANSVERSE_CROSSBEAM" in p for p in parts)
    assert any("SPRING_ISOLATOR" in p for p in parts)
    assert any("SNUBBER_BUMP_STOP" in p for p in parts)

    report = VibratingScreenSkidEngine.calculate_design(params)
    dlg = VibratingScreenSkidDialog(params=params)
    assert dlg.windowTitle() == "Vibrating Screen & Crusher Heavy Support Skid with Spring Isolators (Macro S88)"

    # Live 2D CAD Preview Widget paint event
    preview = dlg.preview_widget
    assert isinstance(preview, VibratingScreenSkidPreviewWidget)
    img = QImage(520, 280, QImage.Format.Format_ARGB32_Premultiplied)
    painter = QPainter(img)
    preview.paintEvent(None)
    painter.end()

    applied_data = {}
    def _slot(data):
        applied_data.update(data)
    dlg.vibrating_screen_skid_applied.connect(_slot)
    dlg._on_apply()

    assert applied_data.get("name") == params.name
    assert applied_data.get("skid_length_m") == params.skid_length_m
    assert applied_data.get("is_overall_ok") is True
    dlg.close()


def test_phase36_viewport3d_integration_and_shortcuts(qapp):
    """Verifies Viewport3D openers, shortcuts (Ctrl+Shift+M/H/Y/V), and context menu actions."""
    vp = Viewport3D()

    # 1. Openers return active dialogs
    dlg_cg = vp.open_conveyor_gallery_dialog({"span": 42.0})
    assert isinstance(dlg_cg, ConveyorGalleryDialog)
    assert dlg_cg.params.gallery_span_m == 42.0
    dlg_cg.close()

    dlg_tc = vp.open_transfer_chute_dialog({"drop_height": 7.0})
    assert isinstance(dlg_tc, TransferChuteDialog)
    assert dlg_tc.params.drop_height_m == 7.0
    dlg_tc.close()

    dlg_sl = vp.open_stacker_luffing_hinge_dialog({"pin_dia": 260.0})
    assert isinstance(dlg_sl, StackerLuffingHingeDialog)
    assert dlg_sl.params.pin_diameter_mm == 260.0
    dlg_sl.close()

    dlg_vs = vp.open_vibrating_screen_skid_dialog({"operating_freq": 18.0})
    assert isinstance(dlg_vs, VibratingScreenSkidDialog)
    assert dlg_vs.params.operating_frequency_hz == 18.0
    dlg_vs.close()

    # 2. Key events (Ctrl+Shift+M, Ctrl+Shift+H, Ctrl+Shift+Y, Ctrl+Shift+V)
    vp._last_conveyor_gallery_dlg = None
    vp._last_transfer_chute_dlg = None
    vp._last_stacker_luffing_hinge_dlg = None
    vp._last_vibrating_screen_skid_dlg = None

    # Key_M -> Conveyor Gallery
    ev_m = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_M, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier)
    vp.keyPressEvent(ev_m)
    assert vp._last_conveyor_gallery_dlg is not None
    assert isinstance(vp._last_conveyor_gallery_dlg, ConveyorGalleryDialog)
    vp._last_conveyor_gallery_dlg.close()

    # Key_H -> Transfer Chute
    ev_h = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_H, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier)
    vp.keyPressEvent(ev_h)
    assert vp._last_transfer_chute_dlg is not None
    assert isinstance(vp._last_transfer_chute_dlg, TransferChuteDialog)
    vp._last_transfer_chute_dlg.close()

    # Key_Y -> Stacker Luffing Hinge
    ev_y = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_Y, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier)
    vp.keyPressEvent(ev_y)
    assert vp._last_stacker_luffing_hinge_dlg is not None
    assert isinstance(vp._last_stacker_luffing_hinge_dlg, StackerLuffingHingeDialog)
    vp._last_stacker_luffing_hinge_dlg.close()

    # Key_V -> Vibrating Screen Skid
    ev_v = QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_V, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier)
    vp.keyPressEvent(ev_v)
    assert vp._last_vibrating_screen_skid_dlg is not None
    assert isinstance(vp._last_vibrating_screen_skid_dlg, VibratingScreenSkidDialog)
    vp._last_vibrating_screen_skid_dlg.close()

    # 3. Context Menu Actions
    menu = vp.show_context_menu(QPointF(100, 100), exec_menu=False)
    actions = [a.text() for a in menu.actions()]
    assert any("Conveyor Truss Gallery" in a and "S95" in a and "Ctrl+Shift+M" in a for a in actions)
    assert any("Heavy Material Transfer Chute" in a and "1072" in a and "Ctrl+Shift+H" in a for a in actions)
    assert any("Stacker Boom Luffing Hinge" in a and "1084" in a and "Ctrl+Shift+Y" in a for a in actions)
    assert any("Vibrating Screen Skid" in a and "S88" in a and "Ctrl+Shift+V" in a for a in actions)


def test_phase36_main_window_and_catalog_dock(qapp):
    """Verifies MainWindow menus, ribbon buttons, catalog keyword dispatch, and catalog dock items."""
    mw = MainWindow()

    # 1. Tools Menu Actions & Shortcuts
    all_actions = [a.text() for a in mw.findChildren(QAction)]

    assert any("Conveyor Truss Gallery" in a and "S95" in a for a in all_actions)
    assert any("Heavy Material Transfer Chute" in a and "1072" in a for a in all_actions)
    assert any("Stacker Boom Luffing Hinge" in a and "1084" in a for a in all_actions)
    assert any("Vibrating Screen Skid" in a and "S88" in a for a in all_actions)

    # 2. Clean Macro Dispatch
    mw.viewport._last_conveyor_gallery_dlg = None
    mw._on_catalog_component_selected({"name": "Overland conveyor truss gallery (S95)", "macro": "S95"})
    assert isinstance(mw.viewport._last_conveyor_gallery_dlg, ConveyorGalleryDialog)
    mw.viewport._last_conveyor_gallery_dlg.close()

    mw.viewport._last_transfer_chute_dlg = None
    mw._on_catalog_component_selected({"name": "Bulk material transfer chute (1072)", "macro": "1072"})
    assert isinstance(mw.viewport._last_transfer_chute_dlg, TransferChuteDialog)
    mw.viewport._last_transfer_chute_dlg.close()

    mw.viewport._last_stacker_luffing_hinge_dlg = None
    mw._on_catalog_component_selected({"name": "Stacker boom luffing pivot hinge (1084)", "macro": "1084"})
    assert isinstance(mw.viewport._last_stacker_luffing_hinge_dlg, StackerLuffingHingeDialog)
    mw.viewport._last_stacker_luffing_hinge_dlg.close()

    mw.viewport._last_vibrating_screen_skid_dlg = None
    mw._on_catalog_component_selected({"name": "Vibrating screen heavy support skid (S88)", "macro": "S88"})
    assert isinstance(mw.viewport._last_vibrating_screen_skid_dlg, VibratingScreenSkidDialog)
    mw.viewport._last_vibrating_screen_skid_dlg.close()

    # 3. Keyword Dispatch
    mw.viewport._last_conveyor_gallery_dlg = None
    mw._on_catalog_component_selected({"name": "Overland Conveyor Gallery Section", "macro": ""})
    assert isinstance(mw.viewport._last_conveyor_gallery_dlg, ConveyorGalleryDialog)
    mw.viewport._last_conveyor_gallery_dlg.close()

    mw.viewport._last_transfer_chute_dlg = None
    mw._on_catalog_component_selected({"name": "Transfer Chute with Ceramic Wear Liners", "macro": ""})
    assert isinstance(mw.viewport._last_transfer_chute_dlg, TransferChuteDialog)
    mw.viewport._last_transfer_chute_dlg.close()

    mw.viewport._last_stacker_luffing_hinge_dlg = None
    mw._on_catalog_component_selected({"name": "Stacker Luffing Hinge Pivot", "macro": ""})
    assert isinstance(mw.viewport._last_stacker_luffing_hinge_dlg, StackerLuffingHingeDialog)
    mw.viewport._last_stacker_luffing_hinge_dlg.close()

    mw.viewport._last_vibrating_screen_skid_dlg = None
    mw._on_catalog_component_selected({"name": "Vibrating Screen Skid with Spring Isolators", "macro": ""})
    assert isinstance(mw.viewport._last_vibrating_screen_skid_dlg, VibratingScreenSkidDialog)
    mw.viewport._last_vibrating_screen_skid_dlg.close()

    # 4. Catalog Dock Tree Items
    dock = ComponentsCatalogDock()
    all_dock_items = []
    def _traverse(item):
        all_dock_items.append(item.text(0))
        for i in range(item.childCount()):
            _traverse(item.child(i))

    for i in range(dock.tree.topLevelItemCount()):
        _traverse(dock.tree.topLevelItem(i))

    assert any("Overland conveyor truss gallery (S95)" in t for t in all_dock_items)
    assert any("Bulk material transfer chute (1072)" in t for t in all_dock_items)
    assert any("Stacker boom luffing pivot hinge (1084)" in t for t in all_dock_items)
    assert any("Vibrating screen heavy support skid (S88)" in t for t in all_dock_items)

    mw.close()
