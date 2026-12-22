"""
gui/snapping_switches_toolbar.py

Tekla Structures 2022 Snapping Switches Bottom Bar Widget.
Provides interactive discrete snap switches and Master Snap Toggle (F2):
- Master Snap Toggle (F2)
- Endpoints / Vertices (Points)
- Midpoints
- Centers
- Intersections
- Perpendicular
- Nearest
- Grid
"""

from typing import Optional, Dict
from PySide6.QtWidgets import QWidget, QHBoxLayout, QPushButton, QLabel, QFrame
from PySide6.QtGui import QFont, QColor
from PySide6.QtCore import Qt, Signal

from core.snap_engine import SnapSettings


class SnappingSwitchesToolbar(QWidget):
    """
    Bottom bar widget containing Tekla Structures 2022 Snapping Switches.
    """
    snap_switches_changed = Signal(object)  # Emits SnapSettings

    def __init__(self, settings: Optional[SnapSettings] = None, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.settings = settings or SnapSettings()
        self._setup_ui()

    def _setup_ui(self) -> None:
        layout = QHBoxLayout(self)
        layout.setContentsMargins(4, 2, 4, 2)
        layout.setSpacing(3)

        lbl = QLabel("Snap:", self)
        lbl.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        lbl.setStyleSheet("color: #94a3b8; padding-right: 2px;")
        layout.addWidget(lbl)

        # Master Toggle (F2)
        self.btn_master = QPushButton("[ACCEL] ON", self)
        self.btn_master.setCheckable(True)
        self.btn_master.setChecked(self.settings.is_enabled)
        self.btn_master.setToolTip("Master Snap Toggle (F2)")
        self.btn_master.setFixedWidth(52)
        self.btn_master.clicked.connect(self._on_master_toggled)
        layout.addWidget(self.btn_master)

        sep = QFrame(self)
        sep.setFrameShape(QFrame.Shape.VLine)
        sep.setStyleSheet("color: #334155; margin: 2px 2px;")
        layout.addWidget(sep)

        # Individual Switches
        self.switches: Dict[str, QPushButton] = {}
        switch_defs = [
            ("snap_endpoints", "[FLAG] Pts", "Snap to Points and Endpoints"),
            ("snap_midpoints", "\u25b2 Mid", "Snap to Midpoints"),
            ("snap_centers", "\u25cf Center", "Snap to Centers / Centroids"),
            ("snap_intersections", "[X] Int", "Snap to Intersections"),
            ("snap_perpendicular", "\u22a5 Perp", "Snap to Perpendicular"),
            ("snap_nearest", "\u223f Near", "Snap to Nearest Edge"),
            ("snap_grid", "\u25a6 Grid", "Snap to Grid Points"),
        ]

        for attr, text, tip in switch_defs:
            btn = QPushButton(text, self)
            btn.setCheckable(True)
            btn.setChecked(getattr(self.settings, attr, True))
            btn.setToolTip(tip)
            btn.setFixedHeight(22)
            btn.clicked.connect(lambda checked, a=attr: self._on_switch_toggled(a, checked))
            self.switches[attr] = btn
            layout.addWidget(btn)

        self._apply_button_styles()

    def _apply_button_styles(self) -> None:
        style_active = """
            QPushButton {
                background-color: #0284c7;
                color: #ffffff;
                border: 1px solid #38bdf8;
                border-radius: 3px;
                padding: 2px 6px;
                font-size: 10px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #0369a1;
            }
        """
        style_inactive = """
            QPushButton {
                background-color: #1e293b;
                color: #64748b;
                border: 1px solid #334155;
                border-radius: 3px;
                padding: 2px 6px;
                font-size: 10px;
            }
            QPushButton:hover {
                background-color: #334155;
                color: #e2e8f0;
            }
        """

        # Master button
        if self.settings.is_enabled:
            self.btn_master.setText("[ACCEL] ON")
            self.btn_master.setStyleSheet(style_active)
        else:
            self.btn_master.setText("[ACCEL] OFF")
            self.btn_master.setStyleSheet(style_inactive)

        # Child switches
        for attr, btn in self.switches.items():
            is_active = getattr(self.settings, attr, True) and self.settings.is_enabled
            btn.setStyleSheet(style_active if is_active else style_inactive)
            btn.setEnabled(self.settings.is_enabled)

    def _on_master_toggled(self) -> None:
        self.settings.is_enabled = self.btn_master.isChecked()
        self._apply_button_styles()
        self.snap_switches_changed.emit(self.settings)

    def _on_switch_toggled(self, attr: str, checked: bool) -> None:
        setattr(self.settings, attr, checked)
        self._apply_button_styles()
        self.snap_switches_changed.emit(self.settings)

    def set_master(self, enabled: bool) -> None:
        """Sets master snap state and refreshes button appearance."""
        self.settings.is_enabled = bool(enabled)
        self.btn_master.setChecked(self.settings.is_enabled)
        self._apply_button_styles()
        self.snap_switches_changed.emit(self.settings)

    def sync_with_settings(self) -> None:
        """Refreshes button states from underlying settings object."""
        self.btn_master.setChecked(self.settings.is_enabled)
        for attr, btn in self.switches.items():
            btn.setChecked(getattr(self.settings, attr, True))
        self._apply_button_styles()

    def toggle_master(self) -> bool:
        """Toggles master snap (F2 parity)."""
        self.settings.is_enabled = not self.settings.is_enabled
        self.btn_master.setChecked(self.settings.is_enabled)
        self._apply_button_styles()
        self.snap_switches_changed.emit(self.settings)
        return self.settings.is_enabled
