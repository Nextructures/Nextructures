import pytest
from PySide6.QtWidgets import QApplication
import sys

from core.hotkey_manager import HotkeyManager, DEFAULT_TEKLA_HOTKEYS
from gui.dialogs.quick_launch_dialog import QuickLaunchDialog
from gui.dialogs.hotkey_settings_dialog import HotkeySettingsDialog
from gui.main_window import MainWindow

app = QApplication.instance() or QApplication(sys.argv)

def test_hotkey_manager():
    mgr = HotkeyManager(config_path="./demo_output/test_hotkeys.json")
    assert mgr.get_shortcut("Toggle 2D/3D View") == "Ctrl+P"
    mgr.set_shortcut("Toggle 2D/3D View", "F2")
    assert mgr.get_shortcut("Toggle 2D/3D View") == "F2"
    mgr.reset_to_defaults()
    assert mgr.get_shortcut("Toggle 2D/3D View") == "Ctrl+P"

def test_quick_launch_dialog():
    executed = []
    cmds = {"Test Command": lambda: executed.append(True)}
    dlg = QuickLaunchDialog(commands_map=cmds)
    assert dlg.cmd_list.count() == 1
    dlg._execute_item(dlg.cmd_list.item(0))
    assert len(executed) == 1
    dlg.close()

def test_hotkey_settings_dialog():
    mgr = HotkeyManager(config_path="./demo_output/test_hotkeys2.json")
    dlg = HotkeySettingsDialog(hotkey_mgr=mgr)
    assert dlg.table.rowCount() >= 10
    dlg.close()

def test_main_window_hotkey_actions():
    win = MainWindow()
    win.show()
    assert hasattr(win, 'hotkey_mgr')
    win._set_render_mode("WIREFRAME")
    win._set_render_mode("SOLID")
    win.close()
