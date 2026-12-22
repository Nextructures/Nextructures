"""
Automated Assembly Barcode & QR Code Production Tracker.
Pure-Python ISO/IEC 18004 QR code matrix generator and Code 128 barcode generator
with complete 8-stage steel fabrication & erection lifecycle tracking.
"""

from enum import Enum
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Tuple
import datetime
import math


class TrackingStatus(str, Enum):
    PLANNED = "PLANNED"
    DETAILED = "DETAILED"
    FABRICATED = "FABRICATED"
    SURFACE_TREATED = "SURFACE_TREATED"
    DISPATCHED = "DISPATCHED"
    DELIVERED_TO_SITE = "DELIVERED_TO_SITE"
    ERECTED = "ERECTED"
    QA_ACCEPTED = "QA_ACCEPTED"


STATUS_COLORS: Dict[TrackingStatus, str] = {
    TrackingStatus.PLANNED: "#808080",          # Gray
    TrackingStatus.DETAILED: "#00bfff",         # Deep Sky Blue
    TrackingStatus.FABRICATED: "#ffa500",       # Orange
    TrackingStatus.SURFACE_TREATED: "#9370db",  # Medium Purple
    TrackingStatus.DISPATCHED: "#ffd700",       # Gold
    TrackingStatus.DELIVERED_TO_SITE: "#20b2aa",# Light Sea Green
    TrackingStatus.ERECTED: "#32cd32",          # Lime Green
    TrackingStatus.QA_ACCEPTED: "#008000",      # Green
}

STATUS_SEQUENCE: List[TrackingStatus] = [
    TrackingStatus.PLANNED,
    TrackingStatus.DETAILED,
    TrackingStatus.FABRICATED,
    TrackingStatus.SURFACE_TREATED,
    TrackingStatus.DISPATCHED,
    TrackingStatus.DELIVERED_TO_SITE,
    TrackingStatus.ERECTED,
    TrackingStatus.QA_ACCEPTED
]


# ==============================================================================
# Pure-Python Code 128 (Subset B) Barcode Symbology Generator
# ==============================================================================

# Standard Code 128 widths (bar1, space1, bar2, space2, bar3, space3)
CODE128_PATTERNS = [
    (2, 1, 2, 2, 2, 2), (2, 2, 2, 1, 2, 2), (2, 2, 2, 2, 2, 1), (1, 2, 1, 2, 2, 3),
    (1, 2, 1, 3, 2, 2), (1, 3, 1, 2, 2, 2), (1, 2, 2, 2, 1, 3), (1, 2, 2, 3, 1, 2),
    (1, 3, 2, 2, 1, 2), (2, 2, 1, 2, 1, 3), (2, 2, 1, 3, 1, 2), (2, 3, 1, 2, 1, 2),
    (1, 1, 2, 2, 3, 2), (1, 2, 2, 1, 3, 2), (1, 2, 2, 2, 3, 1), (1, 1, 3, 2, 2, 2),
    (1, 2, 3, 1, 2, 2), (1, 2, 3, 2, 2, 1), (2, 2, 3, 2, 1, 1), (2, 2, 1, 1, 3, 2),
    (2, 2, 1, 2, 3, 1), (2, 1, 3, 2, 1, 2), (2, 2, 3, 1, 1, 2), (3, 1, 2, 1, 3, 1),
    (3, 1, 1, 2, 2, 2), (3, 2, 1, 1, 2, 2), (3, 2, 1, 2, 2, 1), (3, 1, 2, 2, 1, 2),
    (3, 2, 2, 1, 1, 2), (3, 2, 2, 2, 1, 1), (2, 1, 2, 1, 2, 3), (2, 1, 2, 3, 2, 1),
    (2, 3, 2, 1, 2, 1), (1, 1, 1, 3, 2, 3), (1, 3, 1, 1, 2, 3), (1, 3, 1, 3, 2, 1),
    (1, 1, 2, 3, 1, 3), (1, 3, 2, 1, 1, 3), (1, 3, 2, 3, 1, 1), (2, 1, 1, 3, 1, 3),
    (2, 3, 1, 1, 1, 3), (2, 3, 1, 3, 1, 1), (1, 1, 2, 1, 3, 3), (1, 1, 2, 3, 3, 1),
    (1, 3, 2, 1, 3, 1), (1, 1, 3, 1, 2, 3), (1, 1, 3, 3, 2, 1), (1, 3, 3, 1, 2, 1),
    (3, 1, 3, 1, 2, 1), (2, 1, 1, 3, 3, 1), (2, 3, 1, 1, 3, 1), (2, 1, 3, 1, 1, 3),
    (2, 1, 3, 3, 1, 1), (2, 1, 3, 1, 3, 1), (3, 1, 1, 1, 2, 3), (3, 1, 1, 3, 2, 1),
    (3, 3, 1, 1, 2, 1), (3, 1, 2, 1, 1, 3), (3, 1, 2, 3, 1, 1), (3, 3, 2, 1, 1, 1),
    (3, 1, 4, 1, 1, 1), (2, 2, 1, 4, 1, 1), (4, 3, 1, 1, 1, 1), (1, 1, 1, 2, 2, 4),
    (1, 1, 1, 4, 2, 2), (1, 2, 1, 1, 2, 4), (1, 2, 1, 4, 2, 1), (1, 4, 1, 1, 2, 2),
    (1, 4, 1, 2, 2, 1), (1, 1, 2, 2, 1, 4), (1, 1, 2, 4, 1, 2), (1, 2, 2, 1, 1, 4),
    (1, 2, 2, 4, 1, 1), (1, 4, 2, 1, 1, 2), (1, 4, 2, 2, 1, 1), (2, 4, 1, 2, 1, 1),
    (2, 2, 1, 1, 1, 4), (4, 1, 3, 1, 1, 1), (2, 4, 1, 1, 1, 2), (1, 3, 4, 1, 1, 1),
    (1, 1, 1, 2, 4, 2), (1, 2, 1, 1, 4, 2), (1, 2, 1, 2, 4, 1), (1, 1, 4, 2, 1, 2),
    (1, 2, 4, 1, 1, 2), (1, 2, 4, 2, 1, 1), (4, 1, 1, 2, 1, 2), (4, 2, 1, 1, 1, 2),
    (4, 2, 1, 2, 1, 1), (2, 1, 2, 1, 4, 1), (2, 1, 4, 1, 2, 1), (4, 1, 2, 1, 2, 1),
    (1, 1, 1, 1, 4, 3), (1, 1, 1, 3, 4, 1), (1, 3, 1, 1, 4, 1), (1, 1, 4, 1, 1, 3),
    (1, 1, 4, 3, 1, 1), (4, 1, 1, 1, 1, 3), (4, 1, 1, 3, 1, 1), (1, 1, 3, 1, 4, 1),
    (1, 1, 4, 1, 3, 1), (3, 1, 1, 1, 4, 1), (4, 1, 1, 1, 3, 1), (2, 1, 1, 4, 1, 2),
    (2, 1, 1, 2, 1, 4), (2, 1, 1, 2, 3, 2), (2, 3, 3, 1, 1, 1, 2) # 106 Stop Pattern (has extra trailing bar)
]


class Code128Generator:
    """Generates Code 128 (Subset B) barcode bit sequences and SVG graphics."""

    START_B = 104
    STOP = 106

    @classmethod
    def encode_text_to_bits(cls, text: str) -> str:
        """Encodes ASCII text (32..126) into a bit string of '1's (bars) and '0's (spaces)."""
        if not text:
            text = "NEXTRUCTURES"

        # Values in Subset B: ASCII value - 32
        values = [cls.START_B]
        for char in text:
            code = ord(char)
            val = code - 32 if 32 <= code <= 127 else 0
            values.append(val)

        # Checksum calculation: (START + sum(i * value[i])) mod 103
        checksum = values[0]
        for idx in range(1, len(values)):
            checksum += idx * values[idx]
        checksum %= 103
        values.append(checksum)
        values.append(cls.STOP)

        bit_string = "0000000000"  # Quiet zone (10 modules)

        for val in values:
            pattern = CODE128_PATTERNS[val]
            is_bar = True
            for width in pattern:
                bit_string += ("1" if is_bar else "0") * width
                is_bar = not is_bar

        bit_string += "0000000000"  # Quiet zone (10 modules)
        return bit_string

    @classmethod
    def generate_svg(cls, text: str, width: int = 280, height: int = 60, bar_color: str = "#000000") -> str:
        """Returns clean standalone SVG containing the barcode and human-readable text."""
        bits = cls.encode_text_to_bits(text)
        n_modules = len(bits)
        module_w = width / max(1, n_modules)

        svg_parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
            f'<rect width="{width}" height="{height}" fill="#ffffff"/>'
        ]

        bar_h = height - 16
        x = 0.0
        for bit in bits:
            if bit == '1':
                svg_parts.append(
                    f'<rect x="{x:.2f}" y="4" width="{module_w + 0.1:.2f}" height="{bar_h}" fill="{bar_color}"/>'
                )
            x += module_w

        svg_parts.append(
            f'<text x="{width/2:.1f}" y="{height - 3}" font-family="Consolas, monospace" font-size="11" '
            f'font-weight="bold" fill="{bar_color}" text-anchor="middle">{text}</text>'
        )
        svg_parts.append('</svg>')
        return "\n".join(svg_parts)


# ==============================================================================
# Pure-Python ISO/IEC 18004 QR Code Generator (Model 2, Byte Mode)
# ==============================================================================

class QRCodeGenerator:
    """
    Pure Python ISO/IEC 18004 QR Code Matrix Generator.
    Encodes text into a 2D bit matrix with standard finder patterns, timing tracks,
    and Reed-Solomon error correction without external C libraries.
    """

    @staticmethod
    def _gf_exp_log():
        """Precomputes Galois Field GF(2^8) exponent and logarithm tables."""
        exp = [0] * 512
        log = [0] * 256
        x = 1
        for i in range(255):
            exp[i] = x
            exp[i + 255] = x
            log[x] = i
            x <<= 1
            if x & 0x100:
                x ^= 0x11D  # QR Field generator polynomial x^8 + x^4 + x^3 + x^2 + 1
        return exp, log

    GF_EXP, GF_LOG = _gf_exp_log.__func__()

    @classmethod
    def _gf_mul(cls, x: int, y: int) -> int:
        if x == 0 or y == 0:
            return 0
        return cls.GF_EXP[cls.GF_LOG[x] + cls.GF_LOG[y]]

    @classmethod
    def _rs_generator_poly(cls, ec_len: int) -> List[int]:
        """Generates Reed-Solomon generator polynomial of degree ec_len."""
        poly = [1]
        for i in range(ec_len):
            factor = [1, cls.GF_EXP[i]]
            new_poly = [0] * (len(poly) + 1)
            for j, p in enumerate(poly):
                new_poly[j] ^= cls._gf_mul(p, factor[0])
                new_poly[j + 1] ^= cls._gf_mul(p, factor[1])
            poly = new_poly
        return poly

    @classmethod
    def _calc_rs_ecc(cls, data_codewords: List[int], ec_len: int) -> List[int]:
        """Calculates Reed-Solomon Error Correction Codewords."""
        gen = cls._rs_generator_poly(ec_len)
        ecc = [0] * ec_len
        for b in data_codewords:
            factor = b ^ ecc[0]
            ecc = ecc[1:] + [0]
            for j in range(ec_len):
                ecc[j] ^= cls._gf_mul(gen[j + 1], factor)
        return ecc

    @classmethod
    def generate_matrix(cls, text: str) -> List[List[bool]]:
        """
        Generates standard 2D boolean QR Matrix (True = dark module, False = light).
        Automatically chooses Version 1 (21x21), Version 2 (25x25), or Version 3 (29x29).
        """
        raw_bytes = text.encode("utf-8")
        byte_len = len(raw_bytes)

        # Versions: (version, matrix_size, total_codewords, ec_codewords)
        if byte_len <= 14:
            version, size, total_cw, ec_len = 1, 21, 26, 10
        elif byte_len <= 26:
            version, size, total_cw, ec_len = 2, 25, 44, 16
        elif byte_len <= 42:
            version, size, total_cw, ec_len = 3, 29, 70, 26
        else:
            version, size, total_cw, ec_len = 4, 33, 100, 36

        data_cap = total_cw - ec_len

        # Construct BitBuffer for Byte Mode (Indicator: 0100)
        bits = "0100"
        bits += f"{byte_len:08b}"
        for b in raw_bytes[:data_cap - 2]:
            bits += f"{b:08b}"

        # Terminator (up to 4 zeros)
        bits += "0000"
        # Pad to byte boundary
        while len(bits) % 8 != 0:
            bits += "0"

        # Pad Codewords (0xEC, 0x11 alternating)
        pad_bytes = [0xEC, 0x11]
        pad_idx = 0
        while len(bits) < data_cap * 8:
            bits += f"{pad_bytes[pad_idx % 2]:08b}"
            pad_idx += 1

        data_cw = [int(bits[i:i+8], 2) for i in range(0, len(bits), 8)][:data_cap]
        ecc_cw = cls._calc_rs_ecc(data_cw, ec_len)
        all_cw = data_cw + ecc_cw

        # Allocate 2D matrix
        matrix: List[List[Optional[bool]]] = [[None for _ in range(size)] for _ in range(size)]

        # 1. Place Finder Patterns (7x7) at (0,0), (size-7, 0), (0, size-7)
        def place_finder(rx: int, ry: int):
            for r in range(7):
                for c in range(7):
                    is_black = (r in (0, 6) or c in (0, 6) or (2 <= r <= 4 and 2 <= c <= 4))
                    matrix[ry + r][rx + c] = is_black
            # Separator quiet ring (1 module)
            for r in range(-1, 8):
                for c in range(-1, 8):
                    if r in (-1, 7) or c in (-1, 7):
                        y, x = ry + r, rx + c
                        if 0 <= y < size and 0 <= x < size:
                            matrix[y][x] = False

        place_finder(0, 0)
        place_finder(size - 7, 0)
        place_finder(0, size - 7)

        # 2. Timing Patterns
        for i in range(8, size - 8):
            matrix[6][i] = (i % 2 == 0)
            matrix[i][6] = (i % 2 == 0)

        # 3. Alignment Pattern (for Version >= 2)
        if version >= 2:
            align_pos = size - 7
            for r in range(-2, 3):
                for c in range(-2, 3):
                    is_black = (abs(r) == 2 or abs(c) == 2 or (r == 0 and c == 0))
                    matrix[align_pos + r][align_pos + c] = is_black

        # Dark module
        matrix[4 * version + 9][8] = True

        # 4. Reserve Format Info bits around finders
        for i in range(9):
            if matrix[8][i] is None:
                matrix[8][i] = False
            if matrix[i][8] is None:
                matrix[i][8] = False
        for i in range(size - 8, size):
            if matrix[8][i] is None:
                matrix[8][i] = False
            if matrix[i][8] is None:
                matrix[i][8] = False

        # 5. Place Data Codewords (Zigzag 2-column paths)
        stream_bits = "".join(f"{b:08b}" for b in all_cw)
        bit_idx = 0
        stream_len = len(stream_bits)

        right = size - 1
        upward = True
        while right > 0:
            if right == 6:  # Skip vertical timing pattern
                right -= 1

            rows = range(size - 1, -1, -1) if upward else range(size)
            for r in rows:
                for c in (right, right - 1):
                    if matrix[r][c] is None:
                        val = (stream_bits[bit_idx] == '1') if bit_idx < stream_len else False
                        # Standard Mask 0: (row + col) % 2 == 0
                        mask = ((r + c) % 2 == 0)
                        matrix[r][c] = val ^ mask
                        bit_idx += 1

            upward = not upward
            right -= 2

        # 6. Apply standard format information (Mask 0, EC level M = 00)
        # Format bits: 101010000010010
        format_bits = "101010000010010"
        for i in range(6):
            matrix[8][i] = (format_bits[i] == '1')
        matrix[8][7] = (format_bits[6] == '1')
        matrix[8][8] = (format_bits[7] == '1')
        matrix[7][8] = (format_bits[8] == '1')
        for i in range(6):
            matrix[5 - i][8] = (format_bits[9 + i] == '1')

        for i in range(8):
            matrix[size - 1 - i][8] = (format_bits[i] == '1')
        for i in range(7):
            matrix[8][size - 7 + i] = (format_bits[8 + i] == '1')

        # Convert remaining None to False
        clean_matrix: List[List[bool]] = []
        for r in range(size):
            clean_matrix.append([bool(matrix[r][c]) for c in range(size)])

        return clean_matrix

    @classmethod
    def generate_svg(cls, text: str, size_px: int = 150) -> str:
        """Generates clean standalone SVG of the QR Code."""
        matrix = cls.generate_matrix(text)
        n = len(matrix)
        quiet = 2
        total_modules = n + 2 * quiet
        scale = size_px / total_modules

        svg_parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{size_px}" height="{size_px}" viewBox="0 0 {size_px} {size_px}">',
            f'<rect width="{size_px}" height="{size_px}" fill="#ffffff"/>'
        ]

        for r in range(n):
            for c in range(n):
                if matrix[r][c]:
                    x = (c + quiet) * scale
                    y = (r + quiet) * scale
                    svg_parts.append(
                        f'<rect x="{x:.2f}" y="{y:.2f}" width="{scale + 0.1:.2f}" height="{scale + 0.1:.2f}" fill="#000000"/>'
                    )

        svg_parts.append('</svg>')
        return "\n".join(svg_parts)


# ==============================================================================
# Assembly Production Tracking Model & Engine
# ==============================================================================

@dataclass
class AssemblyTrackingRecord:
    """Steel assembly fabrication and erection tracking record."""
    assembly_id: str
    guid: str
    phase: int
    main_part_profile: str
    length_mm: float
    total_weight_kg: float
    coating_system: str = "C3 High - Epoxy Zinc 120um"
    grid_location: str = "Grid A-1"
    current_status: TrackingStatus = TrackingStatus.PLANNED
    history: List[Dict[str, Any]] = field(default_factory=list)

    @property
    def barcode_text(self) -> str:
        # Standard compact Tekla fabrication scan code
        return f"TK:{self.assembly_id}:PH{self.phase}"

    @property
    def qr_text(self) -> str:
        # Structured tracking payload
        return f"{self.assembly_id}|{self.phase}|{self.main_part_profile}|{self.total_weight_kg:.0f}kg|{self.current_status.value}"


class AssemblyTrackerEngine:
    """
    Manages assembly tracking ledger, status state machine, barcode scans,
    and shop-floor label generation.
    """

    def __init__(self, scene_objects: Optional[List[Dict[str, Any]]] = None):
        self.assemblies: Dict[str, AssemblyTrackingRecord] = {}
        if scene_objects:
            self.register_assemblies_from_scene(scene_objects)

    def register_assemblies_from_scene(self, scene_objects: List[Dict[str, Any]]) -> Dict[str, AssemblyTrackingRecord]:
        """Extracts assemblies or main member parts from 3D scene objects."""
        now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        for idx, obj in enumerate(scene_objects):
            otype = str(obj.get("type", "")).upper()
            if otype in ("BEAM", "COLUMN", "BRACE", "TRUSS", "CELLULAR_BEAM", "STAIRS"):
                aid = str(obj.get("assembly_mark", obj.get("mark", obj.get("name", f"A{idx + 1}"))))
                guid = str(obj.get("guid", f"guid_{idx + 1}"))
                phase = int(obj.get("phase", 1))
                prof = str(obj.get("profile", "UB 457x191x82"))
                l_mm = float(obj.get("length", 6000.0))
                wt = float(obj.get("weight", (l_mm / 1000.0) * 82.0))

                rec = AssemblyTrackingRecord(
                    assembly_id=aid,
                    guid=guid,
                    phase=phase,
                    main_part_profile=prof,
                    length_mm=l_mm,
                    total_weight_kg=round(wt, 1),
                    grid_location=str(obj.get("grid_location", f"Bay {phase}")),
                    current_status=TrackingStatus.PLANNED,
                    history=[{
                        "status": TrackingStatus.PLANNED.value,
                        "timestamp": now_str,
                        "operator": "TeklaModel",
                        "notes": "Model extraction & tracking record registered."
                    }]
                )
                self.assemblies[aid] = rec

        return self.assemblies

    def scan_code(
        self,
        scanned_text: str,
        new_status: Optional[TrackingStatus] = None,
        operator: str = "ShopScanner",
        notes: str = ""
    ) -> Tuple[bool, str, Optional[AssemblyTrackingRecord]]:
        """
        Processes scanned barcode or QR code string.
        Advances or sets the assembly's tracking status.
        """
        raw = scanned_text.strip()
        target_id: Optional[str] = None

        if raw in self.assemblies:
            target_id = raw
        elif raw.startswith("TK:"):
            parts = raw.split(":")
            if len(parts) >= 2 and parts[1] in self.assemblies:
                target_id = parts[1]
        elif "|" in raw:
            parts = raw.split("|")
            if parts[0] in self.assemblies:
                target_id = parts[0]

        if not target_id or target_id not in self.assemblies:
            return False, f"Barcode '{scanned_text}' not found in assembly database.", None

        rec = self.assemblies[target_id]

        if new_status is None:
            # Advance to next sequence status
            curr_idx = STATUS_SEQUENCE.index(rec.current_status)
            if curr_idx < len(STATUS_SEQUENCE) - 1:
                next_st = STATUS_SEQUENCE[curr_idx + 1]
            else:
                return True, f"Assembly {target_id} already at terminal status {rec.current_status.value}.", rec
        else:
            next_st = new_status

        now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        rec.current_status = next_st
        rec.history.append({
            "status": next_st.value,
            "timestamp": now_str,
            "operator": operator,
            "notes": notes or f"Scanned barcode transition to {next_st.value}"
        })

        return True, f"Successfully updated {target_id} -> {next_st.value}", rec

    def set_status(
        self,
        assembly_id: str,
        status: TrackingStatus,
        operator: str = "User",
        notes: str = ""
    ) -> bool:
        if assembly_id not in self.assemblies:
            return False
        rec = self.assemblies[assembly_id]
        now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        rec.current_status = status
        rec.history.append({
            "status": status.value,
            "timestamp": now_str,
            "operator": operator,
            "notes": notes or f"Manual status set to {status.value}"
        })
        return True

    def get_tracking_kpis(self) -> Dict[str, Any]:
        """Calculates shop and site erection status completion KPIs."""
        total = len(self.assemblies)
        if total == 0:
            return {
                "total_assemblies": 0, "pct_fabricated": 0.0,
                "pct_dispatched": 0.0, "pct_erected": 0.0,
                "total_tonnage": 0.0, "erected_tonnage": 0.0
            }

        counts = {st: 0 for st in TrackingStatus}
        total_wt = 0.0
        erected_wt = 0.0

        for rec in self.assemblies.values():
            counts[rec.current_status] += 1
            total_wt += rec.total_weight_kg
            if rec.current_status in (TrackingStatus.ERECTED, TrackingStatus.QA_ACCEPTED):
                erected_wt += rec.total_weight_kg

        # Cumulative fabrications
        fab_or_higher = sum(
            counts[st] for st in [
                TrackingStatus.FABRICATED, TrackingStatus.SURFACE_TREATED,
                TrackingStatus.DISPATCHED, TrackingStatus.DELIVERED_TO_SITE,
                TrackingStatus.ERECTED, TrackingStatus.QA_ACCEPTED
            ]
        )
        disp_or_higher = sum(
            counts[st] for st in [
                TrackingStatus.DISPATCHED, TrackingStatus.DELIVERED_TO_SITE,
                TrackingStatus.ERECTED, TrackingStatus.QA_ACCEPTED
            ]
        )
        erect_or_higher = counts[TrackingStatus.ERECTED] + counts[TrackingStatus.QA_ACCEPTED]

        return {
            "total_assemblies": total,
            "pct_fabricated": round((fab_or_higher / total) * 100.0, 1),
            "pct_dispatched": round((disp_or_higher / total) * 100.0, 1),
            "pct_erected": round((erect_or_higher / total) * 100.0, 1),
            "total_tonnage": round(total_wt / 1000.0, 2),
            "erected_tonnage": round(erected_wt / 1000.0, 2),
            "counts": {st.value: counts[st] for st in TrackingStatus}
        }

    @staticmethod
    def generate_printable_label_svg(
        record: AssemblyTrackingRecord,
        project_name: str = "NexTructures Fabrication",
        width_mm: int = 100,
        height_mm: int = 60
    ) -> str:
        """
        Generates standard 100x60mm shop floor adhesive shipping & fabrication label
        with bold mark, specs, Code 128 barcode, and 2D QR Code.
        """
        w_px = width_mm * 4
        h_px = height_mm * 4

        code128_svg = Code128Generator.generate_svg(record.barcode_text, width=220, height=45)
        qr_svg = QRCodeGenerator.generate_svg(record.qr_text, size_px=80)

        svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w_px}" height="{h_px}" viewBox="0 0 {w_px} {h_px}" style="background-color: #ffffff; border: 2px solid #000000;">
  <!-- Header Bar -->
  <rect x="0" y="0" width="{w_px}" height="32" fill="#2d2d30"/>
  <text x="12" y="21" font-family="Segoe UI, sans-serif" font-size="13" font-weight="bold" fill="#ffffff">{project_name}</text>
  <text x="{w_px - 12}" y="21" font-family="Segoe UI, sans-serif" font-size="12" font-weight="bold" fill="#4ec9b0" text-anchor="end">PHASE {record.phase}</text>

  <!-- Big Bold Assembly Mark -->
  <text x="15" y="70" font-family="Arial Black, Impact, sans-serif" font-size="34" font-weight="900" fill="#000000">{record.assembly_id}</text>

  <!-- Specs details -->
  <text x="15" y="92" font-family="Segoe UI, sans-serif" font-size="12" font-weight="bold" fill="#333333">Profile: {record.main_part_profile}</text>
  <text x="15" y="108" font-family="Segoe UI, sans-serif" font-size="11" fill="#444444">Length: {record.length_mm:.0f} mm  |  Weight: {record.total_weight_kg:.1f} kg</text>
  <text x="15" y="124" font-family="Segoe UI, sans-serif" font-size="10" fill="#666666">Loc: {record.grid_location}  |  Paint: {record.coating_system[:22]}</text>

  <!-- QR Code (Right side) -->
  <g transform="translate({w_px - 95}, 40)">
    {qr_svg}
  </g>

  <!-- Divider Line -->
  <line x1="12" y1="134" x2="{w_px - 12}" y2="134" stroke="#cccccc" stroke-width="1"/>

  <!-- Code 128 Barcode (Bottom) -->
  <g transform="translate(15, 142)">
    {code128_svg}
  </g>

  <!-- Status Stamp -->
  <rect x="{w_px - 125}" y="195" width="115" height="24" rx="4" fill="{STATUS_COLORS.get(record.current_status, '#333333')}"/>
  <text x="{w_px - 67}" y="212" font-family="Segoe UI, sans-serif" font-size="11" font-weight="bold" fill="#ffffff" text-anchor="middle">{record.current_status.value}</text>
</svg>"""
        return svg
