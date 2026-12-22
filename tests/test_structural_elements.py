import pytest
from core.structural_elements import StructuralBeam, StructuralColumn, ContourPlate, Point3D, Assembly

def test_point_math():
    p1 = Point3D(100, 200, 300)
    p2 = Point3D(50, 50, 50)
    p3 = Point3D(p1.x + p2.x, p1.y + p2.y, p1.z + p2.z)
    assert p3.x == 150
    assert p3.y == 250
    assert p3.z == 350
    assert p1.distance_to(Point3D(0, 0, 0)) > 0

def test_beam_creation():
    start = Point3D(0, 0, 0)
    end = Point3D(5000, 0, 0)
    beam = StructuralBeam(start, end)
    beam.profile_string = "W14X90"
    beam.material_string = "A992"
    assert beam.length == 5000.0
    assert beam.profile_string == "W14X90"
    assert beam.material_string == "A992"

def test_column_creation():
    start = Point3D(0, 0, 0)
    end = Point3D(0, 0, 3000)
    column = StructuralColumn(start, end)
    column.profile_string = "W14X90"
    column.material_string = "A992"
    assert column.length == 3000.0

def test_plate_creation():
    plate = ContourPlate()
    pts = [Point3D(0,0,0), Point3D(100,0,0), Point3D(100,100,0), Point3D(0,100,0)]
    for pt in pts:
        plate.add_contour_point(pt)
    assert len(plate.contour_points) == 4

def test_assembly_linking():
    beam = StructuralBeam(Point3D(0,0,0), Point3D(5000,0,0))
    plate = ContourPlate()
    assembly = Assembly(name="A1", main_part=beam)
    assembly.add_secondary(plate)
    assert len(assembly.secondaries) == 1
    assert assembly.main_part == beam
