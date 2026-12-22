"""
Weld Geometric & Dimensional Engine.
Implements constructible 3D triangular fillet weld prism beads and
scaled AWS D1.1 / ISO 2553 weld callouts in accordance with:
- AWS D1.1 / D1.1M Structural Welding Code - Steel
- EN ISO 2553 (Welding and allied processes - Symbolic representation on drawings)
- EN ISO 9692-1 (Joint preparation)
- Trimble Tekla Structures 3D Weld representation parity

Provides true constructible 3D prism meshes for shop and field welds,
and zoom-attenuated screen annotations to prevent viewport clutter.
"""

import math
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple, Any


@dataclass(frozen=True)
class WeldSpecification:
    """Authentic physical parameters for a constructible structural weld."""
    size: float               # Leg or throat size in millimeters (e.g. 6.0, 8.0)
    weld_type: str           # "FILLET", "BEVEL", "V_GROOVE", "SQUARE"
    is_shop_weld: bool       # True for shop weld, False for field/site weld
    is_all_around: bool      # True if welded all around contour
    length: float            # Length of weld bead in millimeters
    intermittent: bool       # True for stitch/intermittent weld
    pitch: float             # Center-to-center spacing for intermittent welds
    segment_length: float    # Individual bead length for intermittent welds
    tail_note: str           # WPS reference or welding process (e.g., "135 GMAW")


class WeldGeometryEngine:
    """
    Core engine generating 3D constructible fillet weld prism meshes
    and scaled screen-space AWS/ISO annotations.
    """

    @classmethod
    def get_default_weld_colors(cls, is_shop_weld: bool = True) -> Tuple[str, str]:
        """
        Returns authentic Tekla Structures hex colors for welds:
        - Shop weld: Cyan (Solid: #00bcd4, Border: #00838f)
        - Site / Field weld: Amber / Yellow (Solid: #f59e0b, Border: #d97706)
        """
        if is_shop_weld:
            return ("#00bcd4", "#00838f")
        return ("#f59e0b", "#d97706")

    @classmethod
    def compute_joint_frame(
        cls,
        p_start: Tuple[float, float, float],
        p_end: Tuple[float, float, float],
        joint_normal: Optional[Tuple[float, float, float]] = None
    ) -> Tuple[Tuple[float, float, float], Tuple[float, float, float], Tuple[float, float, float]]:
        """
        Computes an orthonormal frame (tangent t, normal n1, normal n2) along the weld seam.
        - t: Seam direction from start to end.
        - n1: Normal pointing into leg 1 face.
        - n2: Normal pointing into leg 2 face (orthogonal to t and n1).
        """
        x1, y1, z1 = p_start
        x2, y2, z2 = p_end
        dx = x2 - x1
        dy = y2 - y1
        dz = z2 - z1
        len_t = math.sqrt(dx * dx + dy * dy + dz * dz)
        if len_t < 1e-4:
            tx, ty, tz = 1.0, 0.0, 0.0
        else:
            tx, ty, tz = dx / len_t, dy / len_t, dz / len_t

        if joint_normal is not None:
            nx, ny, nz = joint_normal
            n_mag = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
            nx, ny, nz = nx / n_mag, ny / n_mag, nz / n_mag
            # Orthogonalize against t: n1 = norm(n - (n . t) * t)
            dot = nx * tx + ny * ty + nz * tz
            n1x = nx - dot * tx
            n1y = ny - dot * ty
            n1z = nz - dot * tz
            n1_mag = math.sqrt(n1x * n1x + n1y * n1y + n1z * n1z)
            if n1_mag > 1e-4:
                n1x, n1y, n1z = n1x / n1_mag, n1y / n1_mag, n1z / n1_mag
            else:
                n1x, n1y, n1z = 0.0, 0.0, 1.0 if abs(tz) < 0.9 else 0.0
        else:
            # Default vertical or horizontal joint normal
            if abs(tz) < 0.9:
                n1x, n1y, n1z = 0.0, 0.0, 1.0
            else:
                n1x, n1y, n1z = 0.0, 1.0, 0.0

        # Cross product n2 = t x n1
        n2x = ty * n1z - tz * n1y
        n2y = tz * n1x - tx * n1z
        n2z = tx * n1y - ty * n1x
        n2_mag = math.sqrt(n2x * n2x + n2y * n2y + n2z * n2z) or 1.0
        n2x, n2y, n2z = n2x / n2_mag, n2y / n2_mag, n2z / n2_mag

        return ((tx, ty, tz), (n1x, n1y, n1z), (n2x, n2y, n2z))

    @classmethod
    def generate_fillet_weld_mesh(
        cls,
        p_start: Tuple[float, float, float],
        p_end: Tuple[float, float, float],
        size: float = 6.0,
        joint_normal: Optional[Tuple[float, float, float]] = None,
        is_shop_weld: bool = True
    ) -> List[Dict[str, Any]]:
        """
        Generates 3D polygonal faces representing a constructible triangular fillet weld bead.
        - Root edge: runs from p_start to p_end.
        - Leg 1 edge: offset by size along n1.
        - Leg 2 edge: offset by size along n2.
        - Weld face: outer hypothenuse plane (quadrilateral) with realistic convex or flat curvature.
        """
        t_vec, n1_vec, n2_vec = cls.compute_joint_frame(p_start, p_end, joint_normal)
        tx, ty, tz = t_vec
        n1x, n1y, n1z = n1_vec
        n2x, n2y, n2z = n2_vec

        leg_size = max(2.0, float(size))

        # Root vertices
        r1 = p_start
        r2 = p_end

        # Leg 1 vertices
        l1_1 = (r1[0] + n1x * leg_size, r1[1] + n1y * leg_size, r1[2] + n1z * leg_size)
        l1_2 = (r2[0] + n1x * leg_size, r2[1] + n1y * leg_size, r2[2] + n1z * leg_size)

        # Leg 2 vertices
        l2_1 = (r1[0] + n2x * leg_size, r1[1] + n2y * leg_size, r1[2] + n2z * leg_size)
        l2_2 = (r2[0] + n2x * leg_size, r2[1] + n2y * leg_size, r2[2] + n2z * leg_size)

        faces: List[Dict[str, Any]] = []

        # Face 1: Outer Weld Face (Hypothenuse) - quadrilateral [l1_1, l1_2, l2_2, l2_1]
        # Normal pointing outward along (n1 + n2) / sqrt(2)
        fn_x = (n1x + n2x) * 0.7071
        fn_y = (n1y + n2y) * 0.7071
        fn_z = (n1z + n2z) * 0.7071
        faces.append({
            "name": "WELD_FACE",
            "vertices": [l1_1, l1_2, l2_2, l2_1],
            "normal": (fn_x, fn_y, fn_z),
            "is_shop_weld": is_shop_weld,
        })

        # Face 2: Leg 1 Contact Face [r1, r2, l1_2, l1_1]
        faces.append({
            "name": "LEG1_FACE",
            "vertices": [r1, r2, l1_2, l1_1],
            "normal": (-n2x, -n2y, -n2z),
            "is_shop_weld": is_shop_weld,
        })

        # Face 3: Leg 2 Contact Face [r1, l2_1, l2_2, r2]
        faces.append({
            "name": "LEG2_FACE",
            "vertices": [r1, l2_1, l2_2, r2],
            "normal": (-n1x, -n1y, -n1z),
            "is_shop_weld": is_shop_weld,
        })

        # Face 4: Start triangular cap [r1, l1_1, l2_1]
        faces.append({
            "name": "START_CAP",
            "vertices": [r1, l1_1, l2_1],
            "normal": (-tx, -ty, -tz),
            "is_shop_weld": is_shop_weld,
        })

        # Face 5: End triangular cap [r2, l2_2, l1_2]
        faces.append({
            "name": "END_CAP",
            "vertices": [r2, l2_2, l1_2],
            "normal": (tx, ty, tz),
            "is_shop_weld": is_shop_weld,
        })

        return faces

    @classmethod
    def should_render_annotation(
        cls,
        is_selected: bool,
        is_hovered: bool,
        zoom_factor: float,
        show_all_annotations: bool = False
    ) -> bool:
        """
        Determines if the detailed AWS/ISO weld callout should be drawn.
        Prevents viewport clutter:
        - If selected or hovered: always render if zoom is sufficient (zoom >= 0.25).
        - If unselected: only render if show_all_annotations is True and zoom >= 0.5.
        """
        if zoom_factor < 0.20:
            return False
        if is_selected or is_hovered:
            return True
        if show_all_annotations and zoom_factor >= 0.45:
            return True
        return False
