"""
test_phase238_tekla_bitmaps_viewport_fasteners_integration.py

Comprehensive Integration and Certification Suite for:
1. Authentic Tekla Structures 2022 Bitmaps Bridge with multi-DPI QIcon and color-keying.
2. In-Viewport Intermittent Weld & Scallop Bead Rendering (AWS A2.4 / ISO 2553 & NDT Heatmap).
3. In-Viewport 3D Volumetric Bolt Assembly Rendering (ISO 4014 / DIN 931 / ASTM A325).
4. Fastener Mini Toolbar Real-Time Contextual Interaction (Hardware Toggles & NDT Modes).

Zero-Emoji Enforced.
"""

import os
import sys
import pytest

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QIcon, QColor, QPixmap, QPainter
from PySide6.QtCore import Qt, QPointF

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from gui.ribbon_icons import RibbonIconPainter
from gui.floating_mini_toolbar import FloatingMiniToolbar
from gui.viewport_3d import Viewport3D
from core.volumetric_weld_engine import VolumetricWeldEngine, VolumetricWeldConfig, WeldNDTType, WeldNDTStatus
from core.volumetric_bolt_engine import VolumetricBoltEngine, VolumetricBoltConfig


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_authentic_tekla_bitmaps_bridge(qapp):
    """Verifies authentic Tekla bitmap bridge loading, transparency, and fallback."""
    RibbonIconPainter.USE_AUTHENTIC_BITMAPS = True
    RibbonIconPainter._bitmap_cache.clear()

    # Test loading key structural bitmaps
    tools = ["bolt", "weld", "column", "beam", "fitting", "snap_intersection"]
    for tool in tools:
        icon = RibbonIconPainter.get_icon(tool)
        assert isinstance(icon, QIcon), f"Icon for {tool} should be QIcon"
        assert not icon.isNull(), f"Icon for {tool} should not be null"
        sizes = [s.width() for s in icon.availableSizes()]
        assert 32 in sizes or 64 in sizes, f"Icon for {tool} should contain 32 or 64 px"

    # Test vector fallback when authentic bitmaps disabled
    RibbonIconPainter.USE_AUTHENTIC_BITMAPS = False
    RibbonIconPainter._cache.clear()
    for tool in ["bolt", "weld", "column"]:
        v_icon = RibbonIconPainter.get_icon(tool)
        assert isinstance(v_icon, QIcon)
        assert not v_icon.isNull()

    # Re-enable
    RibbonIconPainter.USE_AUTHENTIC_BITMAPS = True
    RibbonIconPainter._cache.clear()


def test_viewport_weld_intermittent_and_scallop_rendering(qapp):
    """Verifies in-viewport rendering of intermittent welds, scallops, and NDT heatmaps."""
    vp = Viewport3D()
    vp.resize(800, 600)

    # Intermittent stitch weld with NDT UT inspection
    weld_obj = {
        "id": 9001,
        "type": "WELD",
        "start_pos": (0.0, 0.0, 0.0),
        "end_pos": (300.0, 0.0, 0.0),
        "size_above": 8.0,
        "is_shop_weld": True,
        "is_intermittent": True,
        "stitch_length_mm": 40.0,
        "stitch_pitch_mm": 100.0,
        "intermittent_type": "CHAIN",
        "contour": "CONVEX",
        "ndt_type": "UT",
        "ndt_status": "PASS"
    }
    vp.scene_objects = [weld_obj]

    # Render offscreen to verify painter execution without exception
    pix = QPixmap(800, 600)
    painter = QPainter(pix)
    vp._draw_weld(painter, weld_obj, is_selected=True)
    painter.end()

    # Test Wireframe mode (Shift+1)
    vp.component_display_mode = "Wireframe"
    painter = QPainter(pix)
    vp._draw_weld(painter, weld_obj, is_selected=False)
    painter.end()

    # Test HiddenLines mode (Shift+3)
    vp.component_display_mode = "HiddenLines"
    painter = QPainter(pix)
    vp._draw_weld(painter, weld_obj, is_selected=False)
    painter.end()


def test_viewport_bolt_volumetric_assembly_rendering(qapp):
    """Verifies in-viewport rendering of 3D volumetric bolt group assembly."""
    vp = Viewport3D()
    vp.resize(800, 600)

    bolt_obj = {
        "id": 9002,
        "type": "BOLT_GROUP",
        "cx": 100.0,
        "cy": 100.0,
        "cz": 50.0,
        "bolt_size": 20.0,
        "bolt_standard": "ISO 4014",
        "grip_length": 45.0,
        "has_washer1": True,
        "has_washer2": True,
        "has_nut1": True,
        "has_nut2": True,
        "positions": [(100.0, 100.0, 50.0), (170.0, 100.0, 50.0)]
    }
    vp.scene_objects = [bolt_obj]

    pix = QPixmap(800, 600)
    painter = QPainter(pix)
    vp._draw_bolt_group(painter, bolt_obj, is_selected=False)
    painter.end()

    # Test Single Bolt
    single_bolt = {
        "id": 9003,
        "type": "BOLT",
        "cx": 0.0,
        "cy": 0.0,
        "cz": 0.0,
        "diameter": 16.0,
        "bolt_standard": "DIN 931",
        "grip_length": 30.0,
        "washer1": True,
        "washer2": True,
        "nut1": True,
        "nut2": False
    }
    painter = QPainter(pix)
    vp._draw_bolt(painter, single_bolt, QColor("#cbd5e1"), QColor("#334155"), is_selected=True)
    painter.end()


def test_floating_mini_toolbar_fastener_enhancements(qapp):
    """Verifies FloatingMiniToolbar hardware toggles and NDT controls."""
    tb = FloatingMiniToolbar()
    tb.show()

    # 1. Test Bolt Mode Configuration
    bolt_data = {
        "type": "BOLT_GROUP",
        "bolt_size": "M24",
        "bolt_standard": "10.9",
        "tolerance": 3.0,
        "hole_type": "Slotted X",
        "dist_x": "80 80",
        "dist_y": "120",
        "has_washer1": True,
        "has_washer2": False,
        "has_nut1": True,
        "has_nut2": True
    }
    tb.set_element(bolt_data)
    assert not tb.bolt_widget.isHidden()
    assert tb.member_widget.isHidden()
    assert tb.weld_widget.isHidden()
    assert tb.cb_bolt_size.currentText() == "M24"
    assert tb.cb_bolt_std.currentText() == "10.9"
    assert tb.btn_washer1.isChecked() is True
    assert tb.btn_washer2.isChecked() is False
    assert tb.btn_nut1.isChecked() is True
    assert tb.btn_nut2.isChecked() is True

    # Test Hardware Signal Emission
    emitted_hw = []
    tb.bolt_hardware_changed.connect(lambda hw: emitted_hw.append(hw))
    tb.btn_washer2.setChecked(True)
    assert len(emitted_hw) == 1
    assert emitted_hw[0]["has_washer2"] is True

    # 2. Test Weld Mode Configuration
    weld_data = {
        "type": "WELD",
        "size": 10.0,
        "weld_type": "FILLET",
        "shop_weld": False,
        "is_all_around": True,
        "is_intermittent": True,
        "ndt_type": "MT",
        "ndt_status": "REPAIR"
    }
    tb.set_element(weld_data)
    assert not tb.weld_widget.isHidden()
    assert tb.bolt_widget.isHidden()
    assert tb.member_widget.isHidden()
    assert tb.spin_weld_size.value() == 10.0
    assert tb.btn_weld_shop.isChecked() is False  # Site
    assert tb.btn_weld_all_around.isChecked() is True
    assert tb.btn_weld_stitch.isChecked() is True
    assert tb.cb_ndt_type.currentText() == "MT"
    assert tb.cb_ndt_status.currentText() == "REPAIR"

    # Test Weld Stitch & NDT Signal Emission
    emitted_stitch = []
    tb.weld_intermittent_toggled.connect(lambda val: emitted_stitch.append(val))
    tb.btn_weld_stitch.setChecked(False)
    assert len(emitted_stitch) == 1
    assert emitted_stitch[0] is False

    emitted_ndt = []
    tb.weld_ndt_changed.connect(lambda t, s: emitted_ndt.append((t, s)))
    tb.cb_ndt_status.setCurrentText("PASS")
    assert len(emitted_ndt) == 1
    assert emitted_ndt[0] == ("MT", "PASS")


def test_viewport_mini_toolbar_signal_wiring(qapp):
    """Verifies Viewport3D signal handlers update selected object state."""
    vp = Viewport3D()
    weld_obj = {
        "id": 9010,
        "type": "WELD",
        "size": 6.0,
        "is_intermittent": False,
        "ndt_type": "NONE",
        "ndt_status": "NOT_INSPECTED"
    }
    vp.scene_objects = [weld_obj]
    vp.selected_object_id = 9010

    # Test intermittent stitch handler
    vp._on_mini_weld_intermittent_toggled(True)
    assert weld_obj["is_intermittent"] is True
    assert weld_obj["stitch_weld"] is True

    # Test NDT handler
    vp._on_mini_weld_ndt_changed("RT", "PASS")
    assert weld_obj["ndt_type"] == "RT"
    assert weld_obj["ndt_status"] == "PASS"

    # Test Bolt hardware handler
    bolt_obj = {
        "id": 9011,
        "type": "BOLT_GROUP",
        "has_washer1": False,
        "has_washer2": False,
        "has_nut1": False,
        "has_nut2": False
    }
    vp.scene_objects.append(bolt_obj)
    vp.selected_object_id = 9011
    vp._on_mini_bolt_hardware_changed({"has_washer1": True, "has_washer2": True, "has_nut1": True, "has_nut2": True})
    assert bolt_obj["has_washer1"] is True
    assert bolt_obj["has_washer2"] is True
    assert bolt_obj["has_nut1"] is True
    assert bolt_obj["has_nut2"] is True
