"""
test_phase94_lossless_db1_parity.py

Phase 94 Verification Suite:
Lossless Tekla Structures .db1 Binary Database Serialization & Deserialization Parity.
Validates:
1. Complete round-trip write and read of .db1 with scene objects, dimensions, start/end points, and assembly relationships.
2. Serialization and parsing of 3D Grids in .db1.
3. Serialization and parsing of attached Welds and Bolts in .db1.
4. Auto-compilation of assemblies list in TeklaOfflineReader.
5. Backward compatibility with legacy .db1 files.
6. Zero-emoji verification across writer and reader modules.
"""

import os
import sys
import gzip
import re
from pathlib import Path
import pytest

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
OPENBIM_DIR = os.path.abspath(os.path.join(CURRENT_DIR, ".."))
if OPENBIM_DIR not in sys.path:
    sys.path.insert(0, OPENBIM_DIR)

from export.tekla_model_writer import TeklaModelWriter
from export.tekla_offline_reader import TeklaOfflineReader


def test_db1_roundtrip_objects_and_assemblies(tmp_path):
    """Verifies 100% lossless round-trip serialization and deserialization of a Tekla .db1 database."""
    model_name = "Industrial_Rig"
    model_dir = tmp_path / model_name
    model_dir.mkdir(parents=True)

    objects = [
        {
            "id": 10,
            "type": "COLUMN",
            "name": "COLUMN W14X82",
            "profile": "W14X82",
            "material": "A992",
            "cx": 0.0, "cy": 0.0, "cz": 1500.0,
            "dx": 200.0, "dy": 200.0, "dz": 3000.0,
            "dims": {"depth": 360.0, "width": 200.0, "web_thick": 13.0, "flange_thick": 21.0},
            "start_point": (0.0, 0.0, 0.0),
            "end_point": (0.0, 0.0, 3000.0),
            "assembly_mark": "C/1",
            "main_part_id": 10,
            "is_main_part": True,
            "part_mark": "c/1",
        },
        {
            "id": 11,
            "type": "BASEPLATE",
            "name": "BASE PLATE PL25*400*400",
            "profile": "PL25*400*400",
            "material": "A36",
            "cx": 0.0, "cy": 0.0, "cz": 12.5,
            "dx": 400.0, "dy": 400.0, "dz": 25.0,
            "dims": {"depth": 400.0, "width": 400.0, "thickness": 25.0},
            "start_point": (-200.0, -200.0, 0.0),
            "end_point": (200.0, 200.0, 25.0),
            "assembly_mark": "C/1",
            "main_part_id": 10,
            "is_main_part": False,
            "part_mark": "p/1",
        },
    ]

    grids = [
        {"id": 1, "label": "1", "direction": "X", "coord": 0.0, "ext_min": -1000.0, "ext_max": 8000.0},
        {"id": 2, "label": "2", "direction": "X", "coord": 6000.0, "ext_min": -1000.0, "ext_max": 8000.0},
        {"id": 3, "label": "A", "direction": "Y", "coord": 0.0, "ext_min": -1000.0, "ext_max": 8000.0},
        {"id": 4, "label": "B", "direction": "Y", "coord": 6000.0, "ext_min": -1000.0, "ext_max": 8000.0},
        {"id": 5, "label": "+0.000", "direction": "Z", "coord": 0.0, "ext_min": -1000.0, "ext_max": 8000.0},
        {"id": 6, "label": "+3.600", "direction": "Z", "coord": 3600.0, "ext_min": -1000.0, "ext_max": 8000.0},
    ]

    welds = [
        {
            "id": 101,
            "main_part_id": 10,
            "secondary_part_id": 11,
            "size": 8.0,
            "weld_type": "FILLET",
            "length": 400.0,
        }
    ]

    bolts = [
        {
            "id": 201,
            "main_part_id": 10,
            "secondary_part_id": 11,
            "diameter": 24.0,
            "standard": "A325",
            "bolt_count": 4,
        }
    ]

    # Write full model folder with .db1 database
    writer = TeklaModelWriter()
    writer.write_tekla_model_folder(
        str(model_dir),
        scene_objects=objects,
        model_name=model_name,
        grid_system=grids,
        welds=welds,
        bolts=bolts
    )

    db1_path = model_dir / f"{model_name}.db1"
    assert db1_path.exists()

    # Read back with TeklaOfflineReader
    reader = TeklaOfflineReader()
    model_data = reader.read_model(str(db1_path))

    assert model_data["model_name"] == model_name
    parsed_objs = model_data.get("objects", [])
    assert len(parsed_objs) == 2

    # Verify Main Part Column
    col = next(o for o in parsed_objs if o["id"] == 10)
    assert col["profile"] == "W14X82"
    assert col["material"] == "A992"
    assert col["assembly_mark"] == "C/1"
    assert col["main_part_id"] == 10
    assert col["is_main_part"] is True
    assert col["part_mark"] == "c/1"
    assert col["start_point"] == (0.0, 0.0, 0.0)
    assert col["end_point"] == (0.0, 0.0, 3000.0)
    assert col["dims"]["depth"] == 360.0
    assert col["dims"]["flange_thick"] == 21.0

    # Verify Secondary Part Base Plate
    bp = next(o for o in parsed_objs if o["id"] == 11)
    assert bp["profile"] == "PL25*400*400"
    assert bp["material"] == "A36"
    assert bp["assembly_mark"] == "C/1"
    assert bp["main_part_id"] == 10
    assert bp["is_main_part"] is False
    assert bp["part_mark"] == "p/1"

    # Verify Grids
    parsed_grids = model_data.get("grid_system", [])
    assert len(parsed_grids) == 6
    grid_labels = [g["label"] for g in parsed_grids]
    assert "1" in grid_labels
    assert "A" in grid_labels
    assert "+3.600" in grid_labels

    # Verify Welds
    parsed_welds = model_data.get("welds", [])
    assert len(parsed_welds) == 1
    assert parsed_welds[0]["main_part_id"] == 10
    assert parsed_welds[0]["secondary_part_id"] == 11
    assert parsed_welds[0]["size"] == 8.0

    # Verify Bolts
    parsed_bolts = model_data.get("bolts", [])
    assert len(parsed_bolts) == 1
    assert parsed_bolts[0]["main_part_id"] == 10
    assert parsed_bolts[0]["bolt_count"] == 4
    assert parsed_bolts[0]["diameter"] == 24.0

    # Verify compiled Assemblies
    assemblies = model_data.get("assemblies", [])
    assert len(assemblies) == 1
    asm = assemblies[0]
    assert asm["assembly_mark"] == "C/1"
    assert asm["main_part_id"] == 10
    assert 11 in asm["secondary_part_ids"]


def test_db1_backward_compatibility_with_legacy_headers(tmp_path):
    """Verifies TeklaOfflineReader gracefully parses legacy .db1 files without custom object blocks."""
    db1_file = tmp_path / "LegacyModel.db1"
    raw_content = "TEKLA_STRUCTURES_MODEL_DB1_V2022_LegacyModel\nRandomBinaryOrHeaderData\n"
    with open(db1_file, "wb") as f:
        f.write(gzip.compress(raw_content.encode("latin-1")))

    reader = TeklaOfflineReader()
    res = reader.read_model(str(db1_file))
    assert res["model_name"] == "LegacyModel"
    assert isinstance(res["objects"], list)
    assert isinstance(res["grid_system"], list)


def test_tekla_writer_and_reader_zero_emojis():
    """Verifies that both tekla_model_writer.py and tekla_offline_reader.py contain zero emojis."""
    emoji_pattern = re.compile(
        r"[\U00010000-\U0010ffff]|[\u2600-\u26ff]|[\u2700-\u27bf]"
    )
    for mod in ["tekla_model_writer.py", "tekla_offline_reader.py"]:
        p = os.path.join(OPENBIM_DIR, "export", mod)
        with open(p, "r", encoding="utf-8") as f:
            content = f.read()
        matches = emoji_pattern.findall(content)
        assert len(matches) == 0, f"Found unexpected emojis in {mod}: {matches}"
