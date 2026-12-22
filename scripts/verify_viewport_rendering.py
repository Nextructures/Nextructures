import sys as _sys
from pathlib import Path as _PathsPath
_openbim_root = _PathsPath(__file__).resolve().parent
while _openbim_root != _openbim_root.parent and not (_openbim_root / 'core' / 'paths.py').exists():
    _openbim_root = _openbim_root.parent
if str(_openbim_root) not in _sys.path:
    _sys.path.insert(0, str(_openbim_root))
from core.paths import ws_path
import sys, os
sys.path.insert(0, str(ws_path(r"OpenBIM")))

from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QImage, QPainter, QColor
from gui.viewport_3d import Viewport3D

app = QApplication.instance() or QApplication([])

vp = Viewport3D()
vp.resize(1024, 768)
vp.component_display_mode = "Rendered"
vp.zoom_factor = 2.0  # Zoomed in!

bolt_group = {
    "id": 1001,
    "name": "TEST BOLT GROUP",
    "type": "BOLT_GROUP",
    "bolt_size": 20.0,
    "bolt_standard": "ISO 4014",
    "grip_length": 40.0,
    "positions": [
        (0.0, 0.0, 0.0),
        (80.0, 0.0, 0.0),
        (0.0, 80.0, 0.0),
        (80.0, 80.0, 0.0)
    ],
    "cx": 40.0, "cy": 40.0, "cz": 0.0,
    "dx": 80.0, "dy": 80.0, "dz": 40.0
}

weld = {
    "id": 1002,
    "name": "TEST WELD",
    "type": "WELD",
    "size": 8.0,
    "start_pos": (-50.0, 150.0, 0.0),
    "end_pos": (150.0, 150.0, 0.0),
    "cx": 50.0, "cy": 150.0, "cz": 0.0,
    "dx": 200.0, "dy": 16.0, "dz": 16.0,
    "shop_weld": True,
    "weld_type": "FILLET"
}

vp.scene_objects = [bolt_group, weld]

img = QImage(1024, 768, QImage.Format.Format_ARGB32)
img.fill(QColor(15, 23, 42))

painter = QPainter(img)
vp.paintEvent = lambda event: None  # mock event
# Call internal paint routine
vp._precompute_camera_trig()

# Let's count calls or inspect what is drawn
print("Testing _draw_bolt_group...")
# Mock painter recording
draw_polygon_calls = []
orig_draw_polygon = painter.drawPolygon
def mock_draw_polygon(poly):
    draw_polygon_calls.append(len(poly))
    orig_draw_polygon(poly)
painter.drawPolygon = mock_draw_polygon

draw_point_calls = []
orig_draw_point = painter.drawPoint
def mock_draw_point(pt):
    draw_point_calls.append(pt)
    orig_draw_point(pt)
painter.drawPoint = mock_draw_point

vp._draw_bolt_group(painter, bolt_group)
print(f"Bolt group rendered with {len(draw_polygon_calls)} polygon faces, {len(draw_point_calls)} point calls.")

draw_weld_polygon_calls = []
def mock_draw_weld_poly(poly):
    draw_weld_polygon_calls.append(len(poly))
    orig_draw_polygon(poly)
painter.drawPolygon = mock_draw_weld_poly

vp._draw_weld(painter, weld)
print(f"Weld rendered with {len(draw_weld_polygon_calls)} polygon faces.")

painter.end()
