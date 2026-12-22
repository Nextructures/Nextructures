"""export/eliplan_exporter.py
Tekla Structures 2022 EliPLAN (.eli) Hollow-Core Slab CAM Export Engine.
Generates machine files for automated prestressed hollow-core slab extrusion and diamond saw cutting.
Strictly adheres to Zero-Emoji Policy.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Tuple
import datetime

@dataclass
class HollowCoreSlabData:
    """Prestressed hollow-core slab production parameters."""
    slab_id: int
    piece_mark: str
    length: float                      # mm
    width: float = 1200.0              # standard bed width mm
    thickness: float = 265.0           # mm (e.g. HCS 265)
    concrete_grade: str = "C50/60"
    left_saw_angle_deg: float = 90.0   # 90 = square cut
    right_saw_angle_deg: float = 90.0
    strand_pattern: str = "6x12.5_BOT" # 6 bottom strands 12.5mm
    strand_force_kn: float = 650.0     # total prestressing force
    recesses: List[Dict[str, float]] = field(default_factory=list)

class EliplanExporter:
    """Produces .eli CAM files for Elematic / Echo hollow-core plants."""

    def export_eli_file(
        self,
        project_name: str,
        bed_number: int,
        slabs: List[HollowCoreSlabData],
        casting_date: Optional[str] = None
    ) -> str:
        date_str = casting_date or datetime.date.today().strftime("%d.%m.%Y")
        lines = []
        
        # 1. Header Block
        lines.append("[ELIPLAN_FILE_HEADER]")
        lines.append("VERSION=2.00")
        lines.append(f"PROJECT={project_name}")
        lines.append(f"BED_NUMBER={bed_number}")
        lines.append(f"CASTING_DATE={date_str}")
        lines.append(f"SLAB_COUNT={len(slabs)}")
        lines.append("")

        # 2. Slab Items Block
        current_bed_pos = 0.0
        for s in slabs:
            lines.append("[SLAB]")
            lines.append(f"PIECE_MARK={s.piece_mark}")
            lines.append(f"THICKNESS={s.thickness:.1f}")
            lines.append(f"WIDTH={s.width:.1f}")
            lines.append(f"LENGTH={s.length:.1f}")
            lines.append(f"BED_START_POS={current_bed_pos:.1f}")
            current_bed_pos += s.length + 50.0 # 50mm saw kerf gap between slabs
            lines.append(f"BED_END_POS={current_bed_pos:.1f}")
            lines.append(f"CONCRETE_GRADE={s.concrete_grade}")
            lines.append(f"LEFT_SAW_ANGLE={s.left_saw_angle_deg:.2f}")
            lines.append(f"RIGHT_SAW_ANGLE={s.right_saw_angle_deg:.2f}")
            lines.append(f"STRAND_PATTERN={s.strand_pattern}")
            lines.append(f"STRAND_FORCE_KN={s.strand_force_kn:.1f}")
            
            # Recesses
            if s.recesses:
                lines.append(f"RECESS_COUNT={len(s.recesses)}")
                for r in s.recesses:
                    lines.append(f"RECESS={r.get('x',0):.1f},{r.get('y',0):.1f},{r.get('w',0):.1f},{r.get('l',0):.1f}")
            else:
                lines.append("RECESS_COUNT=0")
            lines.append("[END_SLAB]")
            lines.append("")

        lines.append("[END_OF_FILE]")
        return "\n".join(lines)

eliplan_exporter = EliplanExporter()
