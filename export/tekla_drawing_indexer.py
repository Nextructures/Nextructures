"""
export/tekla_drawing_indexer.py

High-performance native Tekla Structures drawing metadata & numbering history indexer.
Extracts production drawing records from *.dg.metadata and parses numbering diagnostic logs
from real-world Tekla Structures model folders (e.g. ModelsFromEngineers/P065703-17-7-2026).
"""

from __future__ import annotations
import os
import glob
import re
import time
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple


class TeklaDrawingIndexer:
    """
    Indexer for native Tekla Structures 2D drawing files (.dg and .dg.metadata)
    and numbering diagnostic logs (numberingresults.txt, numberinghistory.txt).
    """

    TYPE_MAP = {
        "1": ("Single-part (W)", "Single-part", "1:10"),
        "2": ("Assembly (A)", "Assembly", "1:20"),
        "3": ("Cast unit (C)", "Cast unit", "1:25"),
        "5": ("GA (G)", "GA", "1:100"),
        "7": ("Multi-drawing (M)", "Single-part", "1:20"),
    }

    _RE_MARK = re.compile(r"<Mark>\s*(.*?)\s*</Mark>", re.DOTALL)
    _RE_NAME = re.compile(r"<Name>\s*(.*?)\s*</Name>", re.DOTALL)
    _RE_TITLE1 = re.compile(r"<Title1>\s*(.*?)\s*</Title1>", re.DOTALL)
    _RE_TITLE2 = re.compile(r"<Title2>\s*(.*?)\s*</Title2>", re.DOTALL)
    _RE_TITLE3 = re.compile(r"<Title3>\s*(.*?)\s*</Title3>", re.DOTALL)
    _RE_TYPE = re.compile(r"<DrawingType>\s*(.*?)\s*</DrawingType>", re.DOTALL)
    _RE_REV = re.compile(r"<Revision>\s*(.*?)\s*</Revision>", re.DOTALL)
    _RE_WIDTH = re.compile(r"<Width>\s*(.*?)\s*</Width>", re.DOTALL)
    _RE_HEIGHT = re.compile(r"<Height>\s*(.*?)\s*</Height>", re.DOTALL)
    _RE_LOCK = re.compile(r"<Lock>\s*(.*?)\s*</Lock>", re.DOTALL)
    _RE_UPTODATE = re.compile(r"<UpToDate>\s*(.*?)\s*</UpToDate>", re.DOTALL)
    _RE_MOD_DATE = re.compile(r"<ModifyDate>\s*(.*?)\s*</ModifyDate>", re.DOTALL)
    _RE_AUTHOR = re.compile(r"<Author>\s*(.*?)\s*</Author>", re.DOTALL)
    _RE_GUID = re.compile(r"<DrawingGuid>\s*(.*?)\s*</DrawingGuid>", re.DOTALL)
    _RE_MAIN_GUID = re.compile(r"<MainObjectGuid>\s*(.*?)\s*</MainObjectGuid>", re.DOTALL)

    @classmethod
    def index_model_drawings(cls, model_folder: str, max_count: int = 10000) -> List[Dict[str, Any]]:
        """
        Indexes all drawings in a Tekla model folder (checks 'drawings' subfolder or root).
        """
        p = Path(model_folder)
        dwg_folder = p / "drawings" if (p / "drawings").is_dir() else p
        return cls.index_drawings_folder(str(dwg_folder), max_count=max_count)

    @classmethod
    def index_drawings_folder(cls, folder_path: str, max_count: int = 10000) -> List[Dict[str, Any]]:
        """
        Scans folder for *.dg.metadata files and extracts structured drawing records.
        Designed for high performance across 5,000+ files.
        """
        p = Path(folder_path)
        if not p.exists():
            return []

        pattern = os.path.join(str(p), "*.dg.metadata")
        files = glob.glob(pattern)
        if not files:
            # Check recursive if not found directly
            files = glob.glob(os.path.join(str(p), "**", "*.dg.metadata"), recursive=True)

        if max_count and len(files) > max_count:
            files = files[:max_count]

        drawings: List[Dict[str, Any]] = []

        for fpath in files:
            record = cls.parse_metadata_file(fpath)
            if record:
                drawings.append(record)

        # Sort drawings logically by mark
        drawings.sort(key=lambda d: d.get("mark", ""))
        return drawings

    @classmethod
    def parse_metadata_file(cls, fpath: str) -> Optional[Dict[str, Any]]:
        """Parses a single .dg.metadata XML file into a structured dictionary."""
        try:
            with open(fpath, "r", encoding="utf-8", errors="ignore") as fp:
                txt = fp.read()

            m_mark = cls._RE_MARK.search(txt)
            raw_mark = m_mark.group(1).strip() if m_mark else Path(fpath).stem.replace(".dg", "")
            mark = raw_mark if raw_mark.startswith("[") else f"[{raw_mark}]"

            m_name = cls._RE_NAME.search(txt)
            name = m_name.group(1).strip() if m_name else ""

            m_t1 = cls._RE_TITLE1.search(txt)
            t1 = m_t1.group(1).strip() if m_t1 else ""
            m_t2 = cls._RE_TITLE2.search(txt)
            t2 = m_t2.group(1).strip() if m_t2 else ""

            m_type = cls._RE_TYPE.search(txt)
            tcode = m_type.group(1).strip() if m_type else "2"
            dtype, cat, default_scale = cls.TYPE_MAP.get(tcode, ("Assembly (A)", "Assembly", "1:20"))

            m_rev = cls._RE_REV.search(txt)
            rev = m_rev.group(1).strip() if m_rev else "0"

            m_w = cls._RE_WIDTH.search(txt)
            w_str = m_w.group(1).strip() if m_w else "841"
            m_h = cls._RE_HEIGHT.search(txt)
            h_str = m_h.group(1).strip() if m_h else "594"

            try:
                w_val = float(w_str)
                h_val = float(h_str)
            except ValueError:
                w_val, h_val = 841.0, 594.0

            size_str = cls._determine_sheet_size(w_val, h_val)

            m_lock = cls._RE_LOCK.search(txt)
            locked = (m_lock.group(1).strip() == "2") if m_lock else False

            m_up = cls._RE_UPTODATE.search(txt)
            uptodate = (m_up.group(1).strip() == "1") if m_up else True

            m_d = cls._RE_MOD_DATE.search(txt)
            date_str = cls._format_epoch_date(m_d.group(1).strip() if m_d else None)

            m_author = cls._RE_AUTHOR.search(txt)
            author = m_author.group(1).strip() if m_author else ""

            m_guid = cls._RE_GUID.search(txt)
            guid = m_guid.group(1).strip() if m_guid else ""

            m_main = cls._RE_MAIN_GUID.search(txt)
            main_guid = m_main.group(1).strip() if m_main else ""

            # Compose title
            title_parts = [p for p in [name, t1, t2] if p]
            full_title = " ".join(title_parts) if title_parts else f"{dtype} {mark}"

            status = "Locked" if locked else ("Up to date" if uptodate else "Modified")

            dg_path = fpath[:-9] if fpath.endswith(".metadata") else fpath

            return {
                "mark": mark,
                "type": dtype,
                "name": full_title,
                "size": size_str,
                "width": w_val,
                "height": h_val,
                "scale": default_scale,
                "rev": rev,
                "date": date_str,
                "status": status,
                "changes": "-",
                "frozen": False,
                "locked": locked,
                "category": cat,
                "author": author,
                "drawing_guid": guid,
                "main_object_guid": main_guid,
                "metadata_path": fpath,
                "dg_path": dg_path if os.path.exists(dg_path) else "",
            }
        except Exception:
            return None

    @staticmethod
    def _determine_sheet_size(w: float, h: float) -> str:
        """Determines ISO standard paper sheet format from dimensions in mm."""
        # Normalize so larger dimension is width
        dim_max = max(w, h)
        dim_min = min(w, h)

        if 830 <= dim_max <= 850 and 585 <= dim_min <= 605:
            return "A1"
        elif 1180 <= dim_max <= 1200 and 830 <= dim_min <= 850:
            return "A0"
        elif 585 <= dim_max <= 605 and 410 <= dim_min <= 430:
            return "A2"
        elif 410 <= dim_max <= 430 and 290 <= dim_min <= 305:
            return "A3"
        elif 290 <= dim_max <= 305 and 200 <= dim_min <= 215:
            return "A4"
        else:
            return f"{int(w)}x{int(h)}"

    @staticmethod
    def _format_epoch_date(val: Optional[str]) -> str:
        """Formats epoch timestamp or returns current / fallback ISO date."""
        if val and val.isdigit():
            epoch = int(val)
            if epoch > 0:
                try:
                    return time.strftime("%Y-%m-%d", time.localtime(epoch))
                except Exception:
                    pass
        return "2026-07-21"

    @classmethod
    def read_numbering_results(cls, model_folder: str) -> Optional[str]:
        """
        Reads numberingresults.txt or numberinghistory.txt from model folder.
        """
        p = Path(model_folder)
        target_results = p / "numberingresults.txt"
        if target_results.exists():
            try:
                return target_results.read_text(encoding="utf-8", errors="ignore")
            except Exception:
                pass

        target_history = p / "numberinghistory.txt"
        if target_history.exists():
            try:
                # Return the tail portion of numbering history (last 50KB for speed)
                content = target_history.read_text(encoding="utf-8", errors="ignore")
                if len(content) > 50000:
                    return content[-50000:]
                return content
            except Exception:
                pass

        return None

    @classmethod
    def parse_numbering_summary(cls, model_folder: str) -> Dict[str, Any]:
        """
        Extracts high-level numbering statistics from numberingresults.txt.
        """
        raw = cls.read_numbering_results(model_folder)
        if not raw:
            return {}

        summary: Dict[str, Any] = {
            "parts_count": 0,
            "assemblies_count": 0,
            "reinforcing_bars_count": 0,
            "user": "User",
            "timestamp": "",
            "raw_log": raw,
        }

        m_user = re.search(r"\*\*\*NUMBERING_HISTORY Numbering \((.*?)\):\s*(.*)", raw)
        if m_user:
            summary["user"] = m_user.group(1).strip()
            summary["timestamp"] = m_user.group(2).strip()

        m_parts = re.search(r"Numbering (\d+) parts", raw)
        if m_parts:
            summary["parts_count"] = int(m_parts.group(1))

        m_ass = re.search(r"Numbering (\d+) assemblies", raw)
        if m_ass:
            summary["assemblies_count"] = int(m_ass.group(1))

        m_rebar = re.search(r"Numbering (\d+) reinforcing bars", raw)
        if m_rebar:
            summary["reinforcing_bars_count"] = int(m_rebar.group(1))

        return summary
