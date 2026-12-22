"""
tekla_matdb_reader.py

Tekla Structures Native Material Database (matdb.bin) Parser.
Decompresses and extracts material definitions, physical properties,
and design strengths from native Tekla binary databases.
"""

from __future__ import annotations
from core.paths import ws_path
import gzip
import os
import struct
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple


class TeklaMatdbReader:
    """
    Parses native Tekla Structures matdb.bin and material conversion files.
    """

    TYPE_MAP = {
        1: "STEEL",
        2: "CONCRETE",
        3: "REBAR",
        5: "TIMBER",
        6: "MISC",
    }

    COLOR_MAP = {
        "STEEL": "#808080",
        "CONCRETE": "#A9A9A9",
        "REBAR": "#8B4513",
        "TIMBER": "#DEB887",
        "MISC": "#D3D3D3",
    }

    def __init__(self) -> None:
        self.cached_materials: Dict[str, Dict[str, Any]] = {}

    @classmethod
    def parse_matdb_bin(cls, file_path: str) -> Dict[str, Dict[str, Any]]:
        """
        Parses a native Tekla matdb.bin file (gzip-compressed binary).
        Returns a dictionary mapping material_name -> material_properties_dict.
        """
        p = Path(file_path)
        if not p.exists() or not p.is_file():
            return {}

        try:
            with open(p, "rb") as f:
                raw = f.read()
            data = gzip.decompress(raw)
        except Exception:
            return {}

        if len(data) < 12:
            return {}

        h1, num_records, record_stride = struct.unpack_from("<III", data, 0)
        # In Tekla 2022, record stride is 181 bytes
        stride = 181
        materials: Dict[str, Dict[str, Any]] = {}

        # 1. Parse base material definitions
        for idx in range(min(num_records, len(data) // stride)):
            rec_off = 12 + idx * stride
            if rec_off + stride > len(data):
                break
            rec = data[rec_off:rec_off + stride]

            # Byte 0: status/type, Byte 1: material family category
            type_id = rec[1] if len(rec) > 1 else 1
            mat_type = cls.TYPE_MAP.get(type_id, "STEEL")

            # Material Name (starts at byte 5, null-terminated)
            raw_name = rec[5:37].split(b"\x00")[0].decode("ascii", errors="ignore").strip()
            if not raw_name:
                continue

            # Aliases
            aliases = []
            for a_off in [37, 69, 101]:
                a_name = rec[a_off:a_off + 32].split(b"\x00")[0].decode("ascii", errors="ignore").strip()
                if a_name and a_name not in aliases:
                    aliases.append(a_name)

            # Default physical properties by family
            density = 7850.0 if mat_type in ("STEEL", "REBAR") else (2400.0 if mat_type == "CONCRETE" else (500.0 if mat_type == "TIMBER" else 1200.0))
            e_mod = 210000.0 if mat_type in ("STEEL", "REBAR") else (30000.0 if mat_type == "CONCRETE" else (11000.0 if mat_type == "TIMBER" else 5000.0))
            if mat_type == "CONCRETE":
                if "12/15" in raw_name: e_mod = 27000.0
                elif "16/20" in raw_name: e_mod = 29000.0
                elif "20/25" in raw_name: e_mod = 30000.0
                elif "25/30" in raw_name: e_mod = 31000.0
                elif "30/37" in raw_name: e_mod = 33000.0
                elif "35/45" in raw_name: e_mod = 34000.0
                elif "40/50" in raw_name: e_mod = 35000.0
                elif "45/55" in raw_name: e_mod = 36000.0
                elif "50/60" in raw_name: e_mod = 37000.0
            poisson = 0.3 if mat_type in ("STEEL", "REBAR") else (0.2 if mat_type == "CONCRETE" else 0.35)
            thermal = 1.2e-5 if mat_type in ("STEEL", "REBAR") else (1.0e-5 if mat_type == "CONCRETE" else 5.0e-6)

            # Standard yield and tensile strengths based on name heuristics
            fy, fu = cls._estimate_strengths(raw_name, mat_type)

            materials[raw_name.upper()] = {
                "name": raw_name,
                "material_type": mat_type,
                "standard": cls._determine_standard(raw_name),
                "grade": raw_name,
                "density": density,
                "yield_strength": fy,
                "tensile_strength": fu,
                "elastic_modulus": e_mod,
                "poisson_ratio": poisson,
                "thermal_expansion": thermal,
                "color_code": cls.COLOR_MAP.get(mat_type, "#808080"),
                "aliases": aliases,
                "source": "Tekla_matdb.bin",
            }

        # 2. Extract precise design properties from tail table (FY, FU, Steel Grade)
        tail_props = cls._parse_tail_properties(data)
        for mat_name_key, props in tail_props.items():
            upper_k = mat_name_key.upper()
            if upper_k in materials:
                if "yield_strength" in props and props["yield_strength"] > 0:
                    materials[upper_k]["yield_strength"] = props["yield_strength"]
                if "tensile_strength" in props and props["tensile_strength"] > 0:
                    materials[upper_k]["tensile_strength"] = props["tensile_strength"]
            else:
                # Add if defined in properties table
                m_type = "STEEL"
                fy = props.get("yield_strength", 355.0)
                fu = props.get("tensile_strength", 510.0)
                materials[upper_k] = {
                    "name": mat_name_key,
                    "material_type": m_type,
                    "standard": cls._determine_standard(mat_name_key),
                    "grade": mat_name_key,
                    "density": 7850.0,
                    "yield_strength": fy,
                    "tensile_strength": fu,
                    "elastic_modulus": 210000.0,
                    "poisson_ratio": 0.3,
                    "thermal_expansion": 1.2e-5,
                    "color_code": cls.COLOR_MAP.get(m_type, "#808080"),
                    "aliases": [],
                    "source": "Tekla_matdb.bin",
                }

        return materials

    @staticmethod
    def _parse_tail_properties(data: bytes) -> Dict[str, Dict[str, float]]:
        """
        Parses EC3 / design strength properties from the tail section of matdb.bin.
        """
        keys = [
            (b"EC3.FY_UNDER_40_MM", "yield_strength"),
            (b"EA95.FY", "yield_strength"),
            (b"EC3.FU_UNDER_40_MM", "tensile_strength"),
        ]
        results: Dict[str, Dict[str, float]] = {}

        for pattern, prop_name in keys:
            idx = 0
            while True:
                pos = data.find(pattern, idx)
                if pos == -1:
                    break
                before = data[max(0, pos - 32):pos]
                mat_name = before.split(b"\x00")[0].decode("ascii", errors="ignore").strip()

                val_bytes = data[pos + 32: pos + 48]
                for off in range(len(val_bytes) - 7):
                    try:
                        v = struct.unpack_from("<d", val_bytes, off)[0]
                        if 1e7 <= abs(v) <= 1e11:
                            val_mpa = round(v / 1e6, 1)
                            if mat_name not in results:
                                results[mat_name] = {}
                            results[mat_name][prop_name] = val_mpa
                            break
                    except Exception:
                        pass
                idx = pos + 1

        return results

    @staticmethod
    def _determine_standard(name: str) -> str:
        u = name.upper()
        if u.startswith(("A36", "A572", "A992", "A500", "A53", "A1085", "F1554", "GRADE ")):
            return "AISC"
        if u.startswith(("S235", "S275", "S355", "S420", "S460", "S550", "C12", "C16", "C20", "C25", "C30", "C35", "C40", "C45", "C50", "B500")):
            return "EN"
        if u.startswith(("ST37", "ST44", "ST52", "DIN")):
            return "DIN"
        if u.startswith(("SS400", "SM400", "SM490", "SN400", "BCR", "BCP")):
            return "JIS"
        return "GENERIC"

    @staticmethod
    def _estimate_strengths(name: str, mat_type: str) -> Tuple[float, float]:
        u = name.upper()
        if mat_type == "STEEL":
            if "235" in u:
                return (235.0, 360.0)
            if "275" in u:
                return (275.0, 430.0)
            if "355" in u:
                return (355.0, 510.0)
            if "460" in u:
                return (460.0, 540.0)
            if "550" in u:
                return (550.0, 600.0)
            if "A36" in u:
                return (250.0, 400.0)
            if "A992" in u or "A572-50" in u:
                return (345.0, 450.0)
            return (355.0, 510.0)
        elif mat_type == "CONCRETE":
            if "12/15" in u:
                return (12.0, 15.0)
            if "16/20" in u:
                return (16.0, 20.0)
            if "20/25" in u:
                return (20.0, 25.0)
            if "25/30" in u:
                return (25.0, 30.0)
            if "30/37" in u:
                return (30.0, 37.0)
            if "35/45" in u:
                return (35.0, 45.0)
            if "40/50" in u:
                return (40.0, 50.0)
            if "50/60" in u:
                return (50.0, 60.0)
            return (30.0, 37.0)
        elif mat_type == "REBAR":
            if "500" in u:
                return (500.0, 550.0)
            if "60" in u:
                return (420.0, 620.0)
            return (500.0, 550.0)
        return (0.0, 0.0)

    def find_and_load_environment_materials(self, extra_paths: Optional[List[str]] = None) -> Dict[str, Dict[str, Any]]:
        """
        Searches default Tekla environment paths for matdb.bin and conversion files.
        """
        search_dirs = [
            str(ws_path(r"2022.0/Environments/default/General/Shared/Profil")),
            r"C:\TeklaStructures\2022.0\Environments\default\General\Shared\Profil",
        ]
        if extra_paths:
            search_dirs.extend(extra_paths)

        found: Dict[str, Dict[str, Any]] = {}
        for d in search_dirs:
            p_bin = Path(d) / "matdb.bin"
            if p_bin.exists():
                mats = self.parse_matdb_bin(str(p_bin))
                found.update(mats)

        self.cached_materials.update(found)
        return found
