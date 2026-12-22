"""
tests/test_viewport_phase18.py

Test Suite for Phase 18 Tekla Structures Parity:
1. TeklaReportEngine: All 7 standard Tekla .rep templates (Part List BOM, Assembly List,
   Bolt Schedule, Material Takeoff, Weld List, Rebar BBS, Phase Summary) + CSV/HTML export
2. ReportGeneratorDialog (Ctrl+B) UI, template switching, search filter, and scope selection
3. UdaPropertiesDialog (Alt+Enter / Shift+P) multi-tab BIM/fabrication attributes
4. 2D Drawing Section View Projection Engine (project_section_view)
5. 3D Work Plane Local Axes Gizmo & Part Face Alignment (set_work_plane_to_part_face)
6. MainWindow Ribbon, Menus, Shortcuts, and Context Menu wiring
"""

import pytest
import os
import math
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QPainter, QImage

from export.tekla_reports import TeklaReportEngine
from gui.dialogs.report_generator_dialog import ReportGeneratorDialog
from gui.dialogs.uda_properties_dialog import UdaPropertiesDialog
from drawings.drawing_projection import DrawingProjector
from drawings.drawing_workspace_window import DrawingWorkspaceWindow
from gui.viewport_3d import Viewport3D
from gui.main_window import MainWindow


@pytest.fixture
def qapp():
    app = QApplication.instance()
    if not app:
        app = QApplication([])
    return app


def test_tekla_report_engine_all_templates():
    """Verify TeklaReportEngine generates all 7 standard Tekla reports with ASCII text and CSV data."""
    objects = [
        {"id": 101, "name": "COL_C1", "type": "COLUMN", "profile": "W14X90", "material": "A992", "dz": 3000.0, "dx": 300.0, "dy": 300.0, "part_mark": "C1", "assembly_mark": "AC1", "phase": "Phase 1"},
        {"id": 102, "name": "BEAM_B1", "type": "BEAM", "profile": "W16X40", "material": "S355JR", "dx": 6000.0, "dy": 200.0, "dz": 400.0, "part_mark": "B1", "assembly_mark": "AB1", "phase": "Phase 2"},
        {"id": 103, "type": "BOLT_GROUP", "bolt_size": 20, "bolt_standard": "8.8", "bolt_count": 8, "bolt_length": 65.0, "bolt_type": "SITE", "assembly_mark": "AB1"},
        {"id": 104, "type": "WELD", "weld_type": "Fillet", "throat": 6.0, "length": 350.0, "is_site": False, "primary_id": 101, "secondary_id": 102},
        {"id": 105, "type": "REBAR_GROUP", "diameter": 16, "count": 6, "length": 3200.0, "mark": "01"},
    ]

    # 1. Part List (BOM)
    p_text, p_csv = TeklaReportEngine.generate_part_list(objects, "Frame Project")
    assert "part_list.rep" in p_text
    assert "W14X90" in p_text and "W16X40" in p_text
    assert len(p_csv) >= 3  # Header + at least 2 parts

    # 2. Assembly List
    a_text, a_csv = TeklaReportEngine.generate_assembly_list(objects, "Frame Project")
    assert "assembly_list.rep" in a_text
    assert "AC1" in a_text or "AB1" in a_text
    assert len(a_csv) >= 2

    # 3. Bolt Schedule
    b_text, b_csv = TeklaReportEngine.generate_bolt_list(objects, "Frame Project")
    assert "bolt_list.rep" in b_text
    assert "M20" in b_text
    assert len(b_csv) >= 2

    # 4. Material Takeoff
    m_text, m_csv = TeklaReportEngine.generate_material_takeoff(objects, "Frame Project")
    assert "material_takeoff.rep" in m_text
    assert "A992" in m_text or "S355JR" in m_text
    assert len(m_csv) >= 2

    # 5. Weld Schedule
    w_text, w_csv = TeklaReportEngine.generate_weld_list(objects, "Frame Project")
    assert "weld_list.rep" in w_text
    assert "Fillet" in w_text
    assert len(w_csv) >= 2

    # 6. Rebar BBS Schedule
    r_text, r_csv = TeklaReportEngine.generate_rebar_schedule(objects, "Frame Project")
    assert "rebar_schedule.rep" in r_text
    assert len(r_csv) >= 2

    # 7. Phase Summary
    ph_text, ph_csv = TeklaReportEngine.generate_phase_summary(objects, "Frame Project")
    assert "phase_summary.rep" in ph_text
    assert "Phase 1" in ph_text
    assert len(ph_csv) >= 2

    # Exporters
    csv_str = TeklaReportEngine.export_csv_string(p_csv)
    assert "W14X90" in csv_str
    html_str = TeklaReportEngine.export_html_string("Part List", p_csv)
    assert "<table" in html_str and "W14X90" in html_str


def test_report_generator_dialog_ui(qapp):
    """Verify ReportGeneratorDialog UI components, scope filter, and template switching."""
    objects = [
        {"id": 1, "name": "COL_1", "type": "COLUMN", "profile": "W14X90", "material": "A992", "dz": 3000.0, "dx": 300.0, "dy": 300.0},
        {"id": 2, "name": "BEAM_1", "type": "BEAM", "profile": "W16X40", "material": "S355JR", "dx": 6000.0, "dy": 200.0, "dz": 400.0},
    ]
    dlg = ReportGeneratorDialog(scene_objects=objects, selected_object_ids=[1], project_name="Test Project")

    assert dlg.template_list.count() == 7
    assert dlg.rb_all.isChecked()
    assert dlg.rb_selected.isEnabled()

    # Verify initial preview has content
    initial_text = dlg.txt_preview.toPlainText()
    assert len(initial_text) > 50

    # Switch to Assembly List
    dlg.template_list.setCurrentRow(1)
    asm_text = dlg.txt_preview.toPlainText()
    assert "assembly_list.rep" in asm_text

    # Search filter
    dlg.txt_search.setText("COL_1")
    assert "COL_1" in dlg.txt_preview.toPlainText()
    dlg.txt_search.setText("")

    # Switch to Selected Objects
    dlg.rb_selected.setChecked(True)
    dlg._generate_active_report()
    sel_text = dlg.txt_preview.toPlainText()
    assert "COL_1" in sel_text


def test_uda_properties_dialog_ui_and_storage(qapp):
    """Verify UdaPropertiesDialog tab parameters, retrieval, and object storage."""
    obj = {
        "id": 501,
        "name": "BEAM_GIRDER_1",
        "type": "BEAM",
        "profile": "W24X68",
        "material": "A992",
    }
    dlg = UdaPropertiesDialog(target_obj=obj)

    assert dlg.tabs.count() == 4
    assert dlg.txt_comment.text() == ""
    assert dlg.cmb_design_code.currentText() == "AISC 360-16 (LRFD)"

    # Edit fields
    dlg.txt_comment.setText("Main Transfer Girder")
    dlg.txt_fabricator.setText("Apex Steelworks Ltd")
    dlg.cmb_shop_status.setCurrentText("Cut & Fitted")
    dlg.spn_camber.setValue(25.0)
    dlg.cmb_ifc_entity.setCurrentText("IfcBeam")

    # Apply changes
    dlg._on_apply()

    udas = obj.get("udas")
    assert udas is not None
    assert udas["comment"] == "Main Transfer Girder"
    assert udas["fabricator"] == "Apex Steelworks Ltd"
    assert udas["shop_status"] == "Cut & Fitted"
    assert udas["camber"] == 25.0
    assert udas["ifc_entity"] == "IfcBeam"


def test_drawing_projector_section_view():
    """Verify DrawingProjector.project_section_view cuts members and calculates section projection."""
    objects = [
        {"id": 1, "name": "COL_C1", "type": "COLUMN", "cx": 0.0, "cy": 0.0, "cz": 1500.0, "dx": 300.0, "dy": 300.0, "dz": 3000.0},
        {"id": 2, "name": "COL_C2", "type": "COLUMN", "cx": 6000.0, "cy": 0.0, "cz": 1500.0, "dx": 300.0, "dy": 300.0, "dz": 3000.0},
        {"id": 3, "name": "BEAM_B1", "type": "BEAM", "cx": 3000.0, "cy": 0.0, "cz": 3000.0, "dx": 6000.0, "dy": 200.0, "dz": 400.0},
        # Object far away from cut plane (Y = 10000)
        {"id": 4, "name": "BEAM_OUTSIDE", "type": "BEAM", "cx": 3000.0, "cy": 10000.0, "cz": 3000.0, "dx": 6000.0, "dy": 200.0, "dz": 400.0},
    ]

    # Section cut line along Y=0 from X=0 to X=6000
    sec = DrawingProjector.project_section_view(
        scene_objects=objects,
        cut_pt1=(0.0, 0.0),
        cut_pt2=(6000.0, 0.0),
        cut_depth=1000.0,
        section_label="A-A"
    )

    assert sec["view_type"] == "SECTION"
    assert sec["section_label"] == "A-A"
    assert "Section A-A" in sec["title"]
    assert len(sec["members"]) == 3
    # Check that BEAM_OUTSIDE was excluded
    assert not any(m["id"] == 4 for m in sec["members"])
    assert len(sec["dimensions"]) >= 1


def test_work_plane_part_face_and_gizmo(qapp):
    """Verify Viewport3D set_work_plane_to_part_face, local coordinate calculation, and gizmo drawing."""
    vp = Viewport3D()
    assert vp.active_work_plane.is_global is True

    col = {
        "id": 10,
        "name": "COL_C1",
        "type": "COLUMN",
        "cx": 0.0, "cy": 0.0, "cz": 1500.0,
        "dx": 300.0, "dy": 300.0, "dz": 3000.0
    }
    beam = {
        "id": 20,
        "name": "BEAM_B1",
        "type": "BEAM",
        "cx": 3000.0, "cy": 0.0, "cz": 3000.0,
        "dx": 6000.0, "dy": 200.0, "dz": 400.0
    }
    vp.scene_objects = [col, beam]

    # Align work plane to Beam top flange
    vp.set_work_plane_to_part_face(beam, face_type="TOP")
    assert vp.active_work_plane.is_global is False
    assert "BEAM_B1" in vp.active_work_plane.name
    # Top face origin Z should be cz + dz/2 = 3000 + 200 = 3200
    assert abs(vp.active_work_plane.origin[2] - 3200.0) < 0.1

    # Verify gizmo rendering executes cleanly without crashing
    img = QImage(800, 600, QImage.Format.Format_ARGB32)
    img.fill(Qt.GlobalColor.black)
    painter = QPainter(img)
    vp._draw_work_plane_gizmo(painter)
    painter.end()

    # Reset to global
    vp.reset_work_plane_to_global()
    assert vp.active_work_plane.is_global is True

    # Test tool SET_WORK_PLANE_FACE prompt
    vp.set_tool("SET_WORK_PLANE_FACE")
    assert vp.active_tool == "SET_WORK_PLANE_FACE"


def test_main_window_phase18_wiring(qapp):
    """Verify MainWindow shortcuts, Quick Launch, and context menu Phase 18 integration."""
    win = MainWindow()

    # Viewport has dialog launchers
    assert hasattr(win.viewport, "open_report_generator_dialog")
    assert hasattr(win.viewport, "open_uda_dialog")
    assert hasattr(win.viewport, "set_work_plane_to_part_face")

    # Context menu has Phase 18 actions
    menu = win.viewport.show_context_menu(QPointF(50, 50), exec_menu=False)
    actions = [a.text() for a in menu.actions()]
    submenus = [m.title() for m in menu.findChildren(type(menu))]

    assert any("Reports & BOM" in a for a in actions)
    assert any("Work Plane" in s for s in submenus)

    # Drawing workspace window supports SECTION view
    dw = DrawingWorkspaceWindow()
    dw._project_view("SECTION", "A-A")
    assert dw.canvas_widget.drawing_data.get("view_type") == "SECTION"
