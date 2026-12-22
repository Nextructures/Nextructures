"""
export/ifc_model_exporter.py

High-performance, pure-Python ISO-10303-21 STEP physical file generator for IFC 2x3 and IFC4.
Provides zero-dependency openBIM model export for structural steel and concrete elements,
complete spatial containment hierarchies, 3D extruded and faceted Brep solids, assemblies,
materials, and comprehensive Tekla User-Defined Attributes (UDAs) and standard Property Sets.
"""

from __future__ import annotations
import math
import uuid
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Tuple, Optional, Union

from core.profile_parser import parse_profile_dimensions

IFC_BASE64_CHARS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz_$"


def compress_guid(uuid_obj: Optional[Union[uuid.UUID, str, int]] = None) -> str:
    """Generate or convert a UUID into a buildingSMART-compliant 22-character IFC base64 GUID."""
    if uuid_obj is None:
        num = uuid.uuid4().int
    elif isinstance(uuid_obj, uuid.UUID):
        num = uuid_obj.int
    elif isinstance(uuid_obj, str):
        try:
            num = uuid.UUID(uuid_obj).int
        except Exception:
            num = uuid.uuid5(uuid.NAMESPACE_DNS, uuid_obj).int
    elif isinstance(uuid_obj, int):
        num = uuid_obj
    else:
        num = uuid.uuid4().int

    chars = []
    for _ in range(22):
        chars.append(IFC_BASE64_CHARS[num & 0x3F])
        num >>= 6
    return "".join(reversed(chars))


class IfcModelExporter:
    """
    Zero-dependency pure-Python ISO-10303-21 STEP Exporter for IFC 2x3 and IFC4.
    Supports Beams, Columns, Plates, Members, Footings, Slabs, Assemblies, Property Sets, and Materials.
    """

    def __init__(self, schema: str = "IFC2X3"):
        self.schema = schema.upper()
        if "4X3" in self.schema:
            self.schema = "IFC4X3"
        elif "4" in self.schema:
            self.schema = "IFC4"
        else:
            self.schema = "IFC2X3"

        self._lines: List[str] = []
        self._next_id = 1
        self._point_cache: Dict[Tuple[float, float, float], int] = {}
        self._direction_cache: Dict[Tuple[float, float, float], int] = {}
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

    def _fmt_float(self, val: float) -> str:
        s = f"{val:.4f}".rstrip("0")
        if s.endswith("."):
            s += "0"
        return s

    def _pt(self, x: float, y: float, z: float) -> int:
        key = (round(x, 4), round(y, 4), round(z, 4))
        if key in self._point_cache:
            return self._point_cache[key]
        sx = self._fmt_float(key[0])
        sy = self._fmt_float(key[1])
        sz = self._fmt_float(key[2])
        eid = self._emit(f"IFCCARTESIANPOINT(({sx},{sy},{sz}))")
        self._point_cache[key] = eid
        return eid

    def _dir(self, dx: float, dy: float, dz: float) -> int:
        l = math.sqrt(dx * dx + dy * dy + dz * dz)
        if l > 0:
            dx, dy, dz = dx / l, dy / l, dz / l
        key = (round(dx, 4), round(dy, 4), round(dz, 4))
        if key in self._direction_cache:
            return self._direction_cache[key]
        sx = self._fmt_float(key[0])
        sy = self._fmt_float(key[1])
        sz = self._fmt_float(key[2])
        eid = self._emit(f"IFCDIRECTION(({sx},{sy},{sz}))")
        self._direction_cache[key] = eid
        return eid

    def _axis2(self, origin_id: int, z_dir_id: int, x_dir_id: int) -> int:
        return self._emit(f"IFCAXIS2PLACEMENT3D(#{origin_id},#{z_dir_id},#{x_dir_id})")

    def _local_placement(self, axis2_id: int, parent_placement_id: Optional[int] = None) -> int:
        parent_ref = f"#{parent_placement_id}" if parent_placement_id else "$"
        return self._emit(f"IFCLOCALPLACEMENT({parent_ref},#{axis2_id})")

    def _get_or_create_profile(self, profile_name: str) -> int:
        clean_name = profile_name.strip()
        if clean_name in self._profile_cache:
            return self._profile_cache[clean_name]

        dims = parse_profile_dimensions(clean_name)
        pt_origin = self._pt(0.0, 0.0, 0.0)
        dir_z = self._dir(0.0, 0.0, 1.0)
        dir_x = self._dir(1.0, 0.0, 0.0)
        axis2 = self._axis2(pt_origin, dir_z, dir_x)

        ptype = dims.get("type", "UNKNOWN")
        if ptype == "I":
            bf = dims.get("bf", 200.0)
            d = dims.get("d", 300.0)
            tw = dims.get("tw", 8.0)
            tf = dims.get("tf", 12.0)
            r = 0.0
            eid = self._emit(
                f"IFCISHAPEPROFILEDEF(.AREA.,'{clean_name}',#{axis2},"
                f"{self._fmt_float(bf)},{self._fmt_float(d)},{self._fmt_float(tw)},{self._fmt_float(tf)},{self._fmt_float(r)})"
            )
        elif ptype in ("SHS", "RHS"):
            w = dims.get("b", dims.get("side", 150.0))
            h = dims.get("h", dims.get("side", 150.0))
            t = dims.get("t", 8.0)
            if self.schema == "IFC2X3":
                eid = self._emit(f"IFCRECTANGLEPROFILEDEF(.AREA.,'{clean_name}',#{axis2},{self._fmt_float(w)},{self._fmt_float(h)})")
            else:
                eid = self._emit(f"IFCRECTANGLEHOLLOWPROFILEDEF(.AREA.,'{clean_name}',#{axis2},{self._fmt_float(w)},{self._fmt_float(h)},{self._fmt_float(t)},0.0,0.0)")
        elif ptype == "CHS":
            od = dims.get("od", 168.3)
            t = dims.get("t", 7.1)
            eid = self._emit(f"IFCCIRCLEHOLLOWPROFILEDEF(.AREA.,'{clean_name}',#{axis2},{self._fmt_float(od / 2.0)},{self._fmt_float(t)})")
        elif ptype == "C":
            d = dims.get("d", 200.0)
            bf = dims.get("bf", 75.0)
            tf = dims.get("tf", 11.5)
            tw = dims.get("tw", 8.5)
            eid = self._emit(f"IFCCSHAPEPROFILEDEF(.AREA.,'{clean_name}',#{axis2},{self._fmt_float(d)},{self._fmt_float(bf)},{self._fmt_float(tw)},{self._fmt_float(tf)},0.0)")
        else:
            w = dims.get("w", dims.get("bf", 150.0))
            h = dims.get("t", dims.get("d", 20.0))
            eid = self._emit(f"IFCRECTANGLEPROFILEDEF(.AREA.,'{clean_name}',#{axis2},{self._fmt_float(w)},{self._fmt_float(h)})")

        self._profile_cache[clean_name] = eid
        return eid

    def _get_or_create_material(self, material_name: str) -> int:
        mat = material_name.strip() or "S355JR"
        if mat in self._material_cache:
            return self._material_cache[mat]
        eid = self._emit(f"IFCMATERIAL('{mat}')")
        self._material_cache[mat] = eid
        return eid

    def _create_swept_solid(self, profile_id: int, length: float) -> int:
        pt_origin = self._pt(0.0, 0.0, 0.0)
        dir_z = self._dir(0.0, 0.0, 1.0)
        dir_x = self._dir(1.0, 0.0, 0.0)
        axis2 = self._axis2(pt_origin, dir_z, dir_x)
        extrude_dir = self._dir(0.0, 0.0, 1.0)
        return self._emit(f"IFCEXTRUDEDAREASOLID(#{profile_id},#{axis2},#{extrude_dir},{self._fmt_float(length)})")

    def _create_faceted_brep(self, contour_pts: List[Tuple[float, float, float]], thickness: float = 20.0) -> int:
        if len(contour_pts) < 3:
            contour_pts = [(0.0, 0.0, 0.0), (300.0, 0.0, 0.0), (300.0, 300.0, 0.0), (0.0, 300.0, 0.0)]

        n = len(contour_pts)
        bot_pids = [self._pt(p[0], p[1], p[2]) for p in contour_pts]
        top_pids = [self._pt(p[0], p[1], p[2] + thickness) for p in contour_pts]

        faces = []

        # Bottom Face
        bot_loop = self._emit(f"IFCPOLYLOOP(({','.join('#' + str(i) for i in reversed(bot_pids))}))")
        bot_bound = self._emit(f"IFCFACEOUTERBOUND(#{bot_loop},.T.)")
        faces.append(self._emit(f"IFCFACE((#{bot_bound}))"))

        # Top Face
        top_loop = self._emit(f"IFCPOLYLOOP(({','.join('#' + str(i) for i in top_pids)}))")
        top_bound = self._emit(f"IFCFACEOUTERBOUND(#{top_loop},.T.)")
        faces.append(self._emit(f"IFCFACE((#{top_bound}))"))

        # Side Faces
        for i in range(n):
            next_i = (i + 1) % n
            side_pts = [bot_pids[i], bot_pids[next_i], top_pids[next_i], top_pids[i]]
            s_loop = self._emit(f"IFCPOLYLOOP(({','.join('#' + str(p) for p in side_pts)}))")
            s_bound = self._emit(f"IFCFACEOUTERBOUND(#{s_loop},.T.)")
            faces.append(self._emit(f"IFCFACE((#{s_bound}))"))

        shell = self._emit(f"IFCCLOSEDSHELL(({','.join('#' + str(f) for f in faces)}))")
        return self._emit(f"IFCFACETEDBREP(#{shell})")

    def _normalize_elements(self, raw_elements: Any) -> List[Dict[str, Any]]:
        norm = []
        if isinstance(raw_elements, dict):
            base_list = list(raw_elements.get("elements") or raw_elements.get("objects") or raw_elements.get("StructuralObjects", []))
            for b in raw_elements.get("bolts", []):
                if isinstance(b, dict):
                    p1 = b.get("first_pos") or (0.0, 0.0, 0.0)
                    p2 = b.get("second_pos") or (p1[0], p1[1], p1[2] + 50.0)
                    base_list.append({
                        "id": b.get("id"),
                        "type": "BOLT",
                        "name": b.get("name", "BOLT"),
                        "profile": f"M{int(float(b.get('bolt_size', 20.0)))}",
                        "material": b.get("bolt_standard", "8.8X"),
                        "start_point": p1,
                        "end_point": p2,
                        "assembly_number": b.get("assembly_mark", "")
                    })
            for w in raw_elements.get("welds", []):
                if isinstance(w, dict):
                    pos = w.get("position") or (0.0, 0.0, 0.0)
                    base_list.append({
                        "id": w.get("id"),
                        "type": "WELD",
                        "name": w.get("name", "WELD"),
                        "profile": f"WELD_{int(float(w.get('size', 6.0)))}mm",
                        "material": "E70XX",
                        "start_point": pos,
                        "end_point": (pos[0], pos[1], pos[2] + 20.0),
                        "assembly_number": w.get("assembly_mark", "")
                    })
            raw_elements = base_list

        for elem in raw_elements:
            if isinstance(elem, dict):
                e_copy = dict(elem)
                asm = str(e_copy.get("assembly_mark") or e_copy.get("assembly_number") or "").strip()
                e_copy["assembly_number"] = asm
                norm.append(e_copy)
                continue

            # Check if StructuralElement object
            etype = getattr(elem, "element_type", None)
            type_str = str(etype.value if hasattr(etype, "value") else etype or "BEAM").upper()

            sp = getattr(elem, "start_point", None)
            ep = getattr(elem, "end_point", None)
            cpts = getattr(elem, "contour_points", None)

            sp_t = sp.to_tuple() if hasattr(sp, "to_tuple") else (sp or (0.0, 0.0, 0.0))
            ep_t = ep.to_tuple() if hasattr(ep, "to_tuple") else (ep or (0.0, 0.0, 4000.0 if "COLUMN" in type_str else 6000.0))
            cpts_t = [p.to_tuple() if hasattr(p, "to_tuple") else p for p in cpts] if cpts else []

            parent_assy = getattr(elem, "get_assembly", lambda: None)()
            assy_mark = parent_assy.get_assembly_mark() if parent_assy and hasattr(parent_assy, "get_assembly_mark") else ""

            part_mark = getattr(elem, "get_part_mark", lambda: "")() or getattr(elem, "name", "")
            d = {
                "id": getattr(elem, "id", 0),
                "guid": getattr(elem, "guid", str(uuid.uuid4())),
                "name": getattr(elem, "name", type_str),
                "type": type_str,
                "profile": getattr(elem, "profile_string", "HEA300") or "HEA300",
                "material": getattr(elem, "material_string", "S355JR") or "S355JR",
                "start_point": sp_t,
                "end_point": ep_t,
                "contour_points": cpts_t,
                "part_mark": part_mark,
                "assembly_number": assy_mark,
                "phase": getattr(elem, "phase", 1),
                "class": getattr(elem, "class_attr", "1"),
            }
            norm.append(d)
        return norm

    def export_model(
        self,
        elements: Any,
        file_path: Optional[str] = None,
        schema: Optional[str] = None,
        project_name: str = "OpenBIM Project",
        site_name: str = "Default Site",
        building_name: str = "Default Building",
        storey_name: str = "Level 0",
        storey_elevation: float = 0.0,
        include_psets: bool = True,
        include_udas: bool = True,
    ) -> str:
        """
        Generate full ISO-10303-21 STEP physical file string and optionally save to file.
        """
        if schema:
            self.schema = "IFC4" if "4" in schema.upper() else "IFC2X3"

        self._lines.clear()
        self._next_id = 1
        self._point_cache.clear()
        self._direction_cache.clear()
        self._profile_cache.clear()
        self._material_cache.clear()

        norm_elements = self._normalize_elements(elements)

        # 1. System Context & Units
        p_zero = self._pt(0.0, 0.0, 0.0)
        d_z = self._dir(0.0, 0.0, 1.0)
        d_x = self._dir(1.0, 0.0, 0.0)
        world_axis2 = self._axis2(p_zero, d_z, d_x)

        u_len = self._emit("IFCSIUNIT(*,.LENGTHUNIT.,.MILLI.,.METRE.)")
        u_area = self._emit("IFCSIUNIT(*,.AREAUNIT.,$,.SQUARE_METRE.)")
        u_vol = self._emit("IFCSIUNIT(*,.VOLUMEUNIT.,$,.CUBIC_METRE.)")
        u_ang = self._emit("IFCSIUNIT(*,.PLANEANGLEUNIT.,$,.RADIAN.)")
        unit_assignment = self._emit(f"IFCUNITASSIGNMENT((#{u_len},#{u_area},#{u_vol},#{u_ang}))")

        rep_context = self._emit(
            f"IFCGEOMETRICREPRESENTATIONCONTEXT($,'Model',3,1.E-05,#{world_axis2},$)"
        )
        body_context = self._emit(
            f"IFCGEOMETRICREPRESENTATIONSUBCONTEXT('Body','Model',*,*,*,*,#{rep_context},$,.MODEL_VIEW.,$)"
        )

        # 2. Owner History
        person = self._emit("IFCPERSON($,'OpenBIM','Engineer',$,$,$,$,$)")
        org = self._emit("IFCORGANIZATION($,'K2 OpenBIM','Structural Solutions',$,$)")
        person_org = self._emit(f"IFCPERSONANDORGANIZATION(#{person},#{org},$)")
        app = self._emit(f"IFCAPPLICATION(#{org},'2026.1','NexTructures OpenBIM Engine','NexTructures')")
        now_ts = int(datetime.now().timestamp())
        owner_history = self._emit(
            f"IFCOWNERHISTORY(#{person_org},#{app},$,.READWRITE.,$,$,$,{now_ts})"
        )

        # 3. Spatial Structure
        project_guid = compress_guid("project_seed")
        project_id = self._emit(
            f"IFCPROJECT('{project_guid}',#{owner_history},'{project_name}',$,$,$,$,(#{rep_context}),#{unit_assignment})"
        )

        site_placement = self._local_placement(world_axis2, None)
        site_guid = compress_guid("site_seed")
        site_id = self._emit(
            f"IFCSITE('{site_guid}',#{owner_history},'{site_name}',$,'ELEMENT',#{site_placement},$,$,.ELEMENT.,$,$,{self._fmt_float(storey_elevation)},$,$)"
        )
        self._emit(f"IFCRELAGGREGATES('{compress_guid()}',#{owner_history},'Project Container',$,#{project_id},(#{site_id}))")

        bld_placement = self._local_placement(world_axis2, site_placement)
        bld_guid = compress_guid("bld_seed")
        bld_id = self._emit(
            f"IFCBUILDING('{bld_guid}',#{owner_history},'{building_name}',$,'ELEMENT',#{bld_placement},$,$,.ELEMENT.,$,{self._fmt_float(storey_elevation)},$)"
        )
        self._emit(f"IFCRELAGGREGATES('{compress_guid()}',#{owner_history},'Site Container',$,#{site_id},(#{bld_id}))")

        storey_origin = self._pt(0.0, 0.0, storey_elevation)
        storey_axis2 = self._axis2(storey_origin, d_z, d_x)
        storey_placement = self._local_placement(storey_axis2, bld_placement)
        storey_guid = compress_guid("storey_seed")
        storey_id = self._emit(
            f"IFCBUILDINGSTOREY('{storey_guid}',#{owner_history},'{storey_name}',$,'ELEMENT',#{storey_placement},$,$,.ELEMENT.,{self._fmt_float(storey_elevation)})"
        )
        self._emit(f"IFCRELAGGREGATES('{compress_guid()}',#{owner_history},'Building Container',$,#{bld_id},(#{storey_id}))")

        # 4. Elements & Assemblies
        product_ids = []
        assembly_map: Dict[str, List[int]] = {}
        element_step_map: Dict[int, int] = {}  # elem_index -> step_id

        for idx, elem in enumerate(norm_elements):
            etype = str(elem.get("type", "BEAM")).upper()
            ename = elem.get("name", f"Element_{idx+1}")
            prof_name = elem.get("profile", "HEA300")
            mat_name = elem.get("material", "S355JR")
            eguid = compress_guid(elem.get("guid", str(uuid.uuid4())))
            assy_num = elem.get("assembly_number", "")

            # Geometry & Placement
            sp = elem.get("start_point", (0.0, 0.0, 0.0))
            ep = elem.get("end_point", (0.0, 0.0, 4000.0 if "COLUMN" in etype else 6000.0))
            cpts = elem.get("contour_points", [])

            vx, vy, vz = ep[0] - sp[0], ep[1] - sp[1], ep[2] - sp[2]
            length = math.sqrt(vx * vx + vy * vy + vz * vz)
            if length < 1.0:
                length = 6000.0
                vz = 1.0

            dir_extrude = self._dir(vx, vy, vz)
            if abs(vz / length) > 0.99:
                dir_local_x = self._dir(1.0, 0.0, 0.0)
            else:
                perp_y = (0.0, 0.0, 1.0)
                px = perp_y[1] * vz - perp_y[2] * vy
                py = perp_y[2] * vx - perp_y[0] * vz
                pz = perp_y[0] * vy - perp_y[1] * vx
                dir_local_x = self._dir(px, py, pz)

            pt_elem_origin = self._pt(sp[0], sp[1], sp[2])
            elem_axis2 = self._axis2(pt_elem_origin, dir_extrude, dir_local_x)
            elem_placement = self._local_placement(elem_axis2, storey_placement)

            if "PLATE" in etype and cpts and len(cpts) >= 3:
                brep_id = self._create_faceted_brep(cpts, thickness=20.0)
                shape_rep = self._emit(f"IFCSHAPEREPRESENTATION(#{body_context},'Body','Brep',(#{brep_id}))")
            else:
                prof_id = self._get_or_create_profile(prof_name)
                solid_id = self._create_swept_solid(prof_id, length)
                shape_rep = self._emit(f"IFCSHAPEREPRESENTATION(#{body_context},'Body','SweptSolid',(#{solid_id}))")

            prod_shape = self._emit(f"IFCPRODUCTDEFINITIONSHAPE($,$,(#{shape_rep}))")

            # Entity dispatch
            if "BOLT" in etype or "FASTENER" in etype:
                elem_id = self._emit(f"IFCMECHANICALFASTENER('{eguid}',#{owner_history},'{ename}',$,$,#{elem_placement},#{prod_shape},'BOLT')")
            elif "WELD" in etype:
                elem_id = self._emit(f"IFCFASTENER('{eguid}',#{owner_history},'{ename}',$,$,#{elem_placement},#{prod_shape},'WELD')")
            elif "COLUMN" in etype:
                if self.schema == "IFC2X3":
                    elem_id = self._emit(f"IFCCOLUMN('{eguid}',#{owner_history},'{ename}',$,$,#{elem_placement},#{prod_shape},'COLUMN')")
                else:
                    elem_id = self._emit(f"IFCCOLUMN('{eguid}',#{owner_history},'{ename}',$,$,#{elem_placement},#{prod_shape},'COLUMN',.COLUMN.)")
            elif "PLATE" in etype:
                if self.schema == "IFC2X3":
                    elem_id = self._emit(f"IFCPLATE('{eguid}',#{owner_history},'{ename}',$,$,#{elem_placement},#{prod_shape},'PLATE')")
                else:
                    elem_id = self._emit(f"IFCPLATE('{eguid}',#{owner_history},'{ename}',$,$,#{elem_placement},#{prod_shape},'PLATE',.SHEET.)")
            elif "FOOTING" in etype:
                elem_id = self._emit(f"IFCFOOTING('{eguid}',#{owner_history},'{ename}',$,$,#{elem_placement},#{prod_shape},'FOOTING')")
            elif "SLAB" in etype or "WALL" in etype:
                elem_id = self._emit(f"IFCSLAB('{eguid}',#{owner_history},'{ename}',$,$,#{elem_placement},#{prod_shape},'SLAB')")
            elif "BRACE" in etype or "MEMBER" in etype:
                elem_id = self._emit(f"IFCMEMBER('{eguid}',#{owner_history},'{ename}',$,$,#{elem_placement},#{prod_shape},'MEMBER')")
            else:
                if self.schema == "IFC2X3":
                    elem_id = self._emit(f"IFCBEAM('{eguid}',#{owner_history},'{ename}',$,$,#{elem_placement},#{prod_shape},'BEAM')")
                else:
                    elem_id = self._emit(f"IFCBEAM('{eguid}',#{owner_history},'{ename}',$,$,#{elem_placement},#{prod_shape},'BEAM',.BEAM.)")

            element_step_map[idx] = elem_id
            product_ids.append(elem_id)

            if assy_num:
                if assy_num not in assembly_map:
                    assembly_map[assy_num] = []
                assembly_map[assy_num].append(elem_id)

            # Material association
            mat_id = self._get_or_create_material(mat_name)
            self._emit(f"IFCRELASSOCIATESMATERIAL('{compress_guid()}',#{owner_history},$,$,(#{elem_id}),#{mat_id})")

            # Property Sets
            if include_psets:
                pset_props = []
                pset_props.append(self._emit(f"IFCPROPERTYSINGLEVALUE('Reference',$,IFCLABEL('{prof_name}'),$)"))
                pset_props.append(self._emit("IFCPROPERTYSINGLEVALUE('LoadBearing',$,IFCBOOLEAN(.T.),$)"))
                pset_props.append(self._emit(f"IFCPROPERTYSINGLEVALUE('Length',$,IFCLENGTHMEASURE({self._fmt_float(length)}),$)"))
                pset_name = "Pset_ColumnCommon" if "COLUMN" in etype else ("Pset_PlateCommon" if "PLATE" in etype else "Pset_BeamCommon")
                pset_id = self._emit(f"IFCPROPERTYSET('{compress_guid()}',#{owner_history},'{pset_name}',$,({','.join('#' + str(p) for p in pset_props)}))")
                self._emit(f"IFCRELDEFINESBYPROPERTIES('{compress_guid()}',#{owner_history},$,$,(#{elem_id}),#{pset_id})")

            if include_udas:
                uda_props = []
                uda_props.append(self._emit(f"IFCPROPERTYSINGLEVALUE('Phase',$,IFCINTEGER({elem.get('phase', 1)}),$)"))
                uda_props.append(self._emit(f"IFCPROPERTYSINGLEVALUE('Class',$,IFCLABEL('{elem.get('class', '1')}'),$)"))
                uda_props.append(self._emit(f"IFCPROPERTYSINGLEVALUE('PartMark',$,IFCLABEL('{elem.get('part_mark', ename)}'),$)"))
                if assy_num:
                    uda_props.append(self._emit(f"IFCPROPERTYSINGLEVALUE('AssemblyMark',$,IFCLABEL('{assy_num}'),$)"))
                uda_pset_id = self._emit(f"IFCPROPERTYSET('{compress_guid()}',#{owner_history},'Tekla Common',$,({','.join('#' + str(p) for p in uda_props)}))")
                self._emit(f"IFCRELDEFINESBYPROPERTIES('{compress_guid()}',#{owner_history},$,$,(#{elem_id}),#{uda_pset_id})")

        # 5. Assemblies Aggregation (IFCELEMENTASSEMBLY + IFCRELAGGREGATES)
        top_level_products = list(product_ids)
        for assy_mark, children in assembly_map.items():
            assy_guid = compress_guid(f"assembly_{assy_mark}")
            assy_placement = self._local_placement(world_axis2, storey_placement)
            assy_id = self._emit(
                f"IFCELEMENTASSEMBLY('{assy_guid}',#{owner_history},'{assy_mark}',$,'STEEL_CONSTRUCTION',#{assy_placement},$,$,.ASSEMBLY.)"
            )
            child_refs = ",".join(f"#{cid}" for cid in children)
            self._emit(f"IFCRELAGGREGATES('{compress_guid()}',#{owner_history},'Assembly Aggregates',$,#{assy_id},({child_refs}))")
            top_level_products.append(assy_id)

        # 6. Spatial Containment
        if top_level_products:
            prod_refs = ",".join(f"#{pid}" for pid in top_level_products)
            self._emit(f"IFCRELCONTAINEDINSPATIALSTRUCTURE('{compress_guid()}',#{owner_history},'Storey Container',$,({prod_refs}),#{storey_id})")

        # 7. Assemble Complete ISO-10303-21 File
        view_def = "CoordinationView_V2.0" if self.schema == "IFC2X3" else "ReferenceView_V1.2"
        now_str = datetime.now().strftime("%Y-%m-%dT%H:%M:%S")

        header = [
            "ISO-10303-21;",
            "HEADER;",
            f"FILE_DESCRIPTION(('ViewDefinition [{view_def}]'),'2;1');",
            f"FILE_NAME('{project_name}.ifc','{now_str}',('NexTructures'),('OpenBIM'),'NexTructures 2026 Engine','Tekla Structures Parity Bridge','');",
            f"FILE_SCHEMA(('{self.schema}'));",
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

    export_to_file = export_model

    def export_to_string(self, elements: Any, schema: Optional[str] = None, **kwargs) -> str:
        return self.export_model(elements, file_path=None, schema=schema, **kwargs)
