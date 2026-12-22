"""
test_phase92_assembly_hierarchy_tree.py

Phase 92 Verification Suite:
Tekla Structures Assembly Hierarchy Tree in ModelTree.
Validates:
1. ModelTree mode toggle between ASSEMBLY and CATEGORY views.
2. Grouping of scene objects into Assemblies with [MAIN], [SEC], [WELD], and [BOLT] markers.
3. Color styling parity: Orange (#ea580c) for MAIN, Yellow (#ca8a04) for SEC, Cyan (#0891b2) for WELD, Emerald (#059669) for BOLT.
4. Standalone parts grouped under Standalone Parts node.
5. Item selection and double-click signal emission.
6. Zero-emoji verification across ModelTree.
"""

import os
import sys
import re
import pytest
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
OPENBIM_DIR = os.path.abspath(os.path.join(CURRENT_DIR, ".."))
if OPENBIM_DIR not in sys.path:
    sys.path.insert(0, OPENBIM_DIR)

from gui.model_tree import ModelTree


@pytest.fixture(scope="module")
def qapp():
    """Ensure QApplication instance is initialized."""
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def _create_sample_scene():
    return [
        {
            "id": 100,
            "type": "COLUMN",
            "name": "COLUMN W14X82",
            "profile": "W14X82",
            "assembly_mark": "C/100",
            "is_main_part": True,
            "main_part_id": 100,
            "visible": True,
        },
        {
            "id": 101,
            "type": "BASEPLATE",
            "name": "BASE PLATE PL25*400*400",
            "profile": "PL25*400*400",
            "assembly_mark": "C/100",
            "is_main_part": False,
            "main_part_id": 100,
            "visible": True,
        },
        {
            "id": 102,
            "type": "WELD",
            "name": "SHOP FILLET WELD",
            "assembly_mark": "C/100",
            "main_part_id": 100,
            "secondary_part_id": 101,
            "visible": True,
        },
        {
            "id": 103,
            "type": "BOLT_GROUP",
            "name": "ANCHOR BOLTS 4xM24",
            "assembly_mark": "C/100",
            "main_part_id": 100,
            "secondary_part_id": 101,
            "visible": True,
        },
        {
            "id": 200,
            "type": "BEAM",
            "name": "STANDALONE BEAM W18X35",
            "profile": "W18X35",
            "assembly_mark": None,
            "main_part_id": None,
            "is_main_part": False,
            "visible": True,
        },
    ]


def test_model_tree_display_mode_toggle(qapp):
    """Verifies switching between ASSEMBLY and CATEGORY hierarchy views."""
    tree = ModelTree()
    assert tree.tree_display_mode == "ASSEMBLY"
    assert tree.btn_mode_assembly.isChecked() is True
    assert tree.btn_mode_category.isChecked() is False

    tree.set_tree_display_mode("CATEGORY")
    assert tree.tree_display_mode == "CATEGORY"
    assert tree.btn_mode_category.isChecked() is True

    tree.set_tree_display_mode("ASSEMBLY")
    assert tree.tree_display_mode == "ASSEMBLY"
    assert tree.btn_mode_assembly.isChecked() is True


def test_populate_assembly_hierarchy(qapp):
    """Verifies the assembly hierarchy tree properly groups main, secondary, weld, bolt, and standalone parts."""
    tree = ModelTree()
    tree.set_tree_display_mode("ASSEMBLY")
    scene = _create_sample_scene()
    tree.populate_from_scene(scene, "Warehouse_Project")

    assert tree.model.rowCount() == 1
    root = tree.model.item(0)
    assert "Warehouse_Project" in root.text()
    assert root.rowCount() == 2  # Assembly C/100 and Standalone Parts

    # Find Assembly [C/100] item
    ass_item = None
    standalone_item = None
    for r in range(root.rowCount()):
        item = root.child(r)
        if "Assembly [C/100]" in item.text():
            ass_item = item
        elif "Standalone Parts" in item.text():
            standalone_item = item

    assert ass_item is not None
    assert "4 items" in ass_item.text()
    assert ass_item.foreground().color().name().lower() == "#ea580c"

    # Verify children under Assembly [C/100]
    labels = [ass_item.child(i).text() for i in range(ass_item.rowCount())]
    assert any("[MAIN] #100" in lbl for lbl in labels)
    assert any("[SEC] #101" in lbl for lbl in labels)
    assert any("[WELD] #102" in lbl for lbl in labels)
    assert any("[BOLT] #103" in lbl for lbl in labels)

    main_item = next(ass_item.child(i) for i in range(ass_item.rowCount()) if "[MAIN]" in ass_item.child(i).text())
    sec_item = next(ass_item.child(i) for i in range(ass_item.rowCount()) if "[SEC]" in ass_item.child(i).text())
    weld_item = next(ass_item.child(i) for i in range(ass_item.rowCount()) if "[WELD]" in ass_item.child(i).text())
    bolt_item = next(ass_item.child(i) for i in range(ass_item.rowCount()) if "[BOLT]" in ass_item.child(i).text())

    # Check color styling
    assert main_item.foreground().color().name().lower() == "#ea580c"
    assert sec_item.foreground().color().name().lower() == "#ca8a04"
    assert weld_item.foreground().color().name().lower() == "#0891b2"
    assert bolt_item.foreground().color().name().lower() == "#059669"

    # Verify standalone item
    assert standalone_item is not None
    assert standalone_item.rowCount() == 1
    assert "STANDALONE BEAM" in standalone_item.child(0).text()


def test_model_tree_selection_signal(qapp):
    """Verifies clicking an item in the tree emits the element_selected signal with the object ID."""
    tree = ModelTree()
    tree.set_tree_display_mode("ASSEMBLY")
    scene = _create_sample_scene()
    tree.populate_from_scene(scene, "Project_A")

    selected_ids = []
    tree.object_selected.connect(lambda oid: selected_ids.append(oid))

    root = tree.model.item(0)
    ass_item = root.child(0)
    main_item = ass_item.child(0)

    # Simulate click on main item
    proxy_index = tree.proxy_model.mapFromSource(main_item.index())
    tree._on_tree_clicked(proxy_index)

    assert 100 in selected_ids


def test_model_tree_zero_emojis():
    """Verifies that model_tree.py contains zero emojis."""
    tree_file = os.path.join(OPENBIM_DIR, "gui", "model_tree.py")
    with open(tree_file, "r", encoding="utf-8") as f:
        content = f.read()

    emoji_pattern = re.compile(
        r"[\U00010000-\U0010ffff]|[\u2600-\u26ff]|[\u2700-\u27bf]"
    )
    matches = emoji_pattern.findall(content)
    assert len(matches) == 0, f"Found unexpected emojis in model_tree.py: {matches}"
