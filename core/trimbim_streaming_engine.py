"""
core.trimbim_streaming_engine

TrimBIM (.trb) binary mesh streaming and visualization engine.
Mirrors Trimble.Technology.TrimBim.dll and ZKIT-TrimBIM.dll.
Provides binary chunked I/O (TRMB magic), octahedral normal compression,
instanced mesh transformations, multi-level of detail (LOD), and frustum culling.
Strict Zero-Emoji Policy.
"""

from __future__ import annotations
import math
import struct
from dataclasses import dataclass, field
from typing import List, Tuple, Dict, Any, Optional

TRIMBIM_MAGIC = b"TRMB"
TRIMBIM_VERSION = 2


class OctahedralNormalCompressor:
    """Compresses 3D unit normal vectors into two signed 8-bit integers (2 bytes)."""

    @staticmethod
    def encode(nx: float, ny: float, nz: float) -> Tuple[int, int]:
        l = math.sqrt(nx * nx + ny * ny + nz * nz)
        if l > 1e-9:
            nx, ny, nz = nx / l, ny / l, nz / l
        else:
            nx, ny, nz = 0.0, 0.0, 1.0

        # L1 norm projection
        inv_l1 = 1.0 / (abs(nx) + abs(ny) + abs(nz))
        ox = nx * inv_l1
        oy = ny * inv_l1

        if nz < 0.0:
            # Octahedral folding
            folded_x = (1.0 - abs(oy)) * (1.0 if ox >= 0.0 else -1.0)
            folded_y = (1.0 - abs(ox)) * (1.0 if oy >= 0.0 else -1.0)
            ox, oy = folded_x, folded_y

        bx = int(round(ox * 127.0))
        by = int(round(oy * 127.0))
        return (max(-128, min(127, bx)), max(-128, min(127, by)))

    @staticmethod
    def decode(bx: int, by: int) -> Tuple[float, float, float]:
        ox = bx / 127.0
        oy = by / 127.0
        oz = 1.0 - abs(ox) - abs(oy)

        if oz < 0.0:
            t = abs(ox)
            ox = (1.0 - abs(oy)) * (1.0 if ox >= 0.0 else -1.0)
            oy = (1.0 - t) * (1.0 if oy >= 0.0 else -1.0)

        l = math.sqrt(ox * ox + oy * oy + oz * oz)
        if l > 1e-9:
            return (ox / l, oy / l, oz / l)
        return (0.0, 0.0, 1.0)


@dataclass
class TrimBimMesh:
    mesh_id: int
    vertices: List[Tuple[float, float, float]] = field(default_factory=list)
    indices: List[int] = field(default_factory=list)
    encoded_normals: List[Tuple[int, int]] = field(default_factory=list)
    lod_level: int = 0  # 0: Full, 1: Medium, 2: Box

    def triangle_count(self) -> int:
        return len(self.indices) // 3


@dataclass
class TrimBimInstance:
    mesh_id: int
    matrix_16: List[float]  # 4x4 row-major
    color_rgba: Tuple[int, int, int, int] = (180, 180, 180, 255)
    object_id: int = 0


class TrimBimStreamWriter:
    """Serializes mesh geometries and instances into binary TrimBIM (.trb) format."""

    @staticmethod
    def write(meshes: List[TrimBimMesh], instances: List[TrimBimInstance], bbox: Tuple[float, float, float, float, float, float]) -> bytes:
        data = bytearray()

        # 1. Header (TRMB magic, version, bbox 6 floats, mesh_count, instance_count)
        data.extend(TRIMBIM_MAGIC)
        data.extend(struct.pack("<I", TRIMBIM_VERSION))
        data.extend(struct.pack("<6f", *bbox))
        data.extend(struct.pack("<II", len(meshes), len(instances)))

        # 2. Meshes section
        for m in meshes:
            n_verts = len(m.vertices)
            n_indices = len(m.indices)
            data.extend(struct.pack("<IIIB", m.mesh_id, n_verts, n_indices, m.lod_level))

            # Vertices
            for v in m.vertices:
                data.extend(struct.pack("<3f", *v))

            # Indices
            for idx in m.indices:
                data.extend(struct.pack("<I", idx))

            # Octahedral Normals
            for norm in m.encoded_normals:
                data.extend(struct.pack("<2b", *norm))

        # 3. Instances section
        for inst in instances:
            data.extend(struct.pack("<I", inst.mesh_id))
            data.extend(struct.pack("<16f", *inst.matrix_16))
            data.extend(struct.pack("<4B", *inst.color_rgba))
            data.extend(struct.pack("<I", inst.object_id))

        return bytes(data)


class TrimBimStreamReader:
    """Deserializes binary TrimBIM (.trb) streams."""

    @staticmethod
    def read(raw_bytes: bytes) -> Dict[str, Any]:
        if len(raw_bytes) < 40:
            raise ValueError("Buffer too small for TrimBIM header")

        offset = 0
        magic = raw_bytes[offset:offset+4]
        offset += 4
        if magic != TRIMBIM_MAGIC:
            raise ValueError(f"Invalid TrimBIM magic: {magic!r}")

        version, = struct.unpack_from("<I", raw_bytes, offset)
        offset += 4

        bbox = struct.unpack_from("<6f", raw_bytes, offset)
        offset += 24

        n_meshes, n_instances = struct.unpack_from("<II", raw_bytes, offset)
        offset += 8

        # Read Meshes
        meshes: List[TrimBimMesh] = []
        for _ in range(n_meshes):
            mesh_id, n_verts, n_indices, lod = struct.unpack_from("<IIIB", raw_bytes, offset)
            offset += 13

            verts = []
            for _ in range(n_verts):
                v = struct.unpack_from("<3f", raw_bytes, offset)
                offset += 12
                verts.append(v)

            indices = []
            for _ in range(n_indices):
                idx, = struct.unpack_from("<I", raw_bytes, offset)
                offset += 4
                indices.append(idx)

            normals = []
            for _ in range(n_verts):
                norm = struct.unpack_from("<2b", raw_bytes, offset)
                offset += 2
                normals.append(norm)

            meshes.append(TrimBimMesh(mesh_id=mesh_id, vertices=verts, indices=indices, encoded_normals=normals, lod_level=lod))

        # Read Instances
        instances: List[TrimBimInstance] = []
        for _ in range(n_instances):
            m_id, = struct.unpack_from("<I", raw_bytes, offset)
            offset += 4
            mat = list(struct.unpack_from("<16f", raw_bytes, offset))
            offset += 64
            color = struct.unpack_from("<4B", raw_bytes, offset)
            offset += 4
            obj_id, = struct.unpack_from("<I", raw_bytes, offset)
            offset += 4
            instances.append(TrimBimInstance(mesh_id=m_id, matrix_16=mat, color_rgba=color, object_id=obj_id))

        return {
            "version": version,
            "bounding_box": bbox,
            "meshes": meshes,
            "instances": instances
        }


class FrustumCuller:
    """Fast Axis-Aligned Bounding Box (AABB) spatial culling."""

    @staticmethod
    def is_box_visible(box: Tuple[float, float, float, float, float, float], view_min: Tuple[float, float, float], view_max: Tuple[float, float, float]) -> bool:
        b_min_x, b_min_y, b_min_z, b_max_x, b_max_y, b_max_z = box
        v_min_x, v_min_y, v_min_z = view_min
        v_max_x, v_max_y, v_max_z = view_max

        # Separating axis test
        if b_max_x < v_min_x or b_min_x > v_max_x:
            return False
        if b_max_y < v_min_y or b_min_y > v_max_y:
            return False
        if b_max_z < v_min_z or b_min_z > v_max_z:
            return False
        return True
