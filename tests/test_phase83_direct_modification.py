import pytest
import math
from PySide6.QtCore import Qt, QPointF, QRectF
from PySide6.QtGui import QColor, QFont
from PySide6.QtWidgets import QApplication

from gui.viewport_3d import Viewport3D


@pytest.fixture
def app():
    instance = QApplication.instance()
    if not instance:
        instance = QApplication([])
    return instance


@pytest.fixture
def viewport(app):
    vp = Viewport3D()
    vp.resize(1200, 800)
    return vp


def test_phase83_dm_toggle_d_key(viewport):
    """Test pressing D key toggles direct_modification_enabled and emits status prompt."""
    assert viewport.direct_modification_enabled is True

    prompts = []
    viewport.command_prompt_changed.connect(lambda msg: prompts.append(msg))

    # Simulate key event D
    class DummyKeyEvent:
        def __init__(self, key, modifiers=Qt.KeyboardModifier.NoModifier):
            self._key = key
            self._modifiers = modifiers

        def key(self):
            return self._key

        def modifiers(self):
            return self._modifiers

        def isAutoRepeat(self):
            return False

    viewport.keyPressEvent(DummyKeyEvent(Qt.Key.Key_D))
    assert viewport.direct_modification_enabled is False
    assert len(prompts) >= 1
    assert "Direct Modification: OFF (D)" in prompts[-1]

    viewport.keyPressEvent(DummyKeyEvent(Qt.Key.Key_D))
    assert viewport.direct_modification_enabled is True
    assert "Direct Modification: ON (D)" in prompts[-1]


def test_phase83_element_handles_tekla_parity(viewport):
    """Verify handles format matches Tekla 2022: start point (origin), end point, midpoint."""
    col = {
        "id": 101,
        "type": "COLUMN",
        "cx": 0.0,
        "cy": 0.0,
        "cz": 1500.0,
        "dx": 300.0,
        "dy": 300.0,
        "dz": 3000.0,
        "start_point": (0.0, 0.0, 0.0),
        "end_point": (0.0, 0.0, 3000.0)
    }
    handles = viewport._get_element_handles(col)
    assert handles["start"] == (0.0, 0.0, 0.0)
    assert handles["end"] == (0.0, 0.0, 3000.0)
    assert handles["midpoint"] == (0.0, 0.0, 1500.0)


def test_phase83_apply_member_length_edit(viewport):
    """Verify inline length editing updates geometry along axis and updates spatial index."""
    beam = {
        "id": 102,
        "type": "BEAM",
        "cx": 3000.0,
        "cy": 0.0,
        "cz": 4000.0,
        "dx": 6000.0,
        "dy": 200.0,
        "dz": 400.0,
        "start_point": (0.0, 0.0, 4000.0),
        "end_point": (6000.0, 0.0, 4000.0)
    }
    viewport.scene_objects.append(beam)
    viewport.selected_object_id = 102

    prompts = []
    viewport.command_prompt_changed.connect(lambda msg: prompts.append(msg))

    # Apply length change to 7500mm
    viewport._apply_member_length_edit(beam, 7500.0)

    assert beam["start_point"] == (0.0, 0.0, 4000.0)
    assert beam["end_point"][0] == pytest.approx(7500.0, abs=1e-3)
    assert beam["end_point"][1] == pytest.approx(0.0, abs=1e-3)
    assert beam["end_point"][2] == pytest.approx(4000.0, abs=1e-3)
    assert beam["cx"] == pytest.approx(3750.0, abs=1e-3)
    assert beam["dx"] == pytest.approx(7500.0, abs=1e-3)
    assert any("7500.0 mm" in p for p in prompts)


def test_phase83_inline_dimension_box_interaction(viewport):
    """Verify inline dimension input box opens over dimension badge and submits value."""
    beam = {
        "id": 103,
        "type": "BEAM",
        "cx": 2500.0,
        "cy": 0.0,
        "cz": 3000.0,
        "dx": 5000.0,
        "dy": 200.0,
        "dz": 400.0,
        "start_point": (0.0, 0.0, 3000.0),
        "end_point": (5000.0, 0.0, 3000.0)
    }
    viewport.scene_objects.append(beam)
    viewport.selected_object_id = 103

    badge_rect = QRectF(400.0, 300.0, 100.0, 24.0)
    viewport._open_inline_dim_editor("length", 5000.0, badge_rect, beam)

    assert viewport._dim_edit_box.isHidden() is False
    assert "5000.0" in viewport._dim_edit_box.text()

    # Simulate user typing 6400 and pressing Enter
    viewport._dim_edit_box.setText("6400")
    viewport._on_dim_edit_submitted()

    assert viewport._dim_edit_box.isHidden() is True
    assert beam["dx"] == pytest.approx(6400.0, abs=1e-3)
    assert beam["end_point"][0] == pytest.approx(6400.0, abs=1e-3)
