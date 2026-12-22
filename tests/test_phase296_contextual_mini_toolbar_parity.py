"""
test_phase296_contextual_mini_toolbar_parity.py

Parity Test Suite for Tekla Structures 2022+ Contextual Mini-Toolbar (CMT).
Validates dynamic morphing, direct modification toggles, representation modes,
and instant fastener/weld parameter tweaking.
"""

import sys
import os
import pytest
from PySide6.QtWidgets import QApplication

OPENBIM_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if OPENBIM_DIR not in sys.path:
    sys.path.insert(0, OPENBIM_DIR)

from gui.floating_mini_toolbar import FloatingMiniToolbar


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_contextual_mini_toolbar_creation_and_parity_controls(qapp):
    """Verify presence of DM toggle, representation mode, and Inquire buttons."""
    toolbar = FloatingMiniToolbar()
    assert hasattr(toolbar, "btn_dm")
    assert hasattr(toolbar, "cb_rep")
    assert hasattr(toolbar, "btn_inquire")
    assert hasattr(toolbar, "btn_pin")
    assert hasattr(toolbar, "btn_delete")

    # Test DM signal
    dm_events = []
    toolbar.direct_modification_toggled.connect(lambda b: dm_events.append(b))
    toolbar.btn_dm.setChecked(True)
    assert len(dm_events) == 1
    assert dm_events[0] is True

    # Test Inquire signal
    inquire_events = []
    toolbar.inquire_requested.connect(lambda: inquire_events.append(True))
    toolbar.btn_inquire.click()
    assert len(inquire_events) == 1

    # Test Representation signal
    rep_events = []
    toolbar.representation_mode_changed.connect(lambda mode: rep_events.append(mode))
    toolbar.cb_rep.setCurrentIndex(1)  # Wireframe (mode 2)
    assert len(rep_events) == 1
    assert rep_events[0] == 2


def test_contextual_mini_toolbar_mode_morphing(qapp):
    """Verify dynamic morphing between Member, Bolt, and Weld modes."""
    toolbar = FloatingMiniToolbar()

    # 1. Structural Member Mode
    member_data = {
        "id": 1,
        "type": "BEAM",
        "profile": "UB457x191x67",
        "material": "S355JR",
        "class": "3",
    }
    toolbar.set_element(member_data)
    assert not toolbar.member_widget.isHidden()
    assert toolbar.bolt_widget.isHidden()
    assert toolbar.weld_widget.isHidden()
    assert toolbar.profile_combo.currentText() == "UB457x191x67"
    assert toolbar.material_combo.currentText() == "S355JR"

    # 2. Bolt Group Mode
    bolt_data = {
        "id": 2,
        "type": "BOLT_GROUP",
        "bolt_size": "M24",
        "bolt_standard": "10.9",
        "tolerance": 3.0,
        "dist_x": "70 70",
        "dist_y": "100",
    }
    toolbar.set_element(bolt_data)
    assert not toolbar.bolt_widget.isHidden()
    assert toolbar.member_widget.isHidden()
    assert toolbar.weld_widget.isHidden()
    assert toolbar.cb_bolt_size.currentText() == "M24"
    assert toolbar.cb_bolt_std.currentText() == "10.9"
    assert toolbar.spin_bolt_tol.value() == 3.0

    # 3. Weld Mode
    weld_data = {
        "id": 3,
        "type": "WELD",
        "size": 8.0,
        "weld_type": "FILLET",
        "shop_weld": False,
        "is_all_around": True,
    }
    toolbar.set_element(weld_data)
    assert not toolbar.weld_widget.isHidden()
    assert toolbar.member_widget.isHidden()
    assert toolbar.bolt_widget.isHidden()
    assert toolbar.spin_weld_size.value() == 8.0
    assert toolbar.btn_weld_all_around.isChecked()
    assert not toolbar.btn_weld_shop.isChecked()  # Site weld
