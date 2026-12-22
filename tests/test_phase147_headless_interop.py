"""
test_phase147_headless_interop.py

Comprehensive unit test suite for Phase 147:
- Tekla Open API 2022 Headless Interop Layer (pytekla)
- Model, ModelInfo, ProjectInfo & WorkPlaneHandler
- Physical Parts: Beam, Column, PolyBeam, ContourPlate
- Fasteners & Connections: BoltArray, Weld
- Assembly Hierarchy: MainPart, Secondaries, AssemblyType & part.GetAssembly()
- Drawing API: DrawingHandler, GADrawing, AssemblyDrawing, SinglePartDrawing
- 3D Geometry: GeometricPlane, CoordinateSystem, Matrix
- Headless Transaction Context Manager
- Strict zero-emoji compliance across all tests and assertions.
"""

import os
import sys
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from pytekla import (
    Model, ModelInfo, ProjectInfo, WorkPlaneHandler,
    Beam, Column, PolyBeam, ContourPlate, ContourPoint, Contour,
    BoltArray, Weld, Assembly, CutPlane, Fitting,
    Point, Vector, GeometricPlane, CoordinateSystem, Matrix,
    DrawingHandler, GADrawing, AssemblyDrawing, SinglePartDrawing
)


def test_model_lifecycle_and_headless_transactions():
    """Verifies Model connection status, info, work plane handler, and context manager."""
    with Model() as model:
        assert model is not None
        info = model.GetModelInfo()
        assert info.ModelName != ""
        p_info = model.GetProjectInfo()
        assert p_info.ProjectNumber != ""

        # Test Work Plane Handler
        wph = model.GetWorkPlaneHandler()
        assert wph is not None
        cs = wph.GetCurrentTransformationPlane()
        assert cs.Origin.X == 0.0

        new_cs = CoordinateSystem(
            origin=Point(100.0, 200.0, 300.0),
            axis_x=Vector(0.0, 1.0, 0.0),
            axis_y=Vector(1.0, 0.0, 0.0)
        )
        wph.SetCurrentTransformationPlane(new_cs)
        assert wph.GetCurrentTransformationPlane().Origin.X == 100.0


def test_physical_parts_crud_headless():
    """Verifies Beam, Column, PolyBeam, ContourPlate creation, insertion, and query."""
    model = Model.GetActiveModel()

    # 1. Beam
    beam = Beam()
    beam.Name = "PRIMARY_BEAM"
    beam.Profile = "W16x40"
    beam.Material = "A992"
    beam.StartPoint = Point(0.0, 0.0, 3000.0)
    beam.EndPoint = Point(6000.0, 0.0, 3000.0)
    assert beam.Insert() is True
    assert beam.Identifier.ID > 0

    # Modify
    beam.Profile = "W18x50"
    assert beam.Modify() is True

    # 2. Column
    col = Column()
    col.Name = "CORNER_COL"
    col.Profile = "W14x90"
    col.Material = "A992"
    col.StartPoint = Point(0.0, 0.0, 0.0)
    col.EndPoint = Point(0.0, 0.0, 4000.0)
    assert col.Insert() is True
    assert col.Identifier.ID > 0

    # 3. PolyBeam
    pbeam = PolyBeam()
    pbeam.Name = "CURVED_CHORD"
    pbeam.Profile = "HEA200"
    pbeam.Contour.AddContourPoint(Point(0.0, 0.0, 0.0))
    pbeam.Contour.AddContourPoint(Point(2000.0, 500.0, 0.0))
    pbeam.Contour.AddContourPoint(Point(4000.0, 0.0, 0.0))
    assert pbeam.Insert() is True
    assert pbeam.Identifier.ID > 0

    # 4. ContourPlate
    plate = ContourPlate()
    plate.Name = "BASE_PL"
    plate.Profile = "PL25"
    plate.Contour.AddContourPoint(Point(-200.0, -200.0, 0.0))
    plate.Contour.AddContourPoint(Point(200.0, -200.0, 0.0))
    plate.Contour.AddContourPoint(Point(200.0, 200.0, 0.0))
    plate.Contour.AddContourPoint(Point(-200.0, 200.0, 0.0))
    assert plate.Insert() is True
    assert plate.Identifier.ID > 0

    # Selector query
    selector = model.GetModelObjectSelector()
    all_objs = selector.GetAllObjects()
    assert len(all_objs) >= 4

    beams = selector.GetObjectsByType("BEAM")
    assert len(beams) >= 1


def test_fasteners_and_connections_headless():
    """Verifies BoltArray and Weld creation connecting physical parts."""
    model = Model.GetActiveModel()

    col = Column()
    col.StartPoint = Point(1000.0, 0.0, 0.0)
    col.EndPoint = Point(1000.0, 0.0, 4000.0)
    col.Insert()

    beam = Beam()
    beam.StartPoint = Point(1000.0, 0.0, 3000.0)
    beam.EndPoint = Point(5000.0, 0.0, 3000.0)
    beam.Insert()

    # Bolt Array
    bolts = BoltArray()
    bolts.PartToBeBolted = col
    bolts.PartToBoltTo = beam
    bolts.BoltSize = 24.0
    bolts.BoltStandard = "A325"
    bolts.FirstPosition = Point(1000.0, 0.0, 3000.0)
    bolts.SecondPosition = Point(1000.0, 0.0, 3100.0)
    assert bolts.Insert() is True
    assert bolts.Identifier.ID > 0

    # Weld
    weld = Weld()
    weld.MainObject = col
    weld.SecondaryObject = beam
    weld.SizeAbove = 8.0
    weld.WorkshopWeld = True
    assert weld.Insert() is True
    assert weld.Identifier.ID > 0


def test_assembly_hierarchy_headless():
    """Verifies Assembly container, main part, secondaries, and part.GetAssembly()."""
    model = Model.GetActiveModel()

    main_col = Column()
    main_col.Profile = "W14x132"
    main_col.Insert()

    stiffener1 = ContourPlate()
    stiffener1.Profile = "PL16"
    stiffener1.Insert()

    stiffener2 = ContourPlate()
    stiffener2.Profile = "PL16"
    stiffener2.Insert()

    # Create Assembly
    assembly = Assembly()
    assembly.AssemblyNumber = "C101"
    assembly.AssemblyType = Assembly.AssemblyTypeEnum.STEEL
    assembly.SetMainPart(main_col)
    assembly.Add(stiffener1)
    assembly.Add(stiffener2)
    assert assembly.Insert() is True

    # Check assembly methods
    assert assembly.GetMainPart() == main_col
    secondaries = assembly.GetSecondaries()
    assert len(secondaries) == 2
    assert stiffener1 in secondaries
    assert stiffener2 in secondaries

    # Check part reverse lookup
    assert main_col.GetAssembly() == assembly
    assert stiffener1.GetAssembly() == assembly


def test_3d_geometry_primitives():
    """Verifies GeometricPlane, CoordinateSystem, Matrix mathematical calculations."""
    pt = Point(10.0, 20.0, 30.0)
    normal = Vector(0.0, 0.0, 1.0)
    plane = GeometricPlane(origin=Point(0.0, 0.0, 0.0), normal=normal)

    # Distance to plane along Z
    assert plane.DistanceToPoint(pt) == 30.0

    # Coordinate System
    cs = CoordinateSystem(origin=Point(0.0, 0.0, 0.0), axis_x=Vector(1.0, 0.0, 0.0), axis_y=Vector(0.0, 1.0, 0.0))
    assert cs.AxisZ == Vector(0.0, 0.0, 1.0)

    # Matrix translation
    mat = Matrix.CreateTranslation(5.0, 10.0, 15.0)
    transformed = mat.Transform(pt)
    assert transformed.X == 15.0
    assert transformed.Y == 30.0
    assert transformed.Z == 45.0


def test_drawing_handler_headless():
    """Verifies DrawingHandler, DrawingEnumerator, and drawing types."""
    dh = DrawingHandler()
    assert dh is not None

    ga_dwg = GADrawing({"id": 1, "name": "Erection Plan Elevation", "scale": "1:100"})
    assert ga_dwg.Scale == "1:100"

    ass_dwg = AssemblyDrawing({"id": 2, "name": "Assembly C101", "mark": "C101"})
    assert ass_dwg.Mark == "C101"

    sp_dwg = SinglePartDrawing({"id": 3, "name": "Plate w1", "mark": "w1"})
    assert sp_dwg.Mark == "w1"
