"""
drawings/drawing_template.py

Tekla-Standard Drawing Template System (.tpl).
Provides parametric layout templates, view rules, dimension styles, annotation rules,
BOM configurations, and title block presets for automated drawing production.
"""

import os
import json
from dataclasses import dataclass, field, asdict
from enum import Enum
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple


class TemplateType(str, Enum):
    ASSEMBLY = "Assembly (A)"
    SINGLE_PART = "Single Part (W)"
    GA = "GA (G)"
    CAST_UNIT = "Cast Unit (C)"


@dataclass
class ViewSlotRule:
    """Configures rules for an individual orthographic or 3D view projection."""
    enabled: bool = True
    view_type: str = "FRONT"  # FRONT, TOP, END, BOTTOM, ISOMETRIC, SECTION
    scale: str = "1:15"
    auto_scale: bool = True
    title_format: str = "{VIEW_TYPE} VIEW — {SCALE}"
    show_centerlines: bool = True
    show_hidden_lines: bool = False
    show_secondaries: bool = True
    show_welds: bool = True
    show_holes: bool = True


@dataclass
class DimensionRuleSet:
    """Configures automatic dimension generation and placement styles."""
    enable_overall_dimensions: bool = True
    enable_running_chains: bool = True
    enable_hole_group_dimensions: bool = True
    enable_section_dimensions: bool = True
    tick_style: str = "SLASH_45"  # SLASH_45, ARROW, DOT, ARCH_TICK
    text_height_pt: float = 8.0
    witness_line_gap_mm: float = 2.0
    witness_line_overshoot_mm: float = 3.0
    primary_offset_mm: float = 25.0
    secondary_offset_mm: float = 45.0
    units: str = "mm"
    precision_decimals: int = 0


@dataclass
class AnnotationRuleSet:
    """Configures Tekla-standard part marks, weld symbols, and erection markers."""
    show_assembly_title: bool = True
    show_main_part_mark: bool = True
    show_secondary_part_marks: bool = True
    main_mark_format: str = "m1 [{PROFILE}] {MATERIAL}"
    secondary_mark_format: str = "{MARK} [{NAME} {PROFILE}]"
    show_weld_callouts: bool = True
    weld_standard: str = "AWS_D1.1"  # AWS_D1.1 or ISO_2553
    weld_format: str = "a={SIZE}mm ({TYPE})"
    show_erection_compass: bool = True
    erection_mark_format: str = "<-- REF END / BOTTOM (ERECTION MARK: {ASSEMBLY_MARK})"
    zero_emoji_strictly_enforced: bool = True


@dataclass
class BOMRuleSet:
    """Configures Bill of Materials (BOM) parts list table on the sheet."""
    enabled: bool = True
    table_title: str = "BILL OF MATERIALS (BOM) / PARTS LIST"
    columns: List[str] = field(default_factory=lambda: [
        "POS", "MARK", "PROFILE", "LENGTH", "QTY", "MATERIAL", "WEIGHT"
    ])
    anchor_corner: str = "TOP_RIGHT"  # TOP_RIGHT, BOTTOM_RIGHT, TOP_LEFT
    include_total_weight: bool = True
    include_center_of_gravity: bool = True


@dataclass
class TitleBlockRuleSet:
    """Configures sheet title block metadata and styling."""
    preset: str = "Standard Structural"  # Standard Structural, Heavy Industrial, Fabricator
    project_name: str = "OpenBIM Structural Project"
    designer: str = "Lead Detailing Engineer"
    checker: str = "Quality Control"
    approver: str = "Chief Structural Engineer"
    revision: str = "0"
    show_scale_badge: bool = True
    show_date_badge: bool = True
    date_format: str = "%Y-%m-%d"


@dataclass
class DrawingTemplate:
    """
    Parametric Drawing Template (.tpl) definition.
    Governs layout, scale selection, view arrangement, dimensioning, and annotation.
    """
    template_id: str = "Assembly_Column"
    name: str = "Standard Column Assembly Template"
    description: str = "Fabrication shop drawing layout for structural steel column assemblies."
    drawing_type: str = TemplateType.ASSEMBLY.value
    target_category: str = "COLUMN"  # COLUMN, BEAM, BRACE, TRUSS, PLATE, ALL
    default_paper_size: str = "A2"
    allowed_paper_sizes: List[str] = field(default_factory=lambda: ["A3", "A2", "A1", "A0"])
    auto_paper_size: bool = True
    default_scale: str = "1:15"
    allowed_scales: List[str] = field(default_factory=lambda: [
        "1:10", "1:15", "1:20", "1:25", "1:30", "1:40", "1:50"
    ])
    views: Dict[str, ViewSlotRule] = field(default_factory=lambda: {
        "front": ViewSlotRule(enabled=True, view_type="FRONT", scale="1:15"),
        "top": ViewSlotRule(enabled=True, view_type="TOP", scale="1:15"),
        "end": ViewSlotRule(enabled=True, view_type="END", scale="1:15"),
        "isometric": ViewSlotRule(enabled=True, view_type="ISOMETRIC", scale="1:25"),
    })
    dimensions: DimensionRuleSet = field(default_factory=DimensionRuleSet)
    annotations: AnnotationRuleSet = field(default_factory=AnnotationRuleSet)
    bom: BOMRuleSet = field(default_factory=BOMRuleSet)
    title_block: TitleBlockRuleSet = field(default_factory=TitleBlockRuleSet)

    def to_dict(self) -> Dict[str, Any]:
        """Serializes template to JSON-compatible dictionary."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "DrawingTemplate":
        """Deserializes template from dictionary."""
        data_copy = dict(data)
        if "views" in data_copy and isinstance(data_copy["views"], dict):
            views_dict = {}
            for k, v in data_copy["views"].items():
                if isinstance(v, dict):
                    views_dict[k] = ViewSlotRule(**v)
                elif isinstance(v, ViewSlotRule):
                    views_dict[k] = v
            data_copy["views"] = views_dict

        if "dimensions" in data_copy and isinstance(data_copy["dimensions"], dict):
            data_copy["dimensions"] = DimensionRuleSet(**data_copy["dimensions"])
        if "annotations" in data_copy and isinstance(data_copy["annotations"], dict):
            data_copy["annotations"] = AnnotationRuleSet(**data_copy["annotations"])
        if "bom" in data_copy and isinstance(data_copy["bom"], dict):
            data_copy["bom"] = BOMRuleSet(**data_copy["bom"])
        if "title_block" in data_copy and isinstance(data_copy["title_block"], dict):
            data_copy["title_block"] = TitleBlockRuleSet(**data_copy["title_block"])

        return cls(**data_copy)

    def to_json(self, indent: int = 2) -> str:
        """Serializes template to pretty JSON string."""
        return json.dumps(self.to_dict(), indent=indent)

    @classmethod
    def from_json(cls, json_str: str) -> "DrawingTemplate":
        """Deserializes template from JSON string."""
        data = json.loads(json_str)
        return cls.from_dict(data)

    def save_to_file(self, file_path: str) -> str:
        """Saves template to disk (.tpl or .json file)."""
        p = Path(file_path)
        p.parent.mkdir(parents=True, exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            f.write(self.to_json())
        return str(p)

    @classmethod
    def load_from_file(cls, file_path: str) -> "DrawingTemplate":
        """Loads template from disk (.tpl or .json file)."""
        p = Path(file_path)
        if not p.is_file():
            raise FileNotFoundError(f"Drawing template file not found: {file_path}")
        with open(p, "r", encoding="utf-8") as f:
            content = f.read()
        return cls.from_json(content)


class DrawingTemplateManager:
    """
    Manages loading, caching, creation, and application of drawing templates.
    Maintains a catalog of default production presets and user-customized templates.
    """

    DEFAULT_TEMPLATES_DIR = Path("templates/drawings")

    def __init__(self, templates_dir: Optional[str] = None):
        self.templates_dir = Path(templates_dir) if templates_dir else self.DEFAULT_TEMPLATES_DIR
        self._cache: Dict[str, DrawingTemplate] = {}
        self._initialize_builtins()

    def _initialize_builtins(self) -> None:
        """Builds standard production templates for Tekla detailing parity."""
        # 1. Standard Column Assembly Template
        col_tpl = DrawingTemplate(
            template_id="Assembly_Column",
            name="Column Fabrication Assembly Template",
            description="Fabrication drawing for steel column shafts with baseplates, cap plates, and stiffeners.",
            drawing_type=TemplateType.ASSEMBLY.value,
            target_category="COLUMN",
            default_paper_size="A2",
            allowed_paper_sizes=["A3", "A2", "A1"],
            default_scale="1:15",
            views={
                "front": ViewSlotRule(enabled=True, view_type="FRONT", scale="1:15", title_format="FRONT ELEVATION — {SCALE}"),
                "top": ViewSlotRule(enabled=True, view_type="TOP", scale="1:15", title_format="TOP PLAN — {SCALE}"),
                "end": ViewSlotRule(enabled=True, view_type="END", scale="1:15", title_format="SECTION A-A (BASE) — {SCALE}"),
                "isometric": ViewSlotRule(enabled=True, view_type="ISOMETRIC", scale="1:25", title_format="3D ISOMETRIC VIEW"),
            },
            dimensions=DimensionRuleSet(
                enable_overall_dimensions=True,
                enable_running_chains=True,
                enable_section_dimensions=True,
                primary_offset_mm=25.0,
                secondary_offset_mm=45.0,
            ),
            annotations=AnnotationRuleSet(
                show_assembly_title=True,
                show_main_part_mark=True,
                show_secondary_part_marks=True,
                main_mark_format="m1 [{PROFILE}] {MATERIAL}",
                show_weld_callouts=True,
                show_erection_compass=True,
                erection_mark_format="<-- REF END / BOTTOM (ERECTION MARK: {ASSEMBLY_MARK})"
            ),
            bom=BOMRuleSet(enabled=True, anchor_corner="TOP_RIGHT")
        )
        self._cache[col_tpl.template_id] = col_tpl

        # 2. Standard Beam Assembly Template
        beam_tpl = DrawingTemplate(
            template_id="Assembly_Beam",
            name="Beam Fabrication Assembly Template",
            description="Fabrication drawing for steel beams with moment/shear endplates and stiffener tabs.",
            drawing_type=TemplateType.ASSEMBLY.value,
            target_category="BEAM",
            default_paper_size="A2",
            allowed_paper_sizes=["A3", "A2", "A1"],
            default_scale="1:15",
            views={
                "front": ViewSlotRule(enabled=True, view_type="FRONT", scale="1:15", title_format="FRONT ELEVATION — {SCALE}"),
                "top": ViewSlotRule(enabled=True, view_type="TOP", scale="1:15", title_format="TOP PLAN — {SCALE}"),
                "end": ViewSlotRule(enabled=True, view_type="END", scale="1:15", title_format="END ELEVATION / SECTION — {SCALE}"),
                "isometric": ViewSlotRule(enabled=True, view_type="ISOMETRIC", scale="1:25", title_format="3D ISOMETRIC VIEW"),
            },
            dimensions=DimensionRuleSet(
                enable_overall_dimensions=True,
                enable_running_chains=True,
                enable_section_dimensions=True,
                primary_offset_mm=25.0,
                secondary_offset_mm=45.0,
            ),
            annotations=AnnotationRuleSet(
                show_assembly_title=True,
                show_main_part_mark=True,
                show_secondary_part_marks=True,
                main_mark_format="m1 [{PROFILE}] {MATERIAL}",
                show_weld_callouts=True,
                show_erection_compass=True,
                erection_mark_format="<-- REF END / LEFT (ERECTION MARK: {ASSEMBLY_MARK})"
            ),
            bom=BOMRuleSet(enabled=True, anchor_corner="TOP_RIGHT")
        )
        self._cache[beam_tpl.template_id] = beam_tpl

        # 3. Single-Part Plate Detail Template
        plate_tpl = DrawingTemplate(
            template_id="Single_Part_Plate",
            name="Connection Plate Detail Template",
            description="Single-part fabrication workshop drawing for baseplates, gussets, and endplates.",
            drawing_type=TemplateType.SINGLE_PART.value,
            target_category="PLATE",
            default_paper_size="A4",
            allowed_paper_sizes=["A4", "A3"],
            default_scale="1:5",
            views={
                "front": ViewSlotRule(enabled=True, view_type="FRONT", scale="1:5", title_format="PLATE DETAIL FACE — {SCALE}"),
                "top": ViewSlotRule(enabled=False, view_type="TOP"),
                "end": ViewSlotRule(enabled=False, view_type="END"),
                "isometric": ViewSlotRule(enabled=False, view_type="ISOMETRIC"),
            },
            dimensions=DimensionRuleSet(
                enable_overall_dimensions=True,
                enable_running_chains=True,
                enable_hole_group_dimensions=True,
                enable_section_dimensions=False,
                primary_offset_mm=20.0,
                secondary_offset_mm=35.0,
            ),
            annotations=AnnotationRuleSet(
                show_assembly_title=False,
                show_main_part_mark=True,
                show_secondary_part_marks=False,
                main_mark_format="[{MARK}] {PROFILE} {MATERIAL}",
                show_weld_callouts=False,
                show_erection_compass=False,
            ),
            bom=BOMRuleSet(enabled=False)
        )
        self._cache[plate_tpl.template_id] = plate_tpl

        # 4. Single-Part Profile Member Template
        prof_tpl = DrawingTemplate(
            template_id="Single_Part_Profile",
            name="Single Part Profile Member Template",
            description="Single-part detail workshop drawing for individual rolled section shafts (W-Drawings).",
            drawing_type=TemplateType.SINGLE_PART.value,
            target_category="ALL",
            default_paper_size="A3",
            allowed_paper_sizes=["A4", "A3", "A2"],
            default_scale="1:10",
            views={
                "front": ViewSlotRule(enabled=True, view_type="FRONT", scale="1:10", title_format="FRONT ELEVATION — {SCALE}"),
                "top": ViewSlotRule(enabled=True, view_type="TOP", scale="1:10", title_format="TOP VIEW (PLAN) — {SCALE}"),
                "end": ViewSlotRule(enabled=True, view_type="END", scale="1:10", title_format="END VIEW (SECTION A-A) — {SCALE}"),
                "isometric": ViewSlotRule(enabled=False, view_type="ISOMETRIC"),
            },
            dimensions=DimensionRuleSet(
                enable_overall_dimensions=True,
                enable_running_chains=True,
                enable_hole_group_dimensions=True,
                enable_section_dimensions=True,
            ),
            annotations=AnnotationRuleSet(
                show_assembly_title=False,
                show_main_part_mark=True,
                main_mark_format="[{MARK}] {PROFILE} {MATERIAL} (L={LENGTH}mm)",
                show_weld_callouts=False,
                show_erection_compass=True,
                erection_mark_format="<-- REF END / TOP"
            ),
            bom=BOMRuleSet(enabled=False)
        )
        self._cache[prof_tpl.template_id] = prof_tpl

        # 5. General Arrangement (GA) Plan Template
        ga_tpl = DrawingTemplate(
            template_id="GA_Plan",
            name="General Arrangement Plan Template",
            description="Erection GA plan drawing for foundation and floor level framing coordination.",
            drawing_type=TemplateType.GA.value,
            target_category="ALL",
            default_paper_size="A1",
            allowed_paper_sizes=["A1", "A0"],
            default_scale="1:50",
            views={
                "plan": ViewSlotRule(enabled=True, view_type="FRONT", scale="1:50", title_format="PLAN ELEVATION +0.000 — {SCALE}"),
                "isometric": ViewSlotRule(enabled=True, view_type="ISOMETRIC", scale="1:100", title_format="3D OVERVIEW"),
            },
            dimensions=DimensionRuleSet(
                enable_overall_dimensions=True,
                enable_running_chains=True,
                enable_hole_group_dimensions=False,
                enable_section_dimensions=False,
                primary_offset_mm=30.0,
                secondary_offset_mm=60.0,
            ),
            annotations=AnnotationRuleSet(
                show_assembly_title=True,
                show_main_part_mark=True,
                show_secondary_part_marks=False,
                show_weld_callouts=False,
                show_erection_compass=True,
                erection_mark_format="NORTH ARROW [^ N]"
            ),
            bom=BOMRuleSet(enabled=True, anchor_corner="TOP_RIGHT")
        )
        self._cache[ga_tpl.template_id] = ga_tpl

    def list_templates(self) -> List[DrawingTemplate]:
        """Returns all registered drawing templates."""
        return list(self._cache.values())

    def get_template(self, template_id: str) -> Optional[DrawingTemplate]:
        """Retrieves a drawing template by ID or file name."""
        clean_id = template_id.replace(".tpl", "").replace(".json", "")
        if clean_id in self._cache:
            return self._cache[clean_id]

        # Try loading from disk
        if self.templates_dir.exists():
            for ext in (".tpl", ".json"):
                fpath = self.templates_dir / f"{clean_id}{ext}"
                if fpath.is_file():
                    tpl = DrawingTemplate.load_from_file(str(fpath))
                    self._cache[clean_id] = tpl
                    return tpl
        return None

    def register_template(self, template: DrawingTemplate, save_disk: bool = False) -> None:
        """Registers a new template in cache and optionally persists to disk."""
        self._cache[template.template_id] = template
        if save_disk:
            target_path = self.templates_dir / f"{template.template_id}.tpl"
            template.save_to_file(str(target_path))

    def save_all_defaults_to_disk(self) -> List[str]:
        """Saves all builtin templates as .tpl files into the templates directory."""
        saved_paths = []
        for tpl in self._cache.values():
            p = self.templates_dir / f"{tpl.template_id}.tpl"
            tpl.save_to_file(str(p))
            saved_paths.append(str(p))
        return saved_paths

    def get_template_for_element(self, element: Dict[str, Any], drawing_type: str = "Assembly") -> DrawingTemplate:
        """
        Intelligently resolves the optimal template based on structural element type and drawing class.
        """
        el_type = str(element.get("type", "BEAM")).upper()
        prof = str(element.get("profile", "")).upper()

        if drawing_type.startswith("Single") or drawing_type == "W":
            if el_type in ("PLATE", "BASEPLATE") or prof.startswith("PL"):
                return self._cache["Single_Part_Plate"]
            return self._cache["Single_Part_Profile"]

        if drawing_type.startswith("GA") or drawing_type == "G":
            return self._cache["GA_Plan"]

        # Assembly drawing
        if el_type in ("COLUMN", "POST"):
            return self._cache["Assembly_Column"]
        elif el_type in ("BEAM", "GIRDER", "RAFTER", "PURLIN"):
            return self._cache["Assembly_Beam"]
        elif el_type in ("PLATE", "BASEPLATE"):
            return self._cache["Single_Part_Plate"]

        return self._cache["Assembly_Beam"]

    def apply_template_to_drawing(
        self,
        drawing_dict: Dict[str, Any],
        template: DrawingTemplate
    ) -> Dict[str, Any]:
        """
        Applies a DrawingTemplate's rules (paper size, scale, view filters, dimensions, BOM)
        to a generated drawing dictionary.
        """
        applied = dict(drawing_dict)
        applied["template_applied"] = template.template_id
        applied["template_name"] = template.name

        # 1. Paper size rule
        if not template.auto_paper_size or drawing_dict.get("size") not in template.allowed_paper_sizes:
            applied["size"] = template.default_paper_size

        # 2. View filtration rules
        views = applied.get("views", {})
        filtered_views = {}
        for view_key, view_data in views.items():
            slot_rule = template.views.get(view_key)
            if slot_rule is not None and not slot_rule.enabled:
                continue  # Disabled by template
            filtered_views[view_key] = view_data
        applied["views"] = filtered_views

        # 3. Dimension filtration rules
        dims = applied.get("dimensions", [])
        filtered_dims = []
        for d in dims:
            text = str(d.get("text", ""))
            is_overall = "Total Length" in text or "(Overall)" in text
            is_running = not is_overall and ("(" not in text or "mm" in text or text.isdigit())
            is_section = "bf=" in text or "d=" in text or "Baseplate" in text

            if is_overall and not template.dimensions.enable_overall_dimensions:
                continue
            if is_running and not template.dimensions.enable_running_chains:
                continue
            if is_section and not template.dimensions.enable_section_dimensions:
                continue
            filtered_dims.append(d)
        applied["dimensions"] = filtered_dims

        # 4. BOM rules
        if not template.bom.enabled:
            applied["bom_table"] = []

        # 5. Annotation rules
        if not template.annotations.show_weld_callouts:
            applied["weld_callouts"] = []
        if not template.annotations.show_secondary_part_marks:
            marks = applied.get("part_marks", [])
            applied["part_marks"] = [m for m in marks if "m1" in str(m.get("text", ""))]
        if not template.annotations.show_erection_compass:
            texts = applied.get("extra_texts", [])
            applied["extra_texts"] = [t for t in texts if "<-- REF END" not in str(t.get("text", ""))]

        # 6. Title block preset metadata
        applied["designer"] = template.title_block.designer
        applied["project_name"] = template.title_block.project_name
        applied["revision"] = template.title_block.revision

        return applied


DrawingTemplateLibrary = DrawingTemplateManager
