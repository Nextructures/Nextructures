"""tests/test_phase154_clash_check_manager.py
Verification suite for Native Clash Check Manager (ClashCheck.Interop.dll Parity).
Strictly adheres to Zero-Emoji Policy.
"""

import pytest
import os
from PySide6.QtWidgets import QApplication

from core.clash_engine import (
    ClashEngine,
    ClashSettings,
    ClashRecord,
    clash_engine,
)
from gui.dialogs.clash_manager_dialog import ClashManagerDialog

@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance()
    if not app:
        app = QApplication([])
    return app

def test_clash_check_hard_clashes():
    """Verifies volumetric hard clash detection between intersecting objects."""
    engine = ClashEngine(ClashSettings(min_hard_overlap=2.0))
    
    objects = [
        # Beam 1: X=0..4000, Y=0..300, Z=0..400
        {"id": 1, "mark": "[B101]", "bounds": (0.0, 0.0, 0.0, 4000.0, 300.0, 400.0)},
        # Column 1 intersecting Beam 1 at X=2000: X=1900..2100, Y=0..300, Z=-500..1000
        {"id": 2, "mark": "[C201]", "bounds": (1900.0, 0.0, -500.0, 2100.0, 300.0, 1000.0)},
        # Far-away Beam: X=10000..14000
        {"id": 3, "mark": "[B102]", "bounds": (10000.0, 0.0, 0.0, 14000.0, 300.0, 400.0)},
    ]
    
    clashes = engine.check_clashes(objects)
    assert len(clashes) == 1
    c = clashes[0]
    assert c.clash_type == "HARD_CLASH"
    assert c.object_1_mark == "[B101]"
    assert c.object_2_mark == "[C201]"
    assert c.overlap_depth == 200.0  # min(200, 300, 400)
    assert c.overlap_volume_mm3 > 0.0
    assert c.clash_point == (2000.0, 150.0, 200.0)

def test_clash_check_clearance_violations():
    """Verifies clearance violations when objects are separated by less than clearance tolerance."""
    engine = ClashEngine(ClashSettings(clearance_tolerance=50.0))
    
    objects = [
        # Plate 1: X=0..1000, Y=0..200, Z=0..20
        {"id": 10, "mark": "[PL-1]", "bounds": (0.0, 0.0, 0.0, 1000.0, 200.0, 20.0)},
        # Rebar 1 with 15mm clearance above Plate 1: Z=35..45
        {"id": 11, "mark": "[RB-1]", "bounds": (100.0, 50.0, 35.0, 900.0, 60.0, 45.0)},
    ]
    
    clashes = engine.check_clashes(objects)
    assert len(clashes) == 1
    c = clashes[0]
    assert c.clash_type == "CLEARANCE_VIOLATION"
    assert c.overlap_depth == 15.0  # 35 - 20 = 15mm < 50mm tolerance

def test_clash_check_duplicates():
    """Verifies duplicate object detection when bounds coincide."""
    engine = ClashEngine(ClashSettings(check_duplicates=True))
    
    objects = [
        {"id": 1, "mark": "[B1]", "bounds": (0.0, 0.0, 0.0, 3000.0, 200.0, 300.0)},
        {"id": 2, "mark": "[B1_DUP]", "bounds": (0.0, 0.0, 0.0, 3000.0, 200.0, 300.0)},
    ]
    
    clashes = engine.check_clashes(objects)
    assert len(clashes) == 1
    assert clashes[0].clash_type == "DUPLICATE_OBJECT"

def test_clash_html_report_generation():
    """Verifies HTML report formatting and metric cards."""
    engine = ClashEngine()
    engine.clashes = [
        ClashRecord(1, "HARD_CLASH", 1, "[B1]", 2, "[C1]", (1000, 0, 0), 50.0, 50000.0),
        ClashRecord(2, "CLEARANCE_VIOLATION", 3, "[PL1]", 4, "[RB1]", (2000, 0, 0), 10.0, 0.0),
    ]
    
    html = engine.generate_html_report("Master QA Clash Check")
    assert "Master QA Clash Check" in html
    assert "HARD_CLASH" in html
    assert "CLEARANCE_VIOLATION" in html
    assert "50.0 mm" in html
    assert "Total Clashes" in html

def test_clash_bcf_topic_payload():
    """Verifies BCF 2.1 camera viewpoint and component GUIDs."""
    engine = ClashEngine()
    clash = ClashRecord(42, "HARD_CLASH", "guid-111", "[B100]", "guid-222", "[C200]", (5000, 2000, 3000), 25.0, 10000.0)
    
    bcf = engine.generate_bcf_topic(clash)
    assert bcf["topic"]["guid"] == "clash-0042"
    assert bcf["topic"]["topic_type"] == "Clash"
    assert len(bcf["viewpoint"]["components"]) == 2
    assert bcf["viewpoint"]["camera_view_point"]["x"] == 6000.0

def test_clash_manager_dialog_headless(qapp):
    """Verifies ClashManagerDialog headless initialization and table population."""
    objects = [
        {"id": 1, "mark": "[B1]", "bounds": (0.0, 0.0, 0.0, 2000.0, 200.0, 300.0)},
        {"id": 2, "mark": "[C1]", "bounds": (1000.0, 0.0, -200.0, 1200.0, 200.0, 500.0)},
    ]
    dlg = ClashManagerDialog(objects=objects)
    assert dlg.windowTitle() == "Tekla Structures - Clash Check Manager"
    
    dlg._on_run_check()
    assert dlg.table.rowCount() >= 1
    assert "HARD_CLASH" in dlg.table.item(0, 1).text()
    
    html = dlg._on_export_report()
    assert "<!DOCTYPE html>" in html

def test_zero_emojis_in_source():
    """Enforces zero emojis in Phase 154 source files."""
    files = [
        "core/clash_engine.py",
        "gui/dialogs/clash_manager_dialog.py",
        "tests/test_phase154_clash_check_manager.py",
    ]
    for rel_path in files:
        full_path = os.path.join(os.path.dirname(__file__), "..", rel_path)
        with open(full_path, "r", encoding="utf-8") as f:
            for line_no, line in enumerate(f, start=1):
                for ch in line:
                    code = ord(ch)
                    assert not (0x1F300 <= code <= 0x1FAFF or 0x2700 <= code <= 0x27BF), (
                        f"Emoji detected in {rel_path} line {line_no}: {ch!r} (U+{code:04X})"
                    )
