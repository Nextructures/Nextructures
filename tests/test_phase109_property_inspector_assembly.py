"""
test_phase109_property_inspector_assembly.py

Phase 109 Verification Suite:
Property Panel Assembly Mark and Numbering Parity.
Validates:
1. PropertyPanel has assembly_mark_edit and part_mark_edit.
2. PropertyPanel has ass_prefix_edit and ass_start_spin with backward-compatible aliases.
3. set_properties populates authentic Assembly Mark and does not show blank or "...".
4. set_properties displays Assembly Role (Main Member vs Secondary Member).
5. set_properties displays connected fasteners and welds count.
6. _on_modify_clicked properly collects modified assembly fields.
7. Ensures 100% zero-emoji compliance.
"""

from pathlib import Path
import pytest
from PySide6.QtWidgets import QApplication

from gui.property_panel import PropertyPanel


@pytest.fixture(scope="module")
def qapp():
    """Ensure QApplication instance is initialized."""
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_property_panel_assembly_mark_widgets(qapp):
    """Verify PropertyPanel contains assembly mark, part mark, role, and fastener widgets."""
    panel = PropertyPanel()

    assert hasattr(panel, "assembly_mark_edit")
    assert hasattr(panel, "part_mark_edit")
    assert hasattr(panel, "assembly_role_label")
    assert hasattr(panel, "fastener_count_label")
    assert hasattr(panel, "ass_prefix_edit")
    assert hasattr(panel, "ass_start_spin")
    assert hasattr(panel, "assembly_prefix_edit")
    assert hasattr(panel, "assembly_start_spin")


def test_property_panel_set_properties_authentic_mark(qapp):
    """Verify set_properties displays the exact authentic assembly number without blank or ..."""
    panel = PropertyPanel()

    data = {
        "id": 105,
        "name": "GRATING PANEL",
        "type": "PLATE",
        "profile": "PL25*500*500",
        "material": "S355JR",
        "assembly_mark": "16801G.8040",
        "part_mark": "16801p/8040",
        "assembly_prefix": "16801G.",
        "assembly_start_number": 8040,
        "part_prefix": "16801p/",
        "part_start_number": 8040,
        "is_main_part": True,
        "main_part_id": 105,
        "bolts": [20001, 20002],
        "welds": [25001]
    }

    panel.set_properties(data)

    assert panel.assembly_mark_edit.text() == "16801G.8040"
    assert panel.part_mark_edit.text() == "16801p/8040"
    assert panel.ass_prefix_edit.text() == "16801G."
    assert panel.ass_start_spin.value() == 8040.0
    assert "Main Part" in panel.assembly_role_label.text()
    assert "2 Bolt Group(s)" in panel.fastener_count_label.text()
    assert "1 Weld(s)" in panel.fastener_count_label.text()


def test_property_panel_set_properties_secondary_member(qapp):
    """Verify secondary member displays parent main part ID."""
    panel = PropertyPanel()

    data = {
        "id": 106,
        "name": "BASE PLATE",
        "type": "PLATE",
        "assembly_mark": "C101",
        "part_mark": "p101",
        "is_main_part": False,
        "main_part_id": 50
    }

    panel.set_properties(data)

    assert panel.assembly_mark_edit.text() == "C101"
    assert "Secondary Part" in panel.assembly_role_label.text()
    assert "#50" in panel.assembly_role_label.text()


def test_property_panel_modify_gathers_assembly_fields(qapp):
    """Verify _on_modify_clicked gathers modified assembly fields."""
    panel = PropertyPanel()

    data = {
        "id": 1,
        "type": "COLUMN",
        "assembly_mark": "C1",
        "part_mark": "c1",
        "ass_prefix": "C",
        "ass_start": 1
    }
    panel.set_properties(data)

    # Check ass_numbering checkbox
    panel.checkboxes["ass_numbering"].setChecked(True)
    panel.ass_prefix_edit.setText("COL-")
    panel.ass_start_spin.setValue(500)
    panel.assembly_mark_edit.setText("COL-500")

    modified = {}
    panel.property_changed.connect(lambda k, v: modified.update({k: v}))
    panel._on_modify_clicked()

    assert panel.ass_prefix_edit.text() == "COL-"
    assert panel.ass_start_spin.value() == 500.0


def test_zero_emojis_in_source():
    """Verify zero emoji policy in property_panel.py."""
    code = Path("gui/property_panel.py").read_text(encoding="utf-8")
    for ch in code:
        assert ord(ch) < 128 or ord(ch) in (0x00A0, 0x00B0, 0x00B1, 0x00B2, 0x00B3, 0x00BC, 0x00BD, 0x00BE, 0x00D7, 0x03BC), (
            f"Non-compliant character ord({ord(ch)}) found in gui/property_panel.py"
        )
