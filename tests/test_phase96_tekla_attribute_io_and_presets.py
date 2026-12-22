"""
Unit and integration tests for Phase 96:
Tekla Structures Native Attribute File (standard.*) Reader, Writer,
and PropertyPanel Preset Manager.
"""
import sys as _sys
from pathlib import Path as _PathsPath
_openbim_root = _PathsPath(__file__).resolve().parent
while _openbim_root != _openbim_root.parent and not (_openbim_root / 'core' / 'paths.py').exists():
    _openbim_root = _openbim_root.parent
if str(_openbim_root) not in _sys.path:
    _sys.path.insert(0, str(_openbim_root))
from core.paths import ws_path

import os
import re
from pathlib import Path
import pytest
from export.tekla_attribute_io import TeklaAttributeIO


TEKLA_2022_ROOT = str(ws_path(r"2022.0"))
BLANK_SYSTEM_DIR = os.path.join(TEKLA_2022_ROOT, "Environments", "blank_project", "system")
STANDARD_CLM_PATH = os.path.join(BLANK_SYSTEM_DIR, "standard.clm")
STANDARD_PRT_PATH = os.path.join(BLANK_SYSTEM_DIR, "standard.prt")
STANDARD_SCR_PATH = os.path.join(BLANK_SYSTEM_DIR, "standard.scr")


def test_parse_authentic_tekla_standard_clm():
    """Verify parsing of authentic Tekla standard.clm column attribute file."""
    if not os.path.exists(STANDARD_CLM_PATH):
        pytest.skip(f"standard.clm not found at {STANDARD_CLM_PATH}")

    data = TeklaAttributeIO.parse_attribute_file(STANDARD_CLM_PATH)
    assert data["preset_name"] == "standard"
    assert data["extension"] == "clm"
    assert data["name"] == "COLUMN"
    assert data["profile"] == "WI300-15-20*300"
    assert data["material"] == "Steel_Undefined"
    assert data["class_color"] == "7"
    assert data["assembly_prefix"] == "C"
    assert data["position_plane"] == 0
    assert data["rotation"] == 0
    assert data["position_depth"] == 0
    assert data["dx1"] == -500.0
    assert data["dx2"] == 7200.0
    assert "dia_part_attr.name" in data["raw_attributes"]
    assert "dia_part_attr.profile" in data["raw_attributes"]


def test_parse_authentic_tekla_standard_prt():
    """Verify parsing of authentic Tekla standard.prt beam attribute file."""
    if not os.path.exists(STANDARD_PRT_PATH):
        pytest.skip(f"standard.prt not found at {STANDARD_PRT_PATH}")

    data = TeklaAttributeIO.parse_attribute_file(STANDARD_PRT_PATH)
    assert data["preset_name"] == "standard"
    assert data["extension"] == "prt"
    assert data["name"] == "BEAM"
    assert data["part_prefix"] == "b"
    assert data["assembly_prefix"] == "B"
    assert data["class_color"] == "3"
    assert data["rotation"] == 1
    assert data["position_depth"] == 2


def test_parse_authentic_tekla_standard_scr():
    """Verify parsing of authentic Tekla standard.scr bolt attribute file."""
    if not os.path.exists(STANDARD_SCR_PATH):
        pytest.skip(f"standard.scr not found at {STANDARD_SCR_PATH}")

    data = TeklaAttributeIO.parse_attribute_file(STANDARD_SCR_PATH)
    assert data["preset_name"] == "standard"
    assert data["extension"] == "scr"
    assert data["bolt_size"] == "20"
    assert data["bolt_standard"] == "UNDEFINED"
    assert data["tolerance"] == 2.0
    assert data["distx"] == "100.0"
    assert data["disty"] == "100.0"
    assert data["bolt_class"] == "1"


def test_write_and_roundtrip_attribute_file(tmp_path):
    """Verify writing and lossless roundtripping of Tekla attribute files."""
    custom_attrs = {
        "name": "MAIN_COLUMN",
        "profile": "HEA400",
        "material": "S355JR",
        "class_color": "5",
        "part_prefix": "c",
        "assembly_prefix": "C",
        "position_plane": 1,
        "offset_plane": 25.0,
        "rotation": 2,
        "rotation_angle": 45.0,
        "position_depth": 0,
        "offset_depth": 0.0,
        "dx1": 0.0,
        "dy1": 0.0,
        "dz1": 0.0,
        "dx2": 6000.0,
        "dy2": 0.0,
        "dz2": 0.0,
    }

    out_file = tmp_path / "MyColumn.clm"
    written_path = TeklaAttributeIO.write_attribute_file(str(out_file), custom_attrs, object_type="COLUMN")
    assert os.path.exists(written_path)

    # Read back and verify
    reloaded = TeklaAttributeIO.parse_attribute_file(written_path)
    assert reloaded["name"] == "MAIN_COLUMN"
    assert reloaded["profile"] == "HEA400"
    assert reloaded["material"] == "S355JR"
    assert reloaded["class_color"] == "5"
    assert reloaded["part_prefix"] == "c"
    assert reloaded["assembly_prefix"] == "C"
    assert reloaded["position_plane"] == 1
    assert reloaded["offset_plane"] == 25.0
    assert reloaded["rotation"] == 2
    assert reloaded["rotation_angle"] == 45.0


def test_list_presets_discovers_environment_and_model_attributes(tmp_path):
    """Verify preset discovery across authentic environments and active model."""
    # Environment search
    clm_presets = TeklaAttributeIO.list_presets("COLUMN")
    assert "standard" in clm_presets

    prt_presets = TeklaAttributeIO.list_presets("BEAM")
    assert "standard" in prt_presets

    scr_presets = TeklaAttributeIO.list_presets("BOLT")
    assert "standard" in scr_presets

    # Model attributes search
    model_attrs_dir = tmp_path / "attributes"
    model_attrs_dir.mkdir(parents=True, exist_ok=True)
    custom_preset_file = model_attrs_dir / "Roof_Truss_Beam.prt"
    TeklaAttributeIO.write_attribute_file(
        str(custom_preset_file),
        {"name": "ROOF_BEAM", "profile": "IPE300", "material": "S355JR"},
        object_type="BEAM"
    )

    discovered = TeklaAttributeIO.list_presets("BEAM", model_dir=str(tmp_path))
    assert "Roof_Truss_Beam" in discovered
    assert "standard" in discovered


def test_save_and_load_preset(tmp_path):
    """Verify high-level save_preset and load_preset APIs."""
    attrs_to_save = {
        "name": "HEAVY_COL",
        "profile": "W14X132",
        "material": "A992",
        "class_color": "2",
        "part_prefix": "c",
        "assembly_prefix": "COL",
    }

    saved_path = TeklaAttributeIO.save_preset(
        "Heavy_Col",
        "COLUMN",
        attrs_to_save,
        model_dir=str(tmp_path)
    )
    assert os.path.exists(saved_path)
    assert Path(saved_path).name == "Heavy_Col.clm"

    loaded_data = TeklaAttributeIO.load_preset("Heavy_Col", "COLUMN", model_dir=str(tmp_path))
    assert loaded_data is not None
    assert loaded_data["name"] == "HEAVY_COL"
    assert loaded_data["profile"] == "W14X132"
    assert loaded_data["material"] == "A992"
    assert loaded_data["class_color"] == "2"
    assert loaded_data["part_prefix"] == "c"
    assert loaded_data["assembly_prefix"] == "COL"


def test_property_panel_preset_integration(tmp_path, monkeypatch):
    """Verify PropertyPanel loads and applies presets dynamically."""
    from PySide6.QtWidgets import QApplication, QMessageBox
    app = QApplication.instance() or QApplication([])

    # Avoid blocking popup dialogs during automated tests
    monkeypatch.setattr(QMessageBox, "information", lambda *args, **kwargs: QMessageBox.StandardButton.Ok)
    monkeypatch.setattr(QMessageBox, "warning", lambda *args, **kwargs: QMessageBox.StandardButton.Ok)

    from gui.property_panel import PropertyPanel
    panel = PropertyPanel()
    panel.set_model_dir(str(tmp_path))

    # Switch active object type to COLUMN
    panel._adapt_polymorphic_groups("COLUMN")
    assert panel.active_object_type == "COLUMN"

    # Set UI properties
    panel.name_edit.setText("INTEG_COL")
    panel.profile_combo.setCurrentText("HEA300")
    panel.material_combo.setCurrentText("S355JR")
    panel.class_edit.setText("8")

    # Save as new preset
    panel.preset_combo.setEditText("Integ_Test_Col")
    panel._on_save_preset()

    # Verify file was written to tmp_path/attributes/Integ_Test_Col.clm
    expected_file = tmp_path / "attributes" / "Integ_Test_Col.clm"
    assert expected_file.exists()

    # Change UI properties
    panel.name_edit.setText("CHANGED")
    panel.profile_combo.setCurrentText("IPE100")

    # Load back the saved preset
    panel.preset_combo.setCurrentText("Integ_Test_Col")
    panel._on_load_preset()

    # Verify UI was updated from preset
    assert panel.name_edit.text() == "INTEG_COL"
    assert panel.profile_combo.currentText() == "HEA300"
    assert panel.material_combo.currentText() == "S355JR"
    assert panel.class_edit.text() == "8"


def test_no_emojis_in_phase96_files():
    """Verify strict zero-emoji policy across all Phase 96 touched files."""
    files_to_check = [
        str(ws_path(r"OpenBIM/export/tekla_attribute_io.py")),
        str(ws_path(r"OpenBIM/gui/property_panel.py")),
        __file__
    ]

    emoji_pattern = re.compile(
        r"[\U0001F600-\U0001F64F"  # emoticons
        r"\U0001F300-\U0001F5FF"  # symbols & pictographs
        r"\U0001F680-\U0001F6FF"  # transport & map
        r"\U0001F1E0-\U0001F1FF"  # flags (iOS)
        r"\U00002702-\U000027B0"
        r"\U000024C2-\U0001F251"
        r"]+",
        flags=re.UNICODE
    )

    for filepath in files_to_check:
        if os.path.exists(filepath):
            with open(filepath, "r", encoding="utf-8") as f:
                content = f.read()
                matches = emoji_pattern.findall(content)
                assert len(matches) == 0, f"Found emoji(s) {matches} in {filepath}"
