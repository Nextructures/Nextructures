"""
tests/test_bidirectional_tekla_parity.py

Comprehensive Unit & Parity Tests for Bidirectional Constructible Interoperability:
Phase A: Outbound C# Macro Builder & C# Bridge Schema (Welds, Cuts, Fittings, Bolts)
Phase B: Inbound Certified IFC STEP Parser (Assemblies, Aggregates, and Void Openings)
Phase C: CAM & Numbering Synchronization (Mark Freeze & Strict DSTV NC1 Hole Control)
"""

import os
import json
import pytest
from pathlib import Path

from export.tekla_native_exporter import TeklaNativeExporter
from export.ifc_step_parser import FastIFCStepParser
from export.dstv_nc1_exporter import BatchDSTVNCExporter
from core.assembly_numbering import AssemblyNumberingEngine
from bridge.json_schema import (
    ModelExportData, StructuralObject, BoltGroupData, WeldData,
    CutPlaneData, FittingData, AssemblyData, Point3D
)


# ==============================================================================
# PHASE A: OUTBOUND NATIVE TEKLA C# PIPELINE
# ==============================================================================

def test_tekla_outbound_csharp_macro_full_features(tmp_path):
    """Verify that NexTructures exports a 100% constructible C# macro with members, fittings, cuts, welds, and bolts."""
    exporter = TeklaNativeExporter()

    scene_objects = [
        {
            "id": 1,
            "name": "COLUMN C1",
            "type": "COLUMN",
            "profile": "W14X90",
            "material": "A992",
            "class": "1",
            "cx": 0, "cy": 0, "cz": 2250, "dx": 300, "dy": 300, "dz": 4500,
            "part_prefix": "C",
            "assembly_prefix": "C",
            "fittings": [
                {"origin_x": 0, "origin_y": 0, "origin_z": 4500, "normal_x": 0, "normal_y": 0, "normal_z": 1}
            ]
        },
        {
            "id": 2,
            "name": "BEAM B1",
            "type": "BEAM",
            "profile": "W16X40",
            "material": "A992",
            "class": "2",
            "start_point": (150, 0, 4500),
            "end_point": (6000, 0, 4500),
            "part_prefix": "B",
            "assembly_prefix": "B",
            "copes": [
                {"origin_x": 175, "origin_y": 0, "origin_z": 4450, "normal_x": 1, "normal_y": 0, "normal_z": 0}
            ]
        },
        {
            "id": 3,
            "name": "SHEAR_PLATE PL1",
            "type": "PLATE",
            "profile": "PL10*150",
            "material": "A36",
            "class": "99",
            "contour_points": [
                (160, 0, 4300),
                (300, 0, 4300),
                (300, 0, 4480),
                (160, 0, 4480)
            ]
        },
        {
            "type": "WELD",
            "main_part_id": 1,
            "secondary_part_id": 3,
            "size": 6.0,
            "shop_weld": True
        },
        {
            "type": "BOLTARRAY",
            "part_to_be_bolted_id": 2,
            "part_to_bolt_to_id": 3,
            "first_pos": (230, 0, 4340),
            "second_pos": (230, 0, 4440),
            "bolt_size": 20.0,
            "bolt_standard": "A325N",
            "tolerance": 2.0,
            "dist_x": 75.0,
            "dist_y": 0.0
        }
    ]

    out_cs = str(tmp_path / "Constructible_Export_Macro.cs")
    res_path = exporter.export_to_csharp_script(scene_objects, out_cs, model_name="TestParityModel")

    assert os.path.exists(res_path)
    code = Path(res_path).read_text(encoding="utf-8")

    # Verify Members
    assert "Column col1 = new Column();" in code
    assert "col1.Profile.ProfileString = \"W14X90\";" in code
    assert "Beam bm2 = new Beam();" in code
    assert "bm2.Profile.ProfileString = \"W16X40\";" in code
    assert "ContourPlate plt3 = new ContourPlate();" in code
    assert "plt3.AddContourPoint(new ContourPoint(new Point(160.0, 0.0, 4300.0), null));" in code

    # Verify Fittings & Cuts
    assert "Fitting fit_1 = new Fitting();" in code
    assert "fit_1.Father = col1;" in code
    assert "CutPlane cut_1 = new CutPlane();" in code
    assert "cut_1.Father = bm2;" in code

    # Verify Welds & Assemblies
    assert "Weld wld_1 = new Weld();" in code
    assert "wld_1.MainObject = col1;" in code
    assert "wld_1.SecondaryObject = plt3;" in code
    assert "wld_1.ShopWeld = true;" in code

    # Verify Bolt Arrays
    assert "BoltArray bArray_1 = new BoltArray();" in code
    assert "bArray_1.PartToBeBolted = bm2;" in code
    assert "bArray_1.PartToBoltTo = plt3;" in code
    assert "bArray_1.BoltSize = 20.0;" in code
    assert "bArray_1.BoltStandard = \"A325N\";" in code
    assert "bArray_1.AddBoltDistX(75.0);" in code


def test_tekla_json_schema_bidirectional_serialization():
    """Verify JSON schema serialization round-trip with Welds, CutPlanes, and Fittings."""
    model_data = ModelExportData(
        ConnectionStatus="Connected",
        StructuralObjects=[
            StructuralObject(
                Id=10,
                GUID="guid-col-10",
                ObjectType="Column",
                Name="COL_10",
                Profile="HEA300",
                Material="S355JR",
                StartPoint=Point3D(0, 0, 0),
                EndPoint=Point3D(0, 0, 4000),
                PartMark="w1",
                AssemblyNumber="C1"
            )
        ],
        Welds=[
            WeldData(Id=101, MainPartId=10, SecondaryPartId=11, SizeAbove=6.0, ShopWeld=True)
        ],
        CutPlanes=[
            CutPlaneData(Id=201, FatherId=10, Origin=Point3D(0, 0, 3950), AxisX=Point3D(1, 0, 0), AxisY=Point3D(0, 1, 0))
        ],
        Fittings=[
            FittingData(Id=301, FatherId=10, Origin=Point3D(0, 0, 4000), AxisX=Point3D(0, 1, 0), AxisY=Point3D(0, 0, 1))
        ]
    )

    data_dict = {
        "ConnectionStatus": model_data.ConnectionStatus,
        "StructuralObjects": [
            {
                "Id": obj.Id, "GUID": obj.GUID, "ObjectType": obj.ObjectType,
                "Name": obj.Name, "Profile": obj.Profile, "Material": obj.Material,
                "StartPoint": {"X": obj.StartPoint.X, "Y": obj.StartPoint.Y, "Z": obj.StartPoint.Z},
                "EndPoint": {"X": obj.EndPoint.X, "Y": obj.EndPoint.Y, "Z": obj.EndPoint.Z},
                "PartMark": obj.PartMark, "AssemblyNumber": obj.AssemblyNumber
            }
            for obj in model_data.StructuralObjects
        ],
        "Welds": [
            {"Id": w.Id, "MainPartId": w.MainPartId, "SecondaryPartId": w.SecondaryPartId, "SizeAbove": w.SizeAbove, "ShopWeld": w.ShopWeld}
            for w in model_data.Welds
        ],
        "CutPlanes": [
            {"Id": c.Id, "FatherId": c.FatherId, "Origin": {"X": 0, "Y": 0, "Z": 3950}, "AxisX": {"X": 1, "Y": 0, "Z": 0}, "AxisY": {"X": 0, "Y": 1, "Z": 0}}
            for c in model_data.CutPlanes
        ],
        "Fittings": [
            {"Id": f.Id, "FatherId": f.FatherId, "Origin": {"X": 0, "Y": 0, "Z": 4000}, "AxisX": {"X": 0, "Y": 1, "Z": 0}, "AxisY": {"X": 0, "Y": 0, "Z": 1}}
            for f in model_data.Fittings
        ]
    }

    json_str = json.dumps(data_dict)
    reconstituted = ModelExportData.from_json(json_str)

    assert len(reconstituted.StructuralObjects) == 1
    assert reconstituted.StructuralObjects[0].Profile == "HEA300"
    assert len(reconstituted.Welds) == 1
    assert reconstituted.Welds[0].ShopWeld is True
    assert len(reconstituted.CutPlanes) == 1
    assert reconstituted.CutPlanes[0].Origin.Z == 3950.0
    assert len(reconstituted.Fittings) == 1
    assert reconstituted.Fittings[0].Origin.Z == 4000.0


# ==============================================================================
# PHASE B: INBOUND CERTIFIED IFC STEP PARSER (ASSEMBLIES & COPES)
# ==============================================================================

def test_ifc_step_parser_assemblies_and_openings():
    """Verify FastIFCStepParser extracts IFCELEMENTASSEMBLY, IFCRELAGGREGATES, and IFCRELVOIDSELEMENT."""
    ifc_synthetic = """
ISO-10303-21;
HEADER;
FILE_DESCRIPTION(('ViewDefinition [CoordinationView]'),'2;1');
FILE_NAME('Tekla_Sample.ifc','2026-09-14T00:00:00',('Tekla'),('Trimble'),'Tekla Structures','Tekla','');
FILE_SCHEMA(('IFC4'));
ENDSEC;
DATA;
#1=IFCCARTESIANPOINT((0.,0.,0.));
#2=IFCDIRECTION((0.,0.,1.));
#3=IFCDIRECTION((1.,0.,0.));
#4=IFCAXIS2PLACEMENT3D(#1,#2,#3);
#5=IFCLOCALPLACEMENT($,#4);

#10=IFCBEAM('guid1',$,'GIRDER B10',$,$,#5,$,$,.BEAM.);
#11=IFCPLATE('guid2',$,'STIFFENER P1',$,$,#5,$,$,.PLATE.);
#20=IFCELEMENTASSEMBLY('asm_guid',$,'B-101',$,$,#5,$,$,.ASSEMBLY.);
#21=IFCRELAGGREGATES('rel_guid',$,$,$,#20,(#10,#11));

#30=IFCOPENINGELEMENT('op_guid',$,'COPE_CUT',$,$,#5,$,$,.OPENING.);
#31=IFCRELVOIDSELEMENT('void_guid',$,$,$,#10,#30);
ENDSEC;
END-ISO-10303-21;
"""
    parser = FastIFCStepParser()
    res = parser.parse_ifc_text(ifc_synthetic)

    elements = res["elements"]
    assert len(elements) == 2

    beam = next(e for e in elements if e["id"] == 10)
    plate = next(e for e in elements if e["id"] == 11)

    # Verify Assemblies extracted via IFCRELAGGREGATES
    assert beam["assembly_mark"] == "B-101"
    assert plate["assembly_mark"] == "B-101"

    # Verify Voids/Copes extracted via IFCRELVOIDSELEMENT
    assert len(beam["copes"]) == 1
    assert beam["copes"][0]["id"] == 30


# ==============================================================================
# PHASE C: CAM & NUMBERING SYNCHRONIZATION (MARK FREEZE & STRICT HOLES)
# ==============================================================================

def test_numbering_mark_freeze_preservation():
    """Verify AssemblyNumberingEngine honors and preserves frozen part and assembly marks."""
    engine = AssemblyNumberingEngine()

    objects = [
        {
            "id": 101,
            "name": "MAIN GIRDER",
            "type": "BEAM",
            "profile": "HEA300",
            "dx": 6000, "dy": 300, "dz": 300,
            "part_mark": "w-LOCKED-99",
            "assembly_mark": "B-FROZEN-500",
            "frozen": True  # Locked/Frozen flag
        },
        {
            "id": 102,
            "name": "NEW GIRDER IDENTICAL GEOMETRY",
            "type": "BEAM",
            "profile": "HEA300",
            "dx": 6000, "dy": 300, "dz": 300,
            "frozen": False
        }
    ]

    part_marks, asm_marks = engine.assign_marks(objects)

    # Object 101 mark must strictly remain its locked/frozen mark
    assert objects[0]["part_mark"] == "w-LOCKED-99"
    assert objects[0]["assembly_mark"] == "B-FROZEN-500"

    # Object 102 gets normal generated marks
    assert objects[1]["part_mark"].startswith("w")
    assert objects[1]["part_mark"] != "w-LOCKED-99"


def test_dstv_nc1_strict_and_empty_holes():
    """Verify BatchDSTVNCExporter respects explicit empty holes and strict_holes mode."""
    exporter = BatchDSTVNCExporter()

    # Part with explicitly empty holes list
    beam_no_holes = {
        "name": "CLEAN BEAM",
        "type": "BEAM",
        "profile": "HEA300",
        "material": "S355JR",
        "dx": 6000.0,
        "holes": []  # Explicitly zero holes
    }
    part_data = exporter.convert_scene_object(beam_no_holes)
    assert len(part_data.holes) == 0, "Explicitly empty holes list must produce 0 CNC holes"

    # Part with strict_holes flag enabled
    col_strict = {
        "name": "STRICT COLUMN",
        "type": "COLUMN",
        "profile": "W14X90",
        "material": "A992",
        "dz": 4000.0,
        "strict_holes": True
    }
    part_strict = exporter.convert_scene_object(col_strict)
    assert len(part_strict.holes) == 0, "Strict holes mode must never synthesize default holes"
