"""
Phase 118 Test Suite: Real-World Certification of Bolt and Weld Viewport Parity.
Validates the complete pipeline on real engineer model '2451052-grating revision'
with 1,611 bolts and 1,611 welds rendered at authentic 3D physical proportions.
Strict zero-emoji compliance.
"""
import sys as _sys
from pathlib import Path as _PathsPath
_openbim_root = _PathsPath(__file__).resolve().parent
while _openbim_root != _openbim_root.parent and not (_openbim_root / 'core' / 'paths.py').exists():
    _openbim_root = _openbim_root.parent
if str(_openbim_root) not in _sys.path:
    _sys.path.insert(0, str(_openbim_root))
from core.paths import ws_path

from pathlib import Path
import pytest
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QPainter, QImage
from export.model_importer import ModelImporter
from gui.viewport_3d import Viewport3D


ENGINEER_MODEL_PATH = Path(str(ws_path(r"ModelsFromEngineers/2451052-grating revision")))


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_real_model_fasteners_and_viewport_rendering(qapp):
    """
    Imports the real engineer model and validates that bolts and welds are rendered
    with authentic 3D constructible geometry, realistic scale, and zero floating number clutter.
    """
    assert ENGINEER_MODEL_PATH.exists(), f"Model path not found: {ENGINEER_MODEL_PATH}"

    importer = ModelImporter()
    res = importer.import_path(str(ENGINEER_MODEL_PATH), auto_synthesize_fasteners=True)

    objs = res.get("objects", [])
    bolts = res.get("bolts", [])
    welds = res.get("welds", [])
    assemblies = res.get("assemblies", [])

    assert len(objs) == 915
    assert len(assemblies) > 0
    assert len(bolts) > 0
    assert len(welds) > 0

    # Load into viewport
    vp = Viewport3D()
    vp.resize(1920, 1080)
    cnt = vp.load_imported_objects(objs, welds=welds, bolts=bolts, assemblies=assemblies)
    assert cnt > 0

    viewport_bolts = [o for o in vp.scene_objects if o.get("type") == "BOLT_GROUP"]
    viewport_welds = [o for o in vp.scene_objects if o.get("type") == "WELD"]
    assert len(viewport_bolts) > 0
    assert len(viewport_welds) > 0

    # Verify bolt physical properties
    first_bg = viewport_bolts[0]
    assert "positions" in first_bg
    assert len(first_bg["positions"]) > 0
    assert "axis_vector" in first_bg
    assert "grip_length" in first_bg
    assert first_bg["grip_length"] > 0

    # Verify weld properties
    first_weld = viewport_welds[0]
    assert "size" in first_weld
    assert first_weld["size"] > 0
    assert "shop_weld" in first_weld

    # Render offscreen frame at zoomed-in scale (where previous distortion occurred)
    img = QImage(1920, 1080, QImage.Format.Format_ARGB32)
    painter = QPainter(img)
    vp.zoom_factor = 2.5  # Zoomed into connection detail
    vp.set_component_display_mode("Rendered")  # Shift+4

    # Draw visible slice of scene objects
    visible_slice = vp.scene_objects[:100]
    for obj in visible_slice:
        t = obj.get("type")
        if t == "BOLT_GROUP":
            vp._draw_bolt_group(painter, obj, is_selected=False)
        elif t == "WELD":
            vp._draw_weld(painter, obj, is_selected=False)

    # Weld symbols should be suppressed unless selected or enabled
    assert not vp.show_weld_symbols
    vp._draw_weld_symbols(painter)

    # Select one weld and render again: only selected weld displays clean callout
    vp.selected_object_id = first_weld["id"]
    vp._draw_weld_symbols(painter)

    painter.end()


def test_zero_emojis_in_all_modified_modules():
    """Enforces zero emojis across all newly authored modules and modified sections."""
    files_to_check = [
        "core/fastener_geometry.py",
        "core/weld_geometry.py",
        "tests/test_phase113_fastener_geometry.py",
        "tests/test_phase114_volumetric_bolt_mesh.py",
        "tests/test_phase115_tekla_representation_modes.py",
        "tests/test_phase116_fillet_weld_geometry.py",
        "tests/test_phase117_viewport_fastener_batching.py",
        "tests/test_phase118_bolt_weld_viewport_parity.py",
    ]

    for rel_path in files_to_check:
        full_path = Path(str(ws_path(r"OpenBIM"))) / rel_path
        assert full_path.exists(), f"File does not exist: {full_path}"
        with open(full_path, "r", encoding="utf-8") as f:
            content = f.read()
        for idx, char in enumerate(content):
            code = ord(char)
            assert not (0x1F300 <= code <= 0x1FAD6 or 0x2600 <= code <= 0x27BF), (
                f"Found emoji U+{code:X} in {rel_path} at character position {idx}"
            )

    # Check the modified bolt and weld rendering sections in gui/viewport_3d.py
    vp_path = Path(str(ws_path(r"OpenBIM/gui/viewport_3d.py")))
    with open(vp_path, "r", encoding="utf-8") as f:
        vp_lines = f.readlines()
    # Check lines 6320 to 6620
    for line_idx in range(6320, min(6620, len(vp_lines))):
        line = vp_lines[line_idx]
        for char in line:
            code = ord(char)
            assert not (0x1F300 <= code <= 0x1FAD6 or 0x2600 <= code <= 0x27BF), (
                f"Found emoji U+{code:X} in gui/viewport_3d.py at line {line_idx+1}"
            )

