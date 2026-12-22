"""
test_phase111_roundtrip_tekla_export.py

Phase 111 Verification Suite:
Bidirectional Export Parity back to Tekla Structures.
Validates:
1. IfcModelExporter outputs IFCELEMENTASSEMBLY, IFCRELAGGREGATES, and Tekla Common property set.
2. IfcModelExporter emits IFCMECHANICALFASTENER for bolts and IFCFASTENER for welds.
3. Round-trip: Exported IFC read back by FastIFCStepParser and ModelImporter maintains 100% assemblies.
4. TeklaNativeExporter generates executable C# macro with PartNumber, AssemblyNumber, Welds, and Bolts.
5. Ensures 100% zero-emoji compliance.
"""

from pathlib import Path
import pytest

from export.ifc_model_exporter import IfcModelExporter
from export.ifc_step_parser import FastIFCStepParser
from export.model_importer import ModelImporter
from export.tekla_native_exporter import TeklaNativeExporter


def test_ifc_exporter_assembly_and_fasteners(tmp_path):
    """Verify IfcModelExporter outputs IFCELEMENTASSEMBLY, fasteners, and Tekla Common UDAs."""
    elements = [
        {
            "id": 1,
            "name": "COLUMN 1",
            "type": "COLUMN",
            "profile": "W14X82",
            "material": "A992",
            "start_point": (0.0, 0.0, 0.0),
            "end_point": (0.0, 0.0, 4000.0),
            "assembly_mark": "C/100",
            "part_mark": "c100",
            "is_main_part": True
        },
        {
            "id": 2,
            "name": "BASE PLATE",
            "type": "PLATE",
            "profile": "PL25*400*400",
            "material": "A36",
            "start_point": (0.0, 0.0, 0.0),
            "end_point": (0.0, 0.0, 25.0),
            "assembly_mark": "C/100",
            "part_mark": "p1",
            "is_main_part": False
        }
    ]
    model_data = {
        "elements": elements,
        "bolts": [
            {
                "id": 501,
                "name": "ANCHOR BOLT",
                "bolt_size": 24.0,
                "bolt_standard": "8.8X",
                "first_pos": (-100.0, -100.0, 0.0),
                "second_pos": (-100.0, -100.0, 150.0),
                "assembly_mark": "C/100"
            }
        ],
        "welds": [
            {
                "id": 601,
                "name": "BASE FILLET WELD",
                "size": 8.0,
                "position": (0.0, 0.0, 10.0),
                "assembly_mark": "C/100"
            }
        ]
    }

    out_file = tmp_path / "roundtrip_test.ifc"
    exporter = IfcModelExporter()
    content = exporter.export_model(model_data, file_path=str(out_file))

    assert "IFCELEMENTASSEMBLY" in content
    assert "IFCRELAGGREGATES" in content
    assert "IFCMECHANICALFASTENER" in content
    assert "IFCFASTENER" in content
    assert "Tekla Common" in content
    assert "C/100" in content

    # Round-trip read back
    importer = ModelImporter()
    res = importer.import_path(str(out_file))

    assert res["objects_count"] >= 2
    assert len(res.get("assemblies", [])) >= 1


def test_tekla_native_exporter_macro(tmp_path):
    """Verify TeklaNativeExporter emits C# macro with PartNumber, AssemblyNumber, Welds, and Bolts."""
    scene_objects = [
        {
            "id": 1,
            "type": "COLUMN",
            "name": "COL-1",
            "profile": "W14X82",
            "material": "A992",
            "cx": 0, "cy": 0, "cz": 2000, "dz": 4000,
            "part_prefix": "C",
            "part_start_number": 1,
            "assembly_prefix": "C",
            "assembly_start_number": 100
        },
        {
            "id": 2,
            "type": "BEAM",
            "name": "BM-1",
            "profile": "HEA300",
            "material": "S355JR",
            "cx": 3000, "cy": 0, "cz": 4000, "dx": 6000,
            "part_prefix": "B",
            "part_start_number": 1,
            "assembly_prefix": "B",
            "assembly_start_number": 200
        }
    ]
    welds = [
        {"main_part_id": 1, "secondary_part_id": 2, "size": 6.0, "shop_weld": True}
    ]
    bolts = [
        {"primary_id": 1, "secondary_id": 2, "bolt_size": 20.0, "positions": [(0, 0, 4000)]}
    ]

    cs_file = tmp_path / "NexTructures_Import.cs"
    exporter = TeklaNativeExporter()
    exporter.export_to_csharp_script(scene_objects, str(cs_file), welds=welds, bolts=bolts)
    cs_code = cs_file.read_text(encoding="utf-8")

    assert "PartNumber.Prefix = \"C\";" in cs_code
    assert "AssemblyNumber.Prefix = \"C\";" in cs_code
    assert "AssemblyNumber.StartNumber = 100;" in cs_code
    assert "PartNumber.Prefix = \"B\";" in cs_code
    assert "AssemblyNumber.Prefix = \"B\";" in cs_code
    assert "AssemblyNumber.StartNumber = 200;" in cs_code
    assert "Weld wld_1 = new Weld();" in cs_code
    assert "BoltArray bArray_1 = new BoltArray();" in cs_code


def test_zero_emojis_in_source():
    """Verify zero emoji policy in ifc_model_exporter.py and tekla_native_exporter.py."""
    for p in ("export/ifc_model_exporter.py", "export/tekla_native_exporter.py"):
        code = Path(p).read_text(encoding="utf-8")
        for ch in code:
            assert ord(ch) < 128 or ord(ch) in (0x00A0, 0x00B0, 0x00B1, 0x00B2, 0x00B3, 0x00BC, 0x00BD, 0x00BE, 0x00D7, 0x03BC), (
                f"Non-compliant character ord({ord(ch)}) found in {p}"
            )
