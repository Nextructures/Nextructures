"""
test_phase295_elements_ui_panels_parity.py

Comprehensive Parity Test Suite for Tekla Structures 2022+ Element Property Panels.
Covers:
- Base panel checkbox bulk-modification and preset serialization
- Column and Beam panel position/elevation math
- Bolt panel specifications, hole tolerances, and array geometry
- Weld panel dual-side AWS/ISO parameters and 2D symbol canvas
- Plate and Polybeam panel vertices and chamfers
- Master Property Inspector dynamic mode switching and multi-selection
"""

import sys
import os
import pytest
from PySide6.QtWidgets import QApplication

# Ensure OpenBIM is in sys.path
OPENBIM_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if OPENBIM_DIR not in sys.path:
    sys.path.insert(0, OPENBIM_DIR)

from gui.property_panels.tekla_element_panel_base import TeklaElementPanelBase, TEKLA_CLASS_COLORS
from gui.property_panels.tekla_beam_column_panel import TeklaBeamColumnPanel
from gui.property_panels.tekla_bolt_panel import TeklaBoltPanel
from gui.property_panels.tekla_weld_panel import TeklaWeldPanel
from gui.property_panels.tekla_plate_panel import TeklaPlatePanel
from gui.property_panels.tekla_polybeam_panel import TeklaPolybeamPanel
from gui.property_panels.tekla_property_inspector import TeklaPropertyInspector


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_tekla_class_palette_and_base_panel(qapp, tmp_path):
    """Verify standard Tekla class colors and checkbox-driven bulk modification engine."""
    assert 1 in TEKLA_CLASS_COLORS
    assert 14 in TEKLA_CLASS_COLORS
    assert 99 in TEKLA_CLASS_COLORS
    assert TEKLA_CLASS_COLORS[1] == "#a0a0a0"
    assert TEKLA_CLASS_COLORS[2] == "#ff3333"

    panel = TeklaElementPanelBase("Test Base")
    panel.model_dir = str(tmp_path)

    # Check initially empty
    assert len(panel.get_checked_properties()) == 0

    # Simulate loaded properties
    test_data = {"name": "TEST_BEAM", "profile": "UB305x165x40"}
    panel.load_from_dict(test_data)
    assert panel.status_label.text() == "Loaded"

    # Select all / Clear all
    panel.set_all_checkboxes(True)
    for chk in panel.checkboxes.values():
        assert chk.isChecked()

    panel.set_all_checkboxes(False)
    for chk in panel.checkboxes.values():
        assert not chk.isChecked()


def test_tekla_beam_and_column_panels(qapp):
    """Verify Column and Beam panel differentiation, elevations, and end offsets."""
    # Beam
    beam_panel = TeklaBeamColumnPanel(element_type="BEAM")
    assert beam_panel.element_type == "BEAM"
    assert "on_plane" in beam_panel.checkboxes
    assert "start_offsets" in beam_panel.checkboxes
    assert "end_offsets" in beam_panel.checkboxes
    assert "curved_beam" in beam_panel.checkboxes

    beam_data = {
        "name": "MAIN_BEAM",
        "profile": "UB457x191x67",
        "material": "S355JR",
        "finish": "GALV",
    }
    beam_panel.load_from_dict(beam_data)
    assert beam_panel.name_edit.text() == "MAIN_BEAM"
    assert beam_panel.profile_combo.currentText() == "UB457x191x67"

    # Column
    col_panel = TeklaBeamColumnPanel(element_type="COLUMN")
    assert col_panel.element_type == "COLUMN"
    assert "bottom_level" in col_panel.checkboxes
    assert "top_level" in col_panel.checkboxes
    assert "pos_vertical" in col_panel.checkboxes

    col_data = {
        "name": "COLUMN_C1",
        "profile": "UC254x254x73",
        "bottom_level": 0.0,
        "top_level": 4500.0,
    }
    col_panel.load_from_dict(col_data)
    assert col_panel.name_edit.text() == "COLUMN_C1"
    assert col_panel.top_level_spin.value() == 4500.0


def test_tekla_bolt_panel(qapp):
    """Verify Bolt Group panel parameters, tolerances, spacing, and hardware."""
    bolt_panel = TeklaBoltPanel()
    assert "bolt_size" in bolt_panel.checkboxes
    assert "bolt_standard" in bolt_panel.checkboxes
    assert "tolerance" in bolt_panel.checkboxes
    assert "dist_x" in bolt_panel.checkboxes
    assert "dist_y" in bolt_panel.checkboxes
    assert "washers" in bolt_panel.checkboxes
    assert "nuts" in bolt_panel.checkboxes

    # Populate bolt data
    bolt_data = {
        "bolt_size": "M24",
        "bolt_standard": "10.9",
        "tolerance": 3.0,
        "dist_x": "2*70 100 2*70",
        "dist_y": "100 100",
        "thread_in_material": False,
    }
    bolt_panel.load_from_dict(bolt_data)
    assert bolt_panel.bolt_size_combo.currentText() == "M24"
    assert bolt_panel.bolt_std_combo.currentText() == "10.9"
    assert bolt_panel.tolerance_spin.value() == 3.0
    assert bolt_panel.dist_x_edit.text() == "2*70 100 2*70"
    assert not bolt_panel.thread_in_mat_chk.isChecked()

    # Check selective modification
    bolt_panel.checkboxes["bolt_size"].setChecked(True)
    checked_props = bolt_panel.get_checked_properties()
    assert "bolt_size" in checked_props
    assert checked_props["bolt_size"] == "M24"
    assert "bolt_standard" not in checked_props  # Unchecked should not be returned


def test_tekla_weld_panel_and_symbol_canvas(qapp):
    """Verify Weld panel dual-side specifications and 2D canvas synchronization."""
    weld_panel = TeklaWeldPanel()
    assert "size_above" in weld_panel.checkboxes
    assert "type_above" in weld_panel.checkboxes
    assert "size_below" in weld_panel.checkboxes
    assert "all_around" in weld_panel.checkboxes
    assert "is_shop_weld" in weld_panel.checkboxes

    weld_data = {
        "size_above": 8.0,
        "type_above": "Fillet",
        "size_below": 6.0,
        "type_below": "Fillet",
        "all_around": True,
        "is_shop_weld": False,
    }
    weld_panel.load_from_dict(weld_data)
    assert weld_panel.size_above_spin.value() == 8.0
    assert weld_panel.chk_all_around.isChecked()
    assert not weld_panel.chk_workshop.isChecked()

    # Verify canvas sync
    weld_panel._sync_canvas()
    canvas = weld_panel.symbol_canvas
    assert canvas.size_above == 8.0
    assert canvas.size_below == 6.0
    assert canvas.is_all_around is True
    assert canvas.is_shop_weld is False


def test_tekla_plate_and_polybeam_panels(qapp):
    """Verify Contour Plate and Polybeam panel vertices and numbering."""
    plate_panel = TeklaPlatePanel()
    assert "profile" in plate_panel.checkboxes
    assert "at_depth" in plate_panel.checkboxes
    assert plate_panel.vertices_table.rowCount() == 4
    plate_panel._add_vertex_row()
    assert plate_panel.vertices_table.rowCount() == 5

    poly_panel = TeklaPolybeamPanel()
    assert "profile" in poly_panel.checkboxes
    assert "on_plane" in poly_panel.checkboxes
    assert poly_panel.points_table.rowCount() == 3
    poly_panel._add_point_row()
    assert poly_panel.points_table.rowCount() == 4


def test_tekla_property_inspector_polymorphic_switching(qapp):
    """Verify dynamic mode switching and multi-selection merging in TeklaPropertyInspector."""
    inspector = TeklaPropertyInspector()

    # 1. No selection
    inspector.set_selected_objects([])
    assert inspector.lbl_selection.text() == "No Object Selected"
    assert inspector.get_active_panel() is None

    # 2. Select single Beam
    beam_obj = {"id": 101, "type": "BEAM", "name": "BEAM_B1", "profile": "UB406x178x54"}
    inspector.set_selected_objects([beam_obj])
    assert inspector.get_active_object_type() == "BEAM"
    active_p = inspector.get_active_panel()
    assert isinstance(active_p, TeklaBeamColumnPanel)
    assert active_p.element_type == "BEAM"
    assert active_p.name_edit.text() == "BEAM_B1"

    # 3. Select single Column
    col_obj = {"id": 102, "type": "COLUMN", "name": "COL_C1", "profile": "UC305x305x97"}
    inspector.set_selected_objects([col_obj])
    assert inspector.get_active_object_type() == "COLUMN"
    active_p = inspector.get_active_panel()
    assert isinstance(active_p, TeklaBeamColumnPanel)
    assert active_p.element_type == "COLUMN"

    # 4. Select Bolt Group
    bolt_obj = {"id": 201, "type": "BOLT_GROUP", "bolt_size": "M20", "bolt_standard": "8.8"}
    inspector.set_selected_objects([bolt_obj])
    assert inspector.get_active_object_type() == "BOLT"
    assert isinstance(inspector.get_active_panel(), TeklaBoltPanel)

    # 5. Select Weld
    weld_obj = {"id": 301, "type": "WELD", "size_above": 6.0, "type_above": "Fillet"}
    inspector.set_selected_objects([weld_obj])
    assert inspector.get_active_object_type() == "WELD"
    assert isinstance(inspector.get_active_panel(), TeklaWeldPanel)

    # 6. Multi-Selection of Beams with divergent profiles
    beam_a = {"id": 101, "type": "BEAM", "name": "BEAM", "profile": "IPE200", "material": "S355JR"}
    beam_b = {"id": 102, "type": "BEAM", "name": "BEAM", "profile": "IPE300", "material": "S355JR"}
    inspector.set_selected_objects([beam_a, beam_b])
    assert "2 objects selected" in inspector.lbl_selection.text()
    active_p = inspector.get_active_panel()
    assert isinstance(active_p, TeklaBeamColumnPanel)
    # Profile should vary
    assert "profile" in active_p._varies_keys
    # Material should match
    assert active_p.material_combo.currentText() == "S355JR"

    # 7. Test Checkbox Bulk Modification Apply Signal
    applied_events = []
    inspector.properties_applied.connect(lambda fields, ids: applied_events.append((fields, ids)))

    # User checks material checkbox and clicks Modify
    active_p.checkboxes["material"].setChecked(True)
    active_p._on_modify_clicked()

    assert len(applied_events) == 1
    fields, ids = applied_events[0]
    assert ids == [101, 102]
    assert "material" in fields
    assert fields["material"] == "S355JR"
    assert "profile" not in fields  # Unchecked property was not overwritten!
