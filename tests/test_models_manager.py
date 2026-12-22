import os
import shutil
import tempfile
from pathlib import Path
import pytest

from core.models_manager import (
    get_default_models_dir,
    get_other_software_models_dir,
    ensure_model_directories,
    resolve_model_folder,
    register_opened_model,
    get_registered_recent_models,
    discover_all_models
)


@pytest.fixture
def temp_models_env():
    with tempfile.TemporaryDirectory() as tmpdir:
        old_env = os.environ.get("NEXTRUCTURES_MODELS_DIR")
        os.environ["NEXTRUCTURES_MODELS_DIR"] = tmpdir
        yield Path(tmpdir)
        if old_env is not None:
            os.environ["NEXTRUCTURES_MODELS_DIR"] = old_env
        else:
            os.environ.pop("NEXTRUCTURES_MODELS_DIR", None)


def test_ensure_model_directories(temp_models_env):
    primary, other = ensure_model_directories()
    assert primary.exists() and primary.is_dir()
    assert other.exists() and other.is_dir()
    assert other.name == "Other Software Models"


def test_resolve_model_folder_exact_db1(temp_models_env):
    # Create sample model folder: My_Steel_Warehouse
    model_folder = temp_models_env / "My_Steel_Warehouse"
    model_folder.mkdir()
    db1_file = model_folder / "My_Steel_Warehouse.db1"
    db1_file.write_text("DUMMY DB1 BINARY CONTENT")

    res = resolve_model_folder(model_folder)
    assert res["is_valid"] is True
    assert res["model_name"] == "My_Steel_Warehouse"
    assert res["db1_filename"] == "My_Steel_Warehouse.db1"
    assert res["detected_type"] == "INDUSTRY_DB1"


def test_resolve_model_folder_any_db1(temp_models_env):
    # Model folder has a .db1 named differently
    model_folder = temp_models_env / "Project_Omega"
    model_folder.mkdir()
    db1_file = model_folder / "model_database.db1"
    db1_file.write_text("SAMPLE DB1")

    res = resolve_model_folder(model_folder)
    assert res["is_valid"] is True
    assert res["model_name"] == "Project_Omega"
    assert res["db1_filename"] == "model_database.db1"


def test_resolve_model_from_file_path(temp_models_env):
    model_folder = temp_models_env / "Beam_Structure"
    model_folder.mkdir()
    db1_file = model_folder / "Beam_Structure.db1"
    db1_file.write_text("DB1 CONTENT")

    # Pass the .db1 file directly
    res = resolve_model_folder(db1_file)
    assert res["is_valid"] is True
    assert res["model_name"] == "Beam_Structure"
    assert res["db1_path"] == str(db1_file.resolve())


def test_recent_models_persistence(temp_models_env):
    model_folder = temp_models_env / "Test_Recent_1"
    model_folder.mkdir()

    register_opened_model(model_folder, display_name="Test Recent Model 1")
    recent = get_registered_recent_models()
    assert len(recent) == 1
    assert recent[0]["name"] == "Test Recent Model 1"
    assert recent[0]["status"] == "ACTIVE"


def test_discover_all_models(temp_models_env):
    # Create native model in primary dir
    p_mod = temp_models_env / "Native_BIM_1"
    p_mod.mkdir()

    # Create imported model in Other Software Models
    other_dir = temp_models_env / "Other Software Models"
    other_dir.mkdir(exist_ok=True)
    o_mod = other_dir / "Legacy_Tekla_1"
    o_mod.mkdir()

    models = discover_all_models()
    names = [m[0] for m in models]
    assert "Native_BIM_1" in names
    assert "Legacy_Tekla_1" in names
