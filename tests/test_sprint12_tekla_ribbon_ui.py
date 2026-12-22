import pytest
from PySide6.QtWidgets import QApplication, QToolButton
import sys

from gui.theme_manager import ThemeManager
from gui.main_window import MainWindow

app = QApplication.instance() or QApplication(sys.argv)

def test_theme_manager():
    tm = ThemeManager()
    assert tm.active_mode == "light"
    light_css = tm.get_stylesheet()
    assert "QMainWindow" in light_css

    mode = tm.toggle_theme()
    assert mode == "dark"
    dark_css = tm.get_stylesheet()
    assert "QMainWindow" in dark_css

def test_main_window_ribbon():
    win = MainWindow()
    assert win.ribbon_tabs.count() >= 5
    assert win.ribbon_tabs.tabText(0) == "STEEL"
    assert win.ribbon_tabs.tabText(1) == "CONCRETE"
    assert win.ribbon_tabs.tabText(2) == "EDIT"
    assert win.ribbon_tabs.tabText(3) == "MANAGE"
    assert win.ribbon_tabs.tabText(4) == "DRAWINGS & REPORTS"

    # Test split dropdown buttons existence
    steel_tab = win.ribbon_tabs.widget(0)
    buttons = steel_tab.findChildren(QToolButton)
    assert len(buttons) >= 4
    col_btn = buttons[0]
    assert col_btn.menu() is not None
    actions = col_btn.menu().actions()
    assert len(actions) >= 3
    assert "Steel Column" in actions[0].text()

    win.close()
