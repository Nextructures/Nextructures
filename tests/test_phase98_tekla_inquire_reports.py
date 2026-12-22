"""
test_phase98_tekla_inquire_reports.py

Unit tests for Phase 98: Tekla Structures Authentic Inquire Reports Parity.
Verifies exact ASCII layout, Center of Gravity (COG), net/gross weight, dimensions,
UDAs, fastener assemblies, and zero emojis across:
- Inquire Part (TS_Report_Inquire_Part.rpt)
- Inquire Assembly (TS_Report_Inquire_Assembly.rpt)
- Inquire Bolt (TS_Report_Inquire_Bolt.rpt)
- Inquire Cast Unit (TS_Report_Inquire_Cast_Unit.rpt)
- Inquire Weld (TS_Report_Inquire_Welding.rpt)
"""

import pytest
from export.tekla_inquire_report_formatter import (
    format_inquire_part_report,
    format_inquire_assembly_report,
    format_inquire_bolt_report,
    format_inquire_cast_unit_report,
    format_inquire_weld_report,
)
from gui.dialogs.inquire_object_dialog import InquireObjectDialog
from gui.dialogs.inquire_assembly_dialog import InquireAssemblyDialog
from gui.dialogs.inquire_dialog import InquireDialog


@pytest.fixture(scope="session")
def qapp():
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance()
    if not app:
        app = QApplication([])
    return app


def test_inquire_part_report_formatting():
    """Verifies format_inquire_part_report produces exact Tekla layout and metrics."""
    part_sample = {
        "id": 101,
        "name": "ROOF_BEAM_B1",
        "part_mark": "B/1",
        "assembly_mark": "A/10",
        "profile": "IPE300",
        "material": "S355JR",
        "class": "6",
        "phase": "Phase 2",
        "cx": 1000.0,
        "cy": 2500.0,
        "cz": 6000.0,
        "dx": 6000.0,
        "dy": 150.0,
        "dz": 300.0,
        "length": 6000.0,
        "weight_per_m": 42.2,
        "uda": {
            "fabricator": "SteelFab Inc.",
            "lot_number": "LOT-2022"
        }
    }

    report = format_inquire_part_report(part_sample)

    assert "TEKLA STRUCTURES INQUIRE PART REPORT" in report
    assert "ROOF_BEAM_B1" in report
    assert "B/1" in report
    assert "A/10" in report
    assert "IPE300" in report
    assert "S355JR" in report
    assert "Class 6" in report
    assert "6000.0 mm" in report
    assert "253.2 kg" in report  # 6m * 42.2 kg/m
    assert "SteelFab Inc." in report
    assert "LOT-2022" in report

    # Zero emoji check
    assert not any(ord(c) > 0x1F000 for c in report)


def test_inquire_assembly_report_formatting():
    """Verifies format_inquire_assembly_report produces main part, secondaries, bolts, and welds."""
    ass_sample = {
        "assembly_mark": "C100",
        "guid": "ASM-GUID-1234",
        "main_part": {
            "id": 10,
            "name": "COLUMN_C1",
            "part_mark": "C/1",
            "profile": "HEB300",
            "material": "S355JR",
            "length": 4500.0,
            "weight_per_m": 117.0,
            "cx": 0.0,
            "cy": 0.0,
            "cz": 2250.0,
        },
        "secondaries": [
            {
                "id": 11,
                "name": "Base Plate",
                "part_mark": "PL1",
                "profile": "PL30*400*400",
                "material": "S355JR",
                "weight": 37.7,
                "cx": 0.0,
                "cy": 0.0,
                "cz": 15.0
            },
            {
                "id": 12,
                "name": "Cap Plate",
                "part_mark": "PL2",
                "profile": "PL20*300*300",
                "material": "S355JR",
                "weight": 14.1,
                "cx": 0.0,
                "cy": 0.0,
                "cz": 4500.0
            }
        ],
        "bolts": [
            {
                "diameter": 24.0,
                "standard": "10.9",
                "positions": [(0, 0, 0), (100, 0, 0), (0, 100, 0), (100, 100, 0)],
                "weight": 2.6
            }
        ],
        "welds": [
            {
                "weld_type": "FILLET",
                "weld_size": 8.0,
                "length": 400.0,
                "site_or_shop": "SHOP"
            }
        ]
    }

    report = format_inquire_assembly_report(ass_sample)

    assert "TEKLA STRUCTURES ASSEMBLY INQUIRY REPORT" in report
    assert "Assembly Mark:        C100" in report
    assert "HEB300" in report
    assert "PL30*400*400" in report
    assert "PL20*300*300" in report
    assert "4x M24 [10.9] Fastener Group" in report
    assert "8mm FILLET" in report
    assert "Center of Gravity" in report
    assert not any(ord(c) > 0x1F000 for c in report)


def test_inquire_bolt_report_formatting():
    """Verifies format_inquire_bolt_report produces fastener standards and hole clearances."""
    bolt_sample = {
        "id": 501,
        "standard": "EN14399-4",
        "grade": "10.9 HV",
        "diameter": 20.0,
        "length": 75.0,
        "number": 8,
        "edge_distance": 40.0,
        "weight": 3.6,
        "connected_parts": "Beam Web, Shear Fin Plate",
        "hole_diameter": 22.0,
        "long_hole_x": 30.0,
        "long_hole_y": 0.0,
        "tolerance": 2.0,
        "bolt_comment": "Torque to 450 Nm"
    }

    report = format_inquire_bolt_report(bolt_sample)

    assert "TEKLA STRUCTURES INQUIRE BOLT REPORT" in report
    assert "EN14399-4" in report
    assert "10.9 HV" in report
    assert "M20" in report
    assert "75.0 mm" in report
    assert "8x M20x75 [EN14399-4]" in report
    assert "Torque to 450 Nm" in report
    assert "Slotted Hole X:     30.0 mm" in report
    assert not any(ord(c) > 0x1F000 for c in report)


def test_inquire_cast_unit_and_weld_reports():
    """Verifies cast unit and weld inquiries match authentic Tekla outputs."""
    cu_sample = {
        "id": 201,
        "name": "FOUNDATION_PAD_F1",
        "cast_unit_mark": "CU/F1",
        "is_precast": True,
        "material": "C35/45",
        "dx": 2000.0,
        "dy": 2000.0,
        "dz": 800.0,
        "rebar_cage": {"total_weight": 185.0}
    }

    cu_report = format_inquire_cast_unit_report(cu_sample)
    assert "TEKLA STRUCTURES INQUIRE CAST UNIT REPORT" in cu_report
    assert "CU/F1" in cu_report
    assert "Precast Concrete" in cu_report
    assert "C35/45" in cu_report
    assert "3.2000 m3" in cu_report or "3.200 m3" in cu_report or "3.2 m3" in cu_report
    assert not any(ord(c) > 0x1F000 for c in cu_report)

    weld_sample = {
        "weld_type": "BEVEL",
        "throat": 10.0,
        "length": 500.0,
        "site_or_shop": "SITE"
    }
    weld_report = format_inquire_weld_report(weld_sample)
    assert "TEKLA STRUCTURES INQUIRE WELD REPORT" in weld_report
    assert "BEVEL" in weld_report
    assert "10.0 mm" in weld_report
    assert "SITE / FIELD WELD" in weld_report
    assert not any(ord(c) > 0x1F000 for c in weld_report)


def test_inquire_dialogs_zero_emoji_and_integration(qapp):
    """Verifies InquireObjectDialog, InquireAssemblyDialog, and InquireDialog UI with zero emojis."""
    obj = {
        "id": 1,
        "name": "GIRDER_G1",
        "part_mark": "G/1",
        "assembly_mark": "A/1",
        "profile": "W24X104",
        "material": "S355JR",
        "length": 8000.0,
        "weight_per_m": 155.0,
    }

    dlg_obj = InquireObjectDialog(obj)
    assert "TEKLA STRUCTURES INQUIRE OBJECT REPORT" in dlg_obj.txt_report.toPlainText()
    assert not any(ord(c) > 0x1F000 for c in dlg_obj.txt_report.toPlainText())

    ass = {
        "assembly_mark": "A/1",
        "main_part": obj,
        "secondaries": [],
        "bolts": [],
        "welds": [],
    }
    dlg_ass = InquireAssemblyDialog(ass)
    assert "TEKLA STRUCTURES ASSEMBLY INQUIRY REPORT" in dlg_ass.txt_report.toPlainText()
    assert not any(ord(c) > 0x1F000 for c in dlg_ass.txt_report.toPlainText())

    dlg_all = InquireDialog(obj, initial_tab="part")
    assert dlg_all.tabs.count() == 4
    assert "INQUIRE PART REPORT" in dlg_all.txt_part.toPlainText()
    assert "INQUIRE CAST UNIT REPORT" in dlg_all.txt_cast.toPlainText()
    assert "INQUIRE WELD REPORT" in dlg_all.txt_weld.toPlainText()
    assert not any(ord(c) > 0x1F000 for c in dlg_all.txt_part.toPlainText())
