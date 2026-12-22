"""
tekla_model_writer.py

OpenBIM transfer model writer.

Creates a Tekla-compatible folder layout with:
- TeklaStructuresModel.xml
- options.ini
- save_history.log
- model.ifc (IFC4 STEP; uses IfcOpenShell when installed, otherwise a built-in IFC4 BREP fallback)
- <ModelName>.db1 (OpenBIM gzip sidecar container; NOT the proprietary Tekla binary DB1 format)
- openbim_export_manifest.json (explicit interchange format and capability flags)
- Subdirectories: attributes, drawings, Analysis, DataStorage

Tekla Structures cannot open the generated .db1 sidecar as a native model database.
Import the generated IFC4 file into Tekla, or use a live Open API bridge export for native DB1.
"""

from __future__ import annotations
import base64
import gzip
import hashlib
import json
import math
import os
import time
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
from export.ifc_exporter import IfcExporter

class TeklaModelWriter:
    """
    Writes a Tekla interoperable transfer folder: real IFC4 geometry plus an
    explicitly non-native OpenBIM sidecar database.
    """

    @staticmethod
    def _ifc_guid(seed: str) -> str:
        digest = hashlib.sha1(seed.encode("utf-8")).digest()[:16]
        return base64.b64encode(digest).decode("ascii")[:22].replace("+", "_").replace("/", "$")

    @staticmethod
    def _ifc_text(value: Any) -> str:
        text = "" if value is None else str(value)
        return text.replace("'", "''").replace("\r", " ").replace("\n", " ")

    @staticmethod
    def _finite_float(value: Any, default: float = 0.0) -> float:
        try:
            result = float(value)
        except (TypeError, ValueError):
            return default
        return result if math.isfinite(result) else default

    def _write_fallback_ifc(
        self,
        ifc_file: Path,
        model_name: str,
        scene_objects: List[Dict[str, Any]],
    ) -> None:
        """Emit a self-contained IFC4 STEP file with box BREP geometry for every physical object."""
        lines: List[str] = [
            "ISO-10303-21;",
            "HEADER;",
            "FILE_DESCRIPTION(('ViewDefinition [CoordinationView]'),'2;1');",
            f"FILE_NAME('{self._ifc_text(model_name)}.ifc','{datetime.now().isoformat()}',('OpenBIM'),('OpenBIM'),'OpenBIM Fallback IFC4 Writer','OpenBIM','');",
            "FILE_SCHEMA(('IFC4'));",
            "ENDSEC;",
            "DATA;",
        ]
        counter = [0]

        def emit(body: str) -> int:
            counter[0] += 1
            eid = counter[0]
            lines.append(f"#{eid}= {body};")
            return eid

        def num(value: float) -> str:
            out = f"{float(value):.6f}".rstrip("0").rstrip(".")
            return out if out and out != "-0" else "0"

        def triple(values: Tuple[float, float, float]) -> str:
            return "(" + ",".join(num(v) for v in values) + ")"

        def unit(vec: Tuple[float, float, float]) -> Tuple[float, float, float]:
            length = math.sqrt(vec[0] ** 2 + vec[1] ** 2 + vec[2] ** 2)
            if length <= 1e-12:
                return (0.0, 0.0, 1.0)
            return (vec[0] / length, vec[1] / length, vec[2] / length)

        def point3(value: Any) -> Optional[Tuple[float, float, float]]:
            if not isinstance(value, (tuple, list)) or len(value) != 3:
                return None
            vals = tuple(self._finite_float(v) for v in value)
            return vals if all(math.isfinite(v) for v in vals) else None

        now_seed = f"{model_name}:{len(scene_objects)}"
        person = emit("IFCPERSON($,'OpenBIM','Engineer',$,$,$,$,$)")
        org = emit("IFCORGANIZATION($,'OpenBIM',$,$,$)")
        person_org = emit(f"IFCPERSONANDORGANIZATION(#{person},#{org},$)")
        app = emit(f"IFCAPPLICATION(#{org},'1.0','OpenBIM Fallback IFC4 Writer','OpenBIM')")
        owner = emit(f"IFCOWNERHISTORY(#{person_org},#{app},$,.NOCHANGE.,$,$,$,0)")
        len_unit = emit("IFCSIUNIT(*,.LENGTHUNIT.,.MILLI.,.METRE.)")
        area_unit = emit("IFCSIUNIT(*,.AREAUNIT.,$,.SQUARE_METRE.)")
        vol_unit = emit("IFCSIUNIT(*,.VOLUMEUNIT.,$,.CUBIC_METRE.)")
        angle_unit = emit("IFCSIUNIT(*,.PLANEANGLEUNIT.,$,.RADIAN.)")
        units = emit(f"IFCUNITASSIGNMENT((#{len_unit},#{area_unit},#{vol_unit},#{angle_unit}))")

        origin = emit("IFCCARTESIANPOINT((0,0,0))")
        z_dir = emit("IFCDIRECTION((0,0,1))")
        x_dir = emit("IFCDIRECTION((1,0,0))")
        context_axis = emit(f"IFCAXIS2PLACEMENT3D(#{origin},#{z_dir},#{x_dir})")
        root_placement = emit(f"IFCLOCALPLACEMENT($,#{context_axis})")
        context = emit(f"IFCGEOMETRICREPRESENTATIONCONTEXT($,'Model',3,0.00001,#{context_axis},$)")
        sub_context = emit(
            f"IFCGEOMETRICREPRESENTATIONSUBCONTEXT('Body','Model',*,*,*,*,#{context},$,.MODEL_VIEW.,$)"
        )

        model_guid = self._ifc_guid(now_seed + ":project")
        project = emit(
            f"IFCPROJECT('{model_guid}',#{owner},'{self._ifc_text(model_name)}',$,$,$,$,(#{context}),#{units})"
        )
        site = emit(
            f"IFCSITE('{self._ifc_guid(now_seed + ':site')}',#{owner},'Site',$,$,#{root_placement},$,$,.ELEMENT.,$,$,$,$,$)"
        )
        building = emit(
            f"IFCBUILDING('{self._ifc_guid(now_seed + ':building')}',#{owner},'Building',$,$,#{root_placement},$,$,.ELEMENT.,$,$,$)"
        )
        storey = emit(
            f"IFCBUILDINGSTOREY('{self._ifc_guid(now_seed + ':storey')}',#{owner},'Storey',$,$,#{root_placement},$,$,.ELEMENT.,0)"
        )
        emit(f"IFCRELAGGREGATES('{self._ifc_guid(now_seed + ':agg1')}',#{owner},'Project Container',$,#{project},(#{site}))")
        emit(f"IFCRELAGGREGATES('{self._ifc_guid(now_seed + ':agg2')}',#{owner},'Site Container',$,#{site},(#{building}))")
        emit(f"IFCRELAGGREGATES('{self._ifc_guid(now_seed + ':agg3')}',#{owner},'Building Container',$,#{building},(#{storey}))")

        materials: Dict[str, int] = {}
        material_members: Dict[str, List[int]] = {}
        box_faces = (
            (0, 3, 2, 1),
            (4, 5, 6, 7),
            (0, 1, 5, 4),
            (1, 2, 6, 5),
            (2, 3, 7, 6),
            (3, 0, 4, 7),
        )

        for idx, obj in enumerate(scene_objects, 1):
            if not isinstance(obj, dict):
                continue
            raw_type = str(obj.get("type", "BEAM") or "BEAM").upper()
            if "BOLT" in raw_type or "WELD" in raw_type:
                continue
            if raw_type in ("COLUMN", "FOOTING") or "COLUMN" in raw_type:
                entity = "IFCCOLUMN"
            elif "PLATE" in raw_type or raw_type in ("SLAB", "BASEPLATE"):
                entity = "IFCPLATE"
            else:
                entity = "IFCBEAM"

            cx = self._finite_float(obj.get("cx"))
            cy = self._finite_float(obj.get("cy"))
            cz = self._finite_float(obj.get("cz"))
            dx = abs(self._finite_float(obj.get("dx"), 300.0)) or 300.0
            dy = abs(self._finite_float(obj.get("dy"), 300.0)) or 300.0
            dz = abs(self._finite_float(obj.get("dz"), 300.0)) or 300.0
            dims_dict = obj.get("dims") if isinstance(obj.get("dims"), dict) else {}
            dims_dict = {k: self._finite_float(v) for k, v in dims_dict.items()}

            center = (cx, cy, cz)
            axis_x = (1.0, 0.0, 0.0)
            axis_z = (0.0, 0.0, 1.0)
            local_len, local_y, local_z = dx, dy, dz

            if entity in ("IFCBEAM", "IFCCOLUMN"):
                sp = point3(obj.get("start_point"))
                ep = point3(obj.get("end_point"))
                if sp is not None and ep is not None:
                    delta = (ep[0] - sp[0], ep[1] - sp[1], ep[2] - sp[2])
                    span = math.sqrt(delta[0] ** 2 + delta[1] ** 2 + delta[2] ** 2)
                else:
                    span = 0.0
                if sp is not None and ep is not None and span > 1e-6:
                    center = ((sp[0] + ep[0]) / 2.0, (sp[1] + ep[1]) / 2.0, (sp[2] + ep[2]) / 2.0)
                    axis_x = unit(delta)
                    ref_up = (0.0, 0.0, 1.0) if abs(axis_x[2]) < 0.9 else (0.0, 1.0, 0.0)
                    dot = ref_up[0] * axis_x[0] + ref_up[1] * axis_x[1] + ref_up[2] * axis_x[2]
                    axis_z = unit((ref_up[0] - axis_x[0] * dot, ref_up[1] - axis_x[1] * dot, ref_up[2] - axis_x[2] * dot))
                    local_len = max(1.0, span)
                    if entity == "IFCCOLUMN":
                        local_y = max(1.0, abs(dims_dict.get("width", dims_dict.get("b", dx)) or dx))
                        local_z = max(1.0, abs(dims_dict.get("depth", dims_dict.get("h", dy)) or dy))
                    else:
                        local_y = max(1.0, abs(dims_dict.get("width", dy) or dy))
                        local_z = max(1.0, abs(dims_dict.get("depth", dz) or dz))
                else:
                    local_len = max(1.0, max(dx, dy, dz))
                    if entity == "IFCCOLUMN":
                        axis_x, axis_z = (0.0, 0.0, 1.0), (0.0, 1.0, 0.0)
                        local_y, local_z = max(1.0, dx), max(1.0, dy)
                    else:
                        local_y, local_z = max(1.0, dy), max(1.0, dz)

            placement_pt = emit(f"IFCCARTESIANPOINT({triple(center)})")
            dir_x_id = emit(f"IFCDIRECTION({triple(unit(axis_x))})")
            dir_z_id = emit(f"IFCDIRECTION({triple(unit(axis_z))})")
            local_axis = emit(f"IFCAXIS2PLACEMENT3D(#{placement_pt},#{dir_z_id},#{dir_x_id})")
            placement = emit(f"IFCLOCALPLACEMENT($,#{local_axis})")

            hx, hy, hz = local_len / 2.0, local_y / 2.0, local_z / 2.0
            corners = [
                (-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz),
                (-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz),
            ]
            p_ids = [emit(f"IFCCARTESIANPOINT({triple(c)})") for c in corners]
            face_ids: List[int] = []
            for face in box_faces:
                loop_refs = ",".join(f"#{p_ids[i]}" for i in face)
                loop = emit(f"IFCPOLYLOOP(({loop_refs}))")
                bound = emit(f"IFCFACEOUTERBOUND(#{loop},.T.)")
                face_ids.append(emit(f"IFCFACE((#{bound}))"))
            shell = emit("IFCCLOSEDSHELL((" + ",".join(f"#{f}" for f in face_ids) + "))")
            brep = emit(f"IFCFACETEDBREP(#{shell})")
            rep = emit(f"IFCSHAPEREPRESENTATION(#{sub_context},'Body','Brep',(#{brep}))")
            shape = emit(f"IFCPRODUCTDEFINITIONSHAPE($,$,(#{rep}))")

            oid = obj.get("id", idx)
            name = self._ifc_text(obj.get("name") or f"{raw_type} #{idx}")
            profile = self._ifc_text(obj.get("profile") or "UNKNOWN")
            tag = self._ifc_text(obj.get("part_mark") or obj.get("assembly_mark") or f"P{idx}")
            material_name = str(obj.get("material") or "S355JR")
            if material_name not in materials:
                materials[material_name] = emit(f"IFCMATERIAL('{self._ifc_text(material_name)}',$,$)")
            if raw_type in ("MEMBRANE",):
                continue
            guid = self._ifc_guid(f"{model_name}:{oid}:{idx}")
            product = emit(
                f"{entity}('{guid}',#{owner},'{name}','{profile}',$,#{placement},#{shape},'{tag}',.NOTDEFINED.)"
            )
            material_members.setdefault(material_name, []).append(product)

        for material_name, product_ids in material_members.items():
            material_id = materials.get(material_name)
            if material_id is None:
                continue
            id_list = ",".join(f"#{pid}" for pid in product_ids)
            emit(
                f"IFCRELASSOCIATESMATERIAL('{self._ifc_guid(now_seed + ':matrel:' + material_name)}',"
                f"#{owner},'Material',$,({id_list}),#{material_id})"
            )

        lines.append("ENDSEC;")
        lines.append("ENDOF-ISO-10303-21;")
        ifc_file.write_text("\n".join(lines) + "\n", encoding="utf-8")

    def write_tekla_model_folder(
        self,
        folder_path: str,
        scene_objects: List[Dict[str, Any]],
        model_name: Optional[str] = None,
        designer: str = "NexTructures Engine",
        grid_system: Optional[List[Dict[str, Any]]] = None,
        welds: Optional[List[Dict[str, Any]]] = None,
        bolts: Optional[List[Dict[str, Any]]] = None
    ) -> str:
        """
        Generates a complete Tekla Structures 2022 model directory structure.
        """
        p = Path(folder_path)
        if p.suffix.lower() == ".db1":
            model_dir = p.parent
            model_name = model_name or p.stem
        elif p.is_dir() or not p.suffix:
            model_dir = p
            model_name = model_name or p.name
        else:
            model_dir = p.parent
            model_name = model_name or p.stem

        model_dir.mkdir(parents=True, exist_ok=True)

        # 1. Create standard Tekla subdirectories
        (model_dir / "attributes").mkdir(exist_ok=True)
        (model_dir / "drawings").mkdir(exist_ok=True)
        (model_dir / "Analysis").mkdir(exist_ok=True)
        (model_dir / "DataStorage").mkdir(exist_ok=True)

        # 2. Write TeklaStructuresModel.xml
        xml_content = f"""<?xml version="1.0" encoding="UTF-8" standalone="no"?>
<!DOCTYPE TeklaStructuresModels>
<TeklaStructuresModels>
    <Model>
        <Name>{model_name}</Name>
        <Designer>{designer}</Designer>
        <Description>Generated by NexTructures Free OpenBIM Platform</Description>
        <Version>2022 Service Pack 14</Version>
        <ProductVersion>2022.0</ProductVersion>
        <Language>enu</Language>
        <Template></Template>
        <Environment>blank_project</Environment>
        <IsTemplate>FALSE</IsTemplate>
        <XS_PROJECT></XS_PROJECT>
        <XS_FIRM></XS_FIRM>
    </Model>
</TeklaStructuresModels>
"""
        (model_dir / "TeklaStructuresModel.xml").write_text(xml_content, encoding="utf-8")

        # 3. Write options.ini
        ini_content = "XS_CONSIDER_REBAR_HOOK_LOCATION_IN_CAST_UNIT_NUMBERING=TRUE\n"
        (model_dir / "options.ini").write_text(ini_content, encoding="utf-8")

        # 4. Write save_history.log
        timestamp_str = time.strftime("%d.%m.%Y %H:%M:%S")
        log_content = f"""*** Save {timestamp_str}
*** User: NexTructures
*** Version: 2022 Service Pack 14
*** No conflicts

"""
        log_file = model_dir / "save_history.log"
        if log_file.exists():
            with open(log_file, "a", encoding="utf-8") as f:
                f.write(log_content)
        else:
            log_file.write_text(log_content, encoding="utf-8")

        # 5. Export IFC4 interchange file inside model directory (wired with scene_objects!)
        ifc_file = model_dir / f"{model_name}.ifc"
        ifc_writer = "ifcopenshell"
        ifc_fallback_reason = ""
        try:
            exporter = IfcExporter()
            exporter.create_new_file(project_name=model_name)
            exporter.export_scene_objects(scene_objects, project_name=model_name)
            exporter.write(str(ifc_file))
        except Exception as ex:
            ifc_writer = "builtin_ifc4_brep_fallback"
            ifc_fallback_reason = str(ex)
            self._write_fallback_ifc(ifc_file, model_name, scene_objects)

        # Extract welds and bolts from scene_objects if not explicitly provided
        extracted_welds = welds or [o for o in scene_objects if str(o.get("type", "")).upper() == "WELD"]
        extracted_bolts = bolts or [o for o in scene_objects if str(o.get("type", "")).upper() in ("BOLT", "BOLT_GROUP", "BOLTARRAY")]

        # 5b. Write lossless open interchange package (.nxtpkg v1.0)
        from core.nxtpkg import write_nxtpkg
        nxtpkg_file = write_nxtpkg(
            model_dir / f"{model_name}.nxtpkg",
            scene_objects,
            model_name=model_name,
            grids=grid_system,
            welds=extracted_welds,
            bolts=extracted_bolts,
        )

        # 6. Write explicit OpenBIM sidecar even though the container keeps the .db1 suffix
        db1_file = model_dir / f"{model_name}.db1"
        self._write_openbim_sidecar(
            db1_file,
            scene_objects,
            model_name,
            grid_system=grid_system,
            welds=extracted_welds,
            bolts=extracted_bolts
        )

        # 7. Record actual interchange capabilities so callers cannot mistake the sidecar for native DB1
        manifest = {
            "model_name": model_name,
            "native_tekla_db1": False,
            "nxtpkg_file": nxtpkg_file.name,
            "sidecar_format": "NEXTRUCTURES_OPENBIM_SIDECAR_V1",
            "sidecar_file": db1_file.name,
            "ifc_file": ifc_file.name,
            "ifc_writer": ifc_writer,
            "ifc_fallback_reason": ifc_fallback_reason,
            "object_count": len(scene_objects),
            "note": "The .db1 file is a legacy OpenBIM gzip sidecar, not a Tekla binary model database. Use the IFC4 file, .nxtpkg, or the generated Tekla Akit C# macro to import into Tekla Structures."
        }
        (model_dir / "openbim_export_manifest.json").write_text(
            json.dumps(manifest, indent=2), encoding="utf-8"
        )

        return str(model_dir.resolve())

    def _write_openbim_sidecar(
        self,
        db1_path: Path,
        scene_objects: List[Dict[str, Any]],
        model_name: str,
        grid_system: Optional[List[Dict[str, Any]]] = None,
        welds: Optional[List[Dict[str, Any]]] = None,
        bolts: Optional[List[Dict[str, Any]]] = None
    ) -> None:
        """Write the explicitly non-native OpenBIM sidecar container."""
        self._write_db1_database(
            db1_path,
            scene_objects,
            model_name,
            grid_system=grid_system,
            welds=welds,
            bolts=bolts
        )

    def _write_db1_database(
        self,
        db1_path: Path,
        scene_objects: List[Dict[str, Any]],
        model_name: str,
        grid_system: Optional[List[Dict[str, Any]]] = None,
        welds: Optional[List[Dict[str, Any]]] = None,
        bolts: Optional[List[Dict[str, Any]]] = None
    ) -> None:
        """Serialize objects to the gzip OpenBIM sidecar; this is not Tekla's proprietary DB1 binary."""
        header = f"NEXTRUCTURES_OPENBIM_SIDECAR_V1_{model_name}\n"
        records = ["FORMAT:NEXTRUCTURES_OPENBIM_SIDECAR_V1|NATIVE_TEKLA_DB1:FALSE", "[OBJECTS]"]
        for idx, obj in enumerate(scene_objects):
            oid = obj.get('id', idx + 1)
            name = obj.get('name', 'Part')
            otype = obj.get('type', 'BEAM')
            prof = obj.get('profile', 'W14X82')
            mat = obj.get('material', 'A992')
            cls = obj.get('class', '1')
            cx = obj.get('cx', 0.0)
            cy = obj.get('cy', 0.0)
            cz = obj.get('cz', 0.0)
            dx = obj.get('dx', 300.0)
            dy = obj.get('dy', 300.0)
            dz = obj.get('dz', 300.0)
            guid = obj.get('guid', f'tekla-guid-{idx+1:04d}')
            ass_mark = obj.get('assembly_mark', '')
            part_mark = obj.get('part_mark', '')
            main_id = obj.get('main_part_id', '')
            is_main = str(bool(obj.get('is_main_part', False))).upper()

            sp = obj.get('start_point')
            sp_str = f"({sp[0]},{sp[1]},{sp[2]})" if sp and len(sp) == 3 else ""
            ep = obj.get('end_point')
            ep_str = f"({ep[0]},{ep[1]},{ep[2]})" if ep and len(ep) == 3 else ""

            dims_dict = obj.get('dims')
            dims_kv = ""
            if dims_dict and isinstance(dims_dict, dict):
                dims_kv = ";".join(f"{k}={v}" for k, v in dims_dict.items())

            records.append(
                f"OBJECT_ID:{oid}|NAME:{name}|TYPE:{otype}|PROFILE:{prof}|MATERIAL:{mat}|CLASS:{cls}|"
                f"POSITION:({cx},{cy},{cz})|DIMS:({dx},{dy},{dz})|START_POINT:{sp_str}|END_POINT:{ep_str}|"
                f"ASSEMBLY_MARK:{ass_mark}|MAIN_PART_ID:{main_id}|IS_MAIN_PART:{is_main}|PART_MARK:{part_mark}|GUID:{guid}|"
                f"PROF_DIMS:{dims_kv}"
            )

        # Grids section
        if grid_system:
            records.append("[GRIDS]")
            for g in grid_system:
                records.append(
                    f"GRID_ID:{g.get('id', 1)}|LABEL:{g.get('label', '')}|DIR:{g.get('direction', 'X')}|"
                    f"COORD:{g.get('coord', 0.0)}|EXTENTS:({g.get('ext_min', -10000.0)},{g.get('ext_max', 10000.0)})"
                )

        # Welds section
        if welds:
            records.append("[WELDS]")
            for w in welds:
                records.append(
                    f"WELD_ID:{w.get('id', 1)}|MAIN_ID:{w.get('main_part_id', '')}|SEC_ID:{w.get('secondary_part_id', '')}|"
                    f"SIZE:{w.get('size', 6.0)}|TYPE:{w.get('weld_type', 'FILLET')}|SHOP:{str(bool(w.get('is_shop_weld', True))).upper()}|"
                    f"POSITION:({w.get('cx', 0.0)},{w.get('cy', 0.0)},{w.get('cz', 0.0)})"
                )

        # Bolts section
        if bolts:
            records.append("[BOLTS]")
            for b in bolts:
                records.append(
                    f"BOLT_ID:{b.get('id', 1)}|MAIN_ID:{b.get('main_part_id', '')}|SEC_ID:{b.get('secondary_part_id', '')}|"
                    f"DIA:{b.get('diameter', 20.0)}|COUNT:{b.get('bolt_count', 4)}|GRADE:{b.get('grade', 'A325')}|"
                    f"POSITION:({b.get('cx', 0.0)},{b.get('cy', 0.0)},{b.get('cz', 0.0)})"
                )

        data_text = header + "\n".join(records)
        data_bytes = data_text.encode("latin-1", "ignore")
        compressed_bytes = gzip.compress(data_bytes)
        db1_path.write_bytes(compressed_bytes)
