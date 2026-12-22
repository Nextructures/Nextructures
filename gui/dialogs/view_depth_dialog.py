"""
gui/dialogs/view_depth_dialog.py

View Depth Settings Dialog for Tekla Structures 2D Plan & Elevation Views Parity.
Controls visibility depth range (Up / Down from active elevation) so multi-story
elements are cleanly sliced in 2D Plan views.
"""

from typing import Optional
from PySide6.QtWidgets import (
    QDialog, QWidget, QVBoxLayout, QHBoxLayout, QFormLayout,
    QLabel, QDoubleSpinBox, QCheckBox, QDialogButtonBox, QPushButton, QGroupBox
)
from PySide6.QtCore import Qt


class ViewDepthDialog(QDialog):
    """
    Tekla Structures View Depth Configuration Dialog.
    Controls:
    - Active Elevation Level (Z in mm)
    - Depth Up (mm): How far above the plane to include elements (default: 1500 mm)
    - Depth Down (mm): How far below the plane to include elements (default: 500 mm)
    - Enable / Disable 2D Elevation Slicing
    """

    def __init__(
        self,
        current_elevation: float = 0.0,
        depth_up: float = 1500.0,
        depth_down: float = 500.0,
        enabled: bool = True,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("View Depth Properties")
        self.resize(380, 280)
        self.setMinimumSize(340, 240)

        self._current_elevation = current_elevation
        self._depth_up = depth_up
        self._depth_down = depth_down
        self._enabled = enabled

        self._create_ui()
        self._apply_stylesheet()

    def _create_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        grp = QGroupBox("View Plane Depth Range (mm)")
        form = QFormLayout(grp)
        form.setContentsMargins(12, 16, 12, 12)
        form.setSpacing(10)

        # 1. Active Elevation
        self.spin_elevation = QDoubleSpinBox()
        self.spin_elevation.setRange(-100000.0, 500000.0)
        self.spin_elevation.setValue(self._current_elevation)
        self.spin_elevation.setSuffix(" mm")
        self.spin_elevation.setDecimals(1)
        form.addRow("Active Elevation (Z):", self.spin_elevation)

        # 2. Depth Up
        self.spin_up = QDoubleSpinBox()
        self.spin_up.setRange(0.0, 50000.0)
        self.spin_up.setValue(self._depth_up)
        self.spin_up.setSuffix(" mm")
        self.spin_up.setDecimals(1)
        form.addRow("Depth Up (+Z):", self.spin_up)

        # 3. Depth Down
        self.spin_down = QDoubleSpinBox()
        self.spin_down.setRange(0.0, 50000.0)
        self.spin_down.setValue(self._depth_down)
        self.spin_down.setSuffix(" mm")
        self.spin_down.setDecimals(1)
        form.addRow("Depth Down (-Z):", self.spin_down)

        # 4. Enable slicing
        self.chk_enabled = QCheckBox("Enable View Depth Slicing in 2D Plan")
        self.chk_enabled.setChecked(self._enabled)
        form.addRow("", self.chk_enabled)

        layout.addWidget(grp)

        # Hint label
        lbl_hint = QLabel("Elements outside [Elevation - Down, Elevation + Up] will be hidden in 2D.")
        lbl_hint.setWordWrap(True)
        lbl_hint.setStyleSheet("color: #94a3b8; font-size: 11px; font-style: italic;")
        layout.addWidget(lbl_hint)

        # Button Box
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _apply_stylesheet(self) -> None:
        self.setStyleSheet("""
            QDialog {
                background-color: #1e1e2e;
                color: #e2e8f0;
                font-family: 'Segoe UI', sans-serif;
            }
            QGroupBox {
                background-color: #242438;
                color: #38bdf8;
                font-weight: bold;
                border: 1px solid #3e3e52;
                border-radius: 6px;
                margin-top: 10px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 4px;
            }
            QLabel {
                color: #cbd5e1;
                font-size: 12px;
            }
            QDoubleSpinBox {
                background-color: #2a2a3e;
                color: #f8fafc;
                border: 1px solid #3e3e52;
                border-radius: 4px;
                padding: 4px 8px;
                font-family: Consolas, monospace;
                font-weight: bold;
            }
            QDoubleSpinBox:focus {
                border: 1px solid #0284c7;
            }
            QCheckBox {
                color: #e2e8f0;
                font-size: 12px;
            }
            QPushButton {
                background-color: #2a2a3e;
                color: #e2e8f0;
                border: 1px solid #3e3e52;
                border-radius: 4px;
                padding: 6px 16px;
                font-weight: 600;
            }
            QPushButton:hover {
                background-color: #0284c7;
                color: #ffffff;
            }
        """)

    def get_depth_settings(self):
        """Returns (elevation, depth_up, depth_down, enabled)."""
        return (
            self.spin_elevation.value(),
            self.spin_up.value(),
            self.spin_down.value(),
            self.chk_enabled.isChecked(),
        )
