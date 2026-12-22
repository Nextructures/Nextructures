"""export/mis_erp_exporter.py
Tekla Structures 2022 Production MIS / ERP Integration Engine.
Exports KISS (.kss) and STRUMIS / Steel Projects XML fabrication management files.
Strictly adheres to Zero-Emoji Policy.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Tuple
import datetime

@dataclass
class MisAssemblyItem:
    """Assembly and piece marks for MIS production tracking."""
    assembly_mark: str
    quantity: int
    main_profile: str
    steel_grade: str
    weight_kg: float
    parts: List[Dict[str, Any]] = field(default_factory=list)

class MisErpExporter:
    """Exports KISS (.kss) and STRUMIS XML formats for fabrication ERP software."""

    def export_kiss_file(
        self,
        job_number: str,
        project_title: str,
        assemblies: List[MisAssemblyItem]
    ) -> str:
        """Exports standard KISS (.kss) format for FabTrol / FabSuite."""
        now_str = datetime.date.today().strftime("%m/%d/%Y")
        lines = []
        
        # Header
        lines.append(f"H,{job_number},{project_title},OpenBIM Tekla Parity,{now_str}")
        
        for assy in assemblies:
            # Assembly Record
            lines.append(f"A,{assy.assembly_mark},{assy.quantity},{assy.main_profile},{assy.steel_grade},{assy.weight_kg:.1f}")
            for p in assy.parts:
                p_mark = p.get("mark", "p1")
                qty = p.get("qty", 1)
                prof = p.get("profile", "PL10")
                mat = p.get("material", "S355JR")
                length = p.get("length", 100.0)
                wt = p.get("weight_kg", 5.0)
                lines.append(f"P,{assy.assembly_mark},{p_mark},{qty},{prof},{mat},{length:.1f},{wt:.1f}")
                
        lines.append("END")
        return "\n".join(lines)

    def export_strumis_xml(
        self,
        job_number: str,
        project_title: str,
        assemblies: List[MisAssemblyItem]
    ) -> str:
        """Exports STRUMIS XML format."""
        lines = [
            '<?xml version="1.0" encoding="utf-8"?>',
            f'<STRUMIS_EXPORT Job="{job_number}" Title="{project_title}">',
            '  <Assemblies>',
        ]
        for a in assemblies:
            lines.append(f'    <Assembly Mark="{a.assembly_mark}" Qty="{a.quantity}" WeightKg="{a.weight_kg:.1f}" Profile="{a.main_profile}" Grade="{a.steel_grade}">')
            for p in a.parts:
                lines.append(f'      <Part Mark="{p.get("mark","p1")}" Qty="{p.get("qty",1)}" Profile="{p.get("profile","")}" Length="{p.get("length",0):.1f}" Weight="{p.get("weight_kg",0):.1f}" />')
            lines.append('    </Assembly>')
        lines.append('  </Assemblies>')
        lines.append('</STRUMIS_EXPORT>')
        return "\n".join(lines)

mis_erp_exporter = MisErpExporter()
