import pytest
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QPointF
import sys

from gui.viewport_3d import Viewport3D
from bridge.plugin_runner import TeklaPluginRunner, TeklaPluginInfo

app = QApplication.instance() or QApplication(sys.argv)

def test_2point_beam_placement():
    vp = Viewport3D()
    vp.set_tool("CREATE_BEAM")
    assert vp.active_tool == "CREATE_BEAM"
    assert vp.beam_start_point is None

    # Pick point 1
    res1 = vp.create_element_at_clicked_location(QPointF(200, 200))
    assert res1 is None
    assert vp.beam_start_point is not None

    # Pick point 2
    res2 = vp.create_element_at_clicked_location(QPointF(400, 200))
    assert vp.beam_start_point is None
    assert len(vp.scene_objects) == 1
    
    obj = vp.scene_objects[0]
    assert obj["type"] == "BEAM"
    assert "start_point" in obj
    assert "end_point" in obj

def test_tekla_plugin_runner():
    runner = TeklaPluginRunner()
    samples = runner.get_sample_plugins()
    assert len(samples) >= 4
    assert any("Endplate" in p.name for p in samples)

    # Test plugin execution
    res = runner.run_plugin("dummy_path.dll", "EndplateConnectionPlugin")
    assert res is True
