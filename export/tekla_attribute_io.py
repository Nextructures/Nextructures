"""
tekla_attribute_io.py

Tekla Structures Native Attribute File (standard.*) Reader, Writer, and Preset Manager.
Provides exact parity with authentic Tekla Structures 2022 attribute files:
- standard.clm (Column attributes)
- standard.prt (Beam attributes)
- standard.cpl (Contour plate attributes)
- standard.scr (Bolt/screw attributes)
- standard.wld (Weld attributes)
- standard.ccl / standard.cbm / standard.csl (Concrete elements)
- *.j<number> (Component/connection presets)

Enables saving, loading, and discovering property presets across model attributes directories,
firm/project directories, and Tekla installation environments.
"""

from __future__ import annotations
from core.paths import ws_path
import os
import re
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple


class TeklaAttributeIO:
    """
    Reader and writer for native Tekla Structures attribute files (*.clm, *.prt, *.cpl, *.scr, *.wld).
    """

    # Mapping from internal object type to standard Tekla attribute file extension
    TYPE_EXTENSIONS = {
        "COLUMN": "clm",
        "BEAM": "prt",
        "PLATE": "cpl",
        "CONTOUR_PLATE": "cpl",
        "BOLT": "scr",
        "BOLT_GROUP": "scr",
        "WELD": "wld",
        "CONCRETE_COLUMN": "ccl",
        "CONCRETE_BEAM": "cbm",
        "SLAB": "csl",
        "CONCRETE_SLAB": "csl",
        "PANEL": "cpn",
    }

    # Mapping from extension to default prefix in Tekla attribute files
    EXTENSION_PREFIXES = {
        "clm": "dia_part_attr",
        "prt": "dia_part_attr",
        "cpl": "dia_part_attr",
        "ccl": "dia_part_attr",
        "cbm": "dia_part_attr",
        "csl": "dia_part_attr",
        "cpn": "dia_part_attr",
        "scr": "dia_screw_attr",
        "wld": "dia_weld_attr",
    }

    # Standard field mapping between Tekla dia_part_attr and application keys
    PART_KEY_MAPPING = {
        "name": "name",
        "profile": "profile",
        "material": "material",
        "finish": "finish",
        "part_group": "class_color",
        "part_number_prefix": "part_prefix",
        "assembly_number_prefix": "assembly_prefix",
        "part_number_start_no": "part_start_number",
        "assembly_number_start_no": "assembly_start_number",
        "position_plane": "position_plane",
        "value_position_plane": "offset_plane",
        "rotation": "rotation",
        "value_rotation": "rotation_angle",
        "position_depth": "position_depth",
        "value_position_depth": "offset_depth",
        "dx1": "dx1",
        "dy1": "dy1",
        "dz1": "dz1",
        "dx2": "dx2",
        "dy2": "dy2",
        "dz2": "dz2",
        "beam_curve": "beam_curve",
        "radius": "radius",
        "no_of_segments": "no_of_segments",
        "WarpingAngle1": "warping_angle_1",
        "WarpingAngle2": "warping_angle_2",
        "Shortening": "shortening",
        "Cambering": "cambering",
        "AssemblyType": "assembly_type",
    }

    # Standard field mapping between Tekla dia_screw_attr and application keys
    SCREW_KEY_MAPPING = {
        "sp_size": "bolt_size",
        "sp_standard": "bolt_standard",
        "sp_tolerance": "tolerance",
        "sp_distx": "distx",
        "sp_disty": "disty",
        "sp_group": "bolt_class",
        "sp_longholex": "slotted_x",
        "sp_longholey": "slotted_y",
        "LongHoleDirection": "slotted_dir",
        "LongHoleType": "slotted_type",
        "sp_perflen": "cut_length",
        "sp_extralen": "extra_length",
        "sp_rastertype": "shape",
        "sp_assemblytype": "site_or_workshop",
        "sp_pos_plane": "position_plane",
        "sp_rotation": "rotation",
        "sp_pos_depth": "position_depth",
    }

    # Standard field mapping between Tekla dia_weld_attr and application keys
    WELD_KEY_MAPPING = {
        "size_above": "size_above",
        "size_below": "size_below",
        "type_above": "type_above",
        "type_below": "type_below",
        "contour_above": "contour_above",
        "contour_below": "contour_below",
        "finish_above": "finish_above",
        "finish_below": "finish_below",
        "length_above": "length_above",
        "length_below": "length_below",
        "pitch_above": "pitch_above",
        "pitch_below": "pitch_below",
        "angle_above": "angle_above",
        "angle_below": "angle_below",
        "root_face_above": "root_face_above",
        "root_face_below": "root_face_below",
        "root_opening_above": "root_opening_above",
        "root_opening_below": "root_opening_below",
        "effective_throat_above": "effective_throat_above",
        "effective_throat_below": "effective_throat_below",
        "workshop_weld": "workshop_weld",
        "around_weld": "around_weld",
    }

    # Standard search directories for Tekla 2022 environments
    STANDARD_SEARCH_DIRS = [
        str(ws_path(r"2022.0/Environments/blank_project/system")),
        str(ws_path(r"2022.0/Environments/common/system")),
        str(ws_path(r"2022.0/Environments/default/system")),
        r"C:\TeklaStructures\2022.0\Environments\blank_project\system",
        r"C:\TeklaStructures\2022.0\Environments\common\system",
        r"C:\TeklaStructures\2022.0\Environments\default\system",
    ]

    @classmethod
    def get_extension_for_type(cls, object_type: str) -> str:
        """
        Returns the appropriate Tekla attribute file extension for the given object type.
        """
        norm_type = object_type.strip().upper()
        return cls.TYPE_EXTENSIONS.get(norm_type, "prt")

    @classmethod
    def get_prefix_for_extension(cls, extension: str) -> str:
        """
        Returns the standard prefix for a given file extension.
        """
        norm_ext = extension.lower().lstrip(".")
        return cls.EXTENSION_PREFIXES.get(norm_ext, "dia_part_attr")

    @classmethod
    def parse_attribute_file(cls, file_path: str) -> Dict[str, Any]:
        """
        Parses a native Tekla attribute file (*.clm, *.prt, *.scr, *.cpl, *.wld).
        Returns a dictionary containing standardized keys and a 'raw_attributes' sub-dictionary.
        """
        p = Path(file_path)
        if not p.exists() or not p.is_file():
            return {}

        try:
            content = p.read_text(encoding="latin-1", errors="ignore")
        except Exception:
            return {}

        ext = p.suffix.lower().lstrip(".")
        raw_attributes: Dict[str, Any] = {}
        parsed_fields: Dict[str, Any] = {}

        for line in content.splitlines():
            line = line.strip()
            if not line or line.startswith("#") or line.startswith("//"):
                continue

            # Line format: prefix.key value
            # Note: value may be empty (e.g. prefix.key )
            match = re.match(r"^([a-zA-Z0-9_]+)\.([a-zA-Z0-9_]+)(?:\s+(.*))?$", line)
            if not match:
                continue

            prefix = match.group(1)
            key = match.group(2)
            raw_val = match.group(3)

            # Determine typed value
            val: Any = ""
            if raw_val is not None:
                raw_val = raw_val.strip()
                if raw_val.startswith('"') and raw_val.endswith('"'):
                    val = raw_val[1:-1]
                elif re.match(r"^-?\d+$", raw_val):
                    val = int(raw_val)
                elif re.match(r"^-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?$", raw_val):
                    val = float(raw_val)
                else:
                    val = raw_val

            raw_attributes[f"{prefix}.{key}"] = val
            parsed_fields[key] = val

        # Map to standardized property dictionary
        result: Dict[str, Any] = {
            "preset_name": p.stem,
            "file_path": str(p),
            "extension": ext,
            "raw_attributes": raw_attributes,
        }

        if ext in ("clm", "prt", "cpl", "ccl", "cbm", "csl", "cpn"):
            for tekla_key, app_key in cls.PART_KEY_MAPPING.items():
                if tekla_key in parsed_fields:
                    result[app_key] = parsed_fields[tekla_key]
        elif ext == "scr":
            for tekla_key, app_key in cls.SCREW_KEY_MAPPING.items():
                if tekla_key in parsed_fields:
                    result[app_key] = parsed_fields[tekla_key]
        elif ext == "wld":
            for tekla_key, app_key in cls.WELD_KEY_MAPPING.items():
                if tekla_key in parsed_fields:
                    result[app_key] = parsed_fields[tekla_key]
        else:
            result.update(parsed_fields)

        return result

    @classmethod
    def write_attribute_file(
        cls,
        file_path: str,
        attributes: Dict[str, Any],
        object_type: str = "BEAM",
        preset_name: Optional[str] = None
    ) -> str:
        """
        Writes attributes to a native Tekla Structures attribute file.
        Returns the absolute file path written.
        """
        p = Path(file_path)
        ext = p.suffix.lower().lstrip(".")
        if not ext:
            ext = cls.get_extension_for_type(object_type)
            p = p.with_suffix(f".{ext}")

        p.parent.mkdir(parents=True, exist_ok=True)
        prefix = cls.get_prefix_for_extension(ext)
        name = preset_name or p.stem

        lines: List[str] = []

        if ext in ("clm", "prt", "cpl", "ccl", "cbm", "csl", "cpn"):
            # Construct standard part attribute entries
            part_prefix = str(attributes.get("part_prefix", attributes.get("part_number_prefix", "")))
            assembly_prefix = str(attributes.get("assembly_prefix", attributes.get("assembly_number_prefix", "B" if ext != "clm" else "C")))
            part_start_no = attributes.get("part_start_number", attributes.get("part_number_start_no", 1))
            assembly_start_no = attributes.get("assembly_start_number", attributes.get("assembly_number_start_no", 1))
            obj_name = str(attributes.get("name", "COLUMN" if ext == "clm" else ("PLATE" if ext == "cpl" else "BEAM")))
            profile = str(attributes.get("profile", "WI300-15-20*300"))
            material = str(attributes.get("material", "Steel_Undefined"))
            finish = str(attributes.get("finish", ""))
            part_group = str(attributes.get("class_color", attributes.get("part_group", "7" if ext == "clm" else "3")))

            lines.append(f'{prefix}.part_number_prefix "{part_prefix}"')
            lines.append(f'{prefix}.assembly_number_prefix "{assembly_prefix}"')
            lines.append(f'{prefix}.part_number_start_no {part_start_no if part_start_no is not None else ""}')
            lines.append(f'{prefix}.assembly_number_start_no {assembly_start_no if assembly_start_no is not None else 1}')
            lines.append(f'{prefix}.name "{obj_name}"')
            lines.append(f'{prefix}.profile "{profile}"')
            lines.append(f'{prefix}.material "{material}"')
            lines.append(f'{prefix}.finish "{finish}"')
            lines.append(f'{prefix}.part_group "{part_group}"')
            lines.append(f'{prefix}.dx1 {float(attributes.get("dx1", 0.0)):.6f}')
            lines.append(f'{prefix}.dy1 {float(attributes.get("dy1", 0.0)):.6f}')
            lines.append(f'{prefix}.dz1 {float(attributes.get("dz1", 0.0)):.6f}')
            lines.append(f'{prefix}.dx2 {float(attributes.get("dx2", 0.0)):.6f}')
            lines.append(f'{prefix}.dy2 {float(attributes.get("dy2", 0.0)):.6f}')
            lines.append(f'{prefix}.dz2 {float(attributes.get("dz2", 0.0)):.6f}')
            lines.append(f'{prefix}.position_plane {int(attributes.get("position_plane", 0))}')
            lines.append(f'{prefix}.value_position_plane {float(attributes.get("offset_plane", attributes.get("value_position_plane", 0.0))):.6f}')
            lines.append(f'{prefix}.rotation {int(attributes.get("rotation", 0))}')
            lines.append(f'{prefix}.value_rotation {float(attributes.get("rotation_angle", attributes.get("value_rotation", 0.0))):.6f}')
            lines.append(f'{prefix}.position_depth {int(attributes.get("position_depth", 0))}')
            lines.append(f'{prefix}.value_position_depth {float(attributes.get("offset_depth", attributes.get("value_position_depth", 0.0))):.6f}')
            lines.append(f'{prefix}.beam_curve {int(attributes.get("beam_curve", 0))}')
            lines.append(f'{prefix}.radius {float(attributes.get("radius", 0.0)):.6f}')
            lines.append(f'{prefix}.no_of_segments {int(attributes.get("no_of_segments", 1))}')
            lines.append(f'{prefix}.WarpingAngle1 {float(attributes.get("warping_angle_1", 0.0)):.6f}')
            lines.append(f'{prefix}.WarpingAngle2 {float(attributes.get("warping_angle_2", 0.0)):.6f}')
            lines.append(f'{prefix}.Shortening {float(attributes.get("shortening", 0.0)):.6f}')
            lines.append(f'{prefix}.Cambering {float(attributes.get("cambering", 0.0)):.6f}')
            lines.append(f'{prefix}.aInFile "{name}"')
            lines.append(f'{prefix}.aOutFile "{name}"')
            lines.append(f'{prefix}.AssemblyType {int(attributes.get("assembly_type", 0))}')

        elif ext == "scr":
            # Construct standard bolt/screw attribute entries
            bolt_size = str(attributes.get("bolt_size", attributes.get("sp_size", "20")))
            bolt_std = str(attributes.get("bolt_standard", attributes.get("sp_standard", "8.8")))
            tolerance = float(attributes.get("tolerance", attributes.get("sp_tolerance", 2.0)))
            distx = str(attributes.get("distx", attributes.get("sp_distx", "100.0")))
            disty = str(attributes.get("disty", attributes.get("sp_disty", "100.0")))
            bgroup = str(attributes.get("bolt_class", attributes.get("sp_group", "1")))

            lines.append(f'{prefix}.sp_size "{bolt_size}"')
            lines.append(f'{prefix}.sp_standard "{bolt_std}"')
            lines.append(f'{prefix}.sp_tolerance {tolerance:.6f}')
            lines.append(f'{prefix}.sp_distx "{distx}"')
            lines.append(f'{prefix}.sp_disty "{disty}"')
            lines.append(f'{prefix}.sp_group "{bgroup}"')
            lines.append(f'{prefix}.sp_longholex {float(attributes.get("slotted_x", 0.0)):.6f}')
            lines.append(f'{prefix}.sp_longholey {float(attributes.get("slotted_y", 0.0)):.6f}')
            lines.append(f'{prefix}.LongHoleDirection {int(attributes.get("slotted_dir", 0))}')
            lines.append(f'{prefix}.LongHoleType {int(attributes.get("slotted_type", 0))}')
            lines.append(f'{prefix}.sp_perflen {float(attributes.get("cut_length", 100.0)):.6f}')
            lines.append(f'{prefix}.sp_extralen {float(attributes.get("extra_length", 0.0)):.6f}')
            lines.append(f'{prefix}.sp_rastertype {int(attributes.get("shape", 1))}')
            lines.append(f'{prefix}.sp_assemblytype {int(attributes.get("site_or_workshop", 0))}')
            lines.append(f'{prefix}.sp_pos_plane {int(attributes.get("position_plane", 0))}')
            lines.append(f'{prefix}.sp_rotation {int(attributes.get("rotation", 0))}')
            lines.append(f'{prefix}.sp_pos_depth {int(attributes.get("position_depth", 0))}')

        elif ext == "wld":
            # Construct standard weld attribute entries
            lines.append(f'{prefix}.size_above {float(attributes.get("size_above", 6.0)):.6f}')
            lines.append(f'{prefix}.size_below {float(attributes.get("size_below", 0.0)):.6f}')
            lines.append(f'{prefix}.type_above {int(attributes.get("type_above", 1))}')
            lines.append(f'{prefix}.type_below {int(attributes.get("type_below", 0))}')
            lines.append(f'{prefix}.length_above {float(attributes.get("length_above", 0.0)):.6f}')
            lines.append(f'{prefix}.length_below {float(attributes.get("length_below", 0.0)):.6f}')
            lines.append(f'{prefix}.workshop_weld {int(attributes.get("workshop_weld", 1))}')
            lines.append(f'{prefix}.around_weld {int(attributes.get("around_weld", 0))}')

        else:
            for k, v in attributes.items():
                if isinstance(v, str):
                    lines.append(f'{prefix}.{k} "{v}"')
                elif isinstance(v, float):
                    lines.append(f'{prefix}.{k} {v:.6f}')
                else:
                    lines.append(f'{prefix}.{k} {v}')

        content = "\n".join(lines) + "\n"
        p.write_text(content, encoding="latin-1")
        return str(p)

    @classmethod
    def list_presets(
        cls,
        object_type: str,
        model_dir: Optional[str] = None,
        extra_dirs: Optional[List[str]] = None
    ) -> List[str]:
        """
        Discovers all available preset names for a specific object type.
        Searches:
        1. <model_dir>/attributes/
        2. Configured extra directories
        3. Authentic Tekla Structures 2022 environment directories
        """
        ext = cls.get_extension_for_type(object_type)
        presets_found: set[str] = set()

        # 1. Model attributes folder
        search_paths: List[Path] = []
        if model_dir:
            search_paths.append(Path(model_dir) / "attributes")
            search_paths.append(Path(model_dir))

        # 2. Extra directories
        if extra_dirs:
            for ed in extra_dirs:
                if ed:
                    search_paths.append(Path(ed))

        # 3. Authentic Tekla 2022 environment system directories
        for sd in cls.STANDARD_SEARCH_DIRS:
            search_paths.append(Path(sd))

        pattern = f"*.{ext}"
        for sp in search_paths:
            if not sp.exists() or not sp.is_dir():
                continue
            for f in sp.glob(pattern):
                presets_found.add(f.stem)

        # Ensure 'standard' is always listed first if present or available
        sorted_presets = sorted(list(presets_found))
        if "standard" in sorted_presets:
            sorted_presets.remove("standard")
            sorted_presets.insert(0, "standard")
        elif not sorted_presets:
            sorted_presets = ["standard"]

        return sorted_presets

    @classmethod
    def load_preset(
        cls,
        preset_name: str,
        object_type: str,
        model_dir: Optional[str] = None,
        extra_dirs: Optional[List[str]] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Finds and loads a preset file by name and object type.
        """
        if not preset_name:
            return None

        ext = cls.get_extension_for_type(object_type)
        filename = f"{preset_name}.{ext}"

        search_paths: List[Path] = []
        if model_dir:
            search_paths.append(Path(model_dir) / "attributes")
            search_paths.append(Path(model_dir))

        if extra_dirs:
            for ed in extra_dirs:
                if ed:
                    search_paths.append(Path(ed))

        for sd in cls.STANDARD_SEARCH_DIRS:
            search_paths.append(Path(sd))

        for sp in search_paths:
            candidate = sp / filename
            if candidate.exists() and candidate.is_file():
                return cls.parse_attribute_file(str(candidate))

        return None

    @classmethod
    def save_preset(
        cls,
        preset_name: str,
        object_type: str,
        attributes: Dict[str, Any],
        model_dir: Optional[str] = None
    ) -> str:
        """
        Saves a preset to the model attributes folder (or fallback folder).
        """
        ext = cls.get_extension_for_type(object_type)
        clean_name = preset_name.strip() or "standard"
        if not clean_name.endswith(f".{ext}"):
            clean_name = f"{clean_name}.{ext}"

        target_dir = Path(model_dir) / "attributes" if model_dir else Path.home() / ".nextructures" / "attributes"
        target_path = target_dir / clean_name

        return cls.write_attribute_file(str(target_path), attributes, object_type, preset_name=preset_name)
