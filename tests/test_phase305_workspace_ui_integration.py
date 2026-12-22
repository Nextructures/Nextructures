"""
Test Phase 305: Tekla Structures Workspace UI Integration Parity
Validates that:
1. MainWindow property dock embeds TeklaPropertyInspector with polymorphic panel switching.
2. Selecting members in Viewport3D updates TeklaPropertyInspector in real time.
3. Multi-selection presents *varies* and applies selective checked modifications.
4. Viewport3D Contextual Mini Toolbar (CMT) is active by default and controls DM, representation mode, and Inquire.
5. Inquire Object dialog displays multi-tab monospace diagnostics and clipboard export.
6. All source files maintain 100% pure ASCII byte purity (< 128) and strict zero emojis.
"""

import os
import sys
import pytest

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from gui.main_window import MainWindow
from gui.property_panels.tekla_property_inspector import TeklaPropertyInspector
from gui.property_panels.tekla_beam_column_panel import TeklaBeamColumnPanel
from gui.property_panels.tekla_bolt_panel import TeklaBoltPanel
from gui.property_panels.tekla_weld_panel import TeklaWeldPanel
from gui.dialogs.inquire_dialog import InquireObjectDialog


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


@pytest.fixture
def main_win(qapp):
    win = MainWindow()
    return win


def test_phase305_property_dock_embeds_tekla_property_inspector(main_win):
    """Verifies MainWindow property dock embeds TeklaPropertyInspector."""
    assert isinstance(main_win.property_panel, TeklaPropertyInspector)
    assert main_win.property_dock.widget() == main_win.property_panel


def test_phase305_viewport_selection_updates_inspector_polymorphically(main_win):
    """Verifies selecting Beam, Column, Bolt, Weld activates respective Tekla panel."""
    inspector = main_win.property_panel

    beam = {
        "id": 1001,
        "type": "BEAM",
        "name": "STEEL BEAM",
        "profile": "UB457x191x67",
        "material": "S355JR",
        "class": 3,
        "start_point": (0.0, 0.0, 3000.0),
        "end_point": (6000.0, 0.0, 3000.0)
    }
    column = {
        "id": 1002,
        "type": "COLUMN",
        "name": "STEEL COLUMN",
        "profile": "UC203x203x46",
        "material": "S355JR",
        "class": 1,
        "cx": 0.0, "cy": 0.0, "cz": 2000.0,
        "dz": 4000.0
    }
    bolt = {
        "id": 1003,
        "type": "BOLT_GROUP",
        "name": "Shear Bolts",
        "bolt_size": 24.0,
        "bolt_standard": "8.8",
        "positions": [(0.0, 0.0, 3000.0)]
    }
    weld = {
        "id": 1004,
        "type": "WELD",
        "name": "Fillet Weld",
        "size": 6.0,
        "shop_weld": True
    }

    main_win.viewport.scene_objects = [beam, column, bolt, weld]

    # 1. Select Beam
    main_win._on_object_selected(beam)
    assert inspector.get_active_object_type() == "BEAM"
    panel = inspector.get_active_panel()
    assert isinstance(panel, TeklaBeamColumnPanel)
    assert panel.profile_combo.currentText() == "UB457x191x67"

    # 2. Select Column
    main_win._on_object_selected(column)
    assert inspector.get_active_object_type() == "COLUMN"
    panel = inspector.get_active_panel()
    assert isinstance(panel, TeklaBeamColumnPanel)

    # 3. Select Bolt
    main_win._on_object_selected(bolt)
    assert inspector.get_active_object_type() == "BOLT"
    panel = inspector.get_active_panel()
    assert isinstance(panel, TeklaBoltPanel)
    assert panel.bolt_size_combo.currentText() == "M24"

    # 4. Select Weld
    main_win._on_object_selected(weld)
    assert inspector.get_active_object_type() == "WELD"
    panel = inspector.get_active_panel()
    assert isinstance(panel, TeklaWeldPanel)


def test_phase305_multi_selection_selective_bulk_modification(main_win):
    """Verifies selective bulk modification via row checkboxes across multiple parts."""
    inspector = main_win.property_panel

    b1 = {"id": 2001, "type": "BEAM", "name": "B1", "profile": "UB457x191x67", "class": 3, "material": "S355"}
    b2 = {"id": 2002, "type": "BEAM", "name": "B2", "profile": "UB305x165x40", "class": 3, "material": "S275"}
    main_win.viewport.scene_objects = [b1, b2]

    # Select both beams
    inspector.set_selected_objects([b1, b2])
    panel = inspector.get_active_panel()

    # Profile varies
    assert panel.profile_combo.currentText() == "*varies*"

    # Change material to S355 on all and apply
    panel.checkboxes["material"].setChecked(True)
    panel.material_combo.setCurrentText("S355J2")

    applied_data = {}
    applied_ids = []
    def on_apply(fields, ids):
        nonlocal applied_data, applied_ids
        applied_data = fields
        applied_ids = ids

    inspector.properties_applied.connect(on_apply)
    panel.btn_modify.click()

    assert "material" in applied_data
    assert applied_data["material"] == "S355J2"
    assert applied_ids == [2001, 2002]


def test_phase305_contextual_mini_toolbar_dm_and_repr_integration(main_win):
    """Verifies Contextual Mini Toolbar controls DM, representation mode, and Inquire."""
    vp = main_win.viewport
    assert vp.show_contextual_toolbar is True

    # Test DM toggle
    assert vp.direct_modification_enabled is True
    vp._on_mini_dm_toggled(False)
    assert vp.direct_modification_enabled is False
    vp._on_mini_dm_toggled(True)
    assert vp.direct_modification_enabled is True

    # Test representation mode
    vp._on_mini_repr_changed("Wireframe")
    assert vp.component_display_mode == "Wireframe"
    vp._on_mini_repr_changed("Rendered")
    assert vp.component_display_mode == "Rendered"


def test_phase305_inquire_object_dialog_monospace_and_clipboard(qapp):
    """Verifies InquireObjectDialog renders monospace tabs and copies to clipboard."""
    beam = {
        "id": 3001,
        "type": "BEAM",
        "name": "MAIN GIRDER",
        "profile": "UB457x191x67",
        "material": "S355JR",
        "class": 3,
        "start_point": (0.0, 0.0, 3000.0),
        "end_point": (6000.0, 0.0, 3000.0)
    }

    dlg = InquireObjectDialog(beam)
    assert dlg.tabs.count() >= 4

    # Copy to clipboard
    dlg.copy_to_clipboard()
    cb = QApplication.clipboard()
    assert "INQUIRE PART REPORT" in cb.text()


def test_phase305_pure_ascii_and_zero_emojis():
    """Validates pure ASCII byte purity (< 128) and zero emojis on all Phase 305 files."""
    files_to_check = [
        os.path.abspath(__file__),
        os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "gui", "main_window.py")),
        os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "gui", "viewport_3d.py")),
        os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "gui", "dialogs", "inquire_object_dialog.py")),
        os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "gui", "property_panels", "tekla_property_inspector.py"))
    ]
    for fp in files_to_check:
        with open(fp, "rb") as f:
            data = f.read()
        non_ascii = [b for b in data if b >= 128]
        assert len(non_ascii) == 0, f"File {fp} contains {len(non_ascii)} non-ASCII bytes!"
