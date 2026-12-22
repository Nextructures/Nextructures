"""
export/import_logger.py

Real-Time Import Diagnostic Logger for NexTructures OpenBIM Engine.
Provides high-precision structured timestamped telemetry, diagnostic logging,
and validation metrics during model import and geometry extraction:
- Engine Detection: Open API vs IFC2x3/4 vs DB1 vs Native CAD/3D formats.
- Structural Member Breakdown: Columns, Girders, Beams, Braces, Plates, Assemblies.
- Component & Custom .uel Macro Attachments: Baseplates, Stiffeners, Copes, Gussets.
- Coordinate Normalization & Ground Level Shift: Shift minimum Z to Z = 0.000 mm, grid bounds.
- R-Tree Spatial Index Build Telemetry & 60 FPS Viewport Render Budget Validation.
- Deep Solid Mesh & Face Polyloop Extraction Telemetry.
"""

from __future__ import annotations
import datetime
import json
import logging
import math
import time
from dataclasses import dataclass, field, asdict
from enum import Enum
from pathlib import Path
from typing import Dict, Any, List, Optional, Callable, Tuple, Union

logger = logging.getLogger("NexTructures.ImportLogger")


class LogLevel(str, Enum):
    DEBUG = "DEBUG"
    INFO = "INFO"
    SUCCESS = "SUCCESS"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class ImportEngineType(str, Enum):
    OPEN_API = "Tekla Structures Live Open API"
    IFC2X3 = "IFC2x3 Standard"
    IFC4 = "IFC4 Standard"
    IFC4X3 = "IFC4x3 Standard"
    DB1_DIRECT = "Tekla DB1 Direct Binary Parser"
    MULTI_VERSION_READER = "Tekla Multi-Version Offline Reader"
    DWG_DXF = "AutoCAD DWG/DXF Importer"
    SKP = "Trimble SketchUp SKP Importer"
    STEP_IGES = "ISO STEP/IGES BREP Importer"
    OBJ_STL = "Wavefront OBJ / STL Mesh Importer"
    DGN = "Bentley MicroStation DGN Importer"
    JSON_OPENBIM = "NexTructures OpenBIM JSON"
    UNKNOWN = "Unknown Engine"


class DiagnosticStage(str, Enum):
    ENGINE_DETECTION = "ENGINE_DETECTION"
    METADATA_EXTRACTION = "METADATA_EXTRACTION"
    MEMBER_BREAKDOWN = "MEMBER_BREAKDOWN"
    COMPONENT_ATTACHMENTS = "COMPONENT_ATTACHMENTS"
    COORDINATE_NORMALIZATION = "COORDINATE_NORMALIZATION"
    SOLID_MESH_EXTRACTION = "SOLID_MESH_EXTRACTION"
    SPATIAL_INDEXING = "SPATIAL_INDEXING"
    VIEWPORT_VALIDATION = "VIEWPORT_VALIDATION"
    EXPORT_SUMMARY = "EXPORT_SUMMARY"


@dataclass
class DiagnosticLogEntry:
    """Individual structured timestamped log event."""
    timestamp: str = field(default_factory=lambda: datetime.datetime.now(datetime.timezone.utc).isoformat())
    level: LogLevel = LogLevel.INFO
    stage: DiagnosticStage = DiagnosticStage.ENGINE_DETECTION
    message: str = ""
    details: Dict[str, Any] = field(default_factory=dict)
    elapsed_ms: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "timestamp": self.timestamp,
            "level": self.level.value,
            "stage": self.stage.value,
            "message": self.message,
            "details": self.details,
            "elapsed_ms": round(self.elapsed_ms, 3)
        }

    def format_line(self) -> str:
        # Formatted console/log line: [2026-08-15T00:00:00.000Z] [INFO] [STAGE] message
        ts_short = self.timestamp.replace("T", " ")[:23]
        return f"[{ts_short}] [{self.level.value:7s}] [{self.stage.value:24s}] {self.message}"


@dataclass
class MemberBreakdownStats:
    """Statistical breakdown of structural members and assemblies."""
    total_objects: int = 0
    columns_count: int = 0
    girders_count: int = 0
    beams_count: int = 0
    braces_count: int = 0
    plates_count: int = 0
    assemblies_count: int = 0
    bolts_count: int = 0
    welds_count: int = 0
    reinforcements_count: int = 0
    other_count: int = 0
    profiles_summary: Dict[str, int] = field(default_factory=dict)
    materials_summary: Dict[str, int] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class CoordinateNormalizationStats:
    """Statistics for coordinate normalization and ground level shift."""
    original_min_x: float = 0.0
    original_min_y: float = 0.0
    original_min_z: float = 0.0
    original_max_x: float = 0.0
    original_max_y: float = 0.0
    original_max_z: float = 0.0
    shift_offset_x: float = 0.0
    shift_offset_y: float = 0.0
    shift_offset_z: float = 0.0
    ground_level_z_mm: float = 0.0
    normalized_span_x: float = 0.0
    normalized_span_y: float = 0.0
    normalized_span_z: float = 0.0
    grid_bounds: Dict[str, Any] = field(default_factory=dict)
    is_ground_shifted: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class SpatialIndexStats:
    """Metrics for R-Tree spatial indexing and 60 FPS viewport validation."""
    element_count: int = 0
    build_time_ms: float = 0.0
    tree_depth: int = 1
    total_leaf_nodes: int = 0
    spatial_query_avg_ms: float = 0.0
    viewport_fps_target: float = 60.0
    viewport_actual_fps: float = 60.0
    frame_render_budget_ms: float = 16.667
    actual_frame_time_ms: float = 0.0
    is_60fps_ready: bool = True
    viewport_status: str = "OPTIMAL_60FPS"

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class ImportDiagnosticLogger:
    """
    Real-Time Import Diagnostic Logger.
    Provides structured diagnostic telemetry, live metric recording,
    and automatic formatting during BIM model import & mesh reconstruction.
    """

    def __init__(self, session_name: str = "BIM_Import_Session"):
        self.session_name = session_name
        self.start_time = time.perf_counter()
        self.start_timestamp = datetime.datetime.now(datetime.timezone.utc).isoformat()
        self.entries: List[DiagnosticLogEntry] = []
        self.listeners: List[Callable[[DiagnosticLogEntry], None]] = []

        # Current session state metrics
        self.detected_engine: ImportEngineType = ImportEngineType.UNKNOWN
        self.engine_details: Dict[str, Any] = {}
        self.member_stats = MemberBreakdownStats()
        self.component_counts: Dict[str, int] = {}
        self.uel_macro_attachments: List[Dict[str, Any]] = []
        self.coord_stats = CoordinateNormalizationStats()
        self.spatial_stats = SpatialIndexStats()
        self.solid_mesh_stats: Dict[str, Any] = {
            "total_faces": 0,
            "total_polyloops": 0,
            "total_cuts": 0,
            "total_triangles": 0,
            "parts_processed": 0
        }

    # -------------------------------------------------------------------------
    # Core Logging Utilities
    # -------------------------------------------------------------------------
    def log(
        self,
        level: LogLevel,
        stage: DiagnosticStage,
        message: str,
        details: Optional[Dict[str, Any]] = None
    ) -> DiagnosticLogEntry:
        """Add a structured timestamped log entry."""
        elapsed = (time.perf_counter() - self.start_time) * 1000.0
        entry = DiagnosticLogEntry(
            timestamp=datetime.datetime.now(datetime.timezone.utc).isoformat(),
            level=level,
            stage=stage,
            message=message,
            details=details or {},
            elapsed_ms=elapsed
        )
        self.entries.append(entry)

        # Notify active listeners
        for listener in self.listeners:
            try:
                listener(entry)
            except Exception as ex:
                logger.error(f"Error in diagnostic log listener: {ex}")

        # Mirror to standard python logging
        log_line = entry.format_line()
        if level in (LogLevel.ERROR, LogLevel.CRITICAL):
            logger.error(log_line)
        elif level == LogLevel.WARNING:
            logger.warning(log_line)
        elif level == LogLevel.DEBUG:
            logger.debug(log_line)
        else:
            logger.info(log_line)

        return entry

    def add_listener(self, callback: Callable[[DiagnosticLogEntry], None]) -> None:
        """Register a callback for real-time streaming telemetry."""
        if callback not in self.listeners:
            self.listeners.append(callback)

    def remove_listener(self, callback: Callable[[DiagnosticLogEntry], None]) -> None:
        """Unregister a telemetry callback."""
        if callback in self.listeners:
            self.listeners.remove(callback)

    # -------------------------------------------------------------------------
    # 1. Engine Detection Logging
    # -------------------------------------------------------------------------
    def log_engine_detection(
        self,
        engine_type: Union[ImportEngineType, str],
        source_path: str = "",
        details: Optional[Dict[str, Any]] = None
    ) -> DiagnosticLogEntry:
        """
        Log detected import engine (Open API vs IFC2x3/4 vs DB1 vs Native CAD/3D).
        """
        if isinstance(engine_type, str):
            # Resolve to enum or fallback
            for e in ImportEngineType:
                if e.value.lower() == engine_type.lower() or e.name.lower() == engine_type.lower():
                    self.detected_engine = e
                    break
            else:
                self.detected_engine = ImportEngineType.UNKNOWN
        else:
            self.detected_engine = engine_type

        d = details or {}
        if source_path:
            d["source_path"] = str(source_path)
        d["engine"] = self.detected_engine.value

        self.engine_details = d
        msg = f"Engine detected: [{self.detected_engine.value}] for path '{source_path}'"
        return self.log(
            level=LogLevel.INFO,
            stage=DiagnosticStage.ENGINE_DETECTION,
            message=msg,
            details=d
        )

    # -------------------------------------------------------------------------
    # 2. Structural Member Breakdown Logging
    # -------------------------------------------------------------------------
    def log_member_breakdown(
        self,
        objects_or_summary: Union[List[Dict[str, Any]], Dict[str, Any]]
    ) -> DiagnosticLogEntry:
        """
        Log structural member breakdown (Columns, Girders, Beams, Braces, Plates, Assemblies).
        """
        stats = MemberBreakdownStats()

        if isinstance(objects_or_summary, dict) and "columns_count" in objects_or_summary:
            # Pre-aggregated dictionary passed
            for k, v in objects_or_summary.items():
                if hasattr(stats, k):
                    setattr(stats, k, v)
        else:
            # List of raw or parsed object dictionaries or result dictionary containing "objects"
            if isinstance(objects_or_summary, dict):
                obj_list = objects_or_summary.get("objects", [])
                extra_assemblies = objects_or_summary.get("assemblies", [])
                extra_bolts = objects_or_summary.get("bolts", [])
                extra_welds = objects_or_summary.get("welds", [])
            else:
                obj_list = objects_or_summary if isinstance(objects_or_summary, list) else []
                extra_assemblies = []
                extra_bolts = []
                extra_welds = []

            stats.total_objects = len(obj_list)
            assemblies_seen = set()

            for obj in obj_list:
                if not isinstance(obj, dict):
                    continue
                otype = str(obj.get("type", obj.get("ObjectType", ""))).upper()
                name = str(obj.get("name", obj.get("Name", ""))).upper()
                prof = str(obj.get("profile", obj.get("Profile", ""))).upper()
                mat = str(obj.get("material", obj.get("Material", ""))).upper()

                if prof:
                    stats.profiles_summary[prof] = stats.profiles_summary.get(prof, 0) + 1
                if mat:
                    stats.materials_summary[mat] = stats.materials_summary.get(mat, 0) + 1

                # Track assemblies
                asm_mark = obj.get("assembly_mark") or obj.get("assembly_number")
                if asm_mark and str(asm_mark).strip() not in ("?", "...", "-"):
                    assemblies_seen.add(str(asm_mark).strip())
                elif obj.get("is_main_part"):
                    stats.assemblies_count += 1

                # Check connection elements
                bolts = obj.get("bolts", obj.get("BoltIds", []))
                welds = obj.get("welds", obj.get("WeldIds", []))
                rebar = obj.get("reinforcements", obj.get("ReinforcementIds", []))
                stats.bolts_count += len(bolts) if isinstance(bolts, list) else int(bolts or 0)
                stats.welds_count += len(welds) if isinstance(welds, list) else int(welds or 0)
                stats.reinforcements_count += len(rebar) if isinstance(rebar, list) else int(rebar or 0)

                # Classify member type
                if otype == "COLUMN" or "COLUMN" in name or name.startswith("C") and any(c.isdigit() for c in name):
                    stats.columns_count += 1
                elif "GIRDER" in name or "GIRDER" in otype or "MAIN BEAM" in name:
                    stats.girders_count += 1
                elif otype in ("BEAM", "POLYBEAM") or "BEAM" in name or "RAFTER" in name:
                    stats.beams_count += 1
                elif "BRACE" in otype or "BRACING" in name or "BRACE" in name or "TRUSS" in name:
                    stats.braces_count += 1
                elif otype in ("PLATE", "CONTOURPLATE", "BASEPLATE") or "PL" in prof or "PLATE" in name:
                    stats.plates_count += 1
                elif otype == "ASSEMBLY":
                    stats.assemblies_count += 1
                else:
                    stats.other_count += 1

            if assemblies_seen:
                stats.assemblies_count = max(stats.assemblies_count, len(assemblies_seen))
            if extra_assemblies:
                stats.assemblies_count = max(stats.assemblies_count, len(extra_assemblies))
            if extra_bolts and stats.bolts_count == 0:
                stats.bolts_count = len(extra_bolts)
            if extra_welds and stats.welds_count == 0:
                stats.welds_count = len(extra_welds)

        self.member_stats = stats
        details = stats.to_dict()

        msg = (
            f"Structural Breakdown: Total={stats.total_objects} | "
            f"Columns={stats.columns_count}, Girders={stats.girders_count}, "
            f"Beams={stats.beams_count}, Braces={stats.braces_count}, "
            f"Plates={stats.plates_count}, Assemblies={stats.assemblies_count}, "
            f"Bolts={stats.bolts_count}, Welds={stats.welds_count}"
        )

        return self.log(
            level=LogLevel.SUCCESS if stats.total_objects > 0 else LogLevel.WARNING,
            stage=DiagnosticStage.MEMBER_BREAKDOWN,
            message=msg,
            details=details
        )

    # -------------------------------------------------------------------------
    # 3. Component & Custom .uel Macro Attachment Counts
    # -------------------------------------------------------------------------
    def log_component_attachments(
        self,
        component_counts: Optional[Union[Dict[str, int], int]] = None,
        uel_macros: Optional[List[Dict[str, Any]]] = None,
        uel_files: Optional[List[str]] = None,
        component_count: Optional[int] = None,
        uel_macro_count: Optional[int] = None
    ) -> DiagnosticLogEntry:
        """
        Log component & custom .uel macro attachment counts (Baseplates, Stiffeners, Copes, Gussets).
        """
        if isinstance(component_counts, int):
            component_count = component_counts
            counts = {"Custom_Components": component_counts}
        elif isinstance(component_counts, dict):
            counts = component_counts
        elif component_count is not None:
            counts = {"Custom_Components": component_count}
        else:
            counts = {}

        macros = uel_macros or []
        files = uel_files or []
        if uel_macro_count is not None and not files:
            files = [f"macro_{i}.uel" for i in range(uel_macro_count)]

        self.component_counts = counts
        self.uel_macro_attachments = macros

        total_attachments = sum(counts.values()) + len(macros)

        details = {
            "total_attachments": total_attachments,
            "component_type_counts": counts,
            "macro_instances_count": len(macros),
            "macro_files_loaded": [str(f) for f in files]
        }

        types_str = ", ".join(f"{k}: {v}" for k, v in counts.items()) if counts else "None"
        msg = f"Component Attachments: Total={total_attachments} | Types: [{types_str}] | .uel files={len(files)}"

        return self.log(
            level=LogLevel.INFO if total_attachments > 0 else LogLevel.DEBUG,
            stage=DiagnosticStage.COMPONENT_ATTACHMENTS,
            message=msg,
            details=details
        )

    # -------------------------------------------------------------------------
    # 4. Coordinate Normalization & Ground Level Shift (Z = 0.000 mm)
    # -------------------------------------------------------------------------
    def log_coordinate_normalization(
        self,
        original_bounds: Union[Dict[str, float], Tuple[float, float, float, float, float, float]],
        shift_offset: Union[Tuple[float, float, float], Dict[str, float]] = (0.0, 0.0, 0.0),
        ground_level_target_z: float = 0.0,
        grid_bounds: Optional[Dict[str, Any]] = None
    ) -> DiagnosticLogEntry:
        """
        Log coordinate normalization, ground level shift (Z = 0.000 mm), and grid bounds.
        """
        # Parse original bounds
        if isinstance(original_bounds, (tuple, list)) and len(original_bounds) >= 6:
            min_x, min_y, min_z, max_x, max_y, max_z = original_bounds[:6]
        elif isinstance(original_bounds, dict):
            min_x = float(original_bounds.get("min_x", 0.0))
            min_y = float(original_bounds.get("min_y", 0.0))
            min_z = float(original_bounds.get("min_z", 0.0))
            max_x = float(original_bounds.get("max_x", 0.0))
            max_y = float(original_bounds.get("max_y", 0.0))
            max_z = float(original_bounds.get("max_z", 0.0))
        else:
            min_x, min_y, min_z, max_x, max_y, max_z = (0.0, 0.0, 0.0, 0.0, 0.0, 0.0)

        # Parse shift offsets
        if isinstance(shift_offset, (tuple, list)) and len(shift_offset) >= 3:
            sx, sy, sz = shift_offset[:3]
        elif isinstance(shift_offset, dict):
            sx = float(shift_offset.get("dx", shift_offset.get("x", 0.0)))
            sy = float(shift_offset.get("dy", shift_offset.get("y", 0.0)))
            sz = float(shift_offset.get("dz", shift_offset.get("z", 0.0)))
        else:
            sx, sy, sz = 0.0, 0.0, 0.0

        span_x = max(0.0, max_x - min_x)
        span_y = max(0.0, max_y - min_y)
        span_z = max(0.0, max_z - min_z)

        is_shifted = (abs(sx) > 1e-6 or abs(sy) > 1e-6 or abs(sz) > 1e-6 or abs(min_z - ground_level_target_z) > 1e-6)

        stats = CoordinateNormalizationStats(
            original_min_x=min_x,
            original_min_y=min_y,
            original_min_z=min_z,
            original_max_x=max_x,
            original_max_y=max_y,
            original_max_z=max_z,
            shift_offset_x=sx,
            shift_offset_y=sy,
            shift_offset_z=sz,
            ground_level_z_mm=ground_level_target_z,
            normalized_span_x=span_x,
            normalized_span_y=span_y,
            normalized_span_z=span_z,
            grid_bounds=grid_bounds or {},
            is_ground_shifted=is_shifted
        )
        self.coord_stats = stats

        msg = (
            f"Coordinate Normalization: Ground Shift Z={stats.ground_level_z_mm:.3f} mm "
            f"(Offset: dx={sx:.1f}, dy={sy:.1f}, dz={sz:.1f} mm) | "
            f"Span: [{span_x:.1f} x {span_y:.1f} x {span_z:.1f} mm]"
        )

        return self.log(
            level=LogLevel.SUCCESS,
            stage=DiagnosticStage.COORDINATE_NORMALIZATION,
            message=msg,
            details=stats.to_dict()
        )

    # -------------------------------------------------------------------------
    # 5. R-Tree Spatial Index & 60 FPS Viewport Status
    # -------------------------------------------------------------------------
    def log_spatial_index(
        self,
        element_count: int,
        build_time_ms: float,
        tree_depth: int = 4,
        total_leaf_nodes: int = 0,
        spatial_query_avg_ms: float = 0.05
    ) -> DiagnosticLogEntry:
        """
        Log R-Tree spatial index build telemetry.
        """
        self.spatial_stats.element_count = element_count
        self.spatial_stats.build_time_ms = build_time_ms
        self.spatial_stats.tree_depth = tree_depth
        self.spatial_stats.total_leaf_nodes = total_leaf_nodes or max(1, element_count // 16)
        self.spatial_stats.spatial_query_avg_ms = spatial_query_avg_ms

        msg = (
            f"R-Tree Spatial Index built: {element_count} elements in {build_time_ms:.2f} ms "
            f"(Depth={tree_depth}, Leaves={self.spatial_stats.total_leaf_nodes}, "
            f"Query={spatial_query_avg_ms*1000:.1f} us)"
        )

        return self.log(
            level=LogLevel.INFO,
            stage=DiagnosticStage.SPATIAL_INDEXING,
            message=msg,
            details=self.spatial_stats.to_dict()
        )

    def log_viewport_status(
        self,
        fps_target: float = 60.0,
        actual_fps: float = 60.0,
        actual_frame_time_ms: float = 16.667,
        status: str = "OPTIMAL_60FPS"
    ) -> DiagnosticLogEntry:
        """
        Log 60 FPS Viewport real-time rendering status and frame budget check.
        """
        frame_budget_ms = 1000.0 / fps_target if fps_target > 0 else 16.667
        is_ready = actual_frame_time_ms <= frame_budget_ms + 0.5 or actual_fps >= (fps_target * 0.95)

        self.spatial_stats.viewport_fps_target = fps_target
        self.spatial_stats.viewport_actual_fps = actual_fps
        self.spatial_stats.frame_render_budget_ms = frame_budget_ms
        self.spatial_stats.actual_frame_time_ms = actual_frame_time_ms
        self.spatial_stats.is_60fps_ready = is_ready
        self.spatial_stats.viewport_status = status

        level = LogLevel.SUCCESS if is_ready else LogLevel.WARNING
        msg = (
            f"Viewport Performance: {status} | Actual: {actual_fps:.1f} FPS "
            f"({actual_frame_time_ms:.2f} ms / budget {frame_budget_ms:.2f} ms) | Target: {fps_target:.0f} FPS"
        )

        return self.log(
            level=level,
            stage=DiagnosticStage.VIEWPORT_VALIDATION,
            message=msg,
            details=self.spatial_stats.to_dict()
        )

    # -------------------------------------------------------------------------
    # 6. Deep Solid Mesh & Face Polyloop Extraction Logging
    # -------------------------------------------------------------------------
    def log_solid_mesh_extraction(
        self,
        part_id: Union[int, str],
        face_count: int,
        polyloop_count: int,
        cut_count: int,
        triangle_count: int,
        elapsed_ms: float = 0.0,
        part_mark: str = ""
    ) -> DiagnosticLogEntry:
        """
        Log deep solid mesh, face polyloops, and cut extraction for a part.
        """
        self.solid_mesh_stats["parts_processed"] += 1
        self.solid_mesh_stats["total_faces"] += face_count
        self.solid_mesh_stats["total_polyloops"] += polyloop_count
        self.solid_mesh_stats["total_cuts"] += cut_count
        self.solid_mesh_stats["total_triangles"] += triangle_count

        details = {
            "part_id": str(part_id),
            "part_mark": part_mark,
            "face_count": face_count,
            "polyloop_count": polyloop_count,
            "cut_count": cut_count,
            "triangle_count": triangle_count,
            "elapsed_ms": round(elapsed_ms, 3)
        }

        msg = (
            f"Solid Mesh Extracted: Part #{part_id} ({part_mark}) -> {face_count} Faces, "
            f"{polyloop_count} Polyloops, {cut_count} Cuts, {triangle_count} Triangles ({elapsed_ms:.2f} ms)"
        )

        return self.log(
            level=LogLevel.DEBUG,
            stage=DiagnosticStage.SOLID_MESH_EXTRACTION,
            message=msg,
            details=details
        )

    # -------------------------------------------------------------------------
    # 7. Summary & Reports
    # -------------------------------------------------------------------------
    def get_summary(self) -> Dict[str, Any]:
        """Return high-level structured diagnostic summary."""
        total_time_ms = (time.perf_counter() - self.start_time) * 1000.0
        return {
            "session_name": self.session_name,
            "start_timestamp": self.start_timestamp,
            "total_elapsed_ms": round(total_time_ms, 2),
            "detected_engine": self.detected_engine.value,
            "total_log_entries": len(self.entries),
            "member_breakdown": self.member_stats.to_dict(),
            "component_attachments": {
                "counts": self.component_counts,
                "uel_macro_instances": len(self.uel_macro_attachments)
            },
            "coordinate_normalization": self.coord_stats.to_dict(),
            "spatial_and_viewport": self.spatial_stats.to_dict(),
            "solid_mesh_totals": self.solid_mesh_stats,
            "error_count": sum(1 for e in self.entries if e.level in (LogLevel.ERROR, LogLevel.CRITICAL)),
            "warning_count": sum(1 for e in self.entries if e.level == LogLevel.WARNING)
        }

    def to_text_report(self) -> str:
        """Generate human-readable text diagnostic report."""
        summary = self.get_summary()
        lines = [
            "================================================================================",
            f"  NEXTRUCTURES REAL-TIME BIM IMPORT DIAGNOSTIC REPORT: {self.session_name}",
            "================================================================================",
            f"Timestamp:       {self.start_timestamp}",
            f"Engine Detected: {summary['detected_engine']}",
            f"Total Duration:  {summary['total_elapsed_ms']} ms",
            f"Warnings/Errors: {summary['warning_count']} W / {summary['error_count']} E",
            "--------------------------------------------------------------------------------",
            "  STRUCTURAL MEMBER BREAKDOWN",
            "--------------------------------------------------------------------------------",
            f"Total Members:   {self.member_stats.total_objects}",
            f"  - Columns:     {self.member_stats.columns_count}",
            f"  - Girders:     {self.member_stats.girders_count}",
            f"  - Beams:       {self.member_stats.beams_count}",
            f"  - Braces:      {self.member_stats.braces_count}",
            f"  - Plates:      {self.member_stats.plates_count}",
            f"  - Assemblies:  {self.member_stats.assemblies_count}",
            f"  - Bolts/Welds: {self.member_stats.bolts_count} Bolts / {self.member_stats.welds_count} Welds",
            "--------------------------------------------------------------------------------",
            "  COORDINATE NORMALIZATION & GROUND SHIFT",
            "--------------------------------------------------------------------------------",
            f"Ground Level:    Z = {self.coord_stats.ground_level_z_mm:.3f} mm",
            f"Shift Offset:    dx={self.coord_stats.shift_offset_x:.1f}, dy={self.coord_stats.shift_offset_y:.1f}, dz={self.coord_stats.shift_offset_z:.1f} mm",
            f"Bounding Span:   {self.coord_stats.normalized_span_x:.1f} x {self.coord_stats.normalized_span_y:.1f} x {self.coord_stats.normalized_span_z:.1f} mm",
            "--------------------------------------------------------------------------------",
            "  R-TREE SPATIAL INDEX & 60 FPS VIEWPORT STATUS",
            "--------------------------------------------------------------------------------",
            f"R-Tree Elements: {self.spatial_stats.element_count} (Build: {self.spatial_stats.build_time_ms:.2f} ms)",
            f"Viewport Status: {self.spatial_stats.viewport_status} ({self.spatial_stats.viewport_actual_fps:.1f} FPS @ {self.spatial_stats.actual_frame_time_ms:.2f} ms/frame)",
            f"60 FPS Ready:    {self.spatial_stats.is_60fps_ready}",
            "--------------------------------------------------------------------------------",
            "  SOLID MESH & POLYLOOP EXTRACTION",
            "--------------------------------------------------------------------------------",
            f"Parts Processed: {self.solid_mesh_stats['parts_processed']}",
            f"Total Faces:     {self.solid_mesh_stats['total_faces']}",
            f"Total Polyloops: {self.solid_mesh_stats['total_polyloops']}",
            f"Total Cuts:      {self.solid_mesh_stats['total_cuts']}",
            f"Total Triangles: {self.solid_mesh_stats['total_triangles']}",
            "================================================================================"
        ]
        return "\n".join(lines)

    def to_json(self) -> str:
        """Export full session log and summary as JSON string."""
        data = {
            "summary": self.get_summary(),
            "log_entries": [e.to_dict() for e in self.entries]
        }
        return json.dumps(data, indent=2)
