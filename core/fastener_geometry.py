"""
Fastener Geometric & Dimensional Engine.
Implements millimeter-accurate physical dimensions and constructible 3D geometry
for structural steel bolts, nuts, washers, and shanks in accordance with:
- ISO 4014 / ISO 4017 (Hexagon head bolts)
- DIN 931 / DIN 933
- EN 14399-4 (High-strength structural bolting assemblies for preloading - System HV)
- EN 14399-3 (System HR)
- ASTM A325 / ASTM A490 / ASTM F3125
- ISO 7089 / DIN 125 (Plain washers)
- ISO 4032 / DIN 934 (Hexagon regular nuts)

Provides exact physical dimensions and 3D volumetric mesh generators for
Trimble Tekla Structures representation parity.
"""

import math
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple, Any


@dataclass(frozen=True)
class BoltDimensions:
    """Exact physical dimensions for a structural bolt assembly in millimeters."""
    diameter: float
    standard: str
    across_flats_s: float
    across_corners_e: float
    head_height_k: float
    nut_height_m: float
    washer_diameter_dw: float
    washer_thickness_tw: float
    hole_diameter_d0: float
    thread_pitch: float


# Standard metric catalog specifications according to ISO 4014 / DIN 931 / ISO 4032 / ISO 7089
_METRIC_FASTENER_CATALOG: Dict[int, BoltDimensions] = {
    10: BoltDimensions(
        diameter=10.0,
        standard="ISO 4014 / DIN 931",
        across_flats_s=16.0,
        across_corners_e=17.77,
        head_height_k=6.4,
        nut_height_m=8.4,
        washer_diameter_dw=20.0,
        washer_thickness_tw=2.0,
        hole_diameter_d0=12.0,
        thread_pitch=1.5,
    ),
    12: BoltDimensions(
        diameter=12.0,
        standard="ISO 4014 / DIN 931",
        across_flats_s=18.0,
        across_corners_e=20.03,
        head_height_k=7.5,
        nut_height_m=10.8,
        washer_diameter_dw=24.0,
        washer_thickness_tw=2.5,
        hole_diameter_d0=14.0,
        thread_pitch=1.75,
    ),
    14: BoltDimensions(
        diameter=14.0,
        standard="ISO 4014 / DIN 931",
        across_flats_s=21.0,
        across_corners_e=23.36,
        head_height_k=8.8,
        nut_height_m=12.8,
        washer_diameter_dw=28.0,
        washer_thickness_tw=2.5,
        hole_diameter_d0=16.0,
        thread_pitch=2.0,
    ),
    16: BoltDimensions(
        diameter=16.0,
        standard="ISO 4014 / DIN 931",
        across_flats_s=24.0,
        across_corners_e=26.75,
        head_height_k=10.0,
        nut_height_m=14.8,
        washer_diameter_dw=30.0,
        washer_thickness_tw=3.0,
        hole_diameter_d0=18.0,
        thread_pitch=2.0,
    ),
    18: BoltDimensions(
        diameter=18.0,
        standard="ISO 4014 / DIN 931",
        across_flats_s=27.0,
        across_corners_e=30.14,
        head_height_k=11.5,
        nut_height_m=15.8,
        washer_diameter_dw=34.0,
        washer_thickness_tw=3.0,
        hole_diameter_d0=20.0,
        thread_pitch=2.5,
    ),
    20: BoltDimensions(
        diameter=20.0,
        standard="ISO 4014 / DIN 931",
        across_flats_s=30.0,
        across_corners_e=33.53,
        head_height_k=12.5,
        nut_height_m=18.0,
        washer_diameter_dw=37.0,
        washer_thickness_tw=3.0,
        hole_diameter_d0=22.0,
        thread_pitch=2.5,
    ),
    22: BoltDimensions(
        diameter=22.0,
        standard="ISO 4014 / DIN 931",
        across_flats_s=34.0,
        across_corners_e=37.72,
        head_height_k=14.0,
        nut_height_m=19.4,
        washer_diameter_dw=39.0,
        washer_thickness_tw=3.0,
        hole_diameter_d0=24.0,
        thread_pitch=2.5,
    ),
    24: BoltDimensions(
        diameter=24.0,
        standard="ISO 4014 / DIN 931",
        across_flats_s=36.0,
        across_corners_e=39.98,
        head_height_k=15.0,
        nut_height_m=21.5,
        washer_diameter_dw=44.0,
        washer_thickness_tw=4.0,
        hole_diameter_d0=26.0,
        thread_pitch=3.0,
    ),
    27: BoltDimensions(
        diameter=27.0,
        standard="ISO 4014 / DIN 931",
        across_flats_s=41.0,
        across_corners_e=45.63,
        head_height_k=17.0,
        nut_height_m=23.8,
        washer_diameter_dw=50.0,
        washer_thickness_tw=4.0,
        hole_diameter_d0=30.0,
        thread_pitch=3.0,
    ),
    30: BoltDimensions(
        diameter=30.0,
        standard="ISO 4014 / DIN 931",
        across_flats_s=46.0,
        across_corners_e=51.28,
        head_height_k=18.7,
        nut_height_m=25.6,
        washer_diameter_dw=56.0,
        washer_thickness_tw=4.0,
        hole_diameter_d0=33.0,
        thread_pitch=3.5,
    ),
    36: BoltDimensions(
        diameter=36.0,
        standard="ISO 4014 / DIN 931",
        across_flats_s=55.0,
        across_corners_e=61.31,
        head_height_k=22.5,
        nut_height_m=31.0,
        washer_diameter_dw=66.0,
        washer_thickness_tw=5.0,
        hole_diameter_d0=39.0,
        thread_pitch=4.0,
    ),
}

# Standard structural high-strength EN 14399-4 / HV specifications
_EN14399_FASTENER_CATALOG: Dict[int, BoltDimensions] = {
    12: BoltDimensions(
        diameter=12.0,
        standard="EN 14399-4 (HV)",
        across_flats_s=22.0,
        across_corners_e=24.49,
        head_height_k=8.0,
        nut_height_m=10.0,
        washer_diameter_dw=24.0,
        washer_thickness_tw=3.0,
        hole_diameter_d0=13.0,
        thread_pitch=1.75,
    ),
    16: BoltDimensions(
        diameter=16.0,
        standard="EN 14399-4 (HV)",
        across_flats_s=27.0,
        across_corners_e=30.14,
        head_height_k=10.0,
        nut_height_m=13.0,
        washer_diameter_dw=30.0,
        washer_thickness_tw=4.0,
        hole_diameter_d0=18.0,
        thread_pitch=2.0,
    ),
    20: BoltDimensions(
        diameter=20.0,
        standard="EN 14399-4 (HV)",
        across_flats_s=32.0,
        across_corners_e=35.72,
        head_height_k=13.0,
        nut_height_m=16.0,
        washer_diameter_dw=37.0,
        washer_thickness_tw=4.0,
        hole_diameter_d0=22.0,
        thread_pitch=2.5,
    ),
    22: BoltDimensions(
        diameter=22.0,
        standard="EN 14399-4 (HV)",
        across_flats_s=36.0,
        across_corners_e=40.0,
        head_height_k=14.0,
        nut_height_m=18.0,
        washer_diameter_dw=39.0,
        washer_thickness_tw=4.0,
        hole_diameter_d0=24.0,
        thread_pitch=2.5,
    ),
    24: BoltDimensions(
        diameter=24.0,
        standard="EN 14399-4 (HV)",
        across_flats_s=41.0,
        across_corners_e=45.63,
        head_height_k=15.0,
        nut_height_m=19.0,
        washer_diameter_dw=44.0,
        washer_thickness_tw=4.0,
        hole_diameter_d0=26.0,
        thread_pitch=3.0,
    ),
    27: BoltDimensions(
        diameter=27.0,
        standard="EN 14399-4 (HV)",
        across_flats_s=46.0,
        across_corners_e=51.28,
        head_height_k=17.0,
        nut_height_m=22.0,
        washer_diameter_dw=50.0,
        washer_thickness_tw=5.0,
        hole_diameter_d0=30.0,
        thread_pitch=3.0,
    ),
    30: BoltDimensions(
        diameter=30.0,
        standard="EN 14399-4 (HV)",
        across_flats_s=50.0,
        across_corners_e=55.80,
        head_height_k=19.0,
        nut_height_m=24.0,
        washer_diameter_dw=56.0,
        washer_thickness_tw=5.0,
        hole_diameter_d0=33.0,
        thread_pitch=3.5,
    ),
    36: BoltDimensions(
        diameter=36.0,
        standard="EN 14399-4 (HV)",
        across_flats_s=60.0,
        across_corners_e=66.96,
        head_height_k=23.0,
        nut_height_m=29.0,
        washer_diameter_dw=66.0,
        washer_thickness_tw=6.0,
        hole_diameter_d0=39.0,
        thread_pitch=4.0,
    ),
}

# ASTM A325 / A490 Heavy Hex Structural Bolts (metric rounded equivalents in mm)
_ASTM_FASTENER_CATALOG: Dict[int, BoltDimensions] = {
    12: BoltDimensions(
        diameter=12.7,  # 1/2"
        standard="ASTM A325",
        across_flats_s=22.2,
        across_corners_e=25.4,
        head_height_k=7.9,
        nut_height_m=12.3,
        washer_diameter_dw=27.0,
        washer_thickness_tw=3.0,
        hole_diameter_d0=14.3,
        thread_pitch=1.95,
    ),
    16: BoltDimensions(
        diameter=15.88,  # 5/8"
        standard="ASTM A325",
        across_flats_s=27.0,
        across_corners_e=30.8,
        head_height_k=9.9,
        nut_height_m=15.5,
        washer_diameter_dw=33.3,
        washer_thickness_tw=3.4,
        hole_diameter_d0=17.5,
        thread_pitch=2.31,
    ),
    20: BoltDimensions(
        diameter=19.05,  # 3/4"
        standard="ASTM A325",
        across_flats_s=31.8,
        across_corners_e=36.3,
        head_height_k=11.9,
        nut_height_m=18.6,
        washer_diameter_dw=37.3,
        washer_thickness_tw=3.4,
        hole_diameter_d0=20.6,
        thread_pitch=2.54,
    ),
    22: BoltDimensions(
        diameter=22.23,  # 7/8"
        standard="ASTM A325",
        across_flats_s=36.5,
        across_corners_e=41.7,
        head_height_k=13.9,
        nut_height_m=21.8,
        washer_diameter_dw=44.5,
        washer_thickness_tw=4.0,
        hole_diameter_d0=23.8,
        thread_pitch=2.82,
    ),
    24: BoltDimensions(
        diameter=25.4,  # 1"
        standard="ASTM A325",
        across_flats_s=41.3,
        across_corners_e=47.1,
        head_height_k=15.5,
        nut_height_m=25.0,
        washer_diameter_dw=50.8,
        washer_thickness_tw=4.0,
        hole_diameter_d0=27.0,
        thread_pitch=3.18,
    ),
    27: BoltDimensions(
        diameter=28.58,  # 1-1/8"
        standard="ASTM A325",
        across_flats_s=46.0,
        across_corners_e=52.5,
        head_height_k=17.5,
        nut_height_m=28.2,
        washer_diameter_dw=57.2,
        washer_thickness_tw=4.5,
        hole_diameter_d0=30.2,
        thread_pitch=3.63,
    ),
    30: BoltDimensions(
        diameter=31.75,  # 1-1/4"
        standard="ASTM A325",
        across_flats_s=50.8,
        across_corners_e=58.0,
        head_height_k=19.5,
        nut_height_m=31.3,
        washer_diameter_dw=63.5,
        washer_thickness_tw=4.5,
        hole_diameter_d0=33.3,
        thread_pitch=3.63,
    ),
    36: BoltDimensions(
        diameter=38.1,  # 1-1/2"
        standard="ASTM A325",
        across_flats_s=60.3,
        across_corners_e=68.9,
        head_height_k=23.4,
        nut_height_m=37.7,
        washer_diameter_dw=76.2,
        washer_thickness_tw=5.0,
        hole_diameter_d0=39.7,
        thread_pitch=4.23,
    ),
}


class FastenerGeometryEngine:
    """
    Core engine providing millimeter-accurate fastener dimensional queries,
    grip length computations, and constructible 3D mesh vertex generations.
    """

    @classmethod
    def get_bolt_dimensions(cls, diameter: float, standard: str = "ISO 4014") -> BoltDimensions:
        """
        Retrieves authentic physical dimensions for the given bolt nominal diameter and standard.
        Falls back to nearest standard size if non-standard diameter provided.
        """
        std_upper = (standard or "").upper()
        d_int = int(round(diameter))

        # Select catalog based on standard name
        if any(kw in std_upper for kw in ("HV", "14399", "10.9X", "10.9", "HR")):
            catalog = _EN14399_FASTENER_CATALOG
        elif any(kw in std_upper for kw in ("A325", "A490", "F3125", "ASTM", "INCH")):
            catalog = _ASTM_FASTENER_CATALOG
        else:
            catalog = _METRIC_FASTENER_CATALOG

        if d_int in catalog:
            return catalog[d_int]

        # Find closest diameter in catalog
        keys = sorted(catalog.keys())
        closest_key = min(keys, key=lambda k: abs(k - d_int))
        base = catalog[closest_key]

        # If significant deviation, scale linearly from closest
        if abs(diameter - base.diameter) > 0.5:
            scale = diameter / base.diameter if base.diameter > 0 else 1.0
            return BoltDimensions(
                diameter=float(diameter),
                standard=standard,
                across_flats_s=round(base.across_flats_s * scale, 1),
                across_corners_e=round(base.across_corners_e * scale, 2),
                head_height_k=round(base.head_height_k * scale, 1),
                nut_height_m=round(base.nut_height_m * scale, 1),
                washer_diameter_dw=round(base.washer_diameter_dw * scale, 1),
                washer_thickness_tw=round(base.washer_thickness_tw * scale, 1),
                hole_diameter_d0=round(base.hole_diameter_d0 * scale, 1),
                thread_pitch=base.thread_pitch,
            )

        return base

    @classmethod
    def calculate_grip_and_length(
        cls,
        ply_thickness: float,
        bolt_dim: BoltDimensions,
        num_washers: int = 2,
        standard_increment: float = 5.0
    ) -> Tuple[float, float, float]:
        """
        Computes the grip length, total nominal bolt length, and thread protrusion
        according to AISC/Eurocode detailing practice.
        Returns: (grip_length, total_bolt_length, thread_protrusion).
        """
        washer_total = num_washers * bolt_dim.washer_thickness_tw
        nut_h = bolt_dim.nut_height_m
        min_protrusion = max(3.0, bolt_dim.thread_pitch * 1.5)

        grip_length = max(1.0, float(ply_thickness))
        min_required_len = grip_length + washer_total + nut_h + min_protrusion

        # Round up to standard commercial increments (e.g., 5mm or 10mm)
        nominal_length = math.ceil(min_required_len / standard_increment) * standard_increment
        protrusion = nominal_length - (grip_length + washer_total + nut_h)

        return (grip_length, nominal_length, max(1.0, protrusion))

    @staticmethod
    def compute_fastener_basis(
        axis_vector: Tuple[float, float, float]
    ) -> Tuple[Tuple[float, float, float], Tuple[float, float, float], Tuple[float, float, float]]:
        """
        Constructs an orthonormal coordinate frame (u, v, n) where n is along the fastener axis.
        Ensures smooth, non-degenerate orientation for 3D bolt rendering.
        """
        nx, ny, nz = axis_vector
        mag = math.sqrt(nx * nx + ny * ny + nz * nz)
        if mag < 1e-6:
            nx, ny, nz = 0.0, 0.0, 1.0
        else:
            nx, ny, nz = nx / mag, ny / mag, nz / mag

        # Pick vector not parallel to n
        if abs(nz) < 0.9:
            ux, uy, uz = -ny, nx, 0.0
        else:
            ux, uy, uz = 1.0, 0.0, 0.0

        u_mag = math.sqrt(ux * ux + uy * uy + uz * uz) or 1.0
        ux, uy, uz = ux / u_mag, uy / u_mag, uz / u_mag

        # Cross product v = n x u
        vx = ny * uz - nz * uy
        vy = nz * ux - nx * uz
        vz = nx * uy - ny * ux
        v_mag = math.sqrt(vx * vx + vy * vy + vz * vz) or 1.0
        vx, vy, vz = vx / v_mag, vy / v_mag, vz / v_mag

        return ((ux, uy, uz), (vx, vy, vz), (nx, ny, nz))

    _TEMPLATE_CACHE: Dict[Tuple[float, str, float, bool, bool, int], List[Dict[str, Any]]] = {}

    @classmethod
    def get_local_bolt_template(
        cls,
        diameter: float = 20.0,
        standard: str = "ISO 4014",
        grip_length: float = 40.0,
        has_head_washer: bool = True,
        has_nut_washer: bool = True,
        segments: int = 12
    ) -> List[Dict[str, Any]]:
        """
        Computes and caches the local canonical 3D polygonal faces for a bolt assembly.
        All coordinates are in local coordinate space where axis is (0, 0, 1).
        """
        # Round grip length to nearest millimeter for optimal template reuse
        rounded_grip = round(grip_length, 1)
        cache_key = (float(diameter), str(standard), rounded_grip, bool(has_head_washer), bool(has_nut_washer), int(segments))
        if cache_key in cls._TEMPLATE_CACHE:
            return cls._TEMPLATE_CACHE[cache_key]

        b_dim = cls.get_bolt_dimensions(diameter, standard)
        faces: List[Dict[str, Any]] = []

        # 1. Head Washer
        cur_z_head = 0.0
        if has_head_washer:
            tw = b_dim.washer_thickness_tw
            rw = b_dim.washer_diameter_dw / 2.0
            w_top_z = 0.0
            w_bot_z = -tw
            cur_z_head = -tw

            washer_top_ring = [
                (rw * math.cos(i * 2.0 * math.pi / segments), rw * math.sin(i * 2.0 * math.pi / segments), w_top_z)
                for i in range(segments)
            ]
            washer_bot_ring = [
                (rw * math.cos(i * 2.0 * math.pi / segments), rw * math.sin(i * 2.0 * math.pi / segments), w_bot_z)
                for i in range(segments)
            ]
            faces.append({
                "component": "WASHER_HEAD",
                "vertices": washer_top_ring,
                "normal": (0.0, 0.0, 1.0),
                "color_tag": "WASHER"
            })
            for i in range(segments):
                next_i = (i + 1) % segments
                mid_ang = (i + 0.5) * 2 * math.pi / segments
                faces.append({
                    "component": "WASHER_HEAD",
                    "vertices": [washer_bot_ring[i], washer_bot_ring[next_i], washer_top_ring[next_i], washer_top_ring[i]],
                    "normal": (math.cos(mid_ang), math.sin(mid_ang), 0.0),
                    "color_tag": "WASHER"
                })

        # 2. Hex Head
        k = b_dim.head_height_k
        r_head = b_dim.across_corners_e / 2.0
        head_base_z = cur_z_head
        head_top_z = cur_z_head - k

        head_base_pts = [
            (r_head * math.cos(i * math.pi / 3.0), r_head * math.sin(i * math.pi / 3.0), head_base_z)
            for i in range(6)
        ]
        head_top_pts = [
            (r_head * math.cos(i * math.pi / 3.0), r_head * math.sin(i * math.pi / 3.0), head_top_z)
            for i in range(6)
        ]

        faces.append({
            "component": "HEAD",
            "vertices": list(reversed(head_top_pts)),
            "normal": (0.0, 0.0, -1.0),
            "color_tag": "HEAD"
        })

        for i in range(6):
            next_i = (i + 1) % 6
            mid_ang = (i + 0.5) * (math.pi / 3.0)
            faces.append({
                "component": "HEAD",
                "vertices": [head_top_pts[i], head_top_pts[next_i], head_base_pts[next_i], head_base_pts[i]],
                "normal": (math.cos(mid_ang), math.sin(mid_ang), 0.0),
                "color_tag": "HEAD"
            })

        # 3. Cylindrical Shank
        r_shank = b_dim.diameter / 2.0
        shank_top_pts = [
            (r_shank * math.cos(i * 2.0 * math.pi / segments), r_shank * math.sin(i * 2.0 * math.pi / segments), 0.0)
            for i in range(segments)
        ]
        shank_bot_pts = [
            (r_shank * math.cos(i * 2.0 * math.pi / segments), r_shank * math.sin(i * 2.0 * math.pi / segments), rounded_grip)
            for i in range(segments)
        ]

        for i in range(segments):
            next_i = (i + 1) % segments
            mid_ang = (i + 0.5) * 2 * math.pi / segments
            faces.append({
                "component": "SHANK",
                "vertices": [shank_top_pts[i], shank_top_pts[next_i], shank_bot_pts[next_i], shank_bot_pts[i]],
                "normal": (math.cos(mid_ang), math.sin(mid_ang), 0.0),
                "color_tag": "SHANK"
            })

        # 4. Nut Washer
        cur_z_nut = rounded_grip
        if has_nut_washer:
            tw = b_dim.washer_thickness_tw
            rw = b_dim.washer_diameter_dw / 2.0
            w_start_z = cur_z_nut
            w_end_z = cur_z_nut + tw
            cur_z_nut = w_end_z

            nw_top_ring = [
                (rw * math.cos(i * 2.0 * math.pi / segments), rw * math.sin(i * 2.0 * math.pi / segments), w_start_z)
                for i in range(segments)
            ]
            nw_bot_ring = [
                (rw * math.cos(i * 2.0 * math.pi / segments), rw * math.sin(i * 2.0 * math.pi / segments), w_end_z)
                for i in range(segments)
            ]

            faces.append({
                "component": "WASHER_NUT",
                "vertices": nw_bot_ring,
                "normal": (0.0, 0.0, 1.0),
                "color_tag": "WASHER"
            })
            for i in range(segments):
                next_i = (i + 1) % segments
                mid_ang = (i + 0.5) * 2 * math.pi / segments
                faces.append({
                    "component": "WASHER_NUT",
                    "vertices": [nw_top_ring[i], nw_top_ring[next_i], nw_bot_ring[next_i], nw_bot_ring[i]],
                    "normal": (math.cos(mid_ang), math.sin(mid_ang), 0.0),
                    "color_tag": "WASHER"
                })

        # 5. Hex Nut (rotated by 15 deg)
        m = b_dim.nut_height_m
        r_nut = b_dim.across_corners_e / 2.0
        nut_base_z = cur_z_nut
        nut_end_z = cur_z_nut + m
        nut_angle_offset = math.pi / 12.0

        nut_base_pts = [
            (r_nut * math.cos(i * math.pi / 3.0 + nut_angle_offset), r_nut * math.sin(i * math.pi / 3.0 + nut_angle_offset), nut_base_z)
            for i in range(6)
        ]
        nut_end_pts = [
            (r_nut * math.cos(i * math.pi / 3.0 + nut_angle_offset), r_nut * math.sin(i * math.pi / 3.0 + nut_angle_offset), nut_end_z)
            for i in range(6)
        ]

        faces.append({
            "component": "NUT",
            "vertices": nut_end_pts,
            "normal": (0.0, 0.0, 1.0),
            "color_tag": "NUT"
        })

        for i in range(6):
            next_i = (i + 1) % 6
            mid_ang = (i + 0.5) * (math.pi / 3.0) + nut_angle_offset
            faces.append({
                "component": "NUT",
                "vertices": [nut_base_pts[i], nut_base_pts[next_i], nut_end_pts[next_i], nut_end_pts[i]],
                "normal": (math.cos(mid_ang), math.sin(mid_ang), 0.0),
                "color_tag": "NUT"
            })

        # 6. Thread Protrusion Stud
        stud_len = max(3.0, b_dim.thread_pitch * 1.5)
        stud_r = r_shank * 0.96
        stud_start_z = nut_end_z
        stud_end_z = nut_end_z + stud_len

        stud_top_ring = [
            (stud_r * math.cos(i * 2.0 * math.pi / segments), stud_r * math.sin(i * 2.0 * math.pi / segments), stud_start_z)
            for i in range(segments)
        ]
        stud_end_ring = [
            (stud_r * math.cos(i * 2.0 * math.pi / segments), stud_r * math.sin(i * 2.0 * math.pi / segments), stud_end_z)
            for i in range(segments)
        ]

        faces.append({
            "component": "THREAD",
            "vertices": stud_end_ring,
            "normal": (0.0, 0.0, 1.0),
            "color_tag": "THREAD"
        })
        for i in range(segments):
            next_i = (i + 1) % segments
            mid_ang = (i + 0.5) * 2 * math.pi / segments
            faces.append({
                "component": "THREAD",
                "vertices": [stud_top_ring[i], stud_top_ring[next_i], stud_end_ring[next_i], stud_end_ring[i]],
                "normal": (math.cos(mid_ang), math.sin(mid_ang), 0.0),
                "color_tag": "THREAD"
            })

        cls._TEMPLATE_CACHE[cache_key] = faces
        return faces

    @classmethod
    def generate_bolt_assembly_mesh(
        cls,
        origin: Tuple[float, float, float],
        axis_vector: Tuple[float, float, float],
        diameter: float = 20.0,
        standard: str = "ISO 4014",
        grip_length: float = 40.0,
        has_head_washer: bool = True,
        has_nut_washer: bool = True,
        segments: int = 12
    ) -> List[Dict[str, Any]]:
        """
        Generates 3D constructible polygonal faces for a complete volumetric bolt assembly.
        Uses cached canonical local templates transformed by coordinate frame (u, v, n)
        for ultra-fast sub-millisecond 60 FPS viewport batch rendering.
        """
        template = cls.get_local_bolt_template(
            diameter=diameter,
            standard=standard,
            grip_length=grip_length,
            has_head_washer=has_head_washer,
            has_nut_washer=has_nut_washer,
            segments=segments
        )

        (u_vec, v_vec, n_vec) = cls.compute_fastener_basis(axis_vector)
        ux, uy, uz = u_vec
        vx, vy, vz = v_vec
        nx, ny, nz = n_vec
        ox, oy, oz = origin

        faces: List[Dict[str, Any]] = []
        for tf in template:
            # Transform vertices
            trans_verts = [
                (
                    ox + ux * lv[0] + vx * lv[1] + nx * lv[2],
                    oy + uy * lv[0] + vy * lv[1] + ny * lv[2],
                    oz + uz * lv[0] + vz * lv[1] + nz * lv[2],
                )
                for lv in tf["vertices"]
            ]
            # Transform normal
            ln = tf["normal"]
            trans_norm = (
                ux * ln[0] + vx * ln[1] + nx * ln[2],
                uy * ln[0] + vy * ln[1] + ny * ln[2],
                uz * ln[0] + vz * ln[1] + nz * ln[2],
            )
            faces.append({
                "component": tf["component"],
                "vertices": trans_verts,
                "normal": trans_norm,
                "color_tag": tf["color_tag"]
            })

        return faces


    @classmethod
    def generate_fast_crosshair_lines(
        cls,
        origin: Tuple[float, float, float],
        axis_vector: Tuple[float, float, float],
        diameter: float = 20.0,
        standard: str = "ISO 4014",
        grip_length: float = 40.0
    ) -> List[Tuple[Tuple[float, float, float], Tuple[float, float, float]]]:
        """
        Generates 3D line segments for Tekla Shift+2 (Fast / Exact Cross) display representation:
        - Hole axis centerline traversing from head through grip to nut.
        - Physical-scale crosshair at head position (+).
        - Physical-scale crosshair at nut position (+).
        """
        b_dim = cls.get_bolt_dimensions(diameter, standard)
        (u_vec, v_vec, n_vec) = cls.compute_fastener_basis(axis_vector)
        ux, uy, uz = u_vec
        vx, vy, vz = v_vec
        nx, ny, nz = n_vec

        ox, oy, oz = origin
        arm_r = b_dim.across_corners_e / 2.0
        total_len = grip_length + b_dim.nut_height_m + b_dim.washer_thickness_tw * 2.0

        # Axis centerline
        p_start = (ox - nx * b_dim.head_height_k, oy - ny * b_dim.head_height_k, oz - nz * b_dim.head_height_k)
        p_end = (ox + nx * total_len, oy + ny * total_len, oz + nz * total_len)

        lines: List[Tuple[Tuple[float, float, float], Tuple[float, float, float]]] = [
            (p_start, p_end)
        ]

        # Crosshair at head
        lines.append((
            (ox - ux * arm_r, oy - uy * arm_r, oz - uz * arm_r),
            (ox + ux * arm_r, oy + uy * arm_r, oz + uz * arm_r)
        ))
        lines.append((
            (ox - vx * arm_r, oy - vy * arm_r, oz - vz * arm_r),
            (ox + vx * arm_r, oy + vy * arm_r, oz + vz * arm_r)
        ))

        # Crosshair at nut
        nx_nut = ox + nx * grip_length
        ny_nut = oy + ny * grip_length
        nz_nut = oz + nz * grip_length
        lines.append((
            (nx_nut - ux * arm_r, ny_nut - uy * arm_r, nz_nut - uz * arm_r),
            (nx_nut + ux * arm_r, ny_nut + uy * arm_r, nz_nut + uz * arm_r)
        ))
        lines.append((
            (nx_nut - vx * arm_r, ny_nut - vy * arm_r, nz_nut - vz * arm_r),
            (nx_nut + vx * arm_r, ny_nut + vy * arm_r, nz_nut + vz * arm_r)
        ))

        return lines

    @classmethod
    def generate_clearance_hole_contour(
        cls,
        origin: Tuple[float, float, float],
        axis_vector: Tuple[float, float, float],
        diameter: float = 20.0,
        standard: str = "ISO 4014",
        tolerance: float = 2.0,
        num_segments: int = 24
    ) -> List[Tuple[float, float, float]]:
        """
        Generates 3D polygonal contour points for standard clearance hole ring
        on the fastened ply contact face: d0 = diameter + tolerance.
        """
        r0 = (diameter + tolerance) / 2.0
        (u_vec, v_vec, n_vec) = cls.compute_fastener_basis(axis_vector)
        ux, uy, uz = u_vec
        vx, vy, vz = v_vec
        ox, oy, oz = origin

        contour: List[Tuple[float, float, float]] = []
        for i in range(num_segments):
            theta = 2.0 * math.pi * i / num_segments
            cos_t = math.cos(theta)
            sin_t = math.sin(theta)
            px = ox + r0 * (cos_t * ux + sin_t * vx)
            py = oy + r0 * (cos_t * uy + sin_t * vy)
            pz = oz + r0 * (cos_t * uz + sin_t * vz)
            contour.append((px, py, pz))
        return contour

    @classmethod
    def generate_slotted_hole_contour(
        cls,
        origin: Tuple[float, float, float],
        axis_vector: Tuple[float, float, float],
        diameter: float = 20.0,
        slot_length: float = 30.0,
        is_slotted_y: bool = False,
        tolerance: float = 2.0,
        num_arc_segments: int = 12
    ) -> List[Tuple[float, float, float]]:
        """
        Generates 3D polygonal stadium/capsule contour points for slotted holes
        oriented along local X or local Y.
        """
        r0 = (diameter + tolerance) / 2.0
        half_travel = max(0.0, (slot_length - (diameter + tolerance)) / 2.0)
        (u_vec, v_vec, n_vec) = cls.compute_fastener_basis(axis_vector)
        ox, oy, oz = origin

        if is_slotted_y:
            dir_slot = v_vec
            dir_perp = u_vec
        else:
            dir_slot = u_vec
            dir_perp = v_vec

        sx, sy, sz = dir_slot
        px, py, pz = dir_perp

        c1 = (ox - sx * half_travel, oy - sy * half_travel, oz - sz * half_travel)
        c2 = (ox + sx * half_travel, oy + sy * half_travel, oz + sz * half_travel)

        contour: List[Tuple[float, float, float]] = []
        for i in range(num_arc_segments + 1):
            angle = -math.pi / 2.0 + math.pi * i / num_arc_segments
            cos_a = math.cos(angle)
            sin_a = math.sin(angle)
            pt = (
                c2[0] + r0 * (sin_a * sx + cos_a * px),
                c2[1] + r0 * (sin_a * sy + cos_a * py),
                c2[2] + r0 * (sin_a * sz + cos_a * pz),
            )
            contour.append(pt)

        for i in range(num_arc_segments + 1):
            angle = math.pi / 2.0 + math.pi * i / num_arc_segments
            cos_a = math.cos(angle)
            sin_a = math.sin(angle)
            pt = (
                c1[0] + r0 * (sin_a * sx + cos_a * px),
                c1[1] + r0 * (sin_a * sy + cos_a * py),
                c1[2] + r0 * (sin_a * sz + cos_a * pz),
            )
            contour.append(pt)

        return contour

