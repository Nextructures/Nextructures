from typing import Dict
from .drawing_engine import DrawingEngine, ViewProjection, ViewType

class TitleBlock:
    """Parametric Title Block generator compatible with standard Tekla attributes."""
    def __init__(self, engine: DrawingEngine):
        self.engine = engine
        self.attributes = {
            "project_name": "New Project",
            "project_number": "00000",
            "designer": "Engineer",
            "date": "2024-01-01",
            "scale": "1:100",
            "drawing_mark": "GA-01",
            "revision": "0"
        }
        
    def set_attributes(self, attrs: Dict[str, str]):
        self.attributes.update(attrs)
        
    def draw(self):
        """Draws the title block in the bottom-right corner of the sheet."""
        width = 200
        height = 100
        sheet = self.engine.sheet
        
        # Origin at bottom right of printable area
        rect = sheet.printable_rect()
        # Create an unscaled absolute view for the title block
        tb_view = ViewProjection(ViewType.TOP, scale=1.0)
        # Assuming origin is bottom-left and positive Y is down in drawing engine coordinates
        x0 = rect.right() - width
        y0 = rect.bottom() - height
        
        # Outer box
        self.engine.add_line((x0, y0, 0), (x0 + width, y0, 0), tb_view, width=1.0)
        self.engine.add_line((x0, y0, 0), (x0, y0 + height, 0), tb_view, width=1.0)
        self.engine.add_line((x0 + width, y0, 0), (x0 + width, y0 + height, 0), tb_view, width=1.0)
        self.engine.add_line((x0, y0 + height, 0), (x0 + width, y0 + height, 0), tb_view, width=1.0)
        
        # Dividers
        self.engine.add_line((x0, y0 + 30, 0), (x0 + width, y0 + 30, 0), tb_view, width=0.5)
        self.engine.add_line((x0, y0 + 60, 0), (x0 + width, y0 + 60, 0), tb_view, width=0.5)
        
        # Text entries
        self.engine.add_text("PROJECT: " + self.attributes["project_name"], (x0 + 5, y0 + 15, 0), tb_view, font_size=10.0)
        self.engine.add_text("NO: " + self.attributes["project_number"], (x0 + 150, y0 + 15, 0), tb_view, font_size=10.0)
        
        self.engine.add_text("DRAWING: " + self.attributes["drawing_mark"], (x0 + 5, y0 + 45, 0), tb_view, font_size=14.0)
        self.engine.add_text("REV: " + self.attributes["revision"], (x0 + 150, y0 + 45, 0), tb_view, font_size=12.0)
        
        self.engine.add_text("BY: " + self.attributes["designer"], (x0 + 5, y0 + 75, 0), tb_view, font_size=8.0)
        self.engine.add_text("SCALE: " + self.attributes["scale"], (x0 + 80, y0 + 75, 0), tb_view, font_size=8.0)
        self.engine.add_text("DATE: " + self.attributes["date"], (x0 + 150, y0 + 75, 0), tb_view, font_size=8.0)
        
        self.engine.add_view(tb_view)
