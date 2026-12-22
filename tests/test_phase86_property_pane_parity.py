import pytest
from PySide6.QtWidgets import QApplication

from gui.property_panel import PropertyPanel


@pytest.fixture
def app():
    instance = QApplication.instance()
    if not instance:
        instance = QApplication([])
    return instance


@pytest.fixture
def prop_panel(app):
    panel = PropertyPanel()
    return panel


def test_phase86_property_pane_selective_modify(prop_panel):
    """Verify that only checked properties are included in modification."""
    col = {
        "id": 1,
        "name": "COLUMN_ORIG",
        "profile": "W14X90",
        "material": "A992",
        "class": "1",
        "type": "COLUMN"
    }
    prop_panel.update_properties(col)

    applied = []
    prop_panel.properties_applied.connect(lambda fields, ids: applied.append((fields, ids)))

    # Uncheck all, then edit only Material to A36
    prop_panel._set_all_checkboxes(False)
    assert prop_panel.checkboxes["material"].isChecked() is False

    # Simulate user changing material
    prop_panel.material_combo.setCurrentText("A36")

    # Change tracking: checkbox auto-checked, field highlighted in yellow
    assert prop_panel.checkboxes["material"].isChecked() is True
    assert "material" in prop_panel._modified_keys

    # Click Modify
    prop_panel.btn_modify.click()

    assert len(applied) == 1
    fields, ids = applied[0]
    assert "material" in fields
    assert fields["material"] == "A36"
    # Other fields were unchecked, so they must not be modified
    assert "name" not in fields
    assert "class" not in fields

    # After modify, modified highlights must be cleared
    assert len(prop_panel._modified_keys) == 0


def test_phase86_property_pane_change_tracking_yellow_highlight(prop_panel):
    """Verify editing a property applies yellow styling and clearing restores styling."""
    beam = {
        "id": 2,
        "name": "BEAM_1",
        "profile": "IPE200",
        "material": "S235JR",
        "class": "3",
        "type": "BEAM"
    }
    prop_panel.update_properties(beam)

    # Edit name
    prop_panel.name_edit.setText("MAIN_GIRDER")
    assert "name" in prop_panel._modified_keys
    widget = prop_panel.property_widgets.get("name")
    assert widget is not None
    assert "#fef9c3" in widget.styleSheet()

    # Clearing highlights restores style
    prop_panel.clear_all_modified_highlights()
    assert len(prop_panel._modified_keys) == 0
    assert widget.styleSheet() == ""


def test_phase86_property_pane_get_button(prop_panel):
    """Verify Get button reloads properties and resets highlights."""
    beam = {
        "id": 3,
        "name": "ROOF_BEAM",
        "profile": "HEA200",
        "material": "S355JR",
        "class": "2",
        "type": "BEAM"
    }
    prop_panel.update_properties(beam)

    # User modifies field without clicking Modify
    prop_panel.name_edit.setText("UNSAVED_NAME")
    assert "name" in prop_panel._modified_keys

    # User clicks Get to revert to selected model element
    prop_panel.btn_get.click()

    assert prop_panel.name_edit.text() == "ROOF_BEAM"
    assert len(prop_panel._modified_keys) == 0
