"""
representation_controller.py - Tekla Structures 2022 5-Tier Representation Mode Engine.

Implements authentic Trimble Tekla Structures representation tier state machine:
- Parts 5-tier representation (Ctrl+1..5):
    Ctrl+1: Wireframe
    Ctrl+2: Shaded Wireframe (translucent X-Ray)
    Ctrl+3: Grayscale / Hidden Lines
    Ctrl+4: Rendered (Color by Class solid constructive)
    Ctrl+5: Show Only Selected Part
- Components & Fasteners 5-tier representation (Shift+1..5):
    Shift+1: Wireframe (bolt centerlines, hole cylinders, weld reference lines, rebar centerlines)
    Shift+2: Shaded Wireframe (fast crosshairs, translucent fastener bodies)
    Shift+3: Grayscale (solid fastener/weld/rebar geometry in neutral steel tone)
    Shift+4: Rendered (full volumetric ISO 4014 / DIN 6914 solid meshes, weld beads, ribbed rebar)
    Shift+5: Show Only Selected Component / Fastener

Strict Zero-Emoji Policy Enforced.
"""

from __future__ import annotations
from enum import Enum, auto
from typing import Dict, Any, Optional, Tuple, Union
from PySide6.QtGui import QColor


class RepresentationTier(Enum):
    """Canonical 5-tier representation levels matching Tekla Structures 2022."""
    WIREFRAME = 1
    SHADED = 2
    GRAYSCALE = 3
    RENDERED = 4
    SHOW_ONLY_SELECTED = 5

    @classmethod
    def from_string(cls, name_or_alias: str) -> "RepresentationTier":
        """Resolves string alias or numeric character to RepresentationTier enum."""
        raw = str(name_or_alias).strip().upper()
        if raw in ("1", "WIREFRAME", "WIRE"):
            return cls.WIREFRAME
        elif raw in ("2", "SHADED", "XRAY", "X-RAY", "SHADED_WIREFRAME", "OUTLINES"):
            return cls.SHADED
        elif raw in ("3", "GRAYSCALE", "HIDDENLINES", "HIDDEN_LINES", "HIDDEN", "GREYSCALE"):
            return cls.GRAYSCALE
        elif raw in ("4", "RENDERED", "COLOR_RENDERED", "SOLID", "COLOR"):
            return cls.RENDERED
        elif raw in ("5", "SHOWONLYSELECTED", "SHOW_SELECTED", "SELECTED_ONLY", "ONLY_SELECTED"):
            return cls.SHOW_ONLY_SELECTED
        # Default fallback is Rendered
        return cls.RENDERED

    def to_canonical_name(self) -> str:
        """Returns standard PascalCase name used across OpenBIM."""
        names = {
            RepresentationTier.WIREFRAME: "Wireframe",
            RepresentationTier.SHADED: "Shaded",
            RepresentationTier.GRAYSCALE: "HiddenLines",
            RepresentationTier.RENDERED: "Rendered",
            RepresentationTier.SHOW_ONLY_SELECTED: "ShowOnlySelected",
        }
        return names.get(self, "Rendered")


class RepresentationController:
    """
    State machine controlling visual representations for parts, bolts, welds, rebars,
    and components across all 3D viewports.
    """

    def __init__(
        self,
        part_tier: Union[RepresentationTier, str, int] = RepresentationTier.RENDERED,
        component_tier: Union[RepresentationTier, str, int] = RepresentationTier.RENDERED
    ) -> None:
        self.part_tier: RepresentationTier = (
            part_tier if isinstance(part_tier, RepresentationTier) else RepresentationTier.from_string(str(part_tier))
        )
        self.component_tier: RepresentationTier = (
            component_tier if isinstance(component_tier, RepresentationTier) else RepresentationTier.from_string(str(component_tier))
        )

        # Grayscale color palette constants
        self.gray_fill: QColor = QColor("#64748b")
        self.gray_border: QColor = QColor("#334155")
        self.wire_color: QColor = QColor("#94a3b8")

    # -------------------------------------------------------------------------
    # Part Representation (Ctrl+1..5)
    # -------------------------------------------------------------------------

    def set_part_tier(self, tier_or_val: Union[RepresentationTier, str, int]) -> str:
        """Sets part display mode and returns the canonical mode name."""
        if isinstance(tier_or_val, RepresentationTier):
            self.part_tier = tier_or_val
        else:
            self.part_tier = RepresentationTier.from_string(str(tier_or_val))
        return self.get_part_tier_name()

    def get_part_tier(self) -> RepresentationTier:
        """Returns current RepresentationTier enum for parts."""
        return self.part_tier

    def get_part_tier_name(self) -> str:
        """Returns canonical string name for parts: Wireframe, Shaded, HiddenLines, Rendered, ShowOnlySelected."""
        return self.part_tier.to_canonical_name()

    def get_part_render_style(self, base_fill: QColor, base_border: QColor, is_selected: bool) -> Dict[str, Any]:
        """
        Evaluates visual rendering styles (fill color, border color, opacity, visibility)
        for structural parts under the active part tier.
        """
        tier = self.part_tier

        # Tier 5: Show only selected parts
        if tier == RepresentationTier.SHOW_ONLY_SELECTED and not is_selected:
            return {"visible": False}

        if tier == RepresentationTier.WIREFRAME:
            # Fully hollow wireframe
            fill = QColor(0, 0, 0, 0)
            border = QColor("#38bdf8") if is_selected else self.wire_color
            return {
                "visible": True,
                "fill": fill,
                "border": border,
                "wire_only": True,
                "opacity": 0.0,
                "edge_width": 1.5 if is_selected else 1.0,
                "draw_faces": False
            }

        elif tier == RepresentationTier.SHADED:
            # Translucent X-ray shaded wireframe
            fill = QColor(base_fill)
            fill.setAlpha(65)  # 25% opacity
            border = QColor("#38bdf8") if is_selected else base_border
            return {
                "visible": True,
                "fill": fill,
                "border": border,
                "wire_only": False,
                "opacity": 0.25,
                "edge_width": 1.5 if is_selected else 1.0,
                "draw_faces": True
            }

        elif tier == RepresentationTier.GRAYSCALE:
            # Desaturated grayscale / hidden lines
            fill = QColor(self.gray_fill)
            fill.setAlpha(255)
            border = QColor("#38bdf8") if is_selected else self.gray_border
            return {
                "visible": True,
                "fill": fill,
                "border": border,
                "wire_only": False,
                "opacity": 1.0,
                "edge_width": 1.5 if is_selected else 1.0,
                "draw_faces": True
            }

        else:
            # Rendered (Solid shaded by Class)
            fill = QColor(base_fill)
            fill.setAlpha(255)
            border = QColor("#38bdf8") if is_selected else base_border
            return {
                "visible": True,
                "fill": fill,
                "border": border,
                "wire_only": False,
                "opacity": 1.0,
                "edge_width": 2.0 if is_selected else 1.0,
                "draw_faces": True
            }

    # -------------------------------------------------------------------------
    # Component / Fastener Representation (Shift+1..5)
    # -------------------------------------------------------------------------

    def set_component_tier(self, tier_or_val: Union[RepresentationTier, str, int]) -> str:
        """Sets component display mode and returns the canonical mode name."""
        if isinstance(tier_or_val, RepresentationTier):
            self.component_tier = tier_or_val
        else:
            self.component_tier = RepresentationTier.from_string(str(tier_or_val))
        return self.get_component_tier_name()

    def get_component_tier(self) -> RepresentationTier:
        """Returns current RepresentationTier enum for components."""
        return self.component_tier

    def get_component_tier_name(self) -> str:
        """Returns canonical string name for components: Wireframe, Shaded, HiddenLines, Rendered, ShowOnlySelected."""
        return self.component_tier.to_canonical_name()

    def resolve_bolt_representation(self, is_selected: bool) -> Dict[str, Any]:
        """
        Determines the exact geometric fidelity for bolts:
        - Tier 1: Centerline wireframe and hole cylinder outline
        - Tier 2: Fast crosshairs + hole cylinders + translucent heads
        - Tier 3: Grayscale solid bolt heads, shanks, nuts, and washers
        - Tier 4: Full constructible ISO 4014 / DIN 6914 solid meshes
        - Tier 5: Culled if unselected
        """
        tier = self.component_tier
        if tier == RepresentationTier.SHOW_ONLY_SELECTED and not is_selected:
            return {"visible": False}

        if tier == RepresentationTier.WIREFRAME:
            return {
                "visible": True,
                "fidelity": "WIREFRAME",
                "show_centerline": True,
                "show_crosshair": False,
                "show_hole_cylinder": True,
                "show_solid_mesh": False,
                "wire_only": True,
                "grayscale": False
            }
        elif tier == RepresentationTier.SHADED:
            return {
                "visible": True,
                "fidelity": "FAST_CROSS",
                "show_centerline": True,
                "show_crosshair": True,
                "show_hole_cylinder": True,
                "show_solid_mesh": True,
                "wire_only": False,
                "alpha": 80,
                "grayscale": False
            }
        elif tier == RepresentationTier.GRAYSCALE:
            return {
                "visible": True,
                "fidelity": "EXACT_SOLID",
                "show_centerline": False,
                "show_crosshair": False,
                "show_hole_cylinder": True,
                "show_solid_mesh": True,
                "wire_only": False,
                "alpha": 255,
                "grayscale": True
            }
        else:
            # Rendered
            return {
                "visible": True,
                "fidelity": "EXACT_SOLID",
                "show_centerline": False,
                "show_crosshair": False,
                "show_hole_cylinder": True,
                "show_solid_mesh": True,
                "wire_only": False,
                "alpha": 255,
                "grayscale": False
            }

    def resolve_weld_representation(self, is_selected: bool) -> Dict[str, Any]:
        """
        Determines the exact geometric fidelity for welds:
        - Tier 1: 1D path polyline
        - Tier 2: Translucent weld profile bead outline
        - Tier 3: Grayscale solid weld volume
        - Tier 4: Full volumetric convex/fillet solid bead mesh
        - Tier 5: Culled if unselected
        """
        tier = self.component_tier
        if tier == RepresentationTier.SHOW_ONLY_SELECTED and not is_selected:
            return {"visible": False}

        if tier == RepresentationTier.WIREFRAME:
            return {
                "visible": True,
                "fidelity": "PATH_ONLY",
                "show_path": True,
                "show_scallops": False,
                "show_mesh": False,
                "grayscale": False
            }
        elif tier == RepresentationTier.SHADED:
            return {
                "visible": True,
                "fidelity": "SHADED_OUTLINE",
                "show_path": True,
                "show_scallops": True,
                "show_mesh": True,
                "alpha": 100,
                "grayscale": False
            }
        elif tier == RepresentationTier.GRAYSCALE:
            return {
                "visible": True,
                "fidelity": "VOLUMETRIC_SOLID",
                "show_path": False,
                "show_scallops": True,
                "show_mesh": True,
                "alpha": 255,
                "grayscale": True
            }
        else:
            return {
                "visible": True,
                "fidelity": "VOLUMETRIC_SOLID",
                "show_path": False,
                "show_scallops": True,
                "show_mesh": True,
                "alpha": 255,
                "grayscale": False
            }

    def resolve_rebar_representation(self, is_selected: bool) -> Dict[str, Any]:
        """
        Determines the exact geometric fidelity for rebar sets:
        - Tier 1: Polyline centerlines
        - Tier 2: Centerlines with hook indicators and bar diameter circles
        - Tier 3: Grayscale 3D cylinders
        - Tier 4: Realistic ribbed steel volumetric meshes
        - Tier 5: Culled if unselected
        """
        tier = self.component_tier
        if tier == RepresentationTier.SHOW_ONLY_SELECTED and not is_selected:
            return {"visible": False}

        if tier == RepresentationTier.WIREFRAME:
            return {
                "visible": True,
                "fidelity": "CENTERLINE",
                "render_solid": False,
                "grayscale": False
            }
        elif tier == RepresentationTier.SHADED:
            return {
                "visible": True,
                "fidelity": "CYLINDER_SHADED",
                "render_solid": True,
                "alpha": 100,
                "grayscale": False
            }
        elif tier == RepresentationTier.GRAYSCALE:
            return {
                "visible": True,
                "fidelity": "CYLINDER_SOLID",
                "render_solid": True,
                "alpha": 255,
                "grayscale": True
            }
        else:
            return {
                "visible": True,
                "fidelity": "RIBBED_SOLID",
                "render_solid": True,
                "alpha": 255,
                "grayscale": False
            }

    # -------------------------------------------------------------------------
    # Keyboard Accelerator Dispatch
    # -------------------------------------------------------------------------

    def handle_shortcut(self, key_number: int, is_ctrl: bool, is_shift: bool) -> Optional[Tuple[str, str]]:
        """
        Dispatches numeric keyboard accelerators (1..5):
        - Ctrl+1..5 -> Parts representation mode
        - Shift+1..5 -> Components representation mode
        Returns tuple of (target, new_mode_name) or None if unhandled.
        """
        if key_number not in (1, 2, 3, 4, 5):
            return None

        tier = RepresentationTier(key_number)
        if is_ctrl and not is_shift:
            name = self.set_part_tier(tier)
            return ("PARTS", name)
        elif is_shift and not is_ctrl:
            name = self.set_component_tier(tier)
            return ("COMPONENTS", name)

        return None
