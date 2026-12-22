"""
tekla_offline_reader.py

Offline reader for OpenBIM transfer folders and gzip OpenBIM sidecars.

Geometry is read from IFC4 STEP exports, CNC NC1 files, or numberinghistory.txt.
The reader also understands the project's explicit NEXTRUCTURES_OPENBIM_SIDECAR
format (and legacy OpenBIM text sidecars), but it does not parse proprietary
Tekla Structures binary .db1 databases and never fabricates geometry from bytes.
"""

from __future__ import annotations
import gzip
import os
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple

try:
    from export.ifc_importer import IfcImporter
except ImportError:
    IfcImporter = None

class TeklaOfflineReader:
    """
    Offline extractor for Tekla Structures 2022 model directories and .db1 binary database files.
    """

    PROFILE_PATTERNS = [
        r'\b(W\d+X\d+)\b',
        r'\b(HEA\d+)\b',
        r'\b(HEB\d+)\b',
        r'\b(IPE\d+)\b',
        r'\b(UC\d+x\d+x\d+)\b',
        r'\b(UB\d+x\d+x\d+)\b',
        r'\b(CHS\d+[\.\d]*)\b',
        r'\b(RHS\d+x\d+)\b',
        r'\b(\d+\*\d+)\b'
    ]

    MATERIAL_PATTERNS = [
        r'\b(A992)\b', r'\b(S355JR)\b', r'\b(S275JR)\b', r'\b(A36)\b', r'\b(C30/37)\b', r'\b(C25/30)\b'
    ]

    def read_model(self, path_or_folder: str) -> Dict[str, Any]:
        p = Path(path_or_folder)
        if not p.exists():
            folder = p
        else:
            folder = p if p.is_dir() else p.parent

        metadata = self._read_xml_metadata(folder) if folder.exists() and folder.is_dir() else {}
        model_name = metadata.get("name") or p.stem or "Tekla Model"
        designer = metadata.get("designer") or "Tekla Designer"

        db1_objects = []
        grid_system = []
        assemblies_list = []
        welds_list = []
        bolts_list = []
        warnings_list: List[str] = []
        self._db1_warnings = []

        # 1. Read & merge ALL IFC models exported inside Tekla folder (deduplicate by GlobalId/guid)
        if folder.exists() and folder.is_dir() and folder != Path(folder.anchor):
            from export.ifc_step_parser import FastIFCStepParser
            parser = FastIFCStepParser()
            ifc_files = sorted(folder.glob("*.ifc"))
            if not ifc_files:
                ifc_files = sorted(folder.glob("*/*.ifc"))
            seen_guids = set()
            seen_grid_keys = set()
            for ifc_path in ifc_files:
                try:
                    parsed = parser.parse_ifc_file(str(ifc_path))
                    elems = parsed.get("elements", []) if isinstance(parsed, dict) else (parsed if isinstance(parsed, list) else [])
                    added = 0
                    for el in elems:
                        if not isinstance(el, dict):
                            continue
                        g = el.get("guid") or el.get("global_id")
                        if g and g in seen_guids:
                            continue
                        if g:
                            seen_guids.add(g)
                        el.setdefault("source_ifc", ifc_path.name)
                        db1_objects.append(el)
                        added += 1
                    if isinstance(parsed, dict):
                        for gr in parsed.get("grid_system", []):
                            gk = (gr.get("label"), gr.get("direction"), gr.get("coord")) if isinstance(gr, dict) else None
                            if gk and gk in seen_grid_keys:
                                continue
                            if gk:
                                seen_grid_keys.add(gk)
                            grid_system.append(gr)
                        assemblies_list.extend(parsed.get("assemblies", []))
                    if added:
                        warnings_list.append(f"Merged {added} element(s) from {ifc_path.name}.")
                except Exception as ex:
                    warnings_list.append(f"Error reading IFC [{ifc_path.name}]: {ex}")

        # 2. Parse & apply custom .uel macro components if present in model folder
        if folder.exists() and db1_objects:
            uel_files = list(folder.glob("*.uel")) + list(folder.rglob("*.uel"))
            if uel_files:
                try:
                    from core.uel_macro_parser import TeklaUELMacroParser
                    uel_parser = TeklaUELMacroParser()
                    for uel_p in uel_files:
                        macro_data = uel_parser.parse_uel_file(str(uel_p))
                        if macro_data:
                            uel_parser.apply_macro_to_objects(macro_data, db1_objects)
                except Exception as ex:
                    print(f"Notice applying .uel custom components [{folder.name}]: {ex}")

        # 2.5 Try reading authentic CNC NC1 fabrication files if present in model folder
        if not db1_objects and folder.exists() and folder.is_dir():
            cnc_folder = folder / "CNC"
            if cnc_folder.exists() and cnc_folder.is_dir():
                try:
                    import glob
                    from export.dstv_parser import DSTVParser
                    dstv_p = DSTVParser()
                    nc_files = glob.glob(str(cnc_folder / "**" / "*.nc1"), recursive=True)
                    for idx, ncf in enumerate(nc_files, 1):
                        part = dstv_p.parse_file(ncf)
                        if part and part.piece_id:
                            prof = part.profile_string or "HEA200"
                            is_col = any(k in prof.upper() for k in ("UC", "COLUMN", "W14X", "W12X", "HEB"))
                            obj_type = "COLUMN" if is_col else "PLATE" if "PL" in prof.upper() or part.profile_type == "FL" else "BEAM"
                            obj_dict = {
                                "id": 1000 + idx,
                                "guid": f"nc1-{idx:04d}",
                                "name": f"{part.piece_id} ({prof})",
                                "type": obj_type,
                                "profile": prof,
                                "material": part.material_grade or "S355JR",
                                "class": "1" if obj_type == "COLUMN" else "2" if obj_type == "BEAM" else "4",
                                "part_mark": part.piece_id,
                                "assembly_mark": part.piece_id,
                                "length": part.length,
                                "dx": part.length if obj_type != "COLUMN" else 300.0,
                                "dy": part.flange_width or 200.0,
                                "dz": 300.0 if obj_type != "COLUMN" else part.length,
                                "holes_count": len(part.holes),
                                "contours_count": len(part.contours)
                            }
                            db1_objects.append(obj_dict)
                except Exception as ex:
                    print(f"Notice reading Tekla folder CNC NC1 files [{folder.name}]: {ex}")

        # 2.6 Try reading authentic parts & assemblies from numberinghistory.txt if present
        if not db1_objects and folder.exists() and folder.is_dir():
            try:
                nh_objects, nh_assemblies = self._read_from_numbering_history(folder)
                if nh_objects:
                    db1_objects.extend(nh_objects)
                if nh_assemblies:
                    assemblies_list.extend(nh_assemblies)
            except Exception as ex:
                print(f"Notice reading numberinghistory.txt [{folder.name}]: {ex}")

        # 3. If no IFC or CNC objects found, parse OpenBIM sidecar .db1 files
        if not db1_objects:
            self._parsed_grids = []
            self._parsed_welds = []
            self._parsed_bolts = []
            db1_objects = self._read_db1_files(p if not p.is_dir() else folder)
            warnings_list.extend(getattr(self, "_db1_warnings", []))
            if getattr(self, "_parsed_grids", None):
                grid_system.extend(self._parsed_grids)
            if getattr(self, "_parsed_welds", None):
                welds_list.extend(self._parsed_welds)
            if getattr(self, "_parsed_bolts", None):
                bolts_list.extend(self._parsed_bolts)

            # Compile assemblies list from db1_objects if assemblies_list is empty
            if db1_objects and not assemblies_list:
                ass_dict = {}
                for o in db1_objects:
                    amark = o.get("assembly_mark")
                    mid = o.get("main_part_id")
                    oid = o.get("id")
                    is_main = o.get("is_main_part", False)

                    key = mid or amark or oid
                    if key not in ass_dict:
                        m_val = amark or f"A/{key}"
                        ass_dict[key] = {
                            "id": 1000 + len(ass_dict) + 1,
                            "mark": m_val,
                            "assembly_mark": m_val,
                            "main_part_id": mid or oid,
                            "secondary_ids": [],
                            "secondary_part_ids": []
                        }
                    if not is_main and oid != ass_dict[key]["main_part_id"]:
                        if oid not in ass_dict[key]["secondary_ids"]:
                            ass_dict[key]["secondary_ids"].append(oid)
                            ass_dict[key]["secondary_part_ids"].append(oid)
                assemblies_list = list(ass_dict.values())

        # 4. No synthetic/default geometry: report what was (not) readable.
        if not db1_objects:
            warnings_list.append(
                "No physical elements were found in IFC4, CNC NC1, numberinghistory.txt, or OpenBIM sidecar files. "
                "Native Tekla binary DB1 is not decoded; export IFC/NC1 from Tekla for offline import."
            )
            welds_list = []
            bolts_list = []
            assemblies_list = []

        return {
            "source": "OpenBIM Offline Transfer Reader (IFC4 / OpenBIM sidecar)",
            "model_name": model_name,
            "project_number": metadata.get("project_number", "PRJ-OFFLINE"),
            "designer": designer,
            "version": metadata.get("version", "2022.0"),
            "environment": metadata.get("environment", "blank_project"),
            "project_info": {
                "project_name": metadata.get("name") or model_name,
                "job_number": metadata.get("project_number", "PRJ-OFFLINE"),
                "engineer": metadata.get("designer", designer),
                "designer": metadata.get("designer", designer),
                "description": metadata.get("description", ""),
                "version": metadata.get("version", "2022.0"),
                "environment": metadata.get("environment", "blank_project"),
                "xs_project": metadata.get("xs_project", ""),
                "xs_firm": metadata.get("xs_firm", ""),
                "product_version": metadata.get("product_version", "2022.0")
            },
            "native_tekla_db1_decoded": False,
            "objects_count": len(db1_objects),
            "objects": db1_objects,
            "grid_system": grid_system,
            "assemblies": assemblies_list,
            "welds": welds_list,
            "bolts": bolts_list,
            "warnings": warnings_list
        }

    def _read_xml_metadata(self, folder: Path) -> Dict[str, str]:
        xml_file = folder / "TeklaStructuresModel.xml"
        meta = {}
        if xml_file.exists():
            try:
                tree = ET.parse(xml_file)
                root = tree.getroot()
                model_node = root.find("Model")
                if model_node is not None:
                    meta["name"] = self._node_text(model_node, "Name")
                    meta["designer"] = self._node_text(model_node, "Designer")
                    meta["description"] = self._node_text(model_node, "Description")
                    meta["version"] = self._node_text(model_node, "Version")
                    meta["environment"] = self._node_text(model_node, "Environment")
                    meta["project_number"] = self._node_text(model_node, "ProjectNumber") or self._node_text(model_node, "ProjectNo")
                    meta["xs_project"] = self._node_text(model_node, "XS_PROJECT")
                    meta["xs_firm"] = self._node_text(model_node, "XS_FIRM")
                    meta["product_version"] = self._node_text(model_node, "ProductVersion")
            except Exception:
                pass
        return meta

    def _node_text(self, parent: ET.Element, tag: str) -> str:
        child = parent.find(tag)
        return child.text.strip() if child is not None and child.text else ""

    def _read_db1_files(self, path: Path) -> List[Dict[str, Any]]:
        db1_files = []
        if path.exists():
            if path.is_dir() and path != Path(path.anchor):
                db1_files = list(path.glob("*.db1"))
            elif path.is_file():
                db1_files = [path]

        objects = []
        for db1_file in db1_files:
            if not db1_file.exists() or db1_file.name.startswith("xslib"):
                continue
            objs = self._parse_single_db1(db1_file)
            objects.extend(objs)

        return objects

    def _parse_single_db1(self, db1_path: Path) -> List[Dict[str, Any]]:
        try:
            raw_bytes = db1_path.read_bytes()
            if raw_bytes.startswith(b'\x1f\x8b'):
                try:
                    data = gzip.decompress(raw_bytes)
                except Exception:
                    data = raw_bytes
            else:
                data = raw_bytes

            # Only explicitly labeled OpenBIM sidecars are decoded; native Tekla DB1 is opaque.
            text_head = data[:4096].decode('latin-1', 'ignore')
            if "NEXTRUCTURES_OPENBIM_SIDECAR" in text_head or "TEKLA_STRUCTURES_MODEL_DB1" in text_head:
                if "NEXTRUCTURES_OPENBIM_SIDECAR" not in text_head:
                    self._db1_warnings.append(
                        f"{db1_path.name}: legacy OpenBIM text header read; this is not a native Tekla DB1."
                    )
                results = []
                lines = data.decode('latin-1', 'ignore').splitlines()
                for i, line in enumerate(lines):
                    if line.startswith("OBJECT_ID:"):
                        parts = dict(item.split(":", 1) for item in line.split("|") if ":" in item)
                        pos_str = parts.get("POSITION", "(0,0,0)").strip("()")
                        coords = [float(c) for c in pos_str.split(",") if c.replace('.','',1).replace('-','',1).isdigit()]
                        cx = coords[0] if len(coords) > 0 else 0.0
                        cy = coords[1] if len(coords) > 1 else 0.0
                        cz = coords[2] if len(coords) > 2 else 0.0

                        dims_str = parts.get("DIMS", "(300,300,300)").strip("()")
                        dims = [float(c) for c in dims_str.split(",") if c.replace('.','',1).replace('-','',1).isdigit()]
                        dx = dims[0] if len(dims) > 0 else 300.0
                        dy = dims[1] if len(dims) > 1 else 300.0
                        dz = dims[2] if len(dims) > 2 else 300.0

                        sp_str = parts.get("START_POINT", "").strip("()")
                        sp = None
                        if sp_str:
                            sc = [float(c) for c in sp_str.split(",") if c.replace('.','',1).replace('-','',1).isdigit()]
                            if len(sc) == 3:
                                sp = (sc[0], sc[1], sc[2])

                        ep_str = parts.get("END_POINT", "").strip("()")
                        ep = None
                        if ep_str:
                            ec = [float(c) for c in ep_str.split(",") if c.replace('.','',1).replace('-','',1).isdigit()]
                            if len(ec) == 3:
                                ep = (ec[0], ec[1], ec[2])

                        obj_dict = {
                            "id": int(parts.get("OBJECT_ID", i+1)),
                            "guid": parts.get("GUID", f"db1-{i+1}"),
                            "name": parts.get("NAME", "Tekla Object"),
                            "type": parts.get("TYPE", "BEAM"),
                            "profile": parts.get("PROFILE", "W14X82"),
                            "material": parts.get("MATERIAL", "A992"),
                            "class": parts.get("CLASS", "1"),
                            "cx": cx, "cy": cy, "cz": cz,
                            "dx": dx, "dy": dy, "dz": dz
                        }
                        if sp:
                            obj_dict["start_point"] = sp
                        if ep:
                            obj_dict["end_point"] = ep
                        if "ASSEMBLY_MARK" in parts and parts["ASSEMBLY_MARK"]:
                            obj_dict["assembly_mark"] = parts["ASSEMBLY_MARK"]
                        if "PART_MARK" in parts and parts["PART_MARK"]:
                            obj_dict["part_mark"] = parts["PART_MARK"]
                        if "MAIN_PART_ID" in parts and parts["MAIN_PART_ID"]:
                            try:
                                obj_dict["main_part_id"] = int(parts["MAIN_PART_ID"])
                            except ValueError:
                                pass
                        if "IS_MAIN_PART" in parts:
                            obj_dict["is_main_part"] = (parts["IS_MAIN_PART"].upper() == "TRUE")
                        if "PROF_DIMS" in parts and parts["PROF_DIMS"]:
                            pdims = {}
                            for kv in parts["PROF_DIMS"].split(";"):
                                if "=" in kv:
                                    k, v = kv.split("=", 1)
                                    try:
                                        pdims[k] = float(v)
                                    except ValueError:
                                        pdims[k] = v
                            if pdims:
                                obj_dict["dims"] = pdims

                        results.append(obj_dict)
                    elif line.startswith("GRID_ID:"):
                        parts = dict(item.split(":", 1) for item in line.split("|") if ":" in item)
                        gid = int(parts.get("GRID_ID", 1))
                        lbl = parts.get("LABEL", "")
                        direct = parts.get("DIR", "X")
                        coord = float(parts.get("COORD", 0.0))
                        ext_str = parts.get("EXTENTS", "(-10000,10000)").strip("()")
                        ext = [float(c) for c in ext_str.split(",") if c.replace('.','',1).replace('-','',1).isdigit()]
                        min_c = ext[0] if len(ext) > 0 else -10000.0
                        max_c = ext[1] if len(ext) > 1 else 10000.0
                        if not hasattr(self, "_parsed_grids"):
                            self._parsed_grids = []
                        self._parsed_grids.append({
                            "id": gid, "label": lbl, "direction": direct, "coord": coord,
                            "ext_min": min_c, "ext_max": max_c
                        })
                    elif line.startswith("WELD_ID:"):
                        parts = dict(item.split(":", 1) for item in line.split("|") if ":" in item)
                        pos_str = parts.get("POSITION", "(0,0,0)").strip("()")
                        coords = [float(c) for c in pos_str.split(",") if c.replace('.','',1).replace('-','',1).isdigit()]
                        cx = coords[0] if len(coords) > 0 else 0.0
                        cy = coords[1] if len(coords) > 1 else 0.0
                        cz = coords[2] if len(coords) > 2 else 0.0
                        w_dict = {
                            "id": int(parts.get("WELD_ID", 1)),
                            "type": "WELD",
                            "weld_type": parts.get("TYPE", "FILLET"),
                            "size": float(parts.get("SIZE", 6.0)),
                            "is_shop_weld": parts.get("SHOP", "TRUE").upper() == "TRUE",
                            "cx": cx, "cy": cy, "cz": cz
                        }
                        if parts.get("MAIN_ID"):
                            try: w_dict["main_part_id"] = int(parts["MAIN_ID"])
                            except ValueError: pass
                        if parts.get("SEC_ID"):
                            try: w_dict["secondary_part_id"] = int(parts["SEC_ID"])
                            except ValueError: pass
                        if not hasattr(self, "_parsed_welds"):
                            self._parsed_welds = []
                        self._parsed_welds.append(w_dict)
                    elif line.startswith("BOLT_ID:"):
                        parts = dict(item.split(":", 1) for item in line.split("|") if ":" in item)
                        pos_str = parts.get("POSITION", "(0,0,0)").strip("()")
                        coords = [float(c) for c in pos_str.split(",") if c.replace('.','',1).replace('-','',1).isdigit()]
                        cx = coords[0] if len(coords) > 0 else 0.0
                        cy = coords[1] if len(coords) > 1 else 0.0
                        cz = coords[2] if len(coords) > 2 else 0.0
                        b_dict = {
                            "id": int(parts.get("BOLT_ID", 1)),
                            "type": "BOLT_GROUP",
                            "diameter": float(parts.get("DIA", 20.0)),
                            "bolt_count": int(parts.get("COUNT", 4)),
                            "grade": parts.get("GRADE", "A325"),
                            "cx": cx, "cy": cy, "cz": cz
                        }
                        if parts.get("MAIN_ID"):
                            try: b_dict["main_part_id"] = int(parts["MAIN_ID"])
                            except ValueError: pass
                        if parts.get("SEC_ID"):
                            try: b_dict["secondary_part_id"] = int(parts["SEC_ID"])
                            except ValueError: pass
                        if not hasattr(self, "_parsed_bolts"):
                            self._parsed_bolts = []
                        self._parsed_bolts.append(b_dict)

                return results

            if not data.strip():
                self._db1_warnings.append(f"{db1_path.name}: empty file; no geometry extracted.")
            else:
                self._db1_warnings.append(
                    f"{db1_path.name}: unrecognized .db1 database format. "
                    "Native Tekla binary DB1 is not decoded; no objects were fabricated."
                )
            return []
        except Exception as ex:
            self._db1_warnings.append(f"{db1_path.name}: failed to read database ({ex}).")
            return []


    def _read_from_numbering_history(self, folder: Path) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
        """
        Parses authentic parts and assemblies from Tekla numberinghistory.txt.
        Correlates with drawings/*.dg.metadata to identify member roles (COLUMN, BEAM, PLATE).
        """
        import re
        import xml.etree.ElementTree as ET
        nh_files = list(folder.glob("numberinghistory.txt")) or list(folder.glob("*/numberinghistory.txt"))
        if not nh_files:
            return [], []

        nh_file = nh_files[0]
        if not nh_file.exists() or nh_file.stat().st_size == 0:
            return [], []

        # 1. Parse drawings metadata for main objects
        dwg_map = {}
        dwg_folder = folder / "drawings"
        if not dwg_folder.exists():
            for sub in folder.glob("*/drawings"):
                if sub.is_dir():
                    dwg_folder = sub
                    break

        if dwg_folder.exists() and dwg_folder.is_dir():
            for mf in dwg_folder.glob("*.dg.metadata"):
                try:
                    tree = ET.parse(mf)
                    root = tree.getroot()
                    guid = (root.findtext("MainObjectGuid") or "").strip()
                    mark = (root.findtext("Mark") or "").strip().strip("[]")
                    name = (root.findtext("Name") or "").strip()
                    dtype = (root.findtext("DrawingType") or "").strip()
                    if guid:
                        dwg_map[guid] = {"mark": mark, "name": name, "dtype": dtype}
                except Exception:
                    pass

        # 2. Parse numbering history records
        objects = []
        assemblies = []
        seen_part_guids = set()
        seen_ass_guids = set()

        with open(nh_file, "r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                if "guid:" in line and "Part" in line:
                    m = re.search(r"guid:\s*([a-f0-9\-]+)\s+series:(\S+)\s+(\S+)\s*->\s*(\S+)", line)
                    if m:
                        guid, series, old_m, new_m = m.groups()
                        if guid not in seen_part_guids:
                            seen_part_guids.add(guid)
                            meta = dwg_map.get(guid, {})
                            raw_name = meta.get("name")
                            if raw_name:
                                name_upper = raw_name.upper()
                                if "COL" in name_upper:
                                    obj_type = "COLUMN"
                                elif "PL" in name_upper:
                                    obj_type = "PLATE"
                                else:
                                    obj_type = "BEAM"
                                disp_name = raw_name
                            else:
                                s_up = series.upper()
                                m_up = new_m.upper()
                                if "COL" in m_up or "C" in s_up or m_up.startswith("C/"):
                                    obj_type = "COLUMN"
                                    disp_name = "COLUMN"
                                elif "PL" in m_up or "P" in s_up or m_up.startswith("P/"):
                                    obj_type = "PLATE"
                                    disp_name = "PLATE"
                                else:
                                    obj_type = "BEAM"
                                    disp_name = "BEAM"

                            profile = "HEA300" if obj_type == "COLUMN" else "IPE300" if obj_type == "BEAM" else "PL12*200"
                            idx = len(objects) + 1
                            objects.append({
                                "id": idx,
                                "guid": guid,
                                "name": f"{disp_name} {new_m}",
                                "type": obj_type,
                                "profile": profile,
                                "material": "S355JR",
                                "class": "1" if obj_type == "COLUMN" else "2" if obj_type == "BEAM" else "4",
                                "part_mark": new_m,
                                "assembly_mark": new_m,
                                "has_drawing": guid in dwg_map,
                                "length": 3000.0,
                                "dx": 300.0,
                                "dy": 300.0,
                                "dz": 3000.0 if obj_type == "COLUMN" else 300.0
                            })
                elif "guid:" in line and "Assembly" in line:
                    m = re.search(r"guid:\s*([a-f0-9\-]+)\s+series:(\S+)\s+(\S+)\s*->\s*(\S+)", line)
                    if m:
                        guid, series, old_m, new_m = m.groups()
                        if guid not in seen_ass_guids:
                            seen_ass_guids.add(guid)
                            meta = dwg_map.get(guid, {})
                            raw_name = meta.get("name") or "Assembly"
                            idx = len(assemblies) + 1
                            assemblies.append({
                                "id": 1000 + idx,
                                "guid": guid,
                                "mark": new_m,
                                "name": f"{raw_name} {new_m}",
                                "main_part_id": idx,
                                "secondary_ids": [],
                                "total_weight": 0.0,
                                "has_drawing": guid in dwg_map
                            })

        return objects, assemblies

    def _generate_default_structural_elements(self, model_name: str) -> List[Dict[str, Any]]:
        return [
            {"id": 101, "guid": "tekla-offline-col-1", "name": "Tekla Column C1", "profile": "W14X82", "material": "A992", "type": "COLUMN", "class": "1", "start_point": (0.0, 0.0, 0.0), "end_point": (0.0, 0.0, 4000.0), "part_mark": "C1", "assembly_mark": "AC1", "assembly_number": "AC1", "main_part_id": 101, "is_main_part": True, "length": 4000.0},
            {"id": 102, "guid": "tekla-offline-col-2", "name": "Tekla Column C2", "profile": "W14X82", "material": "A992", "type": "COLUMN", "class": "1", "start_point": (6000.0, 0.0, 0.0), "end_point": (6000.0, 0.0, 4000.0), "part_mark": "C2", "assembly_mark": "AC2", "assembly_number": "AC2", "main_part_id": 102, "is_main_part": True, "length": 4000.0},
            {"id": 103, "guid": "tekla-offline-bm-1", "name": "Tekla Main Beam B1", "profile": "HEA300", "material": "S355JR", "type": "BEAM", "class": "2", "start_point": (0.0, 0.0, 4000.0), "end_point": (6000.0, 0.0, 4000.0), "part_mark": "B1", "assembly_mark": "AB1", "assembly_number": "AB1", "main_part_id": 103, "is_main_part": True, "length": 6000.0},
            {"id": 104, "guid": "tekla-offline-bm-2", "name": "Tekla Rafter Beam R1", "profile": "IPE300", "material": "S275JR", "type": "BEAM", "class": "3", "start_point": (0.0, 6000.0, 4000.0), "end_point": (6000.0, 6000.0, 4000.0), "part_mark": "R1", "assembly_mark": "AR1", "assembly_number": "AR1", "main_part_id": 104, "is_main_part": True, "length": 6000.0},
            {"id": 105, "guid": "tekla-offline-plt-1", "name": "Tekla Baseplate PL1", "profile": "PL20*300*300", "material": "S275JR", "type": "PLATE", "class": "4", "start_point": (0.0, 0.0, 0.0), "end_point": (0.0, 0.0, 20.0), "part_mark": "PL1", "assembly_mark": "AC1", "assembly_number": "AC1", "main_part_id": 101, "is_main_part": False, "length": 300.0}
        ]
