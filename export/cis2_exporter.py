"""
export/cis2_exporter.py

High-performance, pure-Python ISO-10303-21 STEP physical file exporter for CIS/2
(CIMsteel Integration Standards Release 1.1 / STRUCTURAL_FRAME_SCHEMA).
Enables seamless bidirectional interoperability with AISC, CISC, and international
steel fabrication MIS/CAM packages, CNC automated cutting lines, and detailing engines.
"""

from __future__ import annotations
import math
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Tuple, Optional, Union

from core.profile_parser import parse_profile_dimensions


class CIS2Exporter:
    """
    Pure-Python CIS/2 (CIMsteel Integration Standards) STEP Exporter.
    Generates standard ISO-10303-21 compliant files under STRUCTURAL_FRAME_SCHEMA.
    """

    def __init__(self):
        self._lines: List[str] = []
        self._next_id = 1
        self._point_cache: Dict[Tuple[float, float, float], int] = {}
        self._dir_cache: Dict[Tuple[float, float, float], int] = {}
        self._profile_cache: Dict[str, int] = {}
        self._material_cache: Dict[str, int] = {}

    def _id(self) -> int:
        cur = self._next_id
        self._next_id += 1
        return cur

    def _emit(self, entity_str: str) -> int:
        eid = self._id()
        self._lines.append(f"#{eid}={entity_str};")
        return eid

    def _fmt(self, val: float) -> str:
        s = f"{val:.4f}".rstrip("0")
        if s.endswith("."):
            s += "0"
        return s

    def _pt(self, x: float, y: float, z: float) -> int:
        key = (round(x, 4), round(y, 4), round(z, 4))
        if key in self._point_cache:
            return self._point_cache[key]
        eid = self._emit(f"CARTESIAN_POINT('',({self._fmt(key[0])},{self._fmt(key[1])},{self._fmt(key[2])}))")
        self._point_cache[key] = eid
        return eid

    def _dir(self, dx: float, dy: float, dz: float) -> int:
        l = math.sqrt(dx * dx + dy * dy + dz * dz)
        if l > 0:
            dx, dy, dz = dx / l, dy / l, dz / l
        key = (round(dx, 4), round(dy, 4), round(dz, 4))
        if key in self._dir_cache:
            return self._dir_cache[key]
        eid = self._emit(f"DIRECTION('',({self._fmt(key[0])},{self._fmt(key[1])},{self._fmt(key[2])}))")
        self._dir_cache[key] = eid
        return eid

    def _axis2(self, origin_id: int, z_dir_id: int, x_dir_id: int) -> int:
        return self._emit(f"AXIS2_PLACEMENT_3D('',#{origin_id},#{z_dir_id},#{x_dir_id})")

    def _get_or_create_material(self, mat_name: str) -> int:
        mat_name = mat_name.strip() or "A992"
        if mat_name in self._material_cache:
            return self._material_cache[mat_name]
        # Standard steel density 7850 kg/m3, E = 200000 MPa, Fy = 345 MPa
        eid = self._emit(f"MATERIAL('{mat_name}',7850.0,200000.0,345.0)")
        self._material_cache[mat_name] = eid
        return eid

    def _get_or_create_profile(self, prof_name: str) -> int:
        prof_name = prof_name.strip() or "W14X90"
        if prof_name in self._profile_cache:
            return self._profile_cache[prof_name]

        dims = parse_profile_dimensions(prof_name)
        ptype = dims.get("type", "UNKNOWN")

        if ptype == "I":
            d = dims.get("d", 350.0)
            bf = dims.get("bf", 250.0)
            tw = dims.get("tw", 10.0)
            tf = dims.get("tf", 16.0)
            r = 12.0
            eid = self._emit(f"SECTION_PROFILE_I('{prof_name}',{self._fmt(d)},{self._fmt(bf)},{self._fmt(tf)},{self._fmt(tw)},{self._fmt(r)})")
        elif ptype in ("SHS", "RHS"):
            w = dims.get("b", dims.get("side", 200.0))
            h = dims.get("h", dims.get("side", 200.0))
            t = dims.get("t", 10.0)
            eid = self._emit(f"SECTION_PROFILE_RECTANGULAR_HOLLOW('{prof_name}',{self._fmt(w)},{self._fmt(h)},{self._fmt(t)})")
        elif ptype == "CHS":
            od = dims.get("od", 219.1)
            t = dims.get("t", 8.2)
            eid = self._emit(f"SECTION_PROFILE_CIRCULAR_HOLLOW('{prof_name}',{self._fmt(od)},{self._fmt(t)})")
        elif ptype == "PL":
            t = dims.get("t", 20.0)
            w = dims.get("w", 300.0)
            eid = self._emit(f"SECTION_PROFILE_PLATE('{prof_name}',{self._fmt(t)},{self._fmt(w)})")
        elif ptype == "L":
            a = dims.get("a", 100.0)
            b = dims.get("b", 100.0)
            t = dims.get("t", 10.0)
            eid = self._emit(f"SECTION_PROFILE_ANGLE('{prof_name}',{self._fmt(a)},{self._fmt(b)},{self._fmt(t)})")
        elif ptype == "C":
            d = dims.get("d", 200.0)
            bf = dims.get("bf", 75.0)
            tw = dims.get("tw", 8.0)
            tf = dims.get("tf", 11.5)
            eid = self._emit(f"SECTION_PROFILE_CHANNEL('{prof_name}',{self._fmt(d)},{self._fmt(bf)},{self._fmt(tf)},{self._fmt(tw)})")
        else:
            eid = self._emit(f"SECTION_PROFILE('{prof_name}','GENERIC',200.0,200.0)")

        self._profile_cache[prof_name] = eid
        return eid

    def _normalize_elements(self, raw_elements: Any) -> List[Dict[str, Any]]:
        norm = []
        if isinstance(raw_elements, dict):
            raw_elements = raw_elements.get("elements", raw_elements.get("objects", raw_elements.get("StructuralObjects", [])))

        for elem in raw_elements:
            if isinstance(elem, dict):
                norm.append(elem)
                continue

            etype = getattr(elem, "element_type", None)
            type_str = str(etype.value if hasattr(etype, "value") else etype or "BEAM").upper()

            sp = getattr(elem, "start_point", None)
            ep = getattr(elem, "end_point", None)
            sp_t = sp.to_tuple() if hasattr(sp, "to_tuple") else (sp or (0.0, 0.0, 0.0))
            ep_t = ep.to_tuple() if hasattr(ep, "to_tuple") else (ep or (0.0, 0.0, 4000.0 if "COLUMN" in type_str else 6000.0))

            parent_assy = getattr(elem, "get_assembly", lambda: None)()
            assy_mark = parent_assy.get_assembly_mark() if parent_assy and hasattr(parent_assy, "get_assembly_mark") else ""
            part_mark = getattr(elem, "get_part_mark", lambda: "")() or getattr(elem, "name", "")

            norm.append({
                "id": getattr(elem, "id", 0),
                "name": getattr(elem, "name", type_str),
                "type": type_str,
                "profile": getattr(elem, "profile_string", "W14X90") or "W14X90",
                "material": getattr(elem, "material_string", "A992") or "A992",
                "start_point": sp_t,
                "end_point": ep_t,
                "part_mark": part_mark,
                "assembly_number": assy_mark,
                "phase": getattr(elem, "phase", 1),
            })
        return norm

    def export_cis2(
        self,
        elements: Any,
        file_path: Optional[str] = None,
        model_name: str = "NexTructures CIS2 Frame",
        author: str = "NexTructures Engineer",
        organization: str = "K2 OpenBIM",
    ) -> str:
        """
        Generate ISO-10303-21 CIS/2 STEP string and optionally write to file.
        """
        self._lines.clear()
        self._next_id = 1
        self._point_cache.clear()
        self._dir_cache.clear()
        self._profile_cache.clear()
        self._material_cache.clear()

        norm_elements = self._normalize_elements(elements)

        # Coordinate System & World
        pt_zero = self._pt(0.0, 0.0, 0.0)
        dir_z = self._dir(0.0, 0.0, 1.0)
        dir_x = self._dir(1.0, 0.0, 0.0)
        world_axis = self._axis2(pt_zero, dir_z, dir_x)

        located_parts: List[int] = []
        assembly_map: Dict[str, List[int]] = {}

        for idx, elem in enumerate(norm_elements):
            ename = elem.get("name", f"PART_{idx+1}")
            etype = str(elem.get("type", "BEAM")).upper()
            prof_name = elem.get("profile", "W14X90")
            mat_name = elem.get("material", "A992")
            assy_num = elem.get("assembly_number", "") or "A1"
            part_mark = elem.get("part_mark", f"p{idx+1}")

            sp = elem.get("start_point", (0.0, 0.0, 0.0))
            ep = elem.get("end_point", (0.0, 0.0, 4000.0 if "COLUMN" in etype else 6000.0))

            vx, vy, vz = ep[0] - sp[0], ep[1] - sp[1], ep[2] - sp[2]
            length = math.sqrt(vx * vx + vy * vy + vz * vz)
            if length < 1.0:
                length = 6000.0
                vz = 1.0

            dir_extr = self._dir(vx, vy, vz)
            if abs(vz / length) > 0.99:
                dir_loc_x = self._dir(1.0, 0.0, 0.0)
            else:
                perp_y = (0.0, 0.0, 1.0)
                px = perp_y[1] * vz - perp_y[2] * vy
                py = perp_y[2] * vx - perp_y[0] * vz
                pz = perp_y[0] * vy - perp_y[1] * vx
                dir_loc_x = self._dir(px, py, pz)

            pt_origin = self._pt(sp[0], sp[1], sp[2])
            placement = self._axis2(pt_origin, dir_extr, dir_loc_x)

            prof_id = self._get_or_create_profile(prof_name)
            mat_id = self._get_or_create_material(mat_name)

            design_part = self._emit(f"DESIGN_PART('{part_mark}','{etype}',#{prof_id},#{mat_id},{self._fmt(length)})")
            loc_part = self._emit(f"LOCATED_PART('{ename}',#{design_part},#{placement})")
            located_parts.append(loc_part)

            if assy_num not in assembly_map:
                assembly_map[assy_num] = []
            assembly_map[assy_num].append(loc_part)

        # Assemblies
        assemblies = []
        for assy_mark, parts in assembly_map.items():
            parts_refs = ",".join(f"#{p}" for p in parts)
            assy_id = self._emit(f"ASSEMBLY('{assy_mark}','STANDARD_ASSEMBLY',({parts_refs}))")
            assemblies.append(assy_id)

        # Structural Frame Root
        assy_refs = ",".join(f"#{a}" for a in assemblies)
        frame_id = self._emit(f"STRUCTURAL_FRAME('{model_name}',({assy_refs}))")

        now_str = datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
        header = [
            "ISO-10303-21;",
            "HEADER;",
            "FILE_DESCRIPTION(('CIMsteel Integration Standards (CIS/2) Release 1.1','LPM / Design and Manufacturing'),'2;1');",
            f"FILE_NAME('{model_name}.stp','{now_str}',('{author}'),('{organization}'),'NexTructures CIS/2 Detailing Exporter','AISC CIS/2 Detailing Standard','');",
            "FILE_SCHEMA(('STRUCTURAL_FRAME_SCHEMA'));",
            "ENDSEC;",
            "DATA;",
        ]

        footer = [
            "ENDSEC;",
            "END-ISO-10303-21;",
        ]

        full_content = "\n".join(header + self._lines + footer) + "\n"

        if file_path:
            p = Path(file_path)
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(full_content, encoding="utf-8")

        return full_content

    export_to_file = export_cis2

    def export_to_string(self, elements: Any, **kwargs) -> str:
        return self.export_cis2(elements, file_path=None, **kwargs)
