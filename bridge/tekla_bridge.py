"""
bridge/tekla_bridge.py

Tekla Bridge wrapper re-exporting enhanced export/tekla_bridge.py functionality
with deep solid mesh, exact solid face polyloops, cuts, and diagnostic logging.
"""

from export.tekla_bridge import (
    TeklaBridgeError,
    TeklaBridgeClient,
    Point3D,
    SolidFacePolyloop,
    SolidCut,
    DeepSolidMesh,
    ModelExportData,
    StructuralObject,
    BoltGroupData,
    AssemblyData,
    ProjectInfoData
)

__all__ = [
    "TeklaBridgeError",
    "TeklaBridgeClient",
    "Point3D",
    "SolidFacePolyloop",
    "SolidCut",
    "DeepSolidMesh",
    "ModelExportData",
    "StructuralObject",
    "BoltGroupData",
    "AssemblyData",
    "ProjectInfoData"
]
