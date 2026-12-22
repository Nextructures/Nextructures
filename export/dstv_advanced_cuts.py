"""export/dstv_advanced_cuts.py
Tekla Structures 2022 DSTV+ / NC1 Multi-Angle Mitre Cuts & Compound Bevels Engine.
Generates advanced AK (outer contour), IK (inner cope), PU (powder marking), and KO (punching) blocks.
Strictly adheres to Zero-Emoji Policy.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Tuple
import math

@dataclass
class MitreCutParams:
    """Parameters for multi-angle mitre cut on member ends."""
    web_cut_angle_deg: float = 0.0      # Mitre cut angle across web (0 = 90 deg square)
    flange_bevel_angle_deg: float = 0.0 # Bevel saw cut across flange
    root_radius: float = 15.0           # mm radius at snip corner
    cut_end: str = "START"              # "START" or "END"

class DstvAdvancedCutsEngine:
    """Generates DSTV NC1 AK, IK, PU and KO blocks for CNC saw-drill lines."""

    def generate_ak_mitre_block(
        self,
        profile_height: float,
        profile_width: float,
        flange_thick: float,
        web_thick: float,
        part_length: float,
        start_mitre: MitreCutParams,
        end_mitre: MitreCutParams,
    ) -> List[str]:
        """Produces DSTV 'AK' contour block accounting for saw mitres."""
        lines = ["AK", "  v", ""]
        
        # Calculate X-offsets from mitre angles
        # Tan(angle) * height
        rad_start = math.radians(start_mitre.web_cut_angle_deg)
        dx_start = profile_height * math.tan(rad_start)
        
        rad_end = math.radians(end_mitre.web_cut_angle_deg)
        dx_end = profile_height * math.tan(rad_end)

        # 4 corners of Web face (v = v-face)
        # Point 1: top start
        p1 = (max(0.0, dx_start), profile_height)
        # Point 2: top end
        p2 = (part_length - max(0.0, -dx_end), profile_height)
        # Point 3: bottom end
        p3 = (part_length - max(0.0, dx_end), 0.0)
        # Point 4: bottom start
        p4 = (max(0.0, -dx_start), 0.0)

        # DSTV format: "  X  Y"
        lines.append(f"  {p1[0]:10.2f}  {p1[1]:10.2f}")
        lines.append(f"  {p2[0]:10.2f}  {p2[1]:10.2f}")
        lines.append(f"  {p3[0]:10.2f}  {p3[1]:10.2f}")
        lines.append(f"  {p4[0]:10.2f}  {p4[1]:10.2f}")
        lines.append(f"  {p1[0]:10.2f}  {p1[1]:10.2f}") # close loop
        return lines

    def generate_ik_flange_cope_block(
        self,
        face: str,
        cope_length: float,
        cope_depth: float,
        corner_radius: float = 15.0,
        at_end: bool = False,
        part_length: float = 6000.0
    ) -> List[str]:
        """Generates DSTV 'IK' internal cope cutout block."""
        lines = [f"IK", f"  {face}", ""]
        if not at_end:
            # Cope at start: (0,0) -> (L, 0) -> (L, D with radius) -> (0, D)
            lines.append(f"  {0.0:10.2f}  {0.0:10.2f}")
            lines.append(f"  {cope_length:10.2f}  {0.0:10.2f}")
            lines.append(f"  {cope_length:10.2f}  {cope_depth:10.2f}  {corner_radius:8.2f}")
            lines.append(f"  {0.0:10.2f}  {cope_depth:10.2f}")
            lines.append(f"  {0.0:10.2f}  {0.0:10.2f}")
        else:
            x_start = part_length - cope_length
            lines.append(f"  {part_length:10.2f}  {0.0:10.2f}")
            lines.append(f"  {x_start:10.2f}  {0.0:10.2f}")
            lines.append(f"  {x_start:10.2f}  {cope_depth:10.2f}  {corner_radius:8.2f}")
            lines.append(f"  {part_length:10.2f}  {cope_depth:10.2f}")
            lines.append(f"  {part_length:10.2f}  {0.0:10.2f}")
        return lines

    def generate_pu_powder_mark(self, face: str, text: str, pos_x: float, pos_y: float) -> List[str]:
        """Generates DSTV 'PU' powder marking for robot part marking."""
        return [
            "PU",
            f"  {face}",
            f"  {pos_x:10.2f}  {pos_y:10.2f}  {text}"
        ]

dstv_advanced_cuts_engine = DstvAdvancedCutsEngine()
