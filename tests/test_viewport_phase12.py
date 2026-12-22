"""
test_viewport_phase12.py

Automated Test Suite for Phase 12: Advanced Steel Member Modeling
(Polybeams, Curved Beams, Corner Chamfers/Roundings).
"""

import math
import pytest
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QKeyEvent

from core.polybeam_engine import ChamferType, Chamfer, PolybeamEngine
from gui.dialogs.chamfer_properties_dialog import ChamferPropertiesDialog
from gui.viewport_3d import Viewport3D
from gui.main_window import MainWindow


@pytest.fixture(scope="module")
def qapp():
    return QApplication.instance() or QApplication([])


def test_polybeam_engine_fillet_arc():
    p1 = (0.0, 0.0, 0.0)
    p2 = (1000.0, 0.0, 0.0)
    p3 = (1000.0, 1000.0, 0.0)
    radius = 200.0

    arc = PolybeamEngine.generate_fillet_arc(p1, p2, p3, radius, num_segments=8)
    assert len(arc) == 9  # num_segments + 1
    # Check start and end of arc are on the legs
    assert abs(arc[0][1] - 0.0) < 1.0  # On segment p1->p2
    assert abs(arc[-1][0] - 1000.0) < 1.0  # On segment p2->p3


def test_polybeam_engine_3point_arc():
    p1 = (0.0, 0.0, 0.0)
    p2 = (1000.0, 500.0, 0.0)
    p3 = (2000.0, 0.0, 0.0)

    arc = PolybeamEngine.calculate_3point_arc(p1, p2, p3, num_segments=16)
    assert len(arc) == 17
    # First point matches p1
    assert math.isclose(arc[0][0], 0.0, abs_tol=1e-2)
    assert math.isclose(arc[0][1], 0.0, abs_tol=1e-2)
    # Midpoint matches p2 approximately
    mid = arc[8]
    assert math.isclose(mid[0], 1000.0, abs_tol=50.0)
    # Last point matches p3
    assert math.isclose(arc[-1][0], 2000.0, abs_tol=1e-2)
    assert math.isclose(arc[-1][1], 0.0, abs_tol=1e-2)


def test_polybeam_engine_path_with_chamfers():
    pts = [(0.0, 0.0, 0.0), (2000.0, 0.0, 0.0), (2000.0, 2000.0, 0.0)]
    # No chamfer
    path_straight = PolybeamEngine.generate_polybeam_path(pts, {})
    assert len(path_straight) == 3

    # Fillet Rounding
    chamfers = {1: Chamfer(ChamferType.ROUNDING, x_radius=400.0)}
    path_fillet = PolybeamEngine.generate_polybeam_path(pts, chamfers)
    assert len(path_fillet) > 3

    # Bevel Chamfer
    chamfers_bevel = {1: Chamfer(ChamferType.CHAMFER, x_radius=300.0, y_radius=300.0)}
    path_bevel = PolybeamEngine.generate_polybeam_path(pts, chamfers_bevel)
    assert len(path_bevel) == 4  # Start, cut1, cut2, end


def test_polybeam_engine_swept_faces_and_properties():
    pts = [(0.0, 0.0, 0.0), (3000.0, 0.0, 0.0)]
    faces = PolybeamEngine.generate_swept_faces(pts, dx=300.0, dy=300.0)
    assert len(faces) == 6  # 1 start cap + 4 sides + 1 end cap

    props = PolybeamEngine.calculate_properties(pts, dx=300.0, dy=300.0)
    assert props["length"] == 3000.0
    assert props["volume"] > 0.0
    assert props["weight"] > 0.0


def test_chamfer_properties_dialog(qapp):
    initial_ch = Chamfer(ChamferType.ROUNDING, x_radius=250.0)
    dlg = ChamferPropertiesDialog(vertex_index=2, initial_chamfer=initial_ch)
    assert dlg.vertex_index == 2
    assert dlg.combo_type.currentData() == ChamferType.ROUNDING.value
    assert float(dlg.edit_x.text()) == 250.0

    # Modify
    dlg.edit_x.setText("450.0")
    applied_events = []
    dlg.chamfer_applied.connect(lambda v_idx, data: applied_events.append((v_idx, data)))
    dlg._on_modify()

    assert len(applied_events) == 1
    assert applied_events[0][0] == 2
    assert applied_events[0][1]["type"] == "ROUNDING"
    assert applied_events[0][1]["x_radius"] == 450.0


def test_viewport_polybeam_creation_and_editing(qapp):
    vp = Viewport3D()
    vp.set_tool("CREATE_POLYBEAM")
    assert vp.active_tool == "CREATE_POLYBEAM"

    # Click points
    vp.create_element_at_clicked_location(QPointF(100, 100))
    vp.create_element_at_clicked_location(QPointF(300, 100))
    vp.create_element_at_clicked_location(QPointF(300, 300))
    assert len(vp._polybeam_points) == 3

    # Finish polybeam
    obj = vp._finish_polybeam()
    assert obj is not None
    assert obj["type"] == "POLYBEAM"
    assert len(obj["points"]) == 3
    assert len(obj["faces_3d"]) > 0
    assert obj["length"] > 0.0
    assert vp.active_tool == "SELECT"

    # Apply chamfer rounding to vertex 1
    vp.update_polybeam_chamfer(obj, 1, {"type": "ROUNDING", "x_radius": 300.0, "y_radius": 0.0})
    assert 1 in obj["chamfers"]
    assert len(obj["path_points"]) > 3  # Fillet added intermediate arc vertices


def test_viewport_curved_beam_creation(qapp):
    vp = Viewport3D()
    vp.set_tool("CREATE_CURVED_BEAM")
    assert vp.active_tool == "CREATE_CURVED_BEAM"

    # 3 clicks complete curved beam
    res1 = vp.create_element_at_clicked_location(QPointF(100, 100))
    assert res1 is None
    res2 = vp.create_element_at_clicked_location(QPointF(200, 150))
    assert res2 is None
    res3 = vp.create_element_at_clicked_location(QPointF(300, 100))
    assert res3 is not None
    assert res3["type"] == "CURVED_BEAM"
    assert len(res3["points"]) == 3
    assert len(res3["arc_points"]) > 3
    assert len(res3["faces_3d"]) > 0
    assert vp.active_tool == "SELECT"


def test_viewport_context_menu_polybeam(qapp):
    vp = Viewport3D()
    polybeam = {
        "id": 99,
        "name": "POLYBEAM PB1",
        "type": "POLYBEAM",
        "cx": 100.0, "cy": 100.0, "cz": 0.0,
        "dx": 300.0, "dy": 300.0, "dz": 300.0,
        "points": [(0, 0, 0), (500, 0, 0), (500, 500, 0)],
        "chamfers": {},
        "faces_3d": []
    }
    vp.scene_objects.append(polybeam)
    vp.selected_object_id = 99
    vp.selected_object_ids = [99]

    # Inspect context menu without showing
    menu = vp._show_tekla_context_menu(QPointF(100, 100), QPointF(100, 100), exec_menu=False)
    actions = [a.text() for a in menu.actions()]
    assert any("Corner Chamfer Properties..." in a for a in actions)


def test_main_window_beam_wiring(qapp):
    win = MainWindow()
    assert hasattr(win, "_create_polybeam")
    assert hasattr(win, "_create_curved_beam")

    win._create_polybeam()
    assert win.viewport.active_tool == "CREATE_POLYBEAM"

    win._create_curved_beam()
    assert win.viewport.active_tool == "CREATE_CURVED_BEAM"
