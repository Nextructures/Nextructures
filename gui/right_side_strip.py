"""
right_side_strip.py

Tekla Structures 2022 Style Vertical Right-Side Icon Strip.
Provides 1-click slide-out toggle for:
- Instructor / Help (?)
- Property Inspector (Properties)
- Reference Models
- Applications & Components Catalog (Ctrl+F)
- Custom Inquirer / Model Tree
- Trimble Connect / Collaboration
- Point Clouds
"""

from typing import Optional, Dict, Any
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QToolButton, QFrame, QSizePolicy
)
from PySide6.QtCore import Qt, Signal, QSize
from PySide6.QtGui import QFont, QColor, QPainter, QPen, QBrush, QIcon, QPixmap


class RightSideIconStrip(QWidget):
    """
    Vertical icon strip docked to the far right edge of the main window canvas.
    """
    panel_toggle_requested = Signal(str)

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setFixedWidth(36)
        self.layout_main = QVBoxLayout(self)
        self.layout_main.setContentsMargins(2, 4, 2, 4)
        self.layout_main.setSpacing(4)
        self.layout_main.setAlignment(Qt.AlignmentFlag.AlignTop)

        self._active_panel: Optional[str] = None
        self.buttons: Dict[str, QToolButton] = {}

        self._create_buttons()
        self.set_theme_mode("light")

    def _create_icon(self, glyph: str, bg_color: QColor = QColor("#0057a8")) -> QIcon:
        pix = QPixmap(28, 28)
        pix.fill(Qt.transparent)
        p = QPainter(pix)
        p.setRenderHint(QPainter.Antialiasing)
        p.setFont(QFont("Segoe UI Emoji", 12))
        p.drawText(pix.rect(), Qt.AlignmentFlag.AlignCenter, glyph)
        p.end()
        return QIcon(pix)

    def _create_tool_button(self, panel_id: str, tooltip: str, glyph: str = "") -> QToolButton:
        btn = QToolButton(self)
        from gui.ribbon_icons import RibbonIconPainter
        btn.setIcon(RibbonIconPainter.get_icon(panel_id))
        btn.setIconSize(QSize(24, 24))
        btn.setToolTip(tooltip)
        btn.setFixedSize(30, 30)
        btn.setCheckable(True)
        btn.clicked.connect(lambda: self._on_btn_clicked(panel_id))
        self.buttons[panel_id] = btn
        return btn

    def _create_buttons(self) -> None:
        # 1. Help / Instructor
        btn_help = self._create_tool_button("HELP", "Instructor / Help", "")
        self.layout_main.addWidget(btn_help)

        # 2. Properties
        btn_props = self._create_tool_button("PROPERTIES", "Property Inspector (Ctrl+2)", "")
        self.layout_main.addWidget(btn_props)

        # 3. Smart Organizer
        btn_org = self._create_tool_button("SMART_ORGANIZER", "Smart Model Organizer", "")
        self.layout_main.addWidget(btn_org)

        # 4. Reference Models
        btn_ref = self._create_tool_button("REF_MODELS", "Reference Models", "")
        self.layout_main.addWidget(btn_ref)

        # 5. Applications & Components
        btn_apps = self._create_tool_button("APPLICATIONS", "Applications & Components (Ctrl+F)", "")
        self.layout_main.addWidget(btn_apps)

        # 6. Custom Inquirer / Model Tree
        btn_inq = self._create_tool_button("MODEL_TREE", "Custom Inquirer / Model Tree (Ctrl+1)", "")
        self.layout_main.addWidget(btn_inq)

        # 7. Model Sharing & Team Collaboration
        btn_connect = self._create_tool_button("CONNECT", "Model Sharing & Collaboration", "")
        self.layout_main.addWidget(btn_connect)

        # 8. Point Clouds
        btn_clouds = self._create_tool_button("POINT_CLOUDS", "Point Clouds", "")
        self.layout_main.addWidget(btn_clouds)

        self.layout_main.addStretch()

    def _on_btn_clicked(self, panel_id: str) -> None:
        btn = self.buttons.get(panel_id)
        if btn:
            self.panel_toggle_requested.emit(panel_id)

    def set_active_panel(self, panel_id: Optional[str], active: bool) -> None:
        if panel_id in self.buttons:
            self.buttons[panel_id].setChecked(active)

    def set_theme_mode(self, mode: str = "light") -> None:
        is_light = (mode == "light")
        bg_color = "#f5f6f8" if is_light else "#0e1017"
        border_color = "#cbd5e1" if is_light else "#334155"
        btn_hover = "rgba(0, 87, 168, 0.12)" if is_light else "rgba(6, 182, 212, 0.15)"
        btn_checked_border = "#0057a8" if is_light else "#06b6d4"

        self.setStyleSheet(f"""
            RightSideIconStrip {{
                background-color: {bg_color};
                border-left: 1px solid {border_color};
            }}
            QToolButton {{
                background-color: transparent;
                border: 1px solid transparent;
                border-radius: 3px;
                padding: 1px;
            }}
            QToolButton:hover {{
                background-color: {btn_hover};
                border: 1px solid {btn_checked_border};
            }}
            QToolButton:checked {{
                background-color: {btn_hover};
                border-left: 3px solid {btn_checked_border};
                border-top: 1px solid {btn_checked_border};
                border-right: 1px solid {btn_checked_border};
                border-bottom: 1px solid {btn_checked_border};
            }}
        """)
