"""
test_model_store_undo.py

Unit tests for ModelStore persistence and UndoRedoManager command stack.
"""

import os
import pytest
from core.model_store import ModelStore
from core.undo_redo import (
    UndoRedoManager, AddElementCommand, DeleteElementCommand,
    ModifyElementCommand, MoveElementCommand
)

def test_undo_redo_add_delete():
    mgr = UndoRedoManager()
    scene = []

    obj1 = {"id": 1, "name": "C1", "type": "COLUMN", "cx": 0, "cy": 0, "cz": 2000}
    cmd_add = AddElementCommand(scene, obj1)
    
    assert not mgr.can_undo
    mgr.execute(cmd_add)
    assert len(scene) == 1
    assert mgr.can_undo

    mgr.undo()
    assert len(scene) == 0
    assert mgr.can_redo

    mgr.redo()
    assert len(scene) == 1

def test_undo_redo_move():
    mgr = UndoRedoManager()
    scene = [{"id": 1, "name": "B1", "cx": 0, "cy": 0, "cz": 4000}]
    
    cmd_move = MoveElementCommand(scene, 1, 100.0, 200.0, 0.0)
    mgr.execute(cmd_move)
    assert scene[0]["cx"] == 100.0
    assert scene[0]["cy"] == 200.0

    mgr.undo()
    assert scene[0]["cx"] == 0.0
    assert scene[0]["cy"] == 0.0

def test_model_store_json_roundtrip(tmp_path):
    store = ModelStore()
    scene = [
        {"id": 1, "name": "Column 1", "type": "COLUMN", "profile": "W14X82", "material": "A992", "class": "1", "cx": 0, "cy": 0, "cz": 2000, "dx": 260, "dy": 260, "dz": 4000},
        {"id": 2, "name": "Beam 1", "type": "BEAM", "profile": "HEA300", "material": "S355JR", "class": "2", "cx": 1500, "cy": 0, "cz": 4000, "dx": 3000, "dy": 290, "dz": 300}
    ]

    json_file = str(tmp_path / "test_model.nxs.json")
    saved_path = store.save_json(scene, json_file)
    assert os.path.exists(saved_path)

    loaded_scene = store.load_json(saved_path)
    assert len(loaded_scene) == 2
    assert loaded_scene[0]["name"] == "Column 1"
    assert loaded_scene[1]["profile"] == "HEA300"
