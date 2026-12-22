import os
import tempfile
import pytest

from core.pour_engine import PourEngine
from core.rebar_assembly_engine import RebarAssemblyEngine
from export.rebar_bvbs_exporter import RebarBVBSExporter, RebarBar
from export.rebar_bvbs_parser import RebarBVBSParser
from core.precast.unitechnik_export_engine import (
    UnitechnikExporter, PrecastElementRecord, PrecastElementType, ContourPoint, ShutteringType
)
from core.bent_plate_engine import BentPlateEngine

def test_full_precast_rebar_dfma_integration_pipeline():
    """
    End-to-end Milestone C integration suite:
    1. CIP Pour segmentation with Pour Breaks & Pour Units.
    2. DfMA Rebar Cage Assembly creation with COG balance & Cage Marks.
    3. Automated CNC BVBS bar cutting and bending code export.
    4. Unitechnik precast carousel manufacturing file (.uni) generation.
    5. Bent plate formwork bracket unfolding & DXF flat pattern development.
    """
    pour_engine = PourEngine()
    assembly_engine = RebarAssemblyEngine(prefix="PC_CAGE")
    bvbs_exporter = RebarBVBSExporter()
    unitechnik_exporter = UnitechnikExporter()
    bent_engine = BentPlateEngine()

    # Step 1: Continuous Concrete Slab & Pour Break Segmentation
    slab = {
        "id": "GROUND_SLAB",
        "cx": 8000.0, "cy": 4000.0, "cz": 150.0,
        "dx": 16000.0, "dy": 8000.0, "dz": 300.0,
        "material": "C35/45"
    }
    pour_engine.add_pour_break(
        plane_point=(8000.0, 0.0, 0.0),
        plane_normal=(1.0, 0.0, 0.0),
        break_type="CONSTRUCTION_JOINT",
        waterstop=True
    )
    pour_objs = pour_engine.split_continuous_slab(slab)
    assert len(pour_objs) == 2  # 2 phases of 8m x 8m x 0.3m = 19.2 m3 each
    assert pour_objs[0].volume_m3 == pytest.approx(19.2, abs=0.2)
    assert pour_objs[1].volume_m3 == pytest.approx(19.2, abs=0.2)

    # Step 2: DfMA Column Rebar Cage Creation
    cage = assembly_engine.create_column_cage(
        column_dx=450.0,
        column_dy=450.0,
        column_dz=3600.0,
        cover=40.0,
        main_bar_size="25M",
        main_bar_dia=25.0,
        stirrup_bar_size="10M",
        stirrup_bar_dia=10.0,
        stirrup_spacing=200.0,
        add_couplers=True
    )
    assert cage.cage_mark == "PC_CAGE1"
    assert cage.compute_total_weight() > 50.0
    cog = cage.compute_center_of_gravity()
    assert abs(cog[0]) < 30.0  # Symmetrical in X
    assert abs(cog[1]) < 30.0  # Symmetrical in Y

    # Step 3: BVBS CNC File Generation for Bending Machines
    bvbs_bars = [
        RebarBar(mark=f"{cage.cage_mark}_MAIN", diameter=25.0, quantity=4, legs=[3600.0]),
        RebarBar(mark=f"{cage.cage_mark}_TIE", diameter=10.0, quantity=len(cage.secondary_rebars), legs=[80.0, 350.0, 350.0, 350.0, 350.0, 80.0], angles=[135.0, 90.0, 90.0, 90.0, 90.0])
    ]
    with tempfile.TemporaryDirectory() as tmpdir:
        abs_path = os.path.join(tmpdir, "cage_production.abs")
        bvbs_exporter.export_to_file(bvbs_bars, project_name="PRECAST_STATION", file_path=abs_path)
        assert os.path.exists(abs_path)
        parsed_bvbs = RebarBVBSParser.parse_file(abs_path)
        assert len(parsed_bvbs) == 2

    # Step 4: Unitechnik Precast CAD-CAM Carousel Export
    precast_panel = PrecastElementRecord(
        element_mark="WALL_W101",
        element_type=PrecastElementType.DOUBLE_WALL_LEAF1,
        project_name="PRECAST_STATION",
        length_mm=6000.0,
        width_mm=3000.0,
        thickness_mm=120.0,
        concrete_grade="C35/45",
        contour_points=[
            ContourPoint(0.0, 0.0, ShutteringType.FIXED_RAIL),
            ContourPoint(6000.0, 0.0, ShutteringType.STEEL_MAGNET),
            ContourPoint(6000.0, 3000.0, ShutteringType.FIXED_RAIL),
            ContourPoint(0.0, 3000.0, ShutteringType.STEEL_MAGNET),
        ]
    )
    with tempfile.TemporaryDirectory() as tmpdir:
        uni_path = os.path.join(tmpdir, "wall_panel.uni")
        unitechnik_exporter.export_file(precast_panel, uni_path)
        assert os.path.exists(uni_path)
        with open(uni_path, "r", encoding="utf-8") as f:
            uni_txt = f.read()
        assert "HEADER" in uni_txt
        assert "SLABDATE" in uni_txt
        assert "CONTOUR" in uni_txt

    # Step 5: Bent Plate Formwork Bracket Flat Pattern & DXF
    flat = bent_engine.unfold_l_bracket(
        flange1_len=300.0,
        flange2_len=300.0,
        width=200.0,
        thickness=10.0,
        angle_deg=90.0,
        inner_radius=10.0,
        part_mark="BRACKET_B1"
    )
    assert len(flat.bend_lines) == 1
    dxf_out = flat.to_dxf_string()
    assert "CUTTING_LINE" in dxf_out
    assert "BEND_LINE" in dxf_out

def test_zero_emojis_across_all_milestone_c_sources():
    """Strict verification of zero emojis across all Milestone C files."""
    files_to_check = [
        os.path.join(os.path.dirname(__file__), "..", "core", "rebar_assembly_engine.py"),
        os.path.join(os.path.dirname(__file__), "..", "export", "rebar_bvbs_exporter.py"),
        os.path.join(os.path.dirname(__file__), "..", "export", "rebar_bvbs_parser.py"),
        os.path.join(os.path.dirname(__file__), "..", "core", "pour_engine.py"),
        os.path.join(os.path.dirname(__file__), "..", "core", "bent_plate_engine.py"),
        __file__
    ]
    for fpath in files_to_check:
        with open(fpath, "r", encoding="utf-8") as f:
            content = f.read()
        for ch in content:
            code = ord(ch)
            is_emoji = (code >= 0x1F000) or (0x2600 <= code <= 0x27BF) or (0x2B50 <= code <= 0x2B55)
            assert not is_emoji, f"Forbidden emoji U+{code:04X} found in {fpath}"
