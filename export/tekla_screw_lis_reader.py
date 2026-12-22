"""
tekla_screw_lis_reader.py

Tekla Structures Native Bolt & Screw Database (*.lis, *.txt) Parser.
Reads and parses Tekla Structures screwdb.lis bolt catalog and std_gauges.txt gauge files.
Provides:
- Complete bolt records with diameter, length, grade/DIN standard, head dimensions, nut/washer thicknesses, and weights.
- Standard cross-flange hole gauge spacing for profiles and angles.
- AISC / EN 1090 standard hole clearance and tolerance calculations.
"""

from __future__ import annotations
from core.paths import ws_path
import os
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple


class BoltEntry(dict):
    """
    Bolt entry supporting both dict and attribute access (.diameter, .length, .standard, etc.).
    """
    def __getattr__(self, name: str) -> Any:
        try:
            return self[name]
        except KeyError:
            raise AttributeError(f"'BoltEntry' object has no attribute '{name}'")

    def __setattr__(self, name: str, value: Any) -> None:
        self[name] = value


class StdGaugeEntry(float):
    """
    Standard gauge entry supporting float usage, 5-tuple unpacking,
    attribute access (.s1, .s2, .s3, .b1, .b2), and dict-like access.
    """
    def __new__(cls, side: float, s1: float, s2: float = 0.0, s3: float = 0.0, b1: float = 0.0, b2: float = 0.0):
        obj = super().__new__(cls, s1)
        obj.side = side
        obj.s1 = s1
        obj.s2 = s2
        obj.s3 = s3
        obj.b1 = b1
        obj.b2 = b2
        obj.gauge_single = s1
        obj.gauge_main = s2
        obj.gauge_secondary = s3
        obj.max_bolt_single = b1
        obj.max_bolt_double = b2
        return obj

    def __iter__(self):
        return iter((self.s1, self.s2, self.s3, self.b1, self.b2))

    def __getitem__(self, item):
        if isinstance(item, str):
            if hasattr(self, item):
                return getattr(self, item)
            raise KeyError(item)
        return (self.s1, self.s2, self.s3, self.b1, self.b2)[item]

    def get(self, key: str, default: Any = None) -> Any:
        return getattr(self, key, default)


class BoltCatalogResult(list):
    """
    Result container that acts as both a list of BoltEntry items and
    a dict-like object with metadata keys ('bolts', 'diameters', 'standards', etc.).
    """
    def __init__(self, bolts: List[BoltEntry], diameters: List[float], standards: List[str], by_diameter: Dict[float, List[BoltEntry]], source_file: str):
        super().__init__(bolts)
        self.bolts = bolts
        self.diameters = diameters
        self.standards = standards
        self.by_diameter = by_diameter
        self.source_file = source_file
        self.total_count = len(bolts)

    def get(self, key: str, default: Any = None) -> Any:
        mapping = {
            "bolts": self.bolts,
            "diameters": self.diameters,
            "standards": self.standards,
            "by_diameter": self.by_diameter,
            "source_file": self.source_file,
            "total_count": self.total_count
        }
        return mapping.get(key, default)

    def __getitem__(self, item):
        if isinstance(item, str):
            res = self.get(item)
            if res is None:
                raise KeyError(item)
            return res
        return super().__getitem__(item)


class TeklaScrewLisReader:
    """
    Parses native Tekla Structures screw databases (screwdb.lis) and gauge tables (std_gauges.txt).
    """

    def __init__(self) -> None:
        self.cached_bolts: List[BoltEntry] = []
        self.cached_gauges: Dict[float, StdGaugeEntry] = {}

    @classmethod
    def parse_screwdb_file(cls, file_path: str) -> BoltCatalogResult:
        """
        Parses a native Tekla screwdb.lis file.
        CSV format under STARTLIST:
        name,diameter,length,DIN,type,weigth,p1,p2,p3,p4,p5,p6
        """
        p = Path(file_path)
        if not p.exists() or not p.is_file():
            return BoltCatalogResult([], [], [], {}, "")

        try:
            content = p.read_text(encoding="latin-1", errors="ignore")
        except Exception:
            return BoltCatalogResult([], [], [], {}, "")

        lines = content.splitlines()
        start_idx = 0
        for i, line in enumerate(lines):
            if "STARTLIST" in line.upper():
                start_idx = i + 1
                break

        bolts: List[BoltEntry] = []
        diameters_set = set()
        standards_set = set()

        for line in lines[start_idx:]:
            line = line.strip()
            if not line or line.startswith("#") or line.startswith("//"):
                continue

            parts = [part.strip() for part in line.split(",")]
            if len(parts) < 6:
                continue

            name = parts[0]
            try:
                dia = float(parts[1])
                length = float(parts[2])
                std = str(parts[3]).strip()
                btype = int(parts[4])
                weight = float(parts[5])

                # Optional geometry parameters: p1=head_height, p2=head_width, p5=washer_thick, p6=nut_height
                p1 = float(parts[6]) if len(parts) > 6 else 0.0
                p2 = float(parts[7]) if len(parts) > 7 else 0.0
                p3 = float(parts[8]) if len(parts) > 8 else 0.0
                p4 = float(parts[9]) if len(parts) > 9 else 0.0
                p5 = float(parts[10]) if len(parts) > 10 else 0.0
                p6 = float(parts[11]) if len(parts) > 11 else 0.0
            except ValueError:
                continue

            diameters_set.add(dia)
            standards_set.add(std)

            bolt_entry = BoltEntry({
                "name": name,
                "diameter": dia,
                "length": length,
                "standard": std,
                "din_standard": std,
                "type": btype,
                "weight": weight,
                "head_height": p1,
                "head_width": p2,
                "washer_thickness": p5,
                "nut_height": p6,
            })
            bolts.append(bolt_entry)

        sorted_diameters = sorted(list(diameters_set))
        sorted_standards = sorted(list(standards_set))

        # Index by diameter and standard
        by_diameter: Dict[float, List[BoltEntry]] = {}
        for b in bolts:
            d = b["diameter"]
            if d not in by_diameter:
                by_diameter[d] = []
            by_diameter[d].append(b)

        result = BoltCatalogResult(bolts, sorted_diameters, sorted_standards, by_diameter, p.name)
        return result

    @classmethod
    def parse_std_gauges_file(cls, file_path: str) -> Dict[float, StdGaugeEntry]:
        """
        Parses Tekla std_gauges.txt:
        sid S1 S2 S3 B1 B2
        sid = angle side (mm)
        S1 = back mark (gauge) from angle heel
        S2 = main back mark from heel (two gauges)
        S3 = secondary back mark from main
        B1 = max bolt diameter for single gauge
        B2 = max bolt diameter for two gauges
        """
        p = Path(file_path)
        if not p.exists() or not p.is_file():
            return {}

        try:
            content = p.read_text(encoding="latin-1", errors="ignore")
        except Exception:
            return {}

        gauges: Dict[float, StdGaugeEntry] = {}
        for line in content.splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "sid" in line or "file:" in line:
                continue
            parts = line.split()
            if len(parts) < 2:
                continue
            try:
                sid = float(parts[0])
                s1 = float(parts[1])
                s2 = float(parts[2]) if len(parts) > 2 else 0.0
                s3 = float(parts[3]) if len(parts) > 3 else 0.0
                b1 = float(parts[4]) if len(parts) > 4 else 0.0
                b2 = float(parts[5]) if len(parts) > 5 else 0.0

                gauges[sid] = StdGaugeEntry(sid, s1, s2, s3, b1, b2)
            except ValueError:
                continue

        return gauges

    @classmethod
    def calculate_hole_diameter(cls, diameter: float, hole_type: str = "STANDARD") -> float:
        """
        Calculates finished hole diameter with standard clearance per AISC Table J3.3 and EN 1090-2.
        """
        return cls.get_standard_hole_diameter(diameter, hole_type)

    @classmethod
    def calculate_slotted_hole_dimensions(
        cls,
        bolt_diameter: float,
        slot_length_extra: float = 8.0,
        hole_type: str = "SLOTTED"
    ) -> Tuple[float, float]:
        """
        Calculates slotted hole (width, length) in mm.
        """
        width = cls.get_standard_hole_diameter(bolt_diameter, "STANDARD")
        length = width + slot_length_extra
        return (width, length)

    @staticmethod
    def get_standard_hole_clearance(diameter: float, hole_type: str = "STANDARD") -> float:
        """
        Calculates standard hole clearance/tolerance according to AISC Table J3.3 and EN 1090-2:
        - Standard Hole:
          * d <= 12mm: +1.0mm
          * 14mm <= d <= 24mm: +2.0mm
          * d >= 27mm: +3.0mm
        - Oversized Hole:
          * d <= 20mm: +4.0mm
          * 22mm <= d <= 24mm: +6.0mm
          * d >= 27mm: +8.0mm
        """
        ht = hole_type.upper()
        if ht == "OVERSIZED":
            if diameter <= 20.0:
                return 4.0
            elif diameter <= 24.0:
                return 6.0
            else:
                return 8.0
        elif ht == "SHORT_SLOT":
            if diameter <= 20.0:
                return 4.0
            elif diameter <= 24.0:
                return 6.0
            else:
                return 8.0
        else:
            # Standard Hole
            if diameter <= 12.0:
                return 1.0
            elif diameter <= 24.0:
                return 2.0
            else:
                return 3.0

    @classmethod
    def get_standard_hole_diameter(cls, bolt_diameter: float, hole_type: str = "STANDARD") -> float:
        """
        Returns the drilled/punched hole diameter for the given bolt size.
        """
        clearance = cls.get_standard_hole_clearance(bolt_diameter, hole_type)
        return bolt_diameter + clearance

    def find_and_load_environment_screws(self, extra_paths: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        Locates and parses screwdb.lis and std_gauges.txt from standard Tekla environments.
        """
        search_dirs = [
            str(ws_path(r"2022.0/Environments/default/General/Shared/Profil")),
            str(ws_path(r"2022.0/Environments/common/system")),
            r"C:\TeklaStructures\2022.0\Environments\default\General\Shared\Profil",
            r"C:\TeklaStructures\2022.0\Environments\common\system",
        ]
        if extra_paths:
            search_dirs.extend(extra_paths)

        found_result: Optional[BoltCatalogResult] = None
        for d in search_dirs:
            if not os.path.exists(d):
                continue
            screw_file = Path(d) / "screwdb.lis"
            if screw_file.exists() and not found_result:
                found_result = self.parse_screwdb_file(str(screw_file))
                self.cached_bolts = list(found_result)

            gauge_file = Path(d) / "std_gauges.txt"
            if gauge_file.exists():
                parsed_gauges = self.parse_std_gauges_file(str(gauge_file))
                self.cached_gauges.update(parsed_gauges)

        return found_result or BoltCatalogResult([], [], [], {}, "")
