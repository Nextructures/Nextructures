"""
test_phase91_interactive_assembly_editing.py

Phase 91 Verification Suite:
Tekla Structures Interactive Assembly Editing & Context Menu Operations.
Validates:
1. Promoting a secondary part to be the Assembly Main Part.
2. Adding loose / secondary parts to an existing assembly.
3. Removing a part from an assembly into a standalone part.
4. Creating a new assembly from multiple selected parts.
5. Exploding an assembly into independent standalone components.
6. Context menu actions and zero-emoji compliance.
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

from gui.viewport_3d import Viewport3D


@pytest.fixture(scope="module")
def qapp():
    """Ensure QApplication instance is initialized."""
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def _create_test_viewport():
    """Builds a test viewport with an assembly and standalone elements."""
    vp = Viewport3D()
    vp.scene_objects = [
        {
            "id": 100,
            "type": "COLUMN",
            "name": "STEEL COLUMN W14X82",
            "profile": "W14X82",
            "assembly_mark": "C/100",
            "part_mark": "c/1",
            "is_main_part": True,
            "main_part_id": 100,
            "cx": 0.0, "cy": 0.0, "cz": 0.0,
            "dx": 200.0, "dy": 200.0, "dz": 3000.0,
        },
        {
            "id": 101,
            "type": "BASEPLATE",
            "name": "BASE PLATE PL25*400*400",
            "profile": "PL25*400*400",
            "assembly_mark": "C/100",
            "part_mark": "p/1",
            "is_main_part": False,
            "main_part_id": 100,
            "cx": 0.0, "cy": 0.0, "cz": 0.0,
            "dx": 400.0, "dy": 400.0, "dz": 25.0,
        },
        {
            "id": 102,
            "type": "WELD",
            "name": "SHOP FILLET WELD 8mm",
            "assembly_mark": "C/100",
            "main_part_id": 100,
            "secondary_part_id": 101,
            "size": 8.0,
        },
        {
            "id": 103,
            "type": "BOLT_GROUP",
            "name": "ANCHOR BOLTS 4xM24",
            "assembly_mark": "C/100",
            "main_part_id": 100,
            "secondary_part_id": 101,
            "bolt_count": 4,
        },
        {
            "id": 104,
            "type": "PLATE",
            "name": "STIFFENER PL12*150*200",
            "profile": "PL12*150*200",
            "assembly_mark": None,
            "part_mark": "p/2",
            "is_main_part": False,
            "main_part_id": None,
            "cx": 100.0, "cy": 0.0, "cz": 500.0,
        },
    ]
    return vp


def test_set_object_as_assembly_main_part(qapp):
    """Verifies that promoting a secondary part sets it as main part and reparents secondaries, welds, and bolts."""
    vp = _create_test_viewport()

    # Promote secondary base plate (id 101) to main part
    success = vp.set_object_as_assembly_main_part(101)
    assert success is True

    col = next(o for o in vp.scene_objects if o["id"] == 100)
    plate = next(o for o in vp.scene_objects if o["id"] == 101)
    weld = next(o for o in vp.scene_objects if o["id"] == 102)
    bolt = next(o for o in vp.scene_objects if o["id"] == 103)

    assert plate.get("is_main_part") is True
    assert plate.get("main_part_id") == 101

    assert col.get("is_main_part") is False
    assert col.get("main_part_id") == 101

    assert weld.get("main_part_id") == 101
    assert bolt.get("main_part_id") == 101


def test_add_objects_to_assembly(qapp):
    """Verifies that adding a loose part attaches it to the assembly and main part."""
    vp = _create_test_viewport()

    # Add loose stiffener plate 104 to assembly C/100
    success = vp.add_objects_to_assembly("C/100", [104])
    assert success is True

    plate = next(o for o in vp.scene_objects if o["id"] == 104)
    assert plate.get("assembly_mark") == "C/100"
    assert plate.get("main_part_id") == 100
    assert plate.get("is_main_part") is False


def test_remove_object_from_assembly(qapp):
    """Verifies that removing a secondary part detaches it into a standalone part."""
    vp = _create_test_viewport()

    success = vp.remove_object_from_assembly(101)
    assert success is True

    plate = next(o for o in vp.scene_objects if o["id"] == 101)
    assert plate.get("assembly_mark") != "C/100"
    assert plate.get("assembly_mark") == "P/101"
    assert plate.get("main_part_id") == 101
    assert plate.get("is_main_part") is True


def test_create_assembly_from_selection(qapp):
    """Verifies creating a brand-new assembly from selected loose parts."""
    vp = Viewport3D()
    vp.scene_objects = [
        {
            "id": 201,
            "type": "BEAM",
            "name": "ROOF BEAM W18X35",
            "profile": "W18X35",
            "assembly_mark": None,
            "main_part_id": None,
        },
        {
            "id": 202,
            "type": "PLATE",
            "name": "SHEAR TAB PL10*100*200",
            "profile": "PL10*100*200",
            "assembly_mark": None,
            "main_part_id": None,
        },
    ]
    vp.selected_object_ids = [201, 202]

    success = vp.create_assembly_from_selection(main_part_id=201)
    assert success is True

    b = next(o for o in vp.scene_objects if o["id"] == 201)
    p = next(o for o in vp.scene_objects if o["id"] == 202)

    assert b.get("is_main_part") is True
    assert b.get("main_part_id") == 201

    assert p.get("is_main_part") is False
    assert p.get("main_part_id") == 201

    assert b.get("assembly_mark") is not None
    assert b.get("assembly_mark") == p.get("assembly_mark")


def test_explode_assembly(qapp):
    """Verifies exploding an assembly clears assembly relationships and makes all members standalone."""
    vp = _create_test_viewport()

    col = next(o for o in vp.scene_objects if o["id"] == 100)
    success = vp.explode_assembly(col)
    assert success is True

    col_after = next(o for o in vp.scene_objects if o["id"] == 100)
    plate_after = next(o for o in vp.scene_objects if o["id"] == 101)

    assert col_after.get("assembly_mark") == "P/100"
    assert col_after.get("main_part_id") == 100

    assert plate_after.get("assembly_mark") == "P/101"
    assert plate_after.get("main_part_id") == 101


def test_assembly_context_menu_zero_emojis(qapp):
    """Verifies that assembly context menu action labels have zero emojis."""
    vp = _create_test_viewport()

    # Inspect the source of context menu assembly wiring
    import inspect
    src = inspect.getsource(vp._show_tekla_context_menu)
    ass_block = src[src.find("Assembly Submenu"):src.find("Copy Special Submenu")]

    emoji_pattern = re.compile(
        r"[\U00010000-\U0010ffff]|[\u2600-\u26ff]|[\u2700-\u27bf]"
    )
    matches = emoji_pattern.findall(ass_block)
    assert len(matches) == 0, f"Found emojis in Assembly context menu: {matches}"
    assert "Set as Main Part of Assembly" in ass_block
    assert "Add to Assembly..." in ass_block
    assert "Remove from Assembly" in ass_block
    assert "Create Assembly from Selection" in ass_block
    assert "Explode Assembly" in ass_block
    assert "Inquire Assembly" in ass_block
