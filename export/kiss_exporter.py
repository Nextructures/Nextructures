"""
export/kiss_exporter.py

Universal KISS (.kss) MIS Exporter for OpenBIM / NexTructures.
Produces standard Keep It Simple, Steel (.kss) ASCII interchange files compatible
with steel fabrication management & ERP systems:
- Tekla PowerFab (formerly FabSuite)
- StruMIS
- FabTrol Pro
- Steel Projects
- Romac / Steel Logic

Standard sections:
- *HEADER*: Project metadata, job number, revision, detailing firm, software version.
- *PART*: Detailed single-part cut list (mark, qty, profile, grade, length, unit wt, total wt, phase, drawing, remark).
- *BOLT*: Fastener schedules (diameter, grade/standard, grip length, qty, shop/field installation, remark).
- *ASSEMBLY*: Fabricated shipping mark schedules (assembly mark, qty, main part mark, total assembly wt, drawing, phase, component breakdown).
- *END*: Standard termination record.
"""

from __future__ import annotations

import os
import re
from datetime import date
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Union

from core.assembly_numbering import AssemblyNumberingEngine


class KISSExporter:
    """
    Standard KISS (.kss) ASCII File Exporter for Steel MIS / ERP Systems.
    """

    def __init__(self, numbering_engine: Optional[AssemblyNumberingEngine] = None):
        self.numbering_engine = numbering_engine or AssemblyNumberingEngine()

    def generate_kiss_string(
        self,
        scene_objects: Sequence[Any],
        project_info: Optional[Dict[str, Any]] = None,
        bolts: Optional[Sequence[Dict[str, Any]]] = None,
    ) -> str:
        """
        Generates full KISS (.kss) ASCII content string from scene objects and bolt data.
        """
        info = {
            "project_name": "OpenBIM Structural Project",
            "job_number": "JOB-2026-001",
            "client": "Standard Fabrication Client",
            "revision": "0",
            "date": date.today().isoformat(),
            "detailer": "NexTructures Engineering",
            "software": "NexTructures OpenBIM v2026.1",
        }
        if project_info:
            info.update(project_info)

        # Normalize scene objects
        normalized_objects: List[Dict[str, Any]] = []
        for obj in scene_objects:
            if isinstance(obj, dict):
                normalized_objects.append(dict(obj))
            else:
                # StructuralElement
                e_type = getattr(obj, "element_type", "BEAM")
                e_type_str = e_type.name if hasattr(e_type, "name") else str(e_type)
                normalized_objects.append({
                    "id": getattr(obj, "id", 0),
                    "name": getattr(obj, "name", "ELEMENT"),
                    "type": e_type_str,
                    "profile": getattr(obj, "profile_string", "HEA300"),
                    "material": getattr(obj, "material_string", "S355JR"),
                    "part_mark": getattr(obj, "_part_mark", ""),
                    "dx": getattr(obj, "length", 0.0),
                    "dy": 0.0,
                    "dz": 0.0,
                })

        # Ensure numbering is assigned
        needs_numbering = any(not o.get("part_mark") for o in normalized_objects)
        if needs_numbering:
            self.numbering_engine.assign_numbering(normalized_objects)

        bom_summary = self.numbering_engine.get_bom_summary(normalized_objects)
        part_items = [b for b in bom_summary if b["mark_type"] == "PART"]
        assembly_items = [b for b in bom_summary if b["mark_type"] == "ASSEMBLY"]

        # Collect bolts from parameter or scene_objects
        collected_bolts: List[Dict[str, Any]] = []
        if bolts:
            collected_bolts.extend(bolts)
        for obj in normalized_objects:
            if "bolts" in obj and isinstance(obj["bolts"], list):
                collected_bolts.extend(obj["bolts"])
            elif "bolt_groups" in obj and isinstance(obj["bolt_groups"], list):
                for bg in obj["bolt_groups"]:
                    collected_bolts.append({
                        "diameter": bg.get("size") or bg.get("bolt_size") or "M20",
                        "grade": bg.get("standard") or bg.get("grade") or "A325N",
                        "length": bg.get("length") or 65.0,
                        "quantity": bg.get("count") or bg.get("quantity") or 4,
                        "location": bg.get("location") or "SHOP",
                        "description": bg.get("description") or f"Bolts for {obj.get('part_mark', '')}",
                    })

        lines: List[str] = []

        # 1. *HEADER*
        lines.extend([
            "*HEADER*",
            f"PROJECT, {info['project_name']}",
            f"PROJECT NUMBER, {info['job_number']}",
            f"CLIENT, {info['client']}",
            f"REVISION, {info['revision']}",
            f"DATE, {info['date']}",
            f"DETAILER, {info['detailer']}",
            f"SOFTWARE, {info['software']}",
            "",
        ])

        # 2. *PART*
        lines.append("*PART*")
        lines.append("# Mark, Quantity, Profile, Grade, Length, UnitWeight, TotalWeight, Phase, Drawing, Remark")
        for p in part_items:
            mark = p["mark"]
            qty = p["quantity"]
            profile = p["profile"]
            grade = p["material"]
            length = f"{p['length']:.1f}"
            unit_wt = f"{p['unit_weight']:.2f}"
            tot_wt = f"{p['total_weight']:.2f}"
            phase = "1"
            drawing = f"D-{mark.upper()}"
            remark = p["name"] or "STEEL PART"
            lines.append(f"{mark}, {qty}, {profile}, {grade}, {length}, {unit_wt}, {tot_wt}, {phase}, {drawing}, {remark}")
        lines.append("")

        # 3. *BOLT*
        lines.append("*BOLT*")
        lines.append("# Diameter, Grade, Length, Quantity, Location, Description")
        if collected_bolts:
            # Group identical bolts
            bolt_groups: Dict[tuple, int] = {}
            bolt_meta: Dict[tuple, Dict[str, Any]] = {}
            for b in collected_bolts:
                dia = str(b.get("diameter") or b.get("size") or "M20")
                grd = str(b.get("grade") or b.get("standard") or "A325N")
                lng = float(b.get("length") or 65.0)
                loc = str(b.get("location") or "SHOP").upper()
                desc = str(b.get("description") or "FASTENER")
                qty = int(b.get("quantity") or b.get("count") or 1)
                key = (dia, grd, round(lng, 1), loc)
                bolt_groups[key] = bolt_groups.get(key, 0) + qty
                bolt_meta[key] = {"desc": desc}

            for (dia, grd, lng, loc), qty in sorted(bolt_groups.items()):
                desc = bolt_meta[(dia, grd, lng, loc)]["desc"]
                lines.append(f"{dia}, {grd}, {lng:.1f}, {qty}, {loc}, {desc}")
        else:
            # Default empty reminder line
            lines.append("# (No structural fasteners recorded)")
        lines.append("")

        # 4. *ASSEMBLY*
        lines.append("*ASSEMBLY*")
        lines.append("# AssemblyMark, Quantity, MainPartMark, TotalWeight, Drawing, Phase, Components")
        for a in assembly_items:
            ass_mark = a["mark"]
            qty = a["quantity"]
            main_part = a.get("main_part_mark") or ass_mark.lower()
            tot_wt = f"{a['total_weight']:.2f}"
            drawing = f"A-{ass_mark}"
            phase = "1"
            comp_dict = a.get("components_summary", {})
            comps_str = "; ".join([f"{k}:{v}" for k, v in comp_dict.items()]) if comp_dict else f"{main_part}:1"
            lines.append(f"{ass_mark}, {qty}, {main_part}, {tot_wt}, {drawing}, {phase}, {comps_str}")
        lines.append("")

        # 5. *END*
        lines.extend([
            "*END*",
            "",
        ])

        return "\n".join(lines)


def generate_kiss_string(
    scene_objects: Sequence[Any],
    project_info: Optional[Dict[str, Any]] = None,
    bolts: Optional[Sequence[Dict[str, Any]]] = None,
) -> str:
    """Convenience function: generates KISS ASCII file content string."""
    exporter = KISSExporter()
    return exporter.generate_kiss_string(scene_objects, project_info, bolts)


def export_to_kiss(
    scene_objects: Sequence[Any],
    output_path: Union[str, Path],
    project_info: Optional[Dict[str, Any]] = None,
    bolts: Optional[Sequence[Dict[str, Any]]] = None,
) -> str:
    """
    Exports scene objects and bolt schedules to a standard .kss file.
    Creates parent directories if necessary and returns the absolute file path.
    """
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    kss_str = generate_kiss_string(scene_objects, project_info, bolts)
    with open(path, "w", encoding="utf-8", errors="replace") as f:
        f.write(kss_str)
    return str(path.resolve())


def parse_kiss_file(file_path: Union[str, Path]) -> Dict[str, Any]:
    """
    Parses a standard .kss (KISS) file into structured header, part, bolt, and assembly records.
    Useful for verification, transmittal audits, and bidirectional MIS synchronization.
    """
    with open(file_path, "r", encoding="utf-8", errors="replace") as f:
        content = f.read()

    result: Dict[str, Any] = {
        "header": {},
        "parts": [],
        "bolts": [],
        "assemblies": [],
    }

    current_section = ""
    for raw_line in content.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue

        if line.startswith("*") and line.endswith("*"):
            current_section = line[1:-1].upper()
            continue

        if current_section == "HEADER":
            if "," in line:
                key, val = line.split(",", 1)
                result["header"][key.strip().upper()] = val.strip()
        elif current_section == "PART":
            tokens = [t.strip() for t in line.split(",")]
            if len(tokens) >= 7:
                result["parts"].append({
                    "mark": tokens[0],
                    "quantity": int(tokens[1]),
                    "profile": tokens[2],
                    "grade": tokens[3],
                    "length": float(tokens[4]),
                    "unit_weight": float(tokens[5]),
                    "total_weight": float(tokens[6]),
                    "phase": tokens[7] if len(tokens) > 7 else "1",
                    "drawing": tokens[8] if len(tokens) > 8 else "",
                    "remark": tokens[9] if len(tokens) > 9 else "",
                })
        elif current_section == "BOLT":
            tokens = [t.strip() for t in line.split(",")]
            if len(tokens) >= 4:
                result["bolts"].append({
                    "diameter": tokens[0],
                    "grade": tokens[1],
                    "length": float(tokens[2]),
                    "quantity": int(tokens[3]),
                    "location": tokens[4] if len(tokens) > 4 else "SHOP",
                    "description": tokens[5] if len(tokens) > 5 else "",
                })
        elif current_section == "ASSEMBLY":
            tokens = [t.strip() for t in line.split(",")]
            if len(tokens) >= 4:
                result["assemblies"].append({
                    "mark": tokens[0],
                    "quantity": int(tokens[1]),
                    "main_part_mark": tokens[2],
                    "total_weight": float(tokens[3]),
                    "drawing": tokens[4] if len(tokens) > 4 else "",
                    "phase": tokens[5] if len(tokens) > 5 else "1",
                    "components": tokens[6] if len(tokens) > 6 else "",
                })

    return result
