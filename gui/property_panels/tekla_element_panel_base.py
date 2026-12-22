"""
tekla_element_panel_base.py

Base polymorphic property panel for Tekla Structures 2022+ parity in OpenBIM.
Provides:
- Standard Tekla class palette mapping (Classes 1-14, 99)
- Checkbox Selective Bulk-Modification engine
- Preset management (standard, save, load, save as)
- Real-time property filter edit
- Standardized load_from_dict and get_checked_properties
"""

from __future__ import annotations
import json
import os
from typing import Optional, Dict, Any, List, Tuple
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QFormLayout, QLineEdit, QComboBox,
    QDoubleSpinBox, QSpinBox, QGroupBox, QScrollArea, QPushButton, QCheckBox,
    QLabel, QMessageBox
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor

# Authentic Tekla Structures Class Palette (1-14, 99)
TEKLA_CLASS_COLORS: Dict[int, str] = {
    1: "#a0a0a0",   # Gray (default parts)
    2: "#ff3333",   # Red
    3: "#33cc33",   # Bright Green
    4: "#3366ff",   # Blue
    5: "#00ffff",   # Cyan
    6: "#ffff00",   # Yellow
    7: "#ff00ff",   # Magenta
    8: "#8b4513",   # Brown
    9: "#006400",   # Dark Green
    10: "#ff8c00",  # Orange
    11: "#800080",  # Purple
    12: "#000080",  # Navy
    13: "#008080",  # Teal
    14: "#fa8072",  # Salmon
    99: "#ffffff",  # White
}


class TeklaElementPanelBase(QWidget):
    """
    Polymorphic base widget for Tekla Structures property panels.
    Implements checkbox-driven bulk editing, preset serialization, and filter searches.
    """
    property_modified = Signal(str, object)  # (key, new_value)
    apply_requested = Signal(dict)            # {key: val for checked fields}

    def __init__(self, panel_title: str = "Properties", parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.panel_title: str = panel_title
        self._updating_lock: bool = False
        self.checkboxes: Dict[str, QCheckBox] = {}
        self.property_widgets: Dict[str, QWidget] = {}
        self.property_rows: List[Tuple[QFormLayout, QCheckBox, QWidget, str]] = []
        self._varies_keys: set = set()
        self.model_dir: Optional[str] = None

        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(4, 4, 4, 4)
        self.main_layout.setSpacing(4)

        self._build_header_toolbar()
        self._build_scroll_area()
        self._build_action_footer()

    def _build_header_toolbar(self) -> None:
        header_widget = QWidget()
        h_layout = QVBoxLayout(header_widget)
        h_layout.setContentsMargins(2, 2, 2, 2)
        h_layout.setSpacing(4)

        # Title bar with quick select all / clear all
        title_row = QHBoxLayout()
        self.lbl_title = QLabel(self.panel_title.upper())
        self.lbl_title.setStyleSheet("font-weight: bold; color: #38bdf8; font-size: 11px;")
        title_row.addWidget(self.lbl_title)
        title_row.addStretch()

        self.btn_check_all = QPushButton("All")
        self.btn_check_all.setMaximumWidth(32)
        self.btn_check_all.setToolTip("Check all properties for bulk modification")
        self.btn_check_all.clicked.connect(lambda: self.set_all_checkboxes(True))
        title_row.addWidget(self.btn_check_all)

        self.btn_clear_all = QPushButton("None")
        self.btn_clear_all.setMaximumWidth(40)
        self.btn_clear_all.setToolTip("Uncheck all properties")
        self.btn_clear_all.clicked.connect(lambda: self.set_all_checkboxes(False))
        title_row.addWidget(self.btn_clear_all)

        h_layout.addLayout(title_row)

        # Property search filter
        self.filter_edit = QLineEdit()
        self.filter_edit.setPlaceholderText("Filter properties...")
        self.filter_edit.textChanged.connect(self._on_filter_changed)
        h_layout.addWidget(self.filter_edit)

        # Preset management row
        preset_row = QHBoxLayout()
        preset_row.setSpacing(3)
        lbl_p = QLabel("Preset:")
        lbl_p.setStyleSheet("font-size: 11px;")
        self.preset_combo = QComboBox()
        self.preset_combo.setEditable(True)
        self.preset_combo.addItems(["standard"])

        self.btn_save_preset = QPushButton("Save")
        self.btn_save_preset.setMaximumWidth(42)
        self.btn_save_preset.clicked.connect(self._save_preset)

        self.btn_load_preset = QPushButton("Load")
        self.btn_load_preset.setMaximumWidth(42)
        self.btn_load_preset.clicked.connect(self._load_preset)

        preset_row.addWidget(lbl_p)
        preset_row.addWidget(self.preset_combo, 1)
        preset_row.addWidget(self.btn_save_preset)
        preset_row.addWidget(self.btn_load_preset)
        h_layout.addLayout(preset_row)

        self.main_layout.addWidget(header_widget)

    def _build_scroll_area(self) -> None:
        self.scroll_area = QScrollArea(self)
        self.scroll_area.setWidgetResizable(True)
        self.scroll_content = QWidget()
        self.scroll_layout = QVBoxLayout(self.scroll_content)
        self.scroll_layout.setContentsMargins(4, 4, 4, 4)
        self.scroll_layout.setSpacing(6)

        # Subclasses populate self.scroll_layout in their constructors
        self._setup_content_groups()

        self.scroll_layout.addStretch()
        self.scroll_area.setWidget(self.scroll_content)
        self.main_layout.addWidget(self.scroll_area, 1)

    def _build_action_footer(self) -> None:
        footer_widget = QWidget()
        f_layout = QHBoxLayout(footer_widget)
        f_layout.setContentsMargins(4, 4, 4, 4)
        f_layout.setSpacing(6)

        self.status_label = QLabel("Ready")
        self.status_label.setStyleSheet("color: #94a3b8; font-size: 11px;")
        f_layout.addWidget(self.status_label, 1)

        self.btn_modify = QPushButton("Modify")
        self.btn_modify.setStyleSheet("background-color: #0284c7; color: white; font-weight: bold; padding: 4px 12px;")
        self.btn_modify.setToolTip("Apply checked property values to selected objects (Enter)")
        self.btn_modify.clicked.connect(self._on_modify_clicked)
        f_layout.addWidget(self.btn_modify)

        self.main_layout.addWidget(footer_widget)

    def _setup_content_groups(self) -> None:
        """Override in subclasses to attach element-specific QGroupBox sections."""
        pass

    def add_checked_row(self, form: QFormLayout, key: str, label_text: str, widget: QWidget, input_widget: Optional[QWidget] = None) -> QCheckBox:
        """Adds a standard Tekla property row with bulk modification checkbox."""
        chk = QCheckBox(label_text)
        chk.setStyleSheet("font-size: 11px;")
        chk.setToolTip(f"Check to include '{label_text}' in bulk modifications")
        self.checkboxes[key] = chk
        self.property_widgets[key] = input_widget if input_widget is not None else widget
        form.addRow(chk, widget)
        self.property_rows.append((form, chk, widget, label_text.lower()))
        return chk

    def set_all_checkboxes(self, state: bool) -> None:
        """Toggles all bulk-modification checkboxes on or off."""
        for chk in self.checkboxes.values():
            chk.setChecked(state)

    def _on_filter_changed(self, text: str) -> None:
        query = text.strip().lower()
        for form, chk, widget, label_lower in self.property_rows:
            visible = (not query) or (query in label_lower)
            chk.setVisible(visible)
            widget.setVisible(visible)

    def _on_modify_clicked(self) -> None:
        checked_data = self.get_checked_properties()
        self.apply_requested.emit(checked_data)
        self.status_label.setText(f"Applied {len(checked_data)} field(s)")

    def get_checked_properties(self) -> Dict[str, Any]:
        """Extracts values only for properties whose checkbox is currently checked."""
        results: Dict[str, Any] = {}
        for key, chk in self.checkboxes.items():
            if chk.isChecked():
                widget = self.property_widgets.get(key)
                if widget is not None:
                    results[key] = self._extract_widget_value(widget)
        return results

    def get_all_properties(self) -> Dict[str, Any]:
        """Extracts values for all registered properties regardless of check state."""
        results: Dict[str, Any] = {}
        for key, widget in self.property_widgets.items():
            results[key] = self._extract_widget_value(widget)
        return results

    def _extract_widget_value(self, widget: QWidget) -> Any:
        if isinstance(widget, QLineEdit):
            return widget.text().strip()
        elif isinstance(widget, QComboBox):
            data = widget.currentData()
            if data is not None:
                return data
            return widget.currentText().strip()
        elif isinstance(widget, QDoubleSpinBox):
            return float(widget.value())
        elif isinstance(widget, QSpinBox):
            return int(widget.value())
        elif isinstance(widget, QCheckBox):
            return bool(widget.isChecked())
        elif hasattr(widget, "get_value"):
            return widget.get_value()
        return None

    def _set_widget_value(self, widget: QWidget, val: Any) -> None:
        if isinstance(widget, QLineEdit):
            widget.setText(str(val) if val is not None else "")
        elif isinstance(widget, QComboBox):
            for i in range(widget.count()):
                if widget.itemData(i) == val or str(widget.itemData(i)) == str(val):
                    widget.setCurrentIndex(i)
                    return
            s_val = str(val)
            idx = widget.findText(s_val)
            if idx < 0 and isinstance(val, (int, float)):
                m_str = f"M{int(val)}"
                idx = widget.findText(m_str)
            elif idx < 0 and s_val.isdigit():
                m_str = f"M{s_val}"
                idx = widget.findText(m_str)
            if idx >= 0:
                widget.setCurrentIndex(idx)
            else:
                widget.setEditText(s_val)
        elif isinstance(widget, QDoubleSpinBox):
            try:
                widget.setValue(float(val))
            except (ValueError, TypeError):
                pass
        elif isinstance(widget, QSpinBox):
            try:
                widget.setValue(int(val))
            except (ValueError, TypeError):
                pass
        elif isinstance(widget, QCheckBox):
            widget.setChecked(bool(val))
        elif hasattr(widget, "set_value"):
            widget.set_value(val)

    def load_from_dict(self, data: Dict[str, Any], varies_keys: Optional[List[str]] = None) -> None:
        """Populates the panel from a dictionary of object attributes."""
        self._updating_lock = True
        self._varies_keys = set(varies_keys or [])
        try:
            for key, widget in self.property_widgets.items():
                if key in self._varies_keys:
                    if isinstance(widget, QLineEdit):
                        widget.setText("")
                        widget.setPlaceholderText("*varies*")
                    elif isinstance(widget, QComboBox):
                        widget.setEditText("*varies*")
                elif key in data:
                    self._set_widget_value(widget, data[key])
                    if isinstance(widget, QLineEdit):
                        widget.setPlaceholderText("")
            # Reset checkboxes after loading new object
            self.set_all_checkboxes(False)
            self.status_label.setText("Loaded")
        finally:
            self._updating_lock = False

    def _save_preset(self) -> None:
        preset_name = self.preset_combo.currentText().strip() or "standard"
        props = self.get_all_properties()
        preset_dir = os.path.join(self.model_dir or ".", "attributes")
        os.makedirs(preset_dir, exist_ok=True)
        file_path = os.path.join(preset_dir, f"{preset_name}_{self.panel_title.lower()}.json")
        try:
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(props, f, indent=2)
            self.status_label.setText(f"Saved '{preset_name}'")
        except Exception as e:
            self.status_label.setText(f"Save error: {e}")

    def _load_preset(self) -> None:
        preset_name = self.preset_combo.currentText().strip() or "standard"
        preset_dir = os.path.join(self.model_dir or ".", "attributes")
        file_path = os.path.join(preset_dir, f"{preset_name}_{self.panel_title.lower()}.json")
        if os.path.exists(file_path):
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    props = json.load(f)
                self.load_from_dict(props)
                self.status_label.setText(f"Loaded '{preset_name}'")
            except Exception as e:
                self.status_label.setText(f"Load error: {e}")
        else:
            self.status_label.setText(f"Preset '{preset_name}' not found")
