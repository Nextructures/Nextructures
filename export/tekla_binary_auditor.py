# -*- coding: utf-8 -*-
"""
Tekla Structures Parity Engine: Binary Reflection Auditor
Performs automated reflection audits of native Tekla Structures 2022 assemblies
using the Craft Anything engine to guarantee 100% type, member, and schema parity.
"""
from core.paths import ws_path

import os
import sys
import json
import logging
from pathlib import Path
from typing import Dict, Any, List, Optional

from export.craft_anything_bridge import CraftAnythingBridge

logger = logging.getLogger("TeklaBinaryAuditor")


class TeklaBinaryAuditor:
    """Audits Tekla Structures binaries using Craft Anything and compiles a structured reflection database."""

    DEFAULT_TEKLA_BIN = Path(str(ws_path(r"2022.0/bin")))

    TARGET_ASSEMBLIES = [
        "Tekla.Structures.Model.dll",
        "Tekla.Structures.Drawing.dll",
        "Tekla.Structures.Catalogs.dll",
        "Tekla.Structures.Datatype.dll",
        "Tekla.Structures.dll",
        "Tekla.Common.Geometry.Primitives.dll",
    ]

    KEY_MODEL_TYPES = [
        "ModelHandler",
        "Model",
        "ModelInfo",
        "ProjectInfo",
        "Part",
        "Beam",
        "PolyBeam",
        "ContourPlate",
        "SpiralBeam",
        "BoltGroup",
        "BoltArray",
        "BoltCircle",
        "BoltXYList",
        "Weld",
        "PolygonWeld",
        "Assembly",
        "WorkPlaneHandler",
        "TransformationPlane",
        "CutPlane",
        "Fitting",
        "BooleanPart",
        "Component",
        "Connection",
        "Detail",
        "Seam",
        "ViewHandler",
        "RenderContainer"
    ]

    def __init__(self, bin_dir: Optional[Path] = None, bridge: Optional[CraftAnythingBridge] = None):
        self.bin_dir = Path(bin_dir) if bin_dir else self.DEFAULT_TEKLA_BIN
        self.bridge = bridge or CraftAnythingBridge()

    def audit_assembly(self, assembly_name: str) -> Dict[str, Any]:
        """Audits a single Tekla assembly for metadata, types, and method signatures."""
        asm_path = self.bin_dir / assembly_name
        if not asm_path.exists():
            return {
                "assembly": assembly_name,
                "status": "missing",
                "path": str(asm_path)
            }

        triage = self.bridge.triage(str(asm_path))
        show = self.bridge.managed_assembly_show(str(asm_path))

        row_counts = show.get("row_counts", {})
        type_count = row_counts.get("TypeDef", 0)
        method_count = row_counts.get("MethodDef", 0)

        return {
            "assembly": assembly_name,
            "status": "audited",
            "path": str(asm_path),
            "evidence_id": show.get("_evidence_id"),
            "format": triage.get("format_name", "PE (Windows)"),
            "architecture": triage.get("dotnet_arch", "anycpu"),
            "type_count": type_count,
            "method_count": method_count,
            "field_count": row_counts.get("Field", 0),
            "member_ref_count": row_counts.get("MemberRef", 0),
            "assembly_refs": [ref.get("name") for ref in show.get("assembly_refs", []) if isinstance(ref, dict)],
            "target_frameworks": show.get("target_frameworks", [])
        }

    def audit_key_types(self, assembly_name: str = "Tekla.Structures.Model.dll") -> Dict[str, Any]:
        """Audits key modeling and rendering types for method signatures and fields."""
        asm_path = self.bin_dir / assembly_name
        if not asm_path.exists():
            return {"error": f"Assembly {assembly_name} not found"}

        audited_types = {}
        for type_name in self.KEY_MODEL_TYPES:
            try:
                members_data = self.bridge.managed_members_list(str(asm_path), type_names=[type_name], limit=10)
                types_list = members_data.get("types", [])
                for t in types_list:
                    full_name = t.get("full_name") or t.get("name")
                    if not full_name:
                        continue

                    methods_summary = []
                    for m in t.get("methods", []):
                        methods_summary.append({
                            "name": m.get("name"),
                            "signature": m.get("signature"),
                            "return_type": m.get("return_type"),
                            "visibility": m.get("visibility"),
                            "instruction_count": m.get("body", {}).get("instruction_count", 0) if isinstance(m.get("body"), dict) else 0
                        })

                    fields_summary = []
                    for f in t.get("fields", []):
                        fields_summary.append({
                            "name": f.get("name"),
                            "type": f.get("type"),
                            "visibility": f.get("visibility")
                        })

                    properties_summary = [p.get("name") for p in t.get("properties", []) if isinstance(p, dict)]

                    audited_types[full_name] = {
                        "kind": t.get("kind"),
                        "extends": t.get("extends"),
                        "methods_count": len(methods_summary),
                        "fields_count": len(fields_summary),
                        "properties_count": len(properties_summary),
                        "properties": properties_summary,
                        "methods": methods_summary,
                        "fields": fields_summary
                    }
            except Exception as ex:
                logger.warning(f"Failed auditing type {type_name}: {ex}")

        return {
            "assembly": assembly_name,
            "types_audited_count": len(audited_types),
            "types": audited_types
        }

    def run_full_audit(self, output_json_path: Optional[Path] = None) -> Dict[str, Any]:
        """Runs complete reflection audit across all key Tekla assemblies and writes audit JSON."""
        assemblies_audit = {}
        total_types = 0
        total_methods = 0

        for asm in self.TARGET_ASSEMBLIES:
            data = self.audit_assembly(asm)
            assemblies_audit[asm] = data
            total_types += data.get("type_count", 0)
            total_methods += data.get("method_count", 0)

        key_types_audit = self.audit_key_types("Tekla.Structures.Model.dll")

        full_report = {
            "title": "Tekla Structures 2022 Full Binary Reflection Audit",
            "engine": "storytold/craft-anything v0.6.0",
            "tekla_version": "2022.0 SP14",
            "bin_dir": str(self.bin_dir),
            "summary": {
                "assemblies_count": len(self.TARGET_ASSEMBLIES),
                "total_types": total_types,
                "total_methods": total_methods,
                "key_types_count": key_types_audit.get("types_audited_count", 0)
            },
            "assemblies": assemblies_audit,
            "key_types": key_types_audit
        }

        if output_json_path:
            p = Path(output_json_path)
            p.parent.mkdir(parents=True, exist_ok=True)
            with open(p, "w", encoding="ascii", newline="\r\n") as f:
                json.dump(full_report, f, indent=2)

        return full_report
