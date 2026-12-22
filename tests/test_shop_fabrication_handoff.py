"""
tests/test_shop_fabrication_handoff.py

Automated Test Suite for Phase 1: Shop Fabrication Handoff (The Essentials).
Verifies:
1. 1:1 DXF Plate CNC Burn Exporter (export/dxf_plate_exporter.py)
   - AutoCAD R12 standard compliance
   - Standard CNC Layers (OUTER, HOLES, SCRIBE)
   - 3D-to-2D local plane unrolling without projection distortions
   - Circular and slotted holes
   - Scribe fit-up lines and piece mark etching text
   - Batch plate export
2. Universal KISS (.kss) MIS Exporter (export/kiss_exporter.py)
   - AISC/CISC standard format compliance (*HEADER*, *PART*, *BOLT*, *ASSEMBLY*, *END*)
   - Weight roll-ups and component summaries
   - Round-trip parsing and validation
3. Numbering Delta Audit Engine (core/assembly_numbering.py)
   - UNCHANGED, MODIFIED, NEW, DELETED classification
   - Frozen Mark Violation detection (locked shop piece marks altered downstream)
   - Text transmittal and HTML audit dashboard generation
"""

import os
import tempfile
from pathlib import Path
import pytest

from core.assembly_numbering import (
    AssemblyNumberingEngine,
    DeltaCategory,
    NumberingDeltaReport,
    compare_numbering_runs,
)
from core.structural_elements import (
    ContourPlate,
    Point3D,
    StructuralBeam,
    StructuralColumn,
)
from export.dxf_plate_exporter import (
    DXFHole,
    DXFPlateData,
    DXFPlateExporter,
    batch_export_plates_to_dxf,
    export_plate_to_dxf,
    extract_plate_data,
    plate_to_dxf_string,
    project_3d_points_to_2d_plane,
)
from export.kiss_exporter import (
    KISSExporter,
    export_to_kiss,
    generate_kiss_string,
    parse_kiss_file,
)


# ==============================================================================
# 1. 1:1 DXF Plate CNC Burn Exporter Tests
# ==============================================================================

def test_dxf_plate_export_basic_layers():
    """Verify DXF generation with correct AutoCAD R12 headers and standard CNC layers."""
    plate_data = DXFPlateData(
        part_mark="p101",
        material="A36",
        profile="PL20*400*400",
        thickness=20.0,
        outer_contour=[(0.0, 0.0), (400.0, 0.0), (400.0, 400.0), (0.0, 400.0)],
        holes=[
            DXFHole(x=100.0, y=100.0, diameter=22.0),
            DXFHole(x=300.0, y=100.0, diameter=22.0),
            DXFHole(x=300.0, y=300.0, diameter=22.0),
            DXFHole(x=100.0, y=300.0, diameter=22.0),
        ],
    )

    dxf_text = DXFPlateExporter.generate_dxf(plate_data, include_scribe=True)

    # 1. AC1009 standard header
    assert "AC1009" in dxf_text
    assert "HEADER" in dxf_text
    assert "ENTITIES" in dxf_text
    assert "EOF" in dxf_text

    # 2. Standard CNC Layers defined
    assert "OUTER" in dxf_text
    assert "HOLES" in dxf_text
    assert "SCRIBE" in dxf_text

    # 3. Closed outer contour polyline
    assert "POLYLINE" in dxf_text
    assert "400.000" in dxf_text

    # 4. Circular holes (radius 11.0)
    assert "CIRCLE" in dxf_text
    assert "11.000" in dxf_text

    # 5. Scribe text present
    assert "p101" in dxf_text
    assert "A36" in dxf_text


def test_dxf_3d_to_2d_plane_unrolling():
    """Verify arbitrary 3D coplanar plate vertices are accurately unrolled to 2D local plane."""
    # Vertical shear tab in 3D at X = 1500 plane
    # 3D vertices: (1500, 200, 100), (1500, 500, 100), (1500, 500, 400), (1500, 200, 400)
    pts_3d = [
        (1500.0, 200.0, 100.0),
        (1500.0, 500.0, 100.0),
        (1500.0, 500.0, 400.0),
        (1500.0, 200.0, 400.0),
    ]

    pts_2d = project_3d_points_to_2d_plane(pts_3d)

    assert len(pts_2d) == 4
    # Check minimum coordinates are normalized to 0.0 (first quadrant)
    xs = [p[0] for p in pts_2d]
    ys = [p[1] for p in pts_2d]
    assert min(xs) == pytest.approx(0.0, abs=0.01)
    assert min(ys) == pytest.approx(0.0, abs=0.01)

    # Check side lengths are preserved (300 mm x 300 mm)
    dx = max(xs) - min(xs)
    dy = max(ys) - min(ys)
    assert dx == pytest.approx(300.0, abs=0.05)
    assert dy == pytest.approx(300.0, abs=0.05)


def test_dxf_slotted_holes_and_scribe_lines():
    """Verify slotted hole polyline generation and fit-up layout scribe lines."""
    plate_dict = {
        "type": "PLATE",
        "name": "BASEPLATE",
        "part_mark": "p201",
        "profile": "PL25*500*500",
        "material": "A36",
        "dx": 500.0,
        "dy": 500.0,
        "holes": [
            {
                "x": 250.0,
                "y": 150.0,
                "diameter": 24.0,
                "is_slotted": True,
                "slot_length": 60.0,
                "slot_width": 24.0,
                "angle": 0.0,
            }
        ],
        "scribe_lines": [
            ((150.0, 150.0), (350.0, 150.0)),  # Welder fit-up line 1
            ((150.0, 350.0), (350.0, 350.0)),  # Welder fit-up line 2
        ],
    }

    dxf_str = plate_to_dxf_string(plate_dict, include_scribe=True)

    # Verify slotted hole polyline capsule
    assert "HOLES" in dxf_str
    # Verify scribe lines
    assert "SCRIBE" in dxf_str
    assert "LINE" in dxf_str
    assert "150.000" in dxf_str
    assert "350.000" in dxf_str


def test_dxf_batch_export_files(tmp_path):
    """Verify batch export produces 1:1 DXF files for all plates in scene."""
    scene_objects = [
        {
            "id": 1,
            "type": "COLUMN",
            "name": "COLUMN C1",
            "profile": "W14X82",
            "part_mark": "w1",
            "dx": 4000.0,
        },
        {
            "id": 2,
            "type": "PLATE",
            "name": "BASEPLATE BP1",
            "profile": "PL25*500*500",
            "part_mark": "p1",
            "dx": 500.0,
            "dy": 500.0,
            "holes": [{"x": 100, "y": 100, "diameter": 24}],
        },
        {
            "id": 3,
            "type": "PLATE",
            "name": "BASEPLATE BP2",
            "profile": "PL25*500*500",
            "part_mark": "p1",  # Same part mark, should export only 1 master DXF
            "dx": 500.0,
            "dy": 500.0,
        },
        {
            "id": 4,
            "type": "PLATE",
            "name": "SHEAR TAB ST1",
            "profile": "PL12*200*300",
            "part_mark": "p2",
            "dx": 200.0,
            "dy": 300.0,
        },
    ]

    out_dir = tmp_path / "cnc_plates"
    exported = batch_export_plates_to_dxf(scene_objects, out_dir)

    # Should export exactly 2 files (p1.dxf and p2.dxf), skipping column w1
    assert len(exported) == 2
    fnames = [Path(p).name for p in exported]
    assert "p1.dxf" in fnames
    assert "p2.dxf" in fnames

    for p in exported:
        assert os.path.exists(p)
        content = Path(p).read_text(encoding="ascii")
        assert "AC1009" in content
        assert "OUTER" in content


# ==============================================================================
# 2. Universal KISS (.kss) MIS Exporter Tests
# ==============================================================================

def test_kiss_export_and_parsing(tmp_path):
    """Verify KISS .kss file generation and structural round-trip parsing."""
    scene_objects = [
        {
            "id": 1,
            "type": "COLUMN",
            "name": "COLUMN C1",
            "profile": "W14X82",
            "material": "A992",
            "part_mark": "w1",
            "assembly_mark": "C1",
            "dx": 4000.0,
        },
        {
            "id": 2,
            "type": "BEAM",
            "name": "BEAM B1",
            "profile": "W16X45",
            "material": "A992",
            "part_mark": "w2",
            "assembly_mark": "B1",
            "dx": 6000.0,
        },
        {
            "id": 3,
            "type": "PLATE",
            "name": "BASEPLATE PL1",
            "profile": "PL25*500*500",
            "material": "A36",
            "part_mark": "p1",
            "dx": 500.0,
            "dy": 500.0,
            "dz": 25.0,
        },
    ]

    bolts = [
        {
            "diameter": "3/4\"",
            "grade": "A325N",
            "length": 65.0,
            "quantity": 16,
            "location": "FIELD",
            "description": "COLUMN BASE ANCHORS",
        },
        {
            "diameter": "M20",
            "grade": "8.8",
            "length": 55.0,
            "quantity": 24,
            "location": "SHOP",
            "description": "SHEAR TAB FASTENERS",
        },
    ]

    project_info = {
        "project_name": "NexTructures Test Plant",
        "job_number": "J-2026-99",
        "client": "Apex Steel Fab",
        "revision": "B",
    }

    out_file = tmp_path / "project_export.kss"
    exported_path = export_to_kiss(scene_objects, out_file, project_info=project_info, bolts=bolts)
    assert os.path.exists(exported_path)

    # Parse back the generated KISS file
    parsed = parse_kiss_file(exported_path)

    # Verify Header
    header = parsed["header"]
    assert header.get("PROJECT") == "NexTructures Test Plant"
    assert header.get("PROJECT NUMBER") == "J-2026-99"
    assert header.get("CLIENT") == "Apex Steel Fab"
    assert header.get("REVISION") == "B"
    assert "NEXTRUCTURES" in header.get("SOFTWARE", "").upper()

    # Verify Parts
    parts = parsed["parts"]
    assert len(parts) >= 2
    marks = [p["mark"] for p in parts]
    assert "w1" in marks or "w2" in marks

    # Verify Bolts
    bolts_parsed = parsed["bolts"]
    assert len(bolts_parsed) == 2
    bolt_quants = {b["diameter"]: b["quantity"] for b in bolts_parsed}
    assert bolt_quants.get("3/4\"") == 16
    assert bolt_quants.get("M20") == 24

    # Verify Assemblies
    assemblies = parsed["assemblies"]
    assert len(assemblies) >= 1


# ==============================================================================
# 3. Numbering Delta Audit Report Engine Tests
# ==============================================================================

def test_numbering_delta_unchanged():
    """Verify unchanged elements between releases are flagged as UNCHANGED."""
    baseline = [
        {"mark": "w1", "mark_type": "PART", "profile": "W14X82", "length": 4000.0, "quantity": 2, "hash": "h1"},
        {"mark": "p1", "mark_type": "PART", "profile": "PL25*500*500", "length": 500.0, "quantity": 4, "hash": "h2"},
    ]
    current = [
        {"mark": "w1", "mark_type": "PART", "profile": "W14X82", "length": 4000.0, "quantity": 2, "hash": "h1"},
        {"mark": "p1", "mark_type": "PART", "profile": "PL25*500*500", "length": 500.0, "quantity": 4, "hash": "h2"},
    ]

    report = compare_numbering_runs(baseline, current, baseline_rev="0", current_rev="1")

    counts = report.summary_counts
    assert counts["UNCHANGED"] == 2
    assert counts["MODIFIED"] == 0
    assert counts["NEW"] == 0
    assert counts["DELETED"] == 0
    assert counts["FROZEN_VIOLATION"] == 0
    assert not report.has_frozen_violations()


def test_numbering_delta_modified_and_new_and_deleted():
    """Verify modified, newly introduced, and deleted parts are correctly categorized."""
    baseline = [
        {"mark": "w1", "mark_type": "PART", "profile": "W14X82", "length": 4000.0, "quantity": 2, "hash": "h1"},
        {"mark": "p1", "mark_type": "PART", "profile": "PL25*500*500", "length": 500.0, "quantity": 4, "hash": "h2"},
        {"mark": "w2", "mark_type": "PART", "profile": "W12X26", "length": 3000.0, "quantity": 1, "hash": "h3"},
    ]
    current = [
        # w1 modified length from 4000 to 4500
        {"mark": "w1", "mark_type": "PART", "profile": "W14X82", "length": 4500.0, "quantity": 2, "hash": "h1_mod"},
        # p1 unchanged
        {"mark": "p1", "mark_type": "PART", "profile": "PL25*500*500", "length": 500.0, "quantity": 4, "hash": "h2"},
        # w2 is deleted (absent in current)
        # p2 is newly added in current
        {"mark": "p2", "mark_type": "PART", "profile": "PL12*200*200", "length": 200.0, "quantity": 6, "hash": "h4"},
    ]

    report = compare_numbering_runs(baseline, current, baseline_rev="0", current_rev="1")
    counts = report.summary_counts

    assert counts["UNCHANGED"] == 1  # p1
    assert counts["MODIFIED"] == 1   # w1
    assert counts["DELETED"] == 1    # w2
    assert counts["NEW"] == 1        # p2
    assert not report.has_frozen_violations()


def test_numbering_delta_frozen_mark_violation():
    """Verify critical FROZEN_VIOLATION error is flagged when a locked shop mark changes geometry."""
    baseline = [
        {
            "mark": "p101",
            "mark_type": "PART",
            "profile": "PL20*300*300",
            "length": 300.0,
            "quantity": 2,
            "hash": "hash_base",
            "is_frozen": True,
        }
    ]
    current = [
        {
            "mark": "p101",
            "mark_type": "PART",
            "profile": "PL20*350*350",  # Changed size while frozen!
            "length": 350.0,
            "quantity": 2,
            "hash": "hash_changed",
            "is_frozen": True,
        }
    ]

    report = compare_numbering_runs(baseline, current, baseline_rev="A", current_rev="B")

    assert report.has_frozen_violations()
    violations = report.get_violations()
    assert len(violations) == 1
    assert violations[0].mark == "p101"
    assert violations[0].category == DeltaCategory.FROZEN_VIOLATION
    assert "FROZEN" in violations[0].message


def test_numbering_delta_reports_text_and_html():
    """Verify formatting of ASCII transmittal text and HTML audit dashboard."""
    baseline = [
        {"mark": "w1", "mark_type": "PART", "profile": "W14X82", "length": 4000.0, "quantity": 2, "hash": "h1", "is_frozen": True},
    ]
    current = [
        {"mark": "w1", "mark_type": "PART", "profile": "W14X82", "length": 4200.0, "quantity": 2, "hash": "h1_mod", "is_frozen": True},
    ]

    report = compare_numbering_runs(baseline, current, baseline_rev="0", current_rev="1")

    # 1. Text report
    txt = report.to_text()
    assert "NEXTRUCTURES NUMBERING DELTA AUDIT REPORT" in txt
    assert "CRITICAL ALERT: FROZEN MARK CLASHES DETECTED" in txt
    assert "w1" in txt

    # 2. HTML report
    html = report.to_html("Test Structural Frame")
    assert "<!DOCTYPE html>" in html
    assert "Numbering Delta Audit Report" in html
    assert "CRITICAL: FROZEN MARK CLASHES DETECTED" in html
    assert "W14X82" in html
