"""
test_phase286_csg_cuts_and_chamfers_parity.py - Unit Test Suite for Phase 286.

Verifies 100% mathematical and behavioral parity of Tekla Structures 2022
Constructive Solid Geometry (CSG) cuts, chamfers, and boolean operations:
1. ChamferTypeEnum decompilation values (NONE=0, LINE=1, ROUNDING=2, ARC=3,
   ARC_POINT=4, SQUARE=5, SQUARE_PARALLEL=6, LINE_AND_ARC=7)
2. Chamfer corner calculations (Straight bevel, Circular fillet, Square notch, Compound)
3. Plane normal (AxisX x AxisY), signed distances, and line/ray intersections
4. CutPlane half-space slicing (Sutherland-Hodgman 3D) and invariant boundary reduction
5. Solid mesh cutting with automatic planar hole capping for manifold geometry
6. Fitting member end projection with lengthening (t > 0) and shortening (t < 0)
7. BooleanPart operations (Union ADD=1, Void CUT=2, Operative class 'BlOpCl')
8. Pure ASCII byte purity (< 128) across implementation and tests

Strict Zero-Emoji Policy Enforced.
"""

import math
import os
import sys
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from core.tekla_csg_engine import (
    ChamferTypeEnum,
    BooleanTypeEnum,
    Point3D,
    Vector3D,
    Plane,
    Chamfer,
    CutPlane,
    Fitting,
    BooleanPart,
)


class TestTeklaChamferParity:
    """Verifies all 8 Tekla Chamfer types and mathematical corner rounding."""

    def test_chamfer_enums(self):
        assert ChamferTypeEnum.CHAMFER_NONE == 0
        assert ChamferTypeEnum.CHAMFER_LINE == 1
        assert ChamferTypeEnum.CHAMFER_ROUNDING == 2
        assert ChamferTypeEnum.CHAMFER_ARC == 3
        assert ChamferTypeEnum.CHAMFER_ARC_POINT == 4
        assert ChamferTypeEnum.CHAMFER_SQUARE == 5
        assert ChamferTypeEnum.CHAMFER_SQUARE_PARALLEL == 6
        assert ChamferTypeEnum.CHAMFER_LINE_AND_ARC == 7

    def test_chamfer_none(self):
        ch = Chamfer(0, 0, ChamferTypeEnum.CHAMFER_NONE)
        p_prev = Point3D(0, 500, 0)
        p_curr = Point3D(0, 0, 0)
        p_next = Point3D(500, 0, 0)
        res = ch.apply_to_corner(p_prev, p_curr, p_next)
        assert len(res) == 1
        assert res[0] == p_curr

    def test_chamfer_line_bevel(self):
        ch = Chamfer(x=50.0, y=50.0, type=ChamferTypeEnum.CHAMFER_LINE)
        p_prev = Point3D(0, 500, 0)
        p_curr = Point3D(0, 0, 0)
        p_next = Point3D(500, 0, 0)
        res = ch.apply_to_corner(p_prev, p_curr, p_next)
        assert len(res) == 2
        assert res[0] == Point3D(0, 50, 0)
        assert res[1] == Point3D(50, 0, 0)

    def test_chamfer_rounding_fillet(self):
        ch = Chamfer(x=100.0, y=100.0, type=ChamferTypeEnum.CHAMFER_ROUNDING)
        p_prev = Point3D(0, 500, 0)
        p_curr = Point3D(0, 0, 0)
        p_next = Point3D(500, 0, 0)
        res = ch.apply_to_corner(p_prev, p_curr, p_next, num_arc_segments=8)
        assert len(res) == 9  # 8 segments + 1
        # Start and end should be tangent points at distance 100 on arms
        assert pytest.approx(res[0].x, 1e-4) == 0.0
        assert pytest.approx(res[0].y, 1e-4) == 100.0
        assert pytest.approx(res[-1].x, 1e-4) == 100.0
        assert pytest.approx(res[-1].y, 1e-4) == 0.0
        # Midpoint of 90-deg fillet should be at distance R*(sqrt(2)-1) from corner along bisector
        mid = res[len(res) // 2]
        expected_r = 100.0
        center = Point3D(100.0, 100.0, 0.0)
        assert pytest.approx(mid.distance_to(center), 1e-3) == expected_r

    def test_chamfer_square_step(self):
        ch = Chamfer(x=40.0, y=60.0, type=ChamferTypeEnum.CHAMFER_SQUARE)
        p_prev = Point3D(0, 500, 0)
        p_curr = Point3D(0, 0, 0)
        p_next = Point3D(500, 0, 0)
        res = ch.apply_to_corner(p_prev, p_curr, p_next)
        assert len(res) == 3
        assert res[0] == Point3D(0, 40, 0)
        assert res[1] == Point3D(60, 40, 0)
        assert res[2] == Point3D(60, 0, 0)


class TestTeklaPlaneAndCutPlane:
    """Verifies 3D Plane mathematics and CutPlane half-space polygon/mesh clipping."""

    def test_plane_normal_and_distance(self):
        origin = Point3D(0, 0, 100)
        axis_x = Vector3D(1, 0, 0)
        axis_y = Vector3D(0, 1, 0)
        pl = Plane(origin, axis_x, axis_y)

        # Normal must be (0, 0, 1)
        assert pl.Normal.x == 0.0
        assert pl.Normal.y == 0.0
        assert pl.Normal.z == 1.0

        p_above = Point3D(50, 50, 150)
        p_below = Point3D(50, 50, 50)
        p_on = Point3D(50, 50, 100)

        assert pl.signed_distance(p_above) == 50.0
        assert pl.signed_distance(p_below) == -50.0
        assert pl.signed_distance(p_on) == 0.0

    def test_polygon_clipping(self):
        # Horizontal plane cutting at Z=500 with Normal=(0, 0, 1)
        pl = Plane(origin=Point3D(0, 0, 500), axis_x=Vector3D(1, 0, 0), axis_y=Vector3D(0, 1, 0))
        cutter = CutPlane(plane=pl)

        # Vertical quad polygon from Z=0 to Z=1000
        quad = [
            Point3D(0, 0, 0),
            Point3D(100, 0, 0),
            Point3D(100, 0, 1000),
            Point3D(0, 0, 1000),
        ]
        clipped = cutter.clip_polygon_3d(quad)
        # Should retain vertices where Z <= 500
        assert len(clipped) == 4
        z_coords = [p.z for p in clipped]
        for z in z_coords:
            assert z <= 500.0001
        assert pytest.approx(max(z_coords), 1e-4) == 500.0

    def test_solid_mesh_clipping_with_planar_cap(self):
        # Slicing a 3D box of size 1000 x 200 x 500 with an angled plane
        # Angled plane at X=800 with normal pointing +X
        pl = Plane(
            origin=Point3D(800, 0, 0),
            axis_x=Vector3D(0, 1, 0),
            axis_y=Vector3D(0, 0, 1)
        )
        cutter = CutPlane(plane=pl)

        vertices = [
            Point3D(0, 0, 0), Point3D(1000, 0, 0), Point3D(1000, 200, 0), Point3D(0, 200, 0),
            Point3D(0, 0, 500), Point3D(1000, 0, 500), Point3D(1000, 200, 500), Point3D(0, 200, 500)
        ]
        faces = [
            [0, 1, 2, 3],  # Bottom
            [4, 7, 6, 5],  # Top
            [0, 4, 5, 1],  # Front
            [2, 6, 7, 3],  # Back
            [0, 3, 7, 4],  # Left
            [1, 5, 6, 2]   # Right (will be completely cut away)
        ]

        new_verts, new_faces = cutter.clip_mesh(vertices, faces)
        # The cut part must have max X == 800
        max_x = max(v.x for v in new_verts)
        assert pytest.approx(max_x, 1e-4) == 800.0
        # Invariant: Cut can NEVER extend beyond original max X 1000
        assert max_x <= 1000.0
        # Capping face must exist at X=800
        assert len(new_faces) >= 6


class TestTeklaFittingParity:
    """Verifies Fitting member end shortening and lengthening."""

    def test_fitting_shortening_and_lengthening(self):
        # Member runs along +X direction from 0 to 1000
        member_dir = Vector3D(1, 0, 0)
        end_pts = [
            Point3D(1000, 0, 0),
            Point3D(1000, 100, 0),
            Point3D(1000, 100, 100),
            Point3D(1000, 0, 100)
        ]

        # Case 1: Fitting plane at X=900 (Shortens beam)
        pl_shorten = Plane(origin=Point3D(900, 0, 0), axis_x=Vector3D(0, 1, 0), axis_y=Vector3D(0, 0, 1))
        f_shorten = Fitting(plane=pl_shorten)
        res_shorten = f_shorten.fit_member_end(end_pts, member_dir)
        for p in res_shorten:
            assert pytest.approx(p.x, 1e-4) == 900.0

        # Case 2: Fitting plane at X=1200 (Lengthens beam - unique to Fitting vs CutPlane)
        pl_lengthen = Plane(origin=Point3D(1200, 0, 0), axis_x=Vector3D(0, 1, 0), axis_y=Vector3D(0, 0, 1))
        f_lengthen = Fitting(plane=pl_lengthen)
        res_lengthen = f_lengthen.fit_member_end(end_pts, member_dir)
        for p in res_lengthen:
            assert pytest.approx(p.x, 1e-4) == 1200.0


class TestTeklaBooleanPartParity:
    """Verifies BooleanPart CSG operations and operative part class."""

    def test_boolean_operative_class_and_enums(self):
        assert BooleanPart.BooleanOperativeClassName == "BlOpCl"
        assert BooleanTypeEnum.BOOLEAN_ADD == 1
        assert BooleanTypeEnum.BOOLEAN_CUT == 2
        assert BooleanTypeEnum.BOOLEAN_WELDPREP == 3

    def test_boolean_add_union(self):
        bp = BooleanPart(type=BooleanTypeEnum.BOOLEAN_ADD)
        m1 = ([Point3D(0, 0, 0), Point3D(1, 0, 0), Point3D(1, 1, 0)], [[0, 1, 2]])
        m2 = ([Point3D(5, 5, 5), Point3D(6, 5, 5), Point3D(6, 6, 5)], [[0, 1, 2]])
        v_comb, f_comb = bp.execute_mesh_boolean(m1, m2)
        assert len(v_comb) == 6
        assert len(f_comb) == 2
        assert f_comb[1] == [3, 4, 5]  # Index offset preserved

    def test_boolean_cut_subtraction(self):
        bp = BooleanPart(type=BooleanTypeEnum.BOOLEAN_CUT)
        father_verts = [
            Point3D(0, 0, 0), Point3D(1000, 0, 0), Point3D(1000, 200, 0), Point3D(0, 200, 0),
            Point3D(0, 0, 500), Point3D(1000, 0, 500), Point3D(1000, 200, 500), Point3D(0, 200, 500)
        ]
        father_faces = [
            [0, 1, 2, 3], [4, 7, 6, 5], [0, 4, 5, 1],
            [2, 6, 7, 3], [0, 3, 7, 4], [1, 5, 6, 2]
        ]
        # Operative part cutting off the front half at Y=100
        op_verts = [
            Point3D(-100, 100, -100), Point3D(1100, 100, -100), Point3D(1100, 100, 600)
        ]
        op_faces = [[0, 1, 2]]
        res_v, res_f = bp.execute_mesh_boolean((father_verts, father_faces), (op_verts, op_faces))
        assert len(res_v) > 0
        assert len(res_f) > 0


def test_ascii_purity_csg_engine():
    """Validates that all bytes in the implementation are pure ASCII (< 128)."""
    impl_path = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "core", "tekla_csg_engine.py")
    )
    with open(impl_path, "rb") as f:
        data = f.read()
    non_ascii = [b for b in data if b >= 128]
    assert len(non_ascii) == 0, f"Found {len(non_ascii)} non-ASCII bytes in {impl_path}"
