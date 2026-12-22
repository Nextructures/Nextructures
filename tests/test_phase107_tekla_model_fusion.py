"""
test_phase107_tekla_model_fusion.py

Phase 107 Verification Suite:
Multi-Source Tekla Model Fusion Engine and Numbering History Linker.
Validates:
1. Discovering authentic model folder within parent or child directories.
2. Parsing numberinghistory.txt and numberingresults.txt to map GUIDs to marks.
3. Parsing drawings/*.dg.metadata to extract authentic assembly marks.
4. Parsing affected assembly .xls reports and filtering out pure dates.
5. Fusing scene objects with authentic marks and building assembly hierarchies.
6. Ensuring 100% zero-emoji compliance.
"""

import os
from pathlib import Path
import pytest

from export.tekla_model_fusion import TeklaModelFusionEngine
from export.model_importer import ModelImporter


def test_discover_model_folder(tmp_path):
    """Verify TeklaModelFusionEngine resolves authentic model directory."""
    parent_dir = tmp_path / "project_root"
    parent_dir.mkdir()
    sub_model = parent_dir / "Tekla_Model_1"
    sub_model.mkdir()
    (sub_model / "numberinghistory.txt").write_text("Test history", encoding="utf-8")
    (sub_model / "model.db1").write_bytes(b"\x1f\x8b\x08\x00")

    discovered = TeklaModelFusionEngine.discover_model_folder(parent_dir)
    assert discovered == sub_model


def test_parse_numbering_history(tmp_path):
    """Verify numbering history parser maps part and assembly GUIDs."""
    model_dir = tmp_path / "model"
    model_dir.mkdir()
    num_txt = """
    Part guid: 11111111-2222-3333-4444-555555555555 series:w 1 -> w101
    Assembly guid: aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee series:B 1 -> B101
    """
    (model_dir / "numberinghistory.txt").write_text(num_txt, encoding="utf-8")

    engine = TeklaModelFusionEngine(str(model_dir))
    parts, assemblies = engine.parse_numbering_history(model_dir)

    assert "11111111-2222-3333-4444-555555555555" in parts
    assert parts["11111111-2222-3333-4444-555555555555"]["part_mark"] == "w101"

    assert "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee" in assemblies
    assert assemblies["aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"]["assembly_mark"] == "B101"


def test_parse_drawing_metadata(tmp_path):
    """Verify drawing metadata XML files are parsed into authentic assembly marks."""
    model_dir = tmp_path / "model"
    dwg_dir = model_dir / "drawings"
    dwg_dir.mkdir(parents=True)

    meta_content = """<?xml version="1.0" encoding="utf-8"?>
    <DrawingMetaData>
      <MainObjectGuid>12345678-abcd-1234-abcd-1234567890ab</MainObjectGuid>
      <Mark>[16801G.8040]</Mark>
      <DrawingType>2</DrawingType>
      <Name>Grating Assembly</Name>
    </DrawingMetaData>
    """
    (dwg_dir / "test.dg.metadata").write_text(meta_content, encoding="utf-8")

    engine = TeklaModelFusionEngine(str(model_dir))
    dwg_map = engine.parse_drawing_metadata(model_dir)

    assert "12345678-abcd-1234-abcd-1234567890ab" in dwg_map
    info = dwg_map["12345678-abcd-1234-abcd-1234567890ab"]
    assert info["mark"] == "16801G.8040"
    assert info["is_assembly"] is True


def test_parse_assembly_reports_date_filtering(tmp_path):
    """Verify dates are filtered out and authentic marks are captured from xls reports."""
    model_dir = tmp_path / "model"
    model_dir.mkdir()

    xls_content = """
    <TABLE>
      <TR><TD>05.05.2025</TD><TD>Revision Date</TD><TD>Header</TD></TR>
      <TR><TD>16801G8066</TD><TD>GR39 3/16X0.132</TD><TD>GRATING_T1</TD></TR>
      <TR><TD>16801G8068</TD><TD>GR39 3/16X0.132</TD><TD>GRATING_T1</TD></TR>
    </TABLE>
    """
    (model_dir / "Affected-Assembly.xls").write_text(xls_content, encoding="utf-8")

    engine = TeklaModelFusionEngine(str(model_dir))
    records = engine.parse_assembly_reports(model_dir)

    marks = [r["assembly_mark"] for r in records]
    assert "05.05.2025" not in marks
    assert "16801G8066" in marks
    assert "16801G8068" in marks


def test_fuse_model_scene_objects(tmp_path):
    """Verify fuse_model assigns authentic marks, prefixes, and assembly hierarchy."""
    model_dir = tmp_path / "model"
    model_dir.mkdir()

    objects = [
        {"id": 1, "type": "COLUMN", "profile": "W14X82", "guid": "col-guid-1"},
        {"id": 2, "type": "BEAM", "profile": "HEA300", "guid": "bm-guid-2"},
        {"id": 3, "type": "PLATE", "profile": "PL20*300", "guid": "pl-guid-3"}
    ]

    engine = TeklaModelFusionEngine(str(model_dir))
    res = engine.fuse_model(objects, model_dir_override=str(model_dir))

    assert res["assemblies_count"] >= 1
    assert res["assigned_elements_count"] == 3

    for obj in res["objects"]:
        assert obj["assembly_mark"]
        assert obj["part_mark"]
        assert "assembly_prefix" in obj
        assert "assembly_start_number" in obj
        assert "is_main_part" in obj
        assert "main_part_id" in obj


def test_zero_emojis_in_source():
    """Verify zero emoji policy across tekla_model_fusion.py."""
    code = Path("export/tekla_model_fusion.py").read_text(encoding="utf-8")
    for ch in code:
        assert ord(ch) < 128 or ord(ch) in (0x00A0, 0x00B0, 0x00B1, 0x00B2, 0x00B3, 0x00BC, 0x00BD, 0x00BE, 0x00D7, 0x03BC), (
            f"Non-compliant character ord({ord(ch)}) found in export/tekla_model_fusion.py"
        )
