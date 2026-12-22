"""
tekla_catalog_manager.py

Unified Tekla Structures Catalog Manager for NexTructures.
Provides unified access to:
- Native Tekla Profile catalogs (*.lis, profdb.bin) with full mechanical section properties.
- Parametric profile rules and prefix tables (profitab.inp).
- Native Tekla Material databases (matdb.bin, materials.py) with 400+ international grades.
- Native Tekla Bolt & Screw databases (screwdb.lis) with diameters, lengths, weights, and grades.
- Standard cross-flange bolt gauges (std_gauges.txt).
- Standard hole tolerance calculations according to AISC and EN 1090-2.
"""

from __future__ import annotations
from core.paths import ws_path
import os
import re
from pathlib import Path
from typing import Dict, Any, List, Optional
from export.tekla_profile_lis_reader import TeklaProfileLisReader
from export.tekla_screw_lis_reader import TeklaScrewLisReader, StdGaugeEntry
from export.tekla_profdb_reader import TeklaProfdbBinaryReader, TeklaProfitabReader
from export.tekla_rebar_mesh_reader import TeklaRebarMeshReader, RebarDataEntry, MeshDataEntry
from export.tekla_lay_reader import TeklaLayReader, TeklaDrawingLayout
from export.tekla_preset_reader import TeklaPresetReader
from core.materials import catalog as default_material_catalog, MaterialProperties


class TeklaCatalogManager:
    """
    Central manager for native Tekla Structures catalogs.
    """
    _instance: Optional[TeklaCatalogManager] = None

    @classmethod
    def instance(cls) -> TeklaCatalogManager:
        if cls._instance is None:
            cls._instance = TeklaCatalogManager()
        return cls._instance

    def __init__(self) -> None:
        self.profile_reader = TeklaProfileLisReader()
        self.screw_reader = TeklaScrewLisReader()
        self.rebar_reader = TeklaRebarMeshReader()
        self.material_catalog = default_material_catalog

        self.profiles: Dict[str, Dict[str, Any]] = {}
        self.parametric_rules: Dict[str, Dict[str, Any]] = {}
        self.bolts_data: Dict[str, Any] = {"bolts": [], "diameters": [], "standards": []}
        self.gauges: Dict[float, Dict[str, Any]] = {}
        self.rebars: List[RebarDataEntry] = []
        self.meshes: List[MeshDataEntry] = []
        self._drawing_layouts: Optional[Dict[str, TeklaDrawingLayout]] = None

        self._initialized = False
        self.initialize_default_catalogs()

    def initialize_default_catalogs(self) -> None:
        """
        Auto-loads default catalogs from environment directories.
        """
        if self._initialized:
            return

        # 1. Load profiles from Tekla *.lis files
        profs = self.profile_reader.find_and_load_environment_profiles()
        self.profiles.update(profs)

        # 2. Ingest binary profdb.bin if available
        profdb_dirs = [
            str(ws_path(r"2022.0/Environments/default/General/Shared/Profil")),
            r"C:\TeklaStructures\2022.0\Environments\default\General\Shared\Profil",
        ]
        for pdir in profdb_dirs:
            bin_path = Path(pdir) / "profdb.bin"
            if bin_path.exists():
                bin_profs = TeklaProfdbBinaryReader.parse_profdb_bin(str(bin_path))
                # Only insert if not already provided with higher detail in .lis
                for k, v in bin_profs.items():
                    if k not in self.profiles:
                        self.profiles[k] = v

            inp_path = Path(pdir) / "profitab.inp"
            if inp_path.exists():
                rules = TeklaProfitabReader.parse_profitab_inp(str(inp_path))
                self.parametric_rules.update(rules)

        # 3. Load screws and gauges
        screws = self.screw_reader.find_and_load_environment_screws()
        if screws:
            self.bolts_data = screws
        self.gauges = self.screw_reader.cached_gauges

        # 4. Load reinforcement and mesh catalogs
        self.rebars, self.meshes = self.rebar_reader.find_and_load_environment_rebars_and_meshes()

        self._initialized = True

    def load_custom_lis_file(self, file_path: str) -> int:
        """
        Loads an external Tekla *.lis profile file into the active catalog.
        Returns count of profiles added.
        """
        parsed = self.profile_reader.parse_lis_file(file_path)
        self.profiles.update(parsed)
        return len(parsed)

    def load_profile_lis(self, file_path: str) -> int:
        """
        Alias for load_custom_lis_file.
        """
        return self.load_custom_lis_file(file_path)

    def load_custom_profdb_file(self, file_path: str) -> int:
        """
        Loads an external profdb.bin file into the active catalog.
        """
        bin_profs = TeklaProfdbBinaryReader.parse_profdb_bin(file_path)
        added = 0
        for k, v in bin_profs.items():
            if k not in self.profiles:
                self.profiles[k] = v
                added += 1
        return added

    def load_custom_profitab_file(self, file_path: str) -> int:
        """
        Loads an external profitab.inp rule table into the active catalog.
        """
        rules = TeklaProfitabReader.parse_profitab_inp(file_path)
        self.parametric_rules.update(rules)
        return len(rules)

    def load_custom_screwdb_file(self, file_path: str) -> int:
        """
        Loads an external screwdb.lis bolt database into the active catalog.
        """
        res = self.screw_reader.parse_screwdb_file(file_path)
        if res.get("bolts"):
            self.bolts_data = res
        return res.get("total_count", 0)

    # --- Profile Query APIs ---
    def get_profile(self, name: str) -> Optional[Dict[str, Any]]:
        """
        Retrieves profile data by name (case-insensitive).
        """
        if not name:
            return None
        upper_name = name.strip().upper()
        # Direct match
        if upper_name in self.profiles:
            return self.profiles[upper_name]

        # Normalized match (ignoring whitespace and asterisks/x)
        clean = upper_name.replace(" ", "").replace("X", "*")
        for k, v in self.profiles.items():
            if k.replace(" ", "").replace("X", "*") == clean:
                return v

        # Alias matching for square hollow sections: e.g. KKR40*40*3 -> KKR40*3
        m_sq = re.match(r'^(KKR|VKR|SHS)(\d+(?:\.\d+)?)\*(\d+(?:\.\d+)?)\*(\d+(?:\.\d+)?)$', clean)
        if m_sq and m_sq.group(2) == m_sq.group(3):
            short_clean = f"{m_sq.group(1)}{m_sq.group(2)}*{m_sq.group(4)}"
            for k, v in self.profiles.items():
                if k.replace(" ", "").replace("X", "*") == short_clean:
                    return v

        m_short = re.match(r'^(KKR|VKR|SHS)(\d+(?:\.\d+)?)\*(\d+(?:\.\d+)?)$', clean)
        if m_short:
            long_clean = f"{m_short.group(1)}{m_short.group(2)}*{m_short.group(2)}*{m_short.group(3)}"
            for k, v in self.profiles.items():
                if k.replace(" ", "").replace("X", "*") == long_clean:
                    return v

        # Parametric shape fallback generation based on profitab.inp rules
        rule = self.get_parametric_rule_for_profile(upper_name)
        if rule:
            dims = re.findall(r'(\d+(?:\.\d+)?)', clean)
            if dims:
                vals = [float(d) for d in dims]
                h = vals[0] if len(vals) > 0 else 100.0
                b = vals[1] if len(vals) > 1 else h
                tw = vals[2] if len(vals) > 2 else 5.0
                tf = vals[3] if len(vals) > 3 else tw
                return {
                    "name": upper_name,
                    "profile_name": upper_name,
                    "category": rule.get("shape_type", "CUSTOM"),
                    "height": h,
                    "width": b,
                    "web_thickness": tw,
                    "flange_thickness": tf,
                    "plate_thickness": tw if tw == tf else 0.0,
                    "rounding_radius": 0.0,
                    "cross_section_area": round(h * tw + 2 * b * tf, 1),
                    "weight_per_unit_length": round((h * tw + 2 * b * tf) * 7.85e-3, 2),
                    "source_file": "parametric_rule",
                }

        return None

    def get_parametric_rule_for_profile(self, name: str) -> Optional[Dict[str, Any]]:
        """
        Matches a profile name against prefix rules in profitab.inp (e.g., 'HI', 'PHI', 'PL', 'L').
        """
        clean = name.strip().upper().replace(" ", "")
        # Sort prefixes by descending length so PHI matches before HI, BLL before L
        for prefix in sorted(self.parametric_rules.keys(), key=len, reverse=True):
            if clean.startswith(prefix):
                # Verify followed by digit or star
                rem = clean[len(prefix):]
                if not rem or rem[0].isdigit() or rem[0] in ("*", "-", "_"):
                    return self.parametric_rules[prefix]
        return None

    def search_profiles(self, query: str, limit: int = 150) -> List[Dict[str, Any]]:
        """
        Searches profiles by substring.
        """
        q = query.strip().upper().replace(" ", "").replace("X", "*")
        results = []
        for k, v in self.profiles.items():
            k_clean = k.replace(" ", "").replace("X", "*")
            if not q or q in k_clean:
                results.append(v)
                if len(results) >= limit:
                    break
        return results

    def get_all_profile_names(self) -> List[str]:
        """
        Returns sorted list of all available profile names.
        """
        return sorted(list(self.profiles.keys()))

    # --- Material Query APIs ---
    def get_material(self, name: str) -> Optional[MaterialProperties]:
        """
        Retrieves material properties by name or alias from the material catalog.
        """
        return self.material_catalog.get_material(name)

    def search_materials(self, query: str, limit: int = 150) -> List[MaterialProperties]:
        """
        Searches materials by substring.
        """
        return self.material_catalog.search_materials(query, limit)

    def get_all_materials(self) -> List[MaterialProperties]:
        """
        Returns all registered materials.
        """
        return self.material_catalog.get_all_materials()

    # --- Bolt & Gauge Query APIs ---
    def get_available_bolt_diameters(self) -> List[float]:
        """
        Returns sorted list of available bolt diameters (mm).
        """
        dias = self.bolts_data.get("diameters", [])
        if not dias:
            return [12.0, 16.0, 20.0, 22.0, 24.0, 27.0, 30.0, 36.0]
        return dias

    def get_available_bolt_standards(self) -> List[str]:
        """
        Returns available bolt standards / grades.
        """
        stds = self.bolts_data.get("standards", [])
        if not stds:
            return ["6914", "7990", "A325", "A490", "8.8", "10.9", "F1554-36"]
        return stds

    def get_bolt_lengths(self, diameter: float, standard: Optional[str] = None) -> List[float]:
        """
        Returns available lengths for a specific bolt diameter and optional standard.
        """
        bolts = self.bolts_data.get("bolts", [])
        matching_lengths = set()
        for b in bolts:
            if abs(b["diameter"] - diameter) < 0.1:
                if standard is None or str(b.get("standard")) == str(standard):
                    matching_lengths.add(b["length"])

        if not matching_lengths:
            return [float(l) for l in range(30, 160, 10)]

        return sorted(list(matching_lengths))

    def get_standard_gauge_for_leg(self, leg_size: float) -> StdGaugeEntry:
        """
        Returns standard gauge distance from angle heel for the given leg dimension.
        """
        if not self.gauges:
            self.gauges = self.screw_reader.cached_gauges

        if leg_size in self.gauges:
            g = self.gauges[leg_size]
            if isinstance(g, StdGaugeEntry):
                return g
            return StdGaugeEntry(
                leg_size,
                g.get("gauge_single", 0.0),
                g.get("gauge_main", 0.0),
                g.get("gauge_secondary", 0.0),
                g.get("max_bolt_single", 0.0),
                g.get("max_bolt_double", 0.0),
            )

        for s in sorted(self.gauges.keys()):
            if leg_size <= s:
                g = self.gauges[s]
                if isinstance(g, StdGaugeEntry):
                    return g
                return StdGaugeEntry(
                    s,
                    g.get("gauge_single", 0.0),
                    g.get("gauge_main", 0.0),
                    g.get("gauge_secondary", 0.0),
                    g.get("max_bolt_single", 0.0),
                    g.get("max_bolt_double", 0.0),
                )

        s1 = round(leg_size * 0.55, 1)
        return StdGaugeEntry(leg_size, s1, 0.0, 0.0, 20.0, 0.0)

    def get_hole_diameter(self, bolt_diameter: float, hole_type: str = "STANDARD") -> float:
        """
        Calculates finished hole diameter with standard clearance.
        """
        return self.screw_reader.get_standard_hole_diameter(bolt_diameter, hole_type)

    # --- Reinforcement & Mesh Query APIs ---
    def get_rebar(self, size: str, grade: Optional[str] = None) -> Optional[RebarDataEntry]:
        """
        Retrieves rebar specification by size and optional grade.
        """
        return self.rebar_reader.get_rebar(size, grade)

    def get_mesh(self, name: str) -> Optional[MeshDataEntry]:
        """
        Retrieves welded wire fabric mesh specification by designation.
        """
        return self.rebar_reader.get_mesh(name)

    def get_all_rebar_sizes(self) -> List[str]:
        """
        Returns sorted list of available rebar sizes.
        """
        def _sort_key(s: str) -> float:
            clean = "".join(c for c in s if c.isdigit() or c == ".")
            return float(clean) if clean else 999.0
        return sorted(list(self.rebar_reader.by_size.keys()), key=_sort_key)

    def get_all_mesh_names(self) -> List[str]:
        """
        Returns list of available welded wire mesh names.
        """
        return sorted(list(self.rebar_reader.by_mesh_name.keys()))


    # --- Drawing Layout & Sheet Query APIs ---
    def get_drawing_layouts(self) -> Dict[str, TeklaDrawingLayout]:
        """Returns all indexed Tekla drawing layouts (.lay)."""
        if self._drawing_layouts is None:
            self._drawing_layouts = TeklaLayReader.scan_all_environment_layouts()
        return self._drawing_layouts

    def get_drawing_layout(self, layout_name: str) -> Optional[TeklaDrawingLayout]:
        """Retrieves a drawing layout by name (e.g. 'assembly', 'ga', 'cu', 'single')."""
        layouts = self.get_drawing_layouts()
        return layouts.get(layout_name.lower().strip())

    def get_all_drawing_layout_names(self) -> List[str]:
        """Returns sorted list of available drawing layout names."""
        return sorted(list(self.get_drawing_layouts().keys()))

    # --- Parametric Connection Macro Preset APIs ---
    def get_connection_preset(self, macro_number: int, preset_name: str = "standard") -> Dict[str, Any]:
        """Retrieves parametric preset attributes for connection macro (.j* / .m*)."""
        return TeklaPresetReader.load_macro_preset(macro_number, preset_name)

    def get_available_connection_presets(self, macro_number: int) -> List[str]:
        """Returns list of available preset names for given macro number."""
        presets = TeklaPresetReader.scan_presets_for_macro(macro_number)
        return sorted(list(presets.keys()))
