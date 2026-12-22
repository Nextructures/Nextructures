"""
OpenBIM Viewport Subsystem.

Modular decomposition of Tekla Structures 2022 3D Viewport Architecture:
- ViewportCamera: Unbounded zoom, dynamic matrices, frustum culling, dynamic near-clip.
- RepresentationController: Canonical 5-tier representation engine (Ctrl+1..5, Shift+1..5).
- ViewportToolController: Snapping, ortho lock, direct numeric distance tracking.
- DirectManipulationController: 3D handles, dimension draggers, mini-toolbar trigger.
- ViewportRenderer: Multi-pass constructive geometry render pipeline.

Strict Zero-Emoji Policy Enforced.
"""

from gui.viewport.camera import ViewportCamera
from gui.viewport.representation_controller import (
    RepresentationController,
    RepresentationTier,
)
from gui.viewport.tool_controller import (
    ViewportToolController,
    ToolMode,
    SnapType,
    SnapCandidate,
)
from gui.viewport.direct_manipulation import (
    DirectManipulationController,
    DMHandle,
    DMHandleType,
    DMDimensionBadge,
)
from gui.viewport.renderer import ViewportRenderer

__all__ = [
    "ViewportCamera",
    "RepresentationController",
    "RepresentationTier",
    "ViewportToolController",
    "ToolMode",
    "SnapType",
    "SnapCandidate",
    "DirectManipulationController",
    "DMHandle",
    "DMHandleType",
    "DMDimensionBadge",
    "ViewportRenderer",
]
