"""
gui/sliding_side_pane.py

Tekla Structures 2022 Style Animated Sliding Side Pane Drawer.
Smoothly slides out from the right side of the canvas (0px <-> 340px)
between the Viewport workspace and RightSideIconStrip.

Features:
- Animated width transition (QPropertyAnimation on maximumWidth) with OutCubic easing.
- Header with vector icon, panel title, Pin (toggle) button, and Close (x) button.
- QStackedWidget hosting panel content (Properties, Applications & Components, Model Tree, Organizer, Model Sharing).
- Support for Pinned (resizes viewport) and Unpinned / Auto-Hide modes.
- Light and Dark mode styling synchronized with application theme.
"""

from typing import Optional, Dict, Any, Tuple
from PySide6.QtWidgets import (
    QFrame, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QToolButton,
    QStackedWidget, QSizePolicy
)
from PySide6.QtCore import Qt, Signal, QPropertyAnimation, QEasingCurve, QTimer, QSize
from PySide6.QtGui import QFont, QIcon, QColor
from gui.ribbon_icons import RibbonIconPainter


class TeklaSlidingSidePane(QFrame):
    """
    Animated sliding drawer panel for Tekla Structures UI parity.
    Docked directly to the left of RightSideIconStrip.
    """
    panel_opened = Signal(str)
    panel_closed = Signal(str)
    pin_toggled = Signal(bool)

    DEFAULT_WIDTH = 340

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setObjectName("TeklaSlidingSidePane")
        self.setFrameShape(QFrame.NoFrame)

        self.target_width = self.DEFAULT_WIDTH
        self.is_pinned: bool = True
        self.current_panel_id: Optional[str] = None
        self._panel_registry: Dict[str, Tuple[int, str, str, QWidget]] = {}

        # Initial collapsed state: 0 width
        self.setMinimumWidth(0)
        self.setMaximumWidth(0)

        # Main Layout
        self.layout_main = QVBoxLayout(self)
        self.layout_main.setContentsMargins(0, 0, 0, 0)
        self.layout_main.setSpacing(0)

        # --- Header Bar ---
        self.header_bar = QFrame(self)
        self.header_bar.setObjectName("SidePaneHeader")
        self.header_bar.setFixedHeight(34)

        self.header_layout = QHBoxLayout(self.header_bar)
        self.header_layout.setContentsMargins(8, 2, 6, 2)
        self.header_layout.setSpacing(6)

        self.lbl_icon = QLabel(self.header_bar)
        self.lbl_icon.setFixedSize(18, 18)

        self.lbl_title = QLabel("Properties", self.header_bar)
        self.lbl_title.setObjectName("SidePaneTitle")

        self.btn_pin = QToolButton(self.header_bar)
        self.btn_pin.setObjectName("btn_side_pane_pin")
        self.btn_pin.setText("\U0001f4cc")
        self.btn_pin.setToolTip("Pin Side Pane Open / Auto-Hide")
        self.btn_pin.setFixedSize(24, 24)
        self.btn_pin.setCheckable(True)
        self.btn_pin.setChecked(True)
        self.btn_pin.clicked.connect(self._toggle_pin)

        self.btn_close = QToolButton(self.header_bar)
        self.btn_close.setObjectName("btn_side_pane_close")
        self.btn_close.setText("[X]")
        self.btn_close.setToolTip("Close Side Pane (Esc)")
        self.btn_close.setFixedSize(24, 24)
        self.btn_close.clicked.connect(self.close_pane)

        self.header_layout.addWidget(self.lbl_icon)
        self.header_layout.addWidget(self.lbl_title, 1)
        self.header_layout.addWidget(self.btn_pin)
        self.header_layout.addWidget(self.btn_close)

        self.layout_main.addWidget(self.header_bar)

        # --- Stacked Widget Container ---
        self.stack = QStackedWidget(self)
        self.stack.setObjectName("SidePaneStack")
        self.layout_main.addWidget(self.stack, 1)

        # --- Width Slide Animation ---
        self._anim = QPropertyAnimation(self, b"maximumWidth", self)
        self._anim.setDuration(200)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)

        # Auto-hide timer for unpinned mode
        self._auto_hide_timer = QTimer(self)
        self._auto_hide_timer.setSingleShot(True)
        self._auto_hide_timer.setInterval(350)
        self._auto_hide_timer.timeout.connect(self._on_auto_hide_timeout)

        self.set_theme_mode("light")

    def register_panel(self, panel_id: str, title: str, widget: QWidget, icon_name: str = "") -> None:
        """Registers a panel widget into the sliding drawer stack."""
        idx = self.stack.addWidget(widget)
        self._panel_registry[panel_id] = (idx, title, icon_name, widget)

    def open_panel(self, panel_id: str) -> None:
        """Slides open the drawer and displays the requested panel."""
        if panel_id not in self._panel_registry:
            return

        idx, title, icon_name, widget = self._panel_registry[panel_id]
        self.lbl_title.setText(title)
        if icon_name:
            self.lbl_icon.setPixmap(RibbonIconPainter.get_icon(icon_name).pixmap(18, 18))
        else:
            self.lbl_icon.clear()

        self.stack.setCurrentIndex(idx)
        widget.show()
        old_id = self.current_panel_id
        self.current_panel_id = panel_id

        # Animate open if collapsed
        if self.maximumWidth() < 10:
            self._anim.stop()
            if hasattr(self, '_anim_slot') and self._anim_slot:
                try:
                    self._anim.finished.disconnect(self._anim_slot)
                except (RuntimeError, TypeError):
                    pass
                self._anim_slot = None

            self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
            self._anim.setStartValue(self.maximumWidth())
            self._anim.setEndValue(self.target_width)

            def on_opened():
                if self.is_pinned:
                    self.setMinimumWidth(260)
                self.panel_opened.emit(panel_id)

            self._anim_slot = on_opened
            self._anim.finished.connect(on_opened)
            self._anim.start()
        else:
            self.panel_opened.emit(panel_id)

    def close_pane(self) -> None:
        """Smoothly slides the drawer shut to 0px width."""
        if self.maximumWidth() <= 0 and self.current_panel_id is None:
            return

        closing_id = self.current_panel_id or ""
        self.current_panel_id = None
        self.setMinimumWidth(0)

        if closing_id in self._panel_registry:
            _, _, _, widget = self._panel_registry[closing_id]
            widget.hide()

        self._anim.stop()
        if hasattr(self, '_anim_slot') and self._anim_slot:
            try:
                self._anim.finished.disconnect(self._anim_slot)
            except (RuntimeError, TypeError):
                pass
            self._anim_slot = None

        self._anim.setEasingCurve(QEasingCurve.Type.InCubic)
        self._anim.setStartValue(self.maximumWidth())
        self._anim.setEndValue(0)

        def on_closed():
            self.panel_closed.emit(closing_id)

        self._anim_slot = on_closed
        self._anim.finished.connect(on_closed)
        self._anim.start()

    def toggle_panel(self, panel_id: str) -> None:
        """Toggles a panel: slides closed if currently active, opens/switches if not."""
        if self.is_pane_open() and self.current_panel_id == panel_id:
            self.close_pane()
        else:
            self.open_panel(panel_id)

    def is_pane_open(self) -> bool:
        """Returns True if the sliding pane is currently open or animating open."""
        return self.current_panel_id is not None

    def get_current_panel_id(self) -> Optional[str]:
        return self.current_panel_id

    def _toggle_pin(self) -> None:
        self.is_pinned = self.btn_pin.isChecked()
        if self.is_pinned:
            self.btn_pin.setToolTip("Side Pane Pinned Open (Click to unpin)")
            if self.is_pane_open():
                self.setMinimumWidth(260)
        else:
            self.btn_pin.setToolTip("Auto-Hide Mode Enabled (Click to pin)")
            self.setMinimumWidth(0)
        self.pin_toggled.emit(self.is_pinned)

    def _on_auto_hide_timeout(self) -> None:
        if not self.is_pinned and self.is_pane_open():
            self.close_pane()

    def enterEvent(self, event) -> None:
        super().enterEvent(event)
        self._auto_hide_timer.stop()

    def leaveEvent(self, event) -> None:
        super().leaveEvent(event)
        if not self.is_pinned and self.is_pane_open():
            self._auto_hide_timer.start()

    def set_theme_mode(self, mode: str = "light") -> None:
        """Applies theme stylesheet matching Tekla Structures UI."""
        is_light = (mode == "light")
        bg_pane = "#f8fafc" if is_light else "#0f172a"
        border_pane = "#cbd5e1" if is_light else "#334155"
        header_bg = "#e2e8f0" if is_light else "#1e293b"
        title_color = "#0f172a" if is_light else "#f8fafc"
        btn_hover = "rgba(0, 87, 168, 0.12)" if is_light else "rgba(6, 182, 212, 0.20)"
        btn_color = "#475569" if is_light else "#94a3b8"

        self.setStyleSheet(f"""
            QFrame#TeklaSlidingSidePane {{
                background-color: {bg_pane};
                border-left: 1px solid {border_pane};
                border-right: none;
            }}
            QFrame#SidePaneHeader {{
                background-color: {header_bg};
                border-bottom: 1px solid {border_pane};
            }}
            QLabel#SidePaneTitle {{
                color: {title_color};
                font-family: 'Segoe UI', sans-serif;
                font-size: 12px;
                font-weight: 700;
            }}
            QToolButton#btn_side_pane_pin, QToolButton#btn_side_pane_close {{
                background-color: transparent;
                color: {btn_color};
                border: 1px solid transparent;
                border-radius: 3px;
                font-size: 11px;
                font-weight: bold;
            }}
            QToolButton#btn_side_pane_pin:hover, QToolButton#btn_side_pane_close:hover {{
                background-color: {btn_hover};
                border: 1px solid {border_pane};
            }}
            QToolButton#btn_side_pane_pin:checked {{
                background-color: {btn_hover};
                border: 1px solid #0057a8;
                color: #0057a8;
            }}
        """)
