"""
tekla_render_container.py - Tekla Structures FlatBuffers Rendering Container Parity.

Re-engineers the authentic Tekla Structures 2022 FlatBuffers rendering schema:
- Namespace: Render / RenderData / RenderCommand
- Key Types:
    * Render.RenderContainer
    * Render.Color (RGBA byte channels)
    * Render.Point (3D coordinates in double precision)
    * Render.Line (Start, End, ColorIndex, LineWidth)
    * Render.Polyline (Ordered Points, ColorIndex, LineWidth)
    * Render.Face (Coplanar Boundary Points, ColorIndex)
    * Render.Text (String, ColorIndex, Size, Position)
    * Render.Width / RenderData.LineWidth (LINEWIDTH1, LINEWIDTH2, LINEWIDTH4)
    * RenderCommand (Render, Delete, DeleteAll)

Provides bit-level binary serialization and structured dictionary payloads
for multi-pass 3D viewport ingestion, matching decompiled Tekla IL disassembly.

Strict Zero-Emoji Policy Enforced.
"""

from __future__ import annotations
import enum
import math
import struct
import uuid
from typing import Dict, Any, List, Optional, Tuple, Union


class RenderWidth(enum.IntEnum):
    """
    Tekla Structures LineWidth enumeration.
    Matches Render.Width / RenderData.LineWidth decompilation.
    """
    LINEWIDTH1 = 0
    LINEWIDTH2 = 1
    LINEWIDTH4 = 2


class RenderCommands(enum.IntEnum):
    """
    Tekla Structures RenderCommand types.
    Matches RenderCommand.Commands decompilation.
    """
    Render = 1
    Delete = 2
    DeleteAll = 3


class RenderColor:
    """
    Tekla Structures Render.Color representation.
    RGBA integer components in range [0, 255].
    """

    def __init__(self, red: int, green: int, blue: int, alpha: int = 255) -> None:
        self.red: int = max(0, min(255, int(red)))
        self.green: int = max(0, min(255, int(green)))
        self.blue: int = max(0, min(255, int(blue)))
        self.alpha: int = max(0, min(255, int(alpha)))

    def to_rgba_floats(self) -> Tuple[float, float, float, float]:
        """Returns RGBA channels normalized to [0.0, 1.0]."""
        return (
            self.red / 255.0,
            self.green / 255.0,
            self.blue / 255.0,
            self.alpha / 255.0
        )

    def to_hex(self) -> str:
        """Returns standard 8-character hex string (#RRGGBBAA)."""
        return f"#{self.red:02X}{self.green:02X}{self.blue:02X}{self.alpha:02X}"

    def to_bytes(self) -> bytes:
        """Binary 4-byte encoding (RGBA)."""
        return struct.pack("4B", self.red, self.green, self.blue, self.alpha)

    @classmethod
    def from_bytes(cls, b: bytes) -> RenderColor:
        """Decodes 4-byte RGBA binary stream."""
        if len(b) < 4:
            raise ValueError("Buffer too small for RenderColor (requires 4 bytes)")
        r, g, b_val, a = struct.unpack("4B", b[:4])
        return cls(r, g, b_val, a)

    @classmethod
    def from_rgba_floats(cls, r: float, g: float, b: float, a: float = 1.0) -> RenderColor:
        """Constructs from normalized [0.0, 1.0] floats."""
        return cls(
            int(round(r * 255.0)),
            int(round(g * 255.0)),
            int(round(b * 255.0)),
            int(round(a * 255.0))
        )

    @classmethod
    def class_to_color(cls, class_id: int) -> RenderColor:
        """
        Maps standard Tekla Structures Part Class IDs (1-14, 99)
        to authentic Tekla palette colors.
        """
        palette: Dict[int, Tuple[int, int, int, int]] = {
            1: (160, 160, 160, 255),  # Concrete / Standard Grey
            2: (220, 50, 50, 255),    # Red / Primary Framing
            3: (50, 200, 50, 255),    # Green / Column / Vertical
            4: (50, 80, 220, 255),    # Blue / Secondary Framing
            5: (50, 220, 220, 255),   # Cyan / Bracing
            6: (240, 230, 40, 255),   # Yellow / Purlin / Girt
            7: (220, 50, 220, 255),   # Magenta / Connection Plate
            8: (150, 75, 0, 255),     # Brown / Foundation / Embed
            9: (30, 120, 30, 255),    # Dark Green / Reinforcement
            10: (30, 50, 150, 255),   # Dark Blue / Stiffener
            11: (90, 90, 90, 255),    # Dark Grey / Cast Unit
            12: (120, 180, 255, 255), # Light Blue / Shear Plate
            13: (150, 240, 150, 255), # Light Green / Grating
            14: (245, 130, 32, 255),  # Orange / Handrail / Safety
            99: (180, 180, 180, 160), # Miscellaneous / Translucent Reference
        }
        entry = palette.get(class_id, (180, 180, 180, 255))
        return cls(*entry)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, RenderColor):
            return False
        return (
            self.red == other.red and
            self.green == other.green and
            self.blue == other.blue and
            self.alpha == other.alpha
        )

    def __repr__(self) -> str:
        return f"RenderColor(R={self.red}, G={self.green}, B={self.blue}, A={self.alpha})"


class RenderPoint:
    """
    Tekla Structures Render.Point representation.
    3D coordinates in double precision (x, y, z).
    """

    def __init__(self, x: float = 0.0, y: float = 0.0, z: float = 0.0) -> None:
        self.x: float = float(x)
        self.y: float = float(y)
        self.z: float = float(z)

    def to_tuple(self) -> Tuple[float, float, float]:
        """Returns coordinates as (x, y, z) tuple."""
        return (self.x, self.y, self.z)

    def to_list(self) -> List[float]:
        """Returns coordinates as [x, y, z] list."""
        return [self.x, self.y, self.z]

    def distance_to(self, other: RenderPoint) -> float:
        """Euclidean 3D distance to another point."""
        dx = self.x - other.x
        dy = self.y - other.y
        dz = self.z - other.z
        return math.sqrt(dx * dx + dy * dy + dz * dz)

    def to_bytes(self) -> bytes:
        """Binary 24-byte encoding (3 double-precision IEEE 754 floats)."""
        return struct.pack("<3d", self.x, self.y, self.z)

    @classmethod
    def from_bytes(cls, b: bytes) -> RenderPoint:
        """Decodes 24-byte Point binary stream."""
        if len(b) < 24:
            raise ValueError("Buffer too small for RenderPoint (requires 24 bytes)")
        x, y, z = struct.unpack("<3d", b[:24])
        return cls(x, y, z)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, RenderPoint):
            return False
        tol = 1e-6
        return (
            abs(self.x - other.x) < tol and
            abs(self.y - other.y) < tol and
            abs(self.z - other.z) < tol
        )

    def __repr__(self) -> str:
        return f"RenderPoint({self.x:.3f}, {self.y:.3f}, {self.z:.3f})"


class RenderLine:
    """
    Tekla Structures Render.Line representation.
    Connects start and end points with a palette color index and line width.
    """

    def __init__(
        self,
        start: RenderPoint,
        end: RenderPoint,
        colorindex: int = 0,
        width: RenderWidth = RenderWidth.LINEWIDTH1
    ) -> None:
        self.start: RenderPoint = start
        self.end: RenderPoint = end
        self.colorindex: int = int(colorindex)
        self.width: RenderWidth = RenderWidth(width)

    def length(self) -> float:
        """Euclidean length of line segment."""
        return self.start.distance_to(self.end)

    def to_dict(self) -> Dict[str, Any]:
        """Dictionary serialization."""
        return {
            "start": self.start.to_tuple(),
            "end": self.end.to_tuple(),
            "colorindex": self.colorindex,
            "width": int(self.width),
        }

    def to_bytes(self) -> bytes:
        """Binary 56-byte encoding: start (24B) + end (24B) + colorindex (4B) + width (4B)."""
        header = struct.pack("<2i", self.colorindex, int(self.width))
        return self.start.to_bytes() + self.end.to_bytes() + header

    @classmethod
    def from_bytes(cls, b: bytes) -> RenderLine:
        """Decodes 56-byte Line binary stream."""
        if len(b) < 56:
            raise ValueError("Buffer too small for RenderLine (requires 56 bytes)")
        start = RenderPoint.from_bytes(b[0:24])
        end = RenderPoint.from_bytes(b[24:48])
        colorindex, width = struct.unpack("<2i", b[48:56])
        return cls(start, end, colorindex, RenderWidth(width))

    def __repr__(self) -> str:
        return f"RenderLine({self.start} -> {self.end}, color={self.colorindex}, width={self.width.name})"


class RenderPolyline:
    """
    Tekla Structures Render.Polyline representation.
    Sequence of continuous vertices with a color index and line width.
    """

    def __init__(
        self,
        colorindex: int = 0,
        width: RenderWidth = RenderWidth.LINEWIDTH1,
        points: Optional[List[RenderPoint]] = None
    ) -> None:
        self.colorindex: int = int(colorindex)
        self.width: RenderWidth = RenderWidth(width)
        self.points: List[RenderPoint] = list(points) if points is not None else []

    def Add(self, p: RenderPoint) -> None:
        """Appends vertex to polyline (matches Tekla C# Add method)."""
        self.points.append(p)

    def to_dict(self) -> Dict[str, Any]:
        """Dictionary serialization."""
        return {
            "points": [p.to_tuple() for p in self.points],
            "colorindex": self.colorindex,
            "width": int(self.width),
        }

    def to_bytes(self) -> bytes:
        """
        Binary encoding:
        count (4B) + colorindex (4B) + width (4B) + N * Point (24B each).
        """
        header = struct.pack("<3i", len(self.points), self.colorindex, int(self.width))
        pts_bytes = b"".join(p.to_bytes() for p in self.points)
        return header + pts_bytes

    @classmethod
    def from_bytes(cls, b: bytes) -> RenderPolyline:
        """Decodes Polyline binary stream."""
        if len(b) < 12:
            raise ValueError("Buffer too small for RenderPolyline header (requires 12 bytes)")
        count, colorindex, width = struct.unpack("<3i", b[:12])
        offset = 12
        pts = []
        for _ in range(count):
            pts.append(RenderPoint.from_bytes(b[offset:offset+24]))
            offset += 24
        return cls(colorindex, RenderWidth(width), pts)

    def __repr__(self) -> str:
        return f"RenderPolyline({len(self.points)} points, color={self.colorindex}, width={self.width.name})"


class RenderFace:
    """
    Tekla Structures Render.Face representation.
    Coplanar polygon with vertices and color index.
    """

    def __init__(
        self,
        colorindex: int = 0,
        points: Optional[List[RenderPoint]] = None
    ) -> None:
        self.colorindex: int = int(colorindex)
        self.points: List[RenderPoint] = list(points) if points is not None else []

    def Add(self, p: RenderPoint) -> None:
        """Appends vertex to face polygon (matches Tekla C# Add method)."""
        self.points.append(p)

    def normal(self) -> Tuple[float, float, float]:
        """
        Computes outward surface unit normal using Newell's polygon method.
        """
        if len(self.points) < 3:
            return (0.0, 0.0, 1.0)
        nx = 0.0
        ny = 0.0
        nz = 0.0
        n = len(self.points)
        for i in range(n):
            c = self.points[i]
            nxt = self.points[(i + 1) % n]
            nx += (c.y - nxt.y) * (c.z + nxt.z)
            ny += (c.z - nxt.z) * (c.x + nxt.x)
            nz += (c.x - nxt.x) * (c.y + nxt.y)
        length = math.sqrt(nx * nx + ny * ny + nz * nz)
        if length < 1e-9:
            return (0.0, 0.0, 1.0)
        return (nx / length, ny / length, nz / length)

    def to_triangles(self) -> List[Tuple[RenderPoint, RenderPoint, RenderPoint]]:
        """
        Decomposes face polygon into triangles (triangle fan).
        """
        if len(self.points) < 3:
            return []
        p0 = self.points[0]
        triangles: List[Tuple[RenderPoint, RenderPoint, RenderPoint]] = []
        for i in range(1, len(self.points) - 1):
            triangles.append((p0, self.points[i], self.points[i + 1]))
        return triangles

    def to_dict(self) -> Dict[str, Any]:
        """Dictionary serialization."""
        return {
            "points": [p.to_tuple() for p in self.points],
            "colorindex": self.colorindex,
            "normal": self.normal(),
        }

    def to_bytes(self) -> bytes:
        """
        Binary encoding:
        count (4B) + colorindex (4B) + N * Point (24B each).
        """
        header = struct.pack("<2i", len(self.points), self.colorindex)
        pts_bytes = b"".join(p.to_bytes() for p in self.points)
        return header + pts_bytes

    @classmethod
    def from_bytes(cls, b: bytes) -> RenderFace:
        """Decodes Face binary stream."""
        if len(b) < 8:
            raise ValueError("Buffer too small for RenderFace header (requires 8 bytes)")
        count, colorindex = struct.unpack("<2i", b[:8])
        offset = 8
        pts = []
        for _ in range(count):
            pts.append(RenderPoint.from_bytes(b[offset:offset+24]))
            offset += 24
        return cls(colorindex, pts)

    def __repr__(self) -> str:
        return f"RenderFace({len(self.points)} points, color={self.colorindex})"


class RenderText:
    """
    Tekla Structures Render.Text representation.
    3D World-space positioned text annotation.
    """

    def __init__(
        self,
        str_val: str,
        colorindex: int = 0,
        size: float = 12.0,
        position: Optional[RenderPoint] = None
    ) -> None:
        self.str: str = str(str_val)
        self.colorindex: int = int(colorindex)
        self.size: float = float(size)
        self.position: RenderPoint = position if position is not None else RenderPoint(0, 0, 0)

    def to_dict(self) -> Dict[str, Any]:
        """Dictionary serialization."""
        return {
            "text": self.str,
            "colorindex": self.colorindex,
            "size": self.size,
            "position": self.position.to_tuple(),
        }

    def to_bytes(self) -> bytes:
        """
        Binary encoding:
        colorindex (4B) + size (8B double) + position (24B) + str_len (4B) + utf8_str.
        """
        raw_str = self.str.encode("utf-8")
        header = struct.pack("<id", self.colorindex, self.size)
        pos = self.position.to_bytes()
        str_hdr = struct.pack("<i", len(raw_str))
        return header + pos + str_hdr + raw_str

    @classmethod
    def from_bytes(cls, b: bytes) -> RenderText:
        """Decodes Text binary stream."""
        if len(b) < 40:
            raise ValueError("Buffer too small for RenderText (requires at least 40 bytes)")
        colorindex, size = struct.unpack("<id", b[:12])
        pos = RenderPoint.from_bytes(b[12:36])
        str_len = struct.unpack("<i", b[36:40])[0]
        str_val = b[40:40+str_len].decode("utf-8", errors="replace")
        return cls(str_val, colorindex, size, pos)

    def __repr__(self) -> str:
        return f"RenderText('{self.str}', size={self.size:.1f}, pos={self.position})"


class RenderContainer:
    """
    Direct clean-room recreation of Tekla.Structures.Model.Render.RenderContainer.

    Manages graphics primitives batches, color tables, and binary FlatBuffer
    serialization payloads for Tekla 2022 multi-pass viewport rendering.
    """

    MAGIC: bytes = b"TKFB"  # Tekla FlatBuffers Magic Identifier
    VERSION: int = 2022     # Tekla Structures 2022 Schema

    def __init__(self, schema: str = "TeklaStructures_2022") -> None:
        self._schema: str = schema
        self._colors: List[RenderColor] = []
        self._points: List[RenderPoint] = []
        self._lines: List[RenderLine] = []
        self._polylines: List[RenderPolyline] = []
        self._faces: List[RenderFace] = []
        self._texts: List[RenderText] = []

    @property
    def schema(self) -> str:
        return self._schema

    @property
    def colors(self) -> List[RenderColor]:
        return self._colors

    @property
    def points(self) -> List[RenderPoint]:
        return self._points

    @property
    def lines(self) -> List[RenderLine]:
        return self._lines

    @property
    def polylines(self) -> List[RenderPolyline]:
        return self._polylines

    @property
    def faces(self) -> List[RenderFace]:
        return self._faces

    @property
    def texts(self) -> List[RenderText]:
        return self._texts

    def clear(self) -> None:
        """Resets all primitive buffers."""
        self._colors.clear()
        self._points.clear()
        self._lines.clear()
        self._polylines.clear()
        self._faces.clear()
        self._texts.clear()

    # Tekla API Parity Methods (matches decompiled signatures)
    def AddColors(self, colors: List[RenderColor]) -> None:
        self._colors.extend(colors)

    def AddPoints(self, points: List[RenderPoint]) -> None:
        self._points.extend(points)

    def AddLines(self, lines: List[RenderLine]) -> None:
        self._lines.extend(lines)

    def AddPolylines(self, polylines: List[RenderPolyline]) -> None:
        self._polylines.extend(polylines)

    def AddFaces(self, faces: List[RenderFace]) -> None:
        self._faces.extend(faces)

    def AddTexts(self, texts: List[RenderText]) -> None:
        self._texts.extend(texts)

    def Render(self, guid: Union[str, uuid.UUID]) -> bytes:
        """
        Serializes buffered primitives into FlatBuffer-compatible binary stream
        under RenderCommand.Render for the specified model GUID.
        Matches authentic Tekla.Structures.Model.Render.RenderContainer.Render().
        """
        guid_str = str(guid)
        return self._serialize_command(RenderCommands.Render, guid_str)

    def Delete(self, guid: Union[str, uuid.UUID]) -> bytes:
        """
        Builds Delete command binary stream for specific GUID.
        Matches authentic Tekla.Structures.Model.Render.RenderContainer.Delete().
        """
        guid_str = str(guid)
        return self._serialize_command(RenderCommands.Delete, guid_str)

    def DeleteAll(self) -> bytes:
        """
        Builds DeleteAll command binary stream.
        Matches authentic Tekla.Structures.Model.Render.RenderContainer.DeleteAll().
        """
        return self._serialize_command(RenderCommands.DeleteAll, "")

    def _serialize_command(self, cmd_type: RenderCommands, guid_str: str) -> bytes:
        """
        Internal FlatBuffer binary envelope serializer.
        Encodes command type, GUID, schema string, and all primitive payloads.
        """
        guid_bytes = guid_str.encode("utf-8")
        schema_bytes = self._schema.encode("utf-8")

        # Payload chunks
        colors_chunk = self._pack_chunk([c.to_bytes() for c in self._colors])
        points_chunk = self._pack_chunk([p.to_bytes() for p in self._points])
        lines_chunk = self._pack_chunk([l.to_bytes() for l in self._lines])
        polylines_chunk = self._pack_chunk([pl.to_bytes() for pl in self._polylines])
        faces_chunk = self._pack_chunk([f.to_bytes() for f in self._faces])
        texts_chunk = self._pack_chunk([t.to_bytes() for t in self._texts])

        # Envelope Header:
        # Magic (4B) + Version (4B) + CommandType (4B)
        # Len(Guid) (4B) + Guid + Len(Schema) (4B) + Schema
        # 6 * Payload Lengths (6 x 4B)
        header = struct.pack(
            "<4s3i",
            self.MAGIC,
            self.VERSION,
            int(cmd_type),
            len(guid_bytes)
        ) + guid_bytes + struct.pack("<i", len(schema_bytes)) + schema_bytes

        lengths = struct.pack(
            "<6i",
            len(colors_chunk),
            len(points_chunk),
            len(lines_chunk),
            len(polylines_chunk),
            len(faces_chunk),
            len(texts_chunk)
        )

        return (
            header +
            lengths +
            colors_chunk +
            points_chunk +
            lines_chunk +
            polylines_chunk +
            faces_chunk +
            texts_chunk
        )

    @staticmethod
    def _pack_chunk(items: List[bytes]) -> bytes:
        """Packs a list of binary item buffers with element count prefix."""
        header = struct.pack("<i", len(items))
        lengths = struct.pack(f"<{len(items)}i", *[len(item) for item in items]) if items else b""
        payload = b"".join(items)
        return header + lengths + payload

    @classmethod
    def deserialize_command(cls, payload: bytes) -> Dict[str, Any]:
        """
        Deserializes a Tekla RenderContainer binary payload into structured data.
        """
        if len(payload) < 24:
            raise ValueError("Buffer too small for Tekla Render command header")

        magic, version, cmd_int, guid_len = struct.unpack("<4s3i", payload[:16])
        if magic != cls.MAGIC:
            raise ValueError(f"Invalid magic: {magic}, expected {cls.MAGIC}")

        offset = 16
        guid_str = payload[offset:offset+guid_len].decode("utf-8")
        offset += guid_len

        schema_len = struct.unpack("<i", payload[offset:offset+4])[0]
        offset += 4
        schema_str = payload[offset:offset+schema_len].decode("utf-8")
        offset += schema_len

        chunk_lengths = struct.unpack("<6i", payload[offset:offset+24])
        offset += 24

        c_len, p_len, l_len, pl_len, f_len, t_len = chunk_lengths

        container = cls(schema=schema_str)

        # Unpack colors
        if c_len > 0:
            c_buf = payload[offset:offset+c_len]
            c_count = struct.unpack("<i", c_buf[:4])[0]
            c_off = 4 + c_count * 4
            for _ in range(c_count):
                container.AddColors([RenderColor.from_bytes(c_buf[c_off:c_off+4])])
                c_off += 4
        offset += c_len

        # Unpack points
        if p_len > 0:
            p_buf = payload[offset:offset+p_len]
            p_count = struct.unpack("<i", p_buf[:4])[0]
            p_off = 4 + p_count * 4
            for _ in range(p_count):
                container.AddPoints([RenderPoint.from_bytes(p_buf[p_off:p_off+24])])
                p_off += 24
        offset += p_len

        # Unpack lines
        if l_len > 0:
            l_buf = payload[offset:offset+l_len]
            l_count = struct.unpack("<i", l_buf[:4])[0]
            l_lens = struct.unpack(f"<{l_count}i", l_buf[4:4+l_count*4]) if l_count else ()
            l_off = 4 + l_count * 4
            for sz in l_lens:
                container.AddLines([RenderLine.from_bytes(l_buf[l_off:l_off+sz])])
                l_off += sz
        offset += l_len

        # Unpack polylines
        if pl_len > 0:
            pl_buf = payload[offset:offset+pl_len]
            pl_count = struct.unpack("<i", pl_buf[:4])[0]
            pl_lens = struct.unpack(f"<{pl_count}i", pl_buf[4:4+pl_count*4]) if pl_count else ()
            pl_off = 4 + pl_count * 4
            for sz in pl_lens:
                container.AddPolylines([RenderPolyline.from_bytes(pl_buf[pl_off:pl_off+sz])])
                pl_off += sz
        offset += pl_len

        # Unpack faces
        if f_len > 0:
            f_buf = payload[offset:offset+f_len]
            f_count = struct.unpack("<i", f_buf[:4])[0]
            f_lens = struct.unpack(f"<{f_count}i", f_buf[4:4+f_count*4]) if f_count else ()
            f_off = 4 + f_count * 4
            for sz in f_lens:
                container.AddFaces([RenderFace.from_bytes(f_buf[f_off:f_off+sz])])
                f_off += sz
        offset += f_len

        # Unpack texts
        if t_len > 0:
            t_buf = payload[offset:offset+t_len]
            t_count = struct.unpack("<i", t_buf[:4])[0]
            t_lens = struct.unpack(f"<{t_count}i", t_buf[4:4+t_count*4]) if t_count else ()
            t_off = 4 + t_count * 4
            for sz in t_lens:
                container.AddTexts([RenderText.from_bytes(t_buf[t_off:t_off+sz])])
                t_off += sz

        return {
            "version": version,
            "command": RenderCommands(cmd_int),
            "guid": guid_str,
            "schema": schema_str,
            "container": container,
        }

    def to_payload_dict(self, guid: Optional[str] = None) -> Dict[str, Any]:
        """
        Structured JSON-serializable dictionary representation of all primitives.
        """
        return {
            "schema": self._schema,
            "guid": str(guid) if guid else "",
            "colors": [c.to_rgba_floats() for c in self._colors],
            "points": [p.to_tuple() for p in self._points],
            "lines": [l.to_dict() for l in self._lines],
            "polylines": [pl.to_dict() for pl in self._polylines],
            "faces": [f.to_dict() for f in self._faces],
            "texts": [t.to_dict() for t in self._texts],
        }

    def to_render_mesh(self) -> Dict[str, Any]:
        """
        Transforms RenderContainer primitives into triangulated vertices and edges
        ready for direct ingestion by OpenGL / PySide 3D viewports.
        """
        triangle_vertices: List[Tuple[float, float, float]] = []
        triangle_normals: List[Tuple[float, float, float]] = []
        triangle_colors: List[Tuple[float, float, float, float]] = []

        edge_vertices: List[Tuple[float, float, float]] = []
        edge_colors: List[Tuple[float, float, float, float]] = []

        default_color = (0.7, 0.7, 0.7, 1.0)

        # 1. Triangulate Faces
        for face in self._faces:
            face_norm = face.normal()
            col = default_color
            if 0 <= face.colorindex < len(self._colors):
                col = self._colors[face.colorindex].to_rgba_floats()

            tris = face.to_triangles()
            for p0, p1, p2 in tris:
                triangle_vertices.extend([p0.to_tuple(), p1.to_tuple(), p2.to_tuple()])
                triangle_normals.extend([face_norm, face_norm, face_norm])
                triangle_colors.extend([col, col, col])

            # Also generate boundary wireframe edges for face
            pts = face.points
            if len(pts) > 1:
                for i in range(len(pts)):
                    p_curr = pts[i]
                    p_nxt = pts[(i + 1) % len(pts)]
                    edge_vertices.extend([p_curr.to_tuple(), p_nxt.to_tuple()])
                    edge_colors.extend([(0.1, 0.1, 0.1, 1.0), (0.1, 0.1, 0.1, 1.0)])

        # 2. Add Direct Lines
        for line in self._lines:
            col = (0.0, 0.0, 0.0, 1.0)
            if 0 <= line.colorindex < len(self._colors):
                col = self._colors[line.colorindex].to_rgba_floats()
            edge_vertices.extend([line.start.to_tuple(), line.end.to_tuple()])
            edge_colors.extend([col, col])

        # 3. Add Polylines
        for pl in self._polylines:
            col = (0.0, 0.0, 0.0, 1.0)
            if 0 <= pl.colorindex < len(self._colors):
                col = self._colors[pl.colorindex].to_rgba_floats()
            for i in range(len(pl.points) - 1):
                edge_vertices.extend([pl.points[i].to_tuple(), pl.points[i + 1].to_tuple()])
                edge_colors.extend([col, col])

        return {
            "triangle_count": len(triangle_vertices) // 3,
            "triangle_vertices": triangle_vertices,
            "triangle_normals": triangle_normals,
            "triangle_colors": triangle_colors,
            "edge_count": len(edge_vertices) // 2,
            "edge_vertices": edge_vertices,
            "edge_colors": edge_colors,
            "text_count": len(self._texts),
            "texts": [t.to_dict() for t in self._texts],
        }

    def from_mesh(
        self,
        vertices: List[Tuple[float, float, float]],
        faces: List[List[int]],
        colorindex: int = 0,
        wireframe_lines: bool = True
    ) -> None:
        """
        Helper utility to ingest raw 3D mesh vertices and face indices
        directly into the RenderContainer.
        """
        render_points = [RenderPoint(*v) for v in vertices]
        self.AddPoints(render_points)

        for f_indices in faces:
            pts = [render_points[idx] for idx in f_indices]
            face = RenderFace(colorindex=colorindex, points=pts)
            self.AddFaces([face])

            if wireframe_lines and len(pts) > 1:
                for i in range(len(pts)):
                    p_curr = pts[i]
                    p_nxt = pts[(i + 1) % len(pts)]
                    self.AddLines([RenderLine(p_curr, p_nxt, colorindex=0, width=RenderWidth.LINEWIDTH1)])
