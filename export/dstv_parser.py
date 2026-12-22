import re

def _clean_float(tok: str, default: float = 0.0) -> float:
    m = re.search(r'[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?', tok)
    return float(m.group(0)) if m else default

import os
from .dstv_exporter import (
    DSTVPartData, DSTVHole, DSTVContourPoint, DSTVContour, DSTVSlot, DSTVMarking
)

class DSTVParser:
    """
    Parses DSTV NC1 format files into DSTVPartData objects.
    """
    def parse_file(self, filepath: str) -> DSTVPartData:
        with open(filepath, 'r', encoding='ascii', errors='ignore') as f:
            raw_lines = [l.rstrip('\r\n') for l in f.readlines()]
            
        # Strip out DSTV comments starting with ** while preserving positional header lines
        lines = [l for l in raw_lines if not l.startswith("**")]
        part = self._parse_header(lines)
        
        idx = 0
        while idx < len(lines):
            line = lines[idx]
            if line == "BO":
                holes, idx = self._parse_holes(lines, idx + 1)
                part.holes.extend(holes)
            elif line in ("AK", "IK"):
                contours, idx = self._parse_contours(lines, idx)
                part.contours.extend(contours)
            elif line == "KA":
                slots, idx = self._parse_slots(lines, idx + 1)
                part.slots.extend(slots)
            elif line in ("SI", "PU"):
                m_type = line
                markings, idx = self._parse_markings(lines, idx + 1, marking_type=m_type)
                part.markings.extend(markings)
            else:
                idx += 1
                
        return part


    def _parse_header(self, lines: list[str]) -> DSTVPartData:
        part = DSTVPartData()
        if not lines or lines[0].strip() != "ST":
            return part
            
        try:
            part.order_id = lines[1].strip() if len(lines) > 1 else ""
            part.drawing_id = lines[2].strip() if len(lines) > 2 else ""
            part.phase_id = lines[3].strip() if len(lines) > 3 else ""
            part.piece_id = lines[4].strip() if len(lines) > 4 else ""
            part.material_grade = lines[5].strip() if len(lines) > 5 else ""
            part.quantity = int(lines[6].strip()) if len(lines) > 6 and lines[6].strip() else 1
            part.profile_string = lines[7].strip() if len(lines) > 7 else ""
            part.profile_type = lines[8].strip() if len(lines) > 8 else ""
            part.length = float(lines[9].strip()) if len(lines) > 9 and lines[9].strip() else 0.0
            part.flange_width = float(lines[10].strip()) if len(lines) > 10 and lines[10].strip() else 0.0
            part.flange_thickness = float(lines[11].strip()) if len(lines) > 11 and lines[11].strip() else 0.0
            part.web_height = float(lines[12].strip()) if len(lines) > 12 and lines[12].strip() else 0.0
            part.web_thickness = float(lines[13].strip()) if len(lines) > 13 and lines[13].strip() else 0.0
            part.radius = float(lines[14].strip()) if len(lines) > 14 and lines[14].strip() else 0.0
            part.weight_per_meter = float(lines[15].strip()) if len(lines) > 15 and lines[15].strip() else 0.0
            part.painting_surface = float(lines[16].strip()) if len(lines) > 16 and lines[16].strip() else 0.0
        except (IndexError, ValueError):
            pass
            
        return part

    def _parse_holes(self, lines: list[str], start_idx: int) -> tuple[list[DSTVHole], int]:
        holes = []
        idx = start_idx
        while idx < len(lines):
            line = lines[idx]
            if not line or line in ("ST", "BO", "AK", "IK", "KA", "SI", "EN"):
                break
            parts = line.split()
            if len(parts) >= 6:
                holes.append(DSTVHole(
                    flank=parts[0],
                    x=_clean_float(parts[1]),
                    y=_clean_float(parts[2]),
                    diameter=_clean_float(parts[3]),
                    depth=_clean_float(parts[4]),
                    hole_type=int(parts[5])
                ))
            idx += 1
        return holes, idx

    def _parse_contours(self, lines: list[str], start_idx: int) -> tuple[list[DSTVContour], int]:
        contours = []
        idx = start_idx
        while idx < len(lines):
            line = lines[idx]
            if line in ("AK", "IK"):
                c_type = line
                idx += 1
                points = []
                flank = "v"
                while idx < len(lines) and lines[idx] not in ("ST", "BO", "AK", "IK", "KA", "SI", "PU", "EN"):
                    raw_parts = lines[idx].split()
                    if raw_parts:
                        import re
                        # Detect leading flank token (v, h, u, o, s)
                        if raw_parts[0].lower() in ('v', 'h', 'u', 'o', 's'):
                            flank = raw_parts[0]
                            num_tokens = raw_parts[1:]
                        else:
                            num_tokens = raw_parts

                        num_vals = []
                        for tok in num_tokens:
                            m = re.search(r'[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?', tok)
                            if m:
                                try:
                                    num_vals.append(float(m.group(0)))
                                except ValueError:
                                    pass

                        if len(num_vals) >= 2:
                            x = num_vals[0]
                            y = num_vals[1]
                            radius = num_vals[2] if len(num_vals) > 2 else 0.0
                            bevel_angle = num_vals[3] if len(num_vals) > 3 else 0.0
                            bevel_dim_1 = num_vals[4] if len(num_vals) > 4 else 0.0
                            bevel_dim_2 = num_vals[5] if len(num_vals) > 5 else 0.0
                            bevel_dim_3 = num_vals[6] if len(num_vals) > 6 else 0.0
                            points.append(DSTVContourPoint(
                                x=x, y=y, radius=radius,
                                bevel_angle=bevel_angle,
                                bevel_dim_1=bevel_dim_1,
                                bevel_dim_2=bevel_dim_2,
                                bevel_dim_3=bevel_dim_3
                            ))
                    idx += 1
                if points:
                    contours.append(DSTVContour(flank=flank, contour_type=c_type, points=points))
            else:
                break
        return contours, idx


    def _parse_slots(self, lines: list[str], start_idx: int) -> tuple[list[DSTVSlot], int]:
        slots = []
        idx = start_idx
        while idx < len(lines):
            line = lines[idx]
            if not line or line in ("ST", "BO", "AK", "IK", "KA", "SI", "PU", "EN"):
                break
            parts = line.split()
            if len(parts) >= 5:
                slots.append(DSTVSlot(
                    flank=parts[0],
                    x=_clean_float(parts[1]),
                    y=_clean_float(parts[2]),
                    length=_clean_float(parts[3]),
                    width=_clean_float(parts[4]),
                    angle=float(parts[5]) if len(parts) > 5 else 0.0,
                    slot_type=int(parts[6]) if len(parts) > 6 else 0
                ))
            idx += 1
        return slots, idx

    def _parse_markings(self, lines: list[str], start_idx: int, marking_type: str = "SI") -> tuple[list[DSTVMarking], int]:
        markings = []
        idx = start_idx
        while idx < len(lines):
            line = lines[idx]
            if not line or line in ("ST", "BO", "AK", "IK", "KA", "SI", "PU", "EN"):
                break
            parts = line.split(maxsplit=5)
            if len(parts) >= 6:
                markings.append(DSTVMarking(
                    flank=parts[0],
                    x=_clean_float(parts[1]),
                    y=_clean_float(parts[2]),
                    angle=_clean_float(parts[3]),
                    height=_clean_float(parts[4]),
                    text=parts[5],
                    marking_type=marking_type
                ))
            idx += 1
        return markings, idx
