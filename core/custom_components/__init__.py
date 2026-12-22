"""
core/custom_components package initialization.
Exports CustomComponentDefinition, VariableEngine, CustomComponentEngine, and CustomComponentCatalogManager.
"""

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
