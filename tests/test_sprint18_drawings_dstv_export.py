"""
tests/test_sprint18_drawings_dstv_export.py

Unit tests for Sprint 18 features:
- Automated Shop Drawing Canvas (Assembly A-Drawings & Single-Part W-Drawings)
- Batch DSTV NC1 Exporter for CNC Drilling & Cutting
- MainWindow integration
"""

import os
import sys
import tempfile
import pytest
from PySide6.QtWidgets import QApplication

# Ensure QApplication instance exists for offscreen Qt testing
app = QApplication.instance() or QApplication(sys.argv)

from export.dstv_nc1_exporter import BatchDSTVNCExporter
from gui.dialogs.shop_drawing_canvas import ShopDrawingCanvasDialog, ShopDrawingCanvasWidget
from gui.main_window import MainWindow


def test_batch_dstv_nc_exporter_geometry_and_conversion():
    exporter = BatchDSTVNCExporter()
    
    # 1. Column scene object
    col_obj = {
        "name": "COLUMN C1",
        "type": "COLUMN",
        "profile": "W14X82",
        "material": "A992",
        "dz": 4000.0
    }
    part_col = exporter.convert_scene_object(col_obj)
    assert part_col.piece_id == "COLUMN"
    assert part_col.profile_type == "I"
    assert part_col.length == 4000.0
    assert len(part_col.holes) > 0
    assert len(part_col.markings) > 0

    # 2. Plate scene object
    plate_obj = {
        "name": "BASEPLATE PL1",
        "type": "BASEPLATE",
        "profile": "PL25*500*500",
        "material": "A36",
        "dx": 500.0,
        "dy": 500.0,
        "dz": 25.0
    }
    part_plate = exporter.convert_scene_object(plate_obj)
    assert part_plate.profile_type == "B"
    assert part_plate.flange_thickness == 25.0
    assert len(part_plate.contours) > 0


def test_batch_dstv_nc_exporter_file_generation():
    exporter = BatchDSTVNCExporter()
    scene = [
        {"name": "C1", "type": "COLUMN", "profile": "HEA300", "material": "S355JR", "dz": 4000.0},
        {"name": "B1", "type": "BEAM", "profile": "IPE300", "material": "S275JR", "dx": 6000.0},
        {"name": "PL1", "type": "PLATE", "profile": "PL20*400*400", "material": "A36", "dx": 400.0, "dy": 400.0, "dz": 20.0}
    ]

    with tempfile.TemporaryDirectory() as tmp_dir:
        exported_files = exporter.export_batch(scene, tmp_dir)
        assert len(exported_files) == 3
        
        for filepath in exported_files:
            assert os.path.exists(filepath)
            with open(filepath, "r", encoding="ascii") as f:
                content = f.read()
                # Verify standard DSTV NC1 syntax structure
                assert content.startswith("ST\n")
                assert "\nEN\n" in content or content.endswith("EN\n")
                assert "BO\n" in content  # Holes block


def test_shop_drawing_canvas_dialog_batch_generation():
    scene = [
        {"id": 1, "name": "COLUMN C1", "type": "COLUMN", "profile": "W14X82", "material": "A992", "dz": 4000.0},
        {"id": 2, "name": "BEAM B1", "type": "BEAM", "profile": "HEA300", "material": "S355JR", "dx": 6000.0}
    ]

    dlg = ShopDrawingCanvasDialog(scene_objects=scene)
    assert len(dlg.generated_drawings) >= 4  # A-C1, W-C1-1, A-B1, W-B1-1

    a_drawings = [m for m in dlg.generated_drawings.keys() if m.startswith("A-")]
    w_drawings = [m for m in dlg.generated_drawings.keys() if m.startswith("W-")]
    
    assert len(a_drawings) >= 2
    assert len(w_drawings) >= 2

    # Check sheet structure
    dwg_c1 = dlg.generated_drawings[a_drawings[0]]
    assert "drawing_number" in dwg_c1
    assert "bom_table" in dwg_c1
    assert "views" in dwg_c1
    assert "dimensions" in dwg_c1
    assert "part_marks" in dwg_c1
    assert "weld_callouts" in dwg_c1

    # Verify canvas graphics rendering
    canvas = dlg.canvas
    assert canvas is not None
    canvas.set_paper_size("A3")
    assert canvas.paper_size == "A3"
    canvas.set_paper_size("A1")
    assert canvas.paper_size == "A1"

    dlg.close()


def test_main_window_drawings_and_dstv_actions():
    win = MainWindow()
    assert hasattr(win, "_open_shop_drawing_canvas_dialog")
    assert hasattr(win, "_export_batch_dstv_nc1")

    # Test running exporter action with dialog suppressed
    with tempfile.TemporaryDirectory() as tmp_dir:
        exporter = BatchDSTVNCExporter()
        out_files = exporter.export_batch(win.viewport.scene_objects, tmp_dir)
        assert isinstance(out_files, list)

    win.close()
