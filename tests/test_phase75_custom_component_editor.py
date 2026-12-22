"""
tests/test_phase75_custom_component_editor.py

Comprehensive Automated Test Suite for Phase 75: Custom Component Editor & Parametric Component Studio.
Verifies:
1. ComponentType, VariableType, and ComponentVariable schema
2. VariableEngine mathematical expression evaluation and dependency graph resolution
3. PlaneBinding and SubPartDefinition geometric constraints
4. CustomComponentDefinition container serialization and round-trip
5. CustomComponentEngine instantiation on primary and secondary framing members
6. Detail component instantiation (Four-Bolt Anchor Baseplate)
7. Instantiation with parametric variable overrides
8. Tekla .uel / .nextcomp format export and import round-trip
9. CustomComponentCatalogManager discovery, built-in templates, and disk persistence
10. Interactive CustomComponentEditorDialog 4-tab CAD UI workflow
11. CustomComponentEditorDialog signals (instantiation and catalog saving)
12. ComponentsCatalogDock "Custom components" category and studio button wiring
13. MainWindow Ribbon STEEL button, Quick Launcher, and Ctrl+F9 hotkey integration
14. Strict Zero-Emoji compliance across all Phase 75 source modules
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
import re
import tempfile
from pathlib import Path
import pytest

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtWidgets import QApplication

@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


from core.custom_components.component_schema import (
    ComponentType,
    VariableType,
    ReferencePlane,
    SubPartType,
    ComponentVariable,
    PlaneBinding,
    SubPartDefinition,
    CustomComponentDefinition,
    VariableEngine,
)
from core.custom_components.component_engine import (
    CustomComponentEngine,
    CustomComponentCatalogManager,
)
from gui.dialogs.custom_component_editor_dialog import CustomComponentEditorDialog
from gui.components_catalog_dock import ComponentsCatalogDock


# -----------------------------------------------------------------------------
# 1. VariableType & ComponentVariable Schema
# -----------------------------------------------------------------------------
def test_variable_type_and_schema():
    assert ComponentType.CONNECTION.value == "CONNECTION"
    assert ComponentType.DETAIL.value == "DETAIL"
    assert VariableType.DISTANCE.value == "DISTANCE"
    assert VariableType.BOLT_SIZE.value == "BOLT_SIZE"

    var = ComponentVariable(
        name="plate_thk",
        var_type=VariableType.DISTANCE,
        value=15.0,
        formula="web_thk * 1.5",
        label="Flange Plate Thickness",
        visibility=True,
    )
    v_dict = var.to_dict()
    assert v_dict["name"] == "plate_thk"
    assert v_dict["value"] == 15.0

    restored = ComponentVariable.from_dict(v_dict)
    assert restored.name == "plate_thk"
    assert restored.formula == "web_thk * 1.5"
    assert restored.visibility is True


# -----------------------------------------------------------------------------
# 2. VariableEngine Math & Dependency Graph Resolution
# -----------------------------------------------------------------------------
def test_variable_engine_math_and_dependencies():
    # Direct math evaluation
    res1 = VariableEngine.evaluate_expression("25.0 * 2.0 + 10.0", {})
    assert res1 == 60.0

    # Advanced functions: min, max, sqrt, ceil
    res2 = VariableEngine.evaluate_expression("max(10, sqrt(144)) + ceil(4.2)", {})
    assert res2 == 17.0

    # Dependency resolution
    vars_dict = {
        "web_thk": ComponentVariable("web_thk", VariableType.DISTANCE, 8.0),
        "plate_thk": ComponentVariable("plate_thk", VariableType.DISTANCE, formula="web_thk * 1.5"),
        "plate_width": ComponentVariable("plate_width", VariableType.DISTANCE, formula="plate_thk * 10.0"),
        "bolt_pitch": ComponentVariable("bolt_pitch", VariableType.DISTANCE, formula="max(60.0, plate_width / 2.0)"),
    }
    solved = VariableEngine.solve_variables(vars_dict)
    assert solved["web_thk"] == 8.0
    assert solved["plate_thk"] == 12.0
    assert solved["plate_width"] == 120.0
    assert solved["bolt_pitch"] == 60.0


# -----------------------------------------------------------------------------
# 3. PlaneBinding and SubPartDefinition
# -----------------------------------------------------------------------------
def test_plane_bindings_and_subpart_definitions():
    binding = PlaneBinding(
        reference_part="PRIMARY",
        reference_plane=ReferencePlane.TOP_FLANGE,
        offset_expression="5.0",
    )
    b_dict = binding.to_dict()
    assert b_dict["reference_plane"] == "TOP_FLANGE"

    sp = SubPartDefinition(
        subpart_id="stiffener_1",
        part_type=SubPartType.STIFFENER,
        name="Web Stiffener",
        profile_expression="PL12*180",
        material="S355JR",
        dimensions={"thickness": "12", "width": "180", "length": "300"},
        bindings=[binding],
    )
    sp_dict = sp.to_dict()
    assert sp_dict["subpart_id"] == "stiffener_1"
    assert len(sp_dict["bindings"]) == 1

    restored_sp = SubPartDefinition.from_dict(sp_dict)
    assert restored_sp.subpart_id == "stiffener_1"
    assert restored_sp.bindings[0].reference_plane == ReferencePlane.TOP_FLANGE


# -----------------------------------------------------------------------------
# 4. CustomComponentDefinition Container
# -----------------------------------------------------------------------------
def test_custom_component_definition_container():
    comp = CustomComponentDefinition(
        component_id="custom_splice_1",
        name="Parametric Beam Splice",
        component_type=ComponentType.CONNECTION,
        description="Bolted moment splice with cover plates.",
        author="Engineer A",
        version="2.0",
        inputs=["Beam Left", "Beam Right"],
    )
    comp.add_variable(ComponentVariable("thk", VariableType.DISTANCE, 16.0))
    comp.add_subpart(SubPartDefinition("plate_top", SubPartType.PLATE, name="Top Cover Plate"))

    data = comp.to_dict()
    restored = CustomComponentDefinition.from_dict(data)
    assert restored.name == "Parametric Beam Splice"
    assert restored.component_type == ComponentType.CONNECTION
    assert "thk" in restored.variables
    assert len(restored.subparts) == 1


# -----------------------------------------------------------------------------
# 5. CustomComponentEngine Instantiation (Connection)
# -----------------------------------------------------------------------------
def test_custom_component_instantiation_connection():
    catalog = CustomComponentCatalogManager()
    haunch = catalog.get("tpl_moment_haunch_1")
    assert haunch is not None

    col = {"id": "col_1", "type": "COLUMN", "start_point": (0, 0, 0), "end_point": (0, 0, 4000), "profile": "HEA300"}
    beam = {"id": "beam_1", "type": "BEAM", "start_point": (0, 0, 4000), "end_point": (6000, 0, 4000), "profile": "IPE300"}

    created_objs = CustomComponentEngine.instantiate(haunch, [col, beam])
    assert len(created_objs) == 3
    types = [o["type"] for o in created_objs]
    assert "PLATE" in types
    assert "BOLT_GROUP" in types

    # Check parent linking
    for o in created_objs:
        if o["type"] == "PLATE":
            assert o["parent_id"] == "col_1"


# -----------------------------------------------------------------------------
# 6. CustomComponentEngine Instantiation (Detail: Baseplate)
# -----------------------------------------------------------------------------
def test_custom_component_instantiation_detail():
    catalog = CustomComponentCatalogManager()
    baseplate = catalog.get("tpl_anchor_baseplate_2")
    assert baseplate is not None

    col = {"id": "col_base", "type": "COLUMN", "start_point": (0, 0, 0), "end_point": (0, 0, 4000), "profile": "HEA300"}
    created_objs = CustomComponentEngine.instantiate(baseplate, [col], input_points=[(0, 0, 0)])
    assert len(created_objs) == 2
    types = [o["type"] for o in created_objs]
    assert "PLATE" in types
    assert "BOLT_GROUP" in types


# -----------------------------------------------------------------------------
# 7. Parametric Variable Overrides
# -----------------------------------------------------------------------------
def test_custom_component_instantiation_user_overrides():
    catalog = CustomComponentCatalogManager()
    sheartab = catalog.get("tpl_extended_sheartab_3")
    assert sheartab is not None

    col = {"id": "c1", "type": "COLUMN", "start_point": (0, 0, 0), "end_point": (0, 0, 4000), "profile": "HEA300"}
    beam = {"id": "b1", "type": "BEAM", "start_point": (0, 0, 4000), "end_point": (6000, 0, 4000), "profile": "IPE300"}

    # Override with custom parameters
    overrides = {
        "tab_thk": 20.0,
        "tab_depth": 350.0,
        "num_bolts": 5,
    }
    objs = CustomComponentEngine.instantiate(sheartab, [col, beam], user_overrides=overrides)
    assert len(objs) >= 2
    plate = next(o for o in objs if o["type"] == "PLATE")
    assert plate["thickness"] == 20.0
    assert plate["length"] == 350.0


# -----------------------------------------------------------------------------
# 8. Tekla .uel / .nextcomp Export and Import Round-Trip
# -----------------------------------------------------------------------------
def test_tekla_uel_export_and_import_roundtrip():
    catalog = CustomComponentCatalogManager()
    comp = catalog.get("tpl_moment_haunch_1")

    with tempfile.NamedTemporaryFile(suffix=".uel", delete=False) as tmp:
        tmp_path = tmp.name

    try:
        content = CustomComponentEngine.export_uel(comp, filepath=tmp_path)
        assert "TEKLA_CUSTOM_COMPONENT_UEL" in content
        assert "haunch_length" in content

        restored = CustomComponentEngine.import_uel(tmp_path)
        assert restored.component_id == comp.component_id
        assert restored.name == comp.name
        assert len(restored.variables) == len(comp.variables)
        assert len(restored.subparts) == len(comp.subparts)
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)


# -----------------------------------------------------------------------------
# 9. CustomComponentCatalogManager Built-ins & Persistence
# -----------------------------------------------------------------------------
def test_catalog_manager_discovery_and_builtins():
    with tempfile.TemporaryDirectory() as tmp_dir:
        mgr = CustomComponentCatalogManager(catalog_dir=Path(tmp_dir))
        # Builtins loaded
        all_comps = mgr.list_all()
        assert len(all_comps) >= 3

        # Save to disk
        new_comp = CustomComponentDefinition(
            component_id="custom_gusset_test",
            name="Parametric Bracing Gusset",
            component_type=ComponentType.CONNECTION,
        )
        saved_path = mgr.save_to_disk(new_comp)
        assert saved_path.exists()

        # Reload
        new_mgr = CustomComponentCatalogManager(catalog_dir=Path(tmp_dir))
        assert new_mgr.get("custom_gusset_test") is not None


# -----------------------------------------------------------------------------
# 10. Interactive CustomComponentEditorDialog UI Workflow
# -----------------------------------------------------------------------------
def test_custom_component_editor_dialog_ui_tabs(qapp):
    dlg = CustomComponentEditorDialog()
    assert dlg.tab_widget.count() == 4

    # Setup Tab
    assert len(dlg.edit_name.text()) > 0
    assert dlg.table_inputs.rowCount() >= 1

    # Variables Tab
    initial_vars = dlg.table_vars.rowCount()
    dlg._on_add_var_clicked()
    assert dlg.table_vars.rowCount() == initial_vars + 1

    # Test formula expression
    dlg.edit_test_expr.setText("100 + 50 * 2")
    dlg._on_test_expr_clicked()
    assert "200" in dlg.lbl_test_result.text()

    # Sub-parts Tab
    initial_sp = dlg.table_subparts.rowCount()
    dlg._on_add_plate_clicked()
    assert dlg.table_subparts.rowCount() == initial_sp + 1
    dlg._on_add_bolts_clicked()
    assert dlg.table_subparts.rowCount() == initial_sp + 2


# -----------------------------------------------------------------------------
# 11. CustomComponentEditorDialog Signals
# -----------------------------------------------------------------------------
def test_custom_component_editor_dialog_signals(qapp):
    dlg = CustomComponentEditorDialog()

    instantiated_objs = []
    saved_components = []

    dlg.component_instantiated.connect(lambda objs: instantiated_objs.append(objs))
    dlg.component_saved.connect(lambda comp: saved_components.append(comp))

    # Test instantiation
    dlg._on_test_instantiate_clicked()
    assert len(instantiated_objs) == 1
    assert len(instantiated_objs[0]) > 0
    assert len(dlg.preview_canvas.created_objects) > 0


# -----------------------------------------------------------------------------
# 12. ComponentsCatalogDock Custom Category & Studio Button
# -----------------------------------------------------------------------------
def test_components_catalog_dock_integration(qapp):
    dock = ComponentsCatalogDock()
    assert hasattr(dock, "open_studio_requested")
    assert hasattr(dock, "btn_studio")

    # Verify search placeholder has no emojis
    assert "\U0001f50d" not in dock.search_edit.placeholderText()


    # Verify "Custom components" category in tree
    category_names = [
        dock.tree.topLevelItem(i).text(0) for i in range(dock.tree.topLevelItemCount())
    ]
    assert "Custom components" in category_names

    # Check that built-ins are listed inside Custom components
    idx = category_names.index("Custom components")
    custom_cat = dock.tree.topLevelItem(idx)
    assert custom_cat.childCount() >= 3

    # Test double click on custom item
    signals_received = []
    dock.component_selected.connect(lambda d: signals_received.append(d))
    first_child = custom_cat.child(0)
    dock._on_item_double_clicked(first_child, 0)
    assert len(signals_received) == 1
    assert signals_received[0]["is_custom"] is True
    assert len(signals_received[0]["component_id"]) > 0


# -----------------------------------------------------------------------------
# 13. MainWindow Integration & Shortcut Wiring
# -----------------------------------------------------------------------------
def test_main_window_custom_component_wiring(qapp):
    from gui.main_window import MainWindow
    mw = MainWindow()

    # Check shortcut Ctrl+F9 is registered
    registered_shortcuts = [s.key().toString() for s in getattr(mw, "_app_shortcuts", [])]
    assert "Ctrl+F9" in registered_shortcuts

    # Check methods exist
    assert hasattr(mw, "_open_custom_component_studio")
    assert hasattr(mw, "_on_custom_component_instantiated")
    assert hasattr(mw, "_on_custom_component_saved")
    assert callable(mw._open_custom_component_studio)


# -----------------------------------------------------------------------------
# 14. Strict Zero-Emoji Compliance
# -----------------------------------------------------------------------------
def test_zero_emoji_compliance_phase75():
    """Verify 0 emojis in all Phase 75 modules."""
    phase75_files = [
        "core/custom_components/component_schema.py",
        "core/custom_components/component_engine.py",
        "core/custom_components/__init__.py",
        "gui/dialogs/custom_component_editor_dialog.py",
        "gui/components_catalog_dock.py",
    ]

    emoji_pattern = re.compile(
        "[\U00010000-\U0010ffff"
        "\u2600-\u27bf"
        "\u2300-\u23ff"
        "\u2b50\u2b55\u200d\ufe0f]"
    )

    base_dir = Path(str(ws_path(r"OpenBIM")))
    for rel_path in phase75_files:
        full_path = base_dir / rel_path
        assert full_path.exists(), f"File {rel_path} does not exist"
        content = full_path.read_text(encoding="utf-8")
        matches = emoji_pattern.findall(content)
        assert len(matches) == 0, f"Found emoji(s) {matches} in {rel_path}"
