"""
test_sprint6_wizards_opengl.py

Unit tests for Connection Wizard, Rebar Detailing Dialog, and OpenGL Viewport module.
"""

import sys
import pytest
from PySide6.QtWidgets import QApplication, QWidget

@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    yield app

def test_connection_wizard_data(qapp):
    from gui.dialogs.connection_wizard import ConnectionWizardDialog
    dlg = ConnectionWizardDialog()
    data = dlg.get_connection_data()
    assert "type" in data
    assert "plate_thickness_mm" in data
    assert "bolt_diameter" in data

def test_rebar_dialog_data(qapp):
    from gui.dialogs.rebar_dialog import RebarDialog
    dlg = RebarDialog()
    data = dlg.get_rebar_data()
    assert "main_rebar_size" in data
    assert "stirrup_size" in data
    assert "bbs_summary" in data or "bbs_table" in data or "concrete_cover_mm" in data

def test_opengl_viewport_instantiation(qapp):
    from gui.opengl_viewport import OpenGLViewport3D, HAS_OPENGL
    vp = OpenGLViewport3D()
    assert isinstance(vp, QWidget)
    assert isinstance(HAS_OPENGL, bool)
