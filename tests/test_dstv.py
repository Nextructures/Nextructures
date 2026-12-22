import pytest
import os
import tempfile
from export.dstv_exporter import DSTVExporter, DSTVPartData, DSTVHole
from export.dstv_parser import DSTVParser

def test_dstv_export_and_parse():
    exporter = DSTVExporter()
    part = DSTVPartData(
        piece_id="B1",
        profile_string="HEA300",
        material_grade="S355",
        length=6000.0,
        flange_width=300.0,
        flange_thickness=14.0,
        web_height=262.0,
        web_thickness=8.5,
        holes=[DSTVHole(flank='v', x=100.0, y=50.0, diameter=22.0)]
    )
    
    with tempfile.TemporaryDirectory() as tmpdir:
        filepath = os.path.join(tmpdir, "B1.nc1")
        exporter.export_part(part, filepath)
        assert os.path.exists(filepath)
        
        parser = DSTVParser()
        parsed_part = parser.parse_file(filepath)
        assert parsed_part.piece_id == "B1"
        assert parsed_part.profile_string == "HEA300"
