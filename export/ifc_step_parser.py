"""
ifc_step_parser.py

Zero-dependency, high-speed pure Python IFC/STEP Parser for NexTructures.
Parses native Tekla IFC exports and STEP files directly into OpenBIM structural elements
with recursive hierarchical IFCLOCALPLACEMENT resolution, exact 3D BREP polygonal face meshes,
and millimeter-accurate solid CAD geometry.
"""

from __future__ import annotations
import re
import math
from pathlib import Path
from typing import List, Dict, Any, Tuple, Optional


class FastIFCStepParser:
    """
    Fast, zero-dependency pure Python parser for IFC2x3 / IFC4 files exported from Tekla Structures.
    Extracts physical IfcBeam, IfcColumn, IfcMember, IfcPlate, IfcSlab, IfcFooting elements.
    Recursively resolves hierarchical IFCLOCALPLACEMENT coordinate trees and exact 3D BREP solid surface face meshes.
    """

    PROFILE_PATTERNS = [
        r'\b(W\d+X\d+)\b',
        r'\b(HEA\d+|HEB\d+|HEM\d+)\b',
        r'\b(IPE\d+|IPN\d+|UPN\d+)\b',
        r'\b(UC\d+x\d+x\d+)\b',
        r'\b(UB\d+x\d+x\d+)\b',
        r'\b(CHS\d+[\.\d]*)\b',
        r'\b(RHS\d+x\d+[\.\d]*)\b',
        r'\b(SHS\d+x\d+[\.\d]*)\b',
        r'\b(L\d+[xX*]\d+(?:[xX*]\d+)?)\b',
        r'\b(FLT\d+[*xX]\d+(?:[*xX]\d+)?)\b',
        r'\b(PLT\d+[*xX]\d+(?:[\*xX]\d+(?:\.\d+)?)?)\b',
        r'\b(PL\d+[\*\.\d]*)\b',
        r'\b(\d+\*\d+(?:\.\d+)?)\b'
    ]

    MATERIAL_PATTERNS = [
        r'\b(A992)\b', r'\b(S355JR)\b', r'\b(S275JR)\b', r'\b(A36)\b', r'\b(S235JR)\b',
        r'\b(C30/37)\b', r'\b(C25/30)\b', r'\b(A572-50)\b', r'\b(Grade 50)\b'
    ]

    @staticmethod
    def _split_step_args(body: str) -> List[str]:
        """Split a STEP entity body into top-level attribute strings."""
        open_idx = body.find("(")
        if open_idx < 0:
            return []
        args: List[str] = []
        current: List[str] = []
        depth = 0
        in_string = False
        for ch in body[open_idx + 1:]:
            if ch == "'":
                in_string = not in_string
                current.append(ch)
            elif in_string:
                current.append(ch)
            elif ch == "(":
                depth += 1
                current.append(ch)
            elif ch == ")":
                if depth == 0:
                    break
                depth -= 1
                current.append(ch)
            elif ch == "," and depth == 0:
                args.append("".join(current).strip())
                current = []
            else:
                current.append(ch)
        tail = "".join(current).strip()
        if tail:
            args.append(tail)
        return args

    @staticmethod
    def _unquote_step(value: str) -> str:
        value = value.strip()
        if len(value) >= 2 and value[0] == "'" and value[-1] == "'":
            return value[1:-1].replace("''", "'")
        return ""

    @staticmethod
    def _normalize_material_name(raw: str) -> str:
        name = raw.strip()
        if "/" in name:
            prefix, rest = name.split("/", 1)
            if prefix.upper() in (
                "STEEL", "CONCRETE", "UNDEFINED", "TIMBER", "ALUMINIUM",
                "ALUMINUM", "MISC", "REBAR", "REINFORCEMENT"
            ) and rest.strip():
                return rest.strip()
        return name

    @staticmethod
    def _principal_axis(points: List[Tuple[float, float, float]]) -> Optional[Tuple[Tuple[float, float, float], Tuple[float, float, float], float, float, float]]:
        """Return (axis, centroid, t_min, t_max, span) along the longest PCA axis."""
        if len(points) < 2:
            return None
        n = float(len(points))
        cx = sum(p[0] for p in points) / n
        cy = sum(p[1] for p in points) / n
        cz = sum(p[2] for p in points) / n
        sxx = sxy = sxz = syy = syz = szz = 0.0
        for x, y, z in points:
            dx, dy, dz = x - cx, y - cy, z - cz
            sxx += dx * dx
            sxy += dx * dy
            sxz += dx * dz
            syy += dy * dy
            syz += dy * dz
            szz += dz * dz
        cov = ((sxx, sxy, sxz), (sxy, syy, syz), (sxz, syz, szz))
        variances = (sxx, syy, szz)
        start_idx = max(range(3), key=lambda i: variances[i])
        axis = [0.0, 0.0, 0.0]
        axis[start_idx] = 1.0
        if variances[start_idx] <= 1e-12:
            return None
        axis[start_idx] += 0.01
        norm = math.sqrt(sum(c * c for c in axis))
        axis = [c / norm for c in axis]
        for _ in range(64):
            nx = cov[0][0] * axis[0] + cov[0][1] * axis[1] + cov[0][2] * axis[2]
            ny = cov[1][0] * axis[0] + cov[1][1] * axis[1] + cov[1][2] * axis[2]
            nz = cov[2][0] * axis[0] + cov[2][1] * axis[1] + cov[2][2] * axis[2]
            nrm = math.sqrt(nx * nx + ny * ny + nz * nz)
            if nrm <= 1e-15:
                return None
            nx, ny, nz = nx / nrm, ny / nrm, nz / nrm
            if nx * axis[0] + ny * axis[1] + nz * axis[2] > 1.0 - 1e-12:
                axis = [nx, ny, nz]
                break
            axis = [nx, ny, nz]
        projs = [p[0] * axis[0] + p[1] * axis[1] + p[2] * axis[2] for p in points]
        t_min, t_max = min(projs), max(projs)
        return (axis[0], axis[1], axis[2]), (cx, cy, cz), t_min, t_max, t_max - t_min

    def _extract_material_map(self, step_map: Dict[int, str]) -> Dict[int, str]:
        """Map element STEP ids to associated IFC material names."""
        materials: Dict[int, str] = {}
        for step_id, body in step_map.items():
            if body.upper().startswith("IFCMATERIAL("):
                args = self._split_step_args(body)
                if args:
                    raw_name = self._unquote_step(args[0])
                    if raw_name:
                        materials[step_id] = self._normalize_material_name(raw_name)
        associations: Dict[int, str] = {}
        for body in step_map.values():
            if not body.upper().startswith("IFCRELASSOCIATESMATERIAL("):
                continue
            args = self._split_step_args(body)
            if len(args) < 6:
                continue
            rel_ref = args[5].strip()
            if not rel_ref.startswith("#"):
                continue
            try:
                material_id = int(rel_ref[1:])
            except ValueError:
                continue
            material_name = materials.get(material_id)
            if not material_name:
                continue
            for obj_ref in re.findall(r"#(\d+)", args[4]):
                associations[int(obj_ref)] = material_name
        return associations

    def _extract_profile_from_attributes(self, args: List[str], raw_type: str) -> str:
        description = self._unquote_step(args[3]) if len(args) > 3 else ""
        if description and not description.startswith("ID") and not re.fullmatch(r"[0-9A-Za-z_$]{22}", description):
            return description
        body_scan = " ".join(args[2:8]) if len(args) >= 3 else ""
        for pat in self.PROFILE_PATTERNS:
            pm = re.search(pat, body_scan)
            if pm:
                return pm.group(1)
        return "W14X82" if raw_type == "COLUMN" else "HEA300" if raw_type == "BEAM" else "PL25*500*500"

    def parse_ifc_file(self, ifc_path: str) -> Dict[str, Any]:
        p = Path(ifc_path)
        if not p.exists():
            return {"elements": [], "grid_system": []}

        text = p.read_text(encoding="utf-8", errors="ignore")
        return self.parse_ifc_text(text)

    parse_file = parse_ifc_file

    def _collect_pts_recursive(self, step_id: int, step_map: Dict[int, str], cartesian_points: Dict[int, Tuple[float, float, float]], visited: Optional[set] = None) -> List[Tuple[float, float, float]]:
        if visited is None:
            visited = set()
        if step_id in visited or step_id not in step_map:
            return []
        visited.add(step_id)

        body = step_map[step_id]
        refs = [int(r) for r in re.findall(r'#(\d+)', body)]
        pts = []

        for ref in refs:
            if ref in cartesian_points:
                pts.append(cartesian_points[ref])
            else:
                pts.extend(self._collect_pts_recursive(ref, step_map, cartesian_points, visited))

        return pts

    def _extract_brep_faces(self, shape_id: int, step_map: Dict[int, str], cartesian_points: Dict[int, Tuple[float, float, float]]) -> List[List[Tuple[float, float, float]]]:
        """
        Extracts exact 3D polygonal boundary face loops from IFCFACETEDBREP -> IFCCLOSEDSHELL -> IFCFACE -> IFCPOLYLOOP.
        """
        faces = []
        if shape_id not in step_map:
            return faces

        visited = set()
        stack = [shape_id]
        brep_ids = []
        while stack:
            sid = stack.pop()
            if sid in visited or sid not in step_map:
                continue
            visited.add(sid)
            body = step_map[sid]
            if "IFCFACETEDBREP" in body.upper():
                brep_ids.append(sid)
            else:
                refs = [int(r) for r in re.findall(r'#(\d+)', body)]
                stack.extend(refs)

        for bid in brep_ids:
            b_body = step_map[bid]
            b_refs = [int(r) for r in re.findall(r'#(\d+)', b_body)]
            for s_id in b_refs:
                if s_id in step_map and "IFCCLOSEDSHELL" in step_map[s_id].upper():
                    shell_body = step_map[s_id]
                    face_refs = [int(r) for r in re.findall(r'#(\d+)', shell_body)]
                    for fid in face_refs:
                        if fid in step_map:
                            f_body = step_map[fid]
                            bound_refs = [int(r) for r in re.findall(r'#(\d+)', f_body)]
                            for bound_id in bound_refs:
                                if bound_id in step_map:
                                    bound_body = step_map[bound_id]
                                    loop_refs = [int(r) for r in re.findall(r'#(\d+)', bound_body)]
                                    for lid in loop_refs:
                                        if lid in step_map:
                                            l_body = step_map[lid]
                                            pt_refs = [int(r) for r in re.findall(r'#(\d+)', l_body)]
                                            loop_pts = [cartesian_points[pr] for pr in pt_refs if pr in cartesian_points]
                                            if len(loop_pts) >= 3:
                                                faces.append(loop_pts)
        return faces

    def _extract_grid_system(self, step_map: Dict[int, str], cartesian_points: Dict[int, Tuple[float, float, float]], get_global_placement) -> List[Dict[str, Any]]:
        grids = []
        for step_id, body in step_map.items():
            if body.startswith("IFCGRID("):
                lp_match = re.search(r'IFCGRID\([^,]+,[^,]+,[^,]+,[^,]+,[^,]+,#(\d+)', body)
                lp_ref = int(lp_match.group(1)) if lp_match else None
                
                gpos = (0.0, 0.0, 0.0)
                dir_x = (1.0, 0.0, 0.0)
                dir_z = (0.0, 0.0, 1.0)
                if lp_ref:
                    gpos, dir_x, dir_z = get_global_placement(lp_ref)
                
                elevation = gpos[2]
                cx, cy, cz = gpos
                
                uy_vec = (
                    dir_z[1] * dir_x[2] - dir_z[2] * dir_x[1],
                    dir_z[2] * dir_x[0] - dir_z[0] * dir_x[2],
                    dir_z[0] * dir_x[1] - dir_z[1] * dir_x[0]
                )

                axes_matches = re.findall(r'\(\s*(#[0-9, #]+)\s*\)', body)
                axes_refs = []
                for lst in axes_matches:
                    refs = [int(r.replace('#', '').strip()) for r in lst.split(',')]
                    axes_refs.extend(refs)
                
                for ax_ref in set(axes_refs):
                    if ax_ref in step_map:
                        ax_body = step_map[ax_ref]
                        if ax_body.startswith("IFCGRIDAXIS("):
                            m_ax = re.search(r"IFCGRIDAXIS\('([^']*)',\s*#(\d+)", ax_body)
                            if m_ax:
                                label = m_ax.group(1)
                                curve_ref = int(m_ax.group(2))
                                
                                if curve_ref in step_map:
                                    c_body = step_map[curve_ref]
                                    pts = []
                                    if c_body.startswith("IFCPOLYLINE(") or c_body.startswith("IFCLINE("):
                                        pt_refs = [int(r) for r in re.findall(r'#(\d+)', c_body)]
                                        for pr in pt_refs:
                                            if pr in cartesian_points:
                                                pts.append(cartesian_points[pr])
                                                
                                    if len(pts) >= 2:
                                        p1, p2 = pts[0], pts[-1]
                                        wx1, wy1, wz1 = p1
                                        wx2, wy2, wz2 = p2
                                        
                                        wp1 = (
                                            cx + wx1 * dir_x[0] + wy1 * uy_vec[0] + wz1 * dir_z[0],
                                            cy + wx1 * dir_x[1] + wy1 * uy_vec[1] + wz1 * dir_z[1],
                                            cz + wx1 * dir_x[2] + wy1 * uy_vec[2] + wz1 * dir_z[2]
                                        )
                                        
                                        wp2 = (
                                            cx + wx2 * dir_x[0] + wy2 * uy_vec[0] + wz2 * dir_z[0],
                                            cy + wx2 * dir_x[1] + wy2 * uy_vec[1] + wz2 * dir_z[1],
                                            cz + wx2 * dir_x[2] + wy2 * uy_vec[2] + wz2 * dir_z[2]
                                        )
                                        
                                        dx = abs(wp2[0] - wp1[0])
                                        dy = abs(wp2[1] - wp1[1])
                                        direction = "U" if dx > dy else "V"
                                        
                                        grids.append({
                                            "label": label,
                                            "start": wp1,
                                            "end": wp2,
                                            "direction": direction,
                                            "elevation": elevation
                                        })
        return grids

    def parse_ifc_text(self, text: str) -> Dict[str, Any]:
        # 1. Step Map (#ID -> body)
        lines = text.splitlines()
        step_map: Dict[int, str] = {}
        for line in lines:
            line = line.strip()
            if line.startswith("#") and "=" in line:
                try:
                    head, body = line.split("=", 1)
                    step_id = int(head.strip("#").strip())
                    step_map[step_id] = body.strip().rstrip(";")
                except ValueError:
                    continue

        # 2. Extract Cartesian Points (#ID -> (x, y, z))
        cartesian_points: Dict[int, Tuple[float, float, float]] = {}
        for step_id, body in step_map.items():
            if "IFCCARTESIANPOINT" in body.upper():
                m = re.search(r'\(\s*\(\s*([-\d\.eE+]+)\s*,\s*([-\d\.eE+]+)\s*(?:,\s*([-\d\.eE+]+))?\s*\)\s*\)', body)
                if m:
                    x = float(m.group(1))
                    y = float(m.group(2))
                    z = float(m.group(3)) if m.group(3) is not None else 0.0
                    cartesian_points[step_id] = (x, y, z)

        # 3. Extract Direction Vectors (#ID -> (ux, uy, uz))
        directions: Dict[int, Tuple[float, float, float]] = {}
        for step_id, body in step_map.items():
            if "IFCDIRECTION" in body.upper():
                m = re.search(r'\(\s*\(\s*([-\d\.eE+]+)\s*,\s*([-\d\.eE+]+)\s*(?:,\s*([-\d\.eE+]+))?\s*\)\s*\)', body)
                if m:
                    ux = float(m.group(1))
                    uy = float(m.group(2))
                    uz = float(m.group(3)) if m.group(3) is not None else 0.0
                    directions[step_id] = (ux, uy, uz)

        # 4. Extract Axis Placements (#ID -> (CartesianPoint, Axis_Z, Axis_X))
        axis_placements: Dict[int, Tuple[Tuple[float, float, float], Tuple[float, float, float], Tuple[float, float, float]]] = {}
        for step_id, body in step_map.items():
            if "IFCAXIS2PLACEMENT3D" in body.upper():
                refs = [int(r) for r in re.findall(r'#(\d+)', body)]
                pt = cartesian_points.get(refs[0], (0.0, 0.0, 0.0)) if len(refs) > 0 else (0.0, 0.0, 0.0)
                axis_z = directions.get(refs[1], (0.0, 0.0, 1.0)) if len(refs) > 1 else (0.0, 0.0, 1.0)
                axis_x = directions.get(refs[2], (1.0, 0.0, 0.0)) if len(refs) > 2 else (1.0, 0.0, 0.0)
                axis_placements[step_id] = (pt, axis_z, axis_x)

        # 5. Extract Local Placements (#ID -> (Parent LocalPlacement ID, Axis2Placement3D ID))
        local_placements: Dict[int, Tuple[Optional[int], int]] = {}
        for step_id, body in step_map.items():
            if "IFCLOCALPLACEMENT" in body.upper():
                refs = [int(r) for r in re.findall(r'#(\d+)', body)]
                if len(refs) == 1:
                    local_placements[step_id] = (None, refs[0])
                elif len(refs) >= 2:
                    local_placements[step_id] = (refs[0], refs[1])

        # Helper to compose exact global placement from nested local placements
        def get_global_placement(lp_id: int) -> Tuple[Tuple[float, float, float], Tuple[float, float, float], Tuple[float, float, float]]:
            chain = []
            curr: Optional[int] = lp_id
            visited = set()
            while curr and curr in local_placements and curr not in visited:
                visited.add(curr)
                parent_lp, ax_id = local_placements[curr]
                if ax_id in axis_placements:
                    chain.append(axis_placements[ax_id])
                curr = parent_lp

            def unit(vec: Tuple[float, float, float]) -> Tuple[float, float, float]:
                n = math.sqrt(vec[0] * vec[0] + vec[1] * vec[1] + vec[2] * vec[2])
                if n <= 1e-15:
                    return (0.0, 0.0, 1.0)
                return (vec[0] / n, vec[1] / n, vec[2] / n)

            def cross(a: Tuple[float, float, float], b: Tuple[float, float, float]) -> Tuple[float, float, float]:
                return (
                    a[1] * b[2] - a[2] * b[1],
                    a[2] * b[0] - a[0] * b[2],
                    a[0] * b[1] - a[1] * b[0],
                )

            def mat_vec(m: Tuple[Tuple[float, float, float], ...], v: Tuple[float, float, float]) -> Tuple[float, float, float]:
                return (
                    m[0][0] * v[0] + m[1][0] * v[1] + m[2][0] * v[2],
                    m[0][1] * v[0] + m[1][1] * v[1] + m[2][1] * v[2],
                    m[0][2] * v[0] + m[1][2] * v[1] + m[2][2] * v[2],
                )

            pos = (0.0, 0.0, 0.0)
            rot = ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))
            for pt, az, ax in reversed(chain):
                bz = unit(az)
                ax_u = unit(ax) if any(abs(c) > 1e-15 for c in ax) else (1.0, 0.0, 0.0)
                dot_xz = ax_u[0] * bz[0] + ax_u[1] * bz[1] + ax_u[2] * bz[2]
                proj = (ax_u[0] - bz[0] * dot_xz, ax_u[1] - bz[1] * dot_xz, ax_u[2] - bz[2] * dot_xz)
                if proj[0] * proj[0] + proj[1] * proj[1] + proj[2] * proj[2] <= 1e-15:
                    ax_u = (1.0, 0.0, 0.0) if abs(bz[0]) < 0.9 else (0.0, 1.0, 0.0)
                    dot_xz = ax_u[0] * bz[0] + ax_u[1] * bz[1] + ax_u[2] * bz[2]
                    proj = (ax_u[0] - bz[0] * dot_xz, ax_u[1] - bz[1] * dot_xz, ax_u[2] - bz[2] * dot_xz)
                bx = unit(proj)
                by = cross(bz, bx)
                local_rot = (bx, by, bz)
                shifted = mat_vec(rot, pt)
                pos = (pos[0] + shifted[0], pos[1] + shifted[1], pos[2] + shifted[2])
                rot = (
                    mat_vec(rot, local_rot[0]),
                    mat_vec(rot, local_rot[1]),
                    mat_vec(rot, local_rot[2]),
                )

            return pos, rot[0], rot[2]

        grid_system = self._extract_grid_system(step_map, cartesian_points, get_global_placement)
        material_associations = self._extract_material_map(step_map)

        # 5.5 Extract Element Property Sets (Authentic Tekla 'Class' and attributes)
        class_val_map: Dict[int, str] = {}
        pset_class_map: Dict[int, str] = {}
        elem_classes: Dict[int, str] = {}

        for step_id, body in step_map.items():
            if "IFCPROPERTYSINGLEVALUE" in body and "'Class'" in body:
                m_cls = re.search(r"IFCLABEL\s*\(\s*'([^']+)'\)", body)
                if m_cls:
                    class_val_map[step_id] = m_cls.group(1)
            elif "IFCPROPERTYSET" in body:
                refs = [int(r) for r in re.findall(r'#(\d+)', body)]
                for r in refs:
                    if r in class_val_map:
                        pset_class_map[step_id] = class_val_map[r]
                        break

        if pset_class_map:
            for step_id, body in step_map.items():
                if "IFCRELDEFINESBYPROPERTIES" in body:
                    m_rel = re.search(r'\((#[0-9, #]+)\)\s*,\s*#(\d+)', body)
                    if m_rel:
                        pset_id = int(m_rel.group(2))
                        if pset_id in pset_class_map:
                            c_str = pset_class_map[pset_id]
                            e_refs = [int(x) for x in re.findall(r'#(\d+)', m_rel.group(1))]
                            for er in e_refs:
                                elem_classes[er] = c_str

        # 5.6 Extract Tekla Assemblies (IFCELEMENTASSEMBLY + IFCRELAGGREGATES)
        assembly_names: Dict[int, str] = {}
        for step_id, body in step_map.items():
            if "IFCELEMENTASSEMBLY" in body.upper():
                quoted = re.findall(r"'([^']*)'", body)
                if len(quoted) >= 3 and quoted[2] and quoted[2] != "$":
                    tag = quoted[2].strip()
                    if tag.upper() in ("STEEL_CONSTRUCTION", "CONCRETE_CONSTRUCTION", "PRECAST", "NOTDEFINED", "ASSEMBLY"):
                        asm_mark = quoted[1].strip() if len(quoted) >= 2 and quoted[1] != "$" else tag
                    elif "(?)" in tag or tag == "?":
                        asm_mark = f"{quoted[1] if len(quoted) >= 2 and quoted[1] != '$' else 'ASM'}/{step_id}"
                    else:
                        asm_mark = tag
                elif len(quoted) >= 2 and quoted[1] and quoted[1] != "$":
                    asm_mark = quoted[1].strip()
                elif quoted:
                    asm_mark = quoted[0]
                else:
                    asm_mark = f"ASM/{step_id}"
                assembly_names[step_id] = asm_mark

        part_assembly_map: Dict[int, str] = {}
        part_main_map: Dict[int, int] = {}
        part_is_main_map: Dict[int, bool] = {}
        assemblies_data: List[Dict[str, Any]] = []

        for step_id, body in step_map.items():
            if "IFCRELAGGREGATES" in body.upper():
                parent_ref = None
                child_refs: List[int] = []
                m_agg = re.search(r',\s*#(\d+)\s*,\s*\(([^\)]+)\)', body)
                if m_agg:
                    parent_ref = int(m_agg.group(1))
                    child_refs = [int(r.strip('# ')) for r in m_agg.group(2).split(',') if r.strip('# ').isdigit()]
                else:
                    refs = [int(r) for r in re.findall(r'#(\d+)', body)]
                    for r in refs:
                        if r in assembly_names:
                            parent_ref = r
                            child_refs = [c for c in refs if c != r]
                            break

                if parent_ref is not None and parent_ref in assembly_names and child_refs:
                    asm_mark = assembly_names[parent_ref]
                    # Identify primary member among children (Column > Beam > Member > Plate > First child)
                    main_ref = None
                    for c in child_refs:
                        c_body = step_map.get(c, "").upper()
                        if "IFCCOLUMN" in c_body:
                            main_ref = c
                            break
                    if main_ref is None:
                        for c in child_refs:
                            c_body = step_map.get(c, "").upper()
                            if "IFCBEAM" in c_body or "IFCMEMBER" in c_body:
                                main_ref = c
                                break
                    if main_ref is None:
                        for c in child_refs:
                            c_body = step_map.get(c, "").upper()
                            if "IFCPLATE" in c_body or "IFCSLAB" in c_body:
                                main_ref = c
                                break
                    if main_ref is None:
                        main_ref = child_refs[0]

                    assemblies_data.append({
                        "id": parent_ref,
                        "mark": asm_mark,
                        "main_part_id": main_ref,
                        "secondary_ids": [c for c in child_refs if c != main_ref]
                    })

                    for c in child_refs:
                        part_assembly_map[c] = asm_mark
                        part_main_map[c] = main_ref
                        part_is_main_map[c] = (c == main_ref)

        # 5.7 Extract Copes & Openings (IFCRELVOIDSELEMENT + IFCOPENINGELEMENT)
        void_openings: Dict[int, List[Dict[str, Any]]] = {}
        for step_id, body in step_map.items():
            if "IFCRELVOIDSELEMENT" in body.upper():
                refs = [int(r) for r in re.findall(r'#(\d+)', body)]
                if len(refs) >= 2:
                    father_id = refs[0]
                    opening_id = refs[1]
                    # Attempt placement lookup for opening
                    op_pos = (0.0, 0.0, 0.0)
                    if opening_id in step_map:
                        op_body = step_map[opening_id]
                        op_refs = [int(r) for r in re.findall(r'#(\d+)', op_body)]
                        op_lp = [r for r in op_refs if r in local_placements]
                        if op_lp:
                            op_pos, _, _ = get_global_placement(op_lp[0])
                    void_openings.setdefault(father_id, []).append({
                        "id": opening_id,
                        "origin_x": op_pos[0],
                        "origin_y": op_pos[1],
                        "origin_z": op_pos[2]
                    })

        # 6. Extract Physical Structural Elements (Exclude *TYPE definitions!)
        elements: List[Dict[str, Any]] = []
        elem_regex = re.compile(r'^\s*IFC(BEAM|COLUMN|MEMBER|PLATE|SLAB|FOOTING|MECHANICALFASTENER)\b', re.IGNORECASE)

        for step_id, body in step_map.items():
            m_type = elem_regex.match(body)
            if m_type:
                raw_type = m_type.group(1).upper()
                args = self._split_step_args(body)
                if raw_type == "MECHANICALFASTENER":
                    elem_type = "BOLT"
                elif raw_type in ("COLUMN", "FOOTING"):
                    elem_type = "COLUMN"
                elif raw_type in ("PLATE", "SLAB"):
                    elem_type = "PLATE"
                else:
                    elem_type = "BEAM"

                # Extract Name / Mark / GUID from STEP entity attributes
                quoted_strings = re.findall(r"'([^']*)'", body)
                ifc_guid = self._unquote_step(args[0]) if args else ""
                if len(ifc_guid) < 20:
                    ifc_guid = quoted_strings[0] if (quoted_strings and len(quoted_strings[0]) >= 20) else f"ifc-{step_id}"
                name = self._unquote_step(args[2]) if len(args) > 2 else ""
                if not name:
                    name = quoted_strings[1] if (len(quoted_strings) >= 2 and quoted_strings[1]) else f"{elem_type} #{step_id}"

                # Profile
                if elem_type == "BOLT":
                    m_nums = re.findall(r'([0-9]+\.?[0-9]*)', body)
                    dia = float(m_nums[-2]) if len(m_nums) >= 2 and float(m_nums[-2]) > 0 else 16.0
                    profile = f"M{int(dia)}"
                else:
                    dia = 0.0
                    profile = self._extract_profile_from_attributes(args, raw_type)

                # Material: IfcRelAssociatesMaterial is authoritative; regex/default is fallback only
                material = material_associations.get(step_id, "")
                if not material:
                    material = "A992" if elem_type == "COLUMN" else "S355JR"
                    for mat_pat in self.MATERIAL_PATTERNS:
                        mat_m = re.search(mat_pat, body)
                        if mat_m:
                            material = mat_m.group(1)
                            break

                # Resolve hierarchical 3D placement point and direction vectors
                refs = [int(r) for r in re.findall(r'#(\d+)', body)]
                lp_ref = [r for r in refs if r in local_placements]
                gpos = (0.0, 0.0, 0.0)
                dir_x = (1.0, 0.0, 0.0)
                dir_z = (0.0, 0.0, 1.0)
                if lp_ref:
                    gpos, dir_x, dir_z = get_global_placement(lp_ref[0])

                cx, cy, cz = gpos

                # Resolve true 3D BREP dimensions and exact polygonal faces
                shape_ref = [r for r in refs if r in step_map and "IFCPRODUCTDEFINITIONSHAPE" in step_map[r].upper()]
                brep_pts = []
                local_faces = []
                if shape_ref:
                    brep_pts = self._collect_pts_recursive(shape_ref[0], step_map, cartesian_points)
                    local_faces = self._extract_brep_faces(shape_ref[0], step_map, cartesian_points)

                if len(brep_pts) >= 4:
                    xs = [p[0] for p in brep_pts]
                    ys = [p[1] for p in brep_pts]
                    zs = [p[2] for p in brep_pts]
                    dx = max(15.0, max(xs) - min(xs))
                    dy = max(15.0, max(ys) - min(ys))
                    dz = max(15.0, max(zs) - min(zs))
                    length = max(dx, dy, dz)
                else:
                    length = 6000.0 if raw_type in ("COLUMN", "BEAM", "MEMBER", "FOOTING") else 500.0
                    dx, dy, dz = (260.0, 260.0, length) if elem_type == "COLUMN" else (length, 200.0, 300.0)

                # Compute local Y axis: uy = uz x ux
                uy_vec = (
                    dir_z[1] * dir_x[2] - dir_z[2] * dir_x[1],
                    dir_z[2] * dir_x[0] - dir_z[0] * dir_x[2],
                    dir_z[0] * dir_x[1] - dir_z[1] * dir_x[0]
                )

                # Transform all local BREP polygonal face loops to global world coordinates
                world_faces: List[List[Tuple[float, float, float]]] = []
                for l_face in local_faces:
                    w_loop = []
                    for lx, ly, lz in l_face:
                        wx = cx + lx * dir_x[0] + ly * uy_vec[0] + lz * dir_z[0]
                        wy = cy + lx * dir_x[1] + ly * uy_vec[1] + lz * dir_z[1]
                        wz = cz + lx * dir_x[2] + ly * uy_vec[2] + lz * dir_z[2]
                        w_loop.append((wx, wy, wz))
                    if len(w_loop) >= 3:
                        world_faces.append(w_loop)

                world_points: List[Tuple[float, float, float]] = []
                seen_points = set()
                for loop in world_faces:
                    for px, py, pz in loop:
                        key = (round(px, 4), round(py, 4), round(pz, 4))
                        if key not in seen_points:
                            seen_points.add(key)
                            world_points.append((px, py, pz))

                world_dims: Optional[Tuple[float, float, float]] = None
                world_center: Tuple[float, float, float] = (cx, cy, cz)
                axis_info = None
                if world_points:
                    xs = [p[0] for p in world_points]
                    ys = [p[1] for p in world_points]
                    zs = [p[2] for p in world_points]
                    world_dims = (
                        max(1.0, max(xs) - min(xs)),
                        max(1.0, max(ys) - min(ys)),
                        max(1.0, max(zs) - min(zs)),
                    )
                    world_center = (
                        (min(xs) + max(xs)) / 2.0,
                        (min(ys) + max(ys)) / 2.0,
                        (min(zs) + max(zs)) / 2.0,
                    )
                    if raw_type not in ("PLATE", "SLAB"):
                        axis_info = self._principal_axis(world_points)

                def axis_endpoints(info: Tuple[Tuple[float, float, float], Tuple[float, float, float], float, float, float]) -> Tuple[Tuple[float, float, float], Tuple[float, float, float], float]:
                    axis, centroid, t_min, t_max, span = info
                    tol = max(1e-6, span * 1e-4)
                    proj_vals = [p[0] * axis[0] + p[1] * axis[1] + p[2] * axis[2] for p in world_points]
                    low_pts = [p for p, t in zip(world_points, proj_vals) if t <= t_min + tol]
                    high_pts = [p for p, t in zip(world_points, proj_vals) if t >= t_max - tol]
                    if not low_pts:
                        low_pts = [p for p, t in zip(world_points, proj_vals) if t == t_min]
                    if not high_pts:
                        high_pts = [p for p, t in zip(world_points, proj_vals) if t == t_max]
                    n_low, n_high = float(len(low_pts)), float(len(high_pts))
                    low_c = (
                        sum(p[0] for p in low_pts) / n_low,
                        sum(p[1] for p in low_pts) / n_low,
                        sum(p[2] for p in low_pts) / n_low,
                    )
                    high_c = (
                        sum(p[0] for p in high_pts) / n_high,
                        sum(p[1] for p in high_pts) / n_high,
                        sum(p[2] for p in high_pts) / n_high,
                    )
                    t_low = low_c[0] * axis[0] + low_c[1] * axis[1] + low_c[2] * axis[2]
                    t_high = high_c[0] * axis[0] + high_c[1] * axis[1] + high_c[2] * axis[2]
                    start_pt = (
                        low_c[0] + axis[0] * (t_min - t_low),
                        low_c[1] + axis[1] * (t_min - t_low),
                        low_c[2] + axis[2] * (t_min - t_low),
                    )
                    end_pt = (
                        high_c[0] + axis[0] * (t_max - t_high),
                        high_c[1] + axis[1] * (t_max - t_high),
                        high_c[2] + axis[2] * (t_max - t_high),
                    )
                    return start_pt, end_pt, span

                # Determine 3D world start, end points, dimensions, and Tekla Class
                if raw_type == "MECHANICALFASTENER":
                    elem_type = "BOLT"
                    class_attr = elem_classes.get(step_id, "99")
                    if axis_info and axis_info[4] > 1e-6:
                        sp, ep, length = axis_endpoints(axis_info)
                    else:
                        sp = (cx, cy, cz - length / 2.0)
                        ep = (cx, cy, cz + length / 2.0)
                    dim_x, dim_y, dim_z = dia, dia, length
                    center_x, center_y, center_z = (sp[0] + ep[0]) / 2.0, (sp[1] + ep[1]) / 2.0, (sp[2] + ep[2]) / 2.0
                elif raw_type in ("PLATE", "SLAB"):
                    elem_type = "PLATE"
                    class_attr = elem_classes.get(step_id, "4")
                    center_x, center_y, center_z = world_center
                    sp = (center_x, center_y, center_z)
                    ep = (center_x, center_y, center_z)
                    if world_dims is not None:
                        dim_x, dim_y, dim_z = world_dims
                    else:
                        dim_x, dim_y, dim_z = dx, dy, dz
                    length = max(dim_x, dim_y, dim_z)
                else:
                    elem_type = "COLUMN" if raw_type in ("COLUMN", "FOOTING") else "BEAM"
                    class_attr = elem_classes.get(step_id, "1" if elem_type == "COLUMN" else "2")
                    if axis_info and axis_info[4] > 1e-6:
                        sp, ep, length = axis_endpoints(axis_info)
                        center_x = (sp[0] + ep[0]) / 2.0
                        center_y = (sp[1] + ep[1]) / 2.0
                        center_z = (sp[2] + ep[2]) / 2.0
                    else:
                        center_x, center_y, center_z = cx, cy, cz
                        conn_dir = dir_z if elem_type == "COLUMN" else dir_x
                        sp = (cx - conn_dir[0] * length / 2.0, cy - conn_dir[1] * length / 2.0, cz - conn_dir[2] * length / 2.0)
                        ep = (cx + conn_dir[0] * length / 2.0, cy + conn_dir[1] * length / 2.0, cz + conn_dir[2] * length / 2.0)
                    if world_dims is not None:
                        dim_x, dim_y, dim_z = world_dims
                    else:
                        dim_x, dim_y, dim_z = dx, dy, dz

                elements.append({
                    "id": step_id,
                    "guid": ifc_guid,
                    "name": name,
                    "type": elem_type,
                    "ifc_type": raw_type,
                    "profile": profile,
                    "material": material,
                    "class": class_attr,
                    "start_point": sp,
                    "end_point": ep,
                    "cx": center_x,
                    "cy": center_y,
                    "cz": center_z,
                    "dx": dim_x,
                    "dy": dim_y,
                    "dz": dim_z,
                    "length": length,
                    "diameter": dia if elem_type == "BOLT" else 0.0,
                    "assembly_mark": part_assembly_map.get(step_id, ""),
                    "main_part_id": part_main_map.get(step_id),
                    "is_main_part": part_is_main_map.get(step_id, False),
                    "copes": void_openings.get(step_id, []),
                    "faces_3d": world_faces
                })

        return {"elements": elements, "grid_system": grid_system, "assemblies": assemblies_data}
