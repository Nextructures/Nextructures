import os
import pytest
from core.assembly_numbering import AssemblyNumberingEngine, DeltaCategory, compute_numbering_deltas

def test_cast_unit_and_assembly_marks():
    """Verify Tekla 2022 Cast Unit (CU) and steel assembly marks."""
    engine = AssemblyNumberingEngine(length_tolerance=1.0, hole_tolerance=1.0)
    
    scene = [
        # Steel column assembly
        {"id": 1, "type": "COLUMN", "name": "STEEL_COL", "profile": "HEA300", "material": "S355JR", "dx": 3000, "dy": 300, "dz": 300, "is_main": True},
        {"id": 2, "type": "PLATE", "name": "BASE_PL", "profile": "PL25*400*400", "material": "S355JR", "dx": 25, "dy": 400, "dz": 400, "parent_id": 1},
        
        # Concrete Cast Unit (Beam & Footing)
        {"id": 3, "type": "CAST_UNIT", "name": "CONC_BEAM", "profile": "400*600", "material": "C30/37", "dx": 6000, "dy": 400, "dz": 600, "is_main": True},
        {"id": 4, "type": "CONCRETE_COLUMN", "name": "PRECAST_COL", "profile": "500*500", "material": "C35/45", "dx": 4000, "dy": 500, "dz": 500, "is_main": True},
        {"id": 5, "type": "PAD_FOOTING", "name": "FOUNDATION", "profile": "1500*1500*600", "material": "C25/30", "dx": 1500, "dy": 1500, "dz": 600, "is_main": True},
    ]
    
    part_map, ass_map = engine.assign_numbering(scene)
    
    # Assert steel assembly prefix
    assert ass_map[1].startswith("C")
    # Assert Cast Unit prefix
    assert ass_map[3].startswith("CU")
    # Assert Precast Column prefix
    assert ass_map[4].startswith("CC")
    # Assert Footing prefix
    assert ass_map[5].startswith("F")

def test_preliminary_numbers_assignment():
    """Verify preliminary numbering generation for fast shop estimations."""
    engine = AssemblyNumberingEngine()
    
    scene = [
        {"id": "b1", "type": "BEAM", "name": "ROOF_BEAM", "profile": "IPE300"},
        {"id": "b2", "type": "BEAM", "name": "ROOF_BEAM", "profile": "IPE300"},
        {"id": "c1", "type": "COLUMN", "name": "MAIN_COL", "profile": "HEA260"},
    ]
    
    prelim = engine.assign_preliminary_numbers(scene, prefix_separator="-")
    
    assert prelim["b1"]["preliminary_mark"] == "w-1"
    assert prelim["b1"]["preliminary_assembly_mark"] == "B-1"
    assert prelim["b2"]["preliminary_mark"] == "w-2"
    assert prelim["b2"]["preliminary_assembly_mark"] == "B-2"
    assert prelim["c1"]["preliminary_assembly_mark"] == "C-1"
    
    # Check mutated in place
    assert scene[0]["preliminary_mark"] == "w-1"
    assert scene[1]["preliminary_mark"] == "w-2"

def test_hole_tolerance_normalization():
    """Verify that hole coordinate variations within tolerance generate identical hashes."""
    engine = AssemblyNumberingEngine(length_tolerance=1.0, hole_tolerance=2.0)
    
    obj_a = {
        "id": 10,
        "type": "BEAM",
        "profile": "IPE300",
        "material": "S355JR",
        "dx": 6000,
        "dy": 150,
        "dz": 300,
        "holes": [[100.0, 50.0], [200.0, 50.0]]
    }
    obj_b = {
        "id": 11,
        "type": "BEAM",
        "profile": "IPE300",
        "material": "S355JR",
        "dx": 6000,
        "dy": 150,
        "dz": 300,
        "holes": [[100.4, 49.8], [200.2, 50.3]]  # Within 2mm tolerance
    }
    
    hash_a = engine.compute_part_geometry_hash(obj_a)
    hash_b = engine.compute_part_geometry_hash(obj_b)
    
    assert hash_a == hash_b

def test_no_emojis_in_numbering_engine():
    """Enforce strict zero-emoji requirement in core assembly numbering."""
    file_path = os.path.join(os.path.dirname(__file__), "..", "core", "assembly_numbering.py")
    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read()
        
    for ch in content:
        code = ord(ch)
        is_emoji = (code >= 0x1F000) or (0x2600 <= code <= 0x27BF) or (0x2B50 <= code <= 0x2B55)
        assert not is_emoji, f"Found forbidden emoji code point U+{code:04X} in assembly_numbering.py"
