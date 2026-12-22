"""
gui/dialogs/weld_properties_dialog.py

Tekla Structures Weld Properties Dialog & Interactive AWS D1.1 / ISO 2553 Symbol Preview.
Allows structural detailers to specify dual-side weld specifications (Arrow Side & Other Side),
intermittent spacing, penetration groove angles, shop/site flags, all-around circles,
and NDT quality requirements.
"""

from __future__ import annotations
import os
from typing import Optional, Dict, Any
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QComboBox, QDoubleSpinBox, QCheckBox, QLineEdit, QPushButton,
    QFrame, QTabWidget, QWidget, QGroupBox
)
from PySide6.QtCore import Qt, Signal, QRectF, QPointF
from PySide6.QtGui import QPainter, QColor, QPen, QBrush, QFont, QPolygonF, QPainterPath

from core.weld_symbol_engine import (
    WeldDefinition, WeldSideSpec, WeldType, WeldContour, WeldFinish,
    NDTLevel, STANDARD_WELD_PRESETS
)


class WeldSymbolPreviewWidget(QFrame):
    """Interactive 2D Canvas rendering authentic AWS D1.1 / ISO 2553 Welding Symbols."""

    def __init__(self, weld_def: WeldDefinition, parent=None):
        super().__init__(parent)
        self.weld_def = weld_def
        self.setMinimumHeight(130)
        self.setStyleSheet("background-color: #0b1120; border: 1px solid #1e293b; border-radius: 4px;")

    def update_weld(self, weld_def: WeldDefinition):
        self.weld_def = weld_def
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        self._draw_symbol(painter)
        painter.end()

    def _draw_symbol(self, painter: QPainter):
        w = max(100.0, float(self.width()))
        h = max(60.0, float(self.height()))
        mid_y = h / 2.0
        ref_start_x = 110.0
        ref_end_x = max(ref_start_x + 50.0, w - 90.0)

        # 1. Reference Line (Cyan)
        pen_ref = QPen(QColor("#38bdf8"), 2.0)
        painter.setPen(pen_ref)
        painter.drawLine(QPointF(ref_start_x, mid_y), QPointF(ref_end_x, mid_y))

        # 2. Leader Line and Arrow (pointing down-left to imaginary joint)
        leader_start = QPointF(ref_start_x, mid_y)
        leader_end = QPointF(35.0, mid_y + 35.0)
        painter.drawLine(leader_start, leader_end)

        # Arrow head
        arrow_head = QPolygonF([
            leader_end,
            QPointF(leader_end.x() + 12.0, leader_end.y() - 5.0),
            QPointF(leader_end.x() + 8.0, leader_end.y() - 10.0),
        ])
        painter.setBrush(QBrush(QColor("#38bdf8")))
        painter.drawPolygon(arrow_head)

        # 3. Shop vs. Site / Field Flag (at leader junction)
        if not self.weld_def.is_shop_weld:
            flag_pole_top = QPointF(ref_start_x, mid_y - 28.0)
            painter.setPen(QPen(QColor("#ef4444"), 2.0))
            painter.drawLine(leader_start, flag_pole_top)
            # Flag banner pointing right
            flag_poly = QPolygonF([
                flag_pole_top,
                QPointF(ref_start_x + 18.0, mid_y - 20.0),
                QPointF(ref_start_x, mid_y - 12.0),
            ])
            painter.setBrush(QBrush(QColor("#ef4444")))
            painter.drawPolygon(flag_poly)

        # 4. All-Around Symbol (Circle at leader junction)
        if self.weld_def.is_all_around:
            painter.setPen(QPen(QColor("#f59e0b"), 2.0))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawEllipse(leader_start, 9.0, 9.0)

        # 5. Tail Fork & NDT/Electrode Note (at right end of reference line)
        tail_start = QPointF(ref_end_x, mid_y)
        tail_top = QPointF(ref_end_x + 20.0, mid_y - 15.0)
        tail_bot = QPointF(ref_end_x + 20.0, mid_y + 15.0)
        painter.setPen(pen_ref)
        painter.drawLine(tail_start, tail_top)
        painter.drawLine(tail_start, tail_bot)

        # Tail note text
        tail_str = self.weld_def.tail_text
        if not tail_str and self.weld_def.electrode:
            tail_str = self.weld_def.electrode
        if self.weld_def.ndt_level != NDTLevel.NONE.value:
            tail_str += f" / NDT-{self.weld_def.ndt_level}"

        if tail_str:
            painter.setFont(QFont("Consolas", 9, QFont.Weight.Bold))
            painter.setPen(QPen(QColor("#cbd5e1")))
            painter.drawText(QRectF(ref_end_x + 25.0, mid_y - 12.0, 150.0, 24.0),
                             Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, tail_str)

        # 6. Weld Type Symbols & Dimensions (Arrow Side = BELOW line, Other Side = ABOVE line)
        center_x = (ref_start_x + ref_end_x) / 2.0

        # Helper to draw symbol glyph
        def draw_glyph(w_type: str, is_arrow_side: bool):
            base_y = mid_y
            direction = 1.0 if is_arrow_side else -1.0
            gh = 16.0 * direction
            gw = 14.0

            painter.setPen(QPen(QColor("#facc15"), 2.0))
            painter.setBrush(Qt.BrushStyle.NoBrush)

            if w_type == WeldType.FILLET.value:
                # Right-angled triangle: vertical leg on left, hypotenuse to right
                tri = QPolygonF([
                    QPointF(center_x - gw / 2.0, base_y),
                    QPointF(center_x - gw / 2.0, base_y + gh),
                    QPointF(center_x + gw / 2.0, base_y),
                ])
                painter.drawPolygon(tri)
            elif w_type == WeldType.V_GROOVE.value:
                # V shape
                v_path = QPainterPath()
                v_path.moveTo(center_x - gw / 2.0, base_y + gh)
                v_path.lineTo(center_x, base_y)
                v_path.lineTo(center_x + gw / 2.0, base_y + gh)
                painter.drawPath(v_path)
            elif w_type == WeldType.BEVEL.value:
                # Bevel: vertical on left, angle on right
                b_path = QPainterPath()
                b_path.moveTo(center_x - gw / 2.0, base_y + gh)
                b_path.lineTo(center_x - gw / 2.0, base_y)
                b_path.lineTo(center_x + gw / 2.0, base_y + gh)
                painter.drawPath(b_path)
            elif w_type == WeldType.SQUARE.value:
                # Square groove: two vertical lines
                painter.drawLine(QPointF(center_x - 4.0, base_y), QPointF(center_x - 4.0, base_y + gh))
                painter.drawLine(QPointF(center_x + 4.0, base_y), QPointF(center_x + 4.0, base_y + gh))
            elif w_type == WeldType.PLUG.value:
                # Plug/Slot rectangle
                painter.drawRect(QRectF(center_x - gw / 2.0, base_y + (gh if not is_arrow_side else 0), gw, abs(gh)))

        # Draw Arrow Side (Below line)
        if self.weld_def.arrow_side:
            draw_glyph(self.weld_def.arrow_side.weld_type, is_arrow_side=True)
            # Size text to the left of glyph
            painter.setFont(QFont("Consolas", 10, QFont.Weight.Bold))
            painter.setPen(QPen(QColor("#facc15")))
            dim_text = self.weld_def.arrow_side.get_dimension_string()
            painter.drawText(QRectF(center_x - 80.0, mid_y + 3.0, 60.0, 20.0),
                             Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, dim_text)

        # Draw Other Side (Above line)
        if self.weld_def.other_side:
            draw_glyph(self.weld_def.other_side.weld_type, is_arrow_side=False)
            painter.setFont(QFont("Consolas", 10, QFont.Weight.Bold))
            painter.setPen(QPen(QColor("#facc15")))
            dim_text = self.weld_def.other_side.get_dimension_string()
            painter.drawText(QRectF(center_x - 80.0, mid_y - 23.0, 60.0, 20.0),
                             Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, dim_text)


class WeldPropertiesDialog(QDialog):
    """Tekla Structures Complete Weld Properties Dialog."""

    weld_applied = Signal(dict)

    def __init__(self, weld_data: Optional[Dict[str, Any]] = None, parent=None, **kwargs):
        super().__init__(parent)
        self.weld_data = weld_data or kwargs.get("target_weld") or kwargs.get("weld_obj") or {}
        self.setWindowTitle("Weld Properties -- Tekla Structures 2022 Parity")
        self.resize(560, 580)

        # Parse or create WeldDefinition
        if "arrow_side" in self.weld_data:
            self.weld_def = WeldDefinition.from_dict(self.weld_data)
        else:
            size_val = float(self.weld_data.get("size", 6.0))
            is_shop = bool(self.weld_data.get("is_shop_weld", True))
            w_type = str(self.weld_data.get("weld_type", "FILLET")).upper()
            self.weld_def = WeldDefinition(
                name=self.weld_data.get("name", "WELD"),
                arrow_side=WeldSideSpec(weld_type=w_type, size_mm=size_val),
                is_shop_weld=is_shop,
                electrode="E70XX",
                joint_length_mm=float(self.weld_data.get("length", 300.0)),
            )

        self._setup_dark_theme()
        self._init_ui()
        self._sync_definition_to_ui()

    def _setup_dark_theme(self):
        self.setStyleSheet("""
            QDialog {
                background-color: #0f172a;
                color: #f1f5f9;
                font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            }
            QLabel {
                color: #cbd5e1;
                font-size: 12px;
            }
            QGroupBox {
                border: 1px solid #334155;
                border-radius: 4px;
                margin-top: 10px;
                font-weight: 600;
                color: #38bdf8;
                padding-top: 12px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 4px;
            }
            QLineEdit, QComboBox, QDoubleSpinBox {
                background-color: #1e293b;
                border: 1px solid #475569;
                border-radius: 4px;
                color: #f8fafc;
                padding: 4px 8px;
                font-size: 12px;
            }
            QCheckBox {
                color: #e2e8f0;
                font-size: 12px;
            }
            QPushButton {
                background-color: #1e293b;
                border: 1px solid #475569;
                border-radius: 4px;
                color: #f8fafc;
                padding: 6px 16px;
                font-size: 12px;
                font-weight: 500;
            }
            QPushButton:hover {
                background-color: #334155;
                border-color: #0284c7;
            }
            QPushButton#btnPrimary {
                background-color: #0284c7;
                border-color: #0369a1;
                font-weight: 600;
            }
            QPushButton#btnPrimary:hover {
                background-color: #0369a1;
            }
        """)

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(10)

        # 1. Preset Selector Bar
        top_bar = QHBoxLayout()
        top_bar.addWidget(QLabel("Weld Preset:"))
        self.cmb_presets = QComboBox()
        self.cmb_presets.addItem("Custom / Current", "CUSTOM")
        for k, p in STANDARD_WELD_PRESETS.items():
            self.cmb_presets.addItem(p.name, k)
        self.cmb_presets.currentIndexChanged.connect(self._on_preset_changed)
        top_bar.addWidget(self.cmb_presets, 1)
        layout.addLayout(top_bar)

        # 2. Interactive AWS / ISO 2D Symbol Preview
        self.preview = WeldSymbolPreviewWidget(self.weld_def)
        layout.addWidget(self.preview)

        # 3. Arrow Side Group (Below Line)
        grp_arrow = QGroupBox("\u25bc Arrow Side (Below Reference Line)")
        l_arr = QGridLayout(grp_arrow)
        l_arr.setSpacing(8)

        l_arr.addWidget(QLabel("Weld Type:"), 0, 0)
        self.cmb_arr_type = QComboBox()
        for wt in WeldType:
            self.cmb_arr_type.addItem(wt.name.replace("_", " ").title(), wt.value)
        self.cmb_arr_type.currentIndexChanged.connect(self._on_ui_changed)
        l_arr.addWidget(self.cmb_arr_type, 0, 1)

        l_arr.addWidget(QLabel("Size (s / a) mm:"), 0, 2)
        self.spn_arr_size = QDoubleSpinBox()
        self.spn_arr_size.setRange(1.0, 50.0)
        self.spn_arr_size.setValue(6.0)
        self.spn_arr_size.valueChanged.connect(self._on_ui_changed)
        l_arr.addWidget(self.spn_arr_size, 0, 3)

        l_arr.addWidget(QLabel("Length mm (0=cont):"), 1, 0)
        self.spn_arr_len = QDoubleSpinBox()
        self.spn_arr_len.setRange(0.0, 50000.0)
        self.spn_arr_len.valueChanged.connect(self._on_ui_changed)
        l_arr.addWidget(self.spn_arr_len, 1, 1)

        l_arr.addWidget(QLabel("Pitch mm (Intermit):"), 1, 2)
        self.spn_arr_pitch = QDoubleSpinBox()
        self.spn_arr_pitch.setRange(0.0, 5000.0)
        self.spn_arr_pitch.valueChanged.connect(self._on_ui_changed)
        l_arr.addWidget(self.spn_arr_pitch, 1, 3)

        layout.addWidget(grp_arrow)

        # 4. Other Side Group (Above Line)
        grp_other = QGroupBox("\u25b2 Other Side (Above Reference Line)")
        l_oth = QGridLayout(grp_other)
        l_oth.setSpacing(8)

        self.chk_other_side = QCheckBox("Enable Other Side Weld Specification")
        self.chk_other_side.toggled.connect(self._on_other_toggled)
        l_oth.addWidget(self.chk_other_side, 0, 0, 1, 4)

        l_oth.addWidget(QLabel("Weld Type:"), 1, 0)
        self.cmb_oth_type = QComboBox()
        for wt in WeldType:
            self.cmb_oth_type.addItem(wt.name.replace("_", " ").title(), wt.value)
        self.cmb_oth_type.currentIndexChanged.connect(self._on_ui_changed)
        l_oth.addWidget(self.cmb_oth_type, 1, 1)

        l_oth.addWidget(QLabel("Size mm:"), 1, 2)
        self.spn_oth_size = QDoubleSpinBox()
        self.spn_oth_size.setRange(1.0, 50.0)
        self.spn_oth_size.setValue(6.0)
        self.spn_oth_size.valueChanged.connect(self._on_ui_changed)
        l_oth.addWidget(self.spn_oth_size, 1, 3)

        layout.addWidget(grp_other)

        # 5. Process & Fabrication Requirements
        grp_proc = QGroupBox("[CONFIG] Fabrication & Quality Requirements")
        l_proc = QGridLayout(grp_proc)
        l_proc.setSpacing(8)

        self.chk_shop_weld = QCheckBox("Shop Weld (Uncheck for Site [FLAG])")
        self.chk_shop_weld.setChecked(True)
        self.chk_shop_weld.toggled.connect(self._on_ui_changed)
        l_proc.addWidget(self.chk_shop_weld, 0, 0)

        self.chk_all_around = QCheckBox("All-Around Perimeter \u27d0")
        self.chk_all_around.toggled.connect(self._on_ui_changed)
        l_proc.addWidget(self.chk_all_around, 0, 1)

        l_proc.addWidget(QLabel("Electrode:"), 1, 0)
        self.cmb_electrode = QComboBox()
        self.cmb_electrode.addItems(["E70XX", "E7018", "E60XX", "E80XX", "E90XX"])
        self.cmb_electrode.currentIndexChanged.connect(self._on_ui_changed)
        l_proc.addWidget(self.cmb_electrode, 1, 1)

        l_proc.addWidget(QLabel("NDT Level:"), 2, 0)
        self.cmb_ndt = QComboBox()
        for ndt in NDTLevel:
            self.cmb_ndt.addItem(f"{ndt.name} ({ndt.value})", ndt.value)
        self.cmb_ndt.currentIndexChanged.connect(self._on_ui_changed)
        l_proc.addWidget(self.cmb_ndt, 2, 1)

        l_proc.addWidget(QLabel("Tail Note:"), 3, 0)
        self.txt_tail = QLineEdit()
        self.txt_tail.setPlaceholderText("e.g. CJP / UT 100% / WPS-04")
        self.txt_tail.textChanged.connect(self._on_ui_changed)
        l_proc.addWidget(self.txt_tail, 3, 1)

        layout.addWidget(grp_proc)

        # Capacity summary label
        self.lbl_capacity = QLabel("Design Capacity: - kN")
        self.lbl_capacity.setStyleSheet("color: #4ade80; font-weight: bold; font-family: Consolas; font-size: 11px;")
        layout.addWidget(self.lbl_capacity)

        # Buttons
        btn_bar = QHBoxLayout()
        self.btn_modify = QPushButton("Modify")
        self.btn_modify.setObjectName("btnPrimary")
        self.btn_modify.clicked.connect(self._on_apply)
        btn_bar.addWidget(self.btn_modify)

        self.btn_apply = QPushButton("Apply")
        self.btn_apply.clicked.connect(self._on_apply)
        btn_bar.addWidget(self.btn_apply)

        btn_bar.addStretch()

        self.btn_close = QPushButton("Cancel")
        self.btn_close.clicked.connect(self.reject)
        btn_bar.addWidget(self.btn_close)
        layout.addLayout(btn_bar)

    def _sync_definition_to_ui(self):
        # Arrow Side
        arr = self.weld_def.arrow_side
        idx = self.cmb_arr_type.findData(arr.weld_type)
        if idx >= 0: self.cmb_arr_type.setCurrentIndex(idx)
        self.spn_arr_size.setValue(arr.size_mm)
        self.spn_arr_len.setValue(arr.length_mm)
        self.spn_arr_pitch.setValue(arr.pitch_mm)

        # Other Side
        if self.weld_def.other_side:
            self.chk_other_side.setChecked(True)
            oth = self.weld_def.other_side
            idx_o = self.cmb_oth_type.findData(oth.weld_type)
            if idx_o >= 0: self.cmb_oth_type.setCurrentIndex(idx_o)
            self.spn_oth_size.setValue(oth.size_mm)
        else:
            self.chk_other_side.setChecked(False)

        self.chk_shop_weld.setChecked(self.weld_def.is_shop_weld)
        self.chk_all_around.setChecked(self.weld_def.is_all_around)
        self.txt_tail.setText(self.weld_def.tail_text)

        idx_el = self.cmb_electrode.findText(self.weld_def.electrode)
        if idx_el >= 0: self.cmb_electrode.setCurrentIndex(idx_el)

        idx_ndt = self.cmb_ndt.findData(self.weld_def.ndt_level)
        if idx_ndt >= 0: self.cmb_ndt.setCurrentIndex(idx_ndt)

        self._on_other_toggled(self.chk_other_side.isChecked())
        self._update_capacity()
        self.preview.update_weld(self.weld_def)

    def _on_other_toggled(self, checked: bool):
        self.cmb_oth_type.setEnabled(checked)
        self.spn_oth_size.setEnabled(checked)
        self._on_ui_changed()

    def _on_preset_changed(self, idx: int):
        pkey = self.cmb_presets.itemData(idx)
        if pkey in STANDARD_WELD_PRESETS:
            self.weld_def = STANDARD_WELD_PRESETS[pkey]
            self._sync_definition_to_ui()

    def _on_ui_changed(self):
        # Update current WeldDefinition from UI inputs
        self.weld_def.arrow_side.weld_type = self.cmb_arr_type.currentData()
        self.weld_def.arrow_side.size_mm = self.spn_arr_size.value()
        self.weld_def.arrow_side.length_mm = self.spn_arr_len.value()
        self.weld_def.arrow_side.pitch_mm = self.spn_arr_pitch.value()

        if self.chk_other_side.isChecked():
            if not self.weld_def.other_side:
                self.weld_def.other_side = WeldSideSpec()
            self.weld_def.other_side.weld_type = self.cmb_oth_type.currentData()
            self.weld_def.other_side.size_mm = self.spn_oth_size.value()
        else:
            self.weld_def.other_side = None

        self.weld_def.is_shop_weld = self.chk_shop_weld.isChecked()
        self.weld_def.is_all_around = self.chk_all_around.isChecked()
        self.weld_def.electrode = self.cmb_electrode.currentText()
        self.weld_def.ndt_level = self.cmb_ndt.currentData()
        self.weld_def.tail_text = self.txt_tail.text().strip()

        self._update_capacity()
        self.preview.update_weld(self.weld_def)

    def _update_capacity(self):
        cap = self.weld_def.calculate_nominal_shear_capacity_kn("arrow")
        if self.weld_def.other_side:
            cap += self.weld_def.calculate_nominal_shear_capacity_kn("other")
        throat = self.weld_def.get_effective_throat("arrow")
        self.lbl_capacity.setText(f"Effective Throat (a): {throat}mm  |  Design Capacity (\u03d5Rn): {cap:.1f} kN  ({self.weld_def.electrode})")

    def get_data(self) -> Dict[str, Any]:
        return self.weld_def.to_dict()

    def _on_apply(self):
        data = self.get_data()
        self.weld_data.update(data)
        self.weld_data["size"] = self.weld_def.arrow_side.size_mm
        self.weld_data["is_shop_weld"] = self.weld_def.is_shop_weld
        self.weld_data["weld_type"] = self.weld_def.arrow_side.weld_type
        self.weld_data["weld_definition"] = self.weld_def
        self.weld_applied.emit(self.weld_data)
        self.accept()
