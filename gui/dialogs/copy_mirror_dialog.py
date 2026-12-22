"""
copy_mirror_dialog.py

Tekla Structures 2022 Style Copy Special / Move Special Mirror Dialog for NexTructures.
Enables structural engineers to mirror or reflect members across a 2-point line on the
active work plane (or 3D mirror plane) with interactive picking and copy/move modes.
"""

from typing import Optional, Tuple
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QLineEdit,
    QPushButton, QSpinBox, QGroupBox, QWidget
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QDoubleValidator


class CopyMirrorDialog(QDialog):
    """
    Tekla Structures Copy Special / Move Special (Mirror) Dialog.
    """
    pick_line_requested = Signal()
    apply_requested = Signal(tuple, tuple, int, str)  # (p1, p2, copies, mode)

    def __init__(self, mode: str = "COPY", parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.mode = mode.upper()  # "COPY" or "MOVE"
        title = "Copy - Mirror" if self.mode == "COPY" else "Move - Mirror"
        self.setWindowTitle(f"{title} -- Tekla Tools")
        self.resize(400, 320)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowType.WindowContextHelpButtonHint)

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

        val = QDoubleValidator(-1000000.0, 1000000.0, 2, self)
        val.setNotation(QDoubleValidator.Notation.StandardNotation)

        # 1. Mirror Line / Plane Points
        grp_line = QGroupBox("Mirror Line on Work Plane (mm)")
        grid_line = QGridLayout(grp_line)
        grid_line.setSpacing(8)

        # Point 1
        grid_line.addWidget(QLabel("Point 1 - X:"), 0, 0)
        self.txt_x1 = QLineEdit("0.0")
        self.txt_x1.setValidator(val)
        grid_line.addWidget(self.txt_x1, 0, 1)

        grid_line.addWidget(QLabel("Y:"), 0, 2)
        self.txt_y1 = QLineEdit("0.0")
        self.txt_y1.setValidator(val)
        grid_line.addWidget(self.txt_y1, 0, 3)

        grid_line.addWidget(QLabel("Z:"), 0, 4)
        self.txt_z1 = QLineEdit("0.0")
        self.txt_z1.setValidator(val)
        grid_line.addWidget(self.txt_z1, 0, 5)

        # Point 2
        grid_line.addWidget(QLabel("Point 2 - X:"), 1, 0)
        self.txt_x2 = QLineEdit("0.0")
        self.txt_x2.setValidator(val)
        grid_line.addWidget(self.txt_x2, 1, 1)

        grid_line.addWidget(QLabel("Y:"), 1, 2)
        self.txt_y2 = QLineEdit("1000.0")
        self.txt_y2.setValidator(val)
        grid_line.addWidget(self.txt_y2, 1, 3)

        grid_line.addWidget(QLabel("Z:"), 1, 4)
        self.txt_z2 = QLineEdit("0.0")
        self.txt_z2.setValidator(val)
        grid_line.addWidget(self.txt_z2, 1, 5)

        self.btn_pick = QPushButton("Pick Mirror Line (2 Points)...")
        self.btn_pick.setObjectName("btn_pick")
        self.btn_pick.clicked.connect(self.pick_line_requested.emit)
        grid_line.addWidget(self.btn_pick, 2, 0, 1, 6)

        layout.addWidget(grp_line)

        # 2. Parameters
        grp_params = QGroupBox("Parameters")
        grid_params = QGridLayout(grp_params)
        grid_params.setSpacing(8)

        grid_params.addWidget(QLabel("Number of copies:"), 0, 0)
        self.spin_copies = QSpinBox()
        self.spin_copies.setRange(1, 100)
        self.spin_copies.setValue(1)
        if self.mode == "MOVE":
            self.spin_copies.setEnabled(False)
            self.spin_copies.setValue(1)
        grid_params.addWidget(self.spin_copies, 0, 1)

        layout.addWidget(grp_params)

        # 3. Action Buttons
        btn_box = QHBoxLayout()
        btn_box.setSpacing(8)

        action_text = "Copy" if self.mode == "COPY" else "Move"
        self.btn_action = QPushButton(action_text)
        self.btn_action.setObjectName("btn_action")
        self.btn_action.clicked.connect(self._on_action_clicked)
        btn_box.addWidget(self.btn_action)

        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.reject)
        btn_box.addWidget(self.btn_close)

        layout.addLayout(btn_box)

    def set_line_points(self, p1: Tuple[float, float, float], p2: Tuple[float, float, float]) -> None:
        """Sets the line coordinates in the dialog fields."""
        self.txt_x1.setText(f"{p1[0]:.1f}")
        self.txt_y1.setText(f"{p1[1]:.1f}")
        self.txt_z1.setText(f"{p1[2]:.1f}")

        self.txt_x2.setText(f"{p2[0]:.1f}")
        self.txt_y2.setText(f"{p2[1]:.1f}")
        self.txt_z2.setText(f"{p2[2]:.1f}")

    def get_points(self) -> Tuple[Tuple[float, float, float], Tuple[float, float, float]]:
        """Returns the mirror line points (P1, P2) in mm."""
        try:
            p1 = (float(self.txt_x1.text()), float(self.txt_y1.text()), float(self.txt_z1.text()))
            p2 = (float(self.txt_x2.text()), float(self.txt_y2.text()), float(self.txt_z2.text()))
            return (p1, p2)
        except ValueError:
            return ((0.0, 0.0, 0.0), (0.0, 1000.0, 0.0))

    def get_copies(self) -> int:
        """Returns number of copies."""
        return self.spin_copies.value()

    def _on_action_clicked(self) -> None:
        p1, p2 = self.get_points()
        copies = self.get_copies()
        self.apply_requested.emit(p1, p2, copies, self.mode)
        self.accept()
