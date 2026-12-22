"""
test_sprint17_numbering_clash.py

Unit tests for Sprint 17:
- Topological Assembly Numbering Engine (core/assembly_numbering.py)
- Interactive 3D Clash Inspector Tree Dock (gui/clash_inspector_dock.py)
- MainWindow Ctrl+Shift+C & Numbering wiring
"""

import sys
import pytest
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QColor

from core.assembly_numbering import AssemblyNumberingEngine, PartMarkResult, AssemblyMarkResult
from core.clash_detection import ClashType, ClashSeverity
from core.structural_elements import StructuralColumn, StructuralBeam, ContourPlate, Assembly, Point3D
from gui.clash_inspector_dock import ClashInspectorDock
from gui.main_window import MainWindow

app = QApplication.instance() or QApplication(sys.argv)


def test_topological_assembly_numbering_identical_parts():
    """Verify that identical parts receive identical Part Marks (w1, p1, f1)."""
    engine = AssemblyNumberingEngine()

    scene_objects = [
        {
            "id": 1,
            "name": "COLUMN C1",
            "type": "COLUMN",
            "profile": "W14X82",
            "material": "A992",
            "cx": 0, "cy": 0, "cz": 2000,
            "dx": 260, "dy": 260, "dz": 4000
        },
        {
            "id": 2,
            "name": "COLUMN C2",
            "type": "COLUMN",
            "profile": "W14X82",
            "material": "A992",
            "cx": 3000, "cy": 0, "cz": 2000,
            "dx": 260, "dy": 260, "dz": 4000
        },
        {
            "id": 3,
            "name": "BASEPLATE PL1",
            "type": "PLATE",
            "profile": "PL25*500*500",
            "material": "A36",
            "cx": 0, "cy": 0, "cz": -12.5,
            "dx": 500, "dy": 500, "dz": 25
        },
        {
            "id": 4,
            "name": "BASEPLATE PL2",
            "type": "PLATE",
            "profile": "PL25*500*500",
            "material": "A36",
            "cx": 3000, "cy": 0, "cz": -12.5,
            "dx": 500, "dy": 500, "dz": 25
        }
    ]

    part_map, ass_map = engine.assign_numbering(scene_objects)

    # Identical Columns get the same Part Mark (e.g. 'w1')
    assert part_map[1] == part_map[2]
    assert part_map[1].startswith("w")

    # Identical Plates get the same Part Mark (e.g. 'p1')
    assert part_map[3] == part_map[4]
    assert part_map[3].startswith("p")

    # Identical Column Assemblies (Column + Baseplate) get identical Assembly Mark (e.g. 'C1')
    assert ass_map[1] == ass_map[2]
    assert ass_map[1].startswith("C")

    # Verify BOM summary
    summary = engine.get_bom_summary()
    assert len(summary) >= 2


def test_topological_assembly_numbering_different_assemblies():
    """Verify distinct Assembly Marks for non-identical structural assemblies."""
    engine = AssemblyNumberingEngine()

    scene_objects = [
        # Assembly 1: Column C1 (W14X82) + Baseplate
        {
            "id": 101, "name": "COLUMN C1", "type": "COLUMN", "profile": "W14X82", "material": "A992",
            "cx": 0, "cy": 0, "cz": 2000, "dx": 260, "dy": 260, "dz": 4000
        },
        {
            "id": 102, "name": "BASEPLATE PL1", "type": "PLATE", "profile": "PL25*500*500", "material": "A36",
            "cx": 0, "cy": 0, "cz": -12.5, "dx": 500, "dy": 500, "dz": 25
        },

        # Assembly 2: Column C2 (W14X120 - different profile) + Baseplate
        {
            "id": 201, "name": "COLUMN C2", "type": "COLUMN", "profile": "W14X120", "material": "A992",
            "cx": 6000, "cy": 0, "cz": 2000, "dx": 300, "dy": 300, "dz": 4000
        },
        {
            "id": 202, "name": "BASEPLATE PL2", "type": "PLATE", "profile": "PL25*500*500", "material": "A36",
            "cx": 6000, "cy": 0, "cz": -12.5, "dx": 500, "dy": 500, "dz": 25
        }
    ]

    part_map, ass_map = engine.assign_numbering(scene_objects)

    # Columns with different profiles get distinct Part Marks (w1 vs w2)
    assert part_map[101] != part_map[201]

    # Different assemblies get distinct Assembly Marks (C1 vs C2)
    assert ass_map[101] != ass_map[201]


def test_structural_elements_numbering():
    """Verify AssemblyNumberingEngine compatibility with core.structural_elements."""
    engine = AssemblyNumberingEngine()

    col1 = StructuralColumn(start_point=Point3D(0, 0, 0), end_point=Point3D(0, 0, 4000))
    col1.profile_string = "W14X82"
    col1.material_string = "A992"
    col1.insert()

    col2 = StructuralColumn(start_point=Point3D(6000, 0, 0), end_point=Point3D(6000, 0, 4000))
    col2.profile_string = "W14X82"
    col2.material_string = "A992"
    col2.insert()

    ass1 = Assembly(id=1, name="Column Assembly 1")
    ass1.set_main_part(col1)

    ass2 = Assembly(id=2, name="Column Assembly 2")
    ass2.set_main_part(col2)

    engine.assign_structural_elements([col1, col2], [ass1, ass2])

    assert col1.get_part_mark() == col2.get_part_mark()
    assert col1.get_part_mark().startswith("w")
    assert ass1.get_assembly_mark() == ass2.get_assembly_mark()
    assert ass1.get_assembly_mark().startswith("C")


def test_clash_inspector_dock_detection_and_tree():
    """Test Interactive 3D Clash Inspector Dock widget detection and tree population."""
    dock = ClashInspectorDock()

    # Create two overlapping beams (Hard Clash)
    mock_scene_objects = [
        {
            "id": 10, "name": "BEAM B1", "type": "BEAM", "profile": "HEA300", "material": "S355JR",
            "cx": 1000, "cy": 0, "cz": 4000, "dx": 3000, "dy": 200, "dz": 300
        },
        {
            "id": 11, "name": "BEAM B2", "type": "BEAM", "profile": "HEA300", "material": "S355JR",
            "cx": 1100, "cy": 50, "cz": 4000, "dx": 3000, "dy": 200, "dz": 300
        }
    ]

    elements = dock._convert_scene_objects(mock_scene_objects)
    dock.clash_detector.add_elements(elements)
    clashes = dock.clash_detector.run_detection(check_clearance=True)

    assert len(clashes) >= 1
    assert clashes[0].clash_type in (ClashType.HARD, ClashType.DUPLICATE)

    dock.active_clashes = clashes
    dock.populate_clash_tree()

    assert dock.tree.topLevelItemCount() == 3
    # Check item selection signal
    zoomed_spot = []
    dock.zoom_to_clash.connect(lambda x, y, z: zoomed_spot.append((x, y, z)))

    hard_node = dock.tree.topLevelItem(0)
    if hard_node.childCount() > 0:
        first_clash_item = hard_node.child(0)
        dock._on_item_clicked(first_clash_item, 0)
        assert len(zoomed_spot) == 1

        # Test approval workflow
        dock.tree.setCurrentItem(first_clash_item)
        dock._approve_selected_clash()
        assert "Approved" in first_clash_item.text(3)


def test_main_window_wiring_and_shortcuts():
    """Test MainWindow wiring for Ctrl+Shift+C and Numbering engine execution."""
    win = MainWindow()
    win.show()

    assert hasattr(win, "clash_dock")
    assert isinstance(win.clash_dock, ClashInspectorDock)

    # Populate sample elements into MainWindow viewport
    win.viewport.scene_objects = [
        {
            "id": 1, "name": "COLUMN C1", "type": "COLUMN", "profile": "W14X82", "material": "A992",
            "cx": 0, "cy": 0, "cz": 2000, "dx": 260, "dy": 260, "dz": 4000
        },
        {
            "id": 2, "name": "BEAM B1", "type": "BEAM", "profile": "HEA300", "material": "S355JR",
            "cx": 100, "cy": 0, "cz": 2000, "dx": 3000, "dy": 200, "dz": 300
        }
    ]

    # Test Numbering Action
    win._run_numbering()
    assert "part_mark" in win.viewport.scene_objects[0]
    assert "assembly_mark" in win.viewport.scene_objects[0]

    # Test Clash Action (Ctrl+Shift+C)
    win._run_clash()
    assert win.clash_dock.isVisible()
    assert len(win.clash_dock.active_clashes) >= 1

    win.close()
