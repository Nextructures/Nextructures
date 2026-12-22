"""tests/test_phase173_178_fabrication_cam_suite.py
Comprehensive verification suite for Milestone I (Phases 173 - 178):
Advanced Fabrication, CAM & CNC Suite (DSTV+, Nesting, EliPLAN, PXML, BBS, MIS).
Strictly adheres to Zero-Emoji Policy.
"""

import pytest
import os
import math

from export.dstv_advanced_cuts import (
    DstvAdvancedCutsEngine,
    MitreCutParams,
    dstv_advanced_cuts_engine,
)
from export.plate_nesting_engine import (
    PlateNestingEngine,
    NestedPlate,
    NestingSheetResult,
    plate_nesting_engine,
)
from export.eliplan_exporter import (
    EliplanExporter,
    HollowCoreSlabData,
    eliplan_exporter,
)
from export.pxml_exporter import (
    PxmlExporter,
    PrecastPanelPxmlData,
    pxml_exporter,
)
from export.bbs_engine import (
    BbsEngine,
    BbsItem,
    bbs_engine,
)
from export.mis_erp_exporter import (
    MisErpExporter,
    MisAssemblyItem,
    mis_erp_exporter,
)

def test_phase173_dstv_advanced_cuts_ak_ik_pu():
    """Verifies Phase 173: DSTV+ mitre saw cut AK blocks, flange cope IK blocks, and PU powder marking."""
    engine = DstvAdvancedCutsEngine()
    
    start_mitre = MitreCutParams(web_cut_angle_deg=15.0)
    end_mitre = MitreCutParams(web_cut_angle_deg=15.0)
    
    ak = engine.generate_ak_mitre_block(
        profile_height=300.0,
        profile_width=150.0,
        flange_thick=10.0,
        web_thick=6.5,
        part_length=5000.0,
        start_mitre=start_mitre,
        end_mitre=end_mitre,
    )
    assert ak[0] == "AK"
    assert len(ak) >= 6
    
    # IK cope
    ik = engine.generate_ik_flange_cope_block("o", cope_length=150.0, cope_depth=40.0, corner_radius=15.0)
    assert ik[0] == "IK"
    assert any("15.00" in line for line in ik) # corner radius
    
    # PU powder mark
    pu = engine.generate_pu_powder_mark("v", "[B101]", 200.0, 150.0)
    assert pu[0] == "PU"
    assert "[B101]" in pu[2]

def test_phase174_plate_nesting_and_torch_paths():
    """Verifies Phase 174: 2D mother plate nesting, lead-in piercing, and scrap utilization percentage."""
    engine = PlateNestingEngine()
    
    plates = [
        {"id": 1, "mark": "PL1", "width": 400.0, "length": 600.0},
        {"id": 2, "mark": "PL2", "width": 400.0, "length": 600.0},
        {"id": 3, "mark": "PL3", "width": 500.0, "length": 800.0},
        {"id": 4, "mark": "PL4", "width": 300.0, "length": 300.0},
    ]
    
    results = engine.nest_plates(plates, sheet_size=(2000.0, 6000.0), sheet_thickness=20.0)
    assert len(results) >= 1
    sheet = results[0]
    assert len(sheet.nested_plates) == 4
    assert sheet.utilization_percent > 0.0
    assert sheet.scrap_percent == pytest.approx(100.0 - sheet.utilization_percent, rel=1e-3)
    assert sheet.nested_plates[0].lead_in_start != (0.0, 0.0)

def test_phase175_eliplan_hollow_core_cam():
    """Verifies Phase 175: EliPLAN (.eli) machine export for prestressed hollow-core slab extrusion."""
    exporter = EliplanExporter()
    
    slabs = [
        HollowCoreSlabData(
            slab_id=1,
            piece_mark="HCS101",
            length=7200.0,
            width=1200.0,
            thickness=265.0,
            concrete_grade="C50/60",
            strand_pattern="8x12.5",
            strand_force_kn=750.0,
        ),
        HollowCoreSlabData(
            slab_id=2,
            piece_mark="HCS102",
            length=6000.0,
            width=1200.0,
            thickness=265.0,
            left_saw_angle_deg=82.5, # skewed saw cut
            right_saw_angle_deg=90.0,
        )
    ]
    
    eli_content = exporter.export_eli_file("Highway_Overpass", bed_number=3, slabs=slabs)
    assert "[ELIPLAN_FILE_HEADER]" in eli_content
    assert "PROJECT=Highway_Overpass" in eli_content
    assert "PIECE_MARK=HCS101" in eli_content
    assert "LEFT_SAW_ANGLE=82.50" in eli_content
    assert "[END_OF_FILE]" in eli_content

def test_phase176_pxml_carousel_plant_export():
    """Verifies Phase 176: Progress XML (.pxml) machine export for precast circulation plants."""
    exporter = PxmlExporter()
    
    panels = [
        PrecastPanelPxmlData(
            element_id=1,
            piece_mark="WALL-101",
            element_type="SolidWall",
            length=6500.0,
            width=3200.0,
            thickness=200.0,
            openings=[{"x": 2000.0, "y": 800.0, "w": 1200.0, "h": 1500.0}],
        )
    ]
    
    xml_str = exporter.export_pxml_string("ORD-2026-99", "Residential Tower", panels)
    assert "<PXML" in xml_str
    assert "WALL-101" in xml_str
    assert "SolidWall" in xml_str
    assert "<Opening" in xml_str

def test_phase177_bbs_iso3766_shape_codes():
    """Verifies Phase 177: ISO 3766 / BS 8666 shape codes classification (00, 11, 31, 51) and cut lengths."""
    engine = BbsEngine()
    
    # Shape 00: Straight bar
    s00 = engine.classify_rebar("RB1", diameter=16.0, num_bars=10, segments=[5000.0], angles_deg=[])
    assert s00.shape_code == "00"
    assert s00.cut_length_mm == 5000.0
    assert s00.weight_kg > 0.0
    
    # Shape 11: L-bend
    s11 = engine.classify_rebar("RB2", diameter=20.0, num_bars=5, segments=[2000.0, 500.0], angles_deg=[90.0])
    assert s11.shape_code == "11"
    assert s11.cut_length_mm < 2500.0 # bend allowance deducted
    
    # Shape 31: U-shape
    s31 = engine.classify_rebar("RB3", diameter=12.0, num_bars=20, segments=[600.0, 300.0, 600.0], angles_deg=[90.0, 90.0])
    assert s31.shape_code == "31"
    
    # Shape 51: Closed stirrup
    s51 = engine.classify_rebar("RB4", diameter=10.0, num_bars=30, segments=[400.0, 300.0, 400.0, 300.0], angles_deg=[90.0, 90.0, 90.0])
    assert s51.shape_code == "51"
    assert s51.cut_length_mm > 1400.0 # includes hook anchorage

def test_phase178_mis_erp_kiss_and_strumis():
    """Verifies Phase 178: KISS (.kss) and STRUMIS XML formats for fabrication ERP integration."""
    exporter = MisErpExporter()
    
    assemblies = [
        MisAssemblyItem(
            assembly_mark="[B101]",
            quantity=2,
            main_profile="HEA300",
            steel_grade="S355JR",
            weight_kg=540.0,
            parts=[
                {"mark": "w1", "qty": 1, "profile": "HEA300", "length": 6000.0, "weight_kg": 528.0},
                {"mark": "p1", "qty": 2, "profile": "PL15", "length": 250.0, "weight_kg": 6.0},
            ]
        )
    ]
    
    kiss = exporter.export_kiss_file("JOB-4001", "Metropolitan Depot", assemblies)
    assert kiss.startswith("H,JOB-4001,Metropolitan Depot")
    assert "A,[B101],2,HEA300,S355JR,540.0" in kiss
    assert "P,[B101],p1,2,PL15,S355JR,250.0,6.0" in kiss
    assert kiss.endswith("END")
    
    strumis = exporter.export_strumis_xml("JOB-4001", "Metropolitan Depot", assemblies)
    assert "<STRUMIS_EXPORT" in strumis
    assert '<Assembly Mark="[B101]"' in strumis

def test_zero_emojis_in_source():
    """Enforces zero emojis in all Milestone I source and test files."""
    files = [
        "export/dstv_advanced_cuts.py",
        "export/plate_nesting_engine.py",
        "export/eliplan_exporter.py",
        "export/pxml_exporter.py",
        "export/bbs_engine.py",
        "export/mis_erp_exporter.py",
        "tests/test_phase173_178_fabrication_cam_suite.py",
    ]
    for rel_path in files:
        full_path = os.path.join(os.path.dirname(__file__), "..", rel_path)
        with open(full_path, "r", encoding="utf-8") as f:
            for line_no, line in enumerate(f, start=1):
                for ch in line:
                    code = ord(ch)
                    assert not (0x1F300 <= code <= 0x1FAFF or 0x2700 <= code <= 0x27BF), (
                        f"Emoji detected in {rel_path} line {line_no}: {ch!r} (U+{code:04X})"
                    )
