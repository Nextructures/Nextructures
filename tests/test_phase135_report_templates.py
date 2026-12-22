import os
import pytest
from export.tekla_reports import TeklaReportEngine
from export.report_generator import ReportGenerator
from gui.dialogs.report_generator_dialog import ReportGeneratorDialog
from PySide6.QtWidgets import QApplication

@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app

def test_tekla_part_and_assembly_reports():
    """Verify Tekla-standard part_list.rep and assembly_list.rep generation."""
    scene = [
        {"id": 1, "type": "COLUMN", "part_mark": "w1", "assembly_mark": "C1", "profile": "HEA300", "material": "S355JR", "length": 4000.0, "weight": 353.2},
        {"id": 2, "type": "BEAM", "part_mark": "w2", "assembly_mark": "B1", "profile": "IPE300", "material": "S355JR", "length": 6000.0, "weight": 253.2},
        {"id": 3, "type": "PLATE", "part_mark": "p1", "assembly_mark": "C1", "profile": "PL25*400*400", "material": "S355JR", "length": 400.0, "weight": 31.4},
    ]
    
    # 1. Part List
    part_ascii, part_csv = TeklaReportEngine.generate_part_list(scene, project_name="TEST_PROJ")
    assert "TEKLA STRUCTURES 2022 REPORT GENERATOR - PART LIST" in part_ascii
    assert "HEA300" in part_ascii
    assert "PL25*400*400" in part_ascii
    assert len(part_csv) >= 4  # Header + 3 parts
    
    # 2. Assembly List
    ass_ascii, ass_csv = TeklaReportEngine.generate_assembly_list(scene, project_name="TEST_PROJ")
    assert "ASSEMBLY LIST" in ass_ascii
    assert "C1" in ass_ascii
    assert "B1" in ass_ascii
    assert len(ass_csv) >= 3

def test_tekla_bolt_and_rebar_reports():
    """Verify bolt_list.rep and rebar_schedule.rep generation."""
    bolts = [
        {"id": 101, "type": "BOLT_GROUP", "standard": "A325", "size": "M20", "length": 75.0, "bolt_count": 8, "site_or_shop": "SITE"},
        {"id": 102, "type": "BOLT_GROUP", "standard": "A490", "size": "M24", "length": 90.0, "bolt_count": 12, "site_or_shop": "SHOP"},
    ]
    
    rebars = [
        {"id": 201, "type": "REBAR", "mark": "R1", "grade": "B500B", "size": "16", "length": 4500.0, "quantity": 10, "weight": 71.0},
        {"id": 202, "type": "REBAR", "mark": "S1", "grade": "B500B", "size": "10", "length": 1800.0, "quantity": 25, "weight": 27.7},
    ]
    
    bolt_ascii, bolt_csv = TeklaReportEngine.generate_bolt_list(bolts, project_name="TEST_PROJ")
    assert "BOLT & FASTENER SCHEDULE" in bolt_ascii
    assert "M20" in bolt_ascii
    
    rebar_ascii, rebar_csv = TeklaReportEngine.generate_rebar_schedule(rebars, project_name="TEST_PROJ")
    assert "BAR BENDING SCHEDULE (BBS)" in rebar_ascii

def test_report_generator_dialog_ui(qapp):
    """Verify ReportGeneratorDialog loads templates and operates headless."""
    scene = [
        {"id": 1, "type": "COLUMN", "part_mark": "w1", "profile": "HEA300", "material": "S355JR", "length": 4000.0}
    ]
    dlg = ReportGeneratorDialog(scene_objects=scene, project_name="HEADLESS_PROJ")
    assert dlg.template_list.count() >= 5
    
    # Change template
    dlg.template_list.setCurrentRow(0)
    dlg._on_template_changed(0)
    
    # Text preview should have content
    preview_txt = dlg.txt_preview.toPlainText()
    assert "TEKLA STRUCTURES 2022 REPORT GENERATOR" in preview_txt
    dlg.close()

def test_zero_emojis_in_phase135_sources():
    """Enforce strict zero emoji policy across report generator sources."""
    files = [
        os.path.join(os.path.dirname(__file__), "..", "export", "tekla_reports.py"),
        os.path.join(os.path.dirname(__file__), "..", "export", "report_generator.py"),
        os.path.join(os.path.dirname(__file__), "..", "gui", "dialogs", "report_generator_dialog.py"),
        __file__
    ]
    for fpath in files:
        with open(fpath, "r", encoding="utf-8") as f:
            content = f.read()
        for ch in content:
            code = ord(ch)
            is_emoji = (code >= 0x1F000) or (0x2600 <= code <= 0x27BF) or (0x2B50 <= code <= 0x2B55)
            assert not is_emoji, f"Forbidden emoji U+{code:04X} found in {fpath}"
