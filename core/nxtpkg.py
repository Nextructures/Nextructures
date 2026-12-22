"""
core/nxtpkg.py

Canonical lossless open interchange package (.nxtpkg v1.0) for Nextructures.
Designed for reliable bidirectional Tekla Structures <-> Nextructures exchange
via both zero-plugin workflows (streaming Akit C# macro + IFC4) and the optional
companion Tekla Open API plugin.

Container layout (ZIP):
  - manifest.json  (format metadata, version, counts, sha256 of model.json)
  - model.json     (normalized structural BIM graph in millimeters)
"""

from __future__ import annotations

import hashlib
import json
import math
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

NXTPKG_FORMAT = "NXTPKG"
NXTPKG_VERSION = "1.0"


def _is_finite(v: Any) -> bool:
    try:
        return math.isfinite(float(v))
    except (TypeError, ValueError):
        return False


def _as_vec3(value: Any, default: Optional[Tuple[float, float, float]] = None) -> Optional[List[float]]:
    if isinstance(value, (list, tuple)) and len(value) == 3:
        if all(_is_finite(x) for x in value):
            return [float(value[0]), float(value[1]), float(value[2])]
    if isinstance(value, dict) and all(k in value for k in ("x", "y", "z")):
        vals = (value["x"], value["y"], value["z"])
        if all(_is_finite(x) for x in vals):
            return [float(vals[0]), float(vals[1]), float(vals[2])]
    if isinstance(value, dict) and all(k in value for k in ("X", "Y", "Z")):
        vals = (value["X"], value["Y"], value["Z"])
        if all(_is_finite(x) for x in vals):
            return [float(vals[0]), float(vals[1]), float(vals[2])]
    return list(default) if default is not None else None


def normalize_scene_to_nxtpkg(
    scene_objects: List[Dict[str, Any]],
    model_name: str = "Nextructures_Model",
    project_info: Optional[Dict[str, Any]] = None,
    grids: Optional[List[Dict[str, Any]]] = None,
    welds: Optional[List[Dict[str, Any]]] = None,
    bolts: Optional[List[Dict[str, Any]]] = None,
    assemblies: Optional[List[Dict[str, Any]]] = None,
    rebar: Optional[List[Dict[str, Any]]] = None,
    components: Optional[List[Dict[str, Any]]] = None,
    booleans: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """Normalize internal scene dictionaries into the canonical .nxtpkg v1.0 schema."""
    parts: List[Dict[str, Any]] = []
    norm_booleans: List[Dict[str, Any]] = list(booleans or [])
    norm_bolts: List[Dict[str, Any]] = list(bolts or [])
    norm_welds: List[Dict[str, Any]] = list(welds or [])
    norm_rebar: List[Dict[str, Any]] = list(rebar or [])

    for idx, obj in enumerate(scene_objects, 1):
        if not isinstance(obj, dict):
            continue
        raw_type = str(obj.get("type", "BEAM") or "BEAM").upper()
        oid = obj.get("id", idx)

        if raw_type in ("WELD", "SHOP_WELD", "SITE_WELD"):
            norm_welds.append(dict(obj))
            continue
        if raw_type in ("BOLT", "BOLT_GROUP", "BOLTGROUP", "BOLTARRAY", "BOLT_ARRAY"):
            norm_bolts.append(dict(obj))
            continue
        if raw_type in ("FITTING", "CUT", "CUTPLANE", "CUT_PLANE", "COPE", "BOOLEAN_PART"):
            norm_booleans.append(dict(obj))
            continue
        if "REBAR" in raw_type:
            norm_rebar.append(dict(obj))
            continue

        cx = float(obj.get("cx", 0.0) or 0.0) if _is_finite(obj.get("cx", 0.0)) else 0.0
        cy = float(obj.get("cy", 0.0) or 0.0) if _is_finite(obj.get("cy", 0.0)) else 0.0
        cz = float(obj.get("cz", 0.0) or 0.0) if _is_finite(obj.get("cz", 0.0)) else 0.0
        dx = float(obj.get("dx", 0.0) or 0.0) if _is_finite(obj.get("dx", 0.0)) else 0.0
        dy = float(obj.get("dy", 0.0) or 0.0) if _is_finite(obj.get("dy", 0.0)) else 0.0
        dz = float(obj.get("dz", 0.0) or 0.0) if _is_finite(obj.get("dz", 0.0)) else 0.0

        sp = _as_vec3(obj.get("start_point"))
        ep = _as_vec3(obj.get("end_point"))
        if (sp is None or ep is None) and raw_type not in ("PLATE", "CONTOUR_PLATE", "BASEPLATE", "ENDPLATE", "GUSSET", "STIFFENER"):
            if "COLUMN" in raw_type:
                half = abs(dz) / 2.0 or abs(float(obj.get("length", 3000.0) or 3000.0)) / 2.0
                sp = [cx, cy, cz - half]
                ep = [cx, cy, cz + half]
            else:
                half = abs(dx) / 2.0 or abs(float(obj.get("length", 3000.0) or 3000.0)) / 2.0
                sp = [cx - half, cy, cz]
                ep = [cx + half, cy, cz]

        contour_raw = obj.get("contour_points") or []
        contour_pts: List[Dict[str, Any]] = []
        for pt in contour_raw:
            vec = _as_vec3(pt)
            if vec is not None:
                entry: Dict[str, Any] = {"point": vec}
                if isinstance(pt, dict) and "chamfer" in pt:
                    entry["chamfer"] = pt["chamfer"]
                contour_pts.append(entry)

        # Inline attached booleans / fasteners
        for fit in obj.get("fittings") or []:
            b = dict(fit)
            b.setdefault("type", "FITTING")
            b.setdefault("father_id", oid)
            norm_booleans.append(b)
        for cut in (obj.get("cuts") or obj.get("copes") or []):
            b = dict(cut)
            b.setdefault("type", "CUT_PLANE")
            b.setdefault("father_id", oid)
            norm_booleans.append(b)
        for w in obj.get("welds") or []:
            norm_welds.append(dict(w))
        for b in obj.get("bolts") or []:
            norm_bolts.append(dict(b))

        parts.append({
            "id": oid,
            "guid": str(obj.get("guid") or f"nxt-{oid}"),
            "type": raw_type,
            "name": str(obj.get("name") or f"{raw_type} #{oid}"),
            "profile": str(obj.get("profile") or ""),
            "material": str(obj.get("material") or ""),
            "class": str(obj.get("class") or "1"),
            "finish": str(obj.get("finish") or ""),
            "phase": int(obj.get("phase", 1) or 1),
            "start_point": sp,
            "end_point": ep,
            "center": [cx, cy, cz],
            "dims": [dx, dy, dz],
            "profile_dims": obj.get("dims") if isinstance(obj.get("dims"), dict) else {},
            "contour_points": contour_pts,
            "position": obj.get("position") if isinstance(obj.get("position"), dict) else {},
            "start_offset": obj.get("start_offset") if isinstance(obj.get("start_offset"), dict) else {},
            "end_offset": obj.get("end_offset") if isinstance(obj.get("end_offset"), dict) else {},
            "part_prefix": str(obj.get("part_prefix") or ""),
            "part_start_number": int(obj.get("part_start_number", obj.get("part_start_no", 1)) or 1),
            "part_mark": str(obj.get("part_mark") or ""),
            "assembly_prefix": str(obj.get("assembly_prefix") or ""),
            "assembly_start_number": int(obj.get("assembly_start_number", obj.get("assembly_start_no", 1)) or 1),
            "assembly_mark": str(obj.get("assembly_mark") or ""),
            "main_part_id": obj.get("main_part_id"),
            "is_main_part": bool(obj.get("is_main_part", False)),
            "source_ifc": str(obj.get("source_ifc") or ""),
            "udas": obj.get("udas") if isinstance(obj.get("udas"), dict) else {},
        })

    return {
        "schema": f"{NXTPKG_FORMAT}_V{NXTPKG_VERSION}",
        "units": "mm",
        "project_info": dict(project_info or {"name": model_name}),
        "grids": list(grids or []),
        "parts": parts,
        "booleans": norm_booleans,
        "bolts": norm_bolts,
        "welds": norm_welds,
        "rebar": norm_rebar,
        "assemblies": list(assemblies or []),
        "components": list(components or []),
    }


def validate_nxtpkg_data(data: Dict[str, Any]) -> Dict[str, Any]:
    """Validate structural integrity of an .nxtpkg dictionary without mutating it."""
    errors: List[str] = []
    warnings: List[str] = []
    part_ids = set()
    for p in data.get("parts", []):
        pid = p.get("id")
        if pid is None:
            errors.append("Part missing required 'id'.")
            continue
        if pid in part_ids:
            warnings.append(f"Duplicate part id: {pid}")
        part_ids.add(pid)
        sp, ep = p.get("start_point"), p.get("end_point")
        if sp and ep and len(sp) == 3 and len(ep) == 3:
            dist = math.sqrt(sum((float(ep[i]) - float(sp[i])) ** 2 for i in range(3)))
            if dist < 1e-3:
                warnings.append(f"Zero-length part id={pid} ({p.get('name', '')})")
        if not p.get("profile"):
            warnings.append(f"Part id={pid} missing profile.")

    for w in data.get("welds", []):
        mid = w.get("main_part_id", w.get("main_id"))
        sid = w.get("secondary_part_id", w.get("secondary_id"))
        if mid not in part_ids or sid not in part_ids:
            warnings.append(f"Weld references missing part id(s): main={mid}, secondary={sid}")

    for b in data.get("bolts", []):
        p1 = b.get("part_to_be_bolted_id", b.get("primary_id", b.get("main_part_id")))
        p2 = b.get("part_to_bolt_to_id", b.get("secondary_id", b.get("secondary_part_id")))
        if p1 is not None and p1 not in part_ids:
            warnings.append(f"Bolt group references missing primary part id={p1}")
        if p2 is not None and p2 not in part_ids:
            warnings.append(f"Bolt group references missing secondary part id={p2}")

    return {"valid": len(errors) == 0, "errors": errors, "warnings": warnings}


def write_nxtpkg(
    output_path: str | Path,
    scene_objects: List[Dict[str, Any]],
    model_name: Optional[str] = None,
    **kwargs: Any,
) -> Path:
    """Write a canonical .nxtpkg ZIP archive."""
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    name = model_name or out.stem
    payload = normalize_scene_to_nxtpkg(scene_objects, model_name=name, **kwargs)
    model_bytes = json.dumps(payload, indent=2, ensure_ascii=False).encode("utf-8")
    digest = hashlib.sha256(model_bytes).hexdigest()

    manifest = {
        "format": NXTPKG_FORMAT,
        "version": NXTPKG_VERSION,
        "model_name": name,
        "generator": "Nextructures OpenBIM (MIT)",
        "native_tekla_db1": False,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "model_sha256": digest,
        "counts": {
            "parts": len(payload["parts"]),
            "booleans": len(payload["booleans"]),
            "bolts": len(payload["bolts"]),
            "welds": len(payload["welds"]),
            "rebar": len(payload["rebar"]),
            "assemblies": len(payload["assemblies"]),
            "grids": len(payload["grids"]),
        },
    }
    manifest_bytes = json.dumps(manifest, indent=2).encode("utf-8")

    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("manifest.json", manifest_bytes)
        zf.writestr("model.json", model_bytes)
    return out


def read_nxtpkg(package_path: str | Path) -> Dict[str, Any]:
    """Read and verify a .nxtpkg ZIP archive."""
    pkg = Path(package_path)
    with zipfile.ZipFile(pkg, "r") as zf:
        manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
        model_bytes = zf.read("model.json")
    expected = manifest.get("model_sha256")
    actual = hashlib.sha256(model_bytes).hexdigest()
    if expected and expected != actual:
        raise ValueError(f"Checksum mismatch in {pkg.name}: expected {expected}, got {actual}")
    data = json.loads(model_bytes.decode("utf-8"))
    data["manifest"] = manifest
    return data
