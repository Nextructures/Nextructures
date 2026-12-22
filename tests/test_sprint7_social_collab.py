"""
test_sprint7_social_collab.py

Unit tests for Element Lock Manager, Social Activity Wall 3D Snapshots, and 3D Avatar Micro-Animation.
"""

import sys
import pytest
from PySide6.QtWidgets import QApplication
from core.lock_manager import ElementLockManager
from gui.dialogs.snapshot_dialog import Snapshot3DDialog

@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    yield app

def test_element_lock_manager():
    mgr = ElementLockManager()
    assert mgr.lock_element(1, "Column C1", "eng_01", "Alex Mercer", "#0284c7") == True
    assert mgr.is_locked(1) == True
    assert mgr.is_locked(2) == False

    info = mgr.get_lock_info(1)
    assert info is not None
    assert info.locked_by_name == "Alex Mercer"

    assert mgr.release_element(1) == True
    assert mgr.is_locked(1) == False

def test_snapshot_3d_dialog(qapp):
    dlg = Snapshot3DDialog("Portal Frame Roof Beam B2")
    assert dlg.windowTitle() == "3D Model Snapshot Inspection"
    assert dlg.model_name == "Portal Frame Roof Beam B2"
