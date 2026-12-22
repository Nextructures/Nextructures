import sys as _sys
from pathlib import Path as _PathsPath
_openbim_root = _PathsPath(__file__).resolve().parent
while _openbim_root != _openbim_root.parent and not (_openbim_root / 'core' / 'paths.py').exists():
    _openbim_root = _openbim_root.parent
if str(_openbim_root) not in _sys.path:
    _sys.path.insert(0, str(_openbim_root))
from core.paths import ws_path
import re
import sys

def modify_theme_manager():
    file_path = str(ws_path(r"OpenBIM/gui/theme_manager.py"))
    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read()

    # Task 2: Line 8 change active_mode
    content = content.replace('self.active_mode = "dark"', 'self.active_mode = "light"')

    # Task 2: Refine the light stylesheet colors
    # ribbon bg=#f5f6f8, active tab=#0057a8, viewport bg=#e8ebef→#d4dae3, grid lines=magenta #d946ef, work area=green #22c55e
    light_style = """
            QMainWindow {
                background-color: #f5f6f8;
                color: #0f172a;
                font-family: 'Segoe UI', sans-serif;
            }
            QMenuBar {
                background-color: #f5f6f8;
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
                background-color: #0057a8;
                color: #ffffff;
                border-radius: 4px;
            }
            QMenu {
                background-color: #ffffff;
                color: #0f172a;
                border: 1px solid #cbd5e1;
                border-radius: 6px;
                padding: 4px;
            }
            QMenu::item {
                padding: 6px 16px;
                border-radius: 4px;
                margin: 2px 4px;
                color: #0f172a;
            }
            QMenu::item:selected {
                background-color: #0057a8;
                color: #ffffff;
            }
            QTabWidget::pane {
                border: 1px solid #cbd5e1;
                border-top: 2px solid #0057a8;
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
                color: #0057a8;
                border-top: 2px solid #0057a8;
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
                border-left: 3px solid #0057a8;
                font-size: 12px;
                color: #0f172a;
            }
            QDockWidget > QWidget {
                background-color: #ffffff;
                color: #0f172a;
            }
            QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox {
                background-color: #ffffff;
                color: #0f172a;
                border: 1px solid #cbd5e1;
                border-radius: 4px;
                padding: 4px;
            }
            QGroupBox {
                color: #0057a8;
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
                background-color: rgba(0, 87, 168, 0.15);
                border: 1px solid #0057a8;
                color: #0057a8;
            }
            QStatusBar {
                background-color: #f5f6f8;
                color: #0f172a;
                border-top: 1px solid #cbd5e1;
                font-size: 12px;
            }
"""
    
    pattern = re.compile(r'def get_light_stylesheet\(self\) -> str:\n\s+return """(.*?)"""', re.DOTALL)
    content = pattern.sub(f'def get_light_stylesheet(self) -> str:\n        return """{light_style}"""', content)

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(content)

if __name__ == "__main__":
    modify_theme_manager()
