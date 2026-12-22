"""
tekla_advanced_options.py

Tekla Structures Advanced Options Manager (XS_* Variables & env_global_default.ini).
Parses, stores, queries, modifies, and persists hundreds of XS_* configuration variables
spanning General, Modeling, Drawings, Dimensioning, Numbering, and Import/Export.

Enforces strict zero-emoji policy and full architectural fidelity.
"""

from __future__ import annotations
from core.paths import ws_path
import os
import re
from typing import Dict, Any, List, Optional, Tuple

ENV_GLOBAL_DEFAULT_PATH = str(ws_path(r"2022.0/Environments/common/env_global_default.ini"))

# Category classifications for XS_* variables
CATEGORY_MAPPINGS = [
    (r"^(XS_RUN_|XS_SUPPORT_|XS_USER_|XS_OBJECT_|XS_AUTO|XS_ATTRIBUTE_|XS_LOG|XS_STORE|XS_DIALOG|XS_ENABLE_POUR)", "System & General"),
    (r"^(XS_CLASH|XS_SPEED|XS_PICK|XS_SNAP|XS_ZOOM|XS_VIEW|XS_MODEL|XS_WORK_PLANE)", "Modeling & Views"),
    (r"^(XS_DRAWING|XS_SECTION|XS_DETAIL|XS_HIDDEN|XS_ANCHOR_BOLT|XS_ASSOCIATIVE|XS_HATCH|XS_SINGLE_PART)", "Drawing Views"),
    (r"^(XS_DIMENSION|XS_PART_DIMENSION|XS_BOLT_DIMENSION|XS_REBAR_DIMENSION|XS_UNFOLDING)", "Dimensioning"),
    (r"^(XS_MARK|XS_BOLT_MARK|XS_PART_MARK|XS_GA_BOLT_MARK|XS_MERGED)", "Marking"),
    (r"^(XS_NUMBERING|XS_PART_NUMBERING|XS_REBAR_NUMBERING|XS_MULTI_NUMBERING)", "Numbering"),
    (r"^(XS_CONNECTION|XS_AUTOCONNECTION|XS_JOINT)", "Connections"),
    (r"^(XS_IFC|XS_DWG|XS_DXF|XS_DGN|XS_CIS|XS_SDNF|XS_PML|XS_STEEL2000)", "Import & Export"),
]


class AdvancedOption:
    """Represents a single Tekla Structures XS_* advanced configuration variable."""

    def __init__(
        self,
        name: str,
        value: Any,
        default_value: Any,
        category: str = "System & General",
        val_type: str = "STRING",
        description: str = "",
        is_active: bool = True
    ) -> None:
        self.name = name
        self.value = value
        self.default_value = default_value
        self.category = category
        self.val_type = val_type
        self.description = description
        self.is_active = is_active
        self.is_modified = False

    def set_value(self, new_val: Any) -> None:
        typed_val = self._cast_value(new_val)
        if typed_val != self.value:
            self.value = typed_val
            self.is_modified = True

    def reset_to_default(self) -> None:
        self.value = self.default_value
        self.is_modified = False

    def _cast_value(self, val: Any) -> Any:
        if self.val_type == "BOOLEAN":
            if isinstance(val, bool):
                return val
            return str(val).strip().upper() in ("TRUE", "1", "YES")
        elif self.val_type == "INTEGER":
            try:
                return int(val)
            except (ValueError, TypeError):
                return 0
        elif self.val_type == "FLOAT":
            try:
                return float(val)
            except (ValueError, TypeError):
                return 0.0
        return str(val).strip()


class AdvancedOptionsManager:
    """Singleton manager for all Tekla Structures XS_* variables."""

    _instance: Optional[AdvancedOptionsManager] = None

    def __init__(self, ini_path: Optional[str] = None) -> None:
        self.options: Dict[str, AdvancedOption] = {}
        self.ini_path = ini_path or ENV_GLOBAL_DEFAULT_PATH
        self._load_defaults()

    @classmethod
    def instance(cls, ini_path: Optional[str] = None) -> AdvancedOptionsManager:
        if cls._instance is None:
            cls._instance = cls(ini_path)
        return cls._instance

    @classmethod
    def reset_instance(cls) -> None:
        cls._instance = None

    def _determine_category(self, name: str) -> str:
        for pattern, cat in CATEGORY_MAPPINGS:
            if re.search(pattern, name, re.IGNORECASE):
                return cat
        return "System & General"

    def _determine_type(self, val_str: str) -> Tuple[str, Any]:
        val_upper = val_str.upper()
        if val_upper in ("TRUE", "FALSE"):
            return "BOOLEAN", (val_upper == "TRUE")
        if re.match(r"^-?\d+$", val_str):
            return "INTEGER", int(val_str)
        if re.match(r"^-?\d+\.\d+$", val_str):
            return "FLOAT", float(val_str)
        return "STRING", val_str

    def _load_defaults(self) -> None:
        """Parses env_global_default.ini or loads core fallback defaults."""
        if os.path.isfile(self.ini_path):
            current_category = "System & General"
            with open(self.ini_path, "r", encoding="utf-8", errors="replace") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue

                    # Section detection
                    if line.startswith("/* ---"):
                        sec_name = line.strip("/* -")
                        if "General System" in sec_name or "Saving" in sec_name:
                            current_category = "System & General"
                        elif "Modeling" in sec_name or "View" in sec_name or "Speed" in sec_name:
                            current_category = "Modeling & Views"
                        elif "Drawing" in sec_name:
                            current_category = "Drawing Views"
                        elif "Dimensioning" in sec_name:
                            current_category = "Dimensioning"
                        elif "Marking" in sec_name:
                            current_category = "Marking"
                        elif "Numbering" in sec_name:
                            current_category = "Numbering"
                        elif "Connection" in sec_name:
                            current_category = "Connections"
                        elif "Export" in sec_name or "Import" in sec_name or "IFC" in sec_name or "DWG" in sec_name:
                            current_category = "Import & Export"
                        continue

                    is_active = True
                    target_line = line
                    if target_line.lower().startswith("rem "):
                        target_line = target_line[4:].strip()
                        is_active = False

                    if target_line.lower().startswith("set "):
                        target_line = target_line[4:].strip()

                        if "=" in target_line:
                            var_name, var_val = target_line.split("=", 1)
                            var_name = var_name.strip()
                            var_val = var_val.strip()

                            if var_name.startswith("XS_") or var_name.startswith("XSR_"):
                                vtype, parsed_val = self._determine_type(var_val)
                                cat = self._determine_category(var_name) or current_category
                                self.options[var_name] = AdvancedOption(
                                    name=var_name,
                                    value=parsed_val,
                                    default_value=parsed_val,
                                    category=cat,
                                    val_type=vtype,
                                    is_active=is_active
                                )

        # Ensure essential core variables exist
        core_essentials = [
            ("XS_BOLT_MARK_IS_SHOWN_IN_FINE", "TRUE", "BOOLEAN", "Marking"),
            ("XS_AUTOMATIC_NEW_MODEL_NAME", "TRUE", "BOOLEAN", "System & General"),
            ("XS_COLLECT_MODEL_HISTORY", "TRUE", "BOOLEAN", "System & General"),
            ("XS_ENABLE_POUR_MANAGEMENT", "TRUE", "BOOLEAN", "System & General"),
            ("XS_IMPERIAL", "FALSE", "BOOLEAN", "System & General"),
            ("XS_DRAWING_PLOT_FILE_DIRECTORY", ".\\PlotFiles", "STRING", "Drawing Views"),
            ("XS_PART_POSITION_TO_LEADING_SECTION", "TRUE", "BOOLEAN", "Numbering"),
            ("XS_AUTOCONNECTION_USE_APPLY", "TRUE", "BOOLEAN", "Connections"),
            ("XS_CLASH_CHECK_INSIDE_REFERENCE_MODELS", "FALSE", "BOOLEAN", "Modeling & Views"),
            ("XS_IFC_EXPORT_USE_MODIFIED_PROFILES", "TRUE", "BOOLEAN", "Import & Export"),
        ]

        for name, def_str, vtype, cat in core_essentials:
            if name not in self.options:
                _, pval = self._determine_type(def_str)
                self.options[name] = AdvancedOption(
                    name=name,
                    value=pval,
                    default_value=pval,
                    category=cat,
                    val_type=vtype,
                    is_active=True
                )

    def get_option(self, name: str, default: Any = None) -> Any:
        opt = self.options.get(name)
        if opt:
            return opt.value
        return default

    def set_option(self, name: str, value: Any) -> None:
        if name in self.options:
            self.options[name].set_value(value)
        else:
            vtype, _ = self._determine_type(str(value))
            cat = self._determine_category(name)
            opt = AdvancedOption(
                name=name,
                value=value,
                default_value=value,
                category=cat,
                val_type=vtype,
                is_active=True
            )
            opt.is_modified = True
            self.options[name] = opt

    def get_boolean(self, name: str, default: bool = False) -> bool:
        val = self.get_option(name, default)
        if isinstance(val, bool):
            return val
        return str(val).strip().upper() in ("TRUE", "1", "YES")

    def get_string(self, name: str, default: str = "") -> str:
        val = self.get_option(name, default)
        return str(val) if val is not None else default

    def get_int(self, name: str, default: int = 0) -> int:
        val = self.get_option(name, default)
        try:
            return int(val)
        except (ValueError, TypeError):
            return default

    def get_float(self, name: str, default: float = 0.0) -> float:
        val = self.get_option(name, default)
        try:
            return float(val)
        except (ValueError, TypeError):
            return default

    def search(self, query: str = "", category: Optional[str] = None) -> List[AdvancedOption]:
        """Filters options by query substring and category."""
        q = query.strip().lower()
        res = []
        for opt in self.options.values():
            if category and category != "All" and opt.category != category:
                continue
            if not q or q in opt.name.lower() or q in str(opt.value).lower():
                res.append(opt)
        return sorted(res, key=lambda o: o.name)

    def save_options_ini(self, file_path: str, only_modified: bool = True) -> None:
        """Writes current options to options.ini or user.ini."""
        os.makedirs(os.path.dirname(os.path.abspath(file_path)), exist_ok=True)
        lines: List[str] = [
            "// Tekla Structures Configuration: options.ini",
            "// Generated by NexTructures Advanced Options System",
        ]

        items = self.options.values()
        if only_modified:
            items = [o for o in items if o.is_modified]

        for opt in sorted(items, key=lambda o: o.name):
            val_str = str(opt.value).upper() if opt.val_type == "BOOLEAN" else str(opt.value)
            prefix = "set " if opt.is_active else "rem set "
            lines.append(f"{prefix}{opt.name}={val_str}")

        with open(file_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")

    def load_options_ini(self, file_path: str) -> None:
        """Loads variable overrides from options.ini."""
        if not os.path.isfile(file_path):
            return
        with open(file_path, "r", encoding="utf-8", errors="replace") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("//"):
                    continue
                if line.lower().startswith("rem "):
                    line = line[4:].strip()
                if line.lower().startswith("set "):
                    line = line[4:].strip()
                if "=" in line:
                    k, v = line.split("=", 1)
                    k = k.strip()
                    v = v.strip()
                    self.set_option(k, v)
