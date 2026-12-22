"""
cad_3d_importers.py

3D CAD & Mesh importers for Nextructures.
- OBJSTLImporter: parses real vertices/faces from Wavefront .obj and binary/ASCII .stl files.
- STEPIGESImporter / DGNImporter: honest unsupported handlers (never fabricate fake members).
"""

from __future__ import annotations

import struct
from pathlib import Path
from typing import Any, Dict, List, Tuple


class STEPIGESImporter:
    """Honest handler for ISO STEP / IGES until OCCT backend is enabled."""

    def import_file(self, file_path: str) -> Dict[str, Any]:
        p = Path(file_path)
        ext = p.suffix.upper().lstrip(".")
        return {
            "source": f"{ext} CAD File ({p.name})",
            "model_name": p.stem,
            "file_path": file_path,
            "objects_count": 0,
            "objects": [],
            "warnings": [
                f"{p.name}: Direct {ext} solid parsing requires an OpenCASCADE (OCCT) backend "
                "which is not installed. Export as IFC4 or OBJ/STL for import."
            ],
        }


class OBJSTLImporter:
    """Real mesh parser for Wavefront .obj and ASCII/binary .stl reference files."""

    def _parse_obj(self, path: Path) -> Tuple[List[Tuple[float, float, float]], List[List[int]]]:
        verts: List[Tuple[float, float, float]] = []
        faces: List[List[int]] = []
        for raw in path.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = raw.strip()
            if line.startswith("v "):
                parts = line.split()
                if len(parts) >= 4:
                    verts.append((float(parts[1]), float(parts[2]), float(parts[3])))
            elif line.startswith("f "):
                idx_list: List[int] = []
                for tok in line.split()[1:]:
                    v_tok = tok.split("/")[0]
                    if v_tok:
                        idx = int(v_tok)
                        idx_list.append(idx - 1 if idx > 0 else len(verts) + idx)
                if len(idx_list) >= 3:
                    faces.append(idx_list)
        return verts, faces

    def _parse_stl(self, path: Path) -> Tuple[List[Tuple[float, float, float]], List[List[int]]]:
        raw = path.read_bytes()
        verts: List[Tuple[float, float, float]] = []
        faces: List[List[int]] = []
        if len(raw) >= 84:
            tri_count = struct.unpack_from("<I", raw, 80)[0]
            if 84 + tri_count * 50 == len(raw):
                offset = 84
                for _ in range(tri_count):
                    # skip normal (12 bytes)
                    v1 = struct.unpack_from("<3f", raw, offset + 12)
                    v2 = struct.unpack_from("<3f", raw, offset + 24)
                    v3 = struct.unpack_from("<3f", raw, offset + 36)
                    base = len(verts)
                    verts.extend([v1, v2, v3])
                    faces.append([base, base + 1, base + 2])
                    offset += 50
                return verts, faces

        text = raw.decode("utf-8", errors="ignore")
        tri: List[Tuple[float, float, float]] = []
        for line in text.splitlines():
            s = line.strip()
            if s.startswith("vertex "):
                parts = s.split()
                if len(parts) >= 4:
                    tri.append((float(parts[1]), float(parts[2]), float(parts[3])))
                    if len(tri) == 3:
                        base = len(verts)
                        verts.extend(tri)
                        faces.append([base, base + 1, base + 2])
                        tri = []
        return verts, faces

    def import_file(self, file_path: str) -> Dict[str, Any]:
        p = Path(file_path)
        ext = p.suffix.upper().lstrip(".")
        objects: List[Dict[str, Any]] = []
        warnings: List[str] = []

        if not p.exists():
            warnings.append(f"File not found: {file_path}")
        else:
            try:
                verts, faces = self._parse_obj(p) if ext == "OBJ" else self._parse_stl(p)
                if verts:
                    xs = [v[0] for v in verts]
                    ys = [v[1] for v in verts]
                    zs = [v[2] for v in verts]
                    min_x, max_x = min(xs), max(xs)
                    min_y, max_y = min(ys), max(ys)
                    min_z, max_z = min(zs), max(zs)
                    objects.append({
                        "id": 5001,
                        "guid": f"mesh-{p.stem}",
                        "name": f"{ext} Mesh ({len(verts)} verts, {len(faces)} faces)",
                        "type": "REFERENCE_MESH",
                        "profile": "",
                        "material": "",
                        "class": "8",
                        "cx": (min_x + max_x) / 2.0,
                        "cy": (min_y + max_y) / 2.0,
                        "cz": (min_z + max_z) / 2.0,
                        "dx": max_x - min_x,
                        "dy": max_y - min_y,
                        "dz": max_z - min_z,
                        "mesh_vertices": verts,
                        "mesh_faces": faces,
                    })
                else:
                    warnings.append(f"{p.name}: No vertices found in {ext} file.")
            except Exception as ex:
                warnings.append(f"Failed parsing {ext} file '{p.name}': {ex}")

        return {
            "source": f"3D {ext} Reference Mesh ({p.name})",
            "model_name": p.stem,
            "file_path": file_path,
            "objects_count": len(objects),
            "objects": objects,
            "warnings": warnings,
        }


class DGNImporter:
    """Honest handler for Bentley MicroStation .dgn (never fabricates geometry)."""

    def import_file(self, file_path: str) -> Dict[str, Any]:
        p = Path(file_path)
        return {
            "source": f"MicroStation DGN ({p.name})",
            "model_name": p.stem,
            "file_path": file_path,
            "objects_count": 0,
            "objects": [],
            "warnings": [
                f"{p.name}: Direct MicroStation DGN parsing is not implemented. "
                "Export as IFC4 or DXF and re-import."
            ],
        }
