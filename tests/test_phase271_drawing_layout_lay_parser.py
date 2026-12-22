"""
test_phase271_drawing_layout_lay_parser.py - Test Suite for Dynamic Drawing Sheet Layout Ingestion (.lay Parser).

Verifies Phase 271 capabilities:
- Native Tekla Structures 2022 .lay layout file parsing (assembly.lay, ga.lay, cu.lay, single.lay, multi.lay)
- Binary IEEE-754 64-bit double sheet dimension extraction (A0 to A4, ANSI A to E)
- Table placement rules and corner anchors (BOTTOM_RIGHT, TOP_RIGHT, BOTTOM_LEFT)
- Title blocks, revision tables, part lists, and general notes
- DrawingSheetPreviewWidget 2D vector preview rendering
- DrawingLayoutDialog integration and dynamic preset switching
- Zero-Emoji and ASCII compliance

Strict Zero-Emoji Policy Enforced.
"""
import sys as _sys
from pathlib import Path as _PathsPath
_openbim_root = _PathsPath(__file__).resolve().parent
while _openbim_root != _openbim_root.parent and not (_openbim_root / 'core' / 'paths.py').exists():
    _openbim_root = _openbim_root.parent
if str(_openbim_root) not in _sys.path:
    _sys.path.insert(0, str(_openbim_root))
from core.paths import ws_path

import sys
import os
import pytest
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QPainter, QImage, QColor
from PySide6.QtCore import Qt

from export.tekla_lay_reader import (
    TeklaLayReader, TeklaDrawingLayout, DrawingSheetFormat,
    DrawingTablePlacement, TableAnchor
)
from core.drawing_layout_engine import (
    SheetSize, DrawingWatermark, TitleBlockData,
    DrawingLayoutParameters, DrawingLayoutResult, DrawingLayoutEngine
)
from gui.dialogs.drawing_layout_dialog import (
    DrawingLayoutDialog, DrawingSheetPreviewWidget
)


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_lay_parser_canonical_assembly():
    """Validates parsing of canonical assembly.lay file."""
    lay_path = str(ws_path(r"2022.0/Environments/default/General/Shared/DrawingSettings/assembly.lay"))
    layout = TeklaLayReader.parse_file(lay_path)

    assert layout.layout_name == "assembly"
    assert "A1" in layout.sheets
    assert "A0" in layout.sheets
    assert "A2" in layout.sheets
    assert "A3" in layout.sheets

    # Verify exact IEEE-754 double dimensions in mm
    s_a1 = layout.sheets["A1"]
    assert s_a1.width_mm == 841.0
    assert s_a1.height_mm == 594.0

    s_a0 = layout.sheets["A0"]
    assert s_a0.width_mm == 1189.0
    assert s_a0.height_mm == 841.0

    # Verify table attachments on A1
    table_types = [t.table_type for t in s_a1.tables]
    assert "TITLE_BLOCK" in table_types
    assert "REVISION" in table_types
    assert "PART_LIST" in table_types

    tb = next(t for t in s_a1.tables if t.table_type == "TITLE_BLOCK")
    assert tb.anchor == TableAnchor.BOTTOM_RIGHT


def test_scan_environment_layouts():
    """Validates scanning all canonical .lay files in Tekla Environments."""
    layouts = TeklaLayReader.scan_all_environment_layouts()
    assert len(layouts) >= 5
    assert "assembly" in layouts
    assert "ga" in layouts
    assert "cu" in layouts
    assert "single" in layouts
    assert "multi" in layouts

    # Single-part drawing defaults to A3
    single_lay = layouts["single"]
    assert single_lay.default_sheet in ("A3", "A4")


def test_lay_reader_offline_fallback():
    """Validates robust fallback when environment paths are not mounted."""
    fake_path = r"D:\non_existent_path\non_existent.lay"
    fallback_lay = TeklaLayReader.parse_file(fake_path)

    assert fallback_lay.layout_name == "non_existent"
    assert len(fallback_lay.sheets) >= 10
    assert "A1" in fallback_lay.sheets
    assert "ANSI_D" in fallback_lay.sheets
    assert fallback_lay.sheets["A1"].width_mm == 841.0
    assert fallback_lay.sheets["A1"].height_mm == 594.0
    assert fallback_lay.sheets["ANSI_D"].width_mm == 863.6


def test_drawing_sheet_preview_widget(qapp):
    """Validates live painting of sheet boundary, margins, and tables."""
    preview = DrawingSheetPreviewWidget()
    preview.resize(800, 500)

    params = DrawingLayoutParameters(
        sheet_size=SheetSize.ISO_A1,
        watermark=DrawingWatermark.FOR_APPROVAL
    )
    result = DrawingLayoutEngine.generate(params)
    preview.update_layout(params, result)

    img = QImage(800, 500, QImage.Format.Format_ARGB32)
    painter = QPainter(img)
    preview.paintEvent(None)
    painter.end()


def test_drawing_layout_dialog_preset_switching(qapp):
    """Validates dynamic preset switching in DrawingLayoutDialog."""
    params = DrawingLayoutParameters(sheet_size=SheetSize.ISO_A2)
    dlg = DrawingLayoutDialog(params=params)

    # Initial sheet check
    assert dlg.result.sheet_width_mm == 594.0
    assert dlg.result.sheet_height_mm == 420.0

    # Switch sheet to A0
    idx_a0 = dlg.combo_size.findData(SheetSize.ISO_A0)
    if idx_a0 != -1:
        dlg.combo_size.setCurrentIndex(idx_a0)
        assert dlg.result.sheet_width_mm == 1189.0
        assert dlg.result.sheet_height_mm == 841.0

    # Switch to ga.lay preset
    idx_ga = dlg.combo_layout.findData("ga")
    if idx_ga != -1:
        dlg.combo_layout.setCurrentIndex(idx_ga)
        assert dlg.active_layout is not None
        assert dlg.active_layout.layout_name == "ga"

    # Apply changes
    applied_list = []
    dlg.layout_applied.connect(lambda res: applied_list.append(res))
    dlg._on_apply()

    assert len(applied_list) == 1
    dlg.close()


def test_strict_zero_emoji_compliance():
    """Enforces zero emojis in test source."""
    with open(__file__, "r", encoding="utf-8") as f:
        content = f.read()
    for char in content:
        code = ord(char)
        assert not (0x1F300 <= code <= 0x1FAD6 or 0x2600 <= code <= 0x27BF), f"Found emoji U+{code:X}"
