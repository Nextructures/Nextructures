"""
test_sprint5_production_tools.py

Unit tests for Reference Model Overlay, Tekla-Style Model Organizer, and Custom Report Engine.
"""

import pytest
from core.reference_model import ReferenceModelManager, ReferenceModel
from core.organizer import ModelOrganizer
from export.custom_reports import CustomReportEngine

def test_model_organizer():
    organizer = ModelOrganizer()
    scene = [
        {"id": 1, "name": "Column C1", "type": "COLUMN", "profile": "W14X82", "material": "A992", "class": "1", "phase": 1, "dx": 260, "dy": 260, "dz": 4000},
        {"id": 2, "name": "Beam B1", "type": "BEAM", "profile": "HEA300", "material": "S355JR", "class": "2", "phase": 1, "dx": 3000, "dy": 290, "dz": 300},
        {"id": 3, "name": "Beam B2", "type": "BEAM", "profile": "HEA300", "material": "S355JR", "class": "2", "phase": 2, "dx": 3000, "dy": 290, "dz": 300}
    ]

    by_type = organizer.group_by_type(scene)
    assert "COLUMN" in by_type
    assert "BEAM" in by_type
    assert len(by_type["BEAM"]) == 2

    by_profile = organizer.group_by_profile(scene)
    assert "HEA300" in by_profile
    assert len(by_profile["HEA300"]) == 2

    by_phase = organizer.group_by_phase(scene)
    assert 1 in by_phase or "1" in by_phase or "Phase 1" in by_phase

def test_reference_model_manager():
    mgr = ReferenceModelManager()
    ref = ReferenceModel(
        id=1,
        name="Architectural Shell",
        filepath="demo_shell.ifc",
        opacity=0.4,
        visible=True,
        objects=[{"id": 101, "name": "Glass Curtain Wall", "type": "WALL"}]
    )
    mgr.add_reference_model(ref)

    assert len(mgr.reference_models) == 1
    active_objs = mgr.get_active_reference_objects()
    assert len(active_objs) == 1
    assert active_objs[0]["name"] == "Glass Curtain Wall"

def test_custom_report_engine():
    engine = CustomReportEngine()
    scene = [
        {"id": 1, "name": "Column C1", "type": "COLUMN", "profile": "W14X82", "material": "A992", "class": "1", "dx": 260, "dy": 260, "dz": 4000},
        {"id": 2, "name": "Beam B1", "type": "BEAM", "profile": "HEA300", "material": "S355JR", "class": "2", "dx": 3000, "dy": 290, "dz": 300}
    ]

    html = engine.generate_material_takeoff_html(scene, project_name="Portal Frame")
    assert "<html" in html.lower() or "<table" in html.lower()
    assert "W14X82" in html
    assert "HEA300" in html
