import pytest
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt, QPointF

from gui.selection_snap_toolbar import TeklaBottomBar
from gui.viewport_3d import Viewport3D
from core.snap_engine import SnapSettings


@pytest.fixture
def app():
    instance = QApplication.instance()
    if not instance:
        instance = QApplication([])
    return instance


@pytest.fixture
def bottom_bar(app):
    bar = TeklaBottomBar()
    return bar


@pytest.fixture
def viewport(app):
    vp = Viewport3D()
    vp.resize(1200, 800)
    return vp


def test_phase84_bottom_bar_switches_presence(bottom_bar):
    """Verify all Tekla 2022 selecting and snapping switches exist on the bottom bar."""
    # Selecting switches
    assert hasattr(bottom_bar, "sel_components")
    assert hasattr(bottom_bar, "sel_objects_in_components")
    assert hasattr(bottom_bar, "sel_assemblies")
    assert hasattr(bottom_bar, "sel_objects_in_assemblies")
    assert hasattr(bottom_bar, "sel_parts")
    assert hasattr(bottom_bar, "sel_surfaces")
    assert hasattr(bottom_bar, "sel_points")
    assert hasattr(bottom_bar, "sel_construction")
    assert hasattr(bottom_bar, "sel_ref_models")
    assert hasattr(bottom_bar, "sel_grids")
    assert hasattr(bottom_bar, "sel_cuts")
    assert hasattr(bottom_bar, "sel_welds")
    assert hasattr(bottom_bar, "sel_rebar")

    # Snapping switches
    assert hasattr(bottom_bar, "snap_ref_points")
    assert hasattr(bottom_bar, "snap_geom_points")
    assert hasattr(bottom_bar, "snap_endpoint")
    assert hasattr(bottom_bar, "snap_center")
    assert hasattr(bottom_bar, "snap_midpoint")
    assert hasattr(bottom_bar, "snap_intersect")
    assert hasattr(bottom_bar, "snap_perp")
    assert hasattr(bottom_bar, "snap_ext")
    assert hasattr(bottom_bar, "snap_nearest")
    assert hasattr(bottom_bar, "snap_free")
    assert hasattr(bottom_bar, "snap_grid")
    assert hasattr(bottom_bar, "snap_ortho")


def test_phase84_selection_mode_mutual_exclusion(bottom_bar):
    """Test switching hierarchy modes updates buttons and emits correct mode."""
    emitted = []
    bottom_bar.selection_mode_changed.connect(lambda m, v: emitted.append((m, v)))

    # Switch to COMPONENTS
    bottom_bar.sel_components.setChecked(True)
    assert bottom_bar.sel_components.isChecked()
    assert not bottom_bar.sel_assemblies.isChecked()
    assert ("COMPONENTS", True) in emitted

    # Switch to ASSEMBLY
    bottom_bar.sel_assemblies.setChecked(True)
    assert bottom_bar.sel_assemblies.isChecked()
    assert not bottom_bar.sel_components.isChecked()
    assert ("ASSEMBLY", True) in emitted


def test_phase84_viewport_selection_switches_filtering(viewport):
    """Verify discrete selection switches in Viewport3D block deselected object types."""
    col = {
        "id": 1,
        "type": "COLUMN",
        "cx": 0.0,
        "cy": 0.0,
        "cz": 1500.0,
        "dx": 300.0,
        "dy": 300.0,
        "dz": 3000.0,
        "visible": True
    }
    weld = {
        "id": 2,
        "type": "WELD",
        "cx": 0.0,
        "cy": 0.0,
        "cz": 0.0,
        "dx": 50.0,
        "dy": 50.0,
        "dz": 50.0,
        "visible": True
    }
    viewport.scene_objects = [col, weld]

    # Both parts and welds enabled by default
    assert viewport.is_selection_switch_enabled("parts") is True
    assert viewport.is_selection_switch_enabled("welds") is True

    # Disable welds selection switch
    viewport.set_selection_switch("welds", False)
    assert viewport.is_selection_switch_enabled("welds") is False

    # Raycast directly at weld (origin)
    pt_weld_screen = viewport._project_3d_to_2d(0.0, 0.0, 0.0)
    cx = viewport.width() / 2.0 + viewport.camera_pan_x
    cy = viewport.height() / 2.0 + viewport.camera_pan_y
    zm = viewport.zoom_factor
    m_pos = QPointF(pt_weld_screen.x() * zm + cx, pt_weld_screen.y() * zm + cy)

    viewport._raycast_select(m_pos)
    # Weld must not be selected because weld switch is OFF
    assert viewport.selected_object_id != 2

    # Now enable welds switch
    viewport.set_selection_switch("welds", True)
    viewport._raycast_select(m_pos)
    assert viewport.selected_object_id == 2


def test_phase84_box_select_assembly_expansion(viewport):
    """Verify box selecting expands to assembly when ASSEMBLY selection mode is active."""
    main_beam = {
        "id": 10,
        "type": "BEAM",
        "cx": 1000.0,
        "cy": 0.0,
        "cz": 0.0,
        "dx": 2000.0,
        "dy": 200.0,
        "dz": 400.0,
        "assembly_mark": "B-1",
        "visible": True
    }
    stiffener = {
        "id": 11,
        "type": "PLATE",
        "cx": 1000.0,
        "cy": 0.0,
        "cz": 500.0,
        "dx": 100.0,
        "dy": 200.0,
        "dz": 20.0,
        "assembly_mark": "B-1",
        "main_part_id": 10,
        "visible": True
    }
    viewport.scene_objects = [main_beam, stiffener]
    viewport.set_selection_mode("ASSEMBLY")

    # Select only the stiffener in crossing box
    pt = viewport._project_3d_to_2d(1000.0, 0.0, 500.0)
    cx = viewport.width() / 2.0 + viewport.camera_pan_x
    cy = viewport.height() / 2.0 + viewport.camera_pan_y
    zm = viewport.zoom_factor
    p0 = QPointF(pt.x() * zm + cx - 30.0, pt.y() * zm + cy - 30.0)
    p1 = QPointF(pt.x() * zm + cx + 30.0, pt.y() * zm + cy + 30.0)

    # Right to left = crossing box
    viewport._finish_box_select(p1, p0, multi_select=False)

    # In ASSEMBLY mode, selecting stiffener must select both main beam and stiffener!
    assert 10 in viewport.selected_object_ids
    assert 11 in viewport.selected_object_ids
