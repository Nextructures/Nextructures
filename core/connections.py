from __future__ import annotations
import math
from dataclasses import dataclass, field
from typing import Optional, Any
from enum import Enum

class WeldType(Enum):
    FILLET = 'FILLET'
    GROOVE = 'GROOVE'
    PLUG = 'PLUG'
    FLARE_BEVEL = 'FLARE_BEVEL'

class BoltGrade(Enum):
    A325 = 'A325'
    A490 = 'A490'
    GRADE_8_8 = '8.8'
    GRADE_10_9 = '10.9'

@dataclass
class WeldDefinition:
    weld_type: WeldType = WeldType.FILLET
    size: float = 6.0          # mm (throat or leg size)
    length: float = 0.0        # mm (0 = full length)
    location: str = 'AROUND'   # AROUND, TOP, BOTTOM, BOTH_SIDES
    material: str = 'E70XX'
    
    @property
    def strength_per_mm(self) -> float:
        """Calculate weld strength per mm length (kN/mm) for E70XX fillet."""
        # AISC: Rn = 0.60 * FEXX * te * L, te = 0.707 * leg
        fexx = 482  # MPa for E70XX
        te = 0.707 * self.size
        return 0.60 * fexx * te / 1000  # kN/mm

@dataclass
class BoltPattern:
    bolt_diameter: float = 20.0    # mm (M20)
    bolt_grade: BoltGrade = BoltGrade.A325
    hole_diameter: float = 22.0    # mm (standard oversize)
    rows: int = 3
    columns: int = 1
    gauge: float = 140.0           # mm (horizontal spacing)
    pitch: float = 75.0            # mm (vertical spacing)
    edge_distance: float = 35.0    # mm
    end_distance: float = 45.0     # mm
    
    @property
    def total_bolts(self) -> int:
        return self.rows * self.columns
    
    def get_positions(self, origin_x: float = 0, origin_y: float = 0) -> list[tuple[float, float]]:
        """Generate bolt hole center positions relative to origin."""
        positions = []
        for row in range(self.rows):
            for col in range(self.columns):
                x = origin_x + self.edge_distance + col * self.gauge
                y = origin_y + self.end_distance + row * self.pitch
                positions.append((x, y))
        return positions
    
    def get_min_plate_width(self) -> float:
        """Minimum plate width to accommodate bolt pattern."""
        return 2 * self.edge_distance + (self.columns - 1) * self.gauge
    
    def get_min_plate_height(self) -> float:
        """Minimum plate height to accommodate bolt pattern."""
        return 2 * self.end_distance + (self.rows - 1) * self.pitch
    
    def shear_capacity_per_bolt(self) -> float:
        """Single bolt shear capacity (kN) for slip-critical or bearing."""
        # Simplified AISC J3: Fnv * Ab
        Ab = math.pi * (self.bolt_diameter / 2)**2  # mm\u00b2
        if self.bolt_grade in (BoltGrade.A325, BoltGrade.GRADE_8_8):
            Fnv = 457  # MPa (threads excluded)
        else:
            Fnv = 579  # MPa A490 / 10.9
        return 0.75 * Fnv * Ab / 1000  # kN (phi = 0.75)

    def calculate_bolt_length(self, grip_thickness: float, washer_count: int = 1) -> float:
        """
        Calculates standard structural bolt length (AISC / Eurocode standard).
        Formula: Bolt Length = Grip + (Washers * 4mm) + Nut Thickness (0.84*d) + Thread Extension (min 6mm)
        Rounded UP to the nearest 5mm standard catalog increment.
        """
        washer_th = 4.0 * max(0, washer_count)
        nut_th = max(10.0, 0.84 * self.bolt_diameter)
        thread_runout = 6.0  # Minimum 2 to 3 threads extending beyond nut
        total_req = grip_thickness + washer_th + nut_th + thread_runout
        standard_length = math.ceil(total_req / 5.0) * 5.0
        return max(35.0, standard_length)

@dataclass
class PlateDefinition:
    width: float = 200.0       # mm
    height: float = 300.0      # mm
    thickness: float = 12.0    # mm
    material: str = 'A36'
    name: str = ''

class Connection:
    """Base class for parametric connections."""
    def __init__(self, name: str = ''):
        self.name = name
        self.primary_part_id: int = 0
        self.secondary_part_ids: list[int] = []
        self.plates: list[PlateDefinition] = []
        self.bolt_patterns: list[BoltPattern] = []
        self.welds: list[WeldDefinition] = []
        self._errors: list[str] = []
        self._is_valid: bool = False
    
    def validate(self) -> bool:
        """Validate all connection parameters. Override in subclasses."""
        self._errors.clear()
        self._validate_edge_distances()
        self._validate_bolt_spacing()
        self._validate_weld_sizes()
        self._is_valid = len(self._errors) == 0
        return self._is_valid
    
    def _validate_edge_distances(self) -> None:
        """Check AISC Table J3.4 minimum edge distances."""
        for bp in self.bolt_patterns:
            min_edge = 1.5 * bp.bolt_diameter  # Simplified AISC minimum
            if bp.edge_distance < min_edge:
                self._errors.append(f"Edge distance {bp.edge_distance}mm < minimum {min_edge}mm for M{bp.bolt_diameter}")
    
    def _validate_bolt_spacing(self) -> None:
        """Check AISC J3.3 minimum spacing (2.667d preferred 3d)."""
        for bp in self.bolt_patterns:
            min_spacing = 2.667 * bp.bolt_diameter
            if bp.pitch < min_spacing:
                self._errors.append(f"Bolt pitch {bp.pitch}mm < minimum {min_spacing:.0f}mm")
    
    def _validate_weld_sizes(self) -> None:
        """Check AISC Table J2.4 minimum fillet weld sizes."""
        pass  # Depends on material thickness
    
    def get_errors(self) -> list[str]:
        return self._errors
    
    def generate(self) -> dict:
        """Generate all connection elements. Override in subclasses. Returns dict of generated components."""
        raise NotImplementedError

class Baseplate(Connection):
    """Column base plate connection with anchor bolts.
    
    Parameters define the base plate geometry, anchor bolt pattern,
    grout thickness, and optional shear lug.
    """
    def __init__(self, 
                 column_depth: float = 310.0,     # mm (column d)
                 column_bf: float = 165.0,         # mm (column flange width)
                 plate_length: float = 450.0,      # mm (N dimension)
                 plate_width: float = 450.0,       # mm (B dimension)
                 plate_thickness: float = 25.0,     # mm
                 anchor_bolt_diameter: float = 25.0,# mm
                 anchor_bolt_grade: str = 'F1554-36',
                 anchor_rows: int = 2,
                 anchor_cols: int = 2,
                 anchor_gauge: float = 280.0,       # mm
                 anchor_pitch: float = 280.0,       # mm
                 grout_thickness: float = 25.0,     # mm
                 has_shear_lug: bool = False,
                 shear_lug_depth: float = 75.0,
                 shear_lug_thickness: float = 20.0,
                 shear_lug_length: float = 200.0):
        super().__init__('BASEPLATE')
        self.column_depth = column_depth
        self.column_bf = column_bf
        self.plate_length = plate_length
        self.plate_width = plate_width
        self.plate_thickness = plate_thickness
        self.anchor_bolt_diameter = anchor_bolt_diameter
        self.anchor_bolt_grade = anchor_bolt_grade
        self.anchor_pattern = BoltPattern(
            bolt_diameter=anchor_bolt_diameter,
            rows=anchor_rows, columns=anchor_cols,
            gauge=anchor_gauge, pitch=anchor_pitch,
            edge_distance=(plate_width - anchor_gauge) / 2,
            end_distance=(plate_length - anchor_pitch * (anchor_rows - 1)) / 2
        )
        self.grout_thickness = grout_thickness
        self.has_shear_lug = has_shear_lug
        self.shear_lug_depth = shear_lug_depth
        self.shear_lug_thickness = shear_lug_thickness
        self.shear_lug_length = shear_lug_length
    
    def validate(self) -> bool:
        super().validate()
        # Check plate extends beyond column
        if self.plate_length < self.column_depth + 2 * 25:
            self._errors.append(f"Plate length {self.plate_length}mm too small for column depth {self.column_depth}mm")
        if self.plate_width < self.column_bf + 2 * 25:
            self._errors.append(f"Plate width {self.plate_width}mm too small for column width {self.column_bf}mm")
        # Concrete bearing: fp = P / (B*N) <= 0.85*f'c * sqrt(A2/A1)
        self._is_valid = len(self._errors) == 0
        return self._is_valid
    
    def calculate_bearing_pressure(self, axial_load_kn: float) -> float:
        """Calculate concrete bearing pressure in MPa."""
        area = self.plate_length * self.plate_width  # mm\u00b2
        return axial_load_kn * 1000 / area  # MPa
    
    def calculate_plate_thickness_required(self, axial_load_kn: float, fy: float = 250) -> float:
        """AISC Design Guide 1 base plate thickness.
        tp = l * sqrt(2*fp / (0.9*Fy))
        """
        fp = self.calculate_bearing_pressure(axial_load_kn)
        m = (self.plate_length - 0.95 * self.column_depth) / 2
        n = (self.plate_width - 0.80 * self.column_bf) / 2
        l_critical = max(m, n)
        tp = l_critical * math.sqrt(2 * fp / (0.9 * fy))
        return tp
    
    def generate(self) -> dict:
        self.validate()
        plate = PlateDefinition(
            width=self.plate_width, height=self.plate_length,
            thickness=self.plate_thickness, material='A36', name='BASE_PLATE'
        )
        self.plates = [plate]
        self.bolt_patterns = [self.anchor_pattern]
        weld = WeldDefinition(weld_type=WeldType.GROOVE, size=self.plate_thickness, location='AROUND')
        self.welds = [weld]
        result = {'plates': self.plates, 'bolts': self.bolt_patterns, 'welds': self.welds}
        if self.has_shear_lug:
            lug = PlateDefinition(width=self.shear_lug_length, height=self.shear_lug_depth,
                                 thickness=self.shear_lug_thickness, material='A36', name='SHEAR_LUG')
            self.plates.append(lug)
        return result

class Endplate(Connection):
    """Bolted end plate moment connection (flush or extended).
    Per AISC Design Guide 4 / Eurocode 3 Part 1-8.
    """
    def __init__(self,
                 beam_depth: float = 310.0,
                 beam_bf: float = 165.0,
                 beam_tf: float = 9.7,
                 beam_tw: float = 5.8,
                 is_extended: bool = True,
                 plate_width: float = 200.0,
                 plate_thickness: float = 20.0,
                 extension_length: float = 50.0,   # mm beyond beam flange
                 bolt_diameter: float = 20.0,
                 bolt_grade: BoltGrade = BoltGrade.A325,
                 bolt_rows_above: int = 1,          # Rows above tension flange
                 bolt_rows_between: int = 2,        # Rows between flanges
                 bolt_rows_below: int = 1,          # Rows below compression flange  
                 bolt_gauge: float = 140.0,
                 bolt_pitch: float = 75.0,
                 stiffener_thickness: float = 0):
        super().__init__('ENDPLATE')
        self.beam_depth = beam_depth
        self.beam_bf = beam_bf
        self.beam_tf = beam_tf
        self.beam_tw = beam_tw
        self.is_extended = is_extended
        self.plate_width = plate_width
        self.plate_thickness = plate_thickness
        self.extension_length = extension_length
        self.bolt_diameter = bolt_diameter
        self.bolt_grade = bolt_grade
        self.bolt_rows_above = bolt_rows_above
        self.bolt_rows_between = bolt_rows_between
        self.bolt_rows_below = bolt_rows_below
        self.bolt_gauge = bolt_gauge
        self.bolt_pitch = bolt_pitch
        self.stiffener_thickness = stiffener_thickness
    
    @property
    def plate_height(self) -> float:
        h = self.beam_depth
        if self.is_extended:
            h += 2 * self.extension_length
        return h
    
    @property
    def total_bolt_rows(self) -> int:
        return self.bolt_rows_above + self.bolt_rows_between + self.bolt_rows_below
    
    def validate(self) -> bool:
        super().validate()
        if self.plate_width < self.beam_bf:
            self._errors.append(f"End plate width {self.plate_width}mm < beam flange {self.beam_bf}mm")
        if self.is_extended and self.extension_length < 1.5 * self.bolt_diameter:
            self._errors.append(f"Extension {self.extension_length}mm too short for M{self.bolt_diameter} bolts")
        self._is_valid = len(self._errors) == 0
        return self._is_valid
    
    def calculate_moment_capacity(self, fy_plate: float = 250) -> float:
        """Simplified moment capacity based on bolt tension (kN-m)."""
        total_rows = self.bolt_rows_above + self.bolt_rows_between
        Ab = math.pi * (self.bolt_diameter / 2)**2
        if self.bolt_grade in (BoltGrade.A325, BoltGrade.GRADE_8_8):
            Fnt = 620  # MPa nominal tensile
        else:
            Fnt = 780  # MPa A490
        bolt_tension = 0.75 * Fnt * Ab / 1000  # kN per bolt
        
        # Sum of bolt forces times lever arms
        moment = 0.0
        for i in range(total_rows):
            arm = self.beam_depth - self.beam_tf - i * self.bolt_pitch  # Simplified
            if arm > 0:
                moment += 2 * bolt_tension * arm / 1000  # kN-m (2 bolts per row)
        return moment
    
    def generate(self) -> dict:
        self.validate()
        plate = PlateDefinition(
            width=self.plate_width, height=self.plate_height,
            thickness=self.plate_thickness, material='A36', name='END_PLATE'
        )
        self.plates = [plate]
        bp = BoltPattern(
            bolt_diameter=self.bolt_diameter, bolt_grade=self.bolt_grade,
            rows=self.total_bolt_rows, columns=2,
            gauge=self.bolt_gauge, pitch=self.bolt_pitch,
            edge_distance=(self.plate_width - self.bolt_gauge) / 2
        )
        self.bolt_patterns = [bp]
        weld_flange = WeldDefinition(weld_type=WeldType.GROOVE, size=self.beam_tf, location='BOTH_SIDES')
        weld_web = WeldDefinition(weld_type=WeldType.FILLET, size=max(5, self.beam_tw - 2), location='BOTH_SIDES')
        self.welds = [weld_flange, weld_web]
        
        result = {'plates': self.plates, 'bolts': self.bolt_patterns, 'welds': self.welds}
        if self.stiffener_thickness > 0:
            stiffener = PlateDefinition(
                width=self.beam_bf / 2 - self.beam_tw / 2,
                height=self.beam_depth - 2 * self.beam_tf,
                thickness=self.stiffener_thickness, material='A36', name='STIFFENER'
            )
            self.plates.append(stiffener)
        return result

class ShearTab(Connection):
    """Single plate shear connection (AISC shear tab)."""
    def __init__(self,
                 beam_depth: float = 310.0,
                 beam_tw: float = 5.8,
                 plate_depth: float = 230.0,
                 plate_thickness: float = 10.0,
                 plate_length: float = 100.0,   # Horizontal extent
                 bolt_diameter: float = 20.0,
                 bolt_rows: int = 3,
                 bolt_pitch: float = 75.0,
                 cope_top: float = 0,
                 cope_bottom: float = 0,
                 cope_length: float = 0):
        super().__init__('SHEAR_TAB')
        self.beam_depth = beam_depth
        self.beam_tw = beam_tw
        self.plate_depth = plate_depth
        self.plate_thickness = plate_thickness
        self.plate_length = plate_length
        self.bolt_diameter = bolt_diameter
        self.bolt_rows = bolt_rows
        self.bolt_pitch = bolt_pitch
        self.cope_top = cope_top
        self.cope_bottom = cope_bottom
        self.cope_length = cope_length
    
    def shear_capacity(self, fy: float = 250) -> float:
        """Plate shear yielding capacity (kN). Rn = 0.60*Fy*Ag."""
        Ag = self.plate_depth * self.plate_thickness
        return 1.0 * 0.60 * fy * Ag / 1000
    
    def block_shear_capacity(self, fu: float = 400, fy: float = 250) -> float:
        """Block shear rupture capacity (kN) per AISC J4.3."""
        hole_d = self.bolt_diameter + 2  # standard hole
        Anv = (self.plate_depth - self.bolt_rows * hole_d) * self.plate_thickness
        Ant = (self.plate_length - 0.5 * hole_d) * self.plate_thickness
        Agv = self.plate_depth * self.plate_thickness
        Ubs = 1.0
        Rn = min(
            0.60 * fu * Anv + Ubs * fu * Ant,
            0.60 * fy * Agv + Ubs * fu * Ant
        )
        return 0.75 * Rn / 1000
    
    def generate(self) -> dict:
        self.validate()
        plate = PlateDefinition(
            width=self.plate_length, height=self.plate_depth,
            thickness=self.plate_thickness, material='A36', name='SHEAR_TAB'
        )
        self.plates = [plate]
        bp = BoltPattern(
            bolt_diameter=self.bolt_diameter, rows=self.bolt_rows, columns=1,
            pitch=self.bolt_pitch,
            edge_distance=self.plate_length / 2
        )
        self.bolt_patterns = [bp]
        weld = WeldDefinition(
            weld_type=WeldType.FILLET,
            size=max(5, self.plate_thickness - 2),
            length=self.plate_depth,
            location='BOTH_SIDES'
        )
        self.welds = [weld]
        return {'plates': self.plates, 'bolts': self.bolt_patterns, 'welds': self.welds, 'copes': {'top': self.cope_top, 'bottom': self.cope_bottom, 'length': self.cope_length}}

class ClipAngle(Connection):
    """Double angle shear connection."""
    def __init__(self,
                 angle_size: str = 'L4X4X1/2',
                 angle_length: float = 230.0,
                 outstanding_leg: float = 102.0,
                 beam_leg: float = 102.0,
                 angle_thickness: float = 12.7,
                 bolt_diameter_beam: float = 20.0,
                 bolt_diameter_support: float = 20.0,
                 bolt_rows: int = 3,
                 bolt_pitch: float = 75.0):
        super().__init__('CLIP_ANGLE')
        self.angle_size = angle_size
        self.angle_length = angle_length
        self.outstanding_leg = outstanding_leg
        self.beam_leg = beam_leg
        self.angle_thickness = angle_thickness
        self.bolt_diameter_beam = bolt_diameter_beam
        self.bolt_diameter_support = bolt_diameter_support
        self.bolt_rows = bolt_rows
        self.bolt_pitch = bolt_pitch
    
    def generate(self) -> dict:
        self.validate()
        bp_beam = BoltPattern(bolt_diameter=self.bolt_diameter_beam, rows=self.bolt_rows, columns=1, pitch=self.bolt_pitch)
        bp_support = BoltPattern(bolt_diameter=self.bolt_diameter_support, rows=self.bolt_rows, columns=1, pitch=self.bolt_pitch)
        self.bolt_patterns = [bp_beam, bp_support]
        return {'angles': [self.angle_size] * 2, 'bolts': self.bolt_patterns}

class GussetPlate(Connection):
    """Brace gusset plate connection using Whitmore section and Thornton method."""
    def __init__(self,
                 brace_angle: float = 45.0,       # degrees from horizontal
                 brace_width: float = 150.0,       # mm (HSS width or W flange)
                 plate_thickness: float = 16.0,
                 bolt_diameter: float = 22.0,
                 bolt_rows: int = 4,
                 bolt_cols: int = 2,
                 bolt_gauge: float = 75.0,
                 bolt_pitch: float = 75.0,
                 setback: float = 12.0):
        super().__init__('GUSSET_PLATE')
        self.brace_angle = brace_angle
        self.brace_width = brace_width
        self.plate_thickness = plate_thickness
        self.bolt_diameter = bolt_diameter
        self.bolt_rows = bolt_rows
        self.bolt_cols = bolt_cols
        self.bolt_gauge = bolt_gauge
        self.bolt_pitch = bolt_pitch
        self.setback = setback
    
    def whitmore_width(self) -> float:
        """Whitmore effective width (mm) = w + 2 * Lconn * tan(30\u00b0)."""
        Lconn = (self.bolt_rows - 1) * self.bolt_pitch
        return self.brace_width + 2 * Lconn * math.tan(math.radians(30))
    
    def compression_capacity(self, fy: float = 250, K: float = 0.65) -> float:
        """Thornton method gusset compressive capacity (kN).
        Uses average of three fold lines (L1, L2, L3) with K=0.65."""
        Ww = self.whitmore_width()
        Ag = Ww * self.plate_thickness
        # Thornton average length = Lconn / 3
        Lavg = (self.bolt_rows - 1) * self.bolt_pitch / 3
        r = self.plate_thickness / math.sqrt(12)  # radius of gyration for plate
        KLr = K * Lavg / r
        # AISC E3 critical stress
        Fe = math.pi**2 * 200000 / KLr**2 if KLr > 0 else fy
        if KLr <= 4.71 * math.sqrt(200000 / fy):
            Fcr = fy * (0.658 ** (fy / Fe))
        else:
            Fcr = 0.877 * Fe
        return 0.90 * Fcr * Ag / 1000  # kN
    
    def tension_capacity(self, fy: float = 250, fu: float = 400) -> float:
        """Whitmore section tension yielding and rupture (kN)."""
        Ww = self.whitmore_width()
        Ag = Ww * self.plate_thickness
        hole_d = self.bolt_diameter + 2
        An = (Ww - self.bolt_cols * hole_d) * self.plate_thickness
        yield_cap = 0.90 * fy * Ag / 1000
        rupture_cap = 0.75 * fu * An / 1000
        return min(yield_cap, rupture_cap)
    
    def generate(self) -> dict:
        self.validate()
        bp = BoltPattern(
            bolt_diameter=self.bolt_diameter, rows=self.bolt_rows, columns=self.bolt_cols,
            gauge=self.bolt_gauge, pitch=self.bolt_pitch
        )
        self.bolt_patterns = [bp]
        # Estimate gusset plate dimensions from geometry
        Lconn = (self.bolt_rows - 1) * self.bolt_pitch + 2 * 45  # with end distances
        plate_h = Lconn / math.sin(math.radians(self.brace_angle)) + self.setback
        plate_w = Lconn / math.cos(math.radians(self.brace_angle)) + self.setback
        plate = PlateDefinition(
            width=plate_w, height=plate_h,
            thickness=self.plate_thickness, material='A36', name='GUSSET_PLATE'
        )
        self.plates = [plate]
        weld_beam = WeldDefinition(weld_type=WeldType.FILLET, size=max(6, self.plate_thickness * 0.5))
        weld_column = WeldDefinition(weld_type=WeldType.FILLET, size=max(6, self.plate_thickness * 0.5))
        self.welds = [weld_beam, weld_column]
        return {'plates': self.plates, 'bolts': self.bolt_patterns, 'welds': self.welds}

class Stiffener(Connection):
    """Column/beam stiffener plates."""
    def __init__(self,
                 member_depth: float = 310.0,
                 member_bf: float = 165.0,
                 member_tw: float = 5.8,
                 member_tf: float = 9.7,
                 stiffener_thickness: float = 12.0,
                 is_full_depth: bool = True,
                 clip_size: float = 25.0):
        super().__init__('STIFFENER')
        self.member_depth = member_depth
        self.member_bf = member_bf
        self.member_tw = member_tw
        self.member_tf = member_tf
        self.stiffener_thickness = stiffener_thickness
        self.is_full_depth = is_full_depth
        self.clip_size = clip_size
    
    @property
    def stiffener_width(self) -> float:
        return (self.member_bf - self.member_tw) / 2 - self.clip_size
    
    @property
    def stiffener_height(self) -> float:
        if self.is_full_depth:
            return self.member_depth - 2 * self.member_tf - 2 * self.clip_size
        return self.member_depth / 3  # Partial depth
    
    def generate(self) -> dict:
        self.validate()
        stiff = PlateDefinition(
            width=self.stiffener_width, height=self.stiffener_height,
            thickness=self.stiffener_thickness, material='A36', name='STIFFENER'
        )
        self.plates = [stiff, stiff]  # Two sides
        weld = WeldDefinition(weld_type=WeldType.FILLET, size=max(5, self.stiffener_thickness - 2))
        self.welds = [weld]
        return {'plates': self.plates, 'welds': self.welds}


class MomentEndplate(Connection):
    """
    AISC Design Guide 4 / 39 & Eurocode 3 Part 1-8 Extended Moment Endplate (Tekla Component 142).
    Provides rotational rigidity and plastic moment capacity across primary column and secondary beam.
    Includes column continuity stiffener plates opposite beam flanges.
    """
    def __init__(
        self,
        beam_depth: float = 400.0,
        beam_bf: float = 180.0,
        beam_tf: float = 13.5,
        beam_tw: float = 8.5,
        column_depth: float = 300.0,
        column_bf: float = 300.0,
        column_tf: float = 19.0,
        column_tw: float = 11.0,
        plate_thickness: float = 25.0,
        plate_width: float = 220.0,
        extension_length: float = 65.0,
        bolt_diameter: float = 24.0,
        bolt_grade: BoltGrade = BoltGrade.A325,
        bolt_gauge: float = 120.0,
        bolt_pitch: float = 80.0,
        has_continuity_plates: bool = True,
        continuity_plate_thickness: float = 16.0,
        has_web_doubler: bool = False,
        web_doubler_thickness: float = 10.0,
    ):
        super().__init__('MOMENT_ENDPLATE')
        self.beam_depth = beam_depth
        self.beam_bf = beam_bf
        self.beam_tf = beam_tf
        self.beam_tw = beam_tw
        self.column_depth = column_depth
        self.column_bf = column_bf
        self.column_tf = column_tf
        self.column_tw = column_tw
        self.plate_thickness = plate_thickness
        self.plate_width = max(plate_width, beam_bf)
        self.extension_length = extension_length
        self.bolt_diameter = bolt_diameter
        self.bolt_grade = bolt_grade
        self.bolt_gauge = bolt_gauge
        self.bolt_pitch = bolt_pitch
        self.has_continuity_plates = has_continuity_plates
        self.continuity_plate_thickness = continuity_plate_thickness
        self.has_web_doubler = has_web_doubler
        self.web_doubler_thickness = web_doubler_thickness

    @property
    def plate_height(self) -> float:
        return self.beam_depth + 2 * self.extension_length

    def calculate_moment_capacity(self, fy_plate: float = 355.0, fy_beam: float = 355.0) -> float:
        """
        Calculates design flexural moment capacity phi*Mn in kN-m.
        Uses AISC DG4 yield-line mechanism and bolt tension capacity.
        """
        ab = math.pi * (self.bolt_diameter / 2.0) ** 2
        fnt = 620.0 if self.bolt_grade in (BoltGrade.A325, BoltGrade.GRADE_8_8) else 780.0
        phi_t = 0.75 * fnt * ab / 1000.0  # kN per bolt

        h0 = (self.beam_depth - self.beam_tf / 2.0) + self.extension_length / 2.0
        h1 = self.beam_depth - 1.5 * self.beam_tf - self.bolt_pitch

        mn_bolts = (2 * phi_t * h0 + 2 * phi_t * h1) / 1000.0  # kN-m

        bp = self.plate_width
        tp = self.plate_thickness
        mn_plate = (0.90 * fy_plate * (bp * tp ** 2) / 4.0 * (h0 / 100.0)) / 1000.0

        return round(min(mn_bolts, max(mn_plate, mn_bolts * 0.8)), 2)

    def generate(self) -> dict:
        self.validate()
        endplate = PlateDefinition(
            width=self.plate_width,
            height=self.plate_height,
            thickness=self.plate_thickness,
            material='A36',
            name='MOMENT_ENDPLATE'
        )
        self.plates = [endplate]

        bp = BoltPattern(
            bolt_diameter=self.bolt_diameter,
            bolt_grade=self.bolt_grade,
            rows=4,
            columns=2,
            gauge=self.bolt_gauge,
            pitch=self.bolt_pitch,
            edge_distance=(self.plate_width - self.bolt_gauge) / 2.0
        )
        self.bolt_patterns = [bp]

        weld_flanges = WeldDefinition(weld_type=WeldType.GROOVE, size=self.beam_tf, location='BOTH_SIDES')
        weld_web = WeldDefinition(weld_type=WeldType.FILLET, size=max(6.0, self.beam_tw - 2.0), location='BOTH_SIDES')
        self.welds = [weld_flanges, weld_web]

        result = {
            'plates': self.plates,
            'bolts': self.bolt_patterns,
            'welds': self.welds,
            'continuity_plates': []
        }

        if self.has_continuity_plates:
            stiff_w = max(40.0, (self.column_bf - self.column_tw) / 2.0 - 25.0)
            stiff_h = max(60.0, self.column_depth - 2 * self.column_tf - 50.0)
            for i in range(4):
                cp = PlateDefinition(
                    width=stiff_w,
                    height=stiff_h,
                    thickness=self.continuity_plate_thickness,
                    material='A36',
                    name=f'CONTINUITY_STIFFENER_{i+1}'
                )
                self.plates.append(cp)
                result['continuity_plates'].append(cp)

        return result


class SpliceConnection(Connection):
    """
    Colinear Beam or Column Splice Connection (Tekla Component 77).
    Connects two colinear or near-colinear members with:
    - Outer (and optional inner) flange splice plates
    - Double web splice plates
    - Automatic filler plates when member profiles differ in depth or flange thickness
    - Erection gap spacing (typically 6mm to 10mm)
    """
    def __init__(
        self,
        splice_type: str = "COLUMN_SPLICE",
        primary_depth: float = 300.0,
        primary_bf: float = 300.0,
        primary_tf: float = 15.0,
        primary_tw: float = 10.0,
        secondary_depth: float = 300.0,
        secondary_bf: float = 300.0,
        secondary_tf: float = 15.0,
        secondary_tw: float = 10.0,
        erection_gap: float = 6.0,
        bolt_diameter: float = 20.0,
        bolt_grade: BoltGrade = BoltGrade.A325,
        flange_plate_thickness: float = 12.0,
        web_plate_thickness: float = 10.0,
        flange_plate_length: float = 400.0,
        web_plate_length: float = 300.0,
        bolt_rows_flange: int = 4,
        bolt_cols_flange: int = 2,
        bolt_rows_web: int = 3,
        bolt_cols_web: int = 4,
    ):
        super().__init__('SPLICE_77')
        self.splice_type = splice_type
        self.primary_depth = primary_depth
        self.primary_bf = primary_bf
        self.primary_tf = primary_tf
        self.primary_tw = primary_tw
        self.secondary_depth = secondary_depth
        self.secondary_bf = secondary_bf
        self.secondary_tf = secondary_tf
        self.secondary_tw = secondary_tw
        self.erection_gap = erection_gap
        self.bolt_diameter = bolt_diameter
        self.bolt_grade = bolt_grade
        self.flange_plate_thickness = flange_plate_thickness
        self.web_plate_thickness = web_plate_thickness
        self.flange_plate_length = flange_plate_length
        self.web_plate_length = web_plate_length
        self.bolt_rows_flange = bolt_rows_flange
        self.bolt_cols_flange = bolt_cols_flange
        self.bolt_rows_web = bolt_rows_web
        self.bolt_cols_web = bolt_cols_web

    @property
    def has_filler_plates(self) -> bool:
        return abs(self.primary_depth - self.secondary_depth) > 2.0 or abs(self.primary_tf - self.secondary_tf) > 1.0

    @property
    def flange_filler_thickness(self) -> float:
        d_diff = abs(self.primary_depth - self.secondary_depth) / 2.0
        tf_diff = abs(self.primary_tf - self.secondary_tf)
        return max(d_diff, tf_diff)

    def calculate_shear_capacity(self, fy: float = 250.0) -> float:
        """Double web splice plates shear yielding capacity in kN."""
        web_h = max(60.0, min(self.primary_depth, self.secondary_depth) - 2 * max(self.primary_tf, self.secondary_tf))
        ag = 2.0 * web_h * self.web_plate_thickness
        return round(0.60 * fy * ag / 1000.0, 2)

    def calculate_moment_capacity(self, fy: float = 250.0) -> float:
        """Flange splice plates moment capacity in kN-m."""
        b_pl = min(self.primary_bf, self.secondary_bf) * 0.9
        af = b_pl * self.flange_plate_thickness
        t_yield = 0.90 * fy * af / 1000.0  # kN
        d_lever = (self.primary_depth + self.secondary_depth) / 2.0 / 1000.0
        return round(t_yield * d_lever, 2)

    def generate(self) -> dict:
        self.validate()
        flange_w = min(self.primary_bf, self.secondary_bf) * 0.9
        web_h = max(60.0, min(self.primary_depth, self.secondary_depth) - 2 * max(self.primary_tf, self.secondary_tf) - 20.0)

        fp1 = PlateDefinition(width=flange_w, height=self.flange_plate_length, thickness=self.flange_plate_thickness, material='A36', name='FLANGE_SPLICE_PLATE_1')
        fp2 = PlateDefinition(width=flange_w, height=self.flange_plate_length, thickness=self.flange_plate_thickness, material='A36', name='FLANGE_SPLICE_PLATE_2')
        self.plates = [fp1, fp2]

        wp1 = PlateDefinition(width=self.web_plate_length, height=web_h, thickness=self.web_plate_thickness, material='A36', name='WEB_SPLICE_PLATE_1')
        wp2 = PlateDefinition(width=self.web_plate_length, height=web_h, thickness=self.web_plate_thickness, material='A36', name='WEB_SPLICE_PLATE_2')
        self.plates.extend([wp1, wp2])

        filler_plates = []
        if self.has_filler_plates and self.flange_filler_thickness > 0:
            fill1 = PlateDefinition(width=flange_w, height=self.flange_plate_length / 2.0, thickness=self.flange_filler_thickness, material='A36', name='FLANGE_FILLER_PLATE_1')
            fill2 = PlateDefinition(width=flange_w, height=self.flange_plate_length / 2.0, thickness=self.flange_filler_thickness, material='A36', name='FLANGE_FILLER_PLATE_2')
            self.plates.extend([fill1, fill2])
            filler_plates.extend([fill1, fill2])

        bp_flange = BoltPattern(bolt_diameter=self.bolt_diameter, bolt_grade=self.bolt_grade, rows=self.bolt_rows_flange, columns=self.bolt_cols_flange, gauge=flange_w * 0.5, pitch=75.0)
        bp_web = BoltPattern(bolt_diameter=self.bolt_diameter, bolt_grade=self.bolt_grade, rows=self.bolt_rows_web, columns=self.bolt_cols_web, gauge=75.0, pitch=75.0)
        self.bolt_patterns = [bp_flange, bp_web]

        return {
            'plates': self.plates,
            'flange_plates': [fp1, fp2],
            'web_plates': [wp1, wp2],
            'filler_plates': filler_plates,
            'bolts': self.bolt_patterns,
            'erection_gap': self.erection_gap,
            'has_fillers': self.has_filler_plates
        }


class HaunchConnection(Connection):
    """
    Tekla Structures Component 40 (Beam to Column Haunch) & Component 106 (Apex Haunch).
    Tapered bottom flange + triangular web haunch plate welded beneath the rafter/beam,
    connected to column flange via extended moment endplate with tension & shear bolt groups.
    """
    def __init__(
        self,
        beam_depth: float = 400.0,
        beam_bf: float = 180.0,
        beam_tf: float = 13.5,
        beam_tw: float = 8.5,
        haunch_length: float = 1200.0,
        haunch_depth: float = 350.0,
        haunch_flange_tf: float = 16.0,
        haunch_flange_bf: float = 180.0,
        haunch_web_tw: float = 10.0,
        endplate_thickness: float = 25.0,
        endplate_width: float = 220.0,
        bolt_diameter: float = 24.0,
        bolt_rows: int = 4,
        bolt_pitch: float = 90.0,
        bolt_gauge: float = 120.0,
    ):
        super().__init__('HAUNCH_40')
        self.beam_depth = beam_depth
        self.beam_bf = beam_bf
        self.beam_tf = beam_tf
        self.beam_tw = beam_tw
        self.haunch_length = haunch_length
        self.haunch_depth = haunch_depth
        self.haunch_flange_tf = haunch_flange_tf
        self.haunch_flange_bf = haunch_flange_bf
        self.haunch_web_tw = haunch_web_tw
        self.endplate_thickness = endplate_thickness
        self.endplate_width = endplate_width
        self.bolt_diameter = bolt_diameter
        self.bolt_rows = bolt_rows
        self.bolt_pitch = bolt_pitch
        self.bolt_gauge = bolt_gauge
        self.build()

    def build(self) -> Dict[str, Any]:
        self.plates = []
        total_depth = self.beam_depth + self.haunch_depth + 100.0
        ep = PlateDefinition(
            thickness=self.endplate_thickness,
            width=self.endplate_width,
            height=total_depth,
            material="A36",
            name="EXTENDED_HAUNCH_ENDPLATE"
        )
        self.plates.append(ep)

        hypot_len = math.hypot(self.haunch_length, self.haunch_depth)
        h_flg = PlateDefinition(
            thickness=self.haunch_flange_tf,
            width=self.haunch_flange_bf,
            height=hypot_len,
            material="A36",
            name="HAUNCH_BOTTOM_FLANGE"
        )
        self.plates.append(h_flg)

        h_web = PlateDefinition(
            thickness=self.haunch_web_tw,
            width=self.haunch_length,
            height=self.haunch_depth,
            material="A36",
            name="HAUNCH_TRIANGULAR_WEB"
        )
        self.plates.append(h_web)

        bp = BoltPattern(
            bolt_diameter=self.bolt_diameter,
            pitch=self.bolt_pitch,
            gauge=self.bolt_gauge,
            rows=self.bolt_rows,
            columns=2,
            edge_distance=40.0
        )
        self.bolt_patterns = [bp]
        return {
            'plates': self.plates,
            'bolts': self.bolt_patterns,
            'haunch_length': self.haunch_length,
            'haunch_depth': self.haunch_depth,
        }


class HeavyBasePlateConnection(Connection):
    """
    Tekla Structures Component 1004 (Base plate) & Component 1047 (Stiffened Base Plate).
    Includes base plate, cementitious non-shrink grout pad, hooked anchor rods (Type J / L)
    or bearing plate washers, top clamping/lock nuts, leveling nuts beneath base plate,
    and optional center shear key/lug.
    """
    def __init__(
        self,
        column_depth: float = 350.0,
        column_bf: float = 350.0,
        plate_width: float = 500.0,
        plate_length: float = 500.0,
        plate_thickness: float = 30.0,
        grout_thickness: float = 50.0,
        anchor_rod_diameter: float = 30.0,
        anchor_embedment_length: float = 600.0,
        anchor_rows: int = 2,
        anchor_cols: int = 2,
        anchor_pitch: float = 340.0,
        anchor_gauge: float = 340.0,
        anchor_type: str = "HOOKED",  # HOOKED (Type J) or BEARING_PLATE
        has_leveling_nuts: bool = True,
        has_shear_lug: bool = True,
        shear_lug_depth: float = 100.0,
        shear_lug_thickness: float = 25.0,
        shear_lug_width: float = 150.0,
        material: str = "A36",
    ):
        super().__init__('BASEPLATE_1004')
        self.column_depth = column_depth
        self.column_bf = column_bf
        self.plate_width = plate_width
        self.plate_length = plate_length
        self.plate_thickness = plate_thickness
        self.grout_thickness = grout_thickness
        self.anchor_rod_diameter = anchor_rod_diameter
        self.anchor_embedment_length = anchor_embedment_length
        self.anchor_rows = anchor_rows
        self.anchor_cols = anchor_cols
        self.anchor_pitch = anchor_pitch
        self.anchor_gauge = anchor_gauge
        self.anchor_type = anchor_type
        self.has_leveling_nuts = has_leveling_nuts
        self.has_shear_lug = has_shear_lug
        self.shear_lug_depth = shear_lug_depth
        self.shear_lug_thickness = shear_lug_thickness
        self.shear_lug_width = shear_lug_width
        self.material = material
        self.build()

    def build(self) -> Dict[str, Any]:
        self.plates = []
        # 1. Base Plate
        bp = PlateDefinition(
            thickness=self.plate_thickness,
            width=self.plate_width,
            height=self.plate_length,
            material=self.material,
            name="COLUMN_BASE_PLATE"
        )
        self.plates.append(bp)

        # 2. Shear Lug if enabled
        if self.has_shear_lug:
            lug = PlateDefinition(
                thickness=self.shear_lug_thickness,
                width=self.shear_lug_width,
                height=self.shear_lug_depth,
                material=self.material,
                name="SHEAR_LUG"
            )
            self.plates.append(lug)

        # 3. Anchor Rod Pattern
        ap = BoltPattern(
            bolt_diameter=self.anchor_rod_diameter,
            pitch=self.anchor_pitch,
            gauge=self.anchor_gauge,
            rows=self.anchor_rows,
            columns=self.anchor_cols,
            edge_distance=(self.plate_width - self.anchor_gauge) / 2.0
        )
        self.bolt_patterns = [ap]

        return {
            'plates': self.plates,
            'bolts': self.bolt_patterns,
            'grout_thickness': self.grout_thickness,
            'anchor_embedment': self.anchor_embedment_length,
            'has_shear_lug': self.has_shear_lug,
            'has_leveling_nuts': self.has_leveling_nuts,
        }


class ApexHaunchConnection(Connection):
    """
    Tekla Structures Component 106 (Rafter Apex Haunch).
    Connects two sloping rafters meeting at the apex ridge of a portal frame.
    Generates bolted apex endplates, tapered haunch bottom flange plates,
    triangular haunch web plates (single or symmetrical), ridge cap plate,
    and apex tension/shear bolt rows.
    """
    def __init__(
        self,
        rafter_depth: float = 400.0,
        rafter_bf: float = 180.0,
        rafter_tf: float = 13.5,
        rafter_tw: float = 8.5,
        roof_pitch_deg: float = 10.0,
        haunch_length: float = 1200.0,
        haunch_depth: float = 350.0,
        haunch_flange_tf: float = 15.0,
        haunch_flange_bf: float = 180.0,
        haunch_web_tw: float = 10.0,
        endplate_thickness: float = 25.0,
        endplate_width: float = 220.0,
        bolt_diameter: float = 24.0,
        bolt_rows: int = 4,
        bolt_pitch: float = 90.0,
        bolt_gauge: float = 120.0,
        is_symmetrical: bool = True,
        has_cap_plate: bool = True,
        cap_plate_thickness: float = 10.0,
        material: str = "A36",
    ):
        super().__init__('APEX_HAUNCH_106')
        self.rafter_depth = rafter_depth
        self.rafter_bf = rafter_bf
        self.rafter_tf = rafter_tf
        self.rafter_tw = rafter_tw
        self.roof_pitch_deg = roof_pitch_deg
        self.haunch_length = haunch_length
        self.haunch_depth = haunch_depth
        self.haunch_flange_tf = haunch_flange_tf
        self.haunch_flange_bf = haunch_flange_bf
        self.haunch_web_tw = haunch_web_tw
        self.endplate_thickness = endplate_thickness
        self.endplate_width = endplate_width
        self.bolt_diameter = bolt_diameter
        self.bolt_rows = bolt_rows
        self.bolt_pitch = bolt_pitch
        self.bolt_gauge = bolt_gauge
        self.is_symmetrical = is_symmetrical
        self.has_cap_plate = has_cap_plate
        self.cap_plate_thickness = cap_plate_thickness
        self.material = material
        self.build()

    def build(self) -> Dict[str, Any]:
        self.plates = []
        total_depth = self.rafter_depth + self.haunch_depth + 80.0

        # 1. Apex Endplates (Left & Right)
        ep1 = PlateDefinition(
            thickness=self.endplate_thickness,
            width=self.endplate_width,
            height=total_depth,
            material=self.material,
            name="APEX_ENDPLATE_RAFTER1"
        )
        ep2 = PlateDefinition(
            thickness=self.endplate_thickness,
            width=self.endplate_width,
            height=total_depth,
            material=self.material,
            name="APEX_ENDPLATE_RAFTER2"
        )
        self.plates.extend([ep1, ep2])

        # 2. Haunch Flange Plates
        hypot_len = math.hypot(self.haunch_length, self.haunch_depth)
        h_flg1 = PlateDefinition(
            thickness=self.haunch_flange_tf,
            width=self.haunch_flange_bf,
            height=hypot_len,
            material=self.material,
            name="APEX_HAUNCH_FLANGE_1"
        )
        self.plates.append(h_flg1)

        # 3. Haunch Web Plate
        h_web1 = PlateDefinition(
            thickness=self.haunch_web_tw,
            width=self.haunch_length,
            height=self.haunch_depth,
            material=self.material,
            name="APEX_HAUNCH_WEB_1"
        )
        self.plates.append(h_web1)

        if self.is_symmetrical:
            h_flg2 = PlateDefinition(
                thickness=self.haunch_flange_tf,
                width=self.haunch_flange_bf,
                height=hypot_len,
                material=self.material,
                name="APEX_HAUNCH_FLANGE_2"
            )
            h_web2 = PlateDefinition(
                thickness=self.haunch_web_tw,
                width=self.haunch_length,
                height=self.haunch_depth,
                material=self.material,
                name="APEX_HAUNCH_WEB_2"
            )
            self.plates.extend([h_flg2, h_web2])

        # 4. Optional Ridge Cap Plate
        if self.has_cap_plate:
            cap = PlateDefinition(
                thickness=self.cap_plate_thickness,
                width=self.endplate_width,
                height=self.rafter_bf,
                material=self.material,
                name="APEX_RIDGE_CAP_PLATE"
            )
            self.plates.append(cap)

        # 5. Apex Tension/Shear Bolt Pattern
        bp = BoltPattern(
            bolt_diameter=self.bolt_diameter,
            pitch=self.bolt_pitch,
            gauge=self.bolt_gauge,
            rows=self.bolt_rows,
            columns=2,
            edge_distance=45.0
        )
        self.bolt_patterns = [bp]

        return {
            'plates': self.plates,
            'bolts': self.bolt_patterns,
            'haunch_length': self.haunch_length,
            'haunch_depth': self.haunch_depth,
            'is_symmetrical': self.is_symmetrical,
            'roof_pitch_deg': self.roof_pitch_deg,
        }


class MultiBraceGussetConnection(Connection):
    """
    Tekla Structures Component 20 (Tube Gusset) / Component 22.
    Connects two diagonal bracing members to a supporting horizontal beam or column.
    Generates a central trapezoidal/rectangular gusset plate, dual independent
    fastener patterns for Brace 1 and Brace 2 along their inclination axes,
    and shop welds to the supporting member flange.
    """
    def __init__(
        self,
        gusset_thickness: float = 16.0,
        gusset_width: float = 650.0,
        gusset_height: float = 450.0,
        chamfer_size: float = 60.0,
        brace1_angle_deg: float = 45.0,
        brace2_angle_deg: float = 135.0,
        brace1_bolt_dia: float = 20.0,
        brace1_bolt_rows: int = 3,
        brace1_bolt_pitch: float = 75.0,
        brace2_bolt_dia: float = 20.0,
        brace2_bolt_rows: int = 3,
        brace2_bolt_pitch: float = 75.0,
        weld_size: float = 8.0,
        material: str = "A36",
    ):
        super().__init__('MULTI_BRACE_20')
        self.gusset_thickness = gusset_thickness
        self.gusset_width = gusset_width
        self.gusset_height = gusset_height
        self.chamfer_size = chamfer_size
        self.brace1_angle_deg = brace1_angle_deg
        self.brace2_angle_deg = brace2_angle_deg
        self.brace1_bolt_dia = brace1_bolt_dia
        self.brace1_bolt_rows = brace1_bolt_rows
        self.brace1_bolt_pitch = brace1_bolt_pitch
        self.brace2_bolt_dia = brace2_bolt_dia
        self.brace2_bolt_rows = brace2_bolt_rows
        self.brace2_bolt_pitch = brace2_bolt_pitch
        self.weld_size = weld_size
        self.material = material
        self.build()

    def build(self) -> Dict[str, Any]:
        self.plates = []
        gp = PlateDefinition(
            thickness=self.gusset_thickness,
            width=self.gusset_width,
            height=self.gusset_height,
            material=self.material,
            name="MULTI_BRACE_GUSSET_PLATE"
        )
        self.plates.append(gp)

        bp1 = BoltPattern(
            bolt_diameter=self.brace1_bolt_dia,
            pitch=self.brace1_bolt_pitch,
            gauge=0.0,
            rows=self.brace1_bolt_rows,
            columns=1,
            edge_distance=40.0
        )
        bp2 = BoltPattern(
            bolt_diameter=self.brace2_bolt_dia,
            pitch=self.brace2_bolt_pitch,
            gauge=0.0,
            rows=self.brace2_bolt_rows,
            columns=1,
            edge_distance=40.0
        )
        self.bolt_patterns = [bp1, bp2]

        return {
            'plates': self.plates,
            'bolts': self.bolt_patterns,
            'gusset_width': self.gusset_width,
            'gusset_height': self.gusset_height,
            'brace1_angle_deg': self.brace1_angle_deg,
            'brace2_angle_deg': self.brace2_angle_deg,
            'weld_size': self.weld_size,
        }


class CraneRailConnection(Connection):
    """
    Tekla Structures Component 7 (Crane rails with clips) / Component 28.
    Generates crane rail on top of runway girder, paired adjustable clips at pitch,
    continuous elastomeric sole pad, and optional top flange surge channel.
    """
    def __init__(
        self,
        rail_profile: str = "A75",
        girder_length: float = 6000.0,
        clip_pitch: float = 600.0,
        clip_bolt_dia: float = 20.0,
        pad_thickness: float = 7.0,
        has_surge_channel: bool = True,
        surge_channel_profile: str = "UPN 300",
        material: str = "Grade 900A",
    ):
        super().__init__('CRANE_RAIL_7')
        self.type = 'CRANE_RAIL_7'
        self.rail_profile = rail_profile
        self.girder_length = girder_length
        self.clip_pitch = clip_pitch
        self.clip_bolt_dia = clip_bolt_dia
        self.pad_thickness = pad_thickness
        self.has_surge_channel = has_surge_channel
        self.surge_channel_profile = surge_channel_profile
        self.material = material
        self.build()

    def build(self) -> Dict[str, Any]:
        self.plates = []
        if self.has_surge_channel:
            surge_plate = PlateDefinition(
                thickness=10.0,
                width=300.0,
                height=self.girder_length,
                material="A36",
                name="SURGE_CHANNEL_WEB"
            )
            self.plates.append(surge_plate)

        num_clips = max(2, int(self.girder_length / self.clip_pitch))
        bp = BoltPattern(
            bolt_diameter=self.clip_bolt_dia,
            pitch=self.clip_pitch,
            gauge=220.0,
            rows=num_clips,
            columns=2,
            edge_distance=150.0
        )
        self.bolt_patterns = [bp]

        return {
            'plates': self.plates,
            'bolts': self.bolt_patterns,
            'rail_profile': self.rail_profile,
            'girder_length': self.girder_length,
            'clip_pitch': self.clip_pitch,
            'has_surge_channel': self.has_surge_channel,
        }


class PurlinOverlapConnection(Connection):
    """
    Tekla Structures Component 1 (Purlin connection / Overlap) / Component 75 (Purlin splice).
    Generates rafter support cleat (angle or plate), nested overlapping cold-formed purlin ends,
    sag rod attachments, and web fastener clusters.
    """
    def __init__(
        self,
        purlin_profile: str = "Z200/20",
        overlap_length: float = 900.0,
        span_length: float = 6000.0,
        cleat_profile: str = "L100x75x8",
        cleat_height: float = 170.0,
        bolt_dia: float = 12.0,
        bolt_rows: int = 2,
        bolt_pitch: float = 80.0,
        sag_rods_count: int = 1,
        material: str = "S350GD",
    ):
        super().__init__('PURLIN_OVERLAP_1')
        self.type = 'PURLIN_OVERLAP_1'
        self.purlin_profile = purlin_profile
        self.overlap_length = overlap_length
        self.span_length = span_length
        self.cleat_profile = cleat_profile
        self.cleat_height = cleat_height
        self.bolt_dia = bolt_dia
        self.bolt_rows = bolt_rows
        self.bolt_pitch = bolt_pitch
        self.sag_rods_count = sag_rods_count
        self.material = material
        self.build()

    def build(self) -> Dict[str, Any]:
        self.plates = []
        cleat = PlateDefinition(
            thickness=8.0,
            width=100.0,
            height=self.cleat_height,
            material="A36",
            name="RAFTER_PURLIN_CLEAT"
        )
        self.plates.append(cleat)

        bp = BoltPattern(
            bolt_diameter=self.bolt_dia,
            pitch=self.bolt_pitch,
            gauge=60.0,
            rows=self.bolt_rows,
            columns=2,
            edge_distance=40.0
        )
        self.bolt_patterns = [bp]

        return {
            'plates': self.plates,
            'bolts': self.bolt_patterns,
            'purlin_profile': self.purlin_profile,
            'overlap_length': self.overlap_length,
            'cleat_profile': self.cleat_profile,
            'sag_rods_count': self.sag_rods_count,
        }


class StairsConnection(Connection):
    """
    Tekla Structures Component S71 (Industrial Straight Staircase) / S82 (Stair Handrails).
    Generates left and right stringer channels/plates, parametric tread plates with bent nosing,
    vertical stanchion posts, top/knee handrails, and toe kick plates.
    """
    def __init__(
        self,
        rise: float = 2600.0,
        run: float = 4000.0,
        width: float = 1000.0,
        stringer_profile: str = "UPN 200",
        tread_type: str = "CHECKERED_PLATE",
        target_rise: float = 175.0,
        has_handrail: bool = True,
        material: str = "S355JR"
    ):
        super().__init__('STAIRS_S71')
        self.type = 'STAIRS_S71'
        self.rise = rise
        self.run = run
        self.width = width
        self.stringer_profile = stringer_profile
        self.tread_type = tread_type
        self.target_rise = target_rise
        self.has_handrail = has_handrail
        self.material = material
        self.build()

    def build(self) -> Dict[str, Any]:
        from core.stairs_handrails import StairGeometrySpec, StairsHandrailsEngine, HandrailSpec
        h_spec = HandrailSpec() if self.has_handrail else None
        spec = StairGeometrySpec(
            start_point=(0.0, 0.0, 0.0),
            end_point=(self.run, 0.0, self.rise),
            width=self.width,
            target_rise=self.target_rise,
            stringer_profile=self.stringer_profile,
            handrail_spec=h_spec,
            material=self.material
        )
        self.result = StairsHandrailsEngine.calculate_stair_run(spec)

        self.plates = []
        # Treads as plates
        for tr in self.result.treads:
            self.plates.append(PlateDefinition(
                thickness=tr["thickness"],
                width=tr["width"],
                height=tr["depth"],
                material=self.material,
                name=f"TREAD_{tr['index']}"
            ))

        return {
            'plates': self.plates,
            'stringers': self.result.stringers,
            'treads': self.result.treads,
            'stanchions': self.result.stanchions,
            'handrails': self.result.handrails,
            'kick_plates': self.result.kick_plates,
            'weight_kg': self.result.total_weight_kg,
            'num_risers': self.result.num_risers,
        }


class CagedLadderConnection(Connection):
    """
    Tekla Structures Component S35 (Caged Industrial Access Ladder).
    Generates vertical flat bar/angle stringers, non-slip rungs, circular safety hoops,
    vertical straps, flared walk-through top exit, and standoff wall brackets.
    """
    def __init__(
        self,
        height: float = 6000.0,
        width: float = 450.0,
        rung_pitch: float = 280.0,
        has_cage: bool = True,
        stringer_profile: str = "PL50x10",
        material: str = "S275JR"
    ):
        super().__init__('CAGED_LADDER_S35')
        self.type = 'CAGED_LADDER_S35'
        self.height = height
        self.width = width
        self.rung_pitch = rung_pitch
        self.has_cage = has_cage
        self.stringer_profile = stringer_profile
        self.material = material
        self.build()

    def build(self) -> Dict[str, Any]:
        from core.caged_ladder import LadderSpec, CageSpec, CagedLadderEngine
        c_spec = CageSpec(enabled=self.has_cage)
        spec = LadderSpec(
            base_point=(0.0, 0.0, 0.0),
            total_height=self.height,
            clear_width=self.width,
            rung_pitch=self.rung_pitch,
            stringer_profile=self.stringer_profile,
            cage_spec=c_spec,
            material=self.material
        )
        self.result = CagedLadderEngine.calculate_ladder(spec)
        self.plates = []

        return {
            'stringers': self.result.stringers,
            'rungs': self.result.rungs,
            'hoops': self.result.hoops,
            'straps': self.result.straps,
            'standoffs': self.result.standoffs,
            'flared_exit': self.result.flared_exit,
            'weight_kg': self.result.total_weight_kg,
            'num_rungs': self.result.num_rungs,
        }


class SandwichWallConnection(Connection):
    """Tekla Structures System Component 57/77 Precast Sandwich Wall Panel."""
    def __init__(
        self,
        length: float = 6000.0,
        height: float = 3200.0,
        inner_thick: float = 180.0,
        insul_thick: float = 120.0,
        outer_thick: float = 80.0,
        panel_mark: str = "SWP-101"
    ):
        super().__init__('SANDWICH_WALL_57')
        self.type = 'SANDWICH_WALL_57'
        self.length = length
        self.height = height
        self.inner_thick = inner_thick
        self.insul_thick = insul_thick
        self.outer_thick = outer_thick
        self.panel_mark = panel_mark
        self.build()

    def build(self) -> Dict[str, Any]:
        from core.sandwich_wall import SandwichWallSpec, SandwichWallEngine
        spec = SandwichWallSpec(
            panel_mark=self.panel_mark,
            length=self.length,
            height=self.height,
            inner_leaf_thickness=self.inner_thick,
            insulation_thickness=self.insul_thick,
            outer_leaf_thickness=self.outer_thick
        )
        self.result = SandwichWallEngine.calculate_panel(spec)
        self.plates = []
        return {
            'total_mass_kg': self.result.total_mass_kg,
            'inner_leaf_mass_kg': self.result.inner_leaf_mass_kg,
            'insulation_mass_kg': self.result.insulation_mass_kg,
            'outer_leaf_mass_kg': self.result.outer_leaf_mass_kg,
            'cog': self.result.cog,
            'anchors': self.result.lifting_anchors,
        }


class HollowcoreConnection(Connection):
    """Tekla Structures System Component 56 Hollowcore Slab Floor Layout."""
    def __init__(
        self,
        bay_length: float = 7200.0,
        bay_width: float = 5400.0,
        bay_name: str = "BAY-1"
    ):
        super().__init__('HOLLOWCORE_SLAB_56')
        self.type = 'HOLLOWCORE_SLAB_56'
        self.bay_length = bay_length
        self.bay_width = bay_width
        self.bay_name = bay_name
        self.build()

    def build(self) -> Dict[str, Any]:
        from core.hollowcore_slab import HollowcoreLayoutSpec, HollowcoreEngine
        spec = HollowcoreLayoutSpec(
            bay_name=self.bay_name,
            bay_length_mm=self.bay_length,
            bay_width_mm=self.bay_width
        )
        self.result = HollowcoreEngine.layout_floor_bay(spec)
        self.plates = []
        return {
            'planks': self.result.planks,
            'total_mass_kg': self.result.total_mass_kg,
            'net_camber_mm': self.result.net_camber_mm,
            'grout_volume_liters': self.result.grout_volume_liters,
        }


class CellularBeamConnection(Connection):
    """Tekla Structures System Component S90 Cellular & Castellated Beam."""
    def __init__(
        self,
        parent_profile: str = "IPE 400",
        expansion_ratio: float = 1.45,
        mark: str = "CB-1"
    ):
        super().__init__('CELLULAR_BEAM_S90')
        self.type = 'CELLULAR_BEAM_S90'
        self.parent_profile = parent_profile
        self.expansion_ratio = expansion_ratio
        self.mark = mark
        self.build()

    def build(self) -> Dict[str, Any]:
        from core.cellular_beam import CellularBeamSpec, CellularBeamEngine
        spec = CellularBeamSpec(
            mark=self.mark,
            parent_profile_name=self.parent_profile,
            expansion_ratio=self.expansion_ratio
        )
        self.result = CellularBeamEngine.calculate_cellular_beam(spec)
        self.plates = []
        return {
            'expanded_depth_mm': self.result.expanded_depth_mm,
            'openings': self.result.openings,
            'capacity_increase_pct': self.result.capacity_increase_pct,
            'stiffness_increase_pct': self.result.stiffness_increase_pct,
            'is_compliant': self.result.is_compliant,
        }


class CornerSnip1060Connection(Connection):
    """Tekla Structures Detail Macro 1060 Corner Chamfers & Weld Clearance Snips."""
    def __init__(
        self,
        cut_type: str = "LINE_CUT",
        dx: float = 35.0,
        dy: float = 35.0,
        radius: float = 35.0,
        corners: Optional[Dict[str, bool]] = None,
        plate_data: Optional[Dict[str, Any]] = None
    ):
        super().__init__('CORNER_SNIP_1060')
        self.type = 'CORNER_SNIP_1060'
        self.cut_type = cut_type
        self.dx = dx
        self.dy = dy
        self.radius = radius
        self.corners = corners or {"top_left": True, "bottom_left": True, "top_right": False, "bottom_right": False}
        self.plate_data = plate_data or {"width": 250.0, "length": 350.0, "thickness": 16.0}
        self.build()

    def build(self) -> Dict[str, Any]:
        w = float(self.plate_data.get("width", 250.0))
        l = float(self.plate_data.get("length", 350.0))
        thk = float(self.plate_data.get("thickness", 16.0))

        # Build polygonal boundary coordinates
        poly: List[Tuple[float, float]] = []
        tl = self.corners.get("top_left", False)
        tr = self.corners.get("top_right", False)
        br = self.corners.get("bottom_right", False)
        bl = self.corners.get("bottom_left", False)

        if tl:
            poly.append((self.dx, 0.0))
        else:
            poly.append((0.0, 0.0))

        if tr:
            poly.append((w - self.dx, 0.0))
            poly.append((w, self.dy))
        else:
            poly.append((w, 0.0))

        if br:
            poly.append((w, l - self.dy))
            poly.append((w - self.dx, l))
        else:
            poly.append((w, l))

        if bl:
            poly.append((self.dx, l))
            poly.append((0.0, l - self.dy))
        else:
            poly.append((0.0, l))

        if tl:
            poly.append((0.0, self.dy))

        self.polygon_vertices = poly
        self.plates = [{
            "id": "stiffener_plate_1060",
            "name": "Stiffener Plate (Macro 1060)",
            "width": w,
            "length": l,
            "thickness": thk,
            "polygon_vertices": poly,
            "cut_type": self.cut_type,
            "dx": self.dx,
            "dy": self.dy,
            "radius": self.radius,
            "corners": self.corners
        }]

        return {
            "macro_number": 1060,
            "cut_type": self.cut_type,
            "polygon_vertices": poly,
            "plates": self.plates
        }


class AnchorBolt1047Connection(Connection):
    """
    Tekla Structures Component 1047 (Anchor bolt group).
    Generates cast-in foundation anchor bolt cages (L-bolts, J-bolts, headed studs, threaded bars),
    top positioning template plates, leveling nuts, and grout clearance pads with EN 1992-4 / ACI 318
    concrete breakout capacity checks.
    """
    def __init__(
        self,
        bolt_type: str = "L_BOLT",
        bolt_diameter: float = 24.0,
        bolt_grade: str = "8.8",
        num_bolts_x: int = 2,
        num_bolts_y: int = 2,
        spacing_x: float = 200.0,
        spacing_y: float = 300.0,
        embedment_depth: float = 450.0,
        hook_length: float = 100.0,
        projection: float = 120.0,
        grout_thickness: float = 30.0,
        has_template: bool = True,
        template_type: str = "STEEL",
        template_thickness: float = 8.0,
        fck_concrete: float = 30.0
    ):
        super().__init__('ANCHOR_BOLT_1047')
        self.type = 'ANCHOR_BOLT_1047'
        self.bolt_type = bolt_type
        self.bolt_diameter = bolt_diameter
        self.bolt_grade = bolt_grade
        self.num_bolts_x = max(1, num_bolts_x)
        self.num_bolts_y = max(1, num_bolts_y)
        self.spacing_x = spacing_x
        self.spacing_y = spacing_y
        self.embedment_depth = embedment_depth
        self.hook_length = hook_length
        self.projection = projection
        self.grout_thickness = grout_thickness
        self.has_template = has_template
        self.template_type = template_type
        self.template_thickness = template_thickness
        self.fck_concrete = fck_concrete
        self.build()

    def build(self) -> Dict[str, Any]:
        d = self.bolt_diameter
        nx = self.num_bolts_x
        ny = self.num_bolts_y
        sx = self.spacing_x
        sy = self.spacing_y
        hef = self.embedment_depth
        proj = self.projection
        tg = self.grout_thickness

        # Calculate bolt grid X and Y coordinates centered at 0
        total_span_x = (nx - 1) * sx
        total_span_y = (ny - 1) * sy
        start_x = -total_span_x / 2.0
        start_y = -total_span_y / 2.0

        bolts: List[Dict[str, Any]] = []
        idx = 1
        for ix in range(nx):
            bx = start_x + ix * sx
            for iy in range(ny):
                by = start_y + iy * sy

                # Hook orientation (pointing outwards from cage center)
                hook_dir_x = 1.0 if bx >= 0 else -1.0
                hook_dir_y = 0.0

                bolts.append({
                    "id": f"ANCHOR_{idx}",
                    "index": idx,
                    "x": round(bx, 2),
                    "y": round(by, 2),
                    "top_z": round(proj, 2),
                    "bottom_z": round(-(tg + hef), 2),
                    "diameter": d,
                    "type": self.bolt_type,
                    "hook_length": self.hook_length if "BOLT" in self.bolt_type else 0.0,
                    "hook_vector": (hook_dir_x, hook_dir_y, 0.0),
                    "leveling_nut_z": round(-tg / 2.0, 2),
                    "top_nut_z": round(proj - 25.0, 2),
                })
                idx += 1

        self.bolts_data = bolts

        # Template Plate
        self.plates = []
        tw = total_span_x + 120.0
        tl = total_span_y + 120.0
        if self.has_template:
            template_plate = {
                "id": "TEMPLATE_PLATE_1047",
                "name": f"Anchor Positioning Template ({self.template_type})",
                "width": round(tw, 2),
                "length": round(tl, 2),
                "thickness": self.template_thickness,
                "z": round(-tg, 2),
                "hole_diameter": round(d + 4.0, 1),
                "hole_positions": [(b["x"], b["y"]) for b in bolts],
                "tie_wire_holes": [
                    (-tw / 2.0 + 15.0, -tl / 2.0 + 15.0),
                    (tw / 2.0 - 15.0, -tl / 2.0 + 15.0),
                    (tw / 2.0 - 15.0, tl / 2.0 - 15.0),
                    (-tw / 2.0 + 15.0, tl / 2.0 - 15.0)
                ]
            }
            self.plates.append(template_plate)

        # Capacity Calculations (EN 1992-4 / ACI 318)
        # Ultimate bolt tensile strength
        f_ub = 800.0 if "8.8" in self.bolt_grade else 400.0
        # Bolt tensile stress area As
        as_mm2 = 0.78 * (math.pi * d**2 / 4.0)
        # Steel tensile resistance NRd,s per bolt (kN)
        n_rd_s_per_bolt = (as_mm2 * f_ub / 1.25) / 1000.0
        n_rd_s_total = round(n_rd_s_per_bolt * len(bolts), 1)

        # Concrete cone breakout resistance NRd,c (kN)
        # k_cr = 8.9 (cracked concrete)
        n_rd_c_total = round((8.9 * math.sqrt(self.fck_concrete) * (hef**1.5) / 1.5) / 1000.0, 1)

        # Effective design tension resistance
        n_rd = min(n_rd_s_total, n_rd_c_total)

        # Steel weight (approx 7850 kg/m3)
        bolt_rod_len = proj + tg + hef + (self.hook_length if "BOLT" in self.bolt_type else 0.0)
        vol_rod_m3 = len(bolts) * (math.pi * (d / 2000.0)**2 * (bolt_rod_len / 1000.0))
        vol_plt_m3 = (tw * tl * self.template_thickness * 1e-9) if self.has_template else 0.0
        total_wt = round((vol_rod_m3 + vol_plt_m3) * 7850.0 + len(bolts) * 0.4, 2)  # + nuts/washers

        self.capacity_report = {
            "num_bolts": len(bolts),
            "steel_tension_kn": n_rd_s_total,
            "concrete_breakout_kn": n_rd_c_total,
            "design_tension_kn": n_rd,
            "total_weight_kg": total_wt
        }

        return {
            "macro_number": 1047,
            "bolts": self.bolts_data,
            "plates": self.plates,
            "capacity": self.capacity_report
        }


class SagRod74Connection(Connection):
    """
    Tekla Structures Component 74 (Sag Rods & Anti-Sag Purlin Bracing System).
    Generates anti-sag threaded rods connecting cold-formed Z/C purlin webs,
    ridge apex diagonal ties, fly bracings, and eaves strut anchorage.
    """
    def __init__(
        self,
        rod_diameter: float = 16.0,
        rod_pattern: str = "ONE_ROW",    # "ONE_ROW" (mid-span), "TWO_ROWS" (third points), "THREE_ROWS"
        bay_length: float = 6000.0,      # Span between portal frames / rafters (mm)
        purlin_spacing: float = 1400.0,  # Spacing between purlin lines along roof slope (mm)
        num_purlin_lines: int = 4,       # Number of purlins per roof slope
        has_apex_tie: bool = True,       # Diagonal cross-tie at roof apex
        has_fly_bracing: bool = True,    # Fly brace angle from purlin to rafter bottom flange
        has_eaves_strut: bool = True,    # Tension anchorage into eaves beam
        purlin_profile: str = "Z200x2.0",
        fly_brace_profile: str = "L50x50x5"
    ):
        super().__init__('SAG_ROD_74')
        self.type = 'SAG_ROD_74'
        self.rod_diameter = rod_diameter
        self.rod_pattern = rod_pattern
        self.bay_length = bay_length
        self.purlin_spacing = purlin_spacing
        self.num_purlin_lines = max(2, num_purlin_lines)
        self.has_apex_tie = has_apex_tie
        self.has_fly_bracing = has_fly_bracing
        self.has_eaves_strut = has_eaves_strut
        self.purlin_profile = purlin_profile
        self.fly_brace_profile = fly_brace_profile
        self.build()

    def build(self) -> Dict[str, Any]:
        l_bay = self.bay_length
        s_p = self.purlin_spacing
        n_p = self.num_purlin_lines
        d_rod = self.rod_diameter

        # Determine longitudinal X stations for sag rod lines along the bay
        if self.rod_pattern == "THREE_ROWS":
            x_stations = [l_bay * 0.25, l_bay * 0.50, l_bay * 0.75]
        elif self.rod_pattern == "TWO_ROWS":
            x_stations = [l_bay / 3.0, 2.0 * l_bay / 3.0]
        else:  # "ONE_ROW" default midspan
            x_stations = [l_bay * 0.50]

        sag_rods: List[Dict[str, Any]] = []
        rod_idx = 1

        # Generate inter-purlin sag rods
        for line_x in x_stations:
            for p_idx in range(n_p - 1):
                y_start = p_idx * s_p
                y_end = (p_idx + 1) * s_p
                sag_rods.append({
                    "id": f"ROD_{rod_idx}",
                    "index": rod_idx,
                    "x": round(line_x, 1),
                    "start_y": round(y_start, 1),
                    "end_y": round(y_end, 1),
                    "length": round(s_p, 1),
                    "diameter": d_rod,
                    "type": "SAG_ROD",
                    "nut_count": 4  # 2 nuts + 2 washers per purlin web pass-through
                })
                rod_idx += 1

        # Apex Diagonal Cross-Ties (at topmost purlin across ridge)
        apex_ties: List[Dict[str, Any]] = []
        if self.has_apex_tie:
            top_y = (n_p - 1) * s_p
            for line_x in x_stations:
                apex_ties.append({
                    "id": f"APEX_TIE_{line_x:.0f}_A",
                    "start_pt": (line_x - 300.0, top_y, 100.0),
                    "end_pt": (line_x + 300.0, top_y + 400.0, 150.0),
                    "diameter": d_rod,
                    "type": "APEX_DIAGONAL"
                })
                apex_ties.append({
                    "id": f"APEX_TIE_{line_x:.0f}_B",
                    "start_pt": (line_x + 300.0, top_y, 100.0),
                    "end_pt": (line_x - 300.0, top_y + 400.0, 150.0),
                    "diameter": d_rod,
                    "type": "APEX_DIAGONAL"
                })

        # Fly Bracing (angle struts stabilizing purlin bottom flanges)
        fly_braces: List[Dict[str, Any]] = []
        if self.has_fly_bracing:
            # Place fly braces at alternate purlins on rafter lines (X = 0 and X = l_bay)
            for fb_x in (0.0, l_bay):
                for p_idx in range(1, n_p, 2):
                    py = p_idx * s_p
                    fly_braces.append({
                        "id": f"FLY_BRACE_{fb_x:.0f}_P{p_idx}",
                        "x": fb_x,
                        "purlin_y": py,
                        "profile": self.fly_brace_profile,
                        "length": 650.0,
                        "angle_deg": 45.0,
                        "bolts": 2
                    })

        # Calculate Total Steel Weight
        total_rod_len = sum(r["length"] for r in sag_rods) + len(apex_ties) * 800.0
        rod_wt = total_rod_len * (math.pi * (d_rod / 2000.0)**2) * 7850.0
        fb_wt = len(fly_braces) * (0.65 * 3.77)  # L50x50x5 is 3.77 kg/m
        hardware_wt = len(sag_rods) * 4 * 0.12  # nuts & beveled washers
        total_system_wt = round(rod_wt + fb_wt + hardware_wt, 2)

        self.sag_rods = sag_rods
        self.apex_ties = apex_ties
        self.fly_braces = fly_braces
        self.total_weight_kg = total_system_wt

        return {
            "macro_number": 74,
            "sag_rods": self.sag_rods,
            "apex_ties": self.apex_ties,
            "fly_braces": self.fly_braces,
            "num_rod_lines": len(x_stations),
            "total_rods": len(self.sag_rods),
            "total_weight_kg": self.total_weight_kg
        }


class LiftingAnchor80Connection(Connection):
    """
    Tekla Structures Component 80 (Lifting anchors).
    Generates precast concrete lifting anchor inserts (spherical head anchors, spread anchors,
    threaded sockets), hemispherical rubber recess void formers, hairpin supplementary rebar,
    and calculates lifting rigging forces per CEN/TR 15728 & ACI 318.
    """
    def __init__(
        self,
        anchor_type: str = "SPHERICAL_HEAD",
        load_class_ton: float = 2.5,
        anchor_length_mm: float = 170.0,
        num_anchors: int = 4,
        element_weight_ton: float = 6.0,
        element_length_mm: float = 6000.0,
        element_width_mm: float = 1200.0,
        element_height_mm: float = 300.0,
        sling_angle_deg: float = 30.0,
        dynamic_factor: float = 1.3,
        formwork_suction_kpa: float = 1.5,
        concrete_strength_fck: float = 35.0,
        has_recess_former: bool = True,
        has_hairpin_reinforcement: bool = True,
        edge_distance_mm: float = 150.0,
        element_id: str = "PANEL-1",
        element_type: str = "WALL",
        element_thickness_mm: Optional[float] = None,
        load_capacity_kn: Optional[float] = None,
        suction_factor: Optional[float] = None,
        concrete_fck_demould_mpa: Optional[float] = None,
        **kwargs
    ):
        super().__init__('LIFTING_ANCHOR_80')
        self.type = 'LIFTING_ANCHOR_80'
        self.element_id = element_id
        self.element_type = element_type
        self.anchor_type = anchor_type
        if load_capacity_kn is not None:
            self.load_class_ton = load_capacity_kn / 9.81
        else:
            self.load_class_ton = load_class_ton

        self.anchor_length_mm = anchor_length_mm
        self.num_anchors = max(2, min(8, num_anchors))
        self.element_length_mm = element_length_mm
        self.element_width_mm = element_width_mm
        if element_thickness_mm is not None:
            self.element_height_mm = element_thickness_mm
        else:
            self.element_height_mm = element_height_mm
        self.element_thickness_mm = self.element_height_mm

        # Estimate element weight from volume if using default 6.0t
        vol_m3 = (self.element_length_mm / 1000.0) * (self.element_width_mm / 1000.0) * (self.element_height_mm / 1000.0)
        calc_weight = vol_m3 * 2.5
        if element_weight_ton == 6.0 and abs(calc_weight - 6.0) > 0.5:
            self.element_weight_ton = round(calc_weight, 2)
        else:
            self.element_weight_ton = element_weight_ton

        self.sling_angle_deg = sling_angle_deg
        self.dynamic_factor = dynamic_factor
        if suction_factor is not None:
            self.formwork_suction_kpa = suction_factor
        else:
            self.formwork_suction_kpa = formwork_suction_kpa

        if concrete_fck_demould_mpa is not None:
            self.concrete_strength_fck = concrete_fck_demould_mpa
        else:
            self.concrete_strength_fck = concrete_strength_fck

        self.has_recess_former = has_recess_former
        self.has_hairpin_reinforcement = has_hairpin_reinforcement
        self.edge_distance_mm = edge_distance_mm
        self.build()

    @property
    def hairpin_rebars(self) -> List[Dict[str, Any]]:
        return self.hairpins

    @property
    def total_mass_tonnes(self) -> float:
        return self.element_weight_ton

    @property
    def total_demould_force_kn(self) -> float:
        return self.rigging_analysis.get("factored_lift_kn", self.element_weight_ton * 9.81 * self.dynamic_factor)

    @property
    def design_tension_per_anchor_kn(self) -> float:
        return self.rigging_analysis.get("anchor_pull_kn", 0.0)

    @property
    def is_capacity_adequate(self) -> bool:
        return self.rigging_analysis.get("is_safe", True)

    @property
    def concrete_breakout_kn(self) -> float:
        return self.rigging_analysis.get("cone_breakout_kn", 0.0)

    @property
    def crane_hook_pos(self) -> Tuple[float, float, float]:
        l_half = self.element_length_mm * 0.5
        tan_b = max(0.1, math.tan(math.radians(max(10.0, self.sling_angle_deg))))
        hook_z = l_half / tan_b
        return (0.0, 0.0, max(3200.0, hook_z))

    def build(self) -> Dict[str, Any]:
        l = self.element_length_mm
        w = self.element_width_mm
        h = self.element_height_mm
        n = self.num_anchors
        beta_rad = math.radians(self.sling_angle_deg)
        hef = min(self.anchor_length_mm, h - 30.0)

        # Rigging Force Calculations (CEN/TR 15728)
        contact_area_m2 = (l * w) * 1e-6
        suction_force_kn = contact_area_m2 * self.formwork_suction_kpa
        self_weight_kn = self.element_weight_ton * 9.81
        total_lift_kn = self_weight_kn + suction_force_kn
        factored_lift_kn = total_lift_kn * self.dynamic_factor

        cos_beta = max(0.2, math.cos(beta_rad))
        anchor_pull_kn = factored_lift_kn / (float(n) * cos_beta)

        # Steel tensile rating (nominal load rating * 9.81 * 2.5 safety factor)
        steel_capacity_kn = self.load_class_ton * 9.81 * 2.5

        # Concrete cone breakout resistance NRd,c (kN) per CEN/TR 15728
        k_cr = 8.5
        cone_breakout_kn = (k_cr * math.sqrt(self.concrete_strength_fck) * (hef**1.5)) / 1000.0

        # Edge blowout resistance if close to element edges
        c1 = max(50.0, self.edge_distance_mm)
        edge_blowout_kn = (0.6 * math.sqrt(self.concrete_strength_fck) * (c1**1.5)) / 100.0

        if self.has_hairpin_reinforcement:
            # Hairpin reinforcement transfers tensile/shear load directly into concrete core
            rebar_as = 2.0 * math.pi * (6.0**2) # 2 legs of 12mm rebar ~ 226 mm2
            hairpin_capacity_kn = (rebar_as * 435.0) / 1000.0 # ~ 98.3 kN
            design_resistance_kn = min(steel_capacity_kn, max(cone_breakout_kn, hairpin_capacity_kn))
        else:
            design_resistance_kn = min(steel_capacity_kn, cone_breakout_kn, edge_blowout_kn)

        safety_factor = round(design_resistance_kn / max(0.1, anchor_pull_kn), 2)

        # Anchor layout positions
        anchors: List[Dict[str, Any]] = []
        recess_formers: List[Dict[str, Any]] = []
        hairpins: List[Dict[str, Any]] = []

        if n == 2:
            # 2-point lift at quarter points along length
            x_coords = [-l * 0.25, l * 0.25]
            y_coords = [0.0, 0.0]
        else:
            # 4-point lift
            setback_x = min(l * 0.2, 1000.0)
            setback_y = min(w * 0.25, self.edge_distance_mm)
            x_coords = [-l / 2.0 + setback_x, l / 2.0 - setback_x, -l / 2.0 + setback_x, l / 2.0 - setback_x]
            y_coords = [-w / 2.0 + setback_y, -w / 2.0 + setback_y, w / 2.0 - setback_y, w / 2.0 - setback_y]

        recess_dia = 74.0 if self.load_class_ton <= 2.5 else (104.0 if self.load_class_ton <= 5.0 else 135.0)

        for idx, (ax, ay) in enumerate(zip(x_coords, y_coords), start=1):
            anchors.append({
                "id": f"LIFT_ANCHOR_{idx}",
                "index": idx,
                "x": round(ax, 1),
                "y": round(ay, 1),
                "z": 0.0,  # Top concrete surface
                "length": self.anchor_length_mm,
                "embedment": hef,
                "load_class_ton": self.load_class_ton,
                "type": self.anchor_type,
                "shaft_diameter": 16.0 if self.load_class_ton <= 2.5 else 24.0
            })

            if self.has_recess_former:
                recess_formers.append({
                    "id": f"RECESS_FORMER_{idx}",
                    "x": round(ax, 1),
                    "y": round(ay, 1),
                    "diameter": recess_dia,
                    "depth": recess_dia / 2.0
                })

            if self.has_hairpin_reinforcement:
                hairpins.append({
                    "id": f"HAIRPIN_{idx}",
                    "x": round(ax, 1),
                    "y": round(ay, 1),
                    "rebar_dia": 12.0,
                    "leg_length": 450.0,
                    "width": 120.0
                })

        # Total insert steel weight
        anchor_wt = len(anchors) * (self.load_class_ton * 0.6)  # approx 1.5 kg for 2.5t
        hairpin_wt = len(hairpins) * 1.8 if self.has_hairpin_reinforcement else 0.0
        total_wt = round(anchor_wt + hairpin_wt, 2)

        self.anchors = anchors
        self.recess_formers = recess_formers
        self.hairpins = hairpins
        self.rigging_analysis = {
            "num_anchors": n,
            "anchor_pull_kn": round(anchor_pull_kn, 1),
            "factored_lift_kn": round(factored_lift_kn, 1),
            "steel_capacity_kn": round(steel_capacity_kn, 1),
            "cone_breakout_kn": round(cone_breakout_kn, 1),
            "edge_blowout_kn": round(edge_blowout_kn, 1),
            "design_resistance_kn": round(design_resistance_kn, 1),
            "safety_factor": safety_factor,
            "is_safe": safety_factor >= 1.5,
            "total_weight_kg": total_wt
        }

        return {
            "macro_number": 80,
            "anchors": self.anchors,
            "recess_formers": self.recess_formers,
            "hairpins": self.hairpins,
            "rigging": self.rigging_analysis
        }


class AnchorChannel126Connection(Connection):
    """
    Tekla Structures Component 126: Cast-In Anchor Channels & T-Head Bolts (Halfen HTA / HZA).
    Embeds cold-formed/hot-rolled C-channels with welded studs or I-anchors into concrete.
    Calculates EN 1992-4 Annex G lip flexure, stud tension/shear, concrete cone breakout,
    and edge blowout resistance.
    """

    CHANNEL_CATALOG: Dict[str, Dict[str, float]] = {
        "HTA 28/15": {"width": 28.0, "height": 15.25, "thickness": 2.25, "slot_width": 12.0, "lip_depth": 4.5, "NRd_lip": 9.0, "VRd_lip": 9.0, "NRd_stud": 14.0},
        "HTA 38/17": {"width": 38.0, "height": 17.5, "thickness": 3.0, "slot_width": 18.0, "lip_depth": 5.5, "NRd_lip": 18.0, "VRd_lip": 18.0, "NRd_stud": 25.0},
        "HTA 40/22": {"width": 39.5, "height": 23.0, "thickness": 2.25, "slot_width": 18.0, "lip_depth": 6.0, "NRd_lip": 20.0, "VRd_lip": 20.0, "NRd_stud": 28.0},
        "HTA 50/30": {"width": 49.0, "height": 30.0, "thickness": 3.25, "slot_width": 22.5, "lip_depth": 8.0, "NRd_lip": 31.0, "VRd_lip": 31.0, "NRd_stud": 42.0},
        "HTA 52/34": {"width": 52.5, "height": 33.5, "thickness": 4.0, "slot_width": 22.5, "lip_depth": 9.5, "NRd_lip": 55.0, "VRd_lip": 55.0, "NRd_stud": 68.0},
        "HTA 72/48": {"width": 72.0, "height": 48.5, "thickness": 5.0, "slot_width": 33.0, "lip_depth": 14.0, "NRd_lip": 100.0, "VRd_lip": 100.0, "NRd_stud": 120.0},
    }

    BOLT_CATALOG: Dict[str, Dict[str, float]] = {
        "M12": {"shank_dia": 12.0, "head_len": 26.0, "head_wid": 11.5, "tension_cap_kn": 33.7, "shear_cap_kn": 20.2},
        "M16": {"shank_dia": 16.0, "head_len": 35.0, "head_wid": 15.5, "tension_cap_kn": 62.8, "shear_cap_kn": 37.7},
        "M20": {"shank_dia": 20.0, "head_len": 44.0, "head_wid": 19.5, "tension_cap_kn": 98.0, "shear_cap_kn": 58.8},
    }

    def __init__(
        self,
        element_id: str = "CONC_ELEM_1",
        channel_profile: str = "HTA 38/17",
        channel_length_mm: float = 1050.0,
        num_studs: int = 5,
        stud_spacing_mm: float = 250.0,
        stud_length_mm: float = 125.0,
        stud_diameter_mm: float = 12.0,
        stud_type: str = "ROUND_STUD",
        bolt_count: int = 2,
        bolt_size: str = "M16",
        bolt_length_mm: float = 60.0,
        bolt_positions_x: Optional[List[float]] = None,
        clamping_plate_thickness_mm: float = 10.0,
        clamping_plate_width_mm: float = 80.0,
        clamping_plate_length_mm: float = 80.0,
        concrete_grade: str = "C30/37",
        concrete_fck: float = 30.0,
        edge_distance_c1_mm: float = 150.0,
        design_tension_kn: float = 18.0,
        design_shear_kn: float = 12.0,
        **kwargs
    ):
        super().__init__('ANCHOR_CHANNEL_126')
        self.type = 'ANCHOR_CHANNEL_126'
        self.element_id = element_id
        self.channel_profile = channel_profile if channel_profile in self.CHANNEL_CATALOG else "HTA 38/17"
        self.channel_length_mm = max(150.0, channel_length_mm)
        self.num_studs = max(2, num_studs)
        self.stud_spacing_mm = max(50.0, stud_spacing_mm)
        self.stud_length_mm = max(50.0, stud_length_mm)
        self.stud_diameter_mm = max(8.0, stud_diameter_mm)
        self.stud_type = stud_type
        self.bolt_count = max(1, min(10, bolt_count))
        self.bolt_size = bolt_size if bolt_size in self.BOLT_CATALOG else "M16"
        self.bolt_length_mm = max(30.0, bolt_length_mm)
        self.bolt_positions_x = bolt_positions_x
        self.clamping_plate_thickness_mm = clamping_plate_thickness_mm
        self.clamping_plate_width_mm = clamping_plate_width_mm
        self.clamping_plate_length_mm = clamping_plate_length_mm
        self.concrete_grade = concrete_grade
        self.concrete_fck = max(15.0, concrete_fck)
        self.edge_distance_c1_mm = max(50.0, edge_distance_c1_mm)
        self.design_tension_kn = max(0.0, design_tension_kn)
        self.design_shear_kn = max(0.0, design_shear_kn)

        self.studs: List[Dict[str, Any]] = []
        self.t_bolts: List[Dict[str, Any]] = []
        self.clamping_plates: List[Dict[str, Any]] = []
        self.capacities: Dict[str, Any] = {}
        self.build()

    @property
    def channel_profile_dims(self) -> Dict[str, float]:
        return self.CHANNEL_CATALOG.get(self.channel_profile, self.CHANNEL_CATALOG["HTA 38/17"])

    @property
    def is_safe(self) -> bool:
        return self.capacities.get("is_safe", True)

    @property
    def utilization_ratio(self) -> float:
        return self.capacities.get("utilization", 0.0)

    def build(self) -> Dict[str, Any]:
        p_dim = self.channel_profile_dims
        b_info = self.BOLT_CATALOG.get(self.bolt_size, self.BOLT_CATALOG["M16"])
        l = self.channel_length_mm
        n_studs = self.num_studs

        # 1. Generate Stud Coordinates along channel back
        studs: List[Dict[str, Any]] = []
        if n_studs == 2:
            stud_x = [-l * 0.35, l * 0.35]
        else:
            first_x = -l * 0.5 + 50.0
            last_x = l * 0.5 - 50.0
            step = (last_x - first_x) / (n_studs - 1)
            stud_x = [first_x + i * step for i in range(n_studs)]

        for idx, sx in enumerate(stud_x, 1):
            studs.append({
                "id": f"STUD_{idx}",
                "index": idx,
                "x": round(sx, 1),
                "y": 0.0,
                "z": -p_dim["height"],  # Back of channel
                "length": self.stud_length_mm,
                "diameter": self.stud_diameter_mm,
                "type": self.stud_type,
                "head_diameter": self.stud_diameter_mm * 1.8
            })

        # 2. Generate T-Head Bolts & Clamping Plates
        t_bolts: List[Dict[str, Any]] = []
        clamping_plates: List[Dict[str, Any]] = []

        if self.bolt_positions_x and len(self.bolt_positions_x) == self.bolt_count:
            b_xs = self.bolt_positions_x
        else:
            if self.bolt_count == 1:
                b_xs = [0.0]
            elif self.bolt_count == 2:
                b_xs = [-l * 0.25, l * 0.25]
            else:
                spacing = l * 0.7 / max(1, self.bolt_count - 1)
                start_x = -spacing * (self.bolt_count - 1) * 0.5
                b_xs = [start_x + i * spacing for i in range(self.bolt_count)]

        for idx, bx in enumerate(b_xs, 1):
            t_bolts.append({
                "id": f"TBOLT_{idx}",
                "index": idx,
                "size": self.bolt_size,
                "x": round(bx, 1),
                "y": 0.0,
                "z": 0.0,  # Front face of channel
                "length": self.bolt_length_mm,
                "shank_diameter": b_info["shank_dia"],
                "head_length": b_info["head_len"],
                "head_width": b_info["head_wid"],
                "thread_length": self.bolt_length_mm - self.clamping_plate_thickness_mm - 10.0
            })
            clamping_plates.append({
                "id": f"CLAMP_PL_{idx}",
                "x": round(bx, 1),
                "y": 0.0,
                "z": self.clamping_plate_thickness_mm * 0.5,
                "thickness": self.clamping_plate_thickness_mm,
                "width": self.clamping_plate_width_mm,
                "length": self.clamping_plate_length_mm
            })

        # 3. Structural Resistance Analysis (EN 1992-4 Annex G)
        # Lip local bending resistance
        n_rd_lip = p_dim["NRd_lip"] * float(self.bolt_count)
        v_rd_lip = p_dim["VRd_lip"] * float(self.bolt_count)

        # Stud steel tension resistance
        n_rd_stud = p_dim["NRd_stud"] * float(n_studs)

        # Concrete cone breakout resistance NRd,c per EN 1992-4
        hef = self.stud_length_mm + p_dim["height"]
        k_cr = 8.5
        n_rd_c = (k_cr * math.sqrt(self.concrete_fck) * (hef**1.5)) / 1000.0 / 1.5

        # Edge blowout resistance NRd,cb per EN 1992-4 Annex G
        c1 = max(50.0, self.edge_distance_c1_mm)
        n_rd_cb = (8.0 * math.sqrt(self.concrete_fck) * c1 * math.sqrt(hef)) / 1000.0 / 1.5

        # Concrete pryout resistance VRd,cp
        k_cp = 2.0 if hef >= 60.0 else 1.0
        v_rd_cp = k_cp * n_rd_c

        # Minimum tension and shear capacities
        n_rd_min = min(n_rd_lip, n_rd_stud, n_rd_c, n_rd_cb)
        v_rd_min = min(v_rd_lip, v_rd_cp)

        # Interaction check
        t_ratio = self.design_tension_kn / max(0.1, n_rd_min)
        s_ratio = self.design_shear_kn / max(0.1, v_rd_min)
        interaction = math.sqrt(t_ratio**2 + s_ratio**2)
        is_safe = interaction <= 1.0

        # Total insert mass
        channel_kg_m = (p_dim["width"] * 2.0 + p_dim["height"] * 2.0) * p_dim["thickness"] * 7850.0 * 1e-6
        channel_wt = (l / 1000.0) * channel_kg_m
        stud_wt = n_studs * (math.pi * ((self.stud_diameter_mm / 2.0)**2) * self.stud_length_mm * 7850.0 * 1e-9)
        bolt_wt = self.bolt_count * 0.35
        total_wt = round(channel_wt + stud_wt + bolt_wt, 2)

        self.studs = studs
        self.t_bolts = t_bolts
        self.clamping_plates = clamping_plates
        self.capacities = {
            "N_Ed_kn": round(self.design_tension_kn, 1),
            "V_Ed_kn": round(self.design_shear_kn, 1),
            "N_Rd_lip_kn": round(n_rd_lip, 1),
            "V_Rd_lip_kn": round(v_rd_lip, 1),
            "N_Rd_stud_kn": round(n_rd_stud, 1),
            "N_Rd_cone_kn": round(n_rd_c, 1),
            "N_Rd_blowout_kn": round(n_rd_cb, 1),
            "V_Rd_pryout_kn": round(v_rd_cp, 1),
            "N_Rd_governing_kn": round(n_rd_min, 1),
            "V_Rd_governing_kn": round(v_rd_min, 1),
            "tension_utilization": round(t_ratio, 2),
            "shear_utilization": round(s_ratio, 2),
            "utilization": round(interaction, 2),
            "is_safe": is_safe,
            "total_weight_kg": total_wt
        }

        return {
            "macro_number": 126,
            "channel_profile": self.channel_profile,
            "length_mm": self.channel_length_mm,
            "studs": self.studs,
            "t_bolts": self.t_bolts,
            "clamping_plates": self.clamping_plates,
            "capacities": self.capacities
        }








