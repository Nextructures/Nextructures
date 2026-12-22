"""
core/custom_component_engine.py

Top-level bridge and facade for the Tekla Structures 2022 Custom Component Studio Engine.
Exposes:
- CustomComponentEngine
- CustomComponentCatalogManager
- CustomComponentDefinition
- ComponentVariable, VariableType, VariableEngine
- PlaneBinding, ReferencePlane
- SubPartDefinition, SubPartType
- ComponentType

Strict zero-emoji compliance.
"""

from __future__ import annotations

from core.custom_components.component_schema import (
    ComponentType,
    VariableType,
    ReferencePlane,
    SubPartType,
    ComponentVariable,
    PlaneBinding,
    SubPartDefinition,
    CustomComponentDefinition,
    VariableEngine,
)

from core.custom_components.component_engine import (
    CustomComponentEngine,
    CustomComponentCatalogManager,
)

__all__ = [
    "ComponentType",
    "VariableType",
    "ReferencePlane",
    "SubPartType",
    "ComponentVariable",
    "PlaneBinding",
    "SubPartDefinition",
    "CustomComponentDefinition",
    "VariableEngine",
    "CustomComponentEngine",
    "CustomComponentCatalogManager",
]
