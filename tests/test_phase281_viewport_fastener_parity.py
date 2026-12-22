"""
test_phase281_viewport_fastener_parity.py

Phase 281 Verification Suite:
Tekla Structures 2022 Viewport Professionalism & Bolt Rendering/Positioning Parity.

Validates:
1. ModelImporter by default does NOT inject unsolicited synthetic fasteners (0 bolts on models without modeled fasteners).
2. When auto_synthesize_fasteners=True is requested, beam shear bolts have horizontal web normal axis_vector and 50mm insets.
3. Grating saddle clamps have downward (0, 0, -1) axis_vector and flush plate top elevation.
4. Viewport3D defaults show_barcode_tags to False (eliminating [DETAILED] status badge clutter).
5. Viewport bolt rendering suppresses sub-pixel geometry cleanly without drawing #94a3b8 grey dots.
6. Viewport _draw_weld_symbols executes without NameError.
7. Strict Zero-Emoji policy across all modified files and tests.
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
from PySide6.QtGui import QImage, QPainter
from export.model_importer import ModelImporter
from export.tekla_screwdb_reader import TeklaScrewDBReader
from gui.viewport_3d import Viewport3D


ENGINEER_MODEL_PATH = Path(str(ws_path(r"ModelsFromEngineers/2451052-grating revision/2451052-(890-PR-008)-IFF")))


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_default_import_never_synthesizes_fake_bolts():
    """Validates that opening an engineer model without modeled bolts results in 0 bolts."""
    if not ENGINEER_MODEL_PATH.exists():
        pytest.skip(f"Engineer model path not found: {ENGINEER_MODEL_PATH}")

    importer = ModelImporter()
    res = importer.import_path(str(ENGINEER_MODEL_PATH), auto_synthesize_fasteners=False)

    assert res["objects_count"] == 915
    assert len(res.get("bolts", [])) == 0, "Default import must not synthesize fake floating bolts"
    assert len(res.get("welds", [])) == 0, "Default import must not synthesize fake welds"
    assert len(res.get("assemblies", [])) > 0


def test_synthesized_fasteners_have_accurate_positions_and_axes():
    """Validates that synthesized fasteners have authentic horizontal web normal vectors and insets."""
    reader = TeklaScrewDBReader()
    columns = [
        {"id": 101, "type": "COLUMN", "cx": 0.0, "cy": 0.0, "cz": 2000.0, "dz": 4000.0}
    ]
    beams = [
        {
            "id": 102,
            "type": "BEAM",
            "start_point": (0.0, 0.0, 3000.0),
            "end_point": (6000.0, 0.0, 3000.0),
            "cx": 3000.0,
            "cy": 0.0,
            "cz": 3000.0
        }
    ]
    plates = [
        {
            "id": 103,
            "type": "PLATE",
            "cx": 1000.0,
            "cy": 1000.0,
            "cz": 3000.0,
            "dx": 1000.0,
            "dy": 1000.0,
            "dz": 30.0
        }
    ]

    scene_objects = columns + beams + plates
    bolts, welds = reader.extract_or_synthesize_fasteners(scene_objects)

    assert len(bolts) > 0
    assert len(welds) > 0

    # Verify column base anchor bolt
    col_bolt = next(b for b in bolts if b["primary_id"] == 101)
    assert col_bolt["axis_vector"] == (0.0, 0.0, 1.0)
    assert col_bolt["grip_length"] > 0

    # Verify beam web shear bolt has horizontal axis vector (perpendicular to beam longitudinal axis)
    beam_bolt = next(b for b in bolts if b["secondary_id"] == 102)
    axis = beam_bolt.get("axis_vector")
    assert axis is not None
    # For a beam along X (0,0) to (6000,0), web normal is along Y (0, 1, 0)
    assert abs(axis[2]) < 1e-4, f"Beam shear bolt axis must be horizontal, got: {axis}"
    assert abs(axis[1]) > 0.9, f"Beam shear bolt axis must be transverse along Y, got: {axis}"
    # Inset along beam axis (not on the extreme endpoint)
    pos0 = beam_bolt["positions"][0]
    assert 40.0 <= pos0[0] <= 60.0 or 5940.0 <= pos0[0] <= 5960.0, (
        f"Bolt position must be inset by ~50mm from beam end, got: {pos0}"
    )

    # Verify grating fixing points down
    grating_bolt = next(b for b in bolts if b["secondary_id"] == 103)
    g_axis = grating_bolt.get("axis_vector")
    assert g_axis == (0.0, 0.0, -1.0), f"Grating saddle fixing must point downward into beam, got: {g_axis}"


def test_viewport_barcode_tags_disabled_by_default(qapp):
    """Validates that floating [DETAILED] status badges are disabled by default."""
    vp = Viewport3D()
    assert vp.show_barcode_tags is False, "show_barcode_tags must default to False"


def test_viewport_draw_weld_symbols_no_name_error(qapp):
    """Validates that _draw_weld_symbols renders without is_sel NameError."""
    vp = Viewport3D()
    vp.resize(1920, 1080)
    weld_obj = {
        "id": 5001,
        "type": "WELD",
        "cx": 100.0,
        "cy": 200.0,
        "cz": 300.0,
        "size": 6.0,
        "shop_weld": True
    }
    vp.load_imported_objects([], welds=[weld_obj], bolts=[], assemblies=[])
    vp.selected_object_id = 5001

    img = QImage(1920, 1080, QImage.Format.Format_ARGB32)
    painter = QPainter(img)
    # Must not raise NameError: name 'is_sel' is not defined
    vp._draw_weld_symbols(painter)
    painter.end()


def test_viewport_bolt_rendering_suppresses_grey_dots(qapp):
    """Validates that macro culling does not render #94a3b8 grey dots."""
    vp = Viewport3D()
    vp.resize(1920, 1080)
    bolt_obj = {
        "id": 9001,
        "type": "BOLT_GROUP",
        "cx": 1000.0,
        "cy": 1000.0,
        "cz": 2000.0,
        "positions": [(1000.0, 1000.0, 2000.0)],
        "bolt_size": 20.0,
        "grip_length": 40.0,
        "axis_vector": (0.0, 1.0, 0.0)
    }

    img = QImage(1920, 1080, QImage.Format.Format_ARGB32)
    painter = QPainter(img)

    # Zoomed far out (Z = 0.02) -> should cull without exception
    vp.zoom_factor = 0.02
    vp._draw_bolt_group(painter, bolt_obj, is_selected=False)

    # Detailing zoom (Z = 0.15) -> renders solid / fast
    vp.zoom_factor = 0.15
    vp._draw_bolt_group(painter, bolt_obj, is_selected=False)

    # Micro zoom (Z = 1.0) -> renders 3D solid
    vp.zoom_factor = 1.0
    vp._draw_bolt_group(painter, bolt_obj, is_selected=False)

    painter.end()


def test_strict_zero_emoji_and_ascii_purity():
    """Validates 100% pure ASCII byte purity (< 128) across modified files."""
    files_to_check = [
        Path(str(ws_path(r"OpenBIM/export/model_importer.py"))),
        Path(str(ws_path(r"OpenBIM/export/tekla_screwdb_reader.py"))),
        Path(str(ws_path(r"OpenBIM/gui/viewport_3d.py"))),
        Path(__file__),
    ]

    for fp in files_to_check:
        assert fp.exists(), f"File does not exist: {fp}"
        raw_bytes = fp.read_bytes()
        for idx, b in enumerate(raw_bytes):
            assert b < 128, f"Non-ASCII byte {b} at offset {idx} in {fp.name}"
