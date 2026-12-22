"""tests/test_phase153_filtering_ast_parser.py
Verification suite for Advanced Filtering AST Parser & Engine (Tekla.Structures.Filtering Parity).
Strictly adheres to Zero-Emoji Policy.
"""

import pytest
import os
from PySide6.QtWidgets import QApplication

from core.filter_engine import (
    FilterRule,
    FilterEngine,
    filter_engine,
)
from gui.dialogs.filter_dialog import FilterDialog

@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance()
    if not app:
        app = QApplication([])
    return app

def test_filter_rule_atomic_evaluations():
    """Verifies atomic condition operators: equals, contains, numeric > / <=, UDA lookups."""
    obj = {
        "id": 101,
        "name": "MAIN BEAM",
        "profile": "HEA300",
        "material": "S355JR",
        "length": 4500.0,
        "phase": 1,
        "udas": {"USER_FIELD_1": "PRIORITY_A", "ERECTION_ZONE": "ZONE_NORTH"},
    }
    
    assert FilterRule(property_name="Profile", operator="Equals", value="HEA300").evaluate(obj) is True
    assert FilterRule(property_name="Profile", operator="Equals", value="hea300").evaluate(obj) is True
    assert FilterRule(property_name="Profile", operator="Equals", value="IPE300").evaluate(obj) is False
    assert FilterRule(property_name="Name", operator="Contains", value="BEAM").evaluate(obj) is True
    assert FilterRule(property_name="Length", operator="GreaterThan", value=4000.0).evaluate(obj) is True
    assert FilterRule(property_name="Length", operator="LessThan", value=4000.0).evaluate(obj) is False
    assert FilterRule(property_name="Phase", operator="Equals", value=1).evaluate(obj) is True
    assert FilterRule(property_name="USER_FIELD_1", operator="Equals", value="PRIORITY_A").evaluate(obj) is True

def test_filter_ast_boolean_parsing():
    """Verifies recursive descent AST parsing with parentheses, AND, OR, NOT."""
    engine = FilterEngine()
    
    ast = engine.parse_expression_string('(Profile == "HEA300" OR Profile == "HEA400") AND Material == "S355JR"')
    
    # Matches HEA300 + S355JR
    assert ast.evaluate({"profile": "HEA300", "material": "S355JR"}) is True
    # Matches HEA400 + S355JR
    assert ast.evaluate({"profile": "HEA400", "material": "S355JR"}) is True
    # Fails if material is S235JR
    assert ast.evaluate({"profile": "HEA300", "material": "S235JR"}) is False
    # Fails if profile is IPE300
    assert ast.evaluate({"profile": "IPE300", "material": "S355JR"}) is False

    # Test NOT node
    ast_not = engine.parse_expression_string('NOT Phase == 2')
    assert ast_not.evaluate({"phase": 1}) is True
    assert ast_not.evaluate({"phase": 2}) is False

def test_filter_objects_filtering_collection():
    """Verifies batch filtering over a collection of model objects."""
    engine = FilterEngine()
    objects = [
        {"id": 1, "profile": "HEA300", "material": "S355JR", "length": 5000.0},
        {"id": 2, "profile": "HEA300", "material": "S235JR", "length": 4000.0},
        {"id": 3, "profile": "HEA400", "material": "S355JR", "length": 6000.0},
        {"id": 4, "profile": "IPE200", "material": "S355JR", "length": 3000.0},
    ]
    
    rules = [
        FilterRule(property_name="Profile", operator="StartsWith", value="HEA", logic="AND"),
        FilterRule(property_name="Material", operator="Equals", value="S355JR", logic="AND"),
    ]
    
    res = engine.filter_objects(rules, objects)
    assert len(res) == 2
    ids = [o["id"] for o in res]
    assert 1 in ids
    assert 3 in ids

def test_filter_sft_export_import_roundtrip():
    """Verifies Tekla .SFT format string serialization and deserialization."""
    engine = FilterEngine()
    rules = [
        FilterRule(category="Part", property_name="Profile", operator="Equals", value="HEA300", logic="OR"),
        FilterRule(category="Part", property_name="Profile", operator="Equals", value="HEA400", logic="AND"),
        FilterRule(category="Part", property_name="Material", operator="Equals", value="S355JR", logic="AND"),
    ]
    
    sft_content = engine.export_sft(rules, "Standard Steel Filter")
    assert "TEKLA_FILTER_FILE_VERSION 1.0" in sft_content
    assert "FILTER_NAME Standard Steel Filter" in sft_content
    
    imported = engine.import_sft(sft_content)
    assert len(imported) == 3
    assert imported[0].property_name == "Profile"
    assert imported[0].value == "HEA300"
    assert imported[0].logic == "OR"
    assert imported[2].property_name == "Material"

def test_filter_dialog_headless(qapp):
    """Verifies FilterDialog headless initialization, add row, and save."""
    dlg = FilterDialog()
    assert dlg.windowTitle() == "Tekla Structures - Object Filter"
    assert dlg.table.rowCount() == 2
    
    dlg._on_add_row()
    assert dlg.table.rowCount() == 3
    
    dlg._save_table_data()
    assert len(dlg.rules) == 3

def test_zero_emojis_in_source():
    """Enforces zero emojis in Phase 153 source files."""
    files = [
        "core/filter_engine.py",
        "gui/dialogs/filter_dialog.py",
        "tests/test_phase153_filtering_ast_parser.py",
    ]
    for rel_path in files:
        full_path = os.path.join(os.path.dirname(__file__), "..", rel_path)
        with open(full_path, "r", encoding="utf-8") as f:
            for line_no, line in enumerate(f, start=1):
                for ch in line:
                    code = ord(ch)
                    assert not (0x1F300 <= code <= 0x1FAFF or 0x2700 <= code <= 0x27BF), (
                        f"Emoji detected in {rel_path} line {line_no}: {ch!r} (U+{code:04X})"
                    )
