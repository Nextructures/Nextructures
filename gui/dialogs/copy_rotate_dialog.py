"""
copy_rotate_dialog.py

Tekla Structures 2022 Style Copy Special / Move Special Rotate Dialog for NexTructures.
Enables structural engineers to rotate or duplicate members radially around a 3D origin point
with angle, multi-copy support, vertical pitch (dZ), and interactive origin picking.
"""

from typing import Optional, Tuple
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QLineEdit,
    QPushButton, QSpinBox, QGroupBox, QWidget
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QDoubleValidator


class CopyRotateDialog(QDialog):
    """
    Tekla Structures Copy Special / Move Special (Rotate) Dialog.
    """
    pick_origin_requested = Signal()
    apply_requested = Signal(tuple, float, int, float, str)  # (origin, angle, copies, dz, mode)

    def __init__(self, mode: str = "COPY", parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.mode = mode.upper()  # "COPY" or "MOVE"
        title = "Copy - Rotate" if self.mode == "COPY" else "Move - Rotate"
        self.setWindowTitle(f"{title} -- Tekla Tools")
        self.resize(380, 320)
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

        # 1. Rotation Origin
        grp_origin = QGroupBox("Rotation Origin (mm)")
        grid_origin = QGridLayout(grp_origin)
        grid_origin.setSpacing(8)

        val = QDoubleValidator(-1000000.0, 1000000.0, 2, self)
        val.setNotation(QDoubleValidator.Notation.StandardNotation)

        grid_origin.addWidget(QLabel("X0:"), 0, 0)
        self.txt_x0 = QLineEdit("0.0")
        self.txt_x0.setValidator(val)
        grid_origin.addWidget(self.txt_x0, 0, 1)

        grid_origin.addWidget(QLabel("Y0:"), 1, 0)
        self.txt_y0 = QLineEdit("0.0")
        self.txt_y0.setValidator(val)
        grid_origin.addWidget(self.txt_y0, 1, 1)

        grid_origin.addWidget(QLabel("Z0:"), 2, 0)
        self.txt_z0 = QLineEdit("0.0")
        self.txt_z0.setValidator(val)
        grid_origin.addWidget(self.txt_z0, 2, 1)

        self.btn_pick = QPushButton("Pick Origin...")
        self.btn_pick.setObjectName("btn_pick")
        self.btn_pick.clicked.connect(self.pick_origin_requested.emit)
        grid_origin.addWidget(self.btn_pick, 0, 2, 3, 1)

        layout.addWidget(grp_origin)

        # 2. Parameters
        grp_params = QGroupBox("Rotation Parameters")
        grid_params = QGridLayout(grp_params)
        grid_params.setSpacing(8)

        grid_params.addWidget(QLabel("Angle (\u00b0):"), 0, 0)
        self.txt_angle = QLineEdit("45.0")
        self.txt_angle.setValidator(val)
        grid_params.addWidget(self.txt_angle, 0, 1)

        grid_params.addWidget(QLabel("dZ Pitch (mm):"), 1, 0)
        self.txt_dz = QLineEdit("0.0")
        self.txt_dz.setValidator(val)
        grid_params.addWidget(self.txt_dz, 1, 1)

        grid_params.addWidget(QLabel("Number of copies:"), 2, 0)
        self.spin_copies = QSpinBox()
        self.spin_copies.setRange(1, 1000)
        self.spin_copies.setValue(1)
        if self.mode == "MOVE":
            self.spin_copies.setEnabled(False)
            self.spin_copies.setValue(1)
        grid_params.addWidget(self.spin_copies, 2, 1)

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

    def set_origin(self, x: float, y: float, z: float) -> None:
        """Sets the origin coordinates in the dialog fields."""
        self.txt_x0.setText(f"{x:.1f}")
        self.txt_y0.setText(f"{y:.1f}")
        self.txt_z0.setText(f"{z:.1f}")

    def get_origin(self) -> Tuple[float, float, float]:
        """Returns the origin point (X0, Y0, Z0) in mm."""
        try:
            x0 = float(self.txt_x0.text())
            y0 = float(self.txt_y0.text())
            z0 = float(self.txt_z0.text())
            return (x0, y0, z0)
        except ValueError:
            return (0.0, 0.0, 0.0)

    def get_angle(self) -> float:
        """Returns rotation angle in degrees."""
        try:
            return float(self.txt_angle.text())
        except ValueError:
            return 0.0

    def get_dz(self) -> float:
        """Returns vertical pitch dZ in mm."""
        try:
            return float(self.txt_dz.text())
        except ValueError:
            return 0.0

    def get_copies(self) -> int:
        """Returns number of copies."""
        return self.spin_copies.value()

    def _on_action_clicked(self) -> None:
        origin = self.get_origin()
        angle = self.get_angle()
        copies = self.get_copies()
        dz = self.get_dz()
        self.apply_requested.emit(origin, angle, copies, dz, self.mode)
        self.accept()
