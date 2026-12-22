import os
import tempfile
import pytest

from export.dstv_exporter import (
    DSTVExporter, DSTVPartData, DSTVHole, DSTVContour, DSTVContourPoint, DSTVSlot, DSTVMarking
)
from export.dstv_nc1_exporter import BatchDSTVNCExporter
from export.dstv_parser import DSTVParser

def test_full_dstv_nc1_blocks_export_and_roundtrip():
    """Verify standard DSTV blocks: ST, BO, AK, IK, KA, SI, PU, EN."""
    exporter = DSTVExporter()
    parser = DSTVParser()
    
    part = DSTVPartData(
        order_id="PROJECT-2022",
        drawing_id="DWG-001",
        phase_id="PHASE-A",
        piece_id="B1",
        material_grade="S355JR",
        quantity=2,
        profile_string="HEA300",
        profile_type="I",
        length=6000.0,
        flange_width=300.0,
        flange_thickness=14.0,
        web_height=262.0,
        web_thickness=8.5,
        radius=15.0,
        weight_per_meter=88.3,
        painting_surface=1.72,
        holes=[
            DSTVHole(flank="v", x=150.0, y=75.0, diameter=22.0, depth=0.0, hole_type=0),
            DSTVHole(flank="u", x=250.0, y=100.0, diameter=26.0, depth=0.0, hole_type=0)
        ],
        contours=[
            DSTVContour(
                flank="v",
                contour_type="AK",
                points=[
                    DSTVContourPoint(0.0, 0.0),
                    DSTVContourPoint(6000.0, 0.0),
                    DSTVContourPoint(6000.0, 262.0),
                    DSTVContourPoint(0.0, 262.0),
                    DSTVContourPoint(0.0, 0.0)
                ]
            ),
            DSTVContour(
                flank="v",
                contour_type="IK",
                points=[
                    DSTVContourPoint(50.0, 50.0),
                    DSTVContourPoint(150.0, 50.0),
                    DSTVContourPoint(150.0, 150.0),
                    DSTVContourPoint(50.0, 150.0),
                    DSTVContourPoint(50.0, 50.0)
                ]
            )
        ],
        slots=[
            DSTVSlot(flank="v", x=300.0, y=80.0, length=45.0, width=22.0, angle=0.0, slot_type=0)
        ],
        markings=[
            DSTVMarking(flank="v", x=50.0, y=50.0, angle=0.0, height=10.0, text="B1-STAMP", marking_type="SI"),
            DSTVMarking(flank="v", x=500.0, y=130.0, angle=0.0, height=5.0, text="FITTING-101", marking_type="PU")
        ]
    )
    
    with tempfile.TemporaryDirectory() as tmpdir:
        nc1_path = os.path.join(tmpdir, "B1.nc1")
        exporter.export_part(part, nc1_path)
        
        assert os.path.exists(nc1_path)
        
        # Read raw content to verify standard block headers
        with open(nc1_path, "r", encoding="ascii") as f:
            raw_text = f.read()
            
        assert "ST\n" in raw_text
        assert "BO\n" in raw_text
        assert "AK\n" in raw_text
        assert "IK\n" in raw_text
        assert "KA\n" in raw_text
        assert "SI\n" in raw_text
        assert "PU\n" in raw_text
        assert "EN\n" in raw_text
        
        # Roundtrip parse
        parsed = parser.parse_file(nc1_path)
        assert parsed.piece_id == "B1"
        assert parsed.profile_string == "HEA300"
        assert parsed.length == 6000.0
        assert len(parsed.holes) == 2
        assert len(parsed.contours) == 2
        assert len(parsed.slots) == 1
        assert len(parsed.markings) == 2
        assert parsed.markings[0].text == "B1-STAMP"
        assert parsed.markings[1].text == "FITTING-101"

def test_batch_dstv_export_bay_members():
    """Verify batch scene export for structural bay elements."""
    batch_exp = BatchDSTVNCExporter()
    
    scene = [
        {"id": 101, "type": "COLUMN", "name": "MAIN_COL", "profile": "HEA300", "material": "S355JR", "dx": 300, "dy": 300, "dz": 4000, "mark": "C1"},
        {"id": 102, "type": "BEAM", "name": "ROOF_BEAM", "profile": "IPE300", "material": "S355JR", "dx": 6000, "dy": 150, "dz": 300, "mark": "B1"},
        {"id": 103, "type": "PLATE", "name": "BASE_PL", "profile": "PL25*400*400", "material": "S355JR", "dx": 25, "dy": 400, "dz": 400, "mark": "p1"},
    ]
    
    parts = [batch_exp.convert_scene_object(obj) for obj in scene]
    assert len(parts) == 3
    assert parts[0].piece_id == "C1"
    assert parts[1].piece_id == "B1"
    assert parts[2].piece_id == "p1"
    assert parts[2].profile_type == "B"
    
    with tempfile.TemporaryDirectory() as tmpdir:
        files = batch_exp.exporter.export_parts(parts, tmpdir)
        assert len(files) == 3
        for f in files:
            assert os.path.exists(f)

def test_zero_emojis_in_phase133_sources():
    """Enforce zero-emoji policy across all DSTV NC1 modules."""
    files_to_check = [
        os.path.join(os.path.dirname(__file__), "..", "export", "dstv_exporter.py"),
        os.path.join(os.path.dirname(__file__), "..", "export", "dstv_nc1_exporter.py"),
        os.path.join(os.path.dirname(__file__), "..", "export", "dstv_parser.py"),
        os.path.join(os.path.dirname(__file__), "..", "gui", "dialogs", "nc_dstv_dialog.py"),
        __file__,
    ]
    
    for fpath in files_to_check:
        with open(fpath, "r", encoding="utf-8") as f:
            content = f.read()
        for ch in content:
            code = ord(ch)
            is_emoji = (code >= 0x1F000) or (0x2600 <= code <= 0x27BF) or (0x2B50 <= code <= 0x2B55)
            assert not is_emoji, f"Forbidden emoji U+{code:04X} found in {fpath}"
