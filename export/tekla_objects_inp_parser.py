"""
tekla_objects_inp_parser.py

Tekla Structures User-Defined Attributes (objects.inp) Parser.
Parses native Tekla objects.inp definitions into structured tab pages, attributes,
and typed input specifications for dynamic UDA generation.
Supports:
- Section declarations: part, bolt, welding, drawing, project
- Tab page blocks: tab_page("Name")
- Attribute definitions: attribute(...) and unique_attribute(...)
- Typed values: string, integer, float, distance, option, date, angle, area, weight
- Option enumerations with default flags
- Native Tekla search path discovery (Model, Project, Firm, Environments)
"""

from __future__ import annotations
from core.paths import ws_path
import os
import re
from pathlib import Path
from dataclasses import dataclass, field
from typing import Dict, Any, List, Optional, Tuple


def format_uda_label(raw_label: str) -> str:
    """
    Converts Tekla internal label identifiers (e.g. 'j_comment', 'j_fabricator_name')
    into clean, user-facing label text.
    """
    if not raw_label:
        return ""
    lbl = raw_label
    if lbl.startswith("j_d_j_"):
        lbl = lbl[6:]
    elif lbl.startswith("j_d_"):
        lbl = lbl[4:]
    elif lbl.startswith("j_"):
        lbl = lbl[2:]

    words = lbl.replace("_", " ").split()
    formatted_words = []
    for w in words:
        if w.isupper():
            formatted_words.append(w)
        elif any(c.isupper() for c in w) and any(c.islower() for c in w):
            formatted_words.append(w[0].upper() + w[1:])
        else:
            formatted_words.append(w.capitalize())
    return " ".join(formatted_words)


@dataclass
class UdaOption:
    """Represents a selectable option value for an option attribute."""
    value: str
    label: str
    is_default: bool = False


@dataclass
class UdaAttribute:
    """Represents a single User-Defined Attribute definition."""
    name: str
    raw_label: str
    label: str
    value_type: str
    format_string: str = "%s"
    special_flag: str = "no"
    is_unique: bool = False
    options: List[UdaOption] = field(default_factory=list)
    default_value: Any = ""
    min_value: Optional[float] = None
    max_value: Optional[float] = None


@dataclass
class UdaTabPage:
    """Represents a tab page containing a collection of UDA attributes."""
    name: str
    title: str
    attributes: List[UdaAttribute] = field(default_factory=list)

    def get_attribute(self, attr_name: str) -> Optional[UdaAttribute]:
        for attr in self.attributes:
            if attr.name == attr_name:
                return attr
        return None


@dataclass
class UdaObjectSection:
    """Represents a collection of tab pages for an object type (e.g. part, bolt)."""
    object_type: str
    title: str
    tab_pages: List[UdaTabPage] = field(default_factory=list)

    def get_tab_page(self, page_name: str) -> Optional[UdaTabPage]:
        for page in self.tab_pages:
            if page.name == page_name:
                return page
        return None


class TeklaObjectsInpParser:
    """
    Parses authentic Tekla Structures objects.inp files and extracts dynamic UDA structures.
    """

    STANDARD_INP_PATHS = [
        str(ws_path(r"2022.0/Environments/common/inp/objects.inp")),
        r"C:\TeklaStructures\2022.0\Environments\common\inp\objects.inp",
    ]

    def __init__(self) -> None:
        self.cached_sections: Dict[str, UdaObjectSection] = {}

    @staticmethod
    def _strip_comments(content: str) -> str:
        """
        Removes C-style block comments (/* ... */) and line comments (// ...).
        """
        no_blocks = re.sub(r'/\*.*?\*/', '', content, flags=re.DOTALL)
        no_lines = re.sub(r'//.*', '', no_blocks)
        return no_lines

    @classmethod
    def parse_file(cls, file_path: str) -> Dict[str, UdaObjectSection]:
        """
        Parses a single objects.inp file and returns a dictionary of object sections.
        """
        p = Path(file_path)
        if not p.exists() or not p.is_file():
            return {}

        try:
            raw_content = p.read_text(encoding="latin-1", errors="ignore")
        except Exception:
            return {}

        content = cls._strip_comments(raw_content)
        sections: Dict[str, UdaObjectSection] = {}

        # Match top-level object declarations: e.g. part(0, "Part") { ... }
        # or bolt(0, "Bolt") { ... }
        obj_matches = re.finditer(
            r'([a-zA-Z0-9_]+)\s*\(\s*(-?\d+)\s*,\s*"([^"]+)"\s*\)\s*\{',
            content
        )

        obj_spans = []
        for m in obj_matches:
            obj_spans.append((m.group(1), m.group(3), m.end()))

        for i, (obj_type, obj_title, body_start) in enumerate(obj_spans):
            body_end = obj_spans[i + 1][2] if (i + 1) < len(obj_spans) else len(content)
            body_text = content[body_start:body_end]

            section = UdaObjectSection(object_type=obj_type, title=obj_title)

            # Match tab_page blocks: tab_page("Name") or tab_page("Name", "Title")
            tab_matches = list(re.finditer(
                r'tab_page\s*\(\s*"([^"]+)"(?:\s*,\s*"([^"]*)")?\s*\)\s*\{',
                body_text
            ))

            for t_idx, t_match in enumerate(tab_matches):
                tab_name = t_match.group(1)
                tab_title = t_match.group(2) if t_match.group(2) else format_uda_label(tab_name)
                t_start = t_match.end()
                t_end = tab_matches[t_idx + 1].start() if (t_idx + 1) < len(tab_matches) else len(body_text)
                tab_body = body_text[t_start:t_end]

                tab_page = UdaTabPage(name=tab_name, title=tab_title)

                # Match attribute and unique_attribute declarations
                attr_pattern = re.compile(
                    r'(attribute|unique_attribute)\s*\(\s*"([^"]+)"\s*,\s*"([^"]+)"\s*,\s*([a-zA-Z0-9_]+)\s*,\s*"([^"]*)"\s*,\s*([a-zA-Z0-9_]+)\s*,\s*([a-zA-Z0-9_]+)(?:\s*,\s*"([^"]*)"\s*,\s*"([^"]*)")?[^\)]*\)(?:\s*\{([^}]*)\})?',
                    re.DOTALL
                )

                for attr_match in attr_pattern.finditer(tab_body):
                    is_unique = (attr_match.group(1) == "unique_attribute")
                    attr_name = attr_match.group(2)
                    raw_label = attr_match.group(3)
                    val_type = attr_match.group(4).lower()
                    fmt = attr_match.group(5)
                    special = attr_match.group(6)
                    val_max_str = attr_match.group(8)
                    val_min_str = attr_match.group(9)
                    values_block = attr_match.group(10) or ""

                    max_val: Optional[float] = None
                    min_val: Optional[float] = None
                    if val_max_str:
                        try:
                            max_val = float(val_max_str)
                        except ValueError:
                            pass
                    if val_min_str:
                        try:
                            min_val = float(val_min_str)
                        except ValueError:
                            pass

                    # Parse values/options
                    options: List[UdaOption] = []
                    default_val: Any = ""
                    val_matches = re.findall(r'value\s*\(\s*"([^"]*)"\s*,\s*(\d+)\s*\)', values_block)

                    for v_text, v_def in val_matches:
                        is_def = (int(v_def) in (1, 2))
                        opt_label = format_uda_label(v_text) if v_text.startswith("j_") else (v_text or "-")
                        options.append(UdaOption(value=v_text, label=opt_label, is_default=is_def))
                        if is_def and not default_val:
                            default_val = v_text

                    if not default_val and options:
                        default_val = options[0].value

                    attr = UdaAttribute(
                        name=attr_name,
                        raw_label=raw_label,
                        label=format_uda_label(raw_label),
                        value_type=val_type,
                        format_string=fmt,
                        special_flag=special,
                        is_unique=is_unique,
                        options=options,
                        default_value=default_val,
                        min_value=min_val,
                        max_value=max_val,
                    )
                    tab_page.attributes.append(attr)

                if tab_page.attributes:
                    section.tab_pages.append(tab_page)

            if section.tab_pages:
                sections[obj_type.lower()] = section

        return sections

    @classmethod
    def find_and_load_environment_objects_inp(
        cls,
        model_dir: Optional[str] = None,
        extra_paths: Optional[List[str]] = None
    ) -> Dict[str, UdaObjectSection]:
        """
        Searches model directory and authentic Tekla environments for objects.inp files.
        Merges results following standard Tekla priority:
        1. Model directory
        2. Extra directories
        3. Authentic Tekla 2022 common environment
        """
        search_files: List[Path] = []
        if model_dir:
            search_files.append(Path(model_dir) / "objects.inp")

        if extra_paths:
            for ep in extra_paths:
                if ep:
                    search_files.append(Path(ep) / "objects.inp" if Path(ep).is_dir() else Path(ep))

        for sp in cls.STANDARD_INP_PATHS:
            search_files.append(Path(sp))

        merged_sections: Dict[str, UdaObjectSection] = {}

        for sf in reversed(search_files):
            if sf.exists() and sf.is_file():
                parsed = cls.parse_file(str(sf))
                for sec_key, sec in parsed.items():
                    if sec_key not in merged_sections:
                        merged_sections[sec_key] = sec
                    else:
                        # Merge tab pages
                        existing_sec = merged_sections[sec_key]
                        for tp in sec.tab_pages:
                            existing_tp = existing_sec.get_tab_page(tp.name)
                            if not existing_tp:
                                existing_sec.tab_pages.append(tp)
                            else:
                                # Merge attributes
                                for attr in tp.attributes:
                                    if not existing_tp.get_attribute(attr.name):
                                        existing_tp.attributes.append(attr)

        return merged_sections
