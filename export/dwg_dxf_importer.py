"""
dwg_dxf_importer.py

AutoCAD DXF reference geometry importer using ezdxf.
Reads actual entity coordinates from DXF files and NEVER fabricates placeholder members.
DWG requires external conversion (e.g. ODA File Converter or AutoCAD DXF export).
"""

from pathlib import Path
from typing import Any, Dict, List


class DWGDXFImporter:
    """Reads real 3D geometry from DXF files via ezdxf."""

    def import_file(self, file_path: str) -> Dict[str, Any]:
        p = Path(file_path)
        filename = p.name
        ext = p.suffix.lower()
        objects: List[Dict[str, Any]] = []
        warnings: List[str] = []

        if not p.exists():
            warnings.append(f"File not found: {file_path}")
        elif ext == ".dwg":
            warnings.append(
                f"{filename}: Binary DWG is not natively parsed. "
                "Export to DXF or IFC4 and re-import."
            )
        else:
            try:
                import ezdxf
            except ImportError:
                warnings.append(
                    "Optional dependency 'ezdxf' is not installed. Run: pip install ezdxf"
                )
            else:
                try:
                    doc = ezdxf.readfile(str(p.resolve()))
                    msp = doc.modelspace()
                    oid = 2000
                    for entity in msp:
                        etype = entity.dxftype()
                        layer = str(getattr(entity.dxf, "layer", "0"))
                        if etype == "LINE":
                            s = entity.dxf.start
                            e = entity.dxf.end
                            sp = (float(s.x), float(s.y), float(s.z))
                            ep = (float(e.x), float(e.y), float(e.z))
                            length = ((ep[0] - sp[0]) ** 2 + (ep[1] - sp[1]) ** 2 + (ep[2] - sp[2]) ** 2) ** 0.5
                            if length < 1e-6:
                                continue
                            oid += 1
                            objects.append({
                                "id": oid,
                                "guid": f"dxf-{oid}",
                                "name": f"DXF LINE ({layer})",
                                "type": "REFERENCE_LINE",
                                "layer": layer,
                                "profile": "",
                                "material": "",
                                "class": "4",
                                "start_point": sp,
                                "end_point": ep,
                                "length": length,
                            })
                        elif etype in ("LWPOLYLINE", "POLYLINE"):
                            pts: List[tuple] = []
                            if etype == "LWPOLYLINE":
                                elev = float(getattr(entity.dxf, "elevation", 0.0))
                                pts = [(float(x), float(y), elev) for x, y in entity.get_points("xy")]
                            else:
                                pts = [
                                    (float(v.dxf.location.x), float(v.dxf.location.y), float(v.dxf.location.z))
                                    for v in entity.vertices
                                ]
                            if len(pts) >= 2:
                                oid += 1
                                objects.append({
                                    "id": oid,
                                    "guid": f"dxf-{oid}",
                                    "name": f"DXF {etype} ({layer})",
                                    "type": "REFERENCE_POLYLINE",
                                    "layer": layer,
                                    "profile": "",
                                    "material": "",
                                    "class": "4",
                                    "contour_points": pts,
                                    "start_point": pts[0],
                                    "end_point": pts[-1],
                                })
                        elif etype == "3DFACE":
                            pts = [
                                (float(entity.dxf.vtx0.x), float(entity.dxf.vtx0.y), float(entity.dxf.vtx0.z)),
                                (float(entity.dxf.vtx1.x), float(entity.dxf.vtx1.y), float(entity.dxf.vtx1.z)),
                                (float(entity.dxf.vtx2.x), float(entity.dxf.vtx2.y), float(entity.dxf.vtx2.z)),
                                (float(entity.dxf.vtx3.x), float(entity.dxf.vtx3.y), float(entity.dxf.vtx3.z)),
                            ]
                            oid += 1
                            objects.append({
                                "id": oid,
                                "guid": f"dxf-{oid}",
                                "name": f"DXF 3DFACE ({layer})",
                                "type": "REFERENCE_FACE",
                                "layer": layer,
                                "profile": "",
                                "material": "",
                                "class": "4",
                                "contour_points": pts,
                            })
                    if not objects:
                        warnings.append(f"{filename}: No supported LINE/POLYLINE/3DFACE entities found.")
                except Exception as ex:
                    warnings.append(f"Failed reading DXF '{filename}': {ex}")

        return {
            "source": f"DXF Reference Geometry ({filename})",
            "model_name": p.stem,
            "file_path": file_path,
            "objects_count": len(objects),
            "objects": objects,
            "warnings": warnings,
        }
