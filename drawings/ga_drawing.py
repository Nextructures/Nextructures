from typing import List, Optional
from PySide6.QtCore import Qt, QPointF
from .drawing_engine import DrawingEngine, ViewProjection, ViewType, DrawingSheet, PaperSize

class GeneralArrangementDrawing:
    """Handles General Arrangement (GA) drawings for site erection."""
    def __init__(self, output_path: str):
        self.engine = DrawingEngine(output_path)
        self.engine.sheet = DrawingSheet(PaperSize.A0, landscape=True)
        self.plan_views: List[ViewProjection] = []
        self.elevations: List[ViewProjection] = []
        self.grid_lines: List[dict] = []
        
    def add_plan_view(self, z_level: float, scale: float = 1/100) -> ViewProjection:
        """Generates a plan view at a specific elevation."""
        view = ViewProjection(ViewType.TOP, scale=scale)
        # Position view in sheet
        view.origin = QPointF(100, 100)
        self.plan_views.append(view)
        self.engine.add_view(view)
        return view
        
    def add_elevation_view(self, grid_label: str, scale: float = 1/100) -> ViewProjection:
        """Generates an elevation view along a specific grid line."""
        view = ViewProjection(ViewType.FRONT, scale=scale)
        view.origin = QPointF(500, 100)
        self.elevations.append(view)
        self.engine.add_view(view)
        return view
        
    def generate_grid_lines(self, view: ViewProjection, grids: List[dict]):
        """Adds structural grid lines and callouts to the view."""
        for grid in grids:
            # grid expects {"label": str, "start": (x,y,z), "end": (x,y,z)}
            self.engine.add_line(grid["start"], grid["end"], view, width=0.5, style=Qt.DashDotLine)
            
            # Grid callout bubbles
            self.engine.add_text(grid["label"], grid["start"], view, font_size=14.0)
            self.engine.add_text(grid["label"], grid["end"], view, font_size=14.0)
            
    def add_elevation_mark(self, view: ViewProjection, level: float, pos: tuple):
        """Places an elevation mark at a specific location."""
        label = f"+{level:.0f}" if level > 0 else f"{level:.0f}"
        self.engine.add_text(label, pos, view, font_size=10.0)
        # Add triangle symbol logic here
        
    def add_assembly_key(self, view: ViewProjection, assembly_mark: str, start: tuple, end: tuple):
        """Draws the main structural element with its assembly mark."""
        self.engine.add_line(start, end, view, width=1.5)
        mid_x = (start[0] + end[0]) / 2
        mid_y = (start[1] + end[1]) / 2
        mid_z = (start[2] + end[2]) / 2
        self.engine.add_text(assembly_mark, (mid_x, mid_y, mid_z), view, font_size=8.0)
        
    def render(self):
        """Render the complete GA drawing."""
        self.engine.render()
