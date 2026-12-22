import pytest
from PySide6.QtWidgets import QApplication
import sys

from drawings.drawing_engine import GADrawingGenerator, DrawingSheetData, DrawingViewSpot
from drawings.drawing_canvas import DrawingCanvasWidget, EditableDimensionItem, WeldSymbolItem, SectionCutLineItem, RevisionCloudItem
from drawings.drawing_workspace_window import DrawingWorkspaceWindow

app = QApplication.instance() or QApplication(sys.argv)

def test_drawing_engine():
    gen = GADrawingGenerator()
    data = gen.generate_ga_plan([{"id": 1, "name": "Column C1", "profile": "W14X82"}])
    assert "members" in data
    assert "sheet_size" in data
    assert len(data["members"]) > 0

    views = gen.generate_views([])
    assert len(views) == 4
    assert views[0].projection == "Plan"

def test_drawing_graphics_items():
    dim = EditableDimensionItem(0, 0, 100, 0, "100 mm")
    assert dim.text_item.toPlainText() == "100 mm"

    weld = WeldSymbolItem(50, 50, "a=6mm (Fillet)")
    assert weld is not None

    section = SectionCutLineItem(0, 0, 200, 0, "A-A")
    assert section is not None

    cloud = RevisionCloudItem(10, 10, 100, 50)
    assert cloud is not None

def test_drawing_canvas_and_workspace():
    canvas = DrawingCanvasWidget()
    gen = GADrawingGenerator()
    data = gen.generate_ga_plan([])
    canvas.load_drawing_data(data)
    
    win = DrawingWorkspaceWindow()
    assert win is not None
    win.canvas.load_drawing_data(data)
    win.close()
