import os
import tempfile
import pytest

from export.rebar_bvbs_exporter import RebarBVBSExporter, RebarBar
from export.rebar_bvbs_parser import RebarBVBSParser
from core.rebar_assembly_engine import RebarAssemblyEngine

def test_bvbs_standard_bar_types_and_checksum():
    """Verify BVBS record creation for standard bar shapes and checksum calculation."""
    exporter = RebarBVBSExporter()
    
    bars = [
        exporter.create_straight_bar(mark="B1", diameter=20.0, length=4000.0, quantity=4),
        exporter.create_l_bar(mark="B2", diameter=16.0, leg1=500.0, leg2=2500.0, angle=90.0, quantity=8),
        exporter.create_u_stirrup(mark="S1", diameter=10.0, width=300.0, height=500.0, quantity=20),
        exporter.create_closed_tie(mark="T1", diameter=10.0, width=320.0, height=320.0, quantity=15)
    ]
    
    bvbs_str = exporter.export_bvbs(bars, project_name="TEST_BVBS_PROJ")
    assert "BF2D" in bvbs_str
    assert "p@B1@" in bvbs_str
    assert "d@20@" in bvbs_str
    assert "n@4@" in bvbs_str
    assert "C@" in bvbs_str  # Checksum field present
    
    # Round-trip parse
    parsed_bars = RebarBVBSParser.parse_string(bvbs_str)
    assert len(parsed_bars) == 4
    assert parsed_bars[0].mark == "B1"
    assert parsed_bars[0].diameter == 20.0
    assert parsed_bars[0].quantity == 4
    assert len(parsed_bars[0].legs) == 1
    assert parsed_bars[0].legs[0] == 4000.0
    
    # Check closed tie legs and angles
    tie = parsed_bars[3]
    assert tie.mark == "T1"
    assert tie.diameter == 10.0
    assert tie.quantity == 15
    assert len(tie.legs) == 6
    assert len(tie.angles) == 5

def test_rebar_assembly_to_bvbs_export():
    """Verify exporting a 3D Rebar Assembly (column cage) directly to BVBS CNC format."""
    assembly_engine = RebarAssemblyEngine()
    cage = assembly_engine.create_column_cage(
        column_dx=400.0,
        column_dy=400.0,
        column_dz=3000.0,
        cover=40.0,
        main_bar_size="20M",
        main_bar_dia=20.0,
        stirrup_bar_size="10M",
        stirrup_bar_dia=10.0,
        stirrup_spacing=250.0
    )
    
    # Convert assembly bars into BVBS export list
    bvbs_bars = []
    # Main bars
    main_len = cage.main_rebars[0].total_length
    bvbs_bars.append(RebarBar(
        mark=f"{cage.cage_mark}_MB",
        diameter=20.0,
        quantity=len(cage.main_rebars),
        legs=[main_len]
    ))
    # Stirrups
    stirrup_len = cage.secondary_rebars[0].total_length
    bvbs_bars.append(RebarBar(
        mark=f"{cage.cage_mark}_ST",
        diameter=10.0,
        quantity=len(cage.secondary_rebars),
        legs=[80.0, 300.0, 300.0, 300.0, 300.0, 80.0],
        angles=[135.0, 90.0, 90.0, 90.0, 90.0]
    ))
    
    exporter = RebarBVBSExporter()
    with tempfile.TemporaryDirectory() as tmpdir:
        abs_path = os.path.join(tmpdir, f"{cage.cage_mark}.abs")
        exporter.export_bvbs(bvbs_bars, project_name="PRECAST_COLUMN_JOB", file_path=abs_path)
        
        assert os.path.exists(abs_path)
        assert os.path.getsize(abs_path) > 100
        
        parsed = RebarBVBSParser.parse_file(abs_path)
        assert len(parsed) == 2
        assert parsed[0].mark == f"{cage.cage_mark}_MB"
        assert parsed[0].quantity == 4
        assert parsed[1].mark == f"{cage.cage_mark}_ST"

def test_zero_emojis_in_phase138_sources():
    """Enforce strict zero emoji policy across BVBS files."""
    files = [
        os.path.join(os.path.dirname(__file__), "..", "export", "rebar_bvbs_exporter.py"),
        os.path.join(os.path.dirname(__file__), "..", "export", "rebar_bvbs_parser.py"),
        __file__
    ]
    for fpath in files:
        with open(fpath, "r", encoding="utf-8") as f:
            content = f.read()
        for ch in content:
            code = ord(ch)
            is_emoji = (code >= 0x1F000) or (0x2600 <= code <= 0x27BF) or (0x2B50 <= code <= 0x2B55)
            assert not is_emoji, f"Forbidden emoji U+{code:04X} found in {fpath}"
