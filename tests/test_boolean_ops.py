import pytest
from core.boolean_ops import CopeCut, Chamfer, BoltHoleArray, Point3D

def test_cope_cut_validation():
    cope = CopeCut(cope_depth=50.0, cope_length=150.0, cope_radius=12.0)
    errors = cope.validate_cope(beam_depth=310.0, beam_tf=9.7)
    assert len(errors) == 0

def test_bolt_hole_array():
    holes = BoltHoleArray(hole_diameter=22.0, positions=[Point3D(0,0,0), Point3D(100,0,0)])
    assert len(holes.positions) == 2
    assert holes.standard_hole_size(20.0) == 22.0

def test_chamfer():
    chamfer = Chamfer(chamfer_x=10.0, chamfer_y=10.0)
    assert chamfer.chamfer_x == 10.0
