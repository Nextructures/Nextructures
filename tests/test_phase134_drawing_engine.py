import os
import pytest
from drawings.single_part_drawing import SinglePartDrawingEngine, SinglePartData
from drawings.assembly_drawing import AssemblyDrawingEngine, AssemblyData, SecondaryPartData
from drawings.drawing_template import DrawingTemplate, TemplateType, DrawingTemplateLibrary
from drawings.drawing_engine import DrawingEngine, PaperSize

def test_single_part_drawing_generation():
    """Verify Tekla Single-Part Detail Drawing (W-Drawing) generation."""
    sp_engine = SinglePartDrawingEngine()
    model_obj = {
        "id": 1,
        "name": "BEAM",
        "type": "BEAM",
        "profile": "HEA300",
        "material": "S355JR",
        "dx": 5000.0,
        "dy": 300.0,
        "dz": 290.0,
        "holes": [{"x": 100.0, "y": 75.0, "diameter": 22.0}]
    }
    
    dwg = sp_engine.generate_drawing(model_obj)
    views = dwg["views"]
    assert "front" in views
    assert "top" in views
    assert "end" in views
    assert views["front"]["real_length"] == 5000.0
    
    dims = dwg["dimensions"]
    assert len(dims) >= 2  # Running chain and overall dimension
    
    marks = dwg["part_marks"]
    assert len(marks) >= 1

def test_assembly_shop_drawing_generation():
    """Verify Tekla Assembly Shop Drawing (A-Drawing) generation with attached secondaries."""
    ass_engine = AssemblyDrawingEngine()
    column_obj = {
        "id": 10,
        "name": "COLUMN C1",
        "type": "COLUMN",
        "profile": "HEA300",
        "material": "S355JR",
        "dz": 4000.0,
        "dx": 300.0,
        "dy": 300.0,
    }
    
    ass = ass_engine.extract_from_model_assembly(column_obj, assembly_mark="C1")
    assert ass.assembly_mark == "A-C1"
    assert len(ass.secondary_parts) >= 1  # Baseplate fitting
    
    dwg = ass_engine.generate_drawing(column_obj, assembly_mark="C1")
    views = dwg["views"]
    assert "front" in views
    assert "top" in views
    assert "end" in views
    assert len(views["front"]["secondaries"]) >= 1
    
    dims = dwg["dimensions"]
    assert len(dims) >= 2
    
    bom = dwg["bom_table"]
    assert len(bom) >= 2  # Main column + attached fitting

def test_drawing_template_types():
    """Verify Tekla drawing template library types and defaults."""
    lib = DrawingTemplateLibrary()
    templates = lib.list_templates()
    assert len(templates) >= 3
    
    cu_tmpl = DrawingTemplate(
        template_id="CU_STD",
        name="Cast Unit Standard (C)",
        drawing_type=TemplateType.CAST_UNIT.value,
        default_paper_size="A2"
    )
    lib.register_template(cu_tmpl)
    
    retrieved = lib.get_template("CU_STD")
    assert retrieved is not None
    assert retrieved.drawing_type == TemplateType.CAST_UNIT.value

def test_zero_emojis_in_phase134_sources():
    """Enforce strict zero emoji policy across drawing sources."""
    files = [
        os.path.join(os.path.dirname(__file__), "..", "drawings", "single_part_drawing.py"),
        os.path.join(os.path.dirname(__file__), "..", "drawings", "assembly_drawing.py"),
        os.path.join(os.path.dirname(__file__), "..", "drawings", "drawing_template.py"),
        __file__
    ]
    for fpath in files:
        with open(fpath, "r", encoding="utf-8") as f:
            content = f.read()
        for ch in content:
            code = ord(ch)
            is_emoji = (code >= 0x1F000) or (0x2600 <= code <= 0x27BF) or (0x2B50 <= code <= 0x2B55)
            assert not is_emoji, f"Forbidden emoji U+{code:04X} found in {fpath}"
