import os
import math
import pytest
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt, QPoint, QPointF
from PySide6.QtGui import QPainter, QImage, QColor

from core.grid_system import (
    GridSystem,
    parse_tekla_coordinate_string,
    format_tekla_coordinate_string
)
from core.radial_grid import RadialGrid
from core.snap_engine import SnapEngine, SnapType
from gui.viewport_3d import Viewport3D
from gui.dialogs.grid_properties_dialog import GridPropertiesDialog
from gui.main_window import MainWindow

@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance()
    if not app:
        app = QApplication([])
    return app


def test_tekla_coordinate_parsing_and_formatting():
    """Verify Tekla Structures space-delimited repetition multiplier syntax."""
    # 1. Multiplier syntax '6000*3' (6000 repeated 3 times)
    coords1 = parse_tekla_coordinate_string("0.00 6000.00*3 8000.00")
    expected1 = [0.0, 6000.0, 12000.0, 18000.0, 26000.0]
    assert len(coords1) == len(expected1)
    for c, e in zip(coords1, expected1):
        assert abs(c - e) < 1e-3

    # 2. Reverse multiplier syntax '3*6000.00'
    coords2 = parse_tekla_coordinate_string("0.00 3*6000.00")
    expected2 = [0.0, 6000.0, 12000.0, 18000.0]
    assert len(coords2) == len(expected2)
    for c, e in zip(coords2, expected2):
        assert abs(c - e) < 1e-3

    # 3. Formatting cumulative coordinates into Tekla increment + multiplier string
    formatted = format_tekla_coordinate_string([0.0, 6000.0, 12000.0, 18000.0, 26000.0])
    assert "6000.00*3" in formatted
    assert "8000.00" in formatted

    # 4. Roundtrip serialization
    coords_rt = parse_tekla_coordinate_string(formatted)
    assert len(coords_rt) == len(expected1)
    for c, e in zip(coords_rt, expected1):
        assert abs(c - e) < 1e-3


def test_radial_grid_math_and_intersections():
    """Verify parametric Radial Polar Grid coordinate math, rays, arcs, and intersections."""
    rgrid = RadialGrid(
        origin=(0.0, 0.0, 0.0),
        radii=[0.0, 3000.0, 6000.0],
        angles=[0.0, 45.0, 90.0],
        elevations=[0.0, 4000.0],
        ring_labels=["R0", "R1", "R2"],
        ray_labels=["1", "2", "3"],
        elevation_labels=["+0.00", "+4.00"]
    )

    # 1. Intersections calculation
    # Radii: 3, Angles: 3, Elevations: 2 -> 3 * 3 * 2 = 18 intersections
    intersections = rgrid.get_intersections()
    assert len(intersections) == 18

    # Verify specific intersection: Radius=3000, Angle=0.0, Z=0.0 -> (3000.0, 0.0, 0.0)
    p0 = next((p for p in intersections if p["ring_label"] == "R1" and p["ray_label"] == "1" and p["point"][2] == 0.0), None)
    assert p0 is not None
    assert abs(p0["point"][0] - 3000.0) < 1e-3
    assert abs(p0["point"][1] - 0.0) < 1e-3

    # Verify Angle=90.0, Radius=6000 -> (0.0, 6000.0, 0.0)
    p90 = next((p for p in intersections if p["ring_label"] == "R2" and p["ray_label"] == "3" and p["point"][2] == 0.0), None)
    assert p90 is not None
    assert abs(p90["point"][0] - 0.0) < 1e-3
    assert abs(p90["point"][1] - 6000.0) < 1e-3

    # 2. Ray segments
    ray_segs = rgrid.get_ray_segments()
    assert len(ray_segs) == 3 * 2  # 3 rays * 2 elevations
    for ray in ray_segs:
        assert len(ray["start"]) == 3
        assert len(ray["end"]) == 3

    # 3. Arc segments (for non-zero radii: R1, R2 at 2 elevations = 4 arcs)
    arc_segs = rgrid.get_arc_segments(segments_per_arc=16)
    assert len(arc_segs) == 4
    for arc in arc_segs:
        assert len(arc["points"]) == 17  # 16 segments -> 17 points

    # 4. Snap to grid
    snapped = rgrid.snap_to_grid((3010.0, 10.0, 0.0), tolerance=100.0)
    assert snapped is not None
    assert abs(snapped[0] - 3000.0) < 1e-3
    assert abs(snapped[1] - 0.0) < 1e-3

    # 5. Serialization roundtrip
    d = rgrid.to_dict()
    rgrid2 = RadialGrid.from_dict(d)
    assert rgrid2.radii == rgrid.radii
    assert rgrid2.angles == rgrid.angles
    assert rgrid2.elevations == rgrid.elevations


def test_grid_properties_dialog_ui(qapp):
    """Verify Tekla Grid Properties Dialog layout, tabs, data loading, and editing."""
    grid_sys = GridSystem(
        origin=(0.0, 0.0, 0.0),
        x_coords=[0.0, 6000.0, 12000.0],
        y_coords=[0.0, 6000.0],
        z_coords=[0.0, 4000.0],
        x_labels=["1", "2", "3"],
        y_labels=["A", "B"],
        z_labels=["+0.00", "+4.00"],
        magnetic=True
    )
    rgrid = RadialGrid(
        origin=(0.0, 0.0, 0.0),
        radii=[0.0, 3000.0, 6000.0],
        angles=[0.0, 45.0, 90.0],
        elevations=[0.0, 4000.0]
    )

    dlg = GridPropertiesDialog(grid_system=grid_sys, radial_grid=rgrid, parent=None)
    assert dlg.tab_widget.count() == 2
    assert dlg.tab_widget.tabText(0) == "Rectilinear Grid"
    assert dlg.tab_widget.tabText(1) == "Radial Polar Grid"

    # Verify rectilinear fields populated
    assert "6000.00" in dlg.edit_rect_x.text()
    assert "1 2 3" in dlg.edit_rect_lbl_x.text()
    assert dlg.chk_rect_magnetic.isChecked()

    # Modify values and retrieve
    dlg.edit_rect_x.setText("0.00 7000.00*2")
    dlg.edit_rect_lbl_x.setText("X1 X2 X3")
    new_rect = dlg.get_rectilinear_grid()
    assert len(new_rect.x_coords) == 3
    assert abs(new_rect.x_coords[1] - 7000.0) < 1e-3
    assert abs(new_rect.x_coords[2] - 14000.0) < 1e-3
    assert new_rect.x_labels == ["X1", "X2", "X3"]

    # Switch to Radial tab and retrieve
    dlg.tab_widget.setCurrentIndex(1)
    new_radial = dlg.get_radial_grid()
    assert len(new_radial.radii) == 3
    assert len(new_radial.angles) == 3


def test_snap_engine_radial_and_rectilinear(qapp):
    """Verify SnapEngine finds intersections and points on radial and rectilinear grids."""
    snap_eng = SnapEngine()
    rgrid = RadialGrid(
        origin=(0.0, 0.0, 0.0),
        radii=[0.0, 4000.0],
        angles=[0.0, 90.0],
        elevations=[0.0]
    )

    # Intersection is at (4000.0, 0.0, 0.0)
    snaps = snap_eng.get_snap_points([], target_z=0.0, radial_grid=rgrid)
    found_inter = any(abs(sp.x - 4000.0) < 1e-2 and abs(sp.y) < 1e-2 for sp in snaps)
    assert found_inter

    # Test find_closest_snap with projection functions
    def proj(x, y, z):
        return QPointF(x / 10.0 + 500.0, y / 10.0 + 500.0)

    def unproj(pt, target_z=0.0):
        return ((pt.x() - 500.0) * 10.0, (pt.y() - 500.0) * 10.0, target_z)

    # Click near (4000, 0) in screen coords -> (900, 500)
    closest = snap_eng.find_closest_snap(
        QPointF(902.0, 501.0),
        proj,
        unproj,
        [],
        target_z=0.0,
        radial_grid=rgrid
    )
    assert abs(closest.x - 4000.0) < 1e-2
    assert abs(closest.y) < 1e-2


def test_viewport_grid_creation_and_rendering(qapp):
    """Verify Viewport3D CREATE_GRID and CREATE_RADIAL_GRID lifecycle and rendering."""
    os.environ["PYTEST_CURRENT_TEST"] = "1"
    vp = Viewport3D()
    vp.resize(800, 600)

    # 1. CREATE_GRID tool
    vp.set_tool("CREATE_GRID")
    assert vp.active_tool == "CREATE_GRID"
    res1 = vp.create_element_at_clicked_location(0.0, 0.0, 0.0)
    assert res1 is not None
    assert res1["type"] == "GRID"
    assert vp.active_grid_system is not None
    assert len(vp._grid_system) > 0

    # 2. CREATE_RADIAL_GRID tool
    vp.set_tool("CREATE_RADIAL_GRID")
    assert vp.active_tool == "CREATE_RADIAL_GRID"
    res2 = vp.create_element_at_clicked_location(100.0, 200.0, 0.0)
    assert res2 is not None
    assert res2["type"] == "RADIAL_GRID"
    assert vp._radial_grid is not None
    assert vp._radial_grid.origin == (100.0, 200.0, 0.0)

    # 3. Render viewport to verify no exceptions during paint
    img = QImage(800, 600, QImage.Format.Format_ARGB32)
    img.fill(QColor("#1e293b"))
    painter = QPainter(img)
    vp._draw_grid_floor(painter)
    vp._draw_snap_preview(painter)
    painter.end()


def test_magnetic_grid_constraints(qapp):
    """Verify magnetic grid plane constraints move structural members when grid lines move."""
    vp = Viewport3D()
    vp.scene_objects = [
        {
            "id": 1,
            "type": "BEAM",
            "cx": 6000.0,
            "cy": 3000.0,
            "cz": 4000.0,
            "dx": 6000.0,
            "dy": 200.0,
            "dz": 300.0,
            "start_point": (6000.0, 0.0, 4000.0),
            "end_point": (6000.0, 6000.0, 4000.0)
        }
    ]

    old_grid = GridSystem(
        origin=(0.0, 0.0, 0.0),
        x_coords=[0.0, 6000.0, 12000.0],
        y_coords=[0.0, 6000.0],
        z_coords=[0.0, 4000.0],
        magnetic=True
    )
    vp.active_grid_system = old_grid

    new_grid = GridSystem(
        origin=(0.0, 0.0, 0.0),
        x_coords=[0.0, 7500.0, 13500.0],  # 6000 moved to 7500 (+1500)
        y_coords=[0.0, 6000.0],
        z_coords=[0.0, 4000.0],
        magnetic=True
    )

    vp.set_active_grid_system(new_grid, magnetic=True)

    # Verify beam was shifted +1500 along X
    beam = vp.scene_objects[0]
    assert abs(beam["cx"] - 7500.0) < 1e-3
    assert abs(beam["start_point"][0] - 7500.0) < 1e-3
    assert abs(beam["end_point"][0] - 7500.0) < 1e-3


def test_main_window_grid_wiring(qapp):
    """Verify MainWindow ribbon, menus, and Quick Launch grid command integrations."""
    os.environ["PYTEST_CURRENT_TEST"] = "1"
    win = MainWindow()
    assert hasattr(win, "_create_rectilinear_grid")
    assert hasattr(win, "_create_radial_grid")
    assert hasattr(win, "_open_grid_properties")

    # Call actions
    win._create_rectilinear_grid()
    assert win.viewport.active_tool == "CREATE_GRID"

    win._create_radial_grid()
    assert win.viewport.active_tool == "CREATE_RADIAL_GRID"

    win._open_grid_properties()
    # No crash and tool returned
