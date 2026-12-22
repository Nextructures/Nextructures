"""
components.py

Custom Component & Macro Plugin SDK for OpenBIM Engine.
Allows structural engineers and software developers to write custom parametric steel/concrete
connections and macro components using clean Python decorators and classes.
"""

from __future__ import annotations
import inspect
from dataclasses import dataclass, field, fields
from typing import Type, Dict, Any, List, Callable, Optional

@dataclass
class ComponentAttribute:
    """Metadata for a parametric component input attribute."""
    name: str
    type_name: str
    default_value: Any
    description: str = ""
    unit: str = "mm"

class CustomComponent:
    """Base class for user-defined custom BIM components and macros."""
    name: str = "Custom Component"
    category: str = "General"
    description: str = "Parametric Custom Component"

    def __init__(self, primary_id: int = 0, secondary_ids: Optional[List[int]] = None):
        self.primary_id = primary_id
        self.secondary_ids = secondary_ids or []
        self._generated_parts: List[dict] = []
        self._generated_bolts: List[dict] = []
        self._generated_welds: List[dict] = []

    def evaluate(self) -> Dict[str, List[dict]]:
        """Executes component logic and generates physical parts, bolts, and welds."""
        raise NotImplementedError("Subclasses must implement evaluate()")

    @classmethod
    def get_attributes(cls) -> List[ComponentAttribute]:
        """Inspects dataclass or instance fields to generate component UI dialog specifications."""
        attrs = []
        for name, value in cls.__dict__.items():
            if not name.startswith("_") and not callable(value):
                attrs.append(ComponentAttribute(
                    name=name,
                    type_name=type(value).__name__,
                    default_value=value
                ))
        return attrs

# Registry of all loaded custom components
COMPONENT_REGISTRY: Dict[str, Type[CustomComponent]] = {}

def component(name: str, category: str = "Custom", description: str = ""):
    """Decorator to register a custom component plugin."""
    def decorator(cls: Type[CustomComponent]):
        cls.name = name
        cls.category = category
        cls.description = description
        COMPONENT_REGISTRY[name] = cls
        return cls
    return decorator

# --- Example Custom Component Implementations ---

@component(name="Apex Haunch Connection", category="Rafters", description="Portal Frame Rafter Apex Haunch Connection")
class ApexHaunchConnection(CustomComponent):
    haunch_length: float = 1200.0   # mm
    haunch_depth: float = 400.0    # mm
    plate_thickness: float = 25.0   # mm
    bolt_diameter: float = 24.0     # mm
    bolt_rows: int = 4

    def evaluate(self) -> Dict[str, List[dict]]:
        self._generated_parts = [
            {"name": "HAUNCH_PLATE", "thickness": self.plate_thickness, "length": self.haunch_length, "depth": self.haunch_depth}
        ]
        self._generated_bolts = [
            {"diameter": self.bolt_diameter, "rows": self.bolt_rows, "columns": 2}
        ]
        return {
            "parts": self._generated_parts,
            "bolts": self._generated_bolts,
            "welds": self._generated_welds
        }

@component(name="Stair Stringer Cleat", category="Stairs", description="Stair Tread Cleat Plate")
class StairStringerCleat(CustomComponent):
    tread_width: float = 280.0    # mm
    cleat_thickness: float = 8.0   # mm
    bolt_diameter: float = 16.0    # mm

    def evaluate(self) -> Dict[str, List[dict]]:
        self._generated_parts = [
            {"name": "CLEAT_PLATE", "thickness": self.cleat_thickness, "width": self.tread_width}
        ]
        return {"parts": self._generated_parts, "bolts": [], "welds": []}
