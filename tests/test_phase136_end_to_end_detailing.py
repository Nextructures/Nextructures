import os
import tempfile
import pytest

import os
import sys
import tempfile
import pytest

from PySide6.QtWidgets import QApplication

from gui.viewport_3d import Viewport3D
from core.connection_engine import ComponentEngine
from core.rebar_set_engine import RebarSetEngine, RebarSet, LegFace, Guideline, SpacingType
from core.assembly_numbering import AssemblyNumberingEngine
from export.dstv_nc1_exporter import BatchDSTVNCExporter
from export.tekla_reports import TeklaReportEngine
from drawings.assembly_drawing import AssemblyDrawingEngine
from drawings.single_part_drawing import SinglePartDrawingEngine

@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app

def test_complete_end_to_end_detailing_pipeline(qapp):
    """
    Validates end-to-end Tekla Structures 2022 detailing and fabrication pipeline:
    1. 3D Structural Joint Creation with Intelligent Connection Macros.
    2. Concrete Reinforcement with Rebar Sets.
    3. Topological Part & Assembly Numbering Engine pass.
    4. 2D Shop & Assembly Fabrication Drawing Generation.
    5. DSTV NC1 CNC File Generation for drilling and cutting machines.
    6. Monospace ASCII Bill of Materials (BOM) Takeoff Reporting.
    """
    vp = Viewport3D()
    rebar_engine = RebarSetEngine()
    numbering_engine = AssemblyNumberingEngine()
    batch_dstv = BatchDSTVNCExporter()
    assembly_dwg_engine = AssemblyDrawingEngine()
    sp_dwg_engine = SinglePartDrawingEngine()

    # Step 1: Create 3D Model Scene with Connection Macros
    # Column C1 + Base Plate 1042
    col_1 = {
        "id": 1,
        "type": "COLUMN",
        "name": "STEEL_COL",
        "profile": "HEA300",
        "material": "S355JR",
        "cx": 0.0, "cy": 0.0, "cz": 2000.0,
        "dx": 300.0, "dy": 300.0, "dz": 4000.0,
        "start_point": (0.0, 0.0, 0.0),
        "end_point": (0.0, 0.0, 4000.0),
        "is_main": True
    }
    vp.scene_objects = [col_1]
    bp_res = vp.create_base_plate_connection(col_1)
    assert bp_res["macro"] == "1042"
    bp_plate = bp_res["plate"]

    # Beam B1 + End Plate 144 connected to Column C1
    beam_1 = {
        "id": 10,
        "type": "BEAM",
        "name": "FLOOR_BEAM",
        "profile": "IPE300",
        "material": "S355JR",
        "cx": 3000.0, "cy": 0.0, "cz": 3500.0,
        "dx": 6000.0, "dy": 150.0, "dz": 300.0,
        "start_point": (0.0, 0.0, 3500.0),
        "end_point": (6000.0, 0.0, 3500.0),
        "is_main": True
    }
    vp.scene_objects.append(beam_1)
    ep_res = vp.create_moment_endplate_connection(col_1, beam_1)
    assert ep_res["macro"] == "144"
    ep_plate = ep_res["plate"]

    # Step 2: Create Concrete Foundation Pad with Rebar Set
    pad_footing = {
        "id": 20,
        "type": "PAD_FOOTING",
        "name": "FOUNDATION_PAD",
        "profile": "1600*1600*600",
        "material": "C30/37",
        "cx": 0.0, "cy": 0.0, "cz": -600.0,
        "dx": 1600.0, "dy": 1600.0, "dz": 600.0,
        "is_main": True
    }
    rebar_guideline = Guideline(
        start_pt=(100.0, 100.0, -50.0),
        end_pt=(1500.0, 100.0, -50.0)
    )
    face = LegFace("Bottom", plane_origin=(800.0, 800.0, -600.0), normal=(0.0, 0.0, -1.0))
    rebar_set = RebarSet(
        set_id="RS_PAD",
        bar_size="16M",
        concrete_cover=50.0,
        leg_faces=[face],
        guideline=rebar_guideline,
        spacing_type=SpacingType.EXACT,
        spacing_value=200.0
    )
    bars = RebarSetEngine.generate_rebar_instances(rebar_set)
    assert len(bars) >= 5

    # Step 3: Run Full Assembly & Part Numbering
    scene_objects = [
        col_1,
        beam_1,
        pad_footing,
        bp_plate,
        ep_plate
    ]
    part_map, ass_map = numbering_engine.assign_numbering(scene_objects)
    
    assert col_1["assembly_mark"].startswith("C")
    assert beam_1["assembly_mark"].startswith("B")
    assert pad_footing["assembly_mark"].startswith("F")

    # Step 4: Generate 2D Shop & Assembly Drawings
    col_dwg = assembly_dwg_engine.generate_drawing(col_1, assembly_mark=col_1["assembly_mark"])
    assert "front" in col_dwg["views"]
    assert len(col_dwg["bom_table"]) >= 2  # Column + Baseplate

    beam_dwg = sp_dwg_engine.generate_drawing(beam_1)
    assert "front" in beam_dwg["views"]
    assert len(beam_dwg["dimensions"]) >= 2

    # Step 5: Export DSTV NC1 CNC Files
    with tempfile.TemporaryDirectory() as tmpdir:
        dstv_parts = [batch_dstv.convert_scene_object(obj) for obj in [col_1, beam_1, bp_plate]]
        exported_nc1 = batch_dstv.exporter.export_parts(dstv_parts, tmpdir)
        assert len(exported_nc1) == 3
        for nc1 in exported_nc1:
            assert os.path.exists(nc1)
            assert os.path.getsize(nc1) > 50

    # Step 6: Generate Bill of Materials Takeoff Report
    bom_ascii, bom_csv = TeklaReportEngine.generate_part_list(scene_objects, project_name="PORTAL_BAY_PROJECT")
    assert "TEKLA STRUCTURES 2022 REPORT GENERATOR" in bom_ascii
    assert "HEA300" in bom_ascii
    assert "IPE300" in bom_ascii

def test_zero_emojis_in_phase136_sources():
    """Verify zero emojis in phase 136 test file."""
    with open(__file__, "r", encoding="utf-8") as f:
        content = f.read()
    for ch in content:
        code = ord(ch)
        is_emoji = (code >= 0x1F000) or (0x2600 <= code <= 0x27BF) or (0x2B50 <= code <= 0x2B55)
        assert not is_emoji, f"Forbidden emoji U+{code:04X} found in {__file__}"
