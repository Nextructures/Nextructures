"""
tests/test_sprint22_import_logger_bridge.py

Comprehensive Test Suite for Sprint 22:
1. Real-Time Import Diagnostic Logger (export/import_logger.py)
   - Engine Detection (Open API vs IFC2x3/4 vs DB1 vs Native CAD/3D)
   - Structural Member Breakdown (Columns, Girders, Beams, Braces, Plates, Assemblies)
   - Component & Custom .uel Macro Attachment Counts
   - Coordinate Normalization, Ground Level Shift (Z = 0.000 mm), and Grid Bounds
   - R-Tree Spatial Index Build Telemetry and 60 FPS Viewport Budget Validation
   - Diagnostic Summary, Human-Readable Reports, and Streaming Event Callbacks
2. Tekla Bridge Client & Deep Solid Mesh Extraction (export/tekla_bridge.py)
   - Exact Solid Face Polyloops extraction and 3D surface normal calculations
   - Polyloop triangulation and Newell surface area calculation
   - Parametric Cut & Fitting extraction and Sutherland-Hodgman plane clipping
   - ContourPlate & PolyBeam 3D solid face generation
   - Integrated diagnostic logging across extraction pipelines
"""

import json
import pytest
from pathlib import Path

from export.import_logger import (
    ImportDiagnosticLogger,
    LogLevel,
    ImportEngineType,
    DiagnosticStage,
    DiagnosticLogEntry,
    MemberBreakdownStats,
    CoordinateNormalizationStats,
    SpatialIndexStats
)
from export.tekla_bridge import (
    TeklaBridgeClient,
    TeklaBridgeError,
    Point3D,
    SolidFacePolyloop,
    SolidCut,
    DeepSolidMesh,
    ModelExportData,
    StructuralObject
)
from export.model_importer import ModelImporter


# =============================================================================
# 1. Import Diagnostic Logger Tests
# =============================================================================

def test_diagnostic_logger_initialization():
    """Verify clean initialization of ImportDiagnosticLogger."""
    logger = ImportDiagnosticLogger(session_name="Sprint22_Test_Session")
    assert logger.session_name == "Sprint22_Test_Session"
    assert len(logger.entries) == 0
    assert logger.detected_engine == ImportEngineType.UNKNOWN

    entry = logger.log(
        level=LogLevel.INFO,
        stage=DiagnosticStage.ENGINE_DETECTION,
        message="Session started"
    )
    assert len(logger.entries) == 1
    assert entry.stage == DiagnosticStage.ENGINE_DETECTION
    assert "Session started" in entry.message
    assert entry.timestamp is not None
    assert "T" in entry.timestamp  # ISO 8601


def test_engine_detection_logging():
    """Verify engine detection logging across Open API, IFC2x3, IFC4, DB1, and CAD."""
    logger = ImportDiagnosticLogger()

    # 1. Live Open API
    e1 = logger.log_engine_detection(ImportEngineType.OPEN_API, "TeklaModelDir")
    assert logger.detected_engine == ImportEngineType.OPEN_API
    assert "Open API" in e1.message
    assert e1.stage == DiagnosticStage.ENGINE_DETECTION

    # 2. IFC4
    e2 = logger.log_engine_detection("IFC4 Standard", "model.ifc")
    assert logger.detected_engine == ImportEngineType.IFC4

    # 3. DB1 Direct Binary
    e3 = logger.log_engine_detection(ImportEngineType.DB1_DIRECT, "model.db1")
    assert logger.detected_engine == ImportEngineType.DB1_DIRECT

    # 4. IFC2x3
    e4 = logger.log_engine_detection(ImportEngineType.IFC2X3, "model_2x3.ifc")
    assert logger.detected_engine == ImportEngineType.IFC2X3


def test_structural_member_breakdown_logging():
    """Verify member breakdown categorization (Columns, Girders, Beams, Braces, Plates, Assemblies)."""
    logger = ImportDiagnosticLogger()

    sample_objects = [
        {"id": 1, "name": "COLUMN C1", "type": "COLUMN", "profile": "W14X82", "material": "A992"},
        {"id": 2, "name": "COLUMN C2", "type": "COLUMN", "profile": "W14X82", "material": "A992"},
        {"id": 3, "name": "MAIN GIRDER G1", "type": "BEAM", "profile": "HEA400", "material": "S355JR"},
        {"id": 4, "name": "SECONDARY BEAM B1", "type": "BEAM", "profile": "IPE300", "material": "S275JR"},
        {"id": 5, "name": "VERTICAL BRACE VB1", "type": "BRACING", "profile": "CHS114.3", "material": "S355JR"},
        {"id": 6, "name": "BASEPLATE PL1", "type": "PLATE", "profile": "PL25*400*400", "material": "S275JR"},
        {"id": 7, "name": "STIFFENER PL2", "type": "CONTOURPLATE", "profile": "PL10*150*200", "material": "S355JR"},
        {"id": 100, "name": "ASSEMBLY A1", "type": "ASSEMBLY"}
    ]

    entry = logger.log_member_breakdown(sample_objects)
    stats = logger.member_stats

    assert stats.total_objects == 8
    assert stats.columns_count == 2
    assert stats.girders_count == 1
    assert stats.beams_count == 1
    assert stats.braces_count == 1
    assert stats.plates_count == 2
    assert stats.assemblies_count == 1
    assert "W14X82" in stats.profiles_summary
    assert "A992" in stats.materials_summary
    assert "Columns=2" in entry.message
    assert "Girders=1" in entry.message
    assert "Beams=1" in entry.message
    assert "Plates=2" in entry.message


def test_component_and_uel_macro_attachment_logging():
    """Verify component & custom .uel macro attachment telemetry."""
    logger = ImportDiagnosticLogger()

    comp_counts = {
        "BASEPLATE": 4,
        "STIFFENER": 12,
        "BEAM_COPE": 6,
        "GUSSET_PLATE": 8
    }
    uel_files = ["Baseplate_AP01.uel", "EndPlate_14.uel", "WebStiffener.uel"]
    macro_instances = [{"id": 1, "type": "BASEPLATE"}, {"id": 2, "type": "STIFFENER"}]

    entry = logger.log_component_attachments(
        component_counts=comp_counts,
        uel_macros=macro_instances,
        uel_files=uel_files
    )

    assert logger.component_counts["BASEPLATE"] == 4
    assert logger.component_counts["STIFFENER"] == 12
    assert entry.stage == DiagnosticStage.COMPONENT_ATTACHMENTS
    assert "BASEPLATE: 4" in entry.message
    assert entry.details["total_attachments"] == sum(comp_counts.values()) + len(macro_instances)


def test_coordinate_normalization_and_ground_shift():
    """Verify coordinate normalization, ground level shift (Z = 0.000 mm), and grid bounds."""
    logger = ImportDiagnosticLogger()

    # Original model elevated at Z = -4500 to 12000
    orig_bounds = (0.0, 0.0, -4500.0, 18000.0, 12000.0, 12000.0)
    grid_bounds = {"x": [0, 6000, 12000, 18000], "y": [0, 6000, 12000], "z": [0, 4000, 8000]}

    entry = logger.log_coordinate_normalization(
        original_bounds=orig_bounds,
        shift_offset=(0.0, 0.0, 4500.0),
        ground_level_target_z=0.0,
        grid_bounds=grid_bounds
    )

    stats = logger.coord_stats
    assert stats.original_min_z == -4500.0
    assert stats.shift_offset_z == 4500.0
    assert stats.ground_level_z_mm == 0.0
    assert stats.normalized_span_x == 18000.0
    assert stats.normalized_span_y == 12000.0
    assert stats.normalized_span_z == 16500.0
    assert stats.is_ground_shifted is True
    assert "Ground Shift Z=0.000 mm" in entry.message


def test_spatial_index_and_60fps_viewport_validation():
    """Verify R-Tree spatial index build time and 60 FPS viewport budget status."""
    logger = ImportDiagnosticLogger()

    e_spatial = logger.log_spatial_index(
        element_count=1250,
        build_time_ms=8.45,
        tree_depth=5,
        total_leaf_nodes=82,
        spatial_query_avg_ms=0.042
    )
    assert logger.spatial_stats.element_count == 1250
    assert logger.spatial_stats.build_time_ms == 8.45
    assert "R-Tree Spatial Index built: 1250 elements" in e_spatial.message

    e_viewport = logger.log_viewport_status(
        fps_target=60.0,
        actual_fps=61.2,
        actual_frame_time_ms=15.8,
        status="OPTIMAL_60FPS"
    )
    assert logger.spatial_stats.is_60fps_ready is True
    assert logger.spatial_stats.viewport_status == "OPTIMAL_60FPS"
    assert e_viewport.level == LogLevel.SUCCESS
    assert "OPTIMAL_60FPS" in e_viewport.message


def test_diagnostic_reports_and_listeners():
    """Verify streaming listeners, summary generation, text reports, and JSON export."""
    logger = ImportDiagnosticLogger(session_name="Full_Diagnostic_Run")

    events_captured = []
    def callback(entry: DiagnosticLogEntry):
        events_captured.append(entry)

    logger.add_listener(callback)

    logger.log_engine_detection(ImportEngineType.OPEN_API, "TestTekla")
    logger.log_member_breakdown([{"type": "COLUMN", "profile": "W12X26"}])
    logger.log_coordinate_normalization((0, 0, 0, 6000, 6000, 4000), (0, 0, 0), 0.0)
    logger.log_spatial_index(1, 0.5)
    logger.log_viewport_status(60.0, 60.0, 16.0)

    assert len(events_captured) == 5

    # Test summary
    summary = logger.get_summary()
    assert summary["session_name"] == "Full_Diagnostic_Run"
    assert summary["detected_engine"] == ImportEngineType.OPEN_API.value
    assert summary["total_log_entries"] == 5
    assert summary["member_breakdown"]["columns_count"] == 1

    # Test text report
    report_text = logger.to_text_report()
    assert "NEXTRUCTURES REAL-TIME BIM IMPORT DIAGNOSTIC REPORT" in report_text
    assert "Engine Detected: Tekla Structures Live Open API" in report_text
    assert "Ground Level:    Z = 0.000 mm" in report_text
    assert "60 FPS Ready:    True" in report_text

    # Test JSON output
    json_str = logger.to_json()
    parsed = json.loads(json_str)
    assert "summary" in parsed
    assert "log_entries" in parsed
    assert len(parsed["log_entries"]) == 5


# =============================================================================
# 2. Tekla Bridge Client & Deep Solid Mesh Tests
# =============================================================================

def test_tekla_bridge_client_init_and_logger():
    """Verify TeklaBridgeClient initializes with an integrated ImportDiagnosticLogger."""
    diag_logger = ImportDiagnosticLogger(session_name="Bridge_Client_Test")
    client = TeklaBridgeClient(diagnostic_logger=diag_logger)

    assert client.diagnostic_logger is diag_logger
    assert client.bridge_exe_path == TeklaBridgeClient.DEFAULT_BRIDGE_PATH


def test_solid_face_polyloops_extraction_beam():
    """Verify exact Solid Face Polyloops extraction and 3D surface normals for an I-beam."""
    diag_logger = ImportDiagnosticLogger()
    client = TeklaBridgeClient(diagnostic_logger=diag_logger)

    beam_obj = {
        "id": 101,
        "guid": "guid-bm-101",
        "name": "Tekla Primary Beam",
        "type": "BEAM",
        "profile": "HEA300",
        "material": "S355JR",
        "start_point": (0.0, 0.0, 4000.0),
        "end_point": (6000.0, 0.0, 4000.0),
        "length": 6000.0
    }

    mesh: DeepSolidMesh = client.extract_solid_mesh(beam_obj)

    assert mesh.part_id == 101
    assert mesh.profile == "HEA300"
    assert len(mesh.faces) >= 14  # Start cap + End cap + 12 longitudinal faces for I-beam
    assert len(mesh.vertices) > 0
    assert len(mesh.indices) > 0
    assert mesh.volume > 0

    # Verify Start Cap and End Cap
    start_cap = next(f for f in mesh.faces if f.face_type == "END_START")
    end_cap = next(f for f in mesh.faces if f.face_type == "END_FINAL")

    assert len(start_cap.vertices) == 12  # 12-point I-beam cross-section
    assert len(end_cap.vertices) == 12
    assert start_cap.normal == (-1.0, 0.0, 0.0)  # Facing negative X
    assert end_cap.normal == (1.0, 0.0, 0.0)    # Facing positive X

    # Verify diagnostic log record
    assert diag_logger.solid_mesh_stats["parts_processed"] == 1
    assert diag_logger.solid_mesh_stats["total_faces"] == len(mesh.faces)


def test_solid_face_polyloops_extraction_column():
    """Verify exact Solid Face Polyloops extraction for a vertical steel column."""
    client = TeklaBridgeClient()

    col_obj = {
        "id": 201,
        "name": "Main Column C1",
        "type": "COLUMN",
        "profile": "W14X82",
        "material": "A992",
        "start_point": (0.0, 0.0, 0.0),
        "end_point": (0.0, 0.0, 4500.0),
        "length": 4500.0
    }

    mesh = client.extract_solid_mesh(col_obj)

    assert mesh.part_id == 201
    assert len(mesh.faces) >= 14
    start_cap = next(f for f in mesh.faces if f.face_type == "END_START")
    end_cap = next(f for f in mesh.faces if f.face_type == "END_FINAL")

    assert start_cap.normal == (0.0, 0.0, -1.0)  # Column base facing -Z
    assert end_cap.normal == (0.0, 0.0, 1.0)     # Column top facing +Z
    assert mesh.bounding_box[5] >= 4500.0        # Max Z is at 4500mm


def test_solid_face_polyloops_extraction_plate():
    """Verify exact Solid Face Polyloops extraction for a ContourPlate with top/bottom/edges."""
    client = TeklaBridgeClient()

    plate_obj = {
        "id": 301,
        "name": "Baseplate PL1",
        "type": "PLATE",
        "profile": "PL25*400*400",
        "material": "S275JR",
        "thickness": 25.0,
        "contour_points": [
            (0.0, 0.0, 0.0),
            (400.0, 0.0, 0.0),
            (400.0, 400.0, 0.0),
            (0.0, 400.0, 0.0)
        ]
    }

    mesh = client.extract_solid_mesh(plate_obj)

    assert mesh.part_id == 301
    assert len(mesh.faces) == 6  # 1 Top + 1 Bottom + 4 side edges

    top_face = next(f for f in mesh.faces if f.face_type == "PLATE_TOP")
    bot_face = next(f for f in mesh.faces if f.face_type == "PLATE_BOTTOM")

    assert top_face.normal == (0.0, 0.0, 1.0)
    assert bot_face.normal == (0.0, 0.0, -1.0)
    assert len(top_face.vertices) == 4
    assert len(bot_face.vertices) == 4
    assert top_face.area == pytest.approx(160000.0, rel=1e-2)  # 400 * 400 mm2


def test_solid_cuts_and_plane_clipping():
    """Verify SolidCut extraction and Sutherland-Hodgman plane clipping on solid mesh."""
    client = TeklaBridgeClient()

    beam_obj = {
        "id": 401,
        "name": "Cut Beam",
        "type": "BEAM",
        "profile": "HEA200",
        "start_point": (0.0, 0.0, 0.0),
        "end_point": (4000.0, 0.0, 0.0),
        "length": 4000.0
    }

    # Apply 45-degree bevel cut plane at x=3800mm
    cut = SolidCut(
        cut_id=1,
        cut_type="Fitting",
        plane_origin=(3800.0, 0.0, 0.0),
        plane_normal=(1.0, 0.0, 0.0)
    )

    mesh = client.extract_solid_mesh(beam_obj, cuts=[cut])

    assert len(mesh.cuts) == 1
    assert mesh.cuts[0].cut_type == "Fitting"
    # Verify cut cap face generated
    cut_faces = [f for f in mesh.faces if f.face_type == "CUT_FACE"]
    assert len(cut_faces) >= 1
    assert cut_faces[0].normal == (1.0, 0.0, 0.0)


def test_extract_all_solid_meshes_batch():
    """Verify batch solid mesh extraction from ModelExportData."""
    client = TeklaBridgeClient()

    model_data = ModelExportData(
        ConnectionStatus="Connected",
        StructuralObjects=[
            StructuralObject(
                Id=501,
                Name="Beam 1",
                ObjectType="Beam",
                Profile="HEA300",
                StartPoint=Point3D(0, 0, 0),
                EndPoint=Point3D(6000, 0, 0)
            ),
            StructuralObject(
                Id=502,
                Name="Column 1",
                ObjectType="Beam",
                Profile="W14X82",
                StartPoint=Point3D(0, 0, 0),
                EndPoint=Point3D(0, 0, 4000)
            )
        ]
    )

    meshes = client.extract_all_solid_meshes(model_data)

    assert len(meshes) == 2
    assert 501 in meshes
    assert 502 in meshes
    assert meshes[501].part_id == 501
    assert meshes[502].part_id == 502
    assert len(meshes[501].faces) >= 14
    assert len(meshes[502].faces) >= 14


def test_model_importer_with_diagnostic_logger(tmp_path):
    """Verify end-to-end integration of ModelImporter with ImportDiagnosticLogger."""
    diag_logger = ImportDiagnosticLogger(session_name="Integration_Test")
    importer = ModelImporter(diagnostic_logger=diag_logger)

    # Test importing a JSON model
    test_json = tmp_path / "sample_model.json"
    test_json.write_text(json.dumps({
        "elements": [
            {"id": 1, "name": "COL-1", "type": "COLUMN", "profile": "W14X82", "material": "A992"},
            {"id": 2, "name": "BM-1", "type": "BEAM", "profile": "HEA300", "material": "S355JR"}
        ]
    }), encoding="utf-8")

    res = importer.import_path(str(test_json))

    assert res["objects_count"] == 2
    assert "diagnostic_summary" in res
    diag = res["diagnostic_summary"]

    assert diag["detected_engine"] == ImportEngineType.JSON_OPENBIM.value
    assert diag["member_breakdown"]["columns_count"] == 1
    assert diag["member_breakdown"]["beams_count"] == 1
    assert diag["spatial_and_viewport"]["is_60fps_ready"] is True
