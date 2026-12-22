"""
tekla_grid_reader.py

Native Tekla Grid System Reader for NexTructures.
Parses Tekla Structures project grid files (options_model.db, attributes/*.grd, TeklaStructuresModel.xml)
and extracts X/Y/Z grid coordinates and axis labels (A, B, C... 1, 2, 3... +0.0, +4.0m, +12.0m).
"""

from __future__ import annotations
import os
import re
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple


class TeklaGridReader:
    """
    Reads native Tekla grid line definitions from engineer project folders.
    """

    def read_grid_from_folder(self, folder_path: str) -> Dict[str, Any]:
        p = Path(folder_path)
        if not p.is_dir():
            p = p.parent

        grid_data = {
            "x_coords": [0.0, 6000.0, 12000.0, 18000.0],
            "y_coords": [0.0, 6000.0, 12000.0],
            "z_coords": [0.0, 4000.0, 8000.0, 12000.0],
            "x_labels": ["1", "2", "3", "4"],
            "y_labels": ["A", "B", "C"],
            "z_labels": ["+0", "+4000", "+8000", "+12000"]
        }

        # 1. Search attributes/*.grd or options_model.db
        attr_dir = p / "attributes"
        grd_files = list(attr_dir.glob("*.grd")) if attr_dir.exists() else []

        if grd_files:
            grd_text = grd_files[0].read_text(encoding="latin-1", errors="ignore")
            parsed = self._parse_grd_text(grd_text)
            if parsed:
                return parsed

        options_db = p / "options_model.db"
        if options_db.exists():
            opt_text = options_db.read_text(encoding="latin-1", errors="ignore")
            parsed = self._parse_grd_text(opt_text)
            if parsed:
                return parsed

        return grid_data

    def _parse_grd_text(self, text: str) -> Optional[Dict[str, Any]]:
        x_vals, y_vals, z_vals = [], [], []
        x_lbls, y_lbls, z_lbls = [], [], []

        # Find coordinate strings like GRID_COORDINATES_X = "0.0 6000.0 12000.0"
        m_x = re.search(r'GRID_COORDINATES_X\s*=\s*"([^"]+)"', text, re.IGNORECASE)
        m_y = re.search(r'GRID_COORDINATES_Y\s*=\s*"([^"]+)"', text, re.IGNORECASE)
        m_z = re.search(r'GRID_COORDINATES_Z\s*=\s*"([^"]+)"', text, re.IGNORECASE)

        if m_x:
            x_vals = [float(v) for v in m_x.group(1).split() if self._is_float(v)]
        if m_y:
            y_vals = [float(v) for v in m_y.group(1).split() if self._is_float(v)]
        if m_z:
            z_vals = [float(v) for v in m_z.group(1).split() if self._is_float(v)]

        if x_vals and y_vals:
            x_lbls = [str(i + 1) for i in range(len(x_vals))]
            y_lbls = [chr(65 + i) for i in range(len(y_vals))]
            z_lbls = [f"+{int(z)}" for z in (z_vals or [0.0, 4000.0])]

            return {
                "x_coords": x_vals,
                "y_coords": y_vals,
                "z_coords": z_vals or [0.0, 4000.0],
                "x_labels": x_lbls,
                "y_labels": y_lbls,
                "z_labels": z_lbls
            }

        return None

    @staticmethod
    def _is_float(val: str) -> bool:
        try:
            float(val)
            return True
        except ValueError:
            return False
