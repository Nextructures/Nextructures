"""
test_tekla_model_writer.py

Unit tests for Tekla Structures 2022 Model Folder Writer & Offline Reader roundtrip.
"""

import pytest
import shutil
from pathlib import Path
from export.tekla_model_writer import TeklaModelWriter
from export.tekla_offline_reader import TeklaOfflineReader

def test_tekla_model_folder_writer_and_reader(tmp_path):
    writer = TeklaModelWriter()
    reader = TeklaOfflineReader()

    test_objects = [
        {"id": 1, "name": "Column C1", "type": "COLUMN", "profile": "W14X82", "material": "A992", "class": "1", "cx": 0, "cy": 0, "cz": 2000, "dx": 260, "dy": 260, "dz": 4000},
        {"id": 2, "name": "Beam B1", "type": "BEAM", "profile": "HEA300", "material": "S355JR", "class": "2", "cx": 3000, "cy": 0, "cz": 4000, "dx": 6000, "dy": 290, "dz": 300}
    ]

    model_dir = tmp_path / "TestTeklaModel"
    written_folder = writer.write_tekla_model_folder(str(model_dir), test_objects, model_name="TestTeklaModel")

    # Verify Tekla folder structure created
    p = Path(written_folder)
    assert p.exists()
    assert (p / "TeklaStructuresModel.xml").exists()
    assert (p / "options.ini").exists()
    assert (p / "save_history.log").exists()
    assert (p / "TestTeklaModel.db1").exists()
    assert (p / "attributes").is_dir()
    assert (p / "drawings").is_dir()

    # Test reading back via TeklaOfflineReader
    res = reader.read_model(written_folder)
    assert res["model_name"] == "TestTeklaModel"
    assert res["objects_count"] >= 2
    assert len(res["objects"]) >= 2
