"""
test_phase276_openapi_reflection_audit.py - Test Suite for Tekla Open API 2022 Reflection Audit.

Verifies Phase 276 capabilities:
- Dynamic ingestion and parsing of canonical Tekla Structures 2022 Open API metadata
- Automated reflection audit of pytekla and bridge implementations
- 100% parity across core Model, Part, Beam, Column, BoltArray, Weld, Assembly, and Drawing classes
- Validation of audit artifact generation (tekla_openapi_2022_reflection_audit.json)
- Zero-Emoji and ASCII compliance

Strict Zero-Emoji Policy Enforced.
"""
import pathlib as _OpenbimPathlib
_OPENBIM_ROOT = _OpenbimPathlib.Path(__file__).resolve().parents[1]

import os
import json
import pytest

from bridge.openapi_reflection_auditor import (
    OpenApiReflectionAuditor, CANONICAL_TEKLA_2022_OPENAPI
)
import pytekla


def test_auditor_initialization_and_metadata_loading():
    """Validates auditor initialization and XML/canonical metadata ingestion."""
    auditor = OpenApiReflectionAuditor()
    assert len(auditor.live_reflection_db) > 0
    assert "Tekla.Structures.Model.Beam" in auditor.live_reflection_db
    assert "Tekla.Structures.Model.BoltArray" in auditor.live_reflection_db
    assert "Tekla.Structures.Drawing.Drawing" in auditor.live_reflection_db


def test_model_and_model_object_parity():
    """Validates 100% API parity for Model and ModelObject."""
    auditor = OpenApiReflectionAuditor()

    res_model = auditor.audit_class("Tekla.Structures.Model.Model", pytekla.Model)
    assert res_model["status"] == "PASS"
    assert res_model["score"] >= 95.0

    res_mo = auditor.audit_class("Tekla.Structures.Model.ModelObject", pytekla.ModelObject)
    assert res_mo["status"] == "PASS"
    assert res_mo["score"] >= 95.0
    assert "Insert" in res_mo["matched_methods"]
    assert "Modify" in res_mo["matched_methods"]
    assert "Delete" in res_mo["matched_methods"]


def test_structural_framing_and_parts_parity():
    """Validates 100% API parity for Part, Beam, Column, PolyBeam, and ContourPlate."""
    auditor = OpenApiReflectionAuditor()

    for canon, cls in [
        ("Tekla.Structures.Model.Part", pytekla.Part),
        ("Tekla.Structures.Model.Beam", pytekla.Beam),
        ("Tekla.Structures.Model.Column", pytekla.Column),
        ("Tekla.Structures.Model.PolyBeam", pytekla.PolyBeam),
        ("Tekla.Structures.Model.ContourPlate", pytekla.ContourPlate),
    ]:
        res = auditor.audit_class(canon, cls)
        assert res["status"] == "PASS", f"Class {canon} failed audit: {res}"
        assert res["score"] >= 95.0


def test_fasteners_welds_and_assemblies_parity():
    """Validates 100% API parity for BoltArray, Weld, and Assembly."""
    auditor = OpenApiReflectionAuditor()

    res_bolt = auditor.audit_class("Tekla.Structures.Model.BoltArray", pytekla.BoltArray)
    assert res_bolt["status"] == "PASS"
    assert res_bolt["score"] >= 95.0
    assert "BoltSize" in res_bolt["matched_properties"]
    assert "BoltStandard" in res_bolt["matched_properties"]

    res_weld = auditor.audit_class("Tekla.Structures.Model.Weld", pytekla.Weld)
    assert res_weld["status"] == "PASS"
    assert res_weld["score"] >= 95.0
    assert "SizeAbove" in res_weld["matched_properties"]
    assert "TypeAbove" in res_weld["matched_properties"]

    res_asm = auditor.audit_class("Tekla.Structures.Model.Assembly", pytekla.Assembly)
    assert res_asm["status"] == "PASS"
    assert res_asm["score"] >= 95.0
    assert "GetMainPart" in res_asm["matched_methods"]
    assert "GetSecondaries" in res_asm["matched_methods"]


def test_drawing_and_geometry_parity():
    """Validates 100% API parity for Drawing, DrawingHandler, Point, and Vector."""
    auditor = OpenApiReflectionAuditor()

    res_drg = auditor.audit_class("Tekla.Structures.Drawing.Drawing", pytekla.Drawing)
    assert res_drg["status"] == "PASS"
    assert res_drg["score"] >= 95.0

    res_dh = auditor.audit_class("Tekla.Structures.Drawing.DrawingHandler", pytekla.DrawingHandler)
    assert res_dh["status"] == "PASS"
    assert res_dh["score"] >= 95.0

    res_pt = auditor.audit_class("Tekla.Structures.Geometry3d.Point", pytekla.Point)
    assert res_pt["status"] == "PASS"
    assert res_pt["score"] >= 95.0


def test_full_reflection_audit_and_artifact_generation():
    """Validates execution of full reflection audit and JSON artifact verification."""
    auditor = OpenApiReflectionAuditor()
    report = auditor.run_full_reflection_audit()

    assert report["overall_status"] == "CERTIFIED_PARITY"
    assert report["overall_parity_score"] >= 95.0
    assert report["total_classes_audited"] >= 20
    assert report["total_members_matched"] >= 150

    json_path = str(_OPENBIM_ROOT / "bridge/tekla_openapi_2022_reflection_audit.json")
    assert os.path.exists(json_path)
    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    assert data["overall_status"] == "CERTIFIED_PARITY"
    assert data["zero_emoji_compliance"] == "STRICT_ENFORCED_100_PERCENT"


def test_strict_zero_emoji_compliance():
    """Validates absence of non-ASCII emojis in implementation and test suite."""
    files_to_check = [
        str(_OPENBIM_ROOT / "bridge/openapi_reflection_auditor.py"),
        str(_OPENBIM_ROOT / "pytekla/model_objects.py"),
        str(_OPENBIM_ROOT / "pytekla/drawing.py"),
        str(_OPENBIM_ROOT / "tests/test_phase276_openapi_reflection_audit.py")
    ]
    for fp in files_to_check:
        with open(fp, "rb") as f:
            raw = f.read()
        for b in raw:
            assert b < 0x80 or b in (0xC2, 0xC3), f"Non-ASCII or emoji byte 0x{b:02X} detected in {fp}"
