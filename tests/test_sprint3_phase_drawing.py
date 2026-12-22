"""
test_sprint3_phase_drawing.py

Unit tests for Construction Phase Manager and 2D GA Drawing Automation.
"""

import pytest
from core.phase_manager import PhaseManager, Phase
from drawings.drawing_engine import GADrawingGenerator, AssemblyDrawingGenerator

def test_phase_manager():
    pm = PhaseManager()
    phases = pm.get_phases()
    assert len(phases) >= 2
    
    new_p = pm.add_phase(3, "Phase 3 - Roof Structure", "Roof framing")
    assert new_p.number == 3
    assert len(pm.get_phases()) >= 3

    scene = [
        {"id": 1, "name": "C1", "phase": 1},
        {"id": 2, "name": "B1", "phase": 2}
    ]
    pm.assign_elements_to_phase(scene, [1], 3)
    assert scene[0]["phase"] == 3

    p3_objs = pm.filter_objects_by_phase(scene, 3)
    assert len(p3_objs) == 1
    assert p3_objs[0]["name"] == "C1"

def test_ga_drawing_generator():
    gen = GADrawingGenerator()
    scene = [
        {"id": 1, "name": "Column C1", "type": "COLUMN", "profile": "W14X82", "cx": 0, "cy": 0, "cz": 2000, "dx": 260, "dy": 260, "dz": 4000},
        {"id": 2, "name": "Beam B1", "type": "BEAM", "profile": "HEA300", "cx": 1500, "cy": 0, "cz": 4000, "dx": 3000, "dy": 290, "dz": 300}
    ]
    drawing = gen.generate_ga_plan(scene, project_name="Test Frame")
    
    assert drawing["drawing_number"] == "GA-001"
    assert len(drawing["members"]) == 2
    assert len(drawing["grid_lines"]) >= 2
    assert len(drawing["dimensions"]) >= 1
    assert len(drawing["bom_table"]) >= 2

def test_assembly_drawing_generator():
    gen = AssemblyDrawingGenerator()
    main_part = {"id": 1, "name": "Column C1", "type": "COLUMN", "profile": "W14X82", "dx": 260, "dy": 260, "dz": 4000}
    drawing = gen.generate_assembly_drawing(main_part)
    
    assert "A-" in drawing["drawing_number"]
    assert len(drawing["bom_table"]) >= 1
