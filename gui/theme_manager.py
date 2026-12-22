import os
from typing import Dict, Any

class ThemeManager:
    """Manages active mode ("dark" or "light") and provides methods to style all widgets."""
    
    def __init__(self):
        self.active_mode = "light"

    def get_stylesheet(self) -> str:
        if self.active_mode == "dark":
            return self.get_dark_stylesheet()
        else:
            return self.get_light_stylesheet()

    def get_dark_stylesheet(self) -> str:
        return """
            QMainWindow {
                background-color: #0a0b0f;
                color: #e2e8f0;
                font-family: 'Segoe UI', sans-serif;
            }
            QMenuBar {
                background-color: #0e1017;
                color: #cbd5e1;
                font-family: 'Segoe UI', sans-serif;
                font-size: 13px;
                padding: 4px;
            }
            QMenuBar::item {
                padding: 8px 12px;
                background-color: transparent;
            }
            QMenuBar::item:selected {
                background-color: #06b6d4;
                color: #ffffff;
                border-radius: 4px;
            }
            QMenu {
                background-color: #12141a;
                color: #cbd5e1;
                border: 1px solid rgba(255, 255, 255, 0.12);
                border-radius: 6px;
                padding: 4px;
            }
            QMenu::item {
                padding: 6px 16px;
                border-radius: 4px;
                margin: 2px 4px;
            }
            QMenu::item:selected {
                background-color: #06b6d4;
                color: #ffffff;
            }
            QTabWidget::pane {
                border-top: 2px solid #06b6d4;
                background-color: #12141a;
            }
            QTabBar::tab {
                background-color: #0e1017;
                color: #94a3b8;
                padding: 6px 16px;
                font-weight: bold;
                font-size: 12px;
                border-top-left-radius: 6px;
                border-top-right-radius: 6px;
                margin-right: 2px;
            }
            QTabBar::tab:selected {
                background-color: #12141a;
                color: #00b4d8;
                border-bottom: 2px solid #00b4d8;
            }
            QDockWidget {
                color: #f8fafc;
                font-weight: 600;
                font-family: 'Segoe UI', sans-serif;
            }
            QDockWidget::title {
                background-color: #12141a;
                padding: 8px 12px;
                border-left: 3px solid #06b6d4;
                font-size: 12px;
                color: #e2e8f0;
            }
            QDockWidget > QWidget {
                background-color: #12141a;
                color: #e2e8f0;
            }
            QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox {
                background-color: #1e293b;
                color: #ffffff;
                border: 1px solid rgba(255,255,255,0.15);
                border-radius: 4px;
                padding: 4px;
            }
            QGroupBox {
                color: #06b6d4;
                font-weight: bold;
                border: 1px solid rgba(255,255,255,0.1);
                border-radius: 6px;
                margin-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
            QToolButton {
                background-color: transparent;
                color: #e2e8f0;
                border: 1px solid transparent;
                border-radius: 6px;
                font-family: 'Segoe UI', sans-serif;
                font-size: 11px;
                font-weight: 600;
                padding: 2px;
            }
            QToolButton:hover {
                background-color: rgba(6, 182, 212, 0.15);
                border: 1px solid #06b6d4;
                color: #ffffff;
            }
            QStatusBar {
                background-color: #0a0b0f;
                color: #64748b;
                border-top: 1px solid rgba(255, 255, 255, 0.06);
                font-size: 12px;
            }
        """

    def get_light_stylesheet(self) -> str:
        return """
            QMainWindow {
                background-color: #f1f5f9;
                color: #0f172a;
                font-family: 'Segoe UI', sans-serif;
            }
            QMenuBar {
                background-color: #e2e8f0;
                color: #0f172a;
                font-family: 'Segoe UI', sans-serif;
                font-size: 13px;
                padding: 4px;
                border-bottom: 1px solid #cbd5e1;
            }
            QMenuBar::item {
                padding: 8px 12px;
                background-color: transparent;
                color: #0f172a;
            }
            QMenuBar::item:selected {
                background-color: #0284c7;
                color: #ffffff;
                border-radius: 4px;
            }
            QMenu {
                background-color: #ffffff;
                color: #0f172a;
                border: 1px solid #cbd5e1;
                border-radius: 6px;
                padding: 4px 2px;
                font-family: 'Segoe UI', -apple-system, BlinkMacSystemFont, sans-serif;
                font-size: 12px;
            }
            QMenu::item {
                padding: 6px 24px 6px 14px;
                border-radius: 4px;
                margin: 1px 4px;
                color: #0f172a;
                font-weight: 500;
            }
            QMenu::item:selected {
                background-color: #0057a8;
                color: #ffffff;
            }
            QMenu::item:disabled {
                color: #94a3b8;
            }
            QMenu::separator {
                height: 1px;
                background-color: #e2e8f0;
                margin: 4px 6px;
            }
            QMenu::icon {
                padding-left: 6px;
            }
            QTabWidget::pane {
                border: 1px solid #cbd5e1;
                border-top: 2px solid #0284c7;
                background-color: #ffffff;
            }
            QTabBar::tab {
                background-color: #e2e8f0;
                color: #475569;
                padding: 6px 16px;
                font-weight: bold;
                font-size: 12px;
                border: 1px solid #cbd5e1;
                border-bottom: none;
                border-top-left-radius: 6px;
                border-top-right-radius: 6px;
                margin-right: 2px;
            }
            QTabBar::tab:selected {
                background-color: #ffffff;
                color: #0284c7;
                border-top: 2px solid #0284c7;
                font-weight: bold;
            }
            QDockWidget {
                color: #0f172a;
                font-weight: 600;
                font-family: 'Segoe UI', sans-serif;
            }
            QDockWidget::title {
                background-color: #e2e8f0;
                padding: 8px 12px;
                border-left: 3px solid #0284c7;
                font-size: 12px;
                color: #0f172a;
            }
            QDockWidget > QWidget {
                background-color: #ffffff;
                color: #0f172a;
            }
            QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox {
                background-color: #f8fafc;
                color: #0f172a;
                border: 1px solid #cbd5e1;
                border-radius: 4px;
                padding: 4px;
            }
            QGroupBox {
                color: #0284c7;
                font-weight: bold;
                border: 1px solid #cbd5e1;
                border-radius: 6px;
                margin-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
            QToolButton {
                background-color: transparent;
                color: #0f172a;
                border: 1px solid transparent;
                border-radius: 6px;
                font-family: 'Segoe UI', sans-serif;
                font-size: 11px;
                font-weight: 600;
                padding: 2px;
            }
            QToolButton:hover {
                background-color: rgba(2, 132, 199, 0.15);
                border: 1px solid #0284c7;
                color: #0284c7;
            }
            QStatusBar {
                background-color: #e2e8f0;
                color: #0f172a;
                border-top: 1px solid #cbd5e1;
                font-size: 12px;
            }
        """

    def apply_theme(self, widget: Any) -> None:
        """Applies the current active stylesheet to a specific widget or window."""
        if widget:
            widget.setStyleSheet(self.get_stylesheet())

    def toggle_theme(self, widget: Any = None) -> str:
        if self.active_mode == "dark":
            self.active_mode = "light"
        else:
            self.active_mode = "dark"
        if widget:
            self.apply_theme(widget)
        return self.active_mode
