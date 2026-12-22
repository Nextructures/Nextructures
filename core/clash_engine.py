"""core/clash_engine.py
Tekla Structures 2022 Clash Check Manager Engine (ClashCheck.Interop.dll Parity).
Performs volumetric collision detection, clearance tolerance checking, duplicate identification,
and exports structured HTML clash reports and BCF topic payloads.
Strictly adheres to Zero-Emoji Policy.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Tuple
import math
import json

@dataclass
class ClashSettings:
    """Clash checking tolerance rules and criteria."""
    min_hard_overlap: float = 1.0        # mm (minimum overlap depth to flag as hard clash)
    clearance_tolerance: float = 25.0    # mm (minimum separation distance required)
    check_steel_to_steel: bool = True
    check_steel_to_concrete: bool = True
    check_rebar_to_steel: bool = True
    check_bolts_to_parts: bool = True
    check_duplicates: bool = True

@dataclass
class ClashRecord:
    """Represents an individual detected clash incident."""
    clash_id: int
    clash_type: str                      # "HARD_CLASH", "CLEARANCE_VIOLATION", "DUPLICATE_OBJECT"
    object_1_id: Any
    object_1_mark: str
    object_2_id: Any
    object_2_mark: str
    clash_point: Tuple[float, float, float]
    overlap_depth: float                 # mm (or negative for clearance shortfall)
    overlap_volume_mm3: float
    status: str = "New"                  # "New", "Reviewed", "Approved", "Ignored"

class ClashEngine:
    """Tekla Structures 2022 Clash Check Engine."""

    def __init__(self, settings: Optional[ClashSettings] = None):
        self.settings = settings or ClashSettings()
        self.clashes: List[ClashRecord] = []

    def check_clashes(self, objects: List[Dict[str, Any]]) -> List[ClashRecord]:
        """Runs collision and clearance checking across all objects in list.
        Each object requires: id, mark, bounds: (min_x, min_y, min_z, max_x, max_y, max_z)
        """
        self.clashes = []
        clash_counter = 1
        n = len(objects)

        for i in range(n):
            for j in range(i + 1, n):
                o1 = objects[i]
                o2 = objects[j]
                
                b1 = o1.get("bounds", (0, 0, 0, 0, 0, 0))
                b2 = o2.get("bounds", (0, 0, 0, 0, 0, 0))
                
                # Check for duplicate object
                if self.settings.check_duplicates:
                    if all(abs(b1[k] - b2[k]) < 1.0 for k in range(6)):
                        rec = ClashRecord(
                            clash_id=clash_counter,
                            clash_type="DUPLICATE_OBJECT",
                            object_1_id=o1.get("id"),
                            object_1_mark=o1.get("mark", "Obj1"),
                            object_2_id=o2.get("id"),
                            object_2_mark=o2.get("mark", "Obj2"),
                            clash_point=((b1[0] + b1[3]) / 2.0, (b1[1] + b1[4]) / 2.0, (b1[2] + b1[5]) / 2.0),
                            overlap_depth=0.0,
                            overlap_volume_mm3=(b1[3] - b1[0]) * (b1[4] - b1[1]) * (b1[5] - b1[2]),
                        )
                        self.clashes.append(rec)
                        clash_counter += 1
                        continue

                # Intersection calculation
                overlap_x = min(b1[3], b2[3]) - max(b1[0], b2[0])
                overlap_y = min(b1[4], b2[4]) - max(b1[1], b2[1])
                overlap_z = min(b1[5], b2[5]) - max(b1[2], b2[2])

                if overlap_x > 0 and overlap_y > 0 and overlap_z > 0:
                    # Volumetric overlap
                    min_depth = min(overlap_x, overlap_y, overlap_z)
                    if min_depth >= self.settings.min_hard_overlap:
                        vol = overlap_x * overlap_y * overlap_z
                        center_pt = (
                            max(b1[0], b2[0]) + overlap_x / 2.0,
                            max(b1[1], b2[1]) + overlap_y / 2.0,
                            max(b1[2], b2[2]) + overlap_z / 2.0,
                        )
                        rec = ClashRecord(
                            clash_id=clash_counter,
                            clash_type="HARD_CLASH",
                            object_1_id=o1.get("id"),
                            object_1_mark=o1.get("mark", "Obj1"),
                            object_2_id=o2.get("id"),
                            object_2_mark=o2.get("mark", "Obj2"),
                            clash_point=center_pt,
                            overlap_depth=round(min_depth, 2),
                            overlap_volume_mm3=round(vol, 2),
                        )
                        self.clashes.append(rec)
                        clash_counter += 1
                else:
                    # Clearance check: calculate gap distance along axes
                    gap_x = max(0.0, max(b1[0], b2[0]) - min(b1[3], b2[3]))
                    gap_y = max(0.0, max(b1[1], b2[1]) - min(b1[4], b2[4]))
                    gap_z = max(0.0, max(b1[2], b2[2]) - min(b1[5], b2[5]))
                    dist = math.sqrt(gap_x * gap_x + gap_y * gap_y + gap_z * gap_z)
                    
                    if 0.0 < dist < self.settings.clearance_tolerance:
                        center_pt = (
                            (b1[0] + b2[3]) / 2.0,
                            (b1[1] + b2[4]) / 2.0,
                            (b1[2] + b2[5]) / 2.0,
                        )
                        rec = ClashRecord(
                            clash_id=clash_counter,
                            clash_type="CLEARANCE_VIOLATION",
                            object_1_id=o1.get("id"),
                            object_1_mark=o1.get("mark", "Obj1"),
                            object_2_id=o2.get("id"),
                            object_2_mark=o2.get("mark", "Obj2"),
                            clash_point=center_pt,
                            overlap_depth=round(dist, 2),
                            overlap_volume_mm3=0.0,
                        )
                        self.clashes.append(rec)
                        clash_counter += 1

        return self.clashes

    def generate_html_report(self, title: str = "Tekla Clash Check Report") -> str:
        """Generates an HTML report summarizing detected clashes."""
        hard_count = sum(1 for c in self.clashes if c.clash_type == "HARD_CLASH")
        clear_count = sum(1 for c in self.clashes if c.clash_type == "CLEARANCE_VIOLATION")
        dup_count = sum(1 for c in self.clashes if c.clash_type == "DUPLICATE_OBJECT")

        rows = []
        for c in self.clashes:
            color = "#ef4444" if c.clash_type == "HARD_CLASH" else "#f59e0b" if c.clash_type == "CLEARANCE_VIOLATION" else "#6366f1"
            rows.append(
                f"<tr>"
                f"<td>{c.clash_id}</td>"
                f"<td style='color:{color};font-weight:bold;'>{c.clash_type}</td>"
                f"<td>{c.object_1_mark}</td>"
                f"<td>{c.object_2_mark}</td>"
                f"<td>{c.overlap_depth:.1f} mm</td>"
                f"<td>{c.overlap_volume_mm3:.1f} mm3</td>"
                f"<td>({c.clash_point[0]:.1f}, {c.clash_point[1]:.1f}, {c.clash_point[2]:.1f})</td>"
                f"<td>{c.status}</td>"
                f"</tr>"
            )
        table_body = "\n".join(rows)

        html = f"""<!DOCTYPE html>
<html>
<head>
<title>{title}</title>
<style>
body {{ font-family: Segoe UI, sans-serif; margin: 20px; background: #0f172a; color: #f8fafc; }}
h1 {{ color: #38bdf8; }}
.summary {{ display: flex; gap: 20px; margin-bottom: 20px; }}
.card {{ background: #1e293b; padding: 15px 25px; border-radius: 8px; border: 1px solid #334155; }}
.card h3 {{ margin: 0; font-size: 14px; color: #94a3b8; }}
.card p {{ margin: 5px 0 0; font-size: 24px; font-weight: bold; }}
table {{ width: 100%; border-collapse: collapse; background: #1e293b; border-radius: 8px; overflow: hidden; }}
th, td {{ padding: 10px 15px; text-align: left; border-bottom: 1px solid #334155; font-size: 13px; }}
th {{ background: #0f172a; color: #94a3b8; font-weight: 600; }}
</style>
</head>
<body>
<h1>{title}</h1>
<div class="summary">
  <div class="card"><h3>Total Clashes</h3><p>{len(self.clashes)}</p></div>
  <div class="card"><h3>Hard Clashes</h3><p style="color:#ef4444">{hard_count}</p></div>
  <div class="card"><h3>Clearance Violations</h3><p style="color:#f59e0b">{clear_count}</p></div>
  <div class="card"><h3>Duplicates</h3><p style="color:#6366f1">{dup_count}</p></div>
</div>
<table>
<thead>
<tr>
<th>ID</th><th>Type</th><th>Object 1</th><th>Object 2</th><th>Depth / Clearance</th><th>Overlap Volume</th><th>Point (X,Y,Z)</th><th>Status</th>
</tr>
</thead>
<tbody>
{table_body}
</tbody>
</table>
</body>
</html>"""
        return html

    def generate_bcf_topic(self, clash: ClashRecord) -> Dict[str, Any]:
        """Generates a BCF 2.1 compatible topic dictionary for Trimble Connect integration."""
        return {
            "topic": {
                "guid": f"clash-{clash.clash_id:04d}",
                "topic_type": "Clash",
                "topic_status": clash.status,
                "title": f"{clash.clash_type}: {clash.object_1_mark} vs {clash.object_2_mark}",
                "description": f"Detected {clash.clash_type} with {clash.overlap_depth} mm overlap at coordinates {clash.clash_point}.",
            },
            "viewpoint": {
                "camera_view_point": {
                    "x": clash.clash_point[0] + 1000.0,
                    "y": clash.clash_point[1] + 1000.0,
                    "z": clash.clash_point[2] + 1000.0,
                },
                "camera_direction": {
                    "x": -0.577, "y": -0.577, "z": -0.577
                },
                "camera_up_vector": {
                    "x": 0.0, "y": 0.0, "z": 1.0
                },
                "components": [
                    {"ifc_guid": str(clash.object_1_id)},
                    {"ifc_guid": str(clash.object_2_id)},
                ]
            }
        }

clash_engine = ClashEngine()
