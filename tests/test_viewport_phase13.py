import pytest
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt, QPoint
from PySide6.QtGui import QPainter, QImage

from core.reinforcement import (
    generate_column_rebar_cage,
    generate_beam_rebar_cage,
    generate_footing_rebar_mat,
    format_bbs_table,
    REBAR_CATALOG
)
from gui.viewport_3d import Viewport3D
from gui.dialogs.rebar_dialog import RebarDialog
from gui.main_window import MainWindow

@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance()
    if not app:
        app = QApplication([])
    return app


def test_column_rebar_cage_math():
    """Verify parametric column rebar cage generation, geometry, cut lengths, and BBS entries."""
    col_obj = {
        "id": 101,
        "type": "CONCRETE_COLUMN",
        "cx": 0.0,
        "cy": 0.0,
        "cz": 1500.0,
        "dx": 400.0,
        "dy": 400.0,
        "dz": 3000.0
    }
    cage = generate_column_rebar_cage(col_obj, main_bar_size="20M", stirrup_size="10M", cover=40.0, spacing=150.0)
    
    assert cage["type"] == "REBAR_CAGE"
    assert cage["element_id"] == 101
    assert len(cage["main_bars"]) >= 4
    assert len(cage["stirrups"]) >= 10
    assert cage["total_weight_kg"] > 0.0
    
    # Check BBS entries
    bbs = format_bbs_table(cage)
    assert len(bbs) == 2
    assert bbs[0]["bar_mark"] == "C-M"
    assert bbs[0]["shape_code"] == "00"  # straight
    assert bbs[1]["bar_mark"] == "C-S"
    assert bbs[1]["shape_code"] == "51"  # rectangular tie


def test_beam_rebar_cage_math():
    """Verify parametric beam rebar cage with top & bottom longitudinal bars and stirrups."""
    beam_obj = {
        "id": 102,
        "type": "CONCRETE_BEAM",
        "start_point": (-3000.0, 0.0, 3000.0),
        "end_point": (3000.0, 0.0, 3000.0),
        "dx": 6000.0,
        "dy": 300.0,
        "dz": 600.0
    }
    cage = generate_beam_rebar_cage(beam_obj, top_bar_size="20M", bot_bar_size="20M", stirrup_size="10M", cover=40.0, spacing=200.0)
    
    assert cage["type"] == "REBAR_CAGE"
    assert cage["element_id"] == 102
    assert len(cage["main_bars"]) == 4  # 2 Top + 2 Bottom
    assert len(cage["stirrups"]) >= 25
    assert cage["total_weight_kg"] > 0.0
    
    bbs = format_bbs_table(cage)
    assert len(bbs) == 3  # Top, Bottom, Stirrup
    assert bbs[0]["bar_mark"] == "B-T"
    assert bbs[1]["bar_mark"] == "B-B"
    assert bbs[2]["bar_mark"] == "B-S"


def test_footing_rebar_mat_math():
    """Verify isolated pad footing bidirectional bottom mat generation."""
    footing_obj = {
        "id": 103,
        "type": "PAD_FOOTING",
        "cx": 0.0,
        "cy": 0.0,
        "cz": 0.0,
        "dx": 1800.0,
        "dy": 1800.0,
        "dz": 600.0
    }
    mat = generate_footing_rebar_mat(footing_obj, bar_size="16M", cover=50.0, spacing=150.0)
    
    assert mat["type"] == "REBAR_MAT"
    assert mat["element_id"] == 103
    assert len(mat["main_bars"]) >= 20  # X + Y bars
    assert mat["total_weight_kg"] > 0.0
    
    bbs = format_bbs_table(mat)
    assert len(bbs) == 2  # F-X and F-Y
    assert bbs[0]["bar_mark"] == "F-X"
    assert bbs[1]["bar_mark"] == "F-Y"


def test_rebar_dialog_interactive(qapp):
    """Test RebarDialog user interaction, member switching, and BBS table recalculation."""
    dlg = RebarDialog()
    assert dlg.bbs_table.rowCount() >= 2
    
    # Switch to Beam
    dlg.member_type.setCurrentText("Concrete Beam")
    assert dlg.dim_w.value() == 300
    assert dlg.dim_d.value() == 600
    assert dlg.dim_h.value() == 6000
    assert dlg.bbs_table.rowCount() == 3
    
    # Switch to Footing
    dlg.member_type.setCurrentText("Pad Footing")
    assert dlg.dim_w.value() == 1500
    assert dlg.dim_d.value() == 1500
    assert dlg.dim_h.value() == 500
    assert dlg.bbs_table.rowCount() == 2
    
    data = dlg.get_rebar_data()
    assert data["member_type"] == "Pad Footing"
    assert "bbs_summary" in data
    assert data["total_weight_kg"] > 0.0
    dlg.close()


def test_viewport_concrete_element_creation(qapp):
    """Test Viewport3D concrete column, beam, footing, and slab creation."""
    vp = Viewport3D()
    vp.resize(800, 600)
    initial_count = len(vp.scene_objects)
    
    # 1. Concrete Column
    vp.set_tool("CREATE_CONCRETE_COLUMN")
    vp.create_element_at_clicked_location(1000.0, 2000.0, 0.0)
    assert len(vp.scene_objects) == initial_count + 1
    col = vp.scene_objects[-1]
    assert col["type"] == "CONCRETE_COLUMN"
    assert "rebar_cage" in col
    
    # 2. Pad Footing
    vp.set_tool("CREATE_PAD_FOOTING")
    vp.create_element_at_clicked_location(1000.0, 2000.0, 0.0)
    assert len(vp.scene_objects) == initial_count + 2
    ftg = vp.scene_objects[-1]
    assert ftg["type"] == "PAD_FOOTING"
    assert "rebar_cage" in ftg
    
    # 3. Concrete Slab
    vp.set_tool("CREATE_CONCRETE_SLAB")
    vp.create_element_at_clicked_location(0.0, 0.0, 0.0)
    assert len(vp.scene_objects) == initial_count + 3
    slab = vp.scene_objects[-1]
    assert slab["type"] == "CONCRETE_SLAB"
    
    # 4. Concrete Beam
    vp.set_tool("CREATE_CONCRETE_BEAM")
    vp.create_element_at_clicked_location(0.0, 0.0, 3000.0)
    vp.create_element_at_clicked_location(6000.0, 0.0, 3000.0)
    assert len(vp.scene_objects) == initial_count + 4
    bm = vp.scene_objects[-1]
    assert bm["type"] == "CONCRETE_BEAM"
    assert "rebar_cage" in bm


def test_viewport_rebar_group_attachment(qapp):
    """Test attaching rebar group to a selected concrete element."""
    vp = Viewport3D()
    vp.resize(800, 600)
    
    # Create concrete column
    vp.set_tool("CREATE_CONCRETE_COLUMN")
    vp.create_element_at_clicked_location(0.0, 0.0, 0.0)
    col = vp.scene_objects[-1]
    col_id = col["id"]
    
    # Select column
    vp.selected_object_id = col_id
    
    # Create rebar group on it
    vp.set_tool("CREATE_REBAR_GROUP")
    vp.create_element_at_clicked_location(0.0, 0.0, 0.0)
    
    rebar_obj = vp.scene_objects[-1]
    assert rebar_obj["type"] == "REBAR_GROUP"
    assert rebar_obj["parent_id"] == col_id
    assert "rebar_cage" in rebar_obj


def test_rebar_dialog_apply_to_viewport(qapp):
    """Test RebarDialog 'Apply to Selected Member' directly modifying viewport scene object."""
    vp = Viewport3D()
    vp.scene_objects.clear()
    
    col_obj = {
        "id": 201,
        "name": "C1",
        "type": "CONCRETE_COLUMN",
        "cx": 0.0,
        "cy": 0.0,
        "cz": 1500.0,
        "dx": 400.0,
        "dy": 400.0,
        "dz": 3000.0
    }
    vp.scene_objects.append(col_obj)
    vp.selected_object_id = 201
    
    dlg = RebarDialog(viewport=vp)
    dlg.member_type.setCurrentText("Concrete Column")
    dlg.main_rebar_size.setCurrentText("25M")
    
    # Trigger apply
    dlg._apply_to_selected_member()
    
    assert "rebar_cage" in col_obj
    assert col_obj["rebar_cage"]["main_bar_size"] == "25M"
    dlg.close()


def test_viewport_concrete_rendering(qapp):
    """Test that Viewport3D renders concrete and rebar cages without errors."""
    vp = Viewport3D()
    vp.resize(400, 400)
    vp.scene_objects.clear()
    
    col_obj = {
        "id": 301,
        "name": "C1",
        "type": "CONCRETE_COLUMN",
        "cx": 0.0,
        "cy": 0.0,
        "cz": 1500.0,
        "dx": 400.0,
        "dy": 400.0,
        "dz": 3000.0
    }
    col_obj["rebar_cage"] = generate_column_rebar_cage(col_obj)
    vp.scene_objects.append(col_obj)
    
    # Render in standard mode
    img = QImage(400, 400, QImage.Format_RGB32)
    painter = QPainter(img)
    vp.render(painter, QPoint())
    painter.end()
    assert not img.isNull()
    
    # Render in wireframe / semi-transparent mode (Ctrl+2 / Ctrl+1)
    vp.display_mode = "Wireframe"
    painter = QPainter(img)
    vp.render(painter, QPoint())
    painter.end()
    assert not img.isNull()


def test_main_window_concrete_ribbon_and_tools(qapp):
    """Test MainWindow Concrete split buttons, ribbon actions, and tools menu."""
    win = MainWindow()
    
    # Check methods exist on MainWindow
    assert hasattr(win, "_create_concrete_column")
    assert hasattr(win, "_create_concrete_beam")
    assert hasattr(win, "_create_pad_footing")
    assert hasattr(win, "_create_concrete_slab")
    assert hasattr(win, "_create_rebar_group")
    assert hasattr(win, "_open_rebar_dialog")
    
    # Test activating tools via MainWindow methods
    win._create_concrete_column()
    assert win.viewport.active_tool == "CREATE_CONCRETE_COLUMN"
    
    win._create_concrete_beam()
    assert win.viewport.active_tool == "CREATE_CONCRETE_BEAM"
    
    win._create_pad_footing()
    assert win.viewport.active_tool == "CREATE_PAD_FOOTING"
    
    win._create_concrete_slab()
    assert win.viewport.active_tool == "CREATE_CONCRETE_SLAB"
    
    win._create_rebar_group()
    assert win.viewport.active_tool == "CREATE_REBAR_GROUP"
    
    # Check CONCRETE tab in ribbon
    conc_tab = win.ribbon_tabs.widget(1)
    assert conc_tab is not None
    
    win.close()
