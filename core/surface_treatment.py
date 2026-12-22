"""
core/surface_treatment.py

Surface Treatment, Protective Coatings & Fireproofing Specification Engine.
Matches Tekla Structures 2022 Surface Treatment detailing parity:
- Hot-Dip Galvanizing (ISO 1461)
- Intumescent Fireproofing (30, 60, 90, 120 min ratings)
- Protective Industrial Paint Systems (Epoxy Primer, Polyurethane Topcoat)
- Concrete Architectural Form Finishes and Tile Cladding
"""

from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Any, Optional


class SurfaceTreatmentType(str, Enum):
    GALVANIZING = "GALVANIZING"
    FIREPROOFING = "FIREPROOFING"
    PAINT_SYSTEM = "PAINT_SYSTEM"
    TILE = "TILE"
    FORM_FINISH = "FORM_FINISH"


@dataclass
class SurfaceTreatment:
    """Parametric specification of a surface treatment applied to a member or face."""
    id: int = 1
    name: str = "Hot-Dip Galvanized"
    treatment_type: str = SurfaceTreatmentType.GALVANIZING.value
    thickness_mm: float = 0.085          # 85 microns standard galvanizing
    fire_rating_min: int = 0             # Fire resistance duration (min)
    color_code: str = "#cbd5e1"          # Shimmering silver zinc tone
    surface_density_kg_m2: float = 0.60  # Added dry mass per m2
    description: str = "ISO 1461 Standard Hot-Dip Galvanizing"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "treatment_type": self.treatment_type,
            "thickness_mm": self.thickness_mm,
            "fire_rating_min": self.fire_rating_min,
            "color_code": self.color_code,
            "surface_density_kg_m2": self.surface_density_kg_m2,
            "description": self.description,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> SurfaceTreatment:
        return cls(
            id=data.get("id", 1),
            name=data.get("name", "Custom Surface Treatment"),
            treatment_type=data.get("treatment_type", SurfaceTreatmentType.PAINT_SYSTEM.value),
            thickness_mm=float(data.get("thickness_mm", 0.1)),
            fire_rating_min=int(data.get("fire_rating_min", 0)),
            color_code=data.get("color_code", "#94a3b8"),
            surface_density_kg_m2=float(data.get("surface_density_kg_m2", 0.0)),
            description=data.get("description", ""),
        )


# Industry Standard Detailing Presets matching Tekla Structures
SURFACE_TREATMENT_PRESETS: Dict[str, SurfaceTreatment] = {
    "GALV_ISO1461": SurfaceTreatment(
        id=1,
        name="Hot-Dip Galvanized (ISO 1461)",
        treatment_type=SurfaceTreatmentType.GALVANIZING.value,
        thickness_mm=0.085,
        fire_rating_min=0,
        color_code="#cbd5e1",
        surface_density_kg_m2=0.60,
        description="Hot-dip zinc coating 85 \u00b5m nominal for corrosive C3-C5 exterior environments.",
    ),
    "FP_60MIN": SurfaceTreatment(
        id=2,
        name="Intumescent Fireproofing (60 min)",
        treatment_type=SurfaceTreatmentType.FIREPROOFING.value,
        thickness_mm=1.80,
        fire_rating_min=60,
        color_code="#fed7aa",
        surface_density_kg_m2=2.25,
        description="Solvent-free thin-film intumescent coating certified for 60-minute fire resistance.",
    ),
    "FP_120MIN": SurfaceTreatment(
        id=3,
        name="Intumescent Fireproofing (120 min)",
        treatment_type=SurfaceTreatmentType.FIREPROOFING.value,
        thickness_mm=3.40,
        fire_rating_min=120,
        color_code="#fdba74",
        surface_density_kg_m2=4.20,
        description="High-build thick-film intumescent system for critical structural steel (120-minute R120).",
    ),
    "EPOXY_PRIMER": SurfaceTreatment(
        id=4,
        name="Zinc Phosphate Epoxy Primer",
        treatment_type=SurfaceTreatmentType.PAINT_SYSTEM.value,
        thickness_mm=0.075,
        fire_rating_min=0,
        color_code="#64748b",
        surface_density_kg_m2=0.15,
        description="Two-pack polyamide cured zinc phosphate epoxy blast primer (SA 2.5 preparation).",
    ),
    "PU_TOPCOAT": SurfaceTreatment(
        id=5,
        name="Aliphatic Polyurethane Gloss",
        treatment_type=SurfaceTreatmentType.PAINT_SYSTEM.value,
        thickness_mm=0.050,
        fire_rating_min=0,
        color_code="#38bdf8",
        surface_density_kg_m2=0.09,
        description="UV-resistant high-durability finish coat in standard Tekla Cyan/Blue.",
    ),
    "CONC_FAIR_FACED": SurfaceTreatment(
        id=6,
        name="Fair-Faced Concrete Form Finish",
        treatment_type=SurfaceTreatmentType.FORM_FINISH.value,
        thickness_mm=0.0,
        fire_rating_min=180,
        color_code="#94a3b8",
        surface_density_kg_m2=0.0,
        description="Architectural smooth plywood form finish with chamfered arrises.",
    ),
}

# Aliases for intuitive access
SURFACE_TREATMENT_PRESETS["INTUMESCENT_60"] = SURFACE_TREATMENT_PRESETS["FP_60MIN"]
SURFACE_TREATMENT_PRESETS["INTUMESCENT_120"] = SURFACE_TREATMENT_PRESETS["FP_120MIN"]


class SurfaceTreatmentEngine:
    """Computes geometric surface coverage areas and treatment coating dry masses."""

    @classmethod
    def calculate_surface_area(cls, obj: Dict[str, Any]) -> float:
        """Calculates total exterior surface area (m\u00b2) of the structural element."""
        t = str(obj.get("type", "BEAM")).upper()
        if t == "COLUMN":
            length = float(obj.get("dz", 3000.0))
            width = float(obj.get("dx", 300.0))
            depth = float(obj.get("dy", 300.0))
        else:
            length = float(obj.get("length", obj.get("dx", 4000.0)))
            width = float(obj.get("dy", 200.0))
            depth = float(obj.get("dz", 300.0))

        # 4-side perimeter * length + 2 end caps (converted from mm to m)
        perimeter_m = (2.0 * (width + depth)) / 1000.0
        length_m = length / 1000.0
        side_area = perimeter_m * length_m
        end_caps = 2.0 * (width * depth) / 1e6
        return round(side_area + end_caps, 2)

    @classmethod
    def calculate_treatment_mass(cls, obj: Any, treatment: Any = None) -> float:
        """Computes added mass (kg) of the applied protective coating on the element."""
        if isinstance(obj, SurfaceTreatment):
            treatment_obj = obj
            area = float(treatment)
            return round(area * treatment_obj.surface_density_kg_m2, 2)
        area = cls.calculate_surface_area(obj)
        return round(area * treatment.surface_density_kg_m2, 2)

    @classmethod
    def calculate_added_mass(cls, treatment: SurfaceTreatment, area_m2: float) -> float:
        """Computes added dry mass (kg) from treatment density and area."""
        return round(area_m2 * treatment.surface_density_kg_m2, 2)
