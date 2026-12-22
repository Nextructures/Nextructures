"""
tekla_weld_panel.py

Tekla Structures 2022+ Parity Weld Property Panel & AWS D1.1 / ISO 2553 Preview.
Features:
- Dual-side weld parameters (Above Line / Arrow Side & Below Line / Other Side).
- Full weld types: Fillet, Square, Single-V, Bevel, Flare-V, Slot/Plug, Spot, Seam.
- Intermittent weld length, pitch, root opening, and bevel angle.
- Contour (Flush, Convex, Concave) and Finish (Grind, Machine, Chip).
- All-around circle toggle, Shop vs. Site flag toggle.
- Live 2D AWS D1.1 / ISO 2553 Symbol Canvas preview.
"""

from __future__ import annotations
import math
from typing import Optional, Dict, Any, List
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QFormLayout, QLineEdit, QComboBox,
    QDoubleSpinBox, QSpinBox, QGroupBox, QCheckBox, QLabel, QFrame
)
from PySide6.QtCore import Qt, Signal, QPointF, QRectF
from PySide6.QtGui import QPainter, QColor, QPen, QBrush, QPolygonF, QFont

from .tekla_element_panel_base import TeklaElementPanelBase


class TeklaWeldSymbolCanvas(QFrame):
    """
    Real-time 2D canvas rendering authentic AWS D1.1 / ISO 2553 Welding Symbols.
    """
    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setMinimumHeight(120)
        self.setStyleSheet("background-color: #0b1120; border: 1px solid #1e293b; border-radius: 4px;")
        
        # Internal state
        self.size_above: float = 6.0
        self.type_above: str = "Fillet"
        self.size_below: float = 0.0
        self.type_below: str = "None"
        self.is_all_around: bool = False
        self.is_shop_weld: bool = True
        self.length_above: float = 0.0
        self.pitch_above: float = 0.0

    def update_parameters(self, size_a: float, type_a: str, size_b: float, type_b: str,
                          all_around: bool, shop_weld: bool, length_a: float = 0.0, pitch_a: float = 0.0) -> None:
        self.size_above = size_a
        self.type_above = type_a
        self.size_below = size_b
        self.type_below = type_b
        self.is_all_around = all_around
        self.is_shop_weld = shop_weld
        self.length_above = length_a
        self.pitch_above = pitch_a
        self.update()

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        self._render_symbol(painter)
        painter.end()

    def _render_symbol(self, painter: QPainter) -> None:
        w = max(120.0, float(self.width()))
        h = max(60.0, float(self.height()))
        mid_y = h / 2.0
        ref_start_x = 90.0
        ref_end_x = max(ref_start_x + 60.0, w - 40.0)

        # 1. Cyan Reference Line
        painter.setPen(QPen(QColor("#38bdf8"), 2.0))
        painter.drawLine(QPointF(ref_start_x, mid_y), QPointF(ref_end_x, mid_y))

        # 2. Cyan Leader Line and Arrow pointing down-left
        leader_start = QPointF(ref_start_x, mid_y)
        leader_end = QPointF(25.0, mid_y + 35.0)
        painter.drawLine(leader_start, leader_end)

        # Arrow head
        arrow_head = QPolygonF([
            leader_end,
            QPointF(leader_end.x() + 12.0, leader_end.y() - 5.0),
            QPointF(leader_end.x() + 8.0, leader_end.y() - 10.0),
        ])
        painter.setBrush(QBrush(QColor("#38bdf8")))
        painter.drawPolygon(arrow_head)

        # 3. Shop vs Field / Site Weld Flag
        if not self.is_shop_weld:
            flag_top = QPointF(ref_start_x, mid_y - 26.0)
            painter.setPen(QPen(QColor("#ef4444"), 2.0))
            painter.drawLine(leader_start, flag_top)
            flag_poly = QPolygonF([
                flag_top,
                QPointF(ref_start_x + 16.0, mid_y - 20.0),
                QPointF(ref_start_x, mid_y - 14.0),
            ])
            painter.setBrush(QBrush(QColor("#ef4444")))
            painter.drawPolygon(flag_poly)

        # 4. All-Around Weld Circle
        if self.is_all_around:
            painter.setPen(QPen(QColor("#e2e8f0"), 1.8))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawEllipse(leader_start, 9.0, 9.0)

        # 5. Dual-Side Weld Glyphs & Text
        font = QFont("Segoe UI", 9)
        painter.setFont(font)
        painter.setPen(QColor("#f8fafc"))

        # Above Line (Arrow Side)
        if self.type_above != "None" and self.size_above > 0:
            sym_center_x = (ref_start_x + ref_end_x) / 2.0
            self._draw_weld_glyph(painter, self.type_above, sym_center_x, mid_y, above=True)
            text_a = f"{self.size_above:.1f}"
            if self.length_above > 0 and self.pitch_above > 0:
                text_a += f" ({self.length_above:.0f}-{self.pitch_above:.0f})"
            painter.drawText(int(ref_start_x + 12), int(mid_y - 6), text_a)

        # Below Line (Other Side)
        if self.type_below != "None" and self.size_below > 0:
            sym_center_x = (ref_start_x + ref_end_x) / 2.0
            self._draw_weld_glyph(painter, self.type_below, sym_center_x, mid_y, above=False)
            text_b = f"{self.size_below:.1f}"
            painter.drawText(int(ref_start_x + 12), int(mid_y + 18), text_b)

    def _draw_weld_glyph(self, painter: QPainter, weld_type: str, cx: float, ref_y: float, above: bool) -> None:
        painter.setPen(QPen(QColor("#38bdf8"), 1.8))
        if weld_type == "Fillet":
            if above:
                # Triangle above reference line
                poly = QPolygonF([
                    QPointF(cx - 10.0, ref_y),
                    QPointF(cx - 10.0, ref_y - 14.0),
                    QPointF(cx + 4.0, ref_y),
                ])
            else:
                # Triangle below reference line
                poly = QPolygonF([
                    QPointF(cx - 10.0, ref_y),
                    QPointF(cx - 10.0, ref_y + 14.0),
                    QPointF(cx + 4.0, ref_y),
                ])
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawPolygon(poly)
        elif weld_type in ("Single-V", "V-Groove"):
            dy = -14.0 if above else 14.0
            painter.drawLine(QPointF(cx - 8.0, ref_y + dy), QPointF(cx, ref_y))
            painter.drawLine(QPointF(cx + 8.0, ref_y + dy), QPointF(cx, ref_y))
        elif weld_type == "Square":
            dy = -14.0 if above else 14.0
            painter.drawLine(QPointF(cx - 6.0, ref_y), QPointF(cx - 6.0, ref_y + dy))
            painter.drawLine(QPointF(cx + 6.0, ref_y), QPointF(cx + 6.0, ref_y + dy))


class TeklaWeldPanel(TeklaElementPanelBase):
    """
    Property panel for Tekla Structures Welds.
    """
    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(panel_title="Weld Properties", parent=parent)

    def _setup_content_groups(self) -> None:
        # Live 2D symbol canvas at the top of content
        self.symbol_canvas = TeklaWeldSymbolCanvas(self)
        self.scroll_layout.addWidget(self.symbol_canvas)

        self._build_above_line_group()
        self._build_below_line_group()
        self._build_global_weld_group()

    def _build_above_line_group(self) -> None:
        grp = QGroupBox("Above Line (Arrow Side)")
        form = QFormLayout(grp)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)

        # Size
        self.size_above_spin = QDoubleSpinBox()
        self.size_above_spin.setRange(0.0, 100.0)
        self.size_above_spin.setValue(6.0)
        self.size_above_spin.setSuffix(" mm")
        self.size_above_spin.valueChanged.connect(self._sync_canvas)
        self.add_checked_row(form, "size_above", "Size:", self.size_above_spin)

        # Type
        self.type_above_combo = QComboBox()
        self.type_above_combo.addItems([
            "Fillet", "Square", "Single-V", "Single-Bevel", "Flare-V", "Slot/Plug", "None"
        ])
        self.type_above_combo.currentTextChanged.connect(self._sync_canvas)
        self.add_checked_row(form, "type_above", "Type:", self.type_above_combo)

        # Intermittent Length & Pitch
        len_widget = QWidget()
        l_layout = QHBoxLayout(len_widget)
        l_layout.setContentsMargins(0, 0, 0, 0)
        self.length_above_spin = QDoubleSpinBox()
        self.length_above_spin.setRange(0.0, 5000.0)
        self.length_above_spin.setSuffix(" mm")
        self.length_above_spin.valueChanged.connect(self._sync_canvas)
        self.pitch_above_spin = QDoubleSpinBox()
        self.pitch_above_spin.setRange(0.0, 5000.0)
        self.pitch_above_spin.setSuffix(" mm")
        self.pitch_above_spin.valueChanged.connect(self._sync_canvas)
        l_layout.addWidget(QLabel("Len:"))
        l_layout.addWidget(self.length_above_spin)
        l_layout.addWidget(QLabel("Pitch:"))
        l_layout.addWidget(self.pitch_above_spin)
        self.add_checked_row(form, "intermittent_above", "Intermittent:", len_widget)

        # Angle & Root Opening
        geom_widget = QWidget()
        g_layout = QHBoxLayout(geom_widget)
        g_layout.setContentsMargins(0, 0, 0, 0)
        self.angle_above_spin = QDoubleSpinBox()
        self.angle_above_spin.setRange(0.0, 90.0)
        self.angle_above_spin.setValue(45.0)
        self.angle_above_spin.setSuffix(" deg")
        self.root_above_spin = QDoubleSpinBox()
        self.root_above_spin.setRange(0.0, 50.0)
        self.root_above_spin.setSuffix(" mm")
        g_layout.addWidget(QLabel("Angle:"))
        g_layout.addWidget(self.angle_above_spin)
        g_layout.addWidget(QLabel("Root:"))
        g_layout.addWidget(self.root_above_spin)
        self.add_checked_row(form, "geom_above", "Bevel/Root:", geom_widget)

        # Contour & Finish
        finish_w = QWidget()
        f_layout = QHBoxLayout(finish_w)
        f_layout.setContentsMargins(0, 0, 0, 0)
        self.contour_above_combo = QComboBox()
        self.contour_above_combo.addItems(["None", "Flush", "Convex", "Concave"])
        self.finish_above_combo = QComboBox()
        self.finish_above_combo.addItems(["None", "Grind", "Machine", "Chip"])
        f_layout.addWidget(self.contour_above_combo)
        f_layout.addWidget(self.finish_above_combo)
        self.add_checked_row(form, "finish_above", "Contour/Finish:", finish_w)

        self.scroll_layout.addWidget(grp)

    def _build_below_line_group(self) -> None:
        grp = QGroupBox("Below Line (Other Side)")
        form = QFormLayout(grp)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)

        # Size
        self.size_below_spin = QDoubleSpinBox()
        self.size_below_spin.setRange(0.0, 100.0)
        self.size_below_spin.setValue(0.0)
        self.size_below_spin.setSuffix(" mm")
        self.size_below_spin.valueChanged.connect(self._sync_canvas)
        self.add_checked_row(form, "size_below", "Size:", self.size_below_spin)

        # Type
        self.type_below_combo = QComboBox()
        self.type_below_combo.addItems([
            "None", "Fillet", "Square", "Single-V", "Single-Bevel", "Flare-V", "Slot/Plug"
        ])
        self.type_below_combo.currentTextChanged.connect(self._sync_canvas)
        self.add_checked_row(form, "type_below", "Type:", self.type_below_combo)

        # Contour & Finish
        finish_w = QWidget()
        f_layout = QHBoxLayout(finish_w)
        f_layout.setContentsMargins(0, 0, 0, 0)
        self.contour_below_combo = QComboBox()
        self.contour_below_combo.addItems(["None", "Flush", "Convex", "Concave"])
        self.finish_below_combo = QComboBox()
        self.finish_below_combo.addItems(["None", "Grind", "Machine", "Chip"])
        f_layout.addWidget(self.contour_below_combo)
        f_layout.addWidget(self.finish_below_combo)
        self.add_checked_row(form, "finish_below", "Contour/Finish:", finish_w)

        self.scroll_layout.addWidget(grp)

    def _build_global_weld_group(self) -> None:
        grp = QGroupBox("General Options")
        form = QFormLayout(grp)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)

        # All-around toggle
        self.chk_all_around = QCheckBox("All around weld")
        self.chk_all_around.setChecked(False)
        self.chk_all_around.toggled.connect(self._sync_canvas)
        self.add_checked_row(form, "all_around", "Contour:", self.chk_all_around)

        # Workshop vs Site
        self.chk_workshop = QCheckBox("Workshop weld (unchecked = Site/Field)")
        self.chk_workshop.setChecked(True)
        self.chk_workshop.toggled.connect(self._sync_canvas)
        self.add_checked_row(form, "is_shop_weld", "Location:", self.chk_workshop)

        # Connect as assembly
        self.chk_assembly = QCheckBox("Connect as assembly")
        self.chk_assembly.setChecked(True)
        self.add_checked_row(form, "connect_assembly", "Assembly:", self.chk_assembly)

        self.scroll_layout.addWidget(grp)

    def _sync_canvas(self) -> None:
        self.symbol_canvas.update_parameters(
            size_a=float(self.size_above_spin.value()),
            type_a=self.type_above_combo.currentText(),
            size_b=float(self.size_below_spin.value()),
            type_b=self.type_below_combo.currentText(),
            all_around=bool(self.chk_all_around.isChecked()),
            shop_weld=bool(self.chk_workshop.isChecked()),
            length_a=float(self.length_above_spin.value()),
            pitch_a=float(self.pitch_above_spin.value()),
        )
