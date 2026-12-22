"""
copy_move_linear_dialog.py

Tekla Structures 2022 Style Copy Special / Move Special Linear Dialog for NexTructures.
Enables structural engineers to translate or duplicate members along 3D vectors
(dX, dY, dZ) with multi-copy support and interactive 2-point vector picking.
"""

from typing import Optional, Tuple
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QLineEdit,
    QPushButton, QSpinBox, QGroupBox, QWidget
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QDoubleValidator


class CopyMoveLinearDialog(QDialog):
    """
    Tekla Structures Copy Special / Move Special (Linear) Dialog.
    """
    pick_points_requested = Signal()

    def __init__(self, mode: str = "COPY", parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.mode = mode.upper()  # "COPY" or "MOVE"
        title = "Copy - Linear" if self.mode == "COPY" else "Move - Linear"
        self.setWindowTitle(f"{title} -- Tekla Tools")
        self.resize(360, 260)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowContextHelpButtonHint)

        self._setup_ui()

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
            QLineEdit, QSpinBox {
                background-color: #0f172a;
                color: #f8fafc;
                border: 1px solid #475569;
                border-radius: 4px;
                padding: 5px 8px;
                font-family: 'Consolas', monospace;
                font-size: 12px;
            }
            QLineEdit:focus, QSpinBox:focus {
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
            QPushButton#btn_action {
                background-color: #0284c7;
                border: none;
            }
            QPushButton#btn_action:hover {
                background-color: #0369a1;
            }
            QPushButton#btn_pick {
                background-color: #0f766e;
                border: none;
            }
            QPushButton#btn_pick:hover {
                background-color: #115e59;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        layout.setContentsMargins(16, 16, 16, 16)

        grp = QGroupBox("Translation Vector (mm)")
        grid = QGridLayout(grp)
        grid.setSpacing(8)

        val = QDoubleValidator(-1000000.0, 1000000.0, 2, self)
        val.setNotation(QDoubleValidator.Notation.StandardNotation)

        grid.addWidget(QLabel("dX:"), 0, 0)
        self.txt_dx = QLineEdit("0.0")
        self.txt_dx.setValidator(val)
        grid.addWidget(self.txt_dx, 0, 1)

        grid.addWidget(QLabel("dY:"), 1, 0)
        self.txt_dy = QLineEdit("0.0")
        self.txt_dy.setValidator(val)
        grid.addWidget(self.txt_dy, 1, 1)

        grid.addWidget(QLabel("dZ:"), 2, 0)
        self.txt_dz = QLineEdit("0.0")
        self.txt_dz.setValidator(val)
        grid.addWidget(self.txt_dz, 2, 1)

        self.btn_pick = QPushButton("Pick Two Points...")
        self.btn_pick.setObjectName("btn_pick")
        self.btn_pick.setToolTip("Pick two points in the 3D viewport to define the translation vector")
        self.btn_pick.clicked.connect(self._on_pick_clicked)
        grid.addWidget(self.btn_pick, 3, 0, 1, 2)

        layout.addWidget(grp)

        # Copies count (Only in Copy mode)
        h_copies = QHBoxLayout()
        h_copies.addWidget(QLabel("Number of copies:"))
        self.spin_copies = QSpinBox()
        self.spin_copies.setRange(1, 100)
        self.spin_copies.setValue(1)
        if self.mode == "MOVE":
            self.spin_copies.setEnabled(False)
            self.spin_copies.setValue(1)
        h_copies.addWidget(self.spin_copies)
        layout.addLayout(h_copies)

        # Bottom buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        action_label = "Copy" if self.mode == "COPY" else "Move"
        self.btn_action = QPushButton(action_label)
        self.btn_action.setObjectName("btn_action")
        self.btn_action.clicked.connect(self.accept)
        btn_layout.addWidget(self.btn_action)

        self.btn_close = QPushButton("Cancel")
        self.btn_close.clicked.connect(self.reject)
        btn_layout.addWidget(self.btn_close)

        layout.addLayout(btn_layout)

    def _on_pick_clicked(self) -> None:
        self.pick_points_requested.emit()

    def set_vector(self, dx: float, dy: float, dz: float) -> None:
        """Sets dX, dY, dZ values programmatically (e.g. from 2-point pick)."""
        self.txt_dx.setText(f"{dx:.1f}")
        self.txt_dy.setText(f"{dy:.1f}")
        self.txt_dz.setText(f"{dz:.1f}")

    def get_values(self) -> Tuple[float, float, float, int]:
        """Returns (dx, dy, dz, copies)."""
        try:
            dx = float(self.txt_dx.text().strip() or "0.0")
        except ValueError:
            dx = 0.0
        try:
            dy = float(self.txt_dy.text().strip() or "0.0")
        except ValueError:
            dy = 0.0
        try:
            dz = float(self.txt_dz.text().strip() or "0.0")
        except ValueError:
            dz = 0.0
        copies = self.spin_copies.value() if self.mode == "COPY" else 1
        return dx, dy, dz, copies
