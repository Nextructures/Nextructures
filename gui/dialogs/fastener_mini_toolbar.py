"""
gui/dialogs/fastener_mini_toolbar.py

In-Situ Floating Contextual Mini-Toolbar for Fasteners (Bolts & Welds).
Authentic Tekla Structures 2022 Contextual Toolbar (Ctrl+K Parity).

Provides instantaneous in-viewport parameter modification for:
- 3D Bolt Groups: Size, Standard, Hole Type, Hardware Toggles (W1, W2, N1, N2).
- 3D Welds: Size, Weld Type, Shop/Site, All-Around, Intermittent Spacing, NDT Level.
"""

from __future__ import annotations
from typing import Optional, Dict, Any
from PySide6.QtWidgets import (
    QWidget, QHBoxLayout, QLabel, QComboBox, QDoubleSpinBox,
    QToolButton, QFrame, QSizePolicy
)
from PySide6.QtCore import Qt, Signal, QPoint
from PySide6.QtGui import QFont, QColor

from core.volumetric_bolt_engine import VolumetricBoltEngine, VolumetricBoltConfig, BoltHoleType
from core.volumetric_weld_engine import VolumetricWeldEngine, VolumetricWeldConfig, VolumetricWeldType, WeldNDTType


class FastenerMiniToolbar(QWidget):
    """
    Floating contextual mini-toolbar anchored to active fasteners in 3D Viewport.
    Emits parameter updates immediately upon UI interaction.
    """
    bolt_parameters_changed = Signal(dict)
    weld_parameters_changed = Signal(dict)

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setWindowFlags(Qt.WindowType.SubWindow | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)

        self._active_target_type: str = "BOLT"
        self._target_id: Optional[str] = None

        self._init_ui()
        self.apply_theme("dark")

    def _init_ui(self) -> None:
        self.root_frame = QFrame(self)
        self.root_frame.setObjectName("MiniToolbarFrame")

        self.layout_frame = QHBoxLayout(self.root_frame)
        self.layout_frame.setContentsMargins(8, 4, 8, 4)
        self.layout_frame.setSpacing(6)

        # Drag grip handle
        self.lbl_grip = QLabel("::", self.root_frame)
        self.lbl_grip.setStyleSheet("color: #64748b; font-weight: bold; font-family: monospace;")
        self.layout_frame.addWidget(self.lbl_grip)

        # Type Indicator
        self.lbl_type = QLabel("BOLT", self.root_frame)
        self.lbl_type.setStyleSheet("color: #38bdf8; font-weight: bold; font-size: 11px;")
        self.layout_frame.addWidget(self.lbl_type)

        self.sep1 = self._create_separator()
        self.layout_frame.addWidget(self.sep1)

        # --- Bolt Controls ---
        self.cb_bolt_size = QComboBox(self.root_frame)
        self.cb_bolt_size.addItems(["M12", "M16", "M20", "M22", "M24", "M27", "M30", "M36"])
        self.cb_bolt_size.setCurrentText("M20")
        self.cb_bolt_size.currentTextChanged.connect(self._on_bolt_ui_changed)
        self.layout_frame.addWidget(self.cb_bolt_size)

        self.cb_bolt_std = QComboBox(self.root_frame)
        self.cb_bolt_std.addItems(["ISO 4014", "DIN 931", "ASTM A325", "ASTM A490", "EN 14399-4"])
        self.cb_bolt_std.setCurrentText("ISO 4014")
        self.cb_bolt_std.currentTextChanged.connect(self._on_bolt_ui_changed)
        self.layout_frame.addWidget(self.cb_bolt_std)

        self.cb_hole_type = QComboBox(self.root_frame)
        self.cb_hole_type.addItems(["Standard Hole", "Oversize (+4mm)", "Slotted X", "Slotted Y"])
        self.cb_hole_type.setCurrentIndex(0)
        self.cb_hole_type.currentIndexChanged.connect(self._on_bolt_ui_changed)
        self.layout_frame.addWidget(self.cb_hole_type)

        # Hardware toggles: W1, W2, Nut
        self.btn_w1 = self._create_toggle_btn("W1", "Washer under bolt head", True, self._on_bolt_ui_changed)
        self.btn_w2 = self._create_toggle_btn("W2", "Washer under nut", True, self._on_bolt_ui_changed)
        self.btn_nut = self._create_toggle_btn("Nut", "Hexagon nut", True, self._on_bolt_ui_changed)
        self.layout_frame.addWidget(self.btn_w1)
        self.layout_frame.addWidget(self.btn_w2)
        self.layout_frame.addWidget(self.btn_nut)

        # --- Weld Controls ---
        self.spin_weld_size = QDoubleSpinBox(self.root_frame)
        self.spin_weld_size.setRange(2.0, 30.0)
        self.spin_weld_size.setSingleStep(1.0)
        self.spin_weld_size.setValue(6.0)
        self.spin_weld_size.setSuffix(" mm")
        self.spin_weld_size.valueChanged.connect(self._on_weld_ui_changed)
        self.layout_frame.addWidget(self.spin_weld_size)

        self.cb_weld_type = QComboBox(self.root_frame)
        self.cb_weld_type.addItems(["Fillet", "Bevel", "V-Groove", "Square"])
        self.cb_weld_type.currentTextChanged.connect(self._on_weld_ui_changed)
        self.layout_frame.addWidget(self.cb_weld_type)

        self.btn_weld_site = self._create_toggle_btn("Site", "Toggle Field/Site Weld", False, self._on_weld_ui_changed)
        self.btn_weld_around = self._create_toggle_btn("All-Around", "All-around joint weld", False, self._on_weld_ui_changed)
        self.btn_weld_inter = self._create_toggle_btn("Stitch", "Intermittent stitch weld", False, self._on_weld_ui_changed)
        self.layout_frame.addWidget(self.btn_weld_site)
        self.layout_frame.addWidget(self.btn_weld_around)
        self.layout_frame.addWidget(self.btn_weld_inter)

        self.cb_weld_ndt = QComboBox(self.root_frame)
        self.cb_weld_ndt.addItems(["NDT: None", "NDT: VT", "NDT: MT", "NDT: UT", "NDT: RT"])
        self.cb_weld_ndt.currentIndexChanged.connect(self._on_weld_ui_changed)
        self.layout_frame.addWidget(self.cb_weld_ndt)

        # Close button
        self.btn_close = QToolButton(self.root_frame)
        self.btn_close.setText("x")
        self.btn_close.setFixedSize(20, 20)
        self.btn_close.clicked.connect(self.hide)
        self.layout_frame.addWidget(self.btn_close)

        # Main layout
        layout_outer = QHBoxLayout(self)
        layout_outer.setContentsMargins(0, 0, 0, 0)
        layout_outer.addWidget(self.root_frame)

        self.set_mode("BOLT")

    def _create_separator(self) -> QFrame:
        sep = QFrame(self.root_frame)
        sep.setFrameShape(QFrame.Shape.VLine)
        sep.setFrameShadow(QFrame.Shadow.Sunken)
        sep.setStyleSheet("color: rgba(255, 255, 255, 0.15); margin: 2px 2px;")
        return sep

    def _create_toggle_btn(self, text: str, tooltip: str, default_val: bool, slot) -> QToolButton:
        btn = QToolButton(self.root_frame)
        btn.setText(text)
        btn.setToolTip(tooltip)
        btn.setCheckable(True)
        btn.setChecked(default_val)
        btn.setFixedHeight(24)
        btn.clicked.connect(slot)
        return btn

    def set_mode(self, mode: str) -> None:
        """Switches mini-toolbar display mode between 'BOLT' and 'WELD'."""
        self._active_target_type = mode.upper()
        is_bolt = (self._active_target_type == "BOLT")

        self.lbl_type.setText("BOLT" if is_bolt else "WELD")
        self.lbl_type.setStyleSheet(f"color: {'#38bdf8' if is_bolt else '#f59e0b'}; font-weight: bold; font-size: 11px;")

        # Visibility of Bolt widgets
        self.cb_bolt_size.setVisible(is_bolt)
        self.cb_bolt_std.setVisible(is_bolt)
        self.cb_hole_type.setVisible(is_bolt)
        self.btn_w1.setVisible(is_bolt)
        self.btn_w2.setVisible(is_bolt)
        self.btn_nut.setVisible(is_bolt)

        # Visibility of Weld widgets
        self.spin_weld_size.setVisible(not is_bolt)
        self.cb_weld_type.setVisible(not is_bolt)
        self.btn_weld_site.setVisible(not is_bolt)
        self.btn_weld_around.setVisible(not is_bolt)
        self.btn_weld_inter.setVisible(not is_bolt)
        self.cb_weld_ndt.setVisible(not is_bolt)

        self.adjustSize()

    def set_target(self, obj_id: str, obj_data: Dict[str, Any]) -> None:
        """Populates mini-toolbar with attributes of currently selected fastener."""
        self._target_id = obj_id
        obj_type = str(obj_data.get("type", "")).upper()

        if "WELD" in obj_type:
            self.set_mode("WELD")
            size = float(obj_data.get("size") or obj_data.get("weld_size") or 6.0)
            self.spin_weld_size.blockSignals(True)
            self.spin_weld_size.setValue(size)
            self.spin_weld_size.blockSignals(False)

            is_shop = bool(obj_data.get("is_shop_weld", True))
            self.btn_weld_site.blockSignals(True)
            self.btn_weld_site.setChecked(not is_shop)
            self.btn_weld_site.blockSignals(False)

            is_around = bool(obj_data.get("is_all_around", False))
            self.btn_weld_around.blockSignals(True)
            self.btn_weld_around.setChecked(is_around)
            self.btn_weld_around.blockSignals(False)
        else:
            self.set_mode("BOLT")
            dia = float(obj_data.get("diameter") or obj_data.get("bolt_size") or 20.0)
            dia_str = f"M{int(dia)}"
            idx = self.cb_bolt_size.findText(dia_str)
            if idx >= 0:
                self.cb_bolt_size.blockSignals(True)
                self.cb_bolt_size.setCurrentIndex(idx)
                self.cb_bolt_size.blockSignals(False)

    def _on_bolt_ui_changed(self) -> None:
        dia_txt = self.cb_bolt_size.currentText().replace("M", "")
        dia = float(dia_txt) if dia_txt.isdigit() else 20.0
        std = self.cb_bolt_std.currentText()
        hole_idx = self.cb_hole_type.currentIndex()
        hole_types = ["STANDARD", "OVERSIZE", "SLOTTED_X", "SLOTTED_Y"]
        hole_type = hole_types[hole_idx] if hole_idx < len(hole_types) else "STANDARD"

        params = {
            "target_id": self._target_id,
            "diameter": dia,
            "standard": std,
            "hole_type": hole_type,
            "has_washer1": self.btn_w1.isChecked(),
            "has_washer2": self.btn_w2.isChecked(),
            "has_nut1": self.btn_nut.isChecked(),
        }
        self.bolt_parameters_changed.emit(params)

    def _on_weld_ui_changed(self) -> None:
        size = self.spin_weld_size.value()
        w_type = self.cb_weld_type.currentText().upper()
        is_shop = not self.btn_weld_site.isChecked()
        is_around = self.btn_weld_around.isChecked()
        is_inter = self.btn_weld_inter.isChecked()
        ndt_txt = self.cb_weld_ndt.currentText().replace("NDT: ", "").strip()

        params = {
            "target_id": self._target_id,
            "size_mm": size,
            "weld_type": w_type,
            "is_shop_weld": is_shop,
            "is_all_around": is_around,
            "is_intermittent": is_inter,
            "ndt_type": ndt_txt if ndt_txt != "None" else "NONE",
        }
        self.weld_parameters_changed.emit(params)

    def apply_theme(self, theme_mode: str = "dark") -> None:
        """Applies authentic Tekla Structures semi-translucent dark HUD styling."""
        self.setStyleSheet("""
            QFrame#MiniToolbarFrame {
                background-color: rgba(15, 23, 42, 0.94);
                border: 1px solid #0284c7;
                border-radius: 6px;
            }
            QLabel {
                color: #e2e8f0;
                font-family: 'Segoe UI', sans-serif;
                font-size: 11px;
            }
            QComboBox, QDoubleSpinBox {
                background-color: #1e293b;
                color: #f8fafc;
                border: 1px solid #334155;
                border-radius: 4px;
                padding: 2px 6px;
                font-family: 'Segoe UI', sans-serif;
                font-size: 11px;
                min-height: 22px;
            }
            QComboBox:hover, QDoubleSpinBox:hover {
                border: 1px solid #0284c7;
            }
            QToolButton {
                background-color: #1e293b;
                color: #94a3b8;
                border: 1px solid #334155;
                border-radius: 4px;
                padding: 2px 6px;
                font-family: 'Segoe UI', sans-serif;
                font-size: 10px;
                font-weight: 600;
            }
            QToolButton:checked {
                background-color: #0284c7;
                color: #ffffff;
                border: 1px solid #38bdf8;
            }
            QToolButton:hover {
                border: 1px solid #0284c7;
                color: #ffffff;
            }
        """)
