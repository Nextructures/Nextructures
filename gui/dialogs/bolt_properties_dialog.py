"""
bolt_properties_dialog.py

Tekla Structures 2022 Style Bolt Group Properties Dialog for NexTructures.
Configures structural fastener parameters:
- Bolt diameter (M12-M30, 1/2"-1")
- Bolt standard / grade (A325, A490, 8.8, 10.9)
- Spacing arrays in X and Y directions (e.g. '70 70', '2*70', '100')
- Edge distances, hole tolerances, and slotted hole definitions
"""

import re
from typing import List, Tuple, Dict, Any, Optional
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QLineEdit,
    QComboBox, QPushButton, QGroupBox, QWidget, QCheckBox
)
from PySide6.QtCore import Qt


class BoltPropertiesDialog(QDialog):
    """
    Tekla Structures Bolt Properties Dialog.
    """
    def __init__(self, current_data: Optional[Dict[str, Any]] = None, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Bolt Properties -- Tekla Tools")
        self.resize(380, 420)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowContextHelpButtonHint)
        self.current_data = current_data or {}

        self._setup_ui()
        self._populate_defaults()

    def _setup_ui(self) -> None:
        self.setStyleSheet("""
            QDialog {
                background-color: #1e293b;
                color: #f1f5f9;
                font-family: 'Segoe UI', -apple-system, sans-serif;
                font-size: 12px;
            }
            QGroupBox {
                border: 1px solid #475569;
                border-radius: 6px;
                margin-top: 10px;
                padding-top: 12px;
                font-weight: bold;
                color: #38bdf8;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                subcontrol-position: top left;
                padding: 0 6px;
            }
            QLabel {
                color: #cbd5e1;
            }
            QLineEdit, QComboBox {
                background-color: #0f172a;
                color: #f8fafc;
                border: 1px solid #475569;
                border-radius: 4px;
                padding: 5px 8px;
                font-family: 'Consolas', monospace;
                font-size: 12px;
            }
            QLineEdit:focus, QComboBox:focus {
                border: 1px solid #0284c7;
            }
            QPushButton {
                background-color: #334155;
                color: #ffffff;
                border: 1px solid #475569;
                border-radius: 4px;
                padding: 6px 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #475569;
            }
            QPushButton#btn_apply {
                background-color: #0284c7;
                border: none;
            }
            QPushButton#btn_apply:hover {
                background-color: #0369a1;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        layout.setContentsMargins(14, 14, 14, 14)

        # 1. Fastener Specification
        grp_spec = QGroupBox("Bolt Specification")
        grid_spec = QGridLayout(grp_spec)
        grid_spec.setSpacing(8)

        grid_spec.addWidget(QLabel("Bolt Size:"), 0, 0)
        self.cb_size = QComboBox()
        self.cb_size.addItems(["M12", "M16", "M20", "M22", "M24", "M27", "M30", "1/2\"", "5/8\"", "3/4\"", "7/8\"", "1\""])
        self.cb_size.setCurrentText("M20")
        grid_spec.addWidget(self.cb_size, 0, 1)

        grid_spec.addWidget(QLabel("Standard:"), 1, 0)
        self.cb_standard = QComboBox()
        self.cb_standard.addItems(["A325N", "A490", "8.8", "10.9", "A307"])
        self.cb_standard.setCurrentText("8.8")
        grid_spec.addWidget(self.cb_standard, 1, 1)

        grid_spec.addWidget(QLabel("Tolerance (mm):"), 2, 0)
        self.txt_tolerance = QLineEdit("2.0")
        grid_spec.addWidget(self.txt_tolerance, 2, 1)

        layout.addWidget(grp_spec)

        # 2. Bolt Group Spacings
        grp_pattern = QGroupBox("Bolt Pattern (Array Spacings in mm)")
        grid_pat = QGridLayout(grp_pattern)
        grid_pat.setSpacing(8)

        grid_pat.addWidget(QLabel("Bolt dist X:"), 0, 0)
        self.txt_dist_x = QLineEdit("70.0 70.0")
        self.txt_dist_x.setToolTip("Spacings along bolt group axis (e.g. '70 70' or '2*70')")
        grid_pat.addWidget(self.txt_dist_x, 0, 1)

        grid_pat.addWidget(QLabel("Bolt dist Y:"), 1, 0)
        self.txt_dist_y = QLineEdit("100.0")
        self.txt_dist_y.setToolTip("Spacings across bolt group axis (e.g. '100' or '60 60')")
        grid_pat.addWidget(self.txt_dist_y, 1, 1)

        grid_pat.addWidget(QLabel("Edge dist X:"), 2, 0)
        self.txt_edge_x = QLineEdit("40.0")
        grid_pat.addWidget(self.txt_edge_x, 2, 1)

        grid_pat.addWidget(QLabel("Edge dist Y:"), 3, 0)
        self.txt_edge_y = QLineEdit("40.0")
        grid_pat.addWidget(self.txt_edge_y, 3, 1)

        layout.addWidget(grp_pattern)

        # 3. Holes & Washers
        grp_holes = QGroupBox("Holes & Hardware")
        grid_holes = QGridLayout(grp_holes)
        grid_holes.setSpacing(8)

        grid_holes.addWidget(QLabel("Hole Type:"), 0, 0)
        self.cb_hole_type = QComboBox()
        self.cb_hole_type.addItems(["Standard Round", "Slotted in X", "Slotted in Y", "Oversized"])
        grid_holes.addWidget(self.cb_hole_type, 0, 1)

        self.chk_washer = QCheckBox("Include Washer(s)")
        self.chk_washer.setChecked(True)
        grid_holes.addWidget(self.chk_washer, 1, 0)

        self.chk_nut = QCheckBox("Include Hex Nut")
        self.chk_nut.setChecked(True)
        grid_holes.addWidget(self.chk_nut, 1, 1)

        layout.addWidget(grp_holes)

        # Bottom buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        self.btn_apply = QPushButton("Apply")
        self.btn_apply.setObjectName("btn_apply")
        self.btn_apply.clicked.connect(self.accept)
        btn_layout.addWidget(self.btn_apply)

        self.btn_cancel = QPushButton("Cancel")
        self.btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(self.btn_cancel)

        layout.addLayout(btn_layout)

    def _populate_defaults(self) -> None:
        d = self.current_data
        if "size" in d:
            idx = self.cb_size.findText(d["size"])
            if idx >= 0: self.cb_size.setCurrentIndex(idx)
        if "standard" in d:
            idx = self.cb_standard.findText(d["standard"])
            if idx >= 0: self.cb_standard.setCurrentIndex(idx)
        if "dist_x" in d:
            self.txt_dist_x.setText(str(d["dist_x"]))
        if "dist_y" in d:
            self.txt_dist_y.setText(str(d["dist_y"]))

    @staticmethod
    def parse_spacings(text: str) -> List[float]:
        """
        Parses Tekla-format spacing strings like:
        - '70 70 70' -> [70.0, 70.0, 70.0]
        - '3*70' -> [70.0, 70.0, 70.0]
        - '50 2*80 50' -> [50.0, 80.0, 80.0, 50.0]
        """
        tokens = text.replace(",", " ").strip().split()
        result = []
        for token in tokens:
            if "*" in token:
                parts = token.split("*", 1)
                try:
                    count = int(parts[0])
                    val = float(parts[1])
                    result.extend([val] * max(0, count))
                except ValueError:
                    pass
            else:
                try:
                    result.append(float(token))
                except ValueError:
                    pass
        return result if result else [0.0]

    @classmethod
    def compute_bolt_relative_positions(cls, dist_x_str: str, dist_y_str: str) -> List[Tuple[float, float]]:
        """
        Computes (x, y) 2D local offsets for every bolt in the array.
        First bolt is at (0, 0), subsequent bolts accumulated along X and Y.
        """
        sx = cls.parse_spacings(dist_x_str)
        sy = cls.parse_spacings(dist_y_str)

        x_coords = [0.0]
        cur_x = 0.0
        for dx in sx:
            if dx > 0.0:
                cur_x += dx
                x_coords.append(cur_x)

        y_coords = [0.0]
        cur_y = 0.0
        for dy in sy:
            if dy > 0.0:
                cur_y += dy
                y_coords.append(cur_y)

        positions = []
        for x in x_coords:
            for y in y_coords:
                positions.append((x, y))
        return positions

    def get_values(self) -> Dict[str, Any]:
        """Returns structured bolt group configuration dictionary."""
        size_str = self.cb_size.currentText()
        # Parse numeric diameter in mm
        d_map = {
            "M12": 12.0, "M16": 16.0, "M20": 20.0, "M22": 22.0, "M24": 24.0, "M27": 27.0, "M30": 30.0,
            "1/2\"": 12.7, "5/8\"": 15.875, "3/4\"": 19.05, "7/8\"": 22.225, "1\"": 25.4
        }
        diameter = d_map.get(size_str, 20.0)

        return {
            "size": size_str,
            "diameter": diameter,
            "standard": self.cb_standard.currentText(),
            "dist_x": self.txt_dist_x.text().strip(),
            "dist_y": self.txt_dist_y.text().strip(),
            "edge_x": float(self.txt_edge_x.text().strip() or "40.0"),
            "edge_y": float(self.txt_edge_y.text().strip() or "40.0"),
            "tolerance": float(self.txt_tolerance.text().strip() or "2.0"),
            "hole_type": self.cb_hole_type.currentText(),
            "has_washer": self.chk_washer.isChecked(),
            "has_nut": self.chk_nut.isChecked(),
            "relative_positions": self.compute_bolt_relative_positions(self.txt_dist_x.text(), self.txt_dist_y.text())
        }
