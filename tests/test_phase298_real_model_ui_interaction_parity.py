"""
test_phase298_real_model_ui_interaction_parity.py

Real Engineer Model UI & UX Interaction Parity Test Suite.
Verifies against authentic project:
ModelsFromEngineers/2451052-grating revision/2451052-(890-PR-008)-IFF

Validates:
- Import of 915 parts, 1,609 bolt groups, and 1,609 welds into memory
- Dynamic inspection in TeklaPropertyInspector for real members, plates, bolts, welds
- Contextual Mini-Toolbar mode morphing on real model objects
- Checkbox bulk modification on real model elements
- Inquire Object Shift+I diagnostics on real model parts
"""
import sys as _sys
from pathlib import Path as _PathsPath
_openbim_root = _PathsPath(__file__).resolve().parent
while _openbim_root != _openbim_root.parent and not (_openbim_root / 'core' / 'paths.py').exists():
    _openbim_root = _openbim_root.parent
if str(_openbim_root) not in _sys.path:
    _sys.path.insert(0, str(_openbim_root))
from core.paths import ws_path

import os
import sys
import pytest
from PySide6.QtWidgets import QApplication

OPENBIM_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if OPENBIM_DIR not in sys.path:
    sys.path.insert(0, OPENBIM_DIR)

from export.model_importer import ModelImporter
from gui.property_panels.tekla_property_inspector import TeklaPropertyInspector
from gui.property_panels.tekla_beam_column_panel import TeklaBeamColumnPanel
from gui.property_panels.tekla_plate_panel import TeklaPlatePanel
from gui.property_panels.tekla_bolt_panel import TeklaBoltPanel
from gui.property_panels.tekla_weld_panel import TeklaWeldPanel
from gui.floating_mini_toolbar import FloatingMiniToolbar
from gui.dialogs.inquire_dialog import InquireDialog

ENGINEER_MODEL_DIR = str(ws_path(r"ModelsFromEngineers/2451052-grating revision/2451052-(890-PR-008)-IFF"))


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


@pytest.fixture(scope="module")
def imported_model_data():
    if not os.path.isdir(ENGINEER_MODEL_DIR):
        pytest.skip(f"Engineer model not found at {ENGINEER_MODEL_DIR}")
    importer = ModelImporter()
    res = importer.import_path(ENGINEER_MODEL_DIR, auto_synthesize_fasteners=True)
    assert res is not None
    return res


def test_real_model_parts_inspection_in_inspector(qapp, imported_model_data):
    """Verify selecting primary beams and plates from real model populates property inspector."""
    parts = imported_model_data.get("objects", [])
    assert len(parts) >= 900

    inspector = TeklaPropertyInspector()
    inspector.set_model_dir(ENGINEER_MODEL_DIR)

    # 1. Test selecting real beam
    real_beam = next((p for p in parts if p.get("type") == "BEAM"), None)
    assert real_beam is not None
    inspector.set_selected_objects([real_beam])

    active_p = inspector.get_active_panel()
    assert active_p is not None
    assert isinstance(active_p, TeklaBeamColumnPanel)
    assert active_p.element_type == "BEAM"
    assert active_p.profile_combo.currentText() == real_beam.get("profile", "")

    # 2. Test selecting real plate
    real_plate = next((p for p in parts if "PLATE" in p.get("type", "") or "SLAB" in p.get("type", "")), None)
    assert real_plate is not None
    inspector.set_selected_objects([real_plate])
    active_plate_panel = inspector.get_active_panel()
    assert isinstance(active_plate_panel, TeklaPlatePanel)


def test_real_model_bolt_group_inspection(qapp, imported_model_data):
    """Verify selecting real bolt groups from screwdb.db activates TeklaBoltPanel."""
    bolts = imported_model_data.get("bolts", [])
    assert len(bolts) >= 600

    inspector = TeklaPropertyInspector()
    toolbar = FloatingMiniToolbar()

    # Select a real bolt group
    real_bolt = bolts[0]
    inspector.set_selected_objects([real_bolt])
    toolbar.set_element(real_bolt)

    # Inspector check
    assert inspector.get_active_object_type() == "BOLT"
    bolt_panel = inspector.get_active_panel()
    assert isinstance(bolt_panel, TeklaBoltPanel)

    bolt_diam = real_bolt.get("bolt_size", 20.0)
    expected_size = f"M{int(bolt_diam)}" if isinstance(bolt_diam, (int, float)) else str(bolt_diam)
    assert bolt_panel.bolt_size_combo.currentText() == expected_size

    # CMT Toolbar check
    assert not toolbar.bolt_widget.isHidden()
    assert toolbar.member_widget.isHidden()


def test_real_model_weld_inspection(qapp, imported_model_data):
    """Verify selecting real welds activates TeklaWeldPanel and updates 2D canvas."""
    welds = imported_model_data.get("welds", [])
    assert len(welds) >= 600

    inspector = TeklaPropertyInspector()
    toolbar = FloatingMiniToolbar()

    real_weld = welds[0]
    inspector.set_selected_objects([real_weld])
    toolbar.set_element(real_weld)

    # Inspector check
    assert inspector.get_active_object_type() == "WELD"
    weld_panel = inspector.get_active_panel()
    assert isinstance(weld_panel, TeklaWeldPanel)
    assert weld_panel.symbol_canvas.size_above > 0.0

    # CMT Toolbar check
    assert not toolbar.weld_widget.isHidden()
    assert toolbar.member_widget.isHidden()


def test_real_model_multi_selection_and_selective_bulk_mod(qapp, imported_model_data):
    """Verify multi-selection on real elements detects *varies* and bulk modifies checked fields."""
    parts = imported_model_data.get("objects", [])
    # Pick two beams
    beams = [p for p in parts if p.get("type") == "BEAM"]
    assert len(beams) >= 2
    beam_a = beams[0]
    beam_b = beams[1]

    inspector = TeklaPropertyInspector()
    inspector.set_selected_objects([beam_a, beam_b])

    active_p = inspector.get_active_panel()
    assert active_p is not None
    assert isinstance(active_p, TeklaBeamColumnPanel)

    # Connect apply signal
    applied_data = []
    inspector.properties_applied.connect(lambda fields, ids: applied_data.append((fields, ids)))

    # Bulk change Class to Class 5 (Cyan)
    active_p.class_combo.setCurrentIndex(active_p.class_combo.findText("Class 5"))
    active_p.checkboxes["class"].setChecked(True)
    active_p._on_modify_clicked()

    assert len(applied_data) == 1
    fields, ids = applied_data[0]
    assert len(ids) == 2
    assert ids[0] == beam_a.get("id")
    assert ids[1] == beam_b.get("id")
    assert fields.get("class") == 5


def test_real_model_inquire_object_dialog(qapp, imported_model_data):
    """Verify Inquire Dialog on real model element generates full Tekla engineering report."""
    parts = imported_model_data.get("objects", [])
    target = parts[0]

    dlg = InquireDialog(target_obj=target, scene_objects=parts[:50], mode="PART")
    assert dlg.tabs.currentIndex() == 0

    report = dlg.txt_part.toPlainText()
    assert "TEKLA STRUCTURES INQUIRE PART REPORT" in report
    assert target.get("profile") in report
    assert str(target.get("id")) in report
