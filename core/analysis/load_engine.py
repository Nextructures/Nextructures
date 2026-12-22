"""
core/analysis/load_engine.py

Structural Load Cases, Combinations & Automated Loading Engine for NexTructures.
Supports Point Loads, Distributed Line Loads, Area/Panel Pressure Loads (with 1-way & 2-way
tributary distribution), Thermal Loads, ASCE 7 / Eurocode 1 Automated Wind Generator,
ASCE 7 / Eurocode 8 Seismic Equivalent Lateral Force (ELF) Generator, and AISC LRFD /
AISC ASD / Eurocode 0 automated load combination generators.
"""

from __future__ import annotations
import math
import uuid
from dataclasses import dataclass, field, asdict
from enum import Enum
from typing import List, Dict, Tuple, Optional, Any, Union


class LoadCaseType(str, Enum):
    DEAD = "DEAD"
    LIVE = "LIVE"
    ROOF_LIVE = "ROOF_LIVE"
    WIND = "WIND"
    SEISMIC = "SEISMIC"
    SNOW = "SNOW"
    TEMPERATURE = "TEMPERATURE"
    ACCIDENTAL = "ACCIDENTAL"


class LoadDirection(str, Enum):
    GLOBAL_X = "GLOBAL_X"
    GLOBAL_Y = "GLOBAL_Y"
    GLOBAL_Z = "GLOBAL_Z"
    LOCAL_X = "LOCAL_X"
    LOCAL_Y = "LOCAL_Y"
    LOCAL_Z = "LOCAL_Z"


class DistributionType(str, Enum):
    ONE_WAY = "ONE_WAY"
    TWO_WAY = "TWO_WAY"
    UNIFORM = "UNIFORM"


class CombinationStandard(str, Enum):
    AISC_LRFD = "AISC_LRFD"
    AISC_ASD = "AISC_ASD"
    EUROCODE_0_STR = "EUROCODE_0_STR"
    EUROCODE_0_SLS = "EUROCODE_0_SLS"
    CUSTOM = "CUSTOM"


@dataclass
class LoadCase:
    case_id: str
    name: str
    case_type: LoadCaseType = LoadCaseType.DEAD
    self_weight: bool = False
    self_weight_factor: float = -1.0  # -1.0 for gravity downwards in global Z
    description: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "case_id": self.case_id,
            "name": self.name,
            "case_type": self.case_type.value,
            "self_weight": self.self_weight,
            "self_weight_factor": self.self_weight_factor,
            "description": self.description,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> LoadCase:
        return cls(
            case_id=data["case_id"],
            name=data["name"],
            case_type=LoadCaseType(data.get("case_type", "DEAD")),
            self_weight=bool(data.get("self_weight", False)),
            self_weight_factor=float(data.get("self_weight_factor", -1.0)),
            description=data.get("description", ""),
        )


@dataclass
class PointLoad:
    load_id: str
    case_id: str
    position: Tuple[float, float, float] = (0.0, 0.0, 0.0)  # (x, y, z) in mm or m
    fx: float = 0.0  # kN
    fy: float = 0.0  # kN
    fz: float = 0.0  # kN
    mx: float = 0.0  # kNm
    my: float = 0.0  # kNm
    mz: float = 0.0  # kNm
    member_id: Optional[str] = None
    relative_pos: Optional[float] = None  # 0.0 to 1.0 along member
    direction: LoadDirection = LoadDirection.GLOBAL_Z

    def to_dict(self) -> Dict[str, Any]:
        return {
            "load_id": self.load_id,
            "case_id": self.case_id,
            "position": list(self.position),
            "fx": self.fx,
            "fy": self.fy,
            "fz": self.fz,
            "mx": self.mx,
            "my": self.my,
            "mz": self.mz,
            "member_id": self.member_id,
            "relative_pos": self.relative_pos,
            "direction": self.direction.value,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> PointLoad:
        pos = tuple(data.get("position", (0.0, 0.0, 0.0)))
        return cls(
            load_id=data["load_id"],
            case_id=data["case_id"],
            position=pos,
            fx=float(data.get("fx", 0.0)),
            fy=float(data.get("fy", 0.0)),
            fz=float(data.get("fz", 0.0)),
            mx=float(data.get("mx", 0.0)),
            my=float(data.get("my", 0.0)),
            mz=float(data.get("mz", 0.0)),
            member_id=data.get("member_id"),
            relative_pos=float(data["relative_pos"]) if data.get("relative_pos") is not None else None,
            direction=LoadDirection(data.get("direction", "GLOBAL_Z")),
        )


@dataclass
class LineLoad:
    load_id: str
    case_id: str
    member_id: Optional[str] = None
    start_point: Tuple[float, float, float] = (0.0, 0.0, 0.0)
    end_point: Tuple[float, float, float] = (0.0, 0.0, 0.0)
    w_start: float = 0.0  # kN/m (negative for downward)
    w_end: float = 0.0    # kN/m
    direction: LoadDirection = LoadDirection.GLOBAL_Z
    coord_system: str = "GLOBAL"  # "GLOBAL" or "LOCAL"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "load_id": self.load_id,
            "case_id": self.case_id,
            "member_id": self.member_id,
            "start_point": list(self.start_point),
            "end_point": list(self.end_point),
            "w_start": self.w_start,
            "w_end": self.w_end,
            "direction": self.direction.value,
            "coord_system": self.coord_system,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> LineLoad:
        return cls(
            load_id=data["load_id"],
            case_id=data["case_id"],
            member_id=data.get("member_id"),
            start_point=tuple(data.get("start_point", (0.0, 0.0, 0.0))),
            end_point=tuple(data.get("end_point", (0.0, 0.0, 0.0))),
            w_start=float(data.get("w_start", 0.0)),
            w_end=float(data.get("w_end", 0.0)),
            direction=LoadDirection(data.get("direction", "GLOBAL_Z")),
            coord_system=data.get("coord_system", "GLOBAL"),
        )


@dataclass
class AreaLoad:
    load_id: str
    case_id: str
    polygon: List[Tuple[float, float, float]] = field(default_factory=list)
    pressure: float = 0.0  # kN/m\u00b2 (negative for downward)
    distribution: DistributionType = DistributionType.TWO_WAY
    span_direction_angle: float = 0.0  # degrees (0 = along X axis)
    tributary_members: List[str] = field(default_factory=list)

    def calculate_area(self) -> float:
        """Calculate polygon area in m\u00b2 assuming vertices in mm or m."""
        if len(self.polygon) < 3:
            return 0.0
        # Check scale: if coordinates > 100, assume mm
        scale = 0.001 if any(abs(c) > 100 for pt in self.polygon for c in pt) else 1.0
        pts = [(p[0] * scale, p[1] * scale) for p in self.polygon]
        area = 0.0
        n = len(pts)
        for i in range(n):
            j = (i + 1) % n
            area += pts[i][0] * pts[j][1] - pts[j][0] * pts[i][1]
        return abs(area) * 0.5

    def calculate_tributary_line_loads(
        self, members: List[Dict[str, Any]]
    ) -> List[LineLoad]:
        """
        Distribute area pressure into equivalent line loads on supporting members.
        Uses 1-way (tributary width) or 2-way (45-degree yield-line / trapezoidal) distribution.
        """
        generated_loads: List[LineLoad] = []
        if not members or len(self.polygon) < 3:
            return generated_loads

        # Estimate panel dimensions
        xs = [p[0] for p in self.polygon]
        ys = [p[1] for p in self.polygon]
        lx = max(xs) - min(xs)
        ly = max(ys) - min(ys)
        # convert to meters if > 100
        scale = 0.001 if max(lx, ly) > 100 else 1.0
        lx_m = lx * scale
        ly_m = ly * scale
        if lx_m <= 0 or ly_m <= 0:
            return generated_loads

        p = abs(self.pressure)
        sign = -1.0 if self.pressure <= 0 else 1.0

        if self.distribution == DistributionType.ONE_WAY:
            # One-way distribution: load spans across perpendicular direction
            # angle 0 => spans in X, beams run in Y, spacing is along X
            rad = math.radians(self.span_direction_angle)
            for idx, m in enumerate(members):
                mid = m.get("id", f"mem_{idx}")
                sp = m.get("start_point", (0.0, 0.0, 0.0))
                ep = m.get("end_point", (0.0, 0.0, 0.0))
                dx = (ep[0] - sp[0]) * scale
                dy = (ep[1] - sp[1]) * scale
                mem_len = math.sqrt(dx * dx + dy * dy)
                if mem_len < 0.1:
                    continue

                # Tributary width based on member count or spacing
                num_mems = len(members)
                tributary_width = (lx_m if abs(math.sin(rad)) > 0.7 else ly_m) / max(1, num_mems)
                w = sign * p * tributary_width
                generated_loads.append(
                    LineLoad(
                        load_id=f"LL_{self.load_id}_{mid}",
                        case_id=self.case_id,
                        member_id=mid,
                        start_point=sp,
                        end_point=ep,
                        w_start=round(w, 2),
                        w_end=round(w, 2),
                        direction=LoadDirection.GLOBAL_Z,
                    )
                )
        else:
            # Two-way distribution: short beams get triangular, long beams get trapezoidal
            l_short = min(lx_m, ly_m)
            l_long = max(lx_m, ly_m)
            w_max = sign * p * (l_short / 2.0)

            for idx, m in enumerate(members):
                mid = m.get("id", f"mem_{idx}")
                sp = m.get("start_point", (0.0, 0.0, 0.0))
                ep = m.get("end_point", (0.0, 0.0, 0.0))
                dx = (ep[0] - sp[0]) * scale
                dy = (ep[1] - sp[1]) * scale
                mem_len = math.sqrt(dx * dx + dy * dy)
                if mem_len < 0.1:
                    continue

                # Check if this member is on the short span or long span
                is_short = abs(mem_len - l_short) <= abs(mem_len - l_long)
                if is_short:
                    # Triangular: 0 at ends, w_max at midspan. Approximate as uniform with 2/3 peak or trapezoidal
                    w_equiv = w_max * (2.0 / 3.0)
                else:
                    # Trapezoidal: uniform equivalent = w_max * (1 - 1 / (3 * beta^2))
                    beta = max(1.0, l_long / max(0.1, l_short))
                    w_equiv = w_max * (1.0 - 1.0 / (3.0 * beta * beta))

                generated_loads.append(
                    LineLoad(
                        load_id=f"LL_{self.load_id}_{mid}",
                        case_id=self.case_id,
                        member_id=mid,
                        start_point=sp,
                        end_point=ep,
                        w_start=round(w_equiv, 2),
                        w_end=round(w_equiv, 2),
                        direction=LoadDirection.GLOBAL_Z,
                    )
                )

        return generated_loads

    def to_dict(self) -> Dict[str, Any]:
        return {
            "load_id": self.load_id,
            "case_id": self.case_id,
            "polygon": [list(p) for p in self.polygon],
            "pressure": self.pressure,
            "distribution": self.distribution.value,
            "span_direction_angle": self.span_direction_angle,
            "tributary_members": list(self.tributary_members),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> AreaLoad:
        poly = [tuple(p) for p in data.get("polygon", [])]
        return cls(
            load_id=data["load_id"],
            case_id=data["case_id"],
            polygon=poly,
            pressure=float(data.get("pressure", 0.0)),
            distribution=DistributionType(data.get("distribution", "TWO_WAY")),
            span_direction_angle=float(data.get("span_direction_angle", 0.0)),
            tributary_members=list(data.get("tributary_members", [])),
        )


@dataclass
class TemperatureLoad:
    load_id: str
    case_id: str
    member_id: str
    delta_t_axial: float = 0.0       # Uniform temperature difference (\u00b0C)
    delta_t_gradient_y: float = 0.0  # Temperature gradient across depth (\u00b0C)
    delta_t_gradient_z: float = 0.0  # Temperature gradient across width (\u00b0C)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> TemperatureLoad:
        return cls(**data)


@dataclass
class LoadCombination:
    combo_id: str
    name: str
    factors: Dict[str, float] = field(default_factory=dict)  # case_id -> factor
    combo_type: str = "ULS"  # ULS or SLS
    standard: CombinationStandard = CombinationStandard.AISC_LRFD

    def to_dict(self) -> Dict[str, Any]:
        return {
            "combo_id": self.combo_id,
            "name": self.name,
            "factors": dict(self.factors),
            "combo_type": self.combo_type,
            "standard": self.standard.value,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> LoadCombination:
        return cls(
            combo_id=data["combo_id"],
            name=data["name"],
            factors={k: float(v) for k, v in data.get("factors", {}).items()},
            combo_type=data.get("combo_type", "ULS"),
            standard=CombinationStandard(data.get("standard", "AISC_LRFD")),
        )


class WindLoadGenerator:
    """
    Automated Structural Wind Pressure & Load Generator per ASCE 7-16 & Eurocode 1 (EN 1991-1-4).
    Calculates velocity pressure q_z, external pressure coefficients Cp, and generates lateral
    member/node loads on perimeter frames.
    """

    def __init__(
        self,
        basic_wind_speed: float = 45.0,  # m/s (approx 100 mph)
        exposure_category: str = "C",    # B (suburban), C (open terrain), D (coastal)
        building_height: float = 24.0,   # m
        building_width: float = 30.0,    # m (across wind)
        building_length: float = 48.0,   # m (along wind)
        kd_directionality: float = 0.85, # ASCE 7 directionality factor
        kzt_topography: float = 1.0,     # Topographic factor
        gust_factor: float = 0.85,       # Rigid building gust factor G
    ):
        self.v = basic_wind_speed
        self.exposure = exposure_category.upper()
        self.height = max(1.0, building_height)
        self.width = max(1.0, building_width)
        self.length = max(1.0, building_length)
        self.kd = kd_directionality
        self.kzt = kzt_topography
        self.g = gust_factor

    def get_kz(self, z: float) -> float:
        """Velocity pressure exposure coefficient Kz per ASCE 7 Table 26.10-1."""
        z = max(4.5, min(z, self.height))
        if self.exposure == "B":
            alpha, zg = 7.0, 365.76
        elif self.exposure == "D":
            alpha, zg = 11.5, 213.36
        else:  # 'C' default
            alpha, zg = 9.5, 274.32
        return 2.01 * (z / zg) ** (2.0 / alpha)

    def calculate_velocity_pressure(self, z: Optional[float] = None) -> float:
        """Velocity pressure q_z in kN/m\u00b2."""
        elevation = z if z is not None else self.height
        kz = self.get_kz(elevation)
        # q_z = 0.613 * Kz * Kzt * Kd * V^2 (N/m\u00b2), convert to kN/m\u00b2
        qz_n = 0.613 * kz * self.kzt * self.kd * (self.v ** 2)
        return round(qz_n / 1000.0, 4)

    def calculate_wall_pressures(self) -> Dict[str, float]:
        """External wind pressures p = q * G * Cp (in kN/m\u00b2)."""
        qh = self.calculate_velocity_pressure(self.height)
        # Cp coefficients per ASCE 7 Figure 27.3-1:
        # Windward wall: Cp = +0.8 (uses qz)
        # Leeward wall: Cp depends on L/B ratio
        lb = self.length / self.width
        if lb <= 1.0:
            cp_leeward = -0.5
        elif lb >= 4.0:
            cp_leeward = -0.3
        else:
            cp_leeward = -0.5 + (lb - 1.0) / 3.0 * 0.2

        cp_windward = 0.8
        cp_side = -0.7

        p_windward = qh * self.g * cp_windward
        p_leeward = qh * self.g * cp_leeward
        p_side = qh * self.g * cp_side
        return {
            "qh_kn_m2": qh,
            "p_windward_kn_m2": round(p_windward, 4),
            "p_leeward_kn_m2": round(p_leeward, 4),
            "p_side_kn_m2": round(p_side, 4),
            "total_lateral_pressure": round(p_windward - p_leeward, 4),
        }

    def generate_perimeter_wind_loads(
        self,
        case_id: str,
        perimeter_columns: List[Dict[str, Any]],
        bay_width: float = 6.0,  # m tributary bay width
    ) -> List[LineLoad]:
        """Generate lateral line loads on perimeter columns facing windward."""
        pressures = self.calculate_wall_pressures()
        p_net = pressures["total_lateral_pressure"]  # kN/m\u00b2
        w_line = round(p_net * bay_width, 2)       # kN/m

        loads: List[LineLoad] = []
        for idx, col in enumerate(perimeter_columns):
            cid = col.get("id", f"col_{idx}")
            sp = col.get("start_point", (0.0, 0.0, 0.0))
            ep = col.get("end_point", (0.0, 0.0, self.height * 1000.0))
            loads.append(
                LineLoad(
                    load_id=f"WIND_{case_id}_{cid}",
                    case_id=case_id,
                    member_id=cid,
                    start_point=sp,
                    end_point=ep,
                    w_start=w_line,
                    w_end=w_line,
                    direction=LoadDirection.GLOBAL_X,
                )
            )
        return loads


class SeismicLoadGenerator:
    """
    Automated Seismic Load Generator using the Equivalent Lateral Force (ELF) Procedure
    per ASCE 7-16 Chapter 12 and Eurocode 8 (EN 1998-1).
    Computes design spectral accelerations, base shear V, and story vertical distribution Fx.
    """

    def __init__(
        self,
        ss_spectral_accel: float = 1.25,    # Short period spectral acceleration Ss (g)
        s1_spectral_accel: float = 0.50,    # 1-sec spectral acceleration S1 (g)
        response_modification_r: float = 6.0, # R (e.g. 6.0 for Buckling-Restrained Braced Frame)
        importance_factor_ie: float = 1.0,  # Ie
        site_class: str = "D",              # A, B, C, D, E
        building_height: float = 24.0,      # Hn in meters
        total_seismic_weight: float = 12000.0, # W in kN
    ):
        self.ss = ss_spectral_accel
        self.s1 = s1_spectral_accel
        self.r = max(1.0, response_modification_r)
        self.ie = max(1.0, importance_factor_ie)
        self.site = site_class.upper()
        self.hn = max(1.0, building_height)
        self.w = max(1.0, total_seismic_weight)

    def calculate_spectral_design_values(self) -> Dict[str, float]:
        """Compute Fa, Fv, SMS, SM1, SDS, SD1 per ASCE 7 Tables 11.4-1 & 11.4-2."""
        # Site coefficients Fa, Fv for Site Class D default
        if self.site == "D":
            fa = 1.2 if self.ss <= 1.0 else 1.0
            fv = 1.8 if self.s1 <= 0.5 else 1.6
        elif self.site == "C":
            fa = 1.2
            fv = 1.5
        elif self.site in ("A", "B"):
            fa = 1.0
            fv = 1.0
        else:  # 'E'
            fa = 1.8
            fv = 2.8

        sms = fa * self.ss
        sm1 = fv * self.s1
        sds = (2.0 / 3.0) * sms
        sd1 = (2.0 / 3.0) * sm1
        return {
            "Fa": fa,
            "Fv": fv,
            "SMS": round(sms, 4),
            "SM1": round(sm1, 4),
            "SDS": round(sds, 4),
            "SD1": round(sd1, 4),
        }

    def calculate_approx_fundamental_period(self) -> float:
        """Fundamental period T = Ct * hn^x per ASCE 7 Section 12.8.2.1."""
        # Steel moment frames: Ct = 0.0724, x = 0.8
        # Steel braced frames: Ct = 0.0488, x = 0.75
        ct = 0.0488
        x = 0.75
        return round(ct * (self.hn ** x), 3)

    def calculate_seismic_base_shear(self) -> Dict[str, float]:
        """Calculate seismic response coefficient Cs and Base Shear V = Cs * W."""
        des = self.calculate_spectral_design_values()
        sds = des["SDS"]
        sd1 = des["SD1"]
        t = self.calculate_approx_fundamental_period()

        # Cs = SDS / (R / Ie)
        cs_eq = sds / (self.r / self.ie)
        # Upper bound: Cs <= SD1 / (T * (R / Ie))
        cs_max = sd1 / (t * (self.r / self.ie))
        # Lower bound: Cs >= max(0.044 * SDS * Ie, 0.01)
        cs_min = max(0.044 * sds * self.ie, 0.01)

        cs = max(cs_min, min(cs_eq, cs_max))
        base_shear = cs * self.w
        return {
            "period_T": t,
            "Cs": round(cs, 5),
            "base_shear_V_kN": round(base_shear, 2),
            "total_weight_W_kN": self.w,
        }

    def distribute_story_forces(
        self, stories: List[Dict[str, float]]
    ) -> List[Dict[str, Any]]:
        """
        Distribute Base Shear V vertically over stories:
        Fx = Cvx * V, where Cvx = (wx * hx^k) / sum(wi * hi^k).
        stories: List of {"level": int, "height_m": float, "weight_kN": float}
        """
        shear_info = self.calculate_seismic_base_shear()
        v_base = shear_info["base_shear_V_kN"]
        t = shear_info["period_T"]

        # Exponent k related to structural period
        if t <= 0.5:
            k = 1.0
        elif t >= 2.5:
            k = 2.0
        else:
            k = 1.0 + (t - 0.5) / 2.0

        wh_k_sum = 0.0
        story_factors = []
        for s in stories:
            h = max(0.1, s.get("height_m", 1.0))
            w = max(0.1, s.get("weight_kN", 1000.0))
            wh_k = w * (h ** k)
            wh_k_sum += wh_k
            story_factors.append((s, wh_k))

        results = []
        for s, wh_k in story_factors:
            cvx = (wh_k / wh_k_sum) if wh_k_sum > 0 else 0.0
            fx = round(cvx * v_base, 2)
            results.append({
                "level": s.get("level", 1),
                "height_m": s.get("height_m", 0.0),
                "weight_kN": s.get("weight_kN", 0.0),
                "Cvx": round(cvx, 4),
                "Fx_kN": fx,
            })
        return results


class LoadManager:
    """
    Central Manager for Structural Load Cases, Loads, Combinations, and Auto-Generators.
    Maintains clean state, serialization to dict / JSON, and queries by member.
    """

    def __init__(self):
        self._cases: Dict[str, LoadCase] = {}
        self._point_loads: Dict[str, PointLoad] = {}
        self._line_loads: Dict[str, LineLoad] = {}
        self._area_loads: Dict[str, AreaLoad] = {}
        self._temp_loads: Dict[str, TemperatureLoad] = {}
        self._combinations: Dict[str, LoadCombination] = {}

        # Initialize default fundamental load cases
        self.add_case(LoadCase("DL", "Dead Load", LoadCaseType.DEAD, self_weight=True, self_weight_factor=-1.0))
        self.add_case(LoadCase("LL", "Live Load", LoadCaseType.LIVE, self_weight=False))
        self.add_case(LoadCase("WL", "Wind Load", LoadCaseType.WIND, self_weight=False))
        self.add_case(LoadCase("EL", "Seismic Load", LoadCaseType.SEISMIC, self_weight=False))
        self.add_case(LoadCase("SL", "Snow Load", LoadCaseType.SNOW, self_weight=False))

    # --- Case Management ---
    def add_case(self, case: LoadCase) -> None:
        self._cases[case.case_id] = case

    def remove_case(self, case_id: str) -> None:
        if case_id in self._cases:
            del self._cases[case_id]
        # Cascade remove associated loads
        self._point_loads = {k: v for k, v in self._point_loads.items() if v.case_id != case_id}
        self._line_loads = {k: v for k, v in self._line_loads.items() if v.case_id != case_id}
        self._area_loads = {k: v for k, v in self._area_loads.items() if v.case_id != case_id}
        self._temp_loads = {k: v for k, v in self._temp_loads.items() if v.case_id != case_id}

    def get_case(self, case_id: str) -> Optional[LoadCase]:
        return self._cases.get(case_id)

    def list_cases(self) -> List[LoadCase]:
        return list(self._cases.values())

    # --- Load Item Adders ---
    def add_point_load(self, load: PointLoad) -> None:
        self._point_loads[load.load_id] = load

    def add_line_load(self, load: LineLoad) -> None:
        self._line_loads[load.load_id] = load

    def add_area_load(self, load: AreaLoad) -> None:
        self._area_loads[load.load_id] = load

    def add_temperature_load(self, load: TemperatureLoad) -> None:
        self._temp_loads[load.load_id] = load

    def get_loads_for_member(self, member_id: str) -> Dict[str, List[Any]]:
        """Retrieve all loads acting on a given member."""
        pts = [l for l in self._point_loads.values() if l.member_id == member_id]
        lines = [l for l in self._line_loads.values() if l.member_id == member_id]
        temps = [l for l in self._temp_loads.values() if l.member_id == member_id]
        return {
            "point_loads": pts,
            "line_loads": lines,
            "temperature_loads": temps,
        }

    # --- Combinations ---
    def add_combination(self, combo: LoadCombination) -> None:
        self._combinations[combo.combo_id] = combo

    def list_combinations(self) -> List[LoadCombination]:
        return list(self._combinations.values())

    def clear_combinations(self) -> None:
        self._combinations.clear()

    def generate_aisc_lrfd_combinations(self) -> List[LoadCombination]:
        """
        Generate standard AISC 360-16 / ASCE 7-16 LRFD Load Combinations.
        1. 1.4D
        2. 1.2D + 1.6L + 0.5S
        3. 1.2D + 1.0W + 1.0L + 0.5S
        4. 1.2D + 1.0E + 1.0L + 0.2S
        5. 0.9D + 1.0W
        6. 0.9D + 1.0E
        """
        combos = [
            LoadCombination("LRFD_1", "1.4D", {"DL": 1.4}, "ULS", CombinationStandard.AISC_LRFD),
            LoadCombination("LRFD_2", "1.2D + 1.6L + 0.5S", {"DL": 1.2, "LL": 1.6, "SL": 0.5}, "ULS", CombinationStandard.AISC_LRFD),
            LoadCombination("LRFD_3", "1.2D + 1.0W + 1.0L + 0.5S", {"DL": 1.2, "WL": 1.0, "LL": 1.0, "SL": 0.5}, "ULS", CombinationStandard.AISC_LRFD),
            LoadCombination("LRFD_4", "1.2D + 1.0E + 1.0L + 0.2S", {"DL": 1.2, "EL": 1.0, "LL": 1.0, "SL": 0.2}, "ULS", CombinationStandard.AISC_LRFD),
            LoadCombination("LRFD_5", "0.9D + 1.0W", {"DL": 0.9, "WL": 1.0}, "ULS", CombinationStandard.AISC_LRFD),
            LoadCombination("LRFD_6", "0.9D + 1.0E", {"DL": 0.9, "EL": 1.0}, "ULS", CombinationStandard.AISC_LRFD),
        ]
        for c in combos:
            self.add_combination(c)
        return combos

    def generate_aisc_asd_combinations(self) -> List[LoadCombination]:
        """
        Generate standard AISC 360-16 / ASCE 7-16 ASD Load Combinations.
        1. 1.0D
        2. 1.0D + 1.0L
        3. 1.0D + 0.75L + 0.75S
        4. 1.0D + 0.6W
        5. 1.0D + 0.7E
        6. 0.6D + 0.6W
        7. 0.6D + 0.7E
        """
        combos = [
            LoadCombination("ASD_1", "1.0D", {"DL": 1.0}, "SLS", CombinationStandard.AISC_ASD),
            LoadCombination("ASD_2", "1.0D + 1.0L", {"DL": 1.0, "LL": 1.0}, "SLS", CombinationStandard.AISC_ASD),
            LoadCombination("ASD_3", "1.0D + 0.75L + 0.75S", {"DL": 1.0, "LL": 0.75, "SL": 0.75}, "SLS", CombinationStandard.AISC_ASD),
            LoadCombination("ASD_4", "1.0D + 0.6W", {"DL": 1.0, "WL": 0.6}, "SLS", CombinationStandard.AISC_ASD),
            LoadCombination("ASD_5", "1.0D + 0.7E", {"DL": 1.0, "EL": 0.7}, "SLS", CombinationStandard.AISC_ASD),
            LoadCombination("ASD_6", "0.6D + 0.6W", {"DL": 0.6, "WL": 0.6}, "SLS", CombinationStandard.AISC_ASD),
            LoadCombination("ASD_7", "0.6D + 0.7E", {"DL": 0.6, "EL": 0.7}, "SLS", CombinationStandard.AISC_ASD),
        ]
        for c in combos:
            self.add_combination(c)
        return combos

    def generate_eurocode_combinations(self) -> List[LoadCombination]:
        """
        Generate standard Eurocode 0 (EN 1990) ULS (STR/GEO) and SLS combinations.
        """
        combos = [
            LoadCombination("EC0_ULS_1", "1.35D + 1.5L (Fundamental)", {"DL": 1.35, "LL": 1.5}, "ULS", CombinationStandard.EUROCODE_0_STR),
            LoadCombination("EC0_ULS_2", "1.35D + 1.5L + 0.9W", {"DL": 1.35, "LL": 1.5, "WL": 0.9}, "ULS", CombinationStandard.EUROCODE_0_STR),
            LoadCombination("EC0_ULS_3", "1.35D + 1.5W + 1.05L", {"DL": 1.35, "WL": 1.5, "LL": 1.05}, "ULS", CombinationStandard.EUROCODE_0_STR),
            LoadCombination("EC0_SEIS", "1.0D + 1.0E + 0.3L", {"DL": 1.0, "EL": 1.0, "LL": 0.3}, "ULS", CombinationStandard.EUROCODE_0_STR),
            LoadCombination("EC0_SLS_1", "1.0D + 1.0L (Characteristic)", {"DL": 1.0, "LL": 1.0}, "SLS", CombinationStandard.EUROCODE_0_SLS),
            LoadCombination("EC0_SLS_2", "1.0D + 1.0L + 0.6W", {"DL": 1.0, "LL": 1.0, "WL": 0.6}, "SLS", CombinationStandard.EUROCODE_0_SLS),
        ]
        for c in combos:
            self.add_combination(c)
        return combos

    # --- Serialization ---
    def to_dict(self) -> Dict[str, Any]:
        return {
            "cases": [c.to_dict() for c in self._cases.values()],
            "point_loads": [l.to_dict() for l in self._point_loads.values()],
            "line_loads": [l.to_dict() for l in self._line_loads.values()],
            "area_loads": [l.to_dict() for l in self._area_loads.values()],
            "temperature_loads": [l.to_dict() for l in self._temp_loads.values()],
            "combinations": [c.to_dict() for c in self._combinations.values()],
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> LoadManager:
        mgr = cls()
        mgr._cases.clear()
        for cd in data.get("cases", []):
            mgr.add_case(LoadCase.from_dict(cd))
        for pd in data.get("point_loads", []):
            mgr.add_point_load(PointLoad.from_dict(pd))
        for ld in data.get("line_loads", []):
            mgr.add_line_load(LineLoad.from_dict(ld))
        for ad in data.get("area_loads", []):
            mgr.add_area_load(AreaLoad.from_dict(ad))
        for td in data.get("temperature_loads", []):
            mgr.add_temperature_load(TemperatureLoad.from_dict(td))
        for cd in data.get("combinations", []):
            mgr.add_combination(LoadCombination.from_dict(cd))
        return mgr
