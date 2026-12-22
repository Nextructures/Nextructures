"""
tests/test_phase71_drawing_templates_batch.py

Comprehensive Automated Test Suite for Phase 71:
Drawing Template System (.tpl), Master Drawing Cloning Engine, and 1-Click Multi-Drawing Batch Creation.

Verifies:
1. DrawingTemplate data structure, JSON serialization, and .tpl disk persistence.
2. Built-in template presets (Assembly_Column, Assembly_Beam, Single_Part_Plate, Single_Part_Profile, GA_Plan).
3. DrawingTemplateManager caching, discovery, and intelligent element auto-mapping.
4. Applying DrawingTemplate layout, view filters, dimension rules, and BOM styles to drawings.
5. DrawingCloneEngine: master drawing cloning with associative dimension re-linking and metadata tracking.
6. Batch cloning across multiple target structural elements.
7. BatchDrawingDialog: candidate elements table, filters, checkbox selection, template mapping, and batch execution.
8. Integration with DrawingManagerDialog (batch creation signal receiver and clone handler).
9. Integration with ShopDrawingCanvasDialog (template switcher and wizard receiver).
10. Strict zero-emoji compliance across all templates, CAD outputs, and dialog UI elements.
"""

import sys
import os
import re
import tempfile
import pytest
from PySide6.QtWidgets import QApplication

from drawings.drawing_template import (
    DrawingTemplate,
    DrawingTemplateManager,
    TemplateType,
    ViewSlotRule,
    DimensionRuleSet,
    AnnotationRuleSet,
    BOMRuleSet,
    TitleBlockRuleSet,
)
from drawings.drawing_clone import DrawingCloneEngine
from drawings.assembly_drawing import AssemblyDrawingEngine
from drawings.single_part_drawing import SinglePartDrawingEngine
from drawings.drawing_manager import DrawingManagerDialog
from gui.dialogs.batch_drawing_dialog import BatchDrawingDialog
from gui.dialogs.shop_drawing_canvas import ShopDrawingCanvasDialog, ShopDrawingCanvasWidget


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    return app


# ==============================================================================
# 1. Template Schema & Serialization Tests
# ==============================================================================

def test_template_schema_and_serialization():
    """Verifies DrawingTemplate dataclass creation, JSON serialization, and deserialization."""
    tpl = DrawingTemplate(
        template_id="Custom_Truss",
        name="Custom Roof Truss Template",
        description="Layout rules for long-span steel roof trusses.",
        drawing_type=TemplateType.ASSEMBLY.value,
        default_paper_size="A1",
        default_scale="1:25",
        allowed_scales=["1:20", "1:25", "1:30"],
        dimensions=DimensionRuleSet(
            enable_overall_dimensions=True,
            enable_running_chains=True,
            primary_offset_mm=30.0,
        ),
        annotations=AnnotationRuleSet(
            show_assembly_title=True,
            main_mark_format="m1 [{PROFILE}]",
            show_weld_callouts=True,
        ),
        bom=BOMRuleSet(enabled=True, anchor_corner="TOP_RIGHT"),
    )

    d = tpl.to_dict()
    assert d["template_id"] == "Custom_Truss"
    assert d["drawing_type"] == "Assembly (A)"
    assert d["dimensions"]["primary_offset_mm"] == 30.0

    json_str = tpl.to_json()
    assert "Custom Roof Truss Template" in json_str

    restored = DrawingTemplate.from_json(json_str)
    assert restored.template_id == tpl.template_id
    assert restored.name == tpl.name
    assert restored.dimensions.primary_offset_mm == 30.0
    assert restored.dimensions.enable_overall_dimensions is True


def test_template_disk_persistence():
    """Verifies saving a .tpl file to disk and loading it back cleanly."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        tpl_path = os.path.join(tmp_dir, "Assembly_Heavy_Girder.tpl")
        tpl = DrawingTemplate(
            template_id="Assembly_Heavy_Girder",
            name="Heavy Plate Girder Template",
            default_paper_size="A0",
            default_scale="1:30"
        )
        saved_file = tpl.save_to_file(tpl_path)
        assert os.path.isfile(saved_file)

        loaded_tpl = DrawingTemplate.load_from_file(saved_file)
        assert loaded_tpl.template_id == "Assembly_Heavy_Girder"
        assert loaded_tpl.default_paper_size == "A0"
        assert loaded_tpl.default_scale == "1:30"


# ==============================================================================
# 2. Template Manager & Built-In Presets Tests
# ==============================================================================

def test_template_manager_builtins():
    """Verifies that DrawingTemplateManager initializes standard Tekla template presets."""
    mgr = DrawingTemplateManager()
    templates = mgr.list_templates()
    assert len(templates) >= 5

    tpl_ids = [t.template_id for t in templates]
    assert "Assembly_Column" in tpl_ids
    assert "Assembly_Beam" in tpl_ids
    assert "Single_Part_Plate" in tpl_ids
    assert "Single_Part_Profile" in tpl_ids
    assert "GA_Plan" in tpl_ids

    col_tpl = mgr.get_template("Assembly_Column")
    assert col_tpl is not None
    assert col_tpl.target_category == "COLUMN"
    assert col_tpl.views["front"].enabled is True
    assert col_tpl.views["isometric"].enabled is True
    assert col_tpl.bom.enabled is True

    plate_tpl = mgr.get_template("Single_Part_Plate")
    assert plate_tpl is not None
    assert plate_tpl.views["front"].enabled is True
    assert plate_tpl.views["top"].enabled is False  # Plate detail face only
    assert plate_tpl.bom.enabled is False


def test_template_manager_auto_mapping():
    """Verifies intelligent template assignment based on element profile and classification."""
    mgr = DrawingTemplateManager()

    # Column element
    col_el = {"name": "COLUMN C1", "type": "COLUMN", "profile": "W14X82"}
    tpl_col = mgr.get_template_for_element(col_el, drawing_type="Assembly")
    assert tpl_col.template_id == "Assembly_Column"

    # Beam element
    beam_el = {"name": "BEAM B1", "type": "BEAM", "profile": "HEA300"}
    tpl_beam = mgr.get_template_for_element(beam_el, drawing_type="Assembly")
    assert tpl_beam.template_id == "Assembly_Beam"

    # Baseplate element
    plate_el = {"name": "BASEPLATE PL1", "type": "PLATE", "profile": "PL25*500*500"}
    tpl_plate = mgr.get_template_for_element(plate_el, drawing_type="Single")
    assert tpl_plate.template_id == "Single_Part_Plate"

    # Rolled profile single-part
    prof_el = {"name": "BEAM B1", "type": "BEAM", "profile": "HEA300"}
    tpl_prof = mgr.get_template_for_element(prof_el, drawing_type="Single")
    assert tpl_prof.template_id == "Single_Part_Profile"


# ==============================================================================
# 3. Applying Template to Drawings Tests
# ==============================================================================

def test_apply_template_to_drawing():
    """Verifies that applying a DrawingTemplate modifies views, dimensions, BOM, and title block."""
    ass_engine = AssemblyDrawingEngine()
    mgr = DrawingTemplateManager()

    col_el = {"name": "COLUMN C1", "type": "COLUMN", "profile": "W14X82", "dz": 4000.0}
    raw_dwg = ass_engine.generate_drawing(col_el, assembly_mark="C1")

    # Create custom template that disables isometric view and BOM table
    custom_tpl = DrawingTemplate(
        template_id="Minimal_Column",
        name="Minimal Column Template",
        default_paper_size="A3",
        auto_paper_size=False,
        views={
            "front": ViewSlotRule(enabled=True),
            "top": ViewSlotRule(enabled=True),
            "end": ViewSlotRule(enabled=True),
            "isometric": ViewSlotRule(enabled=False),
        },
        dimensions=DimensionRuleSet(
            enable_overall_dimensions=True,
            enable_running_chains=False,  # Disable running chains
            enable_section_dimensions=True,
        ),
        bom=BOMRuleSet(enabled=False),  # Disable BOM table
        title_block=TitleBlockRuleSet(designer="Structural Specialist", revision="1")
    )

    applied_dwg = mgr.apply_template_to_drawing(raw_dwg, custom_tpl)

    assert applied_dwg["template_applied"] == "Minimal_Column"
    assert applied_dwg["size"] == "A3"
    assert applied_dwg["designer"] == "Structural Specialist"
    assert applied_dwg["revision"] == "1"
    assert applied_dwg["bom_table"] == []  # Cleared by template
    assert "isometric" not in applied_dwg["views"]  # Filtered out


# ==============================================================================
# 4. Master Drawing Cloning Tests
# ==============================================================================

def test_drawing_clone_engine_assembly():
    """Verifies cloning an assembly master drawing onto a target member with associative re-linking."""
    ass_engine = AssemblyDrawingEngine()
    clone_engine = DrawingCloneEngine()

    master_member = {"name": "COLUMN C1", "type": "COLUMN", "profile": "W14X82", "dz": 4000.0}
    master_dwg = ass_engine.generate_drawing(master_member, assembly_mark="C1")

    target_member = {"name": "COLUMN C2", "type": "COLUMN", "profile": "W14X99", "dz": 4500.0}
    cloned_dwg = clone_engine.clone_drawing(
        master_drawing=master_dwg,
        target_element=target_member,
        new_mark="A-C2"
    )

    assert cloned_dwg["drawing_number"] == "A-C2"
    assert cloned_dwg["cloned_from"] == "A-C1"
    assert cloned_dwg["is_cloned"] is True
    assert "W14X99" in cloned_dwg["title"] or "C2" in cloned_dwg["title"]
    assert cloned_dwg["total_weight_kg"] > 0
    assert len(cloned_dwg["views"]) >= 3
    assert len(cloned_dwg["dimensions"]) >= 3


def test_drawing_clone_engine_single_part():
    """Verifies cloning a single part master drawing onto a new piece."""
    sp_engine = SinglePartDrawingEngine()
    clone_engine = DrawingCloneEngine()

    master_plate = {"name": "BASEPLATE PL1", "type": "PLATE", "profile": "PL25*500*500", "dx": 500.0, "dy": 500.0, "dz": 25.0}
    master_dwg = sp_engine.generate_drawing(master_plate)

    target_plate = {"name": "BASEPLATE PL2", "type": "PLATE", "profile": "PL30*600*600", "dx": 600.0, "dy": 600.0, "dz": 30.0}
    cloned_dwg = clone_engine.clone_drawing(
        master_drawing=master_dwg,
        target_element=target_plate,
        new_mark="W-PL2-1"
    )

    assert cloned_dwg["drawing_number"] == "W-PL2-1"
    assert cloned_dwg["cloned_from"] == master_dwg["drawing_number"]
    assert cloned_dwg["is_cloned"] is True
    assert "PL30" in cloned_dwg["title"] or "PL2" in cloned_dwg["title"]


def test_batch_clone_engine():
    """Verifies batch cloning a master drawing across a list of target members."""
    ass_engine = AssemblyDrawingEngine()
    clone_engine = DrawingCloneEngine()

    master_member = {"name": "BEAM B1", "type": "BEAM", "profile": "HEA300", "dx": 6000.0}
    master_dwg = ass_engine.generate_drawing(master_member, assembly_mark="B1")

    target_beams = [
        {"name": "BEAM B2", "type": "BEAM", "profile": "HEA300", "dx": 6000.0},
        {"name": "BEAM B3", "type": "BEAM", "profile": "HEA300", "dx": 6000.0},
        {"name": "BEAM B4", "type": "BEAM", "profile": "HEA300", "dx": 6000.0},
    ]

    cloned_list = clone_engine.batch_clone(master_dwg, target_beams, mark_prefix="A")
    assert len(cloned_list) == 3
    for idx, dwg in enumerate(cloned_list, start=2):
        assert dwg["drawing_number"] == f"A-BEAM" or f"B{idx}" in dwg["drawing_number"]
        assert dwg["cloned_from"] == "A-B1"
        assert dwg["is_cloned"] is True


# ==============================================================================
# 5. BatchDrawingDialog UI & Generation Tests
# ==============================================================================

def test_batch_drawing_dialog_ui_and_filters(qapp):
    """Verifies BatchDrawingDialog table population, selection, and filtering."""
    elements = [
        {"id": 1, "name": "COLUMN C1", "type": "COLUMN", "profile": "W14X82", "dz": 4000.0},
        {"id": 2, "name": "BEAM B1", "type": "BEAM", "profile": "HEA300", "dx": 6000.0},
        {"id": 3, "name": "BASEPLATE PL1", "type": "PLATE", "profile": "PL25*500*500", "dx": 500.0},
    ]

    dlg = BatchDrawingDialog(scene_objects=elements)
    assert dlg.table.rowCount() == 3

    # Check Columns filter
    dlg.combo_type_filter.setCurrentText("Columns")
    assert dlg.table.isRowHidden(0) is False
    assert dlg.table.isRowHidden(1) is True
    assert dlg.table.isRowHidden(2) is True

    # Check Beams filter
    dlg.combo_type_filter.setCurrentText("Beams")
    assert dlg.table.isRowHidden(0) is True
    assert dlg.table.isRowHidden(1) is False
    assert dlg.table.isRowHidden(2) is True

    # Reset filter
    dlg.combo_type_filter.setCurrentText("All Elements")
    assert dlg.table.isRowHidden(0) is False
    assert dlg.table.isRowHidden(1) is False
    assert dlg.table.isRowHidden(2) is False

    # Check search query
    dlg.search_edit.setText("PL1")
    assert dlg.table.isRowHidden(0) is True
    assert dlg.table.isRowHidden(1) is True
    assert dlg.table.isRowHidden(2) is False


def test_batch_drawing_dialog_execution(qapp):
    """Verifies batch drawing creation produces A-Drawings and W-Drawings applying templates."""
    elements = [
        {"id": 1, "name": "COLUMN C1", "type": "COLUMN", "profile": "W14X82", "dz": 4000.0},
        {"id": 2, "name": "BEAM B1", "type": "BEAM", "profile": "HEA300", "dx": 6000.0},
    ]

    dlg = BatchDrawingDialog(scene_objects=elements)
    drawings = dlg.create_drawings()

    # 2 elements * (1 assembly + 1 single-part) = 4 drawings
    assert len(drawings) >= 4
    a_keys = [k for k in drawings if k.startswith("A-")]
    w_keys = [k for k in drawings if k.startswith("W-")]
    assert len(a_keys) >= 2
    assert len(w_keys) >= 2

    for a_mark in a_keys:
        dwg = drawings[a_mark]
        assert dwg["type"] == "Assembly (A)"
        assert "views" in dwg
        assert "bom_table" in dwg
        assert "template_applied" in dwg

    for w_mark in w_keys:
        dwg = drawings[w_mark]
        assert "Single" in dwg["type"]
        assert "views" in dwg


# ==============================================================================
# 6. Integration Tests (DrawingManagerDialog & ShopDrawingCanvasDialog)
# ==============================================================================

def test_drawing_manager_batch_signal_integration(qapp):
    """Verifies DrawingManagerDialog receives batch created drawings and appends rows."""
    elements = [
        {"id": 101, "name": "COLUMN C1", "type": "COLUMN", "profile": "W14X82", "dz": 4000.0},
    ]
    dlg = DrawingManagerDialog(scene_objects=elements)
    initial_rows = dlg.table.rowCount()

    sample_batch = {
        "A-MEMBER_99": {
            "type": "Assembly (A)",
            "title": "Assembly Drawing [A-MEMBER_99]",
            "size": "A2",
            "scale": "1:15",
        },
        "W-MEMBER_99-1": {
            "type": "Single Part (W)",
            "title": "Single Part Drawing [W-MEMBER_99-1]",
            "size": "A3",
            "scale": "1:10",
        }
    }
    dlg._on_drawings_batch_generated(sample_batch)

    assert dlg.table.rowCount() == initial_rows + 2
    marks = [dlg.table.item(r, 0).text() for r in range(dlg.table.rowCount())]
    assert "A-MEMBER_99" in marks
    assert "W-MEMBER_99-1" in marks


def test_shop_drawing_canvas_template_application(qapp):
    """Verifies ShopDrawingCanvasDialog updates active sheet when template is changed."""
    col_obj = {"id": 1, "name": "COLUMN C1", "type": "COLUMN", "profile": "W14X82", "dz": 4000.0}
    canvas_dlg = ShopDrawingCanvasDialog(scene_objects=[col_obj])
    canvas_dlg.batch_generate_drawings()

    assert canvas_dlg.combo_template.count() >= 5

    # Switch template to Assembly_Column
    for idx in range(canvas_dlg.combo_template.count()):
        if canvas_dlg.combo_template.itemData(idx) == "Assembly_Column":
            canvas_dlg.combo_template.setCurrentIndex(idx)
            break

    active_dwg = canvas_dlg.canvas.drawing_data
    assert active_dwg is not None
    assert "template_applied" in active_dwg
    assert active_dwg["template_applied"] == "Assembly_Column"


# ==============================================================================
# 7. Strict Zero-Emoji Policy Verification
# ==============================================================================

def test_zero_emoji_compliance_phase71(qapp):
    """
    Guarantees that all templates, batch dialog UI controls, buttons, status messages,
    and cloned drawings are strictly free of emojis.
    """
    emoji_regex = re.compile(
        "[\U00010000-\U0010ffff\u2600-\u26ff\u2700-\u27bf\U0001f300-\U0001f5ff\U0001f600-\U0001f64f\U0001f680-\U0001f6ff]"
    )

    # 1. Check templates
    mgr = DrawingTemplateManager()
    for tpl in mgr.list_templates():
        assert not emoji_regex.search(tpl.name)
        assert not emoji_regex.search(tpl.description)
        assert not emoji_regex.search(tpl.annotations.main_mark_format)
        assert not emoji_regex.search(tpl.annotations.erection_mark_format)

    # 2. Check BatchDrawingDialog UI labels and buttons
    dlg = BatchDrawingDialog()
    assert not emoji_regex.search(dlg.lbl_status.text())
    assert not emoji_regex.search(dlg.btn_create.text())

    # 3. Check Cloned drawings
    clone_engine = DrawingCloneEngine()
    col = {"name": "COLUMN C1", "type": "COLUMN", "profile": "W14X82", "dz": 4000.0}
    dwg = clone_engine.clone_drawing({"drawing_number": "A-C1", "type": "Assembly (A)"}, col)
    assert not emoji_regex.search(dwg.get("title", ""))
    assert not emoji_regex.search(dwg.get("clone_status", ""))
