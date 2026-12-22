"""
Phase 124 Test Suite: End-to-End Tekla Structures 2022 Fastener UI Parity Certification.
Validates:
1. Full 3-way synchronization between Viewport3D, FloatingMiniToolbar, and PropertyPanel.
2. Selection of real engineer model connection bolt group and shop fillet weld.
3. Direct Modification in-scene editing reflecting simultaneously in Mini-Toolbar and PropertyPanel.
4. Strict zero-emoji compliance across all relevant production modules.
"""

import sys
import pytest
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QPointF, QRectF

_app = QApplication.instance() or QApplication(sys.argv)

from gui.viewport_3d import Viewport3D
from gui.property_panel import PropertyPanel


def test_three_way_bolt_synchronization():
    """Validates live synchronization between Viewport3D, Mini-Toolbar, and PropertyPanel."""
    vp = Viewport3D()
    prop_panel = PropertyPanel()

    # Connect selection signal from viewport to property panel
    vp.object_selected.connect(prop_panel.update_properties)

    bolt_group = {
        "id": 901,
        "name": "BASE PLATE ANCHORS",
        "type": "BOLT_GROUP",
        "bolt_size": "M24",
        "diameter": 24.0,
        "bolt_standard": "F1554-36",
        "origin": (0.0, 0.0, 0.0),
        "direction": (1.0, 0.0, 0.0),
        "dist_x": "80.0 80.0",
        "dist_y": "100.0",
        "tolerance": 2.5,
        "hole_type": "Std Round",
        "relative_positions": [(0.0, 0.0), (80.0, 0.0), (160.0, 0.0), (0.0, 100.0), (80.0, 100.0), (160.0, 100.0)],
        "positions": [(0, 0, 0), (80, 0, 0), (160, 0, 0), (0, 100, 0), (80, 100, 0), (160, 100, 0)],
        "cx": 80.0,
        "cy": 50.0,
        "cz": 0.0,
        "dx": 160.0,
        "dy": 100.0,
    }
    vp.scene_objects = [bolt_group]
    vp.select_object_by_id(901)
    vp._update_mini_toolbar_position()

    # 1. Assert initial state in Viewport Mini-Toolbar and PropertyPanel
    assert not vp.mini_toolbar.bolt_widget.isHidden()
    assert vp.mini_toolbar.cb_bolt_size.currentText() == "M24"
    assert vp.mini_toolbar.edit_dist_x.text() == "80.0 80.0"

    assert not prop_panel.bolt_group.isHidden()
    assert prop_panel.bolt_diam_combo.currentText() == "M24"
    assert prop_panel.bolt_dist_x_edit.text() == "80.0 80.0"

    # 2. Simulate user editing bolt size in Mini-Toolbar
    vp.mini_toolbar.cb_bolt_size.setCurrentText("M30")

    assert bolt_group["bolt_size"] == "M30"
    assert bolt_group["diameter"] == 30.0
    assert prop_panel.bolt_diam_combo.currentText() == "M30"

    # 3. Simulate user editing Pitch Dx via in-scene 3D inline dimension box
    screen_rect = QRectF(100, 100, 60, 20)
    vp._open_inline_dim_editor("bolt_pitch_x", 160.0, screen_rect, bolt_group)
    vp._dim_edit_box.setText("100.0 100.0")
    vp._on_dim_edit_submitted()

    assert bolt_group["dist_x"] == "100.0 100.0"
    assert bolt_group["dx"] == 200.0
    assert vp.mini_toolbar.edit_dist_x.text() == "100.0 100.0"
    assert prop_panel.bolt_dist_x_edit.text() == "100.0 100.0"


def test_three_way_weld_synchronization():
    """Validates live synchronization for shop and site welds."""
    vp = Viewport3D()
    prop_panel = PropertyPanel()
    vp.object_selected.connect(prop_panel.update_properties)

    weld = {
        "id": 902,
        "name": "COLUMN FLANGE WELD",
        "type": "WELD",
        "size": 6.0,
        "weld_type": "FILLET",
        "is_shop_weld": True,
        "is_all_around": False,
        "start_point": (0.0, 0.0, 0.0),
        "end_point": (100.0, 0.0, 0.0),
        "dx": 100.0,
        "length": 100.0,
        "cx": 50.0,
        "cy": 0.0,
        "cz": 0.0
    }
    vp.scene_objects = [weld]
    vp.select_object_by_id(902)
    vp._update_mini_toolbar_position()

    # 1. Assert initial state
    assert not vp.mini_toolbar.weld_widget.isHidden()
    assert vp.mini_toolbar.spin_weld_size.value() == 6.0
    assert not prop_panel.weld_group.isHidden()
    assert prop_panel.weld_size_spin.value() == 6.0

    # 2. Mini-toolbar size change
    vp.mini_toolbar.spin_weld_size.setValue(10.0)
    assert weld["size"] == 10.0
    assert prop_panel.weld_size_spin.value() == 10.0

    # 3. Mini-toolbar toggle shop to site
    vp.mini_toolbar.btn_weld_shop.setChecked(False)
    assert weld["is_shop_weld"] is False
    assert "SITE" in prop_panel.weld_shop_combo.currentText().upper()


def test_zero_emojis_across_all_phase_sources():
    """Strict verification of zero emojis across all newly touched or authored files."""
    files_to_check = [
        "core/fastener_geometry.py",
        "gui/floating_mini_toolbar.py",
        "gui/property_panel.py",
        "tests/test_phase119_mini_toolbar_fasteners.py",
        "tests/test_phase120_bolt_dm_dimensions.py",
        "tests/test_phase121_weld_dm_handles.py",
        "tests/test_phase122_clearance_holes.py",
        "tests/test_phase123_property_panel_fasteners.py",
        "tests/test_phase124_fastener_ui_parity.py",
    ]
    for filepath in files_to_check:
        with open(filepath, "r", encoding="utf-8") as f:
            for line_idx, line in enumerate(f, start=1):
                for ch in line:
                    code = ord(ch)
                    assert not (0x1F300 <= code <= 0x1FAFF or 0x2700 <= code <= 0x27BF), (
                        f"Emoji detected in {filepath} line {line_idx}: char '{ch}' U+{code:04X}"
                    )
