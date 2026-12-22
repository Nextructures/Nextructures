"""
chamfer_properties_dialog.py

Tekla Structures 2022 Style Corner Chamfer Properties Dialog for NexTructures.
Allows structural engineers to view and modify corner chamfers and roundings (fillets)
on polybeams, contour plates, and slabs.
"""

from typing import Optional, Dict, Any
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QLineEdit,
    QPushButton, QComboBox, QGroupBox, QWidget
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QDoubleValidator

from core.polybeam_engine import ChamferType, Chamfer


class ChamferPropertiesDialog(QDialog):
    """
    Tekla Structures Corner Chamfer Properties Dialog.
    """
    # Emits (vertex_index: int, chamfer_data: dict)
    chamfer_applied = Signal(int, dict)

    def __init__(
        self,
        vertex_index: int = 1,
        initial_chamfer: Optional[Chamfer] = None,
        parent: Optional[QWidget] = None
    ) -> None:
        super().__init__(parent)
        self.vertex_index = vertex_index
        self.setWindowTitle(f"Corner Chamfer Properties -- Vertex {vertex_index}")
        self.resize(360, 260)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowType.WindowContextHelpButtonHint)

        self._setup_ui()
        if initial_chamfer:
            self.set_chamfer(self.vertex_index, initial_chamfer)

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
            QComboBox QAbstractItemView {
                background-color: #0f172a;
                color: #f8fafc;
                selection-background-color: #0284c7;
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
            QPushButton#btn_modify {
                background-color: #0284c7;
                border: none;
            }
            QPushButton#btn_modify:hover {
                background-color: #0369a1;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        layout.setContentsMargins(16, 16, 16, 16)

        # Chamfer Parameters Group
        group = QGroupBox("Corner Chamfer Attributes")
        grid = QGridLayout(group)
        grid.setSpacing(8)

        grid.addWidget(QLabel("Type:"), 0, 0)
        self.combo_type = QComboBox()
        self.combo_type.addItem("None (Sharp corner)", ChamferType.NONE.value)
        self.combo_type.addItem("Rounding (Fillet Arc)", ChamferType.ROUNDING.value)
        self.combo_type.addItem("Chamfer (Straight Bevel)", ChamferType.CHAMFER.value)
        self.combo_type.addItem("Arc point", ChamferType.ARC.value)
        self.combo_type.currentIndexChanged.connect(self._on_type_changed)
        grid.addWidget(self.combo_type, 0, 1)

        grid.addWidget(QLabel("Dimension / Radius X (mm):"), 1, 0)
        self.edit_x = QLineEdit("300.0")
        self.edit_x.setValidator(QDoubleValidator(0.0, 100000.0, 2, self))
        grid.addWidget(self.edit_x, 1, 1)

        grid.addWidget(QLabel("Dimension Y (mm):"), 2, 0)
        self.edit_y = QLineEdit("0.0")
        self.edit_y.setValidator(QDoubleValidator(0.0, 100000.0, 2, self))
        grid.addWidget(self.edit_y, 2, 1)

        layout.addWidget(group)

        # Buttons
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(8)

        self.btn_modify = QPushButton("Modify")
        self.btn_modify.setObjectName("btn_modify")
        self.btn_modify.clicked.connect(self._on_modify)

        self.btn_apply = QPushButton("Apply")
        self.btn_apply.clicked.connect(self._on_modify)

        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.reject)

        btn_layout.addStretch()
        btn_layout.addWidget(self.btn_modify)
        btn_layout.addWidget(self.btn_apply)
        btn_layout.addWidget(self.btn_close)

        layout.addLayout(btn_layout)

    def _on_type_changed(self) -> None:
        t = self.combo_type.currentData()
        if t == ChamferType.NONE.value:
            self.edit_x.setEnabled(False)
            self.edit_y.setEnabled(False)
        elif t == ChamferType.ROUNDING.value:
            self.edit_x.setEnabled(True)
            self.edit_y.setEnabled(False)
        else:
            self.edit_x.setEnabled(True)
            self.edit_y.setEnabled(True)

    def set_chamfer(self, vertex_index: int, chamfer: Any) -> None:
        self.vertex_index = vertex_index
        self.setWindowTitle(f"Corner Chamfer Properties -- Vertex {vertex_index}")
        if isinstance(chamfer, dict):
            ch = Chamfer.from_dict(chamfer)
        elif isinstance(chamfer, Chamfer):
            ch = chamfer
        else:
            ch = Chamfer(ChamferType.NONE)

        idx = self.combo_type.findData(ch.type.value)
        if idx >= 0:
            self.combo_type.setCurrentIndex(idx)
        self.edit_x.setText(str(ch.x_radius))
        self.edit_y.setText(str(ch.y_radius))
        self._on_type_changed()

    def get_chamfer(self) -> Chamfer:
        t_str = self.combo_type.currentData()
        try:
            c_type = ChamferType(t_str)
        except ValueError:
            c_type = ChamferType.NONE

        try:
            rx = float(self.edit_x.text().strip() or "0")
        except ValueError:
            rx = 0.0

        try:
            ry = float(self.edit_y.text().strip() or "0")
        except ValueError:
            ry = 0.0

        return Chamfer(c_type, rx, ry)

    def _on_modify(self) -> None:
        chamfer = self.get_chamfer()
        self.chamfer_applied.emit(self.vertex_index, chamfer.to_dict())
        self.accept()
