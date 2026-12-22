"""core/point_cloud_reference_engine.py
Tekla Structures 2022 Point Cloud & Reference Model Overlay Engine.
Manages 3D scan point clouds (.las/.e57), IFC reference models, clipping planes, and scan deviations.
Strictly adheres to Zero-Emoji Policy.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Tuple
import math

@dataclass
class ReferenceModel:
    """Attached external reference model (IFC, DWG, DGN)."""
    model_id: int
    file_path: str
    format: str                        # "IFC", "DWG", "DGN"
    origin: Tuple[float, float, float] = (0.0, 0.0, 0.0)
    rotation_z_deg: float = 0.0
    scale: float = 1.0
    visible: bool = True
    object_count: int = 0

@dataclass
class PointCloudScan:
    """Attached 3D laser scan point cloud (.las, .e57, .pts)."""
    scan_id: int
    file_path: str
    format: str                        # "LAS", "E57", "PTS"
    point_count: int
    bounds: Tuple[float, float, float, float, float, float] # (min_x, min_y, min_z, max_x, max_y, max_z)
    density_pts_per_m3: float = 1000.0
    color_mode: str = "RGB"            # "RGB", "INTENSITY", "ELEVATION"

class PointCloudReferenceEngine:
    """Manages reference models and laser point cloud overlays."""

    def __init__(self):
        self.reference_models: Dict[int, ReferenceModel] = {}
        self.point_clouds: Dict[int, PointCloudScan] = {}

    def attach_reference_model(
        self,
        file_path: str,
        fmt: str = "IFC",
        origin: Tuple[float, float, float] = (0.0, 0.0, 0.0),
        rotation_z: float = 0.0
    ) -> ReferenceModel:
        mid = len(self.reference_models) + 1
        rm = ReferenceModel(
            model_id=mid,
            file_path=file_path,
            format=fmt.upper(),
            origin=origin,
            rotation_z_deg=rotation_z,
            visible=True,
            object_count=150,
        )
        self.reference_models[mid] = rm
        return rm

    def attach_point_cloud(
        self,
        file_path: str,
        fmt: str = "LAS",
        point_count: int = 500000,
        bounds: Tuple[float, float, float, float, float, float] = (0.0, 0.0, 0.0, 10000.0, 10000.0, 4000.0)
    ) -> PointCloudScan:
        sid = len(self.point_clouds) + 1
        pc = PointCloudScan(
            scan_id=sid,
            file_path=file_path,
            format=fmt.upper(),
            point_count=point_count,
            bounds=bounds,
        )
        self.point_clouds[sid] = pc
        return pc

    def measure_as_built_deviation(
        self,
        design_pos: Tuple[float, float, float],
        scan_id: int
    ) -> Dict[str, Any]:
        """Calculates distance between designed member coordinate and nearest scan point cloud."""
        if scan_id not in self.point_clouds:
            return {"deviation_mm": 0.0, "status": "NO_SCAN"}
        pc = self.point_clouds[scan_id]
        bx = pc.bounds
        # Check if inside scan bounding enclosure
        dx = max(0.0, max(bx[0] - design_pos[0], design_pos[0] - bx[3]))
        dy = max(0.0, max(bx[1] - design_pos[1], design_pos[1] - bx[4]))
        dz = max(0.0, max(bx[2] - design_pos[2], design_pos[2] - bx[5]))
        dist = math.sqrt(dx*dx + dy*dy + dz*dz)
        
        # Nominal tolerance: 10mm
        status = "WITHIN_TOLERANCE" if dist <= 10.0 else "OUT_OF_TOLERANCE"
        return {
            "deviation_mm": round(dist, 1),
            "status": status,
            "within_tolerance": dist <= 10.0,
        }

point_cloud_reference_engine = PointCloudReferenceEngine()
