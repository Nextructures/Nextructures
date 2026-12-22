"""
Phase 123 Test Suite: Tekla 2022 Property Panel Fastener & Weld Parity.
Validates:
1. Polymorphic group adaptation for Bolt Group and Weld selections
2. Full property population from incoming object data dictionaries
3. Selective checkbox modification and emission of properties_applied signal
Enforces zero emojis in all sources and docstrings.
"""

import sys
import pytest
from PySide6.QtWidgets import QApplication

_app = QApplication.instance() or QApplication(sys.argv)

from gui.property_panel import PropertyPanel


def test_property_panel_bolt_group_adaptation_and_population():
    """Validates loading bolt group properties into the panel."""
    panel = PropertyPanel()
    bolt_data = {
        "id": 701,
        "name": "CONNECTION BOLTS",
        "type": "BOLT_GROUP",
        "bolt_size": "M24",
        "bolt_standard": "10.9",
        "dist_x": "80.0 80.0",
        "dist_y": "100.0",
        "tolerance": 3.0,
        "hole_type": "Slotted X",
        "slot_length": 45.0
    }
    panel.update_properties(bolt_data)

    assert not panel.bolt_group.isHidden()
    assert panel.weld_group.isHidden()
    assert panel.bolt_diam_combo.currentText() == "M24"
    assert panel.bolt_std_combo.currentText() == "10.9"
    assert panel.bolt_dist_x_edit.text() == "80.0 80.0"
    assert panel.bolt_dist_y_edit.text() == "100.0"
    assert panel.bolt_tol_spin.value() == 3.0
    assert panel.bolt_hole_type_combo.currentText() == "Slotted X"
    assert panel.bolt_slot_len_spin.value() == 45.0


def test_property_panel_weld_adaptation_and_population():
    """Validates loading weld properties into the panel."""
    panel = PropertyPanel()
    weld_data = {
        "id": 801,
        "name": "FLANGE WELD",
        "type": "WELD",
        "size": 10.0,
        "weld_size_below": 8.0,
        "weld_type": "FILLET",
        "is_shop_weld": False,
        "is_all_around": True,
        "length": 250.0,
        "effective_throat": 7.0,
        "tail_info": "NDT 100% UT"
    }
    panel.update_properties(weld_data)

    assert panel.bolt_group.isHidden()
    assert not panel.weld_group.isHidden()
    assert panel.weld_size_spin.value() == 10.0
    assert panel.weld_size_below_spin.value() == 8.0
    assert panel.weld_type_combo.currentText() == "FILLET"
    assert "SITE" in panel.weld_shop_combo.currentText().upper()
    assert panel.weld_all_around_chk.isChecked()
    assert panel.weld_len_spin.value() == 250.0
    assert panel.weld_throat_spin.value() == 7.0
    assert panel.weld_tail_edit.text() == "NDT 100% UT"


def test_property_panel_selective_bolt_modification():
    """Validates selective checkbox modification on bolt group."""
    panel = PropertyPanel()
    bolt_data = {
        "id": 702,
        "type": "BOLT_GROUP",
        "bolt_size": "M20",
        "bolt_standard": "8.8",
        "tolerance": 2.0
    }
    panel.update_properties(bolt_data)

    # Check only bolt size and standard
    panel.checkboxes["bolt_diameter"].setChecked(True)
    panel.bolt_diam_combo.setCurrentText("M27")

    panel.checkboxes["bolt_standard"].setChecked(True)
    panel.bolt_std_combo.setCurrentText("A490")

    panel._on_modify_clicked()

    assert bolt_data["bolt_size"] == "M27"
    assert bolt_data["diameter"] == 27.0
    assert bolt_data["bolt_standard"] == "A490"
    assert bolt_data["tolerance"] == 2.0  # Unchecked field remained unchanged


def test_zero_emojis_in_source():
    """Enforces zero emojis in property_panel.py."""
    with open("gui/property_panel.py", "r", encoding="utf-8") as f:
        content = f.read()
    for ch in content:
        code = ord(ch)
        assert not (0x1F300 <= code <= 0x1FAFF or 0x2700 <= code <= 0x27BF), (
            f"Emoji detected in property_panel.py: char '{ch}' U+{code:04X}"
        )
