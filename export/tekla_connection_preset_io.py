"""
tekla_connection_preset_io.py

Parses and writes native Tekla Structures connection attribute preset files
(*.j<component_number>, e.g., standard.j1004, building.j11, 356_15.j14, building.j40).

Enforces strict zero-emoji policy and priority-based discovery:
1. Model folder attributes: <model_dir>/attributes/*.j<num>
2. Model root folder: <model_dir>/*.j<num>
3. Tekla system environment: Environments/default/Steel/Detailing/ComponentSettings/*.j<num>
"""

from __future__ import annotations
from core.paths import ws_path
import os
import re
from typing import Dict, Any, List, Optional

TEKLA_DEFAULT_ENV_COMPONENTS = str(ws_path(r"2022.0/Environments/default/Steel/Detailing/ComponentSettings"))
TEKLA_COMMON_SYSTEM = str(ws_path(r"2022.0/Environments/common/system"))
TEKLA_BLANK_PROJECT = str(ws_path(r"2022.0/Environments/blank_project/system"))

UNSET_INT = -2147483648
UNSET_FLOAT = -2147483648.0


class TeklaConnectionPreset:
    """Represents a Tekla Structures connection preset (*.j<component_number>)."""

    def __init__(
        self,
        preset_name: str,
        component_number: int,
        file_path: Optional[str] = None,
        raw_attributes: Optional[Dict[str, Any]] = None
    ) -> None:
        self.preset_name = preset_name
        self.component_number = component_number
        self.file_path = file_path
        self.raw_attributes: Dict[str, Any] = raw_attributes or {}

    def get_attr(self, key: str, default: Any = None) -> Any:
        return self.raw_attributes.get(key, default)

    def set_attr(self, key: str, value: Any) -> None:
        self.raw_attributes[key] = value

    def to_connection_dict(self) -> Dict[str, Any]:
        """Translates raw Tekla joint attributes to application dictionary."""
        attrs = self.raw_attributes
        res: Dict[str, Any] = {
            "preset_name": self.preset_name,
            "component_number": self.component_number,
        }

        # Plate geometry
        for w_key in ("bpl5", "bpl1", "bpl", "plate_width"):
            val = attrs.get(w_key)
            if isinstance(val, (int, float)) and val > 0:
                res["plate_width"] = float(val)
                break

        for l_key in ("hpl5", "hpl1", "hpl", "plate_length"):
            val = attrs.get(l_key)
            if isinstance(val, (int, float)) and val > 0:
                res["plate_length"] = float(val)
                break

        for t_key in ("tpl5", "tpl1", "tpl", "tpl10", "plate_thickness"):
            val = attrs.get(t_key)
            if isinstance(val, (int, float)) and val > 0:
                res["plate_thickness"] = float(val)
                break

        # Material
        mat = attrs.get("mat") or attrs.get("mat1") or attrs.get("material")
        if mat and mat != "":
            res["material"] = str(mat)

        # Fasteners
        diam = attrs.get("diameter") or attrs.get("diameter1")
        if isinstance(diam, (int, float)) and diam > 0:
            res["anchor_rod_diameter"] = float(diam)
            res["bolt_diameter"] = float(diam)

        std = attrs.get("screwdin") or attrs.get("screwdin1")
        if std and std != "":
            res["bolt_standard"] = str(std)

        tol = attrs.get("tolerance")
        if isinstance(tol, (int, float)) and tol >= 0:
            res["hole_tolerance"] = float(tol)

        # Grout layer
        grout = attrs.get("grout") or attrs.get("grout_thick")
        if isinstance(grout, (int, float)) and grout >= 0:
            res["grout_thickness"] = float(grout)

        partname = attrs.get("partname")
        if partname and partname != "":
            res["part_name"] = str(partname)

        return res

    def from_connection_dict(self, data: Dict[str, Any]) -> None:
        """Populates joint attributes from application dictionary."""
        self.raw_attributes["saveas_file"] = self.preset_name
        self.raw_attributes["get_menu"] = "standard"

        if "plate_width" in data:
            self.raw_attributes["bpl5"] = float(data["plate_width"])
        if "plate_length" in data:
            self.raw_attributes["hpl5"] = float(data["plate_length"])
        if "plate_thickness" in data:
            self.raw_attributes["tpl5"] = float(data["plate_thickness"])
        if "material" in data:
            self.raw_attributes["mat"] = str(data["material"])
        if "anchor_rod_diameter" in data:
            self.raw_attributes["diameter"] = float(data["anchor_rod_diameter"])
        elif "bolt_diameter" in data:
            self.raw_attributes["diameter"] = float(data["bolt_diameter"])
        if "bolt_standard" in data:
            self.raw_attributes["screwdin"] = str(data["bolt_standard"])
        if "grout_thickness" in data:
            self.raw_attributes["grout"] = float(data["grout_thickness"])


class TeklaConnectionPresetIO:
    """Reads, writes, and discovers Tekla Structures connection presets (*.j<num>)."""

    @classmethod
    def read_preset(cls, file_path: str) -> TeklaConnectionPreset:
        """Parses a *.j<num> file into a TeklaConnectionPreset."""
        if not os.path.isfile(file_path):
            raise FileNotFoundError(f"Connection preset file not found: {file_path}")

        base_name = os.path.basename(file_path)
        name_part, ext = os.path.splitext(base_name)
        comp_num = 0
        if ext.startswith(".j") and ext[2:].isdigit():
            comp_num = int(ext[2:])

        raw_attrs: Dict[str, Any] = {}
        with open(file_path, "r", encoding="utf-8", errors="replace") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("//") or line.startswith("/*"):
                    continue

                if line.startswith("joint_attributes."):
                    line = line[len("joint_attributes."):]

                # Split on first space
                parts = line.split(None, 1)
                if len(parts) == 2:
                    k, v_str = parts[0], parts[1].strip()
                    # Quoted string
                    if v_str.startswith('"') and v_str.endswith('"'):
                        raw_attrs[k] = v_str[1:-1]
                    else:
                        # Number or boolean
                        try:
                            if "." in v_str:
                                raw_attrs[k] = float(v_str)
                            else:
                                raw_attrs[k] = int(v_str)
                        except ValueError:
                            raw_attrs[k] = v_str
                elif len(parts) == 1:
                    raw_attrs[parts[0]] = ""

        preset_name = raw_attrs.get("saveas_file", name_part)
        return TeklaConnectionPreset(
            preset_name=preset_name,
            component_number=comp_num,
            file_path=file_path,
            raw_attributes=raw_attrs
        )

    @classmethod
    def write_preset(cls, file_path: str, preset: TeklaConnectionPreset) -> None:
        """Writes a TeklaConnectionPreset out to a *.j<num> file."""
        os.makedirs(os.path.dirname(os.path.abspath(file_path)), exist_ok=True)
        lines: List[str] = [
            f'// Tekla Structures connection preset: {preset.preset_name}.j{preset.component_number}',
            f'joint_attributes.saveas_file "{preset.preset_name}"',
        ]

        for k, v in preset.raw_attributes.items():
            if k == "saveas_file":
                continue
            if isinstance(v, str):
                lines.append(f'joint_attributes.{k} "{v}"')
            elif isinstance(v, float):
                lines.append(f'joint_attributes.{k} {v:.6f}')
            elif isinstance(v, int):
                lines.append(f'joint_attributes.{k} {v}')
            else:
                lines.append(f'joint_attributes.{k} "{v}"')

        with open(file_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")

    @classmethod
    def discover_presets(
        cls,
        component_number: int,
        model_dir: Optional[str] = None,
        tekla_env_dir: Optional[str] = None
    ) -> List[TeklaConnectionPreset]:
        """
        Discovers all available presets for a given component number.
        Searches model directory first, followed by authentic Tekla environment directories.
        """
        discovered: Dict[str, TeklaConnectionPreset] = {}
        ext = f".j{component_number}"

        search_dirs: List[str] = []

        # 1. Model directories
        if model_dir and os.path.isdir(model_dir):
            search_dirs.append(os.path.join(model_dir, "attributes"))
            search_dirs.append(model_dir)

        # 2. Tekla environment directories
        if tekla_env_dir and os.path.isdir(tekla_env_dir):
            search_dirs.append(tekla_env_dir)
        else:
            if os.path.isdir(TEKLA_DEFAULT_ENV_COMPONENTS):
                search_dirs.append(TEKLA_DEFAULT_ENV_COMPONENTS)
            if os.path.isdir(TEKLA_COMMON_SYSTEM):
                search_dirs.append(TEKLA_COMMON_SYSTEM)
            if os.path.isdir(TEKLA_BLANK_PROJECT):
                search_dirs.append(TEKLA_BLANK_PROJECT)

        # Process directories (first seen in higher priority dir wins)
        for s_dir in search_dirs:
            if not os.path.isdir(s_dir):
                continue
            try:
                for entry in os.listdir(s_dir):
                    if entry.lower().endswith(ext.lower()):
                        p_name = entry[:-len(ext)]
                        if p_name.lower() not in discovered:
                            f_path = os.path.join(s_dir, entry)
                            try:
                                preset = cls.read_preset(f_path)
                                discovered[p_name.lower()] = preset
                            except Exception:
                                pass
            except Exception:
                pass

        return list(discovered.values())

    @classmethod
    def get_preset_names(
        cls,
        component_number: int,
        model_dir: Optional[str] = None
    ) -> List[str]:
        """Returns sorted list of available preset names for component number."""
        presets = cls.discover_presets(component_number, model_dir=model_dir)
        names = [p.preset_name for p in presets]
        return sorted(list(set(names)), key=lambda s: s.lower())
