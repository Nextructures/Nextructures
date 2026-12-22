"""
tekla_profile_lis_reader.py

Tekla Structures Native Profile Database (*.lis) Parser.
Reads and parses Tekla Structures profile catalog exports into structured python dictionaries.
Supports all standard profile shapes:
- I-shapes (W, HEA, HEB, HEM, IPE, IPN, UB, UC, HL)
- Hollow sections (RHS, SHS, CHS, KKR, VKR)
- Angles (L) and Channels (C, U, UPN)
- T-shapes, Flat bars, and custom cold-formed profiles.
"""

from __future__ import annotations
from core.paths import ws_path
import os
import re
from pathlib import Path
from typing import Dict, Any, List, Optional


class TeklaProfileLisReader:
    """
    Parses native Tekla Structures profile catalog files (*.lis).
    """

    TYPE_MAP = {
        1: "I_BEAM",
        2: "L_SHAPE",
        3: "CHANNEL",
        4: "T_SHAPE",
        5: "RECT_HOLLOW",
        6: "CIRC_HOLLOW",
        7: "PLATE",
        8: "ROUND_BAR",
    }

    PROPERTY_KEY_MAP = {
        "HEIGHT": "height",
        "WIDTH": "width",
        "WEB_THICKNESS": "web_thickness",
        "FLANGE_THICKNESS": "flange_thickness",
        "PLATE_THICKNESS": "plate_thickness",
        "ROUNDING_RADIUS": "rounding_radius",
        "ROUNDING_RADIUS_1": "rounding_radius",
        "ROUNDING_RADIUS_2": "rounding_radius_2",
        "FLANGE_SLOPE_RATIO": "flange_slope",
        "CROSS_SECTION_AREA": "cross_section_area",
        "WEIGHT_PER_UNIT_LENGTH": "weight_per_unit_length",
        "MOMENT_OF_INERTIA_X": "moment_of_inertia_x",
        "MOMENT_OF_INERTIA_Y": "moment_of_inertia_y",
        "SECTION_MODULUS_X": "section_modulus_x",
        "SECTION_MODULUS_Y": "section_modulus_y",
        "RADIUS_OF_GYRATION_X": "radius_of_gyration_x",
        "RADIUS_OF_GYRATION_Y": "radius_of_gyration_y",
        "PLASTIC_MODULUS_X": "plastic_modulus_x",
        "PLASTIC_MODULUS_Y": "plastic_modulus_y",
        "TORSIONAL_CONSTANT": "torsional_constant",
        "WARPING_CONSTANT": "warping_constant",
    }

    def __init__(self) -> None:
        self.cached_profiles: Dict[str, Dict[str, Any]] = {}

    @classmethod
    def parse_lis_file(cls, file_path: str) -> Dict[str, Dict[str, Any]]:
        """
        Parses a single Tekla *.lis profile database file.
        Returns a dictionary mapping profile_name -> profile_data.
        """
        p = Path(file_path)
        if not p.exists() or not p.is_file():
            return {}

        profiles: Dict[str, Dict[str, Any]] = {}

        try:
            content = p.read_text(encoding="latin-1", errors="ignore")
        except Exception:
            return {}

        # Profile block matching regex
        # PROFILE_NAME = "NAME";
        # { TYPE = 1; SUB_TYPE = 1001; ... { ... } }
        prof_blocks = re.split(r'PROFILE_NAME\s*=\s*"([^"]+)";', content)
        if len(prof_blocks) < 2:
            return {}

        # The re.split creates alternating [prefix, name1, body1, name2, body2, ...]
        for i in range(1, len(prof_blocks), 2):
            prof_name = prof_blocks[i].strip()
            body = prof_blocks[i + 1] if (i + 1) < len(prof_blocks) else ""

            type_match = re.search(r'TYPE\s*=\s*(\d+);', body)
            subtype_match = re.search(r'SUB_TYPE\s*=\s*(\d+);', body)

            type_id = int(type_match.group(1)) if type_match else 1
            subtype_id = int(subtype_match.group(1)) if subtype_match else 0
            category = cls.TYPE_MAP.get(type_id, "CUSTOM")
            if subtype_id == 8002 or prof_name.startswith(("KKR", "VKR", "RHS", "SHS", "HSS")):
                category = "RECT_HOLLOW"

            # Extract properties: "KEY" VALUE
            props: Dict[str, float] = {}
            for line in body.splitlines():
                line = line.strip()
                if not line or not line.startswith('"'):
                    continue
                # Line format: "KEY" VALUE
                m = re.match(r'"([^"]+)"\s+([+-]?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)', line)
                if m:
                    raw_key = m.group(1).strip()
                    val_str = m.group(2).strip()
                    try:
                        val = float(val_str)
                    except ValueError:
                        val = 0.0

                    target_prop = cls.PROPERTY_KEY_MAP.get(raw_key)
                    if target_prop:
                        props[target_prop] = val

            h = props.get("height", 0.0)
            b = props.get("width", 0.0)
            pt = props.get("plate_thickness", 0.0)
            tw = props.get("web_thickness", pt)
            tf = props.get("flange_thickness", pt)
            if tw == 0.0 and pt > 0.0:
                tw = pt
            if tf == 0.0 and pt > 0.0:
                tf = pt
            r = props.get("rounding_radius", 0.0)
            area = props.get("cross_section_area", 0.0)
            wt = props.get("weight_per_unit_length", 0.0)

            # Auto-calculate weight if 0 and area > 0 (steel density ~ 7850 kg/m^3)
            if wt == 0.0 and area > 0.0:
                wt = round(area * 7.85e-3, 2)

            prof_entry = {
                "name": prof_name,
                "profile_name": prof_name,
                "type_id": type_id,
                "sub_type_id": subtype_id,
                "category": category,
                "height": h,
                "width": b,
                "web_thickness": tw,
                "flange_thickness": tf,
                "plate_thickness": pt,
                "rounding_radius": r,
                "cross_section_area": area,
                "weight_per_unit_length": wt,
                "moment_of_inertia_x": props.get("moment_of_inertia_x", 0.0),
                "moment_of_inertia_y": props.get("moment_of_inertia_y", 0.0),
                "section_modulus_x": props.get("section_modulus_x", 0.0),
                "section_modulus_y": props.get("section_modulus_y", 0.0),
                "plastic_modulus_x": props.get("plastic_modulus_x", 0.0),
                "plastic_modulus_y": props.get("plastic_modulus_y", 0.0),
                "source_file": p.name,
            }

            profiles[prof_name] = prof_entry

        return profiles

    def load_profiles_from_directory(self, dir_path: str) -> Dict[str, Dict[str, Any]]:
        """
        Scans a directory for all *.lis profile files and merges them.
        """
        p = Path(dir_path)
        if not p.exists() or not p.is_dir():
            return {}

        merged: Dict[str, Dict[str, Any]] = {}
        for lis_file in p.glob("*.lis"):
            data = self.parse_lis_file(str(lis_file))
            merged.update(data)

        return merged

    def find_and_load_environment_profiles(self, extra_paths: Optional[List[str]] = None) -> Dict[str, Dict[str, Any]]:
        """
        Automatically locates and loads standard Tekla 2022 environment profile catalogs.
        Searches default directories:
        - <workspace>/2022.0/Environments/default/General/Shared/Profil
        - C:/TeklaStructures/2022.0/Environments/...
        - Custom extra_paths
        """
        search_dirs = [
            str(ws_path(r"2022.0/Environments/default/General/Shared/Profil")),
            r"C:\TeklaStructures\2022.0\Environments\default\General\Shared\Profil",
            r"C:\TeklaStructures\2022.0\Environments\common\profil",
        ]
        if extra_paths:
            search_dirs.extend(extra_paths)

        found_profiles: Dict[str, Dict[str, Any]] = {}
        for d in search_dirs:
            if os.path.exists(d):
                profs = self.load_profiles_from_directory(d)
                found_profiles.update(profs)

        self.cached_profiles.update(found_profiles)
        return found_profiles
