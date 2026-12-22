"""
tekla_rebar_mesh_reader.py

Tekla Structures Native Reinforcement & Mesh Database Parser.
Parses native Tekla environment reinforcement databases:
- rebar_database.inp (rebar sizes, nominal/actual diameters, weights, areas, hook dimensions, and lap lengths)
- rebar_database_EC2.inp (Eurocode rebar standards)
- mesh_database.inp (standard welded wire mesh fabrics with pitches, sheet dimensions, and overhangs)
"""

from __future__ import annotations
from core.paths import ws_path
import math
import os
import re
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple


class RebarDataEntry(dict):
    """
    Structured dictionary representing a single rebar grade and size entry.
    Supports both attribute access (.nominal_diameter, .weight_per_m, etc.) and dict indexing.
    """
    def __getattr__(self, name: str) -> Any:
        try:
            return self[name]
        except KeyError:
            raise AttributeError(f"'RebarDataEntry' object has no attribute '{name}'")

    def __setattr__(self, name: str, value: Any) -> None:
        self[name] = value


class MeshDataEntry(dict):
    """
    Structured dictionary representing a standard fabric mesh entry.
    """
    def __getattr__(self, name: str) -> Any:
        try:
            return self[name]
        except KeyError:
            raise AttributeError(f"'MeshDataEntry' object has no attribute '{name}'")

    def __setattr__(self, name: str, value: Any) -> None:
        self[name] = value


class TeklaRebarMeshReader:
    """
    Parses native Tekla rebar_database.inp, rebar_database_EC2.inp, and mesh_database.inp.
    """

    def __init__(self) -> None:
        self.cached_rebars: List[RebarDataEntry] = []
        self.cached_meshes: List[MeshDataEntry] = []
        self.by_size: Dict[str, List[RebarDataEntry]] = {}
        self.by_grade: Dict[str, List[RebarDataEntry]] = {}
        self.by_mesh_name: Dict[str, MeshDataEntry] = {}

    @classmethod
    def parse_rebar_database_inp(cls, file_path: str) -> List[RebarDataEntry]:
        """
        Parses a native Tekla rebar_database.inp or rebar_database_EC2.inp file.
        Columns:
        Code Grade Size Usage Nominal_d Actual_d Min_bend_r Weight Area
        alpha1 r1 L1 alpha2 r2 L2 alpha3 r3 L3 LapLength CrankStraight CrankType ...
        """
        p = Path(file_path)
        if not p.exists() or not p.is_file():
            return []

        try:
            content = p.read_text(encoding="latin-1", errors="ignore")
        except Exception:
            return []

        entries: List[RebarDataEntry] = []

        for line in content.splitlines():
            line = line.strip()
            if not line or line.startswith("/*") or line.startswith("//"):
                continue

            parts = line.split()
            if len(parts) < 9:
                continue

            try:
                code = parts[0]
                grade = parts[1]
                size_str = parts[2]
                usage = parts[3].lower()
                nom_d = float(parts[4])
                act_d = float(parts[5])
                bend_r = float(parts[6])
                weight = float(parts[7])
                area = float(parts[8])

                # Parse optional standard hook dimensions (90, 135, 180 deg)
                hooks: Dict[int, Dict[str, float]] = {}
                # alpha1, r1, L1 -> parts[9], parts[10], parts[11]
                if len(parts) >= 12:
                    try:
                        a1, r1, l1 = int(float(parts[9])), float(parts[10]), float(parts[11])
                        hooks[a1] = {"radius": r1, "length": l1}
                    except ValueError:
                        pass
                # alpha2, r2, L2 -> parts[12], parts[13], parts[14]
                if len(parts) >= 15:
                    try:
                        a2, r2, l2 = int(float(parts[12])), float(parts[13]), float(parts[14])
                        hooks[a2] = {"radius": r2, "length": l2}
                    except ValueError:
                        pass
                # alpha3, r3, L3 -> parts[15], parts[16], parts[17]
                if len(parts) >= 18:
                    try:
                        a3, r3, l3 = int(float(parts[15])), float(parts[16]), float(parts[17])
                        hooks[a3] = {"radius": r3, "length": l3}
                    except ValueError:
                        pass

                lap_len = float(parts[18]) if len(parts) > 18 and parts[18].replace(".", "", 1).isdigit() else round(nom_d * 40.0, 1)

                entry = RebarDataEntry({
                    "code": code,
                    "grade": grade,
                    "size": size_str,
                    "usage": usage,
                    "nominal_diameter": nom_d,
                    "actual_diameter": act_d,
                    "min_bend_radius": bend_r,
                    "weight_per_m": weight,
                    "area_mm2": area,
                    "hooks": hooks,
                    "lap_length": lap_len,
                    "source_file": p.name,
                })
                entries.append(entry)
            except (ValueError, IndexError):
                continue

        return entries

    @classmethod
    def parse_mesh_database_inp(cls, file_path: str) -> List[MeshDataEntry]:
        """
        Parses a native Tekla mesh_database.inp file.
        Columns:
        Grade Name Bar_long Pitch_long Size_long Overlap_min_long Overlap_max_long Overhang_L Overhang_R
        Bar_cross Pitch_cross Size_cross Overlap_min_cross Overlap_max_cross Overhang_L_cross Overhang_R_cross
        """
        p = Path(file_path)
        if not p.exists() or not p.is_file():
            return []

        try:
            content = p.read_text(encoding="latin-1", errors="ignore")
        except Exception:
            return []

        meshes: List[MeshDataEntry] = []

        for line in content.splitlines():
            line = line.strip()
            if not line or line.startswith("/*") or line.startswith("//"):
                continue

            parts = line.split()
            if len(parts) < 16:
                continue

            try:
                grade = parts[0]
                name = parts[1].replace('"', '')
                bar_long = float(parts[2])
                pitch_long = float(parts[3].replace('"', ''))
                len_long = float(parts[4])
                lap_min_l = float(parts[5])
                lap_max_l = float(parts[6])
                overhang_l1 = float(parts[7])
                overhang_r1 = float(parts[8])

                bar_cross = float(parts[9])
                pitch_cross = float(parts[10].replace('"', ''))
                len_cross = float(parts[11])
                lap_min_c = float(parts[12])
                lap_max_c = float(parts[13])
                overhang_l2 = float(parts[14])
                overhang_r2 = float(parts[15])

                # Calculate cross-sectional area per meter width: area_bar * (1000 / pitch)
                area_long_m = round((math.pi * (bar_long / 2.0) ** 2) * (1000.0 / pitch_long), 1)
                area_cross_m = round((math.pi * (bar_cross / 2.0) ** 2) * (1000.0 / pitch_cross), 1)

                mesh_entry = MeshDataEntry({
                    "grade": grade,
                    "name": name,
                    "mesh_name": f"{grade}-{name}",
                    "bar_diameter_long": bar_long,
                    "pitch_long": pitch_long,
                    "sheet_length": len_long,
                    "bar_diameter_cross": bar_cross,
                    "pitch_cross": pitch_cross,
                    "sheet_width": len_cross,
                    "area_long_mm2_per_m": area_long_m,
                    "area_cross_mm2_per_m": area_cross_m,
                    "overlap_min_long": lap_min_l,
                    "overlap_max_long": lap_max_l,
                    "overhang_left_long": overhang_l1,
                    "overhang_right_long": overhang_r1,
                    "overlap_min_cross": lap_min_c,
                    "overlap_max_cross": lap_max_c,
                    "overhang_left_cross": overhang_l2,
                    "overhang_right_cross": overhang_r2,
                    "source_file": p.name,
                })
                meshes.append(mesh_entry)
            except (ValueError, IndexError):
                continue

        return meshes

    def find_and_load_environment_rebars_and_meshes(self, extra_paths: Optional[List[str]] = None) -> Tuple[List[RebarDataEntry], List[MeshDataEntry]]:
        """
        Discovers and loads native Tekla rebar and mesh databases from standard environment locations.
        """
        search_dirs = [
            str(ws_path(r"2022.0/Environments/default/General/Shared/Profil")),
            r"C:\TeklaStructures\2022.0\Environments\default\General\Shared\Profil",
        ]
        if extra_paths:
            search_dirs.extend(extra_paths)

        all_rebars: List[RebarDataEntry] = []
        all_meshes: List[MeshDataEntry] = []

        for d in search_dirs:
            p_dir = Path(d)
            for rebar_file in ["rebar_database.inp", "rebar_database_EC2.inp"]:
                f_path = p_dir / rebar_file
                if f_path.exists():
                    r_entries = self.parse_rebar_database_inp(str(f_path))
                    all_rebars.extend(r_entries)

            mesh_file = p_dir / "mesh_database.inp"
            if mesh_file.exists():
                m_entries = self.parse_mesh_database_inp(str(mesh_file))
                all_meshes.extend(m_entries)

        self.cached_rebars = all_rebars
        self.cached_meshes = all_meshes

        # Indexing
        for r in all_rebars:
            s = str(r["size"]).strip()
            if s not in self.by_size:
                self.by_size[s] = []
            self.by_size[s].append(r)

            g = str(r["grade"]).strip().upper()
            if g not in self.by_grade:
                self.by_grade[g] = []
            self.by_grade[g].append(r)

        for m in all_meshes:
            self.by_mesh_name[m["name"].upper()] = m
            self.by_mesh_name[m["mesh_name"].upper()] = m

        return all_rebars, all_meshes

    def get_rebar(self, size: str, grade: Optional[str] = None) -> Optional[RebarDataEntry]:
        """
        Finds rebar specification by size and optional grade.
        """
        s = str(size).strip()
        candidates = self.by_size.get(s, [])
        if not candidates:
            # Try float matching: e.g. "12.0" -> "12"
            try:
                f_val = float(s)
                for k, v in self.by_size.items():
                    if float(k) == f_val:
                        candidates = v
                        break
            except ValueError:
                pass

        if not candidates:
            return None

        if grade:
            g_upper = grade.strip().upper()
            for c in candidates:
                if c["grade"].upper() == g_upper:
                    return c

        return candidates[0]

    def get_mesh(self, name: str) -> Optional[MeshDataEntry]:
        """
        Finds fabric mesh specification by standard mesh designation (e.g. 'A393', 'B500B-A393').
        """
        if not name:
            return None
        return self.by_mesh_name.get(name.strip().upper())
