"""
tekla_preset_reader.py - Parser for Canonical Tekla Structures Connection Preset Files (.j* and .m*).

Extracts parametric connection macro presets from Tekla environment system folders:
- Joint presets (.j1004, .j144, .j141, .j40, .j11, .j77, etc.)
- Macro presets (.m*)
- Strips Tekla INT_MIN (-2147483648) unset sentinels
- Maps raw attribute keys to standardized connection macro dictionaries:
    - Base Plate (Macro 1004 / 1042)
    - End Plate (Macro 144 / 101)
    - Clip Angle (Macro 141)
    - Moment Haunch (Macro 40)
    - Gusset Plate (Macro 11)
    - Tube Splice (Macro 77)
- Offline fallback guarantee when environment paths are not mounted

Strict Zero-Emoji Policy Enforced.
"""

from __future__ import annotations
from core.paths import ws_path
import os
import glob
import re
from typing import Dict, Any, List, Optional, Tuple


class TeklaPresetReader:
    """
    Parser and manager for Tekla Structures connection joint (.j*) and component macro (.m*) presets.
    """

    DEFAULT_ENV_PATH = str(ws_path(r"2022.0/Environments"))
    INT_MIN_SENTINEL = -2147483648

    # Standard default fallback configurations for common macros
    CANONICAL_DEFAULTS: Dict[int, Dict[str, Any]] = {
        # Macro 1004 / 1042: Base Plate
        1004: {
            "plate_thickness": 25.0,
            "plate_width": 450.0,
            "plate_length": 450.0,
            "bolt_diameter": 24.0,
            "bolt_standard": "ISO 4014",
            "rows": 2,
            "columns": 2,
            "pitch_x": 300.0,
            "pitch_y": 300.0,
            "grout_thickness": 30.0,
            "anchor_type": "F1554_GR55",
            "has_leveling_nuts": True,
            "has_shear_lug": False,
            "material": "S355JR",
        },
        # Macro 144: Beam to Beam / Beam to Column End Plate
        144: {
            "plate_thickness": 16.0,
            "plate_width": 200.0,
            "plate_height": 400.0,
            "bolt_diameter": 20.0,
            "bolt_standard": "DIN 6914",
            "rows": 4,
            "columns": 2,
            "pitch_y": 80.0,
            "pitch_x": 100.0,
            "top_edge_dist": 50.0,
            "bottom_edge_dist": 50.0,
            "weld_size_flange": 6.0,
            "weld_size_web": 4.0,
            "material": "S355JR",
        },
        # Macro 141: Clip Angle (Two-Sided Angle Cleat)
        141: {
            "angle_profile": "L100*100*10",
            "angle_length": 250.0,
            "bolt_diameter": 20.0,
            "bolt_standard": "ISO 4014",
            "bolts_primary": 3,
            "bolts_secondary": 3,
            "pitch_y": 70.0,
            "gauge_primary": 60.0,
            "gauge_secondary": 60.0,
            "material": "S275JR",
        },
        # Macro 40: Moment Haunch Connection
        40: {
            "haunch_length": 600.0,
            "haunch_depth": 300.0,
            "flange_thickness": 20.0,
            "web_thickness": 12.0,
            "stiffener_thickness": 15.0,
            "bolt_diameter": 24.0,
            "bolt_standard": "DIN 6914",
            "rows": 6,
            "pitch_y": 90.0,
            "material": "S355JR",
        },
        # Macro 11: Multi-Brace Gusset Plate
        11: {
            "gusset_thickness": 16.0,
            "gusset_shape": "RECTANGULAR",
            "bolt_diameter": 20.0,
            "bolt_standard": "ISO 4014",
            "bolts_per_brace": 4,
            "brace_pitch": 80.0,
            "edge_distance": 40.0,
            "weld_size": 6.0,
            "material": "S355JR",
        },
        # Macro 77: Hollow Section Tube Splice
        77: {
            "splice_thickness": 16.0,
            "flange_bolts": 4,
            "web_bolts": 4,
            "bolt_diameter": 20.0,
            "bolt_standard": "DIN 6914",
            "pitch_x": 80.0,
            "pitch_y": 80.0,
            "gap_mm": 5.0,
            "material": "S355JR",
        },
    }

    @classmethod
    def parse_preset_file(cls, file_path: str) -> Dict[str, Any]:
        """
        Parses a single .j* or .m* file into a clean dictionary of parameters.
        Filters out INT_MIN (-2147483648) unassigned values.
        """
        params: Dict[str, Any] = {}
        if not os.path.exists(file_path):
            return params

        try:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith("#"):
                        continue

                    # Lines are formatted as: key value
                    parts = line.split(None, 1)
                    if len(parts) != 2:
                        continue

                    raw_key, raw_val = parts[0], parts[1]

                    # Strip joint_attributes. or macro_attributes. prefix
                    clean_key = re.sub(r"^(?:joint_attributes|macro_attributes)\.", "", raw_key)

                    # Parse value
                    val = cls._parse_value(raw_val)
                    if val is not None:
                        params[clean_key] = val

        except Exception:
            pass

        return params

    @classmethod
    def _parse_value(cls, raw: str) -> Any:
        """Parses a raw token into string, float, int, or None if INT_MIN sentinel."""
        raw = raw.strip()

        # Quoted string: "value"
        if raw.startswith('"') and raw.endswith('"'):
            content = raw[1:-1]
            return content

        # Check for INT_MIN sentinel e.g. -2147483648 or -2147483648.000000
        if "-2147483648" in raw:
            return None

        # Check integer
        try:
            val_int = int(raw)
            return val_int
        except ValueError:
            pass

        # Check float
        try:
            val_float = float(raw)
            return val_float
        except ValueError:
            pass

        return raw

    @classmethod
    def load_macro_preset(
        cls,
        macro_number: int,
        preset_name: str = "standard",
        env_root: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Loads parameters for given macro number (e.g. 1004, 144, 141, 40, 11, 77)
        and preset name (default 'standard').
        Falls back to canonical defaults if not found.
        """
        env = env_root or cls.DEFAULT_ENV_PATH
        matched_file: Optional[str] = None

        if os.path.exists(env):
            # Try joint preset (.j<macro>) and macro preset (.m<macro>)
            patterns = [
                os.path.join(env, "**", f"{preset_name}.j{macro_number}"),
                os.path.join(env, "**", f"{preset_name}.m{macro_number}"),
                os.path.join(env, "**", f"*.j{macro_number}"),
                os.path.join(env, "**", f"*.m{macro_number}"),
            ]
            for pat in patterns:
                matches = glob.glob(pat, recursive=True)
                if matches:
                    matched_file = matches[0]
                    break

        base_dict = dict(cls.CANONICAL_DEFAULTS.get(macro_number, {}))
        if matched_file and os.path.exists(matched_file):
            parsed = cls.parse_preset_file(matched_file)
            base_dict.update(parsed)
            base_dict["_preset_file"] = matched_file
            base_dict["_preset_name"] = os.path.splitext(os.path.basename(matched_file))[0]
        else:
            base_dict["_preset_file"] = "<canonical_fallback>"
            base_dict["_preset_name"] = preset_name

        return base_dict

    @classmethod
    def scan_presets_for_macro(
        cls,
        macro_number: int,
        env_root: Optional[str] = None
    ) -> Dict[str, str]:
        """
        Scans all available preset files for a specific macro across environments.
        Returns dict of {preset_name: file_path}.
        """
        env = env_root or cls.DEFAULT_ENV_PATH
        results: Dict[str, str] = {}

        if os.path.exists(env):
            pats = [
                os.path.join(env, "**", f"*.j{macro_number}"),
                os.path.join(env, "**", f"*.m{macro_number}"),
            ]
            for p in pats:
                for fpath in glob.glob(p, recursive=True):
                    name = os.path.splitext(os.path.basename(fpath))[0]
                    if name not in results or "Shared" in fpath:
                        results[name] = fpath

        if not results:
            results["standard"] = "<canonical_fallback>"

        return results
