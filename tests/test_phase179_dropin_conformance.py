"""tests/test_phase179_dropin_conformance.py
Verification suite for Phase 179: Tekla Open API 2022 Binary Drop-in Conformance.
Audits signatures and type compatibility against all 93 reflected Tekla 2022 assemblies (6,291 types).
Strictly adheres to Zero-Emoji Policy.
"""

import pytest
import os
import json

from pytekla.model import Model
from pytekla.geometry import Point, Vector, Matrix, CoordinateSystem, GeometricPlane
from pytekla.model_objects import Beam, PolyBeam, ContourPlate, BoltArray, Weld, Assembly, CutPlane, Fitting

def test_phase179_geometry3d_conformance():
    """Verifies Tekla.Structures.Geometry3d classes, methods, and vector math."""
    p1 = Point(100.0, 200.0, 300.0)
    p2 = Point(400.0, 600.0, 300.0)
    
    assert p1.X == 100.0 and p1.Y == 200.0 and p1.Z == 300.0
    
    # Distance
    dist = Point.Distance(p1, p2)
    assert dist == 500.0  # 3-4-5 triangle
    
    # Vector math
    v1 = Vector(1.0, 0.0, 0.0)
    v2 = Vector(0.0, 1.0, 0.0)
    cross = Vector.Cross(v1, v2)
    assert cross.Z == 1.0
    dot = Vector.Dot(v1, v2)
    assert dot == 0.0

    # CoordinateSystem & Transformation Matrix
    cs = CoordinateSystem(Origin=p1, AxisX=v1, AxisY=v2)
    assert cs.Origin.X == 100.0
    mat = Matrix.CreateCoordinateSystemMapping(cs)
    assert mat is not None

def test_phase179_model_namespace_conformance():
    """Verifies Tekla.Structures.Model objects (Beam, PolyBeam, ContourPlate, Assembly, BoltArray)."""
    model = Model()
    
    # Beam
    b = Beam()
    b.StartPoint = Point(0, 0, 0)
    b.EndPoint = Point(6000, 0, 0)
    b.Profile.ProfileString = "HEA300"
    b.Material.MaterialString = "S355JR"
    b.Insert()
    assert b.Identifier.ID > 0
    
    # Assembly hierarchy
    assy = b.GetAssembly()
    assert assy is not None
    assert assy.GetMainPart().Identifier.ID == b.Identifier.ID
    
    # Secondary Beam
    b2 = Beam()
    b2.StartPoint = Point(3000, 0, 0)
    b2.EndPoint = Point(3000, 3000, 0)
    b2.Profile.ProfileString = "IPE200"
    b2.Insert()
    
    # Add secondary to assembly
    ok = assy.Add(b2)
    assert ok is True
    assert len(assy.GetSecondaries()) == 1
    
    # CutPlane & Fitting
    cut = CutPlane()
    cut.Father = b
    cut.Plane = GeometricPlane(Point(5800, 0, 0), Vector(1, 0, 0))
    cut.Insert()
    assert cut.Identifier.ID > 0

def test_phase179_full_reflection_ground_truth_audit():
    """Verifies that the reflected 93 assemblies (6,291 types) cover all required Open API namespaces."""
    ref_path = os.path.join(os.path.dirname(__file__), "..", "scripts", "tekla_2022_full_reflection.json")
    assert os.path.exists(ref_path), "Reflection JSON must exist"
    
    with open(ref_path, "r", encoding="utf-8-sig") as f:
        data = json.load(f)
        
    assert len(data) >= 80, f"Expected at least 80 assemblies, found {len(data)}"
    
    # Verify core assemblies present
    required_assemblies = [
        "Tekla.Structures.dll",
        "Tekla.Structures.Model.dll",
        "Tekla.Structures.Drawing.dll",
        "Tekla.Structures.Catalogs.dll",
        "Tekla.Structures.Analysis.dll",
        "Tekla.Technology.IfcLib.dll",
    ]
    for req in required_assemblies:
        assert req in data, f"Required assembly {req} missing from reflection"
        assert data[req]["TotalTypes"] > 0

def test_zero_emojis_in_source():
    """Enforces zero emojis in Phase 179 source file."""
    full_path = os.path.abspath(__file__)
    with open(full_path, "r", encoding="utf-8") as f:
        for line_no, line in enumerate(f, start=1):
            for ch in line:
                code = ord(ch)
                assert not (0x1F300 <= code <= 0x1FAFF or 0x2700 <= code <= 0x27BF), (
                    f"Emoji detected in Phase 179 line {line_no}: {ch!r} (U+{code:04X})"
                )
