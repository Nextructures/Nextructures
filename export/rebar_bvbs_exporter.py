"""
export/rebar_bvbs_exporter.py

High-performance, pure-Python German BVBS (Bundesvereinigung Bausoftware) standard
data exchange format generator for automated CNC rebar cutting and bending machinery.
Supports straight bars, L-bars, U-stirrups, and closed column ties with automatic
cutting lengths, unit weights, mandrel pin diameters, and BVBS checksum verification.
"""

from __future__ import annotations
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Dict, Any, Optional, Union


@dataclass
class RebarBar:
    """Represents a fabricated reinforced concrete steel bar for CNC bending."""
    mark: str
    diameter: float
    grade: str = "B500B"
    quantity: int = 1
    legs: List[float] = field(default_factory=list)
    angles: List[float] = field(default_factory=list)
    mandrel: Optional[float] = None
    drawing_name: str = "Drawing_1"
    revision: str = "0"

    @property
    def total_length(self) -> float:
        """Total cutting length in mm."""
        return sum(self.legs) if self.legs else 0.0

    @property
    def unit_weight(self) -> float:
        """Weight per bar in kg based on 7850 kg/m3 steel density."""
        # W = (pi * (d/2)^2 * L) * 7.85e-6 kg
        r = self.diameter / 2.0
        vol_mm3 = math.pi * (r ** 2) * self.total_length
        return (vol_mm3 * 7.85e-6)

    @property
    def total_weight(self) -> float:
        """Total batch weight in kg."""
        return self.unit_weight * self.quantity

    @property
    def default_mandrel(self) -> float:
        """Standard bending pin mandrel diameter in mm (4d for d <= 16mm, 7d for d > 16mm)."""
        if self.mandrel is not None:
            return self.mandrel
        return self.diameter * 4.0 if self.diameter <= 16.0 else self.diameter * 7.0


class RebarBVBSExporter:
    """
    Exports concrete reinforcement rebar schedules to German BVBS 2.0 / 3.0 (.abs) format.
    Compatible with MEP, Schnell, Progress, EVG, and Pedax CNC bending machines.
    """

    def __init__(self):
        pass

    @staticmethod
    def calculate_checksum(record_text: str) -> str:
        """Compute standard BVBS record modulo checksum."""
        total = sum(ord(c) for c in record_text)
        return f"{total % 100:02d}"

    @staticmethod
    def create_straight_bar(mark: str, diameter: float, length: float, quantity: int = 1, grade: str = "B500B") -> RebarBar:
        """Factory for straight rebar without bends."""
        return RebarBar(
            mark=mark,
            diameter=diameter,
            grade=grade,
            quantity=quantity,
            legs=[float(length)],
            angles=[],
            mandrel=0.0
        )

    @staticmethod
    def create_l_bar(mark: str, diameter: float, leg1: float, leg2: float, angle: float = 90.0, quantity: int = 1, grade: str = "B500B") -> RebarBar:
        """Factory for standard L-bend rebar."""
        return RebarBar(
            mark=mark,
            diameter=diameter,
            grade=grade,
            quantity=quantity,
            legs=[float(leg1), float(leg2)],
            angles=[float(angle)]
        )

    @staticmethod
    def create_u_stirrup(mark: str, diameter: float, width: float, height: float, quantity: int = 1, grade: str = "B500B") -> RebarBar:
        """Factory for open U-stirrup (bottom leg + 2 vertical legs)."""
        return RebarBar(
            mark=mark,
            diameter=diameter,
            grade=grade,
            quantity=quantity,
            legs=[float(height), float(width), float(height)],
            angles=[90.0, 90.0]
        )

    @staticmethod
    def create_closed_tie(mark: str, diameter: float, width: float, height: float, hook_len: float = 80.0, quantity: int = 1, grade: str = "B500B") -> RebarBar:
        """Factory for closed perimeter column/beam tie with standard 135-degree seismic hooks."""
        return RebarBar(
            mark=mark,
            diameter=diameter,
            grade=grade,
            quantity=quantity,
            legs=[float(hook_len), float(width), float(height), float(width), float(height), float(hook_len)],
            angles=[135.0, 90.0, 90.0, 90.0, 90.0]
        )

    def _normalize_bars(self, raw_input: Any) -> List[RebarBar]:
        bars: List[RebarBar] = []
        if isinstance(raw_input, RebarBar):
            return [raw_input]
        if isinstance(raw_input, dict):
            raw_input = raw_input.get("bars", raw_input.get("rebar", [raw_input]))

        for item in raw_input:
            if isinstance(item, RebarBar):
                bars.append(item)
            elif isinstance(item, dict):
                legs = item.get("legs", [item.get("length", 1000.0)])
                angles = item.get("angles", [])
                bar = RebarBar(
                    mark=str(item.get("mark", item.get("pos", "B1"))),
                    diameter=float(item.get("diameter", item.get("size", 16.0))),
                    grade=str(item.get("grade", "B500B")),
                    quantity=int(item.get("quantity", item.get("qty", 1))),
                    legs=[float(x) for x in legs],
                    angles=[float(x) for x in angles],
                    mandrel=float(item["mandrel"]) if "mandrel" in item and item["mandrel"] is not None else None,
                    drawing_name=str(item.get("drawing_name", "Drawing_1")),
                    revision=str(item.get("revision", "0"))
                )
                bars.append(bar)
        return bars

    def export_bvbs(
        self,
        bars_or_data: Any,
        project_name: str = "NexTructures Concrete Project",
        file_path: Optional[str] = None
    ) -> str:
        """
        Generate standard ASCII BVBS data block and optionally write to .abs file.
        """
        bars = self._normalize_bars(bars_or_data)
        lines: List[str] = []

        for bar in bars:
            # Block header: BF2D (2D planar bending) or BF3D (spatial)
            block_type = "BF2D"

            parts = [
                block_type,
                f"j@{project_name}@",
                f"r@{bar.revision}@",
                f"p@{bar.mark}@",
                f"l@{int(round(bar.total_length))}@",
                f"e@{bar.total_weight:.2f}@",
                f"d@{int(round(bar.diameter))}@",
                f"g@{bar.grade}@",
                f"s@{int(round(bar.default_mandrel))}@",
                f"n@{bar.quantity}@"
            ]

            # Append geometry legs and angles: v@len@ w@ang@ ...
            if bar.legs:
                for i, leg in enumerate(bar.legs):
                    parts.append(f"v@{int(round(leg))}@")
                    if i < len(bar.angles):
                        parts.append(f"w@{int(round(bar.angles[i]))}@")

            record_body = "\r\n".join(parts) + "\r\n"
            checksum = self.calculate_checksum(record_body)
            full_record = record_body + f"C@{checksum}@" + "\r\n"
            lines.append(full_record)

        content = "".join(lines)

        if file_path:
            p = Path(file_path)
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(content, encoding="ascii", errors="replace")

        return content

    export_to_file = export_bvbs

    def export_to_string(self, bars_or_data: Any, **kwargs) -> str:
        return self.export_bvbs(bars_or_data, file_path=None, **kwargs)
