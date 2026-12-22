"""
Unit and integration tests for Phase 97:
Tekla Structures User-Defined Attributes (objects.inp) Parser
and Dynamic UDA Tab Generation in UdaPropertiesDialog.
"""
import sys as _sys
from pathlib import Path as _PathsPath
_openbim_root = _PathsPath(__file__).resolve().parent
while _openbim_root != _openbim_root.parent and not (_openbim_root / 'core' / 'paths.py').exists():
    _openbim_root = _openbim_root.parent
if str(_openbim_root) not in _sys.path:
    _sys.path.insert(0, str(_openbim_root))
from core.paths import ws_path

import os
import re
from pathlib import Path
import pytest
from export.tekla_objects_inp_parser import TeklaObjectsInpParser, format_uda_label


TEKLA_2022_ROOT = str(ws_path(r"2022.0"))
OBJECTS_INP_PATH = os.path.join(TEKLA_2022_ROOT, "Environments", "common", "inp", "objects.inp")


def test_format_uda_label():
    """Verify conversion of Tekla internal label tags to clean UI text."""
    assert format_uda_label("j_comment") == "Comment"
    assert format_uda_label("j_fabricator_name") == "Fabricator Name"
    assert format_uda_label("j_IFC_export_type") == "IFC Export Type"
    assert format_uda_label("j_Execution_class") == "Execution Class"
    assert format_uda_label("j_PRELIM_MARK") == "PRELIM MARK"
    assert format_uda_label("j_d_proIfcEntityOvrd") == "ProIfcEntityOvrd"


def test_parse_authentic_tekla_objects_inp():
    """Verify parsing of authentic Tekla 2022 master objects.inp file."""
    if not os.path.exists(OBJECTS_INP_PATH):
        pytest.skip(f"objects.inp not found at {OBJECTS_INP_PATH}")

    sections = TeklaObjectsInpParser.parse_file(OBJECTS_INP_PATH)
    assert "part" in sections
    part_sec = sections["part"]

    tab_names = [t.name for t in part_sec.tab_pages]
    assert "Parameters" in tab_names
    assert "IFCparameters" in tab_names
    assert "Analysis" in tab_names
    assert "ConcParameters" in tab_names
    assert "EndConditions" in tab_names

    # Check Parameters tab attributes
    param_tab = part_sec.get_tab_page("Parameters")
    assert param_tab is not None
    attr_names = {a.name for a in param_tab.attributes}
    assert "comment" in attr_names
    assert "fabricator" in attr_names
    assert "cambering" in attr_names
    assert "OBJECT_LOCKED" in attr_names

    # Check option attributes
    locked_attr = param_tab.get_attribute("OBJECT_LOCKED")
    assert locked_attr is not None
    assert locked_attr.value_type == "option"
    assert len(locked_attr.options) >= 3


def test_find_and_load_environment_objects_inp():
    """Verify automatic discovery of objects.inp from environment."""
    sections = TeklaObjectsInpParser.find_and_load_environment_objects_inp()
    assert "part" in sections
    assert len(sections["part"].tab_pages) >= 5


def test_uda_properties_dialog_dynamic_inp_loading(tmp_path, monkeypatch):
    """Verify dynamic tab page and widget generation in UdaPropertiesDialog."""
    from PySide6.QtWidgets import QApplication, QMessageBox
    app = QApplication.instance() or QApplication([])

    monkeypatch.setattr(QMessageBox, "information", lambda *args, **kwargs: QMessageBox.StandardButton.Ok)

    # Create a custom objects.inp file
    custom_inp = tmp_path / "objects.inp"
    custom_inp.write_text("""
    part(0, "Part")
    {
        tab_page("QA_Inspection", "QA Inspection")
        {
            attribute("WELD_INSPECTOR", "j_weld_inspector", string, "%s", no, none, "0.0", "0.0")
            {
                value("", 0)
            }
            attribute("DEFECT_RATE", "j_defect_rate", float, "%f", no, none, "100.0", "0.0")
            {
                value("0.0", 0)
            }
            attribute("NDT_REQUIRED", "j_ndt_required", option, "%s", no, none, "0.0", "0.0")
            {
                value("j_No", 2)
                value("j_Yes", 0)
                value("j_UT_Only", 0)
            }
        }
    }
    """, encoding="latin-1")

    from gui.dialogs.uda_properties_dialog import UdaPropertiesDialog
    obj = {
        "id": 101,
        "name": "MAIN_BEAM_B1",
        "type": "BEAM",
        "profile": "HEA300",
        "material": "S355JR",
    }

    dlg = UdaPropertiesDialog(target_obj=obj, model_dir=str(tmp_path), enable_inp_tabs=True)

    # 4 standard tabs + 1 dynamic QA Inspection tab (plus any authentic environment tabs)
    assert dlg.tabs.count() >= 5
    tab_titles = [dlg.tabs.tabText(i) for i in range(dlg.tabs.count())]
    assert "QA Inspection" in tab_titles

    # Verify dynamic widgets created
    assert "WELD_INSPECTOR" in dlg.dynamic_widgets
    assert "DEFECT_RATE" in dlg.dynamic_widgets
    assert "NDT_REQUIRED" in dlg.dynamic_widgets

    # Set dynamic values
    dlg.dynamic_widgets["WELD_INSPECTOR"].setText("John Doe - CWI")
    dlg.dynamic_widgets["DEFECT_RATE"].setValue(1.5)
    dlg.dynamic_widgets["NDT_REQUIRED"].setCurrentIndex(1)  # j_Yes

    # Apply changes
    dlg._on_apply()

    udas = obj.get("udas")
    assert udas is not None
    assert udas["WELD_INSPECTOR"] == "John Doe - CWI"
    assert udas["DEFECT_RATE"] == 1.5
    assert udas["NDT_REQUIRED"] in ("j_Yes", "Yes")


def test_load_authentic_objects_inp_into_dialog():
    """Verify loading authentic Tekla 2022 objects.inp into UdaPropertiesDialog."""
    if not os.path.exists(OBJECTS_INP_PATH):
        pytest.skip(f"objects.inp not found at {OBJECTS_INP_PATH}")

    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])

    from gui.dialogs.uda_properties_dialog import UdaPropertiesDialog
    obj = {
        "id": 202,
        "name": "COL_1",
        "type": "COLUMN",
        "profile": "W14X90",
        "material": "A992",
    }

    dlg = UdaPropertiesDialog(target_obj=obj)
    initial_tab_count = dlg.tabs.count()
    assert initial_tab_count == 4

    added_count = dlg.load_dynamic_inp(OBJECTS_INP_PATH)
    assert added_count > 20
    assert dlg.tabs.count() > initial_tab_count

    # Check that authentic attributes like USER_FIELD_1 or PRODUCT_CODE are generated
    assert "PRODUCT_CODE" in dlg.dynamic_widgets or "USER_FIELD_1" in dlg.dynamic_widgets


def test_no_emojis_in_phase97_files():
    """Verify strict zero-emoji policy across all Phase 97 files."""
    files_to_check = [
        str(ws_path(r"OpenBIM/export/tekla_objects_inp_parser.py")),
        str(ws_path(r"OpenBIM/gui/dialogs/uda_properties_dialog.py")),
        __file__
    ]

    emoji_pattern = re.compile(
        r"[\U0001F600-\U0001F64F"  # emoticons
        r"\U0001F300-\U0001F5FF"  # symbols & pictographs
        r"\U0001F680-\U0001F6FF"  # transport & map
        r"\U0001F1E0-\U0001F1FF"  # flags (iOS)
        r"\U00002702-\U000027B0"
        r"\U000024C2-\U0001F251"
        r"]+",
        flags=re.UNICODE
    )

    for filepath in files_to_check:
        if os.path.exists(filepath):
            with open(filepath, "r", encoding="utf-8") as f:
                content = f.read()
                matches = emoji_pattern.findall(content)
                assert len(matches) == 0, f"Found emoji(s) {matches} in {filepath}"
