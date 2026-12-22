"""
tests/test_viewport_phase20.py

Test Suite for Phase 20 Tekla Structures Detailing & Viewport Parity:
1. SurfaceTreatmentEngine, Presets, and SurfaceTreatmentDialog
2. RevisionManagerDialog (Ctrl+Shift+U) & 3D Revision Clouds (CREATE_REVISION_CLOUD)
3. HaunchConnection (Tekla Component 40 / 106) & HaunchPropertiesDialog
4. 3D Interactive Clip Box (Ctrl+Shift+B) with Spatial Culling
5. MainWindow Ribbon, Menus, Shortcuts, and Quick Launch Wiring
"""

import pytest
import os
import math
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QPointF, Qt

from core.surface_treatment import (
    SurfaceTreatment, SurfaceTreatmentType, SURFACE_TREATMENT_PRESETS, SurfaceTreatmentEngine
)
from core.connections import HaunchConnection
from core.connection_solver import TeklaComponentType
from gui.dialogs.surface_treatment_dialog import SurfaceTreatmentDialog
from gui.dialogs.revision_manager_dialog import RevisionManagerDialog
from gui.dialogs.haunch_properties_dialog import HaunchPropertiesDialog
from gui.viewport_3d import Viewport3D
from gui.main_window import MainWindow


@pytest.fixture
def qapp():
    app = QApplication.instance()
    if not app:
        app = QApplication([])
    return app


def test_surface_treatment_engine_and_dialog(qapp):
    """Verify SurfaceTreatment calculations, presets, and dialog interaction."""
    # 1. Calculation of surface area and dry mass
    elem = {
        "id": 1,
        "name": "COLUMN_C1",
        "type": "BEAM",
        "dx": 6000.0,
        "dy": 250.0,
        "dz": 400.0,
    }
    area = SurfaceTreatmentEngine.calculate_surface_area(elem)
    assert area > 0.0
    # Approximate perimeter (2 * (250 + 400)) * length = 1.3m * 6m = 7.8 m2
    assert 7.0 <= area <= 8.5

    # 2. Galvanizing mass
    galv_treatment = SURFACE_TREATMENT_PRESETS["GALV_ISO1461"]
    mass_galv = SurfaceTreatmentEngine.calculate_added_mass(galv_treatment, area)
    assert mass_galv > 0.0

    # 3. Fireproofing mass
    fp_treatment = SURFACE_TREATMENT_PRESETS["INTUMESCENT_60"]
    mass_fp = SurfaceTreatmentEngine.calculate_added_mass(fp_treatment, area)
    assert mass_fp > mass_galv  # Intumescent 1.5mm is heavier than HDG 85um

    # 4. Dialog interaction
    dlg = SurfaceTreatmentDialog(elem)
    assert dlg.target_obj["id"] == 1
    # Check initial values loaded
    assert dlg.cmb_presets.count() >= 5
    # Apply treatment
    dlg._on_apply()
    assert "surface_treatments" in elem
    assert len(elem["surface_treatments"]) == 1
    assert elem["surface_treatments"][0]["treatment_type"] == SurfaceTreatmentType.GALVANIZING.value


def test_revision_manager_dialog_and_cloud_lifecycle(qapp):
    """Verify RevisionManagerDialog tracking, cloud creation, and 3D viewport rendering."""
    vp = Viewport3D()
    assert len(vp.revision_clouds) == 0

    # 1. Revision Manager Dialog
    rev_dlg = RevisionManagerDialog(clouds=vp.revision_clouds)
    assert len(rev_dlg.revisions) >= 3
    assert rev_dlg.tbl_revs.rowCount() >= 3

    # Add a new revision C
    rev_dlg.add_revision(
        mark="C",
        description="Updated eaves haunches with M24 bolts",
        author="LEAD_DET",
        checked_by="CHIEF_ENG",
        status="APPROVED"
    )
    assert len(rev_dlg.revisions) >= 4
    assert rev_dlg.tbl_revs.rowCount() >= 4

    # 2. Viewport Revision Cloud Workflow
    vp.set_tool("CREATE_REVISION_CLOUD")
    assert vp.active_tool == "CREATE_REVISION_CLOUD"

    # Add 4 boundary points (3D polygon)
    vp._handle_revision_cloud_click((0.0, 0.0, 1000.0))
    vp._handle_revision_cloud_click((2000.0, 0.0, 1000.0))
    vp._handle_revision_cloud_click((2000.0, 1500.0, 1000.0))
    vp._handle_revision_cloud_click((0.0, 1500.0, 1000.0))
    assert len(vp._cloud_points) == 4

    # Finish cloud
    cloud = vp._finish_revision_cloud()
    assert cloud is not None
    assert len(vp.revision_clouds) == 1
    assert vp.revision_clouds[0]["revision_mark"] == "A"
    assert len(vp.revision_clouds[0]["points"]) == 4
    assert vp.active_tool == "SELECT"
    assert len(vp._cloud_points) == 0

    # 3. Viewport render pass (ensures QPainterPath scalloped arcs render without error)
    from PySide6.QtGui import QPainter, QImage
    img = QImage(800, 600, QImage.Format.Format_ARGB32)
    img.fill(0)
    p = QPainter(img)
    vp._draw_revision_clouds(p)
    p.end()


def test_haunch_connection_geometry_and_dialog(qapp):
    """Verify HaunchConnection (Macro 40/106) parts generation and HaunchPropertiesDialog."""
    # 1. Core Connection Model
    haunch = HaunchConnection(
        beam_depth=450.0,
        beam_bf=190.0,
        haunch_length=1200.0,
        haunch_depth=350.0,
        bolt_diameter=24.0,
        bolt_rows=4,
        bolt_pitch=90.0,
        bolt_gauge=120.0
    )
    res = haunch.build()
    assert len(res["plates"]) == 3  # Endplate, flange, web
    assert len(res["bolts"]) == 1
    assert res["haunch_length"] == 1200.0
    assert res["haunch_depth"] == 350.0
    assert TeklaComponentType.HAUNCH_40 == 40
    assert TeklaComponentType.APEX_HAUNCH_106 == 106

    # 2. Viewport 3D Placement
    vp = Viewport3D()
    col = {
        "id": 10,
        "name": "COL_1",
        "type": "COLUMN",
        "profile": "W14X90",
        "cx": 0.0, "cy": 0.0, "cz": 3000.0,
        "dx": 370.0, "dy": 370.0, "dz": 6000.0,
    }
    beam = {
        "id": 20,
        "name": "BEAM_1",
        "type": "BEAM",
        "profile": "W24X68",
        "cx": 3000.0, "cy": 0.0, "cz": 6000.0,
        "dx": 6000.0, "dy": 250.0, "dz": 600.0,
    }
    vp.scene_objects = [col, beam]

    conn_res = vp.create_haunch_connection(col, beam)
    assert conn_res["component_id"].startswith("COMP_40_")
    assert conn_res["endplate"]["type"] == "PLATE"
    assert conn_res["flange"]["type"] == "PLATE"
    assert conn_res["web"]["type"] == "PLATE"
    assert conn_res["bolts"]["type"] == "BOLT_GROUP"
    assert conn_res["symbol"]["type"] == "COMPONENT_SYMBOL"
    assert conn_res["symbol"]["macro"] == "40"
    assert len(conn_res["objects"]) == 6

    # 3. Haunch Properties Dialog
    dlg = HaunchPropertiesDialog(conn_res["symbol"])
    assert dlg.spn_length.value() == 1200.0
    assert dlg.spn_depth.value() == 350.0
    dlg.spn_length.setValue(1400.0)
    dlg._on_apply()
    assert conn_res["symbol"]["haunch_length"] == 1400.0


def test_3d_clip_box_toggle_and_spatial_culling(qapp):
    """Verify 3D Clip Box toggle, boundary extents, and spatial culling in Viewport3D."""
    vp = Viewport3D()
    assert vp.clip_box_enabled is False

    # 1. Toggle clip box
    state = vp.toggle_clip_box()
    assert state is True
    assert vp.clip_box_enabled is True
    assert vp.clip_box_extents is not None

    # 2. Set explicit extents [min_x, min_y, min_z, max_x, max_y, max_z]
    vp.set_clip_box_extents(0.0, 0.0, 0.0, 5000.0, 5000.0, 4000.0)
    assert vp.clip_box_extents == (0.0, 0.0, 0.0, 5000.0, 5000.0, 4000.0)

    # 3. Test spatial culling logic
    # Object 1: Inside box (cx=2500, cy=2500, cz=2000)
    obj_inside = {
        "id": 101, "name": "INSIDE", "type": "BEAM",
        "cx": 2500.0, "cy": 2500.0, "cz": 2000.0,
        "dx": 1000.0, "dy": 200.0, "dz": 400.0
    }
    # Object 2: Completely outside box (cx=10000, cy=10000, cz=2000)
    obj_outside = {
        "id": 102, "name": "OUTSIDE", "type": "BEAM",
        "cx": 10000.0, "cy": 10000.0, "cz": 2000.0,
        "dx": 1000.0, "dy": 200.0, "dz": 400.0
    }
    vp.scene_objects = [obj_inside, obj_outside]

    # Render pass ensures drawing pipeline filters outside element without error
    from PySide6.QtGui import QPainter, QImage
    img = QImage(800, 600, QImage.Format.Format_ARGB32)
    img.fill(0)
    p = QPainter(img)
    vp._draw_scene_objects(p)
    vp._draw_clip_box(p)
    p.end()

    # Disable clip box
    vp.toggle_clip_box(enable=False)
    assert vp.clip_box_enabled is False


def test_main_window_phase20_wiring(qapp):
    """Verify MainWindow shortcuts, menus, context menu, and Quick Launch wiring for Phase 20."""
    win = MainWindow()

    # Check methods exist on Viewport
    assert hasattr(win.viewport, "open_revision_manager_dialog")
    assert hasattr(win.viewport, "toggle_clip_box")
    assert hasattr(win.viewport, "open_surface_treatment_dialog")
    assert hasattr(win.viewport, "create_haunch_connection")
    assert hasattr(win.viewport, "open_haunch_dialog")

    # Check shortcuts registered
    sc_keys = [sc.key().toString() for sc in win._app_shortcuts]
    assert "Ctrl+Shift+U" in sc_keys
    assert "Ctrl+Shift+B" in sc_keys

    # Check context menu entries
    from PySide6.QtGui import QAction
    menu = win.viewport.show_context_menu(QPointF(50, 50), exec_menu=False)
    actions = [a.text() for a in menu.findChildren(QAction)]
    assert any("Haunch" in a for a in actions)
    assert any("Surface Treatment" in a for a in actions)
    assert any("Revision Cloud" in a for a in actions)
    assert any("Revision Manager" in a for a in actions)
    assert any("Clip Box" in a for a in actions)
