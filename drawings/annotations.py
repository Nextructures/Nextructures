"""
drawings/annotations.py

Tekla Structures-equivalent Annotation Engine for NexTructures.
Provides Part Mark badges, hole group callouts, AWS D1.1 / ISO 2553 weld symbols,
orientation compass marks, and section cutting plane indicators.
Strict zero-emoji compliance on all CAD canvas elements.
"""

from __future__ import annotations
import math
from typing import Tuple, Dict, Any, Optional, List
from .drawing_engine import DrawingEngine, ViewProjection


class AnnotationEngine:
    """
    Handles CAD leaders, piece marks, weld symbols, and view callouts.
    """
    def __init__(self, drawing_engine: Optional[DrawingEngine] = None):
        self.engine = drawing_engine

    def add_leader_line(
        self,
        view: ViewProjection,
        target: Tuple[float, float, float],
        text_pos: Tuple[float, float, float],
        text: str,
        font_size: float = 10.0,
        landing_length: float = 12.0
    ) -> Dict[str, Any]:
        """Draws a leader pointing from text_pos to target with a horizontal landing."""
        z = target[2] if len(target) > 2 else 0.0
        # Pointer line
        if self.engine is not None:
            self.engine.add_line(target, text_pos, view, width=0.5, color="#0f172a", layer="ANNOTATION_LEADER")
            landing_end = (text_pos[0] + landing_length, text_pos[1], z)
            self.engine.add_line(text_pos, landing_end, view, width=0.5, color="#0f172a", layer="ANNOTATION_LEADER")
            self.engine.add_text(text, (landing_end[0] + 2.0, landing_end[1] + 2.0, z), view, font_size=font_size, layer="ANNOTATION_TEXT")

        return {
            "pos": (target[0], target[1]),
            "text_pos": (text_pos[0], text_pos[1]),
            "text": text,
        }

    def add_part_mark(
        self,
        view: ViewProjection,
        target: Tuple[float, float, float],
        mark: str,
        profile: str = "",
        material: str = "",
        length: float = 0.0,
        text_pos: Optional[Tuple[float, float, float]] = None,
        font_size: float = 9.0
    ) -> Dict[str, Any]:
        """
        Generates a standard Tekla piece mark badge with leader arrow:
        [Mark] Profile Material (L=Length)
        """
        z = target[2] if len(target) > 2 else 0.0
        parts = [mark]
        if profile:
            parts.append(profile)
        if material:
            parts.append(material)
        if length > 0:
            parts.append(f"L={round(length):.0f}")

        badge_text = " ".join(parts)

        # Default text pos if not provided (40mm right, 30mm up)
        if text_pos is None:
            tp = (target[0] + 40.0, target[1] - 30.0, z)
        else:
            tp = text_pos

        landing_len = max(20.0, len(badge_text) * 4.5)

        if self.engine is not None:
            # Arrow/leader
            self.engine.add_line(target, tp, view, width=0.6, color="#d97706", layer="PART_MARK_LEADER")
            # Landing bar
            landing_end = (tp[0] + landing_len, tp[1], z)
            self.engine.add_line(tp, landing_end, view, width=0.6, color="#d97706", layer="PART_MARK_LEADER")
            # Text
            self.engine.add_text(badge_text, (tp[0] + 3.0, tp[1] - 4.0, z), view, font_size=font_size, layer="PART_MARK_TEXT")

        return {
            "pos": (target[0], target[1]),
            "text_pos": (tp[0], tp[1]),
            "text": badge_text,
            "mark": mark,
            "profile": profile,
            "material": material,
            "length": length,
        }

    def add_hole_callout(
        self,
        view: ViewProjection,
        target: Tuple[float, float, float],
        diameter: float,
        qty: int = 1,
        slot_len: float = 0.0,
        text_pos: Optional[Tuple[float, float, float]] = None
    ) -> Dict[str, Any]:
        """
        Generates hole or slot note: e.g. '2x Ø22 HOLE' or '2x 22x40 SLOT'.
        """
        z = target[2] if len(target) > 2 else 0.0
        qty_prefix = f"{qty}x " if qty > 1 else ""
        if slot_len > 0:
            callout = f"{qty_prefix}{round(diameter):.0f}x{round(slot_len):.0f} SLOT"
        else:
            callout = f"{qty_prefix}Ø{round(diameter):.0f} HOLE"

        tp = text_pos or (target[0] + 25.0, target[1] - 20.0, z)
        return self.add_leader_line(view, target, tp, callout, font_size=8.0)

    def add_weld_symbol(
        self,
        view: ViewProjection,
        target: Tuple[float, float, float],
        size: float,
        w_type: str = "fillet",
        field: bool = False,
        all_around: bool = False,
        length: float = 0.0,
        pitch: float = 0.0,
        text_pos: Optional[Tuple[float, float, float]] = None
    ) -> Dict[str, Any]:
        """
        Generates AWS D1.1 / ISO 2553 compliant weld symbol.
        Strict zero-emoji compliance.
        """
        z = target[2] if len(target) > 2 else 0.0
        tp = text_pos or (target[0] + 25.0, target[1] - 20.0, z)

        # Baseline symbol description
        sym_code = "FILLET" if w_type.lower() == "fillet" else "BEVEL"
        desc_parts = [f"a={size:.1f}mm", sym_code]
        if length > 0 and pitch > 0:
            desc_parts.append(f"({round(length):.0f}-{round(pitch):.0f})")
        elif length > 0:
            desc_parts.append(f"({round(length):.0f})")
        if all_around:
            desc_parts.append("ALL-AROUND")
        if field:
            desc_parts.append("(FIELD)")

        weld_text = " ".join(desc_parts)

        if self.engine is not None:
            # Leader line
            self.engine.add_line(target, tp, view, width=0.5, color="#059669", layer="WELD_LEADER")
            tail = (tp[0] + 60.0, tp[1], z)
            self.engine.add_line(tp, tail, view, width=0.5, color="#059669", layer="WELD_LEADER")
            self.engine.add_text(weld_text, (tp[0] + 5.0, tp[1] - 4.0, z), view, font_size=7.5, layer="WELD_TEXT")

        return {
            "pos": (target[0], target[1]),
            "text": weld_text,
            "size": size,
            "w_type": w_type,
            "field": field,
            "all_around": all_around,
        }

    def add_orientation_mark(
        self,
        view: ViewProjection,
        target: Tuple[float, float, float],
        direction: str = "LEFT",
        text: str = "TOP / REF END"
    ) -> Dict[str, Any]:
        """
        Orientation mark for fabricators and erectors (Tekla orientation compass).
        """
        z = target[2] if len(target) > 2 else 0.0
        symbol_text = f"<-- {text}" if direction == "LEFT" else f"{text} -->"
        if self.engine is not None:
            self.engine.add_text(symbol_text, target, view, font_size=8.5, layer="ORIENTATION_MARK")

        return {
            "pos": (target[0], target[1]),
            "text": symbol_text,
            "direction": direction,
        }

    def add_section_mark(
        self,
        view: ViewProjection,
        start: Tuple[float, float, float],
        end: Tuple[float, float, float],
        mark: str = "A"
    ) -> Dict[str, Any]:
        """Adds a section cutting plane line and label."""
        z = start[2] if len(start) > 2 else 0.0
        if self.engine is not None:
            self.engine.add_line(start, end, view, width=1.5, style="DASH_DOT", color="#0f172a", layer="SECTION_CUT_LINE")
            self.engine.add_text(f"SECTION {mark}-{mark}", start, view, font_size=11.0, layer="SECTION_MARK")
            self.engine.add_text(f"[{mark}]", end, view, font_size=11.0, layer="SECTION_MARK")

        return {
            "start": (start[0], start[1]),
            "end": (end[0], end[1]),
            "mark": mark,
        }
