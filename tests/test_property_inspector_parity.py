"""
test_property_inspector_parity.py

Unit and integration test suite verifying full Tekla Structures 2022+ parity
for the NexTructures Property Inspector and Bulk Modification Engine:
- ProfilePickerDialog: live catalog lookup, section properties, search filtering
- MaterialPickerDialog: live material database, standards, mechanical properties
- PropertyPanel: polymorphic context-adaptation (Beam, Column, Plate, Bolt, Weld)
- Numbering Series & Mark Freeze state
- Real-time property search filter
- Signature Tekla "Checkbox Selective Bulk-Modification" engine for multi-selection (*varies*)
"""

import pytest
from PySide6.QtWidgets import QApplication, QMessageBox, QCheckBox
from gui.dialogs.profile_picker import ProfilePickerDialog
from gui.dialogs.material_picker import MaterialPickerDialog
from gui.property_panel import PropertyPanel

# Ensure QApplication instance exists
app = QApplication.instance()
if app is None:
    app = QApplication([])


def test_profile_picker_dialog_catalog_and_search():
    dlg = ProfilePickerDialog(current_profile="HEA300")
    assert len(dlg.all_profiles) > 20
    assert "HEA300" in dlg.all_profiles
    assert "W14X82" in dlg.all_profiles
    assert "IPE200" in dlg.all_profiles

    # Check that detail labels populated for HEA300
    assert "mm" in dlg.lbl_h.text()
    assert "kg/m" in dlg.lbl_weight.text()
    assert dlg.get_selected_profile() == "HEA300"


    # Search filter test
    dlg._on_search_changed("HEA")
    assert dlg.profile_list.count() > 0
    for i in range(dlg.profile_list.count()):
        assert "HEA" in dlg.profile_list.item(i).text()

    # Clear search
    dlg._on_search_changed("")
    assert dlg.profile_list.count() == len(dlg.all_profiles)


def test_material_picker_dialog_catalog_and_tabs():
    dlg = MaterialPickerDialog(current_material="S355JR")
    assert dlg.list_steel.count() > 0
    assert dlg.list_concrete.count() > 0
    assert dlg.list_rebar.count() > 0

    assert "MPa" in dlg.lbl_fy.text()
    assert "kg/m\u00b3" in dlg.lbl_density.text()
    assert dlg.get_selected_material() == "S355JR"

    # Select another material
    dlg.set_selected_material("A992")
    assert dlg.get_selected_material() == "A992"
    assert "AISC" in dlg.lbl_standard.text()


def test_property_panel_single_beam_inspection():
    panel = PropertyPanel()
    beam_data = {
        "id": 101,
        "name": "B1",
        "type": "BEAM",
        "profile": "HEA300",
        "material": "S355JR",
        "class": "2",
        "finish": "GALVANIZED",
        "cx": 1000.0,
        "cy": 2000.0,
        "cz": 4000.0,
        "on_plane": "Middle",
        "plane_offset": 15.0,
        "rotation_type": "Top",
        "rotation": 0.0,
        "at_depth": "Front",
        "depth_offset": -20.0,
        "dx_start": -15.0,
        "dx_end": -15.0,
        "part_prefix": "w",
        "part_start": 1,
        "ass_prefix": "B",
        "ass_start": 101,
        "comment": "Main roof beam",
        "fabricator": "Severfield"
    }

    panel.update_properties(beam_data)

    assert panel.name_edit.text() == "B1"
    assert panel.profile_combo.currentText() == "HEA300"
    assert panel.material_combo.currentText() == "S355JR"
    assert panel.class_edit.text() == "2"
    assert panel.finish_edit.text() == "GALVANIZED"
    assert panel.pos_x_spin.value() == 1000.0
    assert panel.plane_offset.value() == 15.0
    assert panel.depth_offset.value() == -20.0
    assert panel.end_dx_spin.value() == -15.0
    assert panel.part_prefix_edit.text() == "w"
    assert panel.ass_prefix_edit.text() == "B"
    assert panel.comment_edit.text() == "Main roof beam"

    # Groups for plates/bolts/welds should be hidden for beams
    assert panel.plate_group.isHidden()
    assert panel.bolt_group.isHidden()
    assert panel.weld_group.isHidden()


def test_property_panel_polymorphic_plate_and_bolts():
    panel = PropertyPanel()

    # Contour Plate
    plate_data = {
        "id": 201,
        "name": "BASEPLATE",
        "type": "PLATE",
        "material": "S275JR",
        "plate_thickness": 25.0,
        "plate_width": 450.0,
        "plate_length": 450.0
    }
    panel.update_properties(plate_data)
    assert not panel.plate_group.isHidden()
    assert panel.plate_th_spin.value() == 25.0
    assert panel.plate_w_spin.value() == 450.0
    assert panel.bolt_group.isHidden()

    # Bolt Group
    bolt_data = {
        "id": 301,
        "name": "BOLT_GROUP",
        "type": "BOLT_GROUP",
        "bolt_diameter": "M24",
        "bolt_standard": "10.9",
        "bolt_tolerance": 2.0,
        "bolt_pitch": 80.0
    }
    panel.update_properties(bolt_data)
    assert not panel.bolt_group.isHidden()
    assert panel.bolt_diam_combo.currentText() == "M24"
    assert panel.bolt_std_combo.currentText() == "10.9"
    assert panel.bolt_pitch_spin.value() == 80.0
    assert panel.plate_group.isHidden()



def test_property_panel_numbering_freeze_toggle():
    panel = PropertyPanel()
    assert panel.is_frozen is False

    panel._toggle_mark_freeze()
    assert panel.is_frozen is True
    assert "Frozen" in panel.btn_freeze_mark.text()

    panel._toggle_mark_freeze()
    assert panel.is_frozen is False
    assert "Unlocked" in panel.btn_freeze_mark.text()


def test_property_panel_search_filter():
    panel = PropertyPanel()
    assert len(panel.property_rows) > 10

    # Filter for "material"
    panel._on_filter_changed("material")
    # Only material row should remain visible
    mat_found = False
    for form, chk, widget, label_text in panel.property_rows:
        if "material" in label_text:
            mat_found = True
            assert not form.isRowVisible(chk) is False

    assert mat_found is True

    # Clear filter
    panel._on_filter_changed("")
    for form, chk, widget, label_text in panel.property_rows:
        assert form.isRowVisible(chk) is True


def test_property_panel_tekla_checkbox_bulk_modification():
    panel = PropertyPanel()

    # Create 3 heterogeneous beams
    beams = [
        {"id": 1, "name": "B1", "profile": "W14X90", "material": "S235JR", "class": "1", "cx": 100.0},
        {"id": 2, "name": "B2", "profile": "HEA300", "material": "S235JR", "class": "1", "cx": 200.0},
        {"id": 3, "name": "B3", "profile": "IPE200", "material": "S235JR", "class": "1", "cx": 300.0},
    ]

    panel.update_selection(beams)

    # Name and Profile vary -> display *varies*
    assert panel.name_edit.text() == "*varies*"
    assert panel.profile_combo.currentText() == "*varies*"
    # Material and Class are identical
    assert panel.material_combo.currentText() == "S235JR"
    assert panel.class_edit.text() == "1"

    # All checkboxes must start unchecked in multi-select mode
    for chk in panel.checkboxes.values():
        assert chk.isChecked() is False

    # Simulate user checking ONLY 'material' and changing it to A992
    panel.material_combo.setCurrentText("A992")
    panel.checkboxes["material"].setChecked(True)

    # Capture emitted signal
    captured = {}
    def on_applied(mod_fields, target_ids):
        captured["fields"] = mod_fields
        captured["ids"] = target_ids

    panel.properties_applied.connect(on_applied)

    # Click [Modify]
    panel._on_modify_clicked()

    assert "fields" in captured
    assert captured["ids"] == [1, 2, 3]
    # CRITICAL: ONLY material was modified!
    assert "material" in captured["fields"]
    assert captured["fields"]["material"] == "A992"
    # Profile, Name, Class, cx were NOT checked -> must NOT be modified!
    assert "profile" not in captured["fields"]
    assert "name" not in captured["fields"]
    assert "cx" not in captured["fields"]

    # Verify that beams in model updated their material while keeping distinct profiles
    assert beams[0]["material"] == "A992"
    assert beams[0]["profile"] == "W14X90"
    assert beams[1]["material"] == "A992"
    assert beams[1]["profile"] == "HEA300"
    assert beams[2]["material"] == "A992"
    assert beams[2]["profile"] == "IPE200"


def test_property_panel_presets(tmp_path):
    panel = PropertyPanel()
    panel.set_model_dir(str(tmp_path))
    panel.name_edit.setText("COLUMN")
    panel.profile_combo.setCurrentText("W14X90")
    panel.material_combo.setCurrentText("A992")
    panel.class_edit.setText("2")
    panel.preset_combo.setEditText("COLUMN_HEAVY")
    panel._on_save_preset()

    # Clear and reload
    panel.name_edit.setText("")
    panel.preset_combo.setCurrentText("COLUMN_HEAVY")
    panel._on_load_preset()

    assert panel.name_edit.text() == "COLUMN"
    assert panel.profile_combo.currentText() == "W14X90"
    assert panel.material_combo.currentText() == "A992"
    assert panel.class_edit.text() == "2"


def test_column_vertical_sizing_parity():
    panel = PropertyPanel()
    col_data = {
        "id": 501,
        "name": "C1",
        "type": "COLUMN",
        "profile": "W14X90",
        "material": "A992",
        "cx": 2000.0,
        "cy": 3000.0,
        "cz": 2000.0,
        "dz": 4000.0,
        "start_point": (2000.0, 3000.0, 0.0),
        "end_point": (2000.0, 3000.0, 4000.0),
    }

    panel.update_properties(col_data)

    # Verify column sizing fields
    assert panel.bottom_level_spin.value() == 0.0
    assert panel.top_level_spin.value() == 4000.0
    assert panel.col_height_spin.value() == 4000.0
    assert not panel.col_levels_widget.isHidden()
    assert panel.beam_levels_widget.isHidden()

    # User modifies Top Level from 4000 to 5200 mm
    panel.top_level_spin.setValue(5200.0)
    assert panel.col_height_spin.value() == 5200.0
    panel.checkboxes["top_level"].setChecked(True)

    panel._on_modify_clicked()

    # Check updated geometry
    assert col_data["top_level"] == 5200.0
    assert col_data["dz"] == 5200.0
    assert col_data["height"] == 5200.0
    assert col_data["end_point"] == (2000.0, 3000.0, 5200.0)
    assert col_data["start_point"] == (2000.0, 3000.0, 0.0)
    assert col_data["cz"] == 2600.0

    # User modifies Bottom Level to -800 mm (foundation embedment)
    panel.bottom_level_spin.setValue(-800.0)
    panel.checkboxes["bottom_level"].setChecked(True)
    panel._on_modify_clicked()

    assert col_data["bottom_level"] == -800.0
    assert col_data["dz"] == 6000.0
    assert col_data["start_point"] == (2000.0, 3000.0, -800.0)
    assert col_data["end_point"] == (2000.0, 3000.0, 5200.0)
    assert col_data["cz"] == 2200.0


def test_beam_levels_and_sloping_parity():
    panel = PropertyPanel()
    beam_data = {
        "id": 601,
        "name": "B1",
        "type": "BEAM",
        "profile": "IPE300",
        "material": "S355JR",
        "start_point": (0.0, 0.0, 3000.0),
        "end_point": (6000.0, 0.0, 3000.0),
        "length": 6000.0,
    }

    panel.update_properties(beam_data)

    assert panel.start_level_spin.value() == 3000.0
    assert panel.end_level_spin.value() == 3000.0
    assert panel.beam_length_spin.value() == 6000.0
    assert "Level" in panel.slope_display.text()
    assert not panel.beam_levels_widget.isHidden()
    assert panel.col_levels_widget.isHidden()

    # User slopes the beam: start level 3000 -> 3500, end level 3000 -> 4500
    panel.start_level_spin.setValue(3500.0)
    panel.end_level_spin.setValue(4500.0)
    panel.checkboxes["start_level"].setChecked(True)
    panel.checkboxes["end_level"].setChecked(True)

    panel._on_modify_clicked()

    assert beam_data["start_level"] == 3500.0
    assert beam_data["end_level"] == 4500.0
    assert beam_data["start_point"] == (0.0, 0.0, 3500.0)
    assert beam_data["end_point"] == (6000.0, 0.0, 4500.0)
    assert beam_data["cz"] == 4000.0


def test_beam_length_vector_projection_sizing():
    panel = PropertyPanel()
    # 3-4-5 triangle horizontal beam
    beam_data = {
        "id": 701,
        "name": "BRACE_1",
        "type": "BRACE",
        "profile": "SHS120x120x6",
        "start_point": (1000.0, 2000.0, 0.0),
        "end_point": (4000.0, 6000.0, 0.0), # dx=3000, dy=4000, L=5000
    }

    panel.update_properties(beam_data)
    assert pytest.approx(panel.beam_length_spin.value(), 0.01) == 5000.0

    # Extend beam length along 3D unit direction from 5000 mm to 10000 mm
    panel.beam_length_spin.setValue(10000.0)
    panel.checkboxes["beam_length"].setChecked(True)

    panel._on_modify_clicked()

    assert pytest.approx(beam_data["beam_length"], 0.01) == 10000.0
    # Direction unit: (3/5, 4/5, 0) = (0.6, 0.8, 0)
    # New end point: (1000 + 6000, 2000 + 8000, 0) = (7000, 10000, 0)
    assert pytest.approx(beam_data["end_point"][0], 0.01) == 7000.0
    assert pytest.approx(beam_data["end_point"][1], 0.01) == 10000.0
    assert pytest.approx(beam_data["end_point"][2], 0.01) == 0.0
    assert pytest.approx(beam_data["cx"], 0.01) == 4000.0
    assert pytest.approx(beam_data["cy"], 0.01) == 6000.0


def test_end_offsets_3d_parity():
    panel = PropertyPanel()
    beam_data = {
        "id": 801,
        "name": "B_OFFSETS",
        "type": "BEAM",
        "dx_start": 0.0, "dy_start": 0.0, "dz_start": 0.0,
        "dx_end": 0.0, "dy_end": 0.0, "dz_end": 0.0,
    }
    panel.update_properties(beam_data)

    panel.end_dx_spin.setValue(-25.0)
    panel.end_dy_spin.setValue(10.0)
    panel.end_dz_spin.setValue(-15.0)
    panel.checkboxes["start_offsets"].setChecked(True)

    panel.end_dx2_spin.setValue(-30.0)
    panel.end_dy2_spin.setValue(0.0)
    panel.end_dz2_spin.setValue(20.0)
    panel.checkboxes["end_offsets"].setChecked(True)

    panel._on_modify_clicked()

    assert beam_data["dx_start"] == -25.0
    assert beam_data["dy_start"] == 10.0
    assert beam_data["dz_start"] == -15.0
    assert beam_data["dx_end"] == -30.0
    assert beam_data["dy_end"] == 0.0
    assert beam_data["dz_end"] == 20.0


def test_deforming_analysis_cast_unit_parity():
    panel = PropertyPanel()

    # Steel beam with deforming and analysis
    beam_data = {
        "id": 901,
        "name": "B_HEAVY",
        "type": "BEAM",
        "camber": 35.0,
        "shortening": 12.0,
        "warp_start": 2.5,
        "warp_end": -2.5,
        "start_release": "PINNED (My, Mz)",
        "end_release": "FIXED",
        "unbraced_length": 4500.0,
        "effective_k": 0.85,
    }
    panel.update_properties(beam_data)

    assert panel.camber_spin.value() == 35.0
    assert panel.shortening_spin.value() == 12.0
    assert panel.warp_start_spin.value() == 2.5
    assert panel.warp_end_spin.value() == -2.5
    assert panel.start_release_combo.currentText() == "PINNED (My, Mz)"
    assert panel.end_release_combo.currentText() == "FIXED"
    assert panel.unbraced_len_spin.value() == 4500.0
    assert panel.effective_k_spin.value() == 0.85

    assert not panel.deforming_group.isHidden()
    assert not panel.analysis_group.isHidden()
    assert panel.cast_unit_group.isHidden()

    # Concrete Column with Cast Unit
    conc_data = {
        "id": 902,
        "name": "C_CONC",
        "type": "CONCRETE_COLUMN",
        "cast_unit_type": "CAST_IN_PLACE",
        "pour_phase": 3,
        "concrete_cover": 50.0,
    }
    panel.update_properties(conc_data)

    assert not panel.cast_unit_group.isHidden()
    assert panel.cast_unit_combo.currentText() == "CAST_IN_PLACE"
    assert panel.pour_phase_spin.value() == 3
    assert panel.cover_spin.value() == 50.0

    # Modify concrete parameters
    panel.cast_unit_combo.setCurrentText("PRECAST")
    panel.checkboxes["cast_unit_type"].setChecked(True)
    panel.cover_spin.setValue(35.0)
    panel.checkboxes["concrete_cover"].setChecked(True)
    panel._on_modify_clicked()

    assert conc_data["cast_unit_type"] == "PRECAST"
    assert conc_data["concrete_cover"] == 35.0

