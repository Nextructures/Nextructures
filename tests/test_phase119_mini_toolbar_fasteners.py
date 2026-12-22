"""
Phase 119 Test Suite: Contextual Floating Mini-Toolbar (Floating HUD) Fastener Mode Parity.
Verifies dynamic morphing of FloatingMiniToolbar between:
1. Structural Member mode (profile, material, class, cuts, rotate, flip)
2. Bolt Group mode (diameter M12-M36, standard, tolerance, hole type, dist X, dist Y)
3. Weld mode (size 1-50mm, type, shop/site flag, all-around contour, length)
Enforces zero emojis in all sources and docstrings.
"""

import sys
import pytest
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt

# Ensure QApplication exists for widget testing
_app = QApplication.instance() or QApplication(sys.argv)

from gui.floating_mini_toolbar import FloatingMiniToolbar


def test_mini_toolbar_member_mode_display():
    """Validates default member mode controls visibility when a beam/column is selected."""
    tb = FloatingMiniToolbar()
    elem = {
        "id": 101,
        "type": "BEAM",
        "profile": "HEA300",
        "material": "S355JR",
        "class": "2",
        "dx_offset": 50.0
    }
    tb.set_element(elem)

    assert not tb.member_widget.isHidden()
    assert tb.bolt_widget.isHidden()
    assert tb.weld_widget.isHidden()
    assert tb.profile_combo.currentText() == "HEA300"
    assert tb.material_combo.currentText() == "S355JR"
    assert tb.spin_dx.value() == 50.0


def test_mini_toolbar_bolt_group_mode_morphing():
    """Validates dynamic morphing into Bolt Group mode with full parameter population."""
    tb = FloatingMiniToolbar()
    bolt_elem = {
        "id": 201,
        "type": "BOLT_GROUP",
        "bolt_size": "M24",
        "bolt_standard": "10.9",
        "tolerance": 2.5,
        "hole_type": "Slotted X",
        "dist_x": "80.0 80.0",
        "dist_y": "120.0"
    }
    tb.set_element(bolt_elem)

    assert tb.member_widget.isHidden()
    assert not tb.bolt_widget.isHidden()
    assert tb.weld_widget.isHidden()
    assert tb.cb_bolt_size.currentText() == "M24"
    assert tb.cb_bolt_std.currentText() == "10.9"
    assert tb.spin_bolt_tol.value() == 2.5
    assert tb.cb_bolt_hole.currentText() == "Slotted X"
    assert tb.edit_dist_x.text() == "80.0 80.0"
    assert tb.edit_dist_y.text() == "120.0"


def test_mini_toolbar_weld_mode_morphing():
    """Validates dynamic morphing into Weld mode with full parameter population."""
    tb = FloatingMiniToolbar()
    weld_elem = {
        "id": 301,
        "type": "WELD",
        "size": 8.0,
        "weld_type": "FILLET",
        "is_shop_weld": False,
        "is_all_around": True,
        "dx": 150.0
    }
    tb.set_element(weld_elem)

    assert tb.member_widget.isHidden()
    assert tb.bolt_widget.isHidden()
    assert not tb.weld_widget.isHidden()
    assert tb.spin_weld_size.value() == 8.0
    assert tb.cb_weld_type.currentText() == "FILLET"
    assert not tb.btn_weld_shop.isChecked()
    assert tb.btn_weld_shop.text() == "Site"
    assert tb.btn_weld_all_around.isChecked()
    assert tb.spin_weld_len.value() == 150.0


def test_mini_toolbar_fastener_signals():
    """Validates emission of fastener signals on user interaction."""
    tb = FloatingMiniToolbar()
    signals_received = {}

    tb.bolt_size_changed.connect(lambda val: signals_received.setdefault("bolt_size", val))
    tb.bolt_standard_changed.connect(lambda val: signals_received.setdefault("bolt_std", val))
    tb.bolt_tolerance_changed.connect(lambda val: signals_received.setdefault("bolt_tol", val))
    tb.weld_size_changed.connect(lambda val: signals_received.setdefault("weld_size", val))
    tb.weld_shop_toggled.connect(lambda val: signals_received.setdefault("weld_shop", val))

    tb.cb_bolt_size.setCurrentText("M30")
    tb.cb_bolt_std.setCurrentText("A325")
    tb.spin_bolt_tol.setValue(3.0)
    tb.spin_weld_size.setValue(12.0)
    tb.btn_weld_shop.setChecked(False)

    assert signals_received.get("bolt_size") == "M30"
    assert signals_received.get("bolt_std") == "A325"
    assert signals_received.get("bolt_tol") == 3.0
    assert signals_received.get("weld_size") == 12.0
    assert signals_received.get("weld_shop") is False


def test_zero_emojis_in_source():
    """Enforces zero emojis in floating_mini_toolbar.py."""
    with open("gui/floating_mini_toolbar.py", "r", encoding="utf-8") as f:
        content = f.read()
    for ch in content:
        code = ord(ch)
        assert not (0x1F300 <= code <= 0x1FAFF or 0x2700 <= code <= 0x27BF), (
            f"Emoji detected in floating_mini_toolbar.py: char '{ch}' U+{code:04X}"
        )
