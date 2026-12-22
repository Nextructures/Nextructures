"""
test_constructible_core_parity.py

Comprehensive test suite verifying Phase 1 through Phase 4 of the NexTructures
vs. Tekla Structures constructible parity plan:
- Phase 1: Watertight B-Rep Solid Core (OCCT Kernel, I-profiles, polygon clipping, solids)
- Phase 2: Fabrication Fasteners & CNC Precision (Bolt grip length solver, bolt voids, copes, fittings)
- Phase 3: Associative 2D Drawing & HLR Engine (DrawingEngine, GA/Assembly/Part drawings, associative pitch chains, mark collision router)
- Phase 4: Enterprise Workflows & Revision Safeguards (Drawing clone, drawing freeze, numbering freeze, multi-user WAL packet sync)
"""

import os
import sys
import math
import pytest
from PySide6.QtWidgets import QApplication

# Ensure QApplication exists for UI tests
app = QApplication.instance()
if app is None:
    app = QApplication([])


# ============================================================================
# PHASE 1: WATERTIGHT B-REP SOLID CORE
# ============================================================================

def test_phase1_occt_create_box_solid():
    from core.occt_kernel import OCCTGeometryKernel
    kernel = OCCTGeometryKernel()
    box = kernel.create_box_solid(100.0, 200.0, 300.0, center=(0.0, 0.0, 0.0))

    assert box["type"] == "SOLID_BOX"
    assert box["volume_mm3"] == 100.0 * 200.0 * 300.0
    assert box["surface_area_mm2"] == 2 * (100 * 200 + 200 * 300 + 300 * 100)
    assert len(box["vertices"]) == 8
    assert box["faces_count"] == 6


def test_phase1_occt_create_i_profile_solid():
    from core.occt_kernel import OCCTGeometryKernel
    kernel = OCCTGeometryKernel()
    beam_solid = kernel.create_i_profile_solid(
        profile_name="HEA300",
        length=6000.0,
        start_point=(0.0, 0.0, 0.0),
        end_point=(6000.0, 0.0, 0.0),
        d=290.0,
        bf=300.0,
        tf=14.0,
        tw=8.5
    )

    assert beam_solid["type"] == "SOLID_I_PROFILE"
    assert beam_solid["profile"] == "HEA300"
    assert beam_solid["length"] == 6000.0
    assert len(beam_solid["vertices_start"]) == 12
    assert len(beam_solid["vertices_end"]) == 12
    assert beam_solid["section_area_mm2"] > 0
    assert beam_solid["volume_mm3"] == pytest.approx(beam_solid["section_area_mm2"] * 6000.0, rel=1e-3)
    assert beam_solid["weight_kg"] > 0


def test_phase1_occt_boolean_cut_and_overlap():
    from core.occt_kernel import OCCTGeometryKernel
    kernel = OCCTGeometryKernel()
    box_a = kernel.create_box_solid(200.0, 200.0, 200.0, center=(0.0, 0.0, 0.0))
    box_b = kernel.create_box_solid(100.0, 100.0, 100.0, center=(50.0, 50.0, 50.0))

    result = kernel.boolean_cut(box_a, box_b)
    assert result["type"] == "BOOLEAN_CUT_RESULT"
    assert result["cut_volume_mm3"] > 0
    assert result["result_volume_mm3"] < box_a["volume_mm3"]
    assert result["result_volume_mm3"] + result["cut_volume_mm3"] == pytest.approx(box_a["volume_mm3"], rel=1e-4)


def test_phase1_occt_clip_polygon_by_plane():
    from core.occt_kernel import OCCTGeometryKernel
    kernel = OCCTGeometryKernel()
    polygon = [(0.0, 0.0, 0.0), (100.0, 0.0, 0.0), (100.0, 100.0, 0.0), (0.0, 100.0, 0.0)]
    clipped = kernel.clip_polygon_by_plane(
        polygon=polygon,
        origin=(50.0, 0.0, 0.0),
        normal=(1.0, 0.0, 0.0)
    )
    assert len(clipped) >= 4
    for pt in clipped:
        assert pt[0] <= 50.001


def test_phase1_occt_section_properties():
    from core.occt_kernel import OCCTGeometryKernel
    kernel = OCCTGeometryKernel()
    rect_pts = [(-50.0, -100.0), (50.0, -100.0), (50.0, 100.0), (-50.0, 100.0)]
    props = kernel.compute_section_properties(rect_pts)
    assert props["area"] == pytest.approx(20000.0, rel=1e-3)
    assert abs(props["cx"]) < 1e-4
    assert abs(props["cy"]) < 1e-4
    assert props["Ix"] > 0
    assert props["Iy"] > 0


def test_phase1_structural_elements_solid_integration():
    from core.structural_elements import StructuralBeam, ContourPlate, Point3D
    beam = StructuralBeam(Point3D(0, 0, 0), Point3D(5000, 0, 0))
    beam.profile_string = "IPE300"
    solid_beam = beam.get_solid()
    assert solid_beam["type"] == "SOLID_I_PROFILE"
    assert solid_beam["length"] == 5000.0

    plate = ContourPlate()
    plate.add_contour_point(Point3D(0, 0, 0))
    plate.add_contour_point(Point3D(400, 0, 0))
    plate.add_contour_point(Point3D(400, 400, 0))
    plate.add_contour_point(Point3D(0, 400, 0))
    solid_plate = plate.get_solid()
    assert solid_plate["type"] == "SOLID_BOX"
    assert solid_plate["dimensions"][0] == 400.0
    assert solid_plate["dimensions"][1] == 400.0


# ============================================================================
# PHASE 2: FASTENERS & CNC PRECISION
# ============================================================================

def test_phase2_bolt_length_calculation():
    from core.connections import BoltPattern
    bp = BoltPattern(bolt_diameter=20.0)
    bolt_len = bp.calculate_bolt_length(grip_thickness=30.0, washer_count=2)
    assert bolt_len == 65.0
    assert bolt_len % 5.0 == 0.0

    bolt_len_50 = bp.calculate_bolt_length(grip_thickness=50.0, washer_count=1)
    assert bolt_len_50 == 80.0


def test_phase2_bolt_hole_arrays_and_slotted_voids():
    from core.boolean_ops import BoltHoleArray, Point3D
    bha = BoltHoleArray(hole_diameter=22.0, positions=[Point3D(0, 0, 0), Point3D(70, 0, 0)])
    vol_standard = bha.get_cut_volume(thickness=15.0)
    expected_standard = 2 * (math.pi * (11.0**2)) * 15.0
    assert vol_standard == pytest.approx(expected_standard, rel=1e-3)

    bha_slotted = BoltHoleArray(
        hole_diameter=22.0,
        positions=[Point3D(0, 0, 0)],
        hole_type="SLOTTED",
        slot_length=40.0
    )
    vol_slotted = bha_slotted.get_cut_volume(thickness=15.0)
    expected_slot_area = math.pi * (11.0**2) + (40.0 - 22.0) * 22.0
    assert vol_slotted == pytest.approx(expected_slot_area * 15.0, rel=1e-3)


def test_phase2_cope_cuts_and_member_fittings():
    from core.boolean_ops import CopeCut, apply_fitting_to_member
    cope = CopeCut(cope_depth=40.0, cope_length=120.0, cope_radius=12.0)
    assert cope.validate_cope(beam_depth=300.0, beam_tf=12.0) == []
    vol = cope.get_cut_volume(thickness=10.0)
    assert vol > 0

    member = {
        "id": 101,
        "name": "B1",
        "type": "BEAM",
        "start_point": (0.0, 0.0, 0.0),
        "end_point": (4000.0, 0.0, 0.0),
        "dx": 4000.0,
        "dy": 200.0,
        "dz": 300.0
    }
    ok = apply_fitting_to_member(member, plane_point=(3800.0, 0.0, 0.0), plane_normal=(1.0, 0.0, 0.0))
    assert ok is True
    assert member["end_point"][0] == 3800.0
    assert member["dx"] == 3800.0
    assert len(member["cuts"]) == 1


# ============================================================================
# PHASE 3: ASSOCIATIVE 2D DRAWING & HLR ENGINE
# ============================================================================

def test_phase3_drawing_engine_sheets_and_views():
    from drawings.drawing_engine import (
        DrawingEngine, ViewProjection, ViewType, DrawingSheet, PaperSize
    )
    engine = DrawingEngine("./demo_output/test_drawing.dwg")
    assert engine.sheet.size == PaperSize.A1
    assert engine.sheet.width == 841.0
    assert engine.sheet.height == 594.0

    top_view = ViewProjection(view_type=ViewType.TOP, scale=1/20, name="Plan")
    engine.add_view(top_view)
    engine.add_line((0, 0, 0), (6000, 0, 0), top_view, width=2.0)
    engine.add_text("W14X90", (3000, 100, 0), top_view, font_size=10.0)

    render_dict = engine.render()
    assert render_dict["views_count"] == 1
    assert render_dict["views"][0]["lines_count"] == 1
    assert render_dict["views"][0]["texts_count"] == 1


def test_phase3_associative_dimensions_and_pitch_chains():
    from drawings.drawing_engine import AssemblyDrawingGenerator
    gen = AssemblyDrawingGenerator()

    member = {
        "id": 1,
        "name": "B101",
        "profile": "W16X40",
        "length": 5000.0,
        "holes": [
            {"x": 100.0, "y": 0.0, "diam": 22.0},
            {"x": 250.0, "y": 0.0, "diam": 22.0},
            {"x": 400.0, "y": 0.0, "diam": 22.0}
        ]
    }
    dwg = gen.generate_assembly_drawing(member)
    assert dwg["drawing_number"] == "A-B101"
    assert len(dwg["dimensions"]) == 3
    assert "5000 mm (Overall)" in dwg["dimensions"][0]["text"]
    assert "150 mm (Pitch)" in dwg["dimensions"][1]["text"]
    assert "150 mm (Pitch)" in dwg["dimensions"][2]["text"]


def test_phase3_mark_collision_avoidance_router():
    from drawings.drawing_engine import resolve_mark_overlaps
    marks = [
        {"pos": (100.0, 200.0), "text": "B1 [HEA300]", "width": 80.0, "height": 25.0},
        {"pos": (105.0, 205.0), "text": "Weld 6mm FW", "width": 80.0, "height": 25.0}
    ]
    resolved = resolve_mark_overlaps(marks, min_dist_y=25.0)
    assert len(resolved) == 2
    assert resolved[0]["pos"] == (100.0, 200.0)
    assert resolved[1]["pos"][1] >= 200.0 + 25.0
    assert "leader_line" in resolved[1]
    assert resolved[1]["leader_line"]["start"] == (105.0, 205.0)


def test_phase3_drawing_generators_integration():
    from drawings.assembly_drawing import AssemblyShopDrawing
    from drawings.single_part_drawing import SinglePartDrawing
    from drawings.ga_drawing import GeneralArrangementDrawing

    # AssemblyShopDrawing
    ass_dwg = AssemblyShopDrawing("./demo_output/A1.dwg", {
        "main_part": {"start": (0, 0, 0), "end": (4000, 0, 0)},
        "parts_list": [{"mark": "B1", "profile": "HEA300", "length": "4000", "qty": "1"}]
    })
    ass_dwg.auto_project()
    ass_dwg.generate_bom_table()
    assert len(ass_dwg.views) == 4

    # SinglePartDrawing
    part_dwg = SinglePartDrawing("./demo_output/W1.dwg", {
        "contour": [(0, 0, 0), (200, 0, 0), (200, 300, 0), (0, 300, 0)],
        "holes": [{"center": (100, 150, 0), "radius": 11.0}],
        "nc_stamp": "PL200X300"
    })
    part_dwg.generate_views()
    part_dwg.add_nc_references()
    assert len(part_dwg.engine.views) == 1

    # GeneralArrangementDrawing
    ga_dwg = GeneralArrangementDrawing("./demo_output/GA1.dwg")
    v = ga_dwg.add_plan_view(z_level=4000.0)
    ga_dwg.generate_grid_lines(v, [{"label": "A", "start": (0, 0, 0), "end": (10000, 0, 0)}])
    assert len(ga_dwg.plan_views) == 1


# ============================================================================
# PHASE 4: ENTERPRISE WORKFLOWS & REVISION SAFEGUARDS
# ============================================================================

def test_phase4_drawing_clone_and_freeze():
    from drawings.drawing_engine import AssemblyDrawingGenerator
    gen = AssemblyDrawingGenerator()

    master_member = {"id": 1, "name": "C1", "assembly_mark": "C1", "length": 7000.0}
    master_dwg = gen.generate_assembly_drawing(master_member)
    master_dwg["scale"] = "1:25"

    target_member = {"id": 2, "name": "C2", "assembly_mark": "C2", "length": 7000.0}
    cloned_dwg = gen.clone_drawing(source_drawing=master_dwg, target_member=target_member)
    assert cloned_dwg["drawing_number"] == "A-C2"
    assert cloned_dwg["scale"] == "1:25"
    assert cloned_dwg["cloned_from"] == "A-C1"

    frozen_dwg = gen.freeze_drawing(cloned_dwg, revision_note="Approved for Shop")
    assert frozen_dwg["is_frozen"] is True
    assert frozen_dwg["revision"] == "0"
    assert len(frozen_dwg["revision_table"]) == 1
    assert frozen_dwg["revision_table"][0]["status"] == "FROZEN"


def test_phase4_drawing_manager_ui_clone_and_freeze(monkeypatch):
    from PySide6.QtWidgets import QMessageBox
    monkeypatch.setattr(QMessageBox, "information", lambda *args, **kwargs: QMessageBox.StandardButton.Ok)
    monkeypatch.setattr(QMessageBox, "warning", lambda *args, **kwargs: QMessageBox.StandardButton.Ok)

    from drawings.drawing_manager import DrawingManagerDialog
    dlg = DrawingManagerDialog()
    assert dlg.table.rowCount() >= 4

    dlg.table.selectRow(0)
    initial_count = dlg.table.rowCount()

    dlg._on_clone_clicked()
    assert dlg.table.rowCount() == initial_count + 1
    cloned_item = dlg.table.item(initial_count, 0)
    assert "_CLONE" in cloned_item.text()

    dlg.table.selectRow(0)
    dlg._on_freeze_clicked()
    assert dlg.table.item(0, 7).text() == "FROZEN"

    dlg._on_freeze_clicked()
    assert dlg.table.item(0, 7).text() == "UP-TO-DATE"


def test_phase4_multi_user_wal_packet_sync(tmp_path):
    from core.sync_server import ModelSyncEngine
    engine_local = ModelSyncEngine(storage_dir=str(tmp_path / "client1"))
    engine_remote = ModelSyncEngine(storage_dir=str(tmp_path / "client2"))

    tx1 = engine_local.record_transaction("INSERT", 101, "BEAM", {"profile": "HEA300"}, author="Eng_A")
    tx2 = engine_local.record_transaction("MODIFY", 101, "BEAM", {"length": 6500.0}, author="Eng_A")

    assert len(engine_local.transactions) == 2

    packet = engine_local.create_sync_packet()
    assert len(packet) == 2

    res = engine_remote.apply_remote_packet(packet)
    assert res["applied_transactions"] == 2
    assert len(engine_remote.transactions) == 2
    assert engine_remote.transactions[0].element_id == 101

