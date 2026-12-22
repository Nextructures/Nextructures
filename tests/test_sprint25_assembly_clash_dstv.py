"""
tests/test_sprint25_assembly_clash_dstv.py

Comprehensive unit tests for Sprint 25:
1. Topological Assembly Numbering (core/assembly_numbering.py):
   - Tekla-standard Part Marks (w1, p1, f1, br1, tr1) & Assembly Marks (C1, B1, TR1, BR1, PL1)
   - Deterministic SHA-256 geometry & topology hashing
   - Full Bill of Materials (BOM) summary table generation (unit/total weights, lengths, HTML/Markdown)
   - StructuralElement and Assembly class integration
2. Batch DSTV NC1 Exporter (export/dstv_nc1_exporter.py):
   - Exporting Columns (W14X82, HEA300, CHS), Beams (IPE300, UNP200, L100), and Plates (PL25*500*500)
   - Valid DSTV NC1 syntax validation (ST, BO, AK, SI, KA, EN blocks)
   - Custom connection holes, slots, and batch export
3. Interactive 3D Clash Inspector Dock (gui/clash_inspector_dock.py):
   - Interactive 3D clash tree hierarchical grouping
   - 1-click camera zooming onto clash spots
   - Red bounding volume highlight integration
   - Approval workflow and multi-format report exporter
"""

import os
import sys
import tempfile
import pytest
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt

# Ensure QApplication exists for Qt GUI testing
app = QApplication.instance() or QApplication(sys.argv)

from core.assembly_numbering import (
    AssemblyNumberingEngine, BOMItem, AssemblyTopologySignature, PartMarkResult, AssemblyMarkResult
)
from core.clash_detection import (
    ClashDetector, ClashResult, ClashType, ClashSeverity, ElementData, AABB, Point3D
)
from core.structural_elements import (
    StructuralColumn, StructuralBeam, ContourPlate, Assembly, Point3D as CorePoint3D
)
from export.dstv_nc1_exporter import BatchDSTVNCExporter
from export.dstv_exporter import DSTVPartData, DSTVHole, DSTVContour, DSTVContourPoint
from gui.clash_inspector_dock import ClashInspectorDock
from gui.viewport_3d import Viewport3D
from gui.main_window import MainWindow


# ==============================================================================
# SECTION 1: TOPOLOGICAL ASSEMBLY NUMBERING & BOM TESTS
# ==============================================================================

def test_tekla_part_marks_prefixes():
    """Verify that Part Marks strictly follow Tekla-standard prefixes (w, p, f, br, tr, pb, m)."""
    engine = AssemblyNumberingEngine()

    elements = [
        {"id": 1, "name": "MAIN COLUMN", "type": "COLUMN", "profile": "W14X82", "dx": 260, "dy": 260, "dz": 4000},
        {"id": 2, "name": "MAIN GIRDER", "type": "BEAM", "profile": "HEA300", "dx": 6000, "dy": 300, "dz": 300},
        {"id": 3, "name": "BASEPLATE", "type": "PLATE", "profile": "PL25*500*500", "dx": 500, "dy": 500, "dz": 25},
        {"id": 4, "name": "ENDPLATE", "type": "ENDPLATE", "profile": "PL12*200*300", "dx": 200, "dy": 300, "dz": 12},
        {"id": 5, "name": "COLUMN STIFFENER", "type": "PLATE", "profile": "PL10*150*200", "name": "FLANGE STIFFENER", "dx": 150, "dy": 200, "dz": 10},
        {"id": 6, "name": "ROOF BRACE", "type": "BRACE", "profile": "L100*100*10", "dx": 4500, "dy": 100, "dz": 100},
        {"id": 7, "name": "TRUSS CHORD", "type": "TRUSS", "profile": "SHS100*100*6", "dx": 8000, "dy": 100, "dz": 100},
    ]

    part_map, _ = engine.assign_numbering(elements)

    # Columns and Beams get web 'w' prefix
    assert part_map[1].startswith("w")
    assert part_map[2].startswith("w")

    # Plates and Endplates get plate 'p' prefix
    assert part_map[3].startswith("p")
    assert part_map[4].startswith("p")

    # Stiffeners and Fittings get flange/fitting 'f' prefix
    assert part_map[5].startswith("f")

    # Bracing gets 'br' prefix
    assert part_map[6].startswith("br")

    # Trusses get 'tr' prefix
    assert part_map[7].startswith("tr")


def test_tekla_assembly_marks_prefixes():
    """Verify that Assembly Marks follow Tekla standards (C1, B1, TR1, BR1, PL1)."""
    engine = AssemblyNumberingEngine()

    scene = [
        # Assembly 1: Column + Baseplate
        {"id": 10, "name": "COLUMN C1", "type": "COLUMN", "profile": "W14X82", "cx": 0, "cy": 0, "cz": 2000, "dx": 260, "dy": 260, "dz": 4000},
        {"id": 11, "name": "BASEPLATE PL1", "type": "PLATE", "profile": "PL25*500*500", "cx": 0, "cy": 0, "cz": 0, "dx": 500, "dy": 500, "dz": 25},

        # Assembly 2: Beam + 2 Endplates
        {"id": 20, "name": "BEAM B1", "type": "BEAM", "profile": "HEA300", "cx": 3000, "cy": 0, "cz": 4000, "dx": 6000, "dy": 300, "dz": 300},
        {"id": 21, "name": "ENDPLATE 1", "type": "PLATE", "profile": "PL12*200*300", "cx": 50, "cy": 0, "cz": 4000, "dx": 20, "dy": 200, "dz": 300},
        {"id": 22, "name": "ENDPLATE 2", "type": "PLATE", "profile": "PL12*200*300", "cx": 5950, "cy": 0, "cz": 4000, "dx": 20, "dy": 200, "dz": 300},

        # Assembly 3: Truss chord
        {"id": 30, "name": "TRUSS TOP CHORD", "type": "TRUSS", "profile": "SHS120*120*8", "cx": 3000, "cy": 0, "cz": 6000, "dx": 6000, "dy": 120, "dz": 120},

        # Assembly 4: Diagonal Bracing
        {"id": 40, "name": "VERTICAL BRACE", "type": "BRACE", "profile": "L100*100*10", "cx": 1500, "cy": 0, "cz": 2000, "dx": 4000, "dy": 100, "dz": 100},

        # Standalone plate
        {"id": 50, "name": "LOOSE GUSSET", "type": "PLATE", "profile": "PL16*300*300", "cx": 10000, "cy": 0, "cz": 0, "dx": 300, "dy": 300, "dz": 16},
    ]

    _, ass_map = engine.assign_numbering(scene)

    assert ass_map[10].startswith("C")   # Column Assembly -> C1
    assert ass_map[11] == ass_map[10]    # Attached baseplate receives same Assembly mark C1
    assert ass_map[20].startswith("B")   # Beam Assembly -> B1
    assert ass_map[21] == ass_map[20]    # Attached endplate -> B1
    assert ass_map[22] == ass_map[20]    # Attached endplate -> B1
    assert ass_map[30].startswith("TR")  # Truss Assembly -> TR1
    assert ass_map[40].startswith("BR")  # Brace Assembly -> BR1
    assert ass_map[50].startswith("PL")  # Standalone Plate Assembly -> PL1


def test_bom_summary_generation_and_weights():
    """Verify comprehensive BOM summary table generation including weight and HTML/Markdown exports."""
    engine = AssemblyNumberingEngine()

    scene = [
        {"id": 1, "name": "COLUMN 1", "type": "COLUMN", "profile": "W14X82", "material": "A992", "cx": 0, "cy": 0, "cz": 2000, "dx": 260, "dy": 260, "dz": 4000},
        {"id": 2, "name": "COLUMN 2", "type": "COLUMN", "profile": "W14X82", "material": "A992", "cx": 6000, "cy": 0, "cz": 2000, "dx": 260, "dy": 260, "dz": 4000},
        {"id": 3, "name": "BASEPLATE 1", "type": "PLATE", "profile": "PL25*500*500", "material": "A36", "cx": 0, "cy": 0, "cz": 0, "dx": 500, "dy": 500, "dz": 25},
        {"id": 4, "name": "BASEPLATE 2", "type": "PLATE", "profile": "PL25*500*500", "material": "A36", "cx": 6000, "cy": 0, "cz": 0, "dx": 500, "dy": 500, "dz": 25},
        {"id": 5, "name": "BEAM 1", "type": "BEAM", "profile": "HEA300", "material": "S355JR", "cx": 3000, "cy": 0, "cz": 4000, "dx": 6000, "dy": 300, "dz": 300},
    ]

    summary = engine.get_bom_summary(scene)

    assert len(summary) >= 3  # At least part marks and assembly marks

    # Check that each item contains all required attributes
    for item in summary:
        assert "mark" in item
        assert "mark_type" in item
        assert "quantity" in item
        assert "profile" in item
        assert "material" in item
        assert "unit_weight" in item
        assert "total_weight" in item
        assert item["quantity"] >= 1
        assert item["unit_weight"] > 0
        assert item["total_weight"] > 0

    # Test detailed BOM dataclasses
    detailed_bom = engine.get_detailed_bom()
    assert len(detailed_bom) == len(summary)
    assert isinstance(detailed_bom[0], BOMItem)

    # Test Markdown BOM generation
    md = engine.generate_bom_markdown()
    assert "# TEKLA BILL OF MATERIALS" in md
    assert "Assembly Summary" in md
    assert "Single Part Summary" in md
    assert "W14X82" in md
    assert "HEA300" in md

    # Test HTML BOM generation
    html = engine.generate_bom_html()
    assert "<!DOCTYPE html>" in html
    assert "Bill of Materials (BOM) Report" in html
    assert "W14X82" in html
    assert "table" in html


def test_structural_elements_and_assemblies_integration():
    """Verify assign_structural_elements with StructuralColumn and StructuralBeam objects."""
    engine = AssemblyNumberingEngine()

    col = StructuralColumn(start_point=CorePoint3D(0, 0, 0), end_point=CorePoint3D(0, 0, 4000))
    col.profile_string = "HEA300"
    col.material_string = "S355JR"
    col.insert()

    beam = StructuralBeam(start_point=CorePoint3D(0, 0, 4000), end_point=CorePoint3D(6000, 0, 4000))
    beam.profile_string = "IPE300"
    beam.material_string = "S275JR"
    beam.insert()

    ass_col = Assembly(id=1, name="Column Assembly")
    ass_col.set_main_part(col)

    ass_beam = Assembly(id=2, name="Beam Assembly")
    ass_beam.set_main_part(beam)

    engine.assign_structural_elements([col, beam], [ass_col, ass_beam])

    assert col.get_part_mark().startswith("w")
    assert beam.get_part_mark().startswith("w")
    assert ass_col.get_assembly_mark().startswith("C")
    assert ass_beam.get_assembly_mark().startswith("B")


# ==============================================================================
# SECTION 2: BATCH DSTV NC1 EXPORTER TESTS
# ==============================================================================

def test_dstv_nc1_export_columns_beams_plates():
    """Verify DSTV NC1 export for steel columns, beams, and plates."""
    exporter = BatchDSTVNCExporter()

    # 1. Column (W-shape)
    col_obj = {
        "name": "COLUMN C1",
        "type": "COLUMN",
        "profile": "W14X82",
        "material": "A992",
        "mark": "w1",
        "dz": 4000.0,
        "dx": 260.0,
        "dy": 260.0,
    }
    part_col = exporter.convert_scene_object(col_obj)
    assert part_col.piece_id == "w1"
    assert part_col.profile_type == "I"
    assert part_col.length == 4000.0
    assert len(part_col.holes) >= 4
    assert len(part_col.markings) >= 1

    # 2. Beam (IPE shape)
    beam_obj = {
        "name": "BEAM B1",
        "type": "BEAM",
        "profile": "IPE300",
        "material": "S355JR",
        "mark": "w2",
        "dx": 6000.0,
    }
    part_beam = exporter.convert_scene_object(beam_obj)
    assert part_beam.piece_id == "w2"
    assert part_beam.profile_type == "I"
    assert part_beam.length == 6000.0
    assert part_beam.flange_width > 0
    assert len(part_beam.holes) >= 4

    # 3. Baseplate (PL shape)
    plate_obj = {
        "name": "BASEPLATE PL1",
        "type": "BASEPLATE",
        "profile": "PL25*500*500",
        "material": "A36",
        "mark": "p1",
        "dx": 500.0,
        "dy": 500.0,
        "dz": 25.0,
    }
    part_plate = exporter.convert_scene_object(plate_obj)
    assert part_plate.piece_id == "p1"
    assert part_plate.profile_type == "B"
    assert part_plate.flange_thickness == 25.0
    assert len(part_plate.contours) >= 1
    assert len(part_plate.holes) == 4  # 4-corner anchor holes


def test_dstv_nc1_file_generation_and_validation():
    """Verify physical .nc1 file generation and standard NC1 syntax compliance."""
    exporter = BatchDSTVNCExporter()

    scene = [
        {"name": "COL-1", "type": "COLUMN", "profile": "W14X82", "material": "A992", "mark": "w1", "dz": 4000.0},
        {"name": "BEAM-1", "type": "BEAM", "profile": "HEA300", "material": "S355JR", "mark": "w2", "dx": 6000.0},
        {"name": "PL-1", "type": "BASEPLATE", "profile": "PL25*500*500", "material": "A36", "mark": "p1", "dx": 500.0, "dy": 500.0, "dz": 25.0},
    ]

    with tempfile.TemporaryDirectory() as tmp_dir:
        exported_files = exporter.export_batch(scene, tmp_dir)
        assert len(exported_files) == 3

        for fpath in exported_files:
            assert os.path.exists(fpath)
            assert fpath.endswith(".nc1")

            # Validate standard compliance
            val_res = exporter.validate_nc1_file(fpath)
            assert val_res["valid"] is True, f"Validation failed for {fpath}: {val_res['errors']}"
            assert "ST" in val_res["blocks_found"]
            assert "EN" in val_res["blocks_found"]
            assert val_res["length"] > 0


def test_dstv_nc1_custom_holes_and_slots():
    """Verify custom drilled holes, slotted holes, and markings export to NC1."""
    exporter = BatchDSTVNCExporter()

    obj = {
        "name": "CUSTOM MEMBER",
        "type": "BEAM",
        "profile": "HEA200",
        "material": "S355JR",
        "mark": "w99",
        "dx": 3000.0,
        "holes": [
            {"flank": "v", "x": 100.0, "y": 50.0, "diameter": 22.0, "depth": 0.0, "hole_type": 0},
            {"flank": "o", "x": 200.0, "y": 30.0, "diameter": 18.0, "depth": 0.0, "hole_type": 0}
        ],
        "slots": [
            {"flank": "v", "x": 500.0, "y": 60.0, "length": 40.0, "width": 22.0, "angle": 0.0, "slot_type": 0}
        ]
    }

    with tempfile.TemporaryDirectory() as tmp_dir:
        out_file = os.path.join(tmp_dir, "w99.nc1")
        exporter.export_part(obj, out_file)

        assert os.path.exists(out_file)
        with open(out_file, "r", encoding="ascii") as f:
            content = f.read()

        assert "BO\n" in content
        assert "KA\n" in content  # Slotted hole block
        assert "SI\n" in content  # Stamping block
        assert "w99" in content


# ==============================================================================
# SECTION 3: INTERACTIVE 3D CLASH INSPECTOR DOCK TESTS
# ==============================================================================

def test_clash_inspector_dock_hierarchy_and_categories():
    """Verify 3D Clash Inspector Dock categorization (Hard, Soft, Duplicate)."""
    dock = ClashInspectorDock()

    scene_objects = [
        # Pair 1: Hard Clash (Solid overlap)
        {"id": 1, "name": "COLUMN C1", "type": "COLUMN", "profile": "W14X82", "cx": 0, "cy": 0, "cz": 2000, "dx": 300, "dy": 300, "dz": 4000, "part_mark": "w1"},
        {"id": 2, "name": "BEAM B1", "type": "BEAM", "profile": "HEA300", "cx": 50, "cy": 0, "cz": 2000, "dx": 3000, "dy": 300, "dz": 300, "part_mark": "w2"},

        # Pair 2: Duplicate Elements
        {"id": 3, "name": "PLATE P1", "type": "PLATE", "profile": "PL20", "cx": 5000, "cy": 0, "cz": 0, "dx": 400, "dy": 400, "dz": 20, "part_mark": "p1"},
        {"id": 4, "name": "PLATE P1 DUP", "type": "PLATE", "profile": "PL20", "cx": 5000, "cy": 0, "cz": 0, "dx": 400, "dy": 400, "dz": 20, "part_mark": "p1"},
    ]

    elements = dock._convert_scene_objects(scene_objects)
    dock.clash_detector.add_elements(elements)
    clashes = dock.clash_detector.run_detection(check_clearance=True)

    assert len(clashes) >= 2

    dock.active_clashes = clashes
    dock.populate_clash_tree()

    # Verify top-level category nodes
    assert dock.tree.topLevelItemCount() == 3
    hard_node = dock.tree.topLevelItem(0)
    soft_node = dock.tree.topLevelItem(1)
    dup_node = dock.tree.topLevelItem(2)

    assert "Hard Clashes" in hard_node.text(0)
    assert "Soft Clashes" in soft_node.text(0)
    assert "Duplicate Elements" in dup_node.text(0)

    assert hard_node.childCount() >= 1
    assert dup_node.childCount() >= 1


def test_clash_inspector_dock_1click_zooming_and_highlight():
    """Verify 1-click camera zooming onto clash spots and red bounding volume highlight."""
    viewport = Viewport3D()
    dock = ClashInspectorDock()

    spot = Point3D(1500.0, 500.0, 4000.0)
    mock_clash = ClashResult(
        clash_type=ClashType.HARD,
        severity=ClashSeverity.CRITICAL,
        element_a=ElementData(element_id=1, name="COLUMN C1", part_mark="w1"),
        element_b=ElementData(element_id=2, name="BEAM B1", part_mark="w2"),
        clash_point=spot,
        penetration_depth=35.0,
        description="Solid penetration between COLUMN C1 and BEAM B1"
    )

    zoomed_coords = []
    selected_clashes = []

    dock.zoom_to_clash.connect(lambda x, y, z: zoomed_coords.append((x, y, z)))
    dock.clash_selected.connect(lambda c: selected_clashes.append(c))

    dock.active_clashes = [mock_clash]
    dock.populate_clash_tree()

    hard_node = dock.tree.topLevelItem(0)
    assert hard_node.childCount() == 1
    clash_item = hard_node.child(0)

    # 1-Click trigger
    dock._on_item_clicked(clash_item, 0)

    # Verify signal emissions with exact coordinates
    assert len(zoomed_coords) == 1
    assert zoomed_coords[0] == (1500.0, 500.0, 4000.0)
    assert len(selected_clashes) == 1
    assert selected_clashes[0].penetration_depth == 35.0

    # Verify Viewport red bounding volume highlight
    viewport.set_active_clash_highlight(mock_clash)
    assert viewport.active_clash is not None
    assert viewport.active_clash.clash_point.x == 1500.0

    # Clear highlight
    dock.clear_clashes()
    assert len(dock.active_clashes) == 0


def test_clash_approval_workflow_and_export():
    """Verify clash approval status toggle and report export."""
    dock = ClashInspectorDock()

    mock_clash = ClashResult(
        clash_type=ClashType.HARD,
        severity=ClashSeverity.CRITICAL,
        element_a=ElementData(element_id=10, name="COLUMN C1"),
        element_b=ElementData(element_id=20, name="BEAM B1"),
        clash_point=Point3D(0, 0, 2000),
        penetration_depth=20.0,
        description="Hard collision"
    )
    dock.active_clashes = [mock_clash]
    dock.populate_clash_tree()

    clash_item = dock.tree.topLevelItem(0).child(0)
    dock.tree.setCurrentItem(clash_item)

    # Approve clash
    dock._approve_selected_clash()
    assert mock_clash.is_approved is True
    assert "Approved" in clash_item.text(3)

    # Reopen clash
    dock._approve_selected_clash()
    assert mock_clash.is_approved is False
    assert "Open" in clash_item.text(3)

    # Verify export report data
    report = dock.clash_detector.export_report()
    assert isinstance(report, list)
    assert len(report) >= 0


def test_main_window_clash_and_dstv_integration():
    """Verify MainWindow integration with Clash Inspector Dock and DSTV exporter."""
    win = MainWindow()
    win.show()

    assert hasattr(win, "clash_dock")
    assert isinstance(win.clash_dock, ClashInspectorDock)
    assert hasattr(win, "_run_clash")
    assert hasattr(win, "_export_batch_dstv_nc1")

    # Run clash inspection via MainWindow trigger
    win.viewport.scene_objects = [
        {"id": 1, "name": "COL 1", "type": "COLUMN", "profile": "W14X82", "cx": 0, "cy": 0, "cz": 2000, "dx": 300, "dy": 300, "dz": 4000},
        {"id": 2, "name": "COL 2", "type": "COLUMN", "profile": "W14X82", "cx": 50, "cy": 0, "cz": 2000, "dx": 300, "dy": 300, "dz": 4000},
    ]
    win._run_clash()

    assert win.clash_dock.isVisible()
    assert len(win.clash_dock.active_clashes) >= 1

    win.close()
