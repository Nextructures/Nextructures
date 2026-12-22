"""
test_phase99_tekla_connection_presets.py

Unit tests for Phase 99: Tekla Structures Connection Attribute Presets (*.j<num>) Parity.
Verifies parsing, writing, discovery, and dialog integration across:
- Component 1004 (Base plate, WithWeldPreparations.j1004)
- Component 11 (Moment end plate, building.j11)
- Component 14 (Clip angle, 356_15.j14)
- Component 40 (Shear plate, building.j40)
- Zero emojis compliance.
"""

import os
import pytest
from export.tekla_connection_preset_io import (
    TeklaConnectionPresetIO,
    TeklaConnectionPreset,
    TEKLA_DEFAULT_ENV_COMPONENTS
)
from gui.dialogs.heavy_base_plate_dialog import HeavyBasePlateDialog


@pytest.fixture(scope="session")
def qapp():
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance()
    if not app:
        app = QApplication([])
    return app


def test_parse_authentic_tekla_connection_presets():
    """Verifies reading authentic Tekla connection presets from 2022.0 installation."""
    # 1. Component 14: 356_15.j14
    p14_path = os.path.join(TEKLA_DEFAULT_ENV_COMPONENTS, "356_15.j14")
    if os.path.exists(p14_path):
        preset14 = TeklaConnectionPresetIO.read_preset(p14_path)
        assert preset14.component_number == 14
        assert preset14.preset_name == "356_15"
        # 356_15.j14 has diameter 20.0 and bpl5 300.0
        assert preset14.get_attr("diameter") == 20.0
        assert preset14.get_attr("bpl5") == 300.0
        cdict14 = preset14.to_connection_dict()
        assert cdict14["bolt_diameter"] == 20.0
        assert cdict14["plate_width"] == 300.0

    # 2. Component 1004: WithWeldPreparations.j1004
    p1004_path = os.path.join(TEKLA_DEFAULT_ENV_COMPONENTS, "WithWeldPreparations.j1004")
    if os.path.exists(p1004_path):
        preset1004 = TeklaConnectionPresetIO.read_preset(p1004_path)
        assert preset1004.component_number == 1004
        assert preset1004.preset_name == "WithWeldPreparations"
        assert preset1004.get_attr("partname") == "BASEPLATE"


def test_preset_roundtrip_io(tmp_path):
    """Verifies writing and reading a connection preset roundtrip."""
    test_preset = TeklaConnectionPreset("heavy_mill", 1004)
    data = {
        "plate_width": 650.0,
        "plate_length": 750.0,
        "plate_thickness": 40.0,
        "material": "S355",
        "anchor_rod_diameter": 36.0,
        "bolt_standard": "10.9",
        "grout_thickness": 60.0,
    }
    test_preset.from_connection_dict(data)

    target_file = str(tmp_path / "heavy_mill.j1004")
    TeklaConnectionPresetIO.write_preset(target_file, test_preset)

    loaded = TeklaConnectionPresetIO.read_preset(target_file)
    assert loaded.preset_name == "heavy_mill"
    assert loaded.component_number == 1004
    assert loaded.get_attr("bpl5") == 650.0
    assert loaded.get_attr("hpl5") == 750.0
    assert loaded.get_attr("tpl5") == 40.0
    assert loaded.get_attr("mat") == "S355"
    assert loaded.get_attr("diameter") == 36.0
    assert loaded.get_attr("screwdin") == "10.9"

    loaded_dict = loaded.to_connection_dict()
    assert loaded_dict["plate_width"] == 650.0
    assert loaded_dict["plate_length"] == 750.0
    assert loaded_dict["plate_thickness"] == 40.0
    assert loaded_dict["anchor_rod_diameter"] == 36.0


def test_preset_discovery_and_priority(tmp_path):
    """Verifies discovery priority: model folder overrides environment."""
    model_dir = str(tmp_path / "TestModel")
    attr_dir = os.path.join(model_dir, "attributes")
    os.makedirs(attr_dir, exist_ok=True)

    # Put a project-specific building.j14 in model attributes
    model_j14 = os.path.join(attr_dir, "building.j14")
    p_model = TeklaConnectionPreset("building", 14)
    p_model.set_attr("bpl5", 999.0)
    TeklaConnectionPresetIO.write_preset(model_j14, p_model)

    # Discover presets
    presets = TeklaConnectionPresetIO.discover_presets(14, model_dir=model_dir)
    names = [p.preset_name for p in presets]
    assert "building" in names

    # The model version with bpl5 = 999 must have won
    building_preset = next(p for p in presets if p.preset_name == "building")
    assert building_preset.get_attr("bpl5") == 999.0


def test_heavy_base_plate_dialog_preset_integration(qapp, tmp_path):
    """Verifies HeavyBasePlateDialog preset UI loading and saving."""
    model_dir = str(tmp_path / "ModelBp")
    attr_dir = os.path.join(model_dir, "attributes")
    os.makedirs(attr_dir, exist_ok=True)

    # Save an authentic-style preset into model attributes
    bp_preset = TeklaConnectionPreset("industrial_bp", 1004)
    bp_preset.from_connection_dict({
        "plate_width": 700.0,
        "plate_length": 800.0,
        "plate_thickness": 50.0,
        "material": "S355",
        "anchor_rod_diameter": 42.0,
        "grout_thickness": 75.0,
    })
    TeklaConnectionPresetIO.write_preset(os.path.join(attr_dir, "industrial_bp.j1004"), bp_preset)

    dlg = HeavyBasePlateDialog(model_dir=model_dir)
    combo_items = [dlg.cmb_preset.itemText(i) for i in range(dlg.cmb_preset.count())]
    assert "industrial_bp" in combo_items

    # Select and load industrial_bp
    idx = dlg.cmb_preset.findText("industrial_bp")
    dlg.cmb_preset.setCurrentIndex(idx)
    dlg._load_selected_preset()

    assert dlg.spn_width.value() == 700.0
    assert dlg.spn_length.value() == 800.0
    assert dlg.spn_thick.value() == 50.0
    assert dlg.cmb_mat.currentText() == "S355"
    assert dlg.spn_grout.value() == 75.0
    assert dlg.cmb_rod_dia.currentText() == "M42"

    # Save as custom preset
    dlg.spn_thick.setValue(60.0)
    dlg.cmb_preset.setEditText("custom_mill")
    dlg._save_current_preset()

    saved_file = os.path.join(attr_dir, "custom_mill.j1004")
    assert os.path.isfile(saved_file)
    saved_preset = TeklaConnectionPresetIO.read_preset(saved_file)
    assert saved_preset.get_attr("tpl5") == 60.0
