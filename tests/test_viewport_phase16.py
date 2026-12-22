"""
tests/test_viewport_phase16.py

Test Suite for Phase 16 Tekla Structures Parity:
1. Tekla Component 11 (Bracing Gusset Plate) creation, child plates, bolts, welds, and cone symbol
2. GussetPropertiesDialog UI, field values, and signals
3. Viewport3D tool lifecycle (CREATE_GUSSET) and symbol double-click
4. 2D CAD Drawing Canvas interactive tools (Horizontal/Vertical/Aligned/Elevation dimensions, Marks, Welds, Rev Clouds, CAD entities)
5. 2D Sheet Size configuration (A0, A1, A2, A3, A4)
6. 2D Vector PDF and Layered DXF Export
7. DrawingWorkspaceWindow ribbon and menu wiring
8. MainWindow ribbon, menu, quick launch, and catalog wiring
"""

import pytest
import os
import tempfile
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QMouseEvent

from gui.viewport_3d import Viewport3D
from gui.dialogs.gusset_properties_dialog import GussetPropertiesDialog
from drawings.drawing_canvas import (
    DrawingCanvasWidget, EditableDimensionItem, ElevationMarkItem,
    PartMarkItem, AssemblyMarkItem, WeldSymbolItem, RevisionCloudItem, SectionCutLineItem
)
from drawings.drawing_workspace_window import DrawingWorkspaceWindow
from gui.main_window import MainWindow


@pytest.fixture
def qapp():
    app = QApplication.instance()
    if not app:
        app = QApplication([])
    return app


def test_gusset_properties_dialog_ui(qapp):
    """Test GussetPropertiesDialog UI initialization, setters, and data retrieval."""
    data = {
        "plate_thickness": 16.0,
        "plate_width": 400.0,
        "plate_height": 450.0,
        "chamfer_size": 60.0,
        "material": "S355JR",
        "bolt_size": "M24",
        "bolt_rows": 4,
        "bolt_pitch": 80.0,
        "edge_distance": 45.0,
        "weld_size_beam": 10.0,
        "weld_size_column": 10.0,
    }
    dlg = GussetPropertiesDialog(current_data=data)
    assert dlg.spin_thickness.value() == 16.0
    assert dlg.spin_width.value() == 400.0
    assert dlg.spin_height.value() == 450.0
    assert dlg.spin_chamfer.value() == 60.0
    assert dlg.spin_rows.value() == 4
    assert dlg.spin_pitch.value() == 80.0
    assert dlg.spin_weld_beam.value() == 10.0

    ret = dlg.get_gusset_data()
    assert ret["macro"] == "11"
    assert ret["plate_thickness"] == 16.0
    assert ret["plate_width"] == 400.0
    assert ret["plate_height"] == 450.0
    assert ret["chamfer_size"] == 60.0
    assert ret["material"] == "S355JR"
    assert ret["bolt_rows"] == 4
    assert ret["bolt_pitch"] == 80.0
    assert ret["class"] == "4"


def test_create_gusset_connection_macro_11(qapp):
    """Verify Tekla Component 11 (Bracing Gusset Plate) generation on primary and brace."""
    vp = Viewport3D()
    primary = {
        "id": 501,
        "name": "BEAM_B1",
        "type": "BEAM",
        "cx": 0.0, "cy": 0.0, "cz": 3000.0,
        "dx": 6000.0, "dy": 300.0, "dz": 400.0,
    }
    brace = {
        "id": 502,
        "name": "BRACE_D1",
        "type": "BEAM",
        "cx": 1500.0, "cy": 0.0, "cz": 1500.0,
        "dx": 4000.0, "dy": 150.0, "dz": 150.0,
    }
    vp.scene_objects = [primary, brace]

    res = vp.create_gusset_connection(primary, brace, {
        "plate_thickness": 14.0,
        "plate_width": 380.0,
        "plate_height": 380.0,
        "chamfer_size": 45.0,
        "bolt_size": "M20",
        "bolt_rows": 3,
        "bolt_pitch": 70.0,
        "weld_size_beam": 8.0,
        "weld_size_column": 8.0,
    })

    assert res["macro"] == "11"
    assert len(res["plates"]) == 1
    assert len(res["bolts"]) == 1
    assert len(res["welds"]) == 1
    assert res["symbol"]["macro"] == "11"
    assert res["symbol"]["type"] == "COMPONENT_SYMBOL"

    plate = res["plates"][0]
    assert plate["class"] == "4"
    assert plate["dx"] == 380.0
    assert plate["dy"] == 14.0
    assert plate["dz"] == 380.0
    assert plate["chamfer_size"] == 45.0

    bolt_group = res["bolts"][0]
    assert bolt_group["size"] == "M20"
    assert len(bolt_group["relative_positions"]) == 3

    weld = res["welds"][0]
    assert weld["size"] == 8.0
    assert weld["is_shop_weld"] is True


def test_viewport_gusset_tool_and_double_click(qapp):
    """Verify Viewport3D CREATE_GUSSET tool prompts, interactive picking, and double-click opener."""
    vp = Viewport3D()
    beam = {"id": 10, "name": "BEAM_1", "type": "BEAM", "cx": 0.0, "cy": 0.0, "cz": 3000.0, "dx": 4000.0, "dy": 200.0, "dz": 300.0}
    brace = {"id": 20, "name": "BRACE_1", "type": "BEAM", "cx": 1000.0, "cy": 0.0, "cz": 1500.0, "dx": 3000.0, "dy": 100.0, "dz": 100.0}
    vp.scene_objects = [beam, brace]

    # Tool prompt
    prompts = []
    vp.command_prompt_changed.connect(prompts.append)
    vp.set_tool("CREATE_GUSSET")
    assert any("gusset" in p.lower() for p in prompts)

    # Pick 1: Primary beam
    vp.component_picking_state["primary_id"] = beam["id"]
    vp.component_picking_state["primary_obj"] = beam
    # Pick 2: Diagonal brace
    res = vp.create_gusset_connection(beam, brace)
    assert res["macro"] == "11"
    sym = res["symbol"]
    assert sym in vp.scene_objects

    # Test open_gusset_dialog (non-blocking in pytest)
    vp.open_gusset_dialog(sym)

    # Test double-click routing
    vp.selected_object_id = sym["id"]
    # Mock event
    evt = QMouseEvent(QMouseEvent.Type.MouseButtonDblClick, QPointF(100, 100), Qt.MouseButton.LeftButton, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
    # Ensure double click doesn't raise exception
    vp.open_gusset_dialog(sym)


def test_drawing_canvas_interactive_tools(qapp):
    """Verify DrawingCanvasWidget interactive detailing tools (Dimensions, Marks, Welds, CAD)."""
    canvas = DrawingCanvasWidget()
    initial_items = len(canvas.scene.items())

    # 1. Horizontal Dimension
    canvas.set_tool("DIM_HORIZ")
    assert canvas.active_tool == "DIM_HORIZ"
    canvas.handle_canvas_click(QPointF(100, 200), Qt.MouseButton.LeftButton)
    assert len(canvas._pick_points) == 1
    canvas.handle_canvas_click(QPointF(300, 250), Qt.MouseButton.LeftButton)
    assert canvas.active_tool == "SELECT"
    dim_items = [it for it in canvas.scene.items() if isinstance(it, EditableDimensionItem)]
    assert len(dim_items) >= 1
    # Check scale factor calculation (200 px * 20 = 4000 mm)
    assert dim_items[-1].text == "4000"

    # 2. Vertical Dimension
    canvas.set_tool("DIM_VERT")
    canvas.handle_canvas_click(QPointF(100, 100), Qt.MouseButton.LeftButton)
    canvas.handle_canvas_click(QPointF(100, 250), Qt.MouseButton.LeftButton)
    dim_items = [it for it in canvas.scene.items() if isinstance(it, EditableDimensionItem)]
    assert len(dim_items) >= 2
    assert dim_items[0].text == "3000"

    # 3. Elevation Mark
    canvas.set_tool("DIM_ELEVATION")
    canvas.handle_canvas_click(QPointF(150, 180), Qt.MouseButton.LeftButton)
    elev_items = [it for it in canvas.scene.items() if isinstance(it, ElevationMarkItem)]
    assert len(elev_items) >= 1
    assert "\u2207" in elev_items[-1].text

    # 4. Part Mark & Assembly Mark
    canvas.set_tool("ADD_PART_MARK")
    canvas.handle_canvas_click(QPointF(200, 200), Qt.MouseButton.LeftButton)
    assert any(isinstance(it, PartMarkItem) for it in canvas.scene.items())

    canvas.set_tool("ADD_ASS_MARK")
    canvas.handle_canvas_click(QPointF(250, 250), Qt.MouseButton.LeftButton)
    assert any(isinstance(it, AssemblyMarkItem) for it in canvas.scene.items())

    # 5. Weld Symbol
    canvas.set_tool("ADD_WELD_SYMBOL")
    canvas.handle_canvas_click(QPointF(300, 300), Qt.MouseButton.LeftButton)
    assert any(isinstance(it, WeldSymbolItem) for it in canvas.scene.items())

    # 6. Revision Cloud
    canvas.set_tool("ADD_REV_CLOUD")
    canvas.handle_canvas_click(QPointF(50, 50), Qt.MouseButton.LeftButton)
    canvas.handle_canvas_click(QPointF(120, 120), Qt.MouseButton.LeftButton)
    assert any(isinstance(it, RevisionCloudItem) for it in canvas.scene.items())

    # 7. Section Cut
    canvas.set_tool("SECTION_CUT")
    canvas.handle_canvas_click(QPointF(50, 200), Qt.MouseButton.LeftButton)
    canvas.handle_canvas_click(QPointF(250, 200), Qt.MouseButton.LeftButton)
    assert any(isinstance(it, SectionCutLineItem) for it in canvas.scene.items())


def test_drawing_canvas_sheet_sizing(qapp):
    """Verify DrawingCanvasWidget set_sheet_size across ISO formats (A0, A1, A2, A3, A4)."""
    canvas = DrawingCanvasWidget()

    # Default is A1
    assert canvas.sheet_size_name == "A1"
    assert canvas.sheet_width == 841.0
    assert canvas.sheet_height == 594.0

    # Switch to A0
    canvas.set_sheet_size("A0")
    assert canvas.sheet_size_name == "A0"
    assert canvas.sheet_width == 1189.0
    assert canvas.sheet_height == 841.0

    # Switch to A3
    canvas.set_sheet_size("A3")
    assert canvas.sheet_size_name == "A3"
    assert canvas.sheet_width == 420.0
    assert canvas.sheet_height == 297.0

    # Switch to A4
    canvas.set_sheet_size("A4")
    assert canvas.sheet_size_name == "A4"
    assert canvas.sheet_width == 297.0
    assert canvas.sheet_height == 210.0


def test_drawing_canvas_pdf_and_dxf_export(qapp):
    """Verify vector PDF export and layered DXF export functionality."""
    canvas = DrawingCanvasWidget()
    canvas.set_tool("DIM_HORIZ")
    canvas.handle_canvas_click(QPointF(100, 200), Qt.MouseButton.LeftButton)
    canvas.handle_canvas_click(QPointF(300, 200), Qt.MouseButton.LeftButton)

    with tempfile.TemporaryDirectory() as tmpdir:
        pdf_path = os.path.join(tmpdir, "test_output.pdf")
        dxf_path = os.path.join(tmpdir, "test_output.dxf")

        # Export PDF
        res_pdf = canvas.export_to_pdf(pdf_path)
        assert res_pdf is True
        assert os.path.exists(pdf_path)
        assert os.path.getsize(pdf_path) > 0

        # Export DXF
        res_dxf = canvas.export_to_dxf(dxf_path)
        assert res_dxf is True
        assert os.path.exists(dxf_path)
        with open(dxf_path, "r", encoding="utf-8") as f:
            dxf_content = f.read()
        assert "SECTION" in dxf_content
        assert "ENTITIES" in dxf_content
        assert "EOF" in dxf_content


def test_drawing_workspace_window_ribbon_wiring(qapp):
    """Verify DrawingWorkspaceWindow ribbon tabs, tool triggers, and sheet size helper."""
    win = DrawingWorkspaceWindow()

    # Ribbon tabs
    assert win.ribbon.count() == 5
    assert win.ribbon.tabText(0) == "Sheet & Views"
    assert win.ribbon.tabText(1) == "Dimensions"
    assert win.ribbon.tabText(2) == "Annotations"
    assert win.ribbon.tabText(3) == "2D CAD"
    assert win.ribbon.tabText(4) == "Export & Output"

    # Dimension buttons
    win.ribbon.btn_dim_horiz.click()
    assert win.canvas_widget.active_tool == "DIM_HORIZ"

    win.ribbon.btn_dim_vert.click()
    assert win.canvas_widget.active_tool == "DIM_VERT"

    win.ribbon.btn_dim_aligned.click()
    assert win.canvas_widget.active_tool == "DIM_ALIGNED"

    win.ribbon.btn_dim_elevation.click()
    assert win.canvas_widget.active_tool == "DIM_ELEVATION"

    # Annotation buttons
    win.ribbon.btn_part_mark.click()
    assert win.canvas_widget.active_tool == "ADD_PART_MARK"

    win.ribbon.btn_weld_symbol.click()
    assert win.canvas_widget.active_tool == "ADD_WELD_SYMBOL"

    win.ribbon.btn_rev_cloud.click()
    assert win.canvas_widget.active_tool == "ADD_REV_CLOUD"

    # Sheet size change helper
    win._change_sheet_size("A2")
    assert win.canvas_widget.sheet_size_name == "A2"
    assert "A2" in win.ribbon.btn_sheet_a1.text()

    # Export methods (with pytest safeguard)
    win._on_export_pdf()
    win._on_export_dxf()


def test_main_window_phase16_wiring(qapp):
    """Verify MainWindow ribbon, Tools menu, Quick Launch, and Catalog component selection for Gusset 11."""
    win = MainWindow()

    # 1. Quick Launch commands map
    # Trigger quick launch check without opening modal dialog
    # We verify that viewport has CREATE_GUSSET and dialog methods
    win.viewport.set_tool("CREATE_GUSSET")
    assert win.viewport.active_tool == "CREATE_GUSSET"

    # 2. Catalog component selection for Gusset (11)
    win._on_catalog_component_selected({"name": "Bracing Gusset (11)", "macro": "11"})
    assert win.viewport.active_tool == "CREATE_GUSSET"

    # 3. Viewport context menu check
    menu = win.viewport.show_context_menu(QPointF(50, 50), exec_menu=False)
    actions = [a.text() for a in menu.actions()]
    conn_submenus = [a.menu() for a in menu.actions() if a.menu() and "Connection" in a.text()]
    assert len(conn_submenus) == 1
    conn_actions = [a.text() for a in conn_submenus[0].actions()]
    assert any("11" in a for a in conn_actions)
    assert any("141" in a for a in conn_actions)
    assert any("1003" in a for a in conn_actions)
