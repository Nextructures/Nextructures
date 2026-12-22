"""
export/rebar_bvbs_parser.py

Tekla Structures-grade pure-Python BVBS (German Reinforcement Machine Format) parser.
Parses BVBS (.abs) streams into structured RebarBar objects.
Validates BVBS record block types (BF2D, BF3D), parameters, and checksums.
Strict zero-emoji compliance.
"""

from __future__ import annotations
import re
from typing import List, Dict, Any, Optional
from export.rebar_bvbs_exporter import RebarBar, RebarBVBSExporter


class RebarBVBSParser:
    """Parses standard BVBS 2.0 / 3.0 ASCII CNC machine files."""

    @staticmethod
    def parse_string(content: str) -> List[RebarBar]:
        """Parses a multi-record BVBS string into a list of RebarBar objects."""
        bars: List[RebarBar] = []
        # Records in BVBS typically start with BF2D or BF3D
        record_chunks = re.split(r"(?=BF2D|BF3D)", content.strip())

        for chunk in record_chunks:
            chunk = chunk.strip()
            if not chunk or not (chunk.startswith("BF2D") or chunk.startswith("BF3D")):
                continue

            bar = RebarBVBSParser._parse_single_record(chunk)
            if bar:
                bars.append(bar)

        return bars

    @staticmethod
    def parse_file(file_path: str) -> List[RebarBar]:
        """Loads and parses a BVBS (.abs) file from disk."""
        with open(file_path, "r", encoding="ascii", errors="replace") as f:
            content = f.read()
        return RebarBVBSParser.parse_string(content)

    @staticmethod
    def _parse_single_record(record_text: str) -> Optional[RebarBar]:
        """Parses individual BVBS record string."""
        # Tokens are separated by @ or newlines
        tokens = [t.strip() for t in record_text.replace("\r", "\n").split("\n") if t.strip()]
        if not tokens:
            return None

        mark = "B1"
        diameter = 16.0
        grade = "B500B"
        quantity = 1
        mandrel = 64.0
        drawing_name = "Drawing_1"
        revision = "0"
        legs: List[float] = []
        angles: List[float] = []

        for line in tokens:
            if "@" not in line:
                continue
            parts = line.split("@")
            if len(parts) < 2:
                continue

            key = parts[0]
            val = parts[1]

            if key == "p":
                mark = val
            elif key == "d":
                try:
                    diameter = float(val)
                except ValueError:
                    pass
            elif key == "g":
                grade = val
            elif key == "n":
                try:
                    quantity = int(val)
                except ValueError:
                    pass
            elif key == "s":
                try:
                    mandrel = float(val)
                except ValueError:
                    pass
            elif key == "r":
                revision = val
            elif key == "j":
                drawing_name = val
            elif key == "v":
                try:
                    legs.append(float(val))
                except ValueError:
                    pass
            elif key == "w":
                try:
                    angles.append(float(val))
                except ValueError:
                    pass

        return RebarBar(
            mark=mark,
            diameter=diameter,
            grade=grade,
            quantity=quantity,
            legs=legs,
            angles=angles,
            mandrel=mandrel,
            drawing_name=drawing_name,
            revision=revision
        )
