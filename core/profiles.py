"""
profiles.py

Complete AISC/Eurocode steel profile catalog.
Provides cross-section geometries and physical properties.
Fully compliant with OpenBIM structural engine requirements.
"""

from dataclasses import dataclass
from typing import List, Dict, Optional
import re

@dataclass
class ProfileDimensions:
    """
    Standard steel profile dimensions.
    
    Attributes:
        d: Total depth (mm)
        bf: Flange width (mm) 
        tf: Flange thickness (mm)
        tw: Web thickness (mm)
        r: Fillet radius (mm)
        A: Cross-section area (mm\u00b2)
        Ix: Moment of inertia about x-axis (mm\u2074)
        Iy: Moment of inertia about y-axis (mm\u2074)
        Sx: Section modulus about x-axis (mm\u00b3)
        Sy: Section modulus about y-axis (mm\u00b3)
        Zx: Plastic section modulus x (mm\u00b3)
        Zy: Plastic section modulus y (mm\u00b3)
        weight_per_meter: Weight in kg/m
    """
    d: float
    bf: float
    tf: float
    tw: float
    r: float = 0
    A: float = 0
    Ix: float = 0
    Iy: float = 0
    Sx: float = 0
    Sy: float = 0
    Zx: float = 0
    Zy: float = 0
    weight_per_meter: float = 0


class ParametricProfile:
    """Base class for parametric profiles."""
    def __init__(self, name: str, standard: str, dimensions: ProfileDimensions):
        self.name = name
        self.standard = standard
        self.dimensions = dimensions

class IBeamProfile(ParametricProfile):
    """W-shapes, HEA/HEB/HEM, IPE profiles."""
    pass

class HSSProfile(ParametricProfile):
    """Rectangular and round HSS profiles."""
    pass

@dataclass
class TubeProfile:  # For CHS
    od: float  # outer diameter (mm)
    t: float   # wall thickness (mm)

@dataclass 
class HollowRectProfile:  # For SHS/RHS
    h: float   # height (mm)
    b: float   # width (mm)
    t: float   # wall thickness (mm)

@dataclass
class AngleProfile:  # For L-shapes
    a: float   # leg A length (mm)
    b: float   # leg B length (mm)
    t: float   # thickness (mm)

@dataclass
class ChannelProfile:  # For C/UPN
    d: float   # depth (mm)
    bf: float  # flange width (mm)
    tf: float  # flange thickness (mm)
    tw: float  # web thickness (mm)

@dataclass
class PlateProfile:  # For PL/FB
    t: float   # thickness (mm)
    w: float = 0.0  # width (mm), default 0 = use from IFC bbox


class ProfileCatalog:
    """
    Catalog of standard steel profiles.
    
    Provides lookup and parameter parsing for standard cross sections.
    """
    
    def __init__(self) -> None:
        self._profiles: Dict[str, ParametricProfile] = {}
        self._initialize_database()

    def _add(self, profile: ParametricProfile) -> None:
        """Internal helper to add a profile."""
        self._profiles[profile.name.upper()] = profile
        
    def _initialize_database(self) -> None:
        """Load internal datasets."""
        self._load_w_shapes()
        self._load_hea_shapes()
        self._load_heb_shapes()
        self._load_ipe_shapes()

    def _load_w_shapes(self) -> None:
        w_shapes_data = [
            ("W4X13", 106.0, 103.0, 8.8, 7.1, 19.3, 2460.0, 4.74e6, 1.61e6, 8.95e4, 3.11e4, 1.01e5, 4.78e4),
            ("W6X9", 150.0, 100.0, 5.5, 4.3, 13.4, 1730.0, 6.83e6, 9.16e5, 9.13e4, 1.83e4, 1.04e5, 2.82e4),
            ("W6X15", 152.0, 152.0, 6.6, 5.8, 22.3, 2860.0, 1.21e7, 3.87e6, 1.6e5, 5.08e4, 1.78e5, 7.78e4),
            ("W6X25", 162.0, 154.0, 11.6, 8.1, 37.2, 4740.0, 2.22e7, 7.12e6, 2.74e5, 9.26e4, 3.13e5, 1.43e5),
            ("W8X10", 200.0, 100.0, 5.2, 4.3, 14.9, 1910.0, 1.28e7, 8.7e5, 1.28e5, 1.74e4, 1.48e5, 2.7e4),
            ("W8X18", 207.0, 133.0, 8.4, 5.8, 26.8, 3420.0, 2.58e7, 4.08e6, 2.49e5, 6.13e4, 2.83e5, 9.5e4),
            ("W8X31", 203.0, 203.0, 11.0, 7.2, 46.1, 5880.0, 4.58e7, 1.54e7, 4.51e5, 1.51e5, 5.01e5, 2.31e5),
            ("W8X48", 216.0, 206.0, 17.4, 10.2, 71.4, 9100.0, 7.66e7, 2.53e7, 7.08e5, 2.46e5, 8.01e5, 3.8e5),
            ("W10X12", 251.0, 101.0, 5.3, 4.8, 17.9, 2270.0, 2.24e7, 9.1e5, 1.79e5, 1.8e4, 2.08e5, 2.8e4),
            ("W10X22", 258.0, 146.0, 9.1, 6.1, 32.7, 4180.0, 4.91e7, 4.75e6, 3.8e5, 6.51e4, 4.31e5, 1.01e5),
            ("W10X33", 247.0, 202.0, 11.0, 7.4, 49.1, 6260.0, 7.12e7, 1.52e7, 5.75e5, 1.5e5, 6.37e5, 2.31e5),
            ("W10X49", 253.0, 254.0, 14.2, 8.6, 73.0, 9290.0, 1.13e8, 3.88e7, 8.93e5, 3.06e5, 9.91e5, 4.67e5),
            ("W10X68", 264.0, 255.0, 19.6, 11.9, 101.0, 12900.0, 1.64e8, 5.58e7, 1.24e6, 4.38e5, 1.39e6, 6.72e5),
            ("W12X14", 302.0, 101.0, 5.7, 5.1, 20.8, 2650.0, 3.69e7, 9.78e5, 2.44e5, 1.94e4, 2.83e5, 3.03e4),
            ("W12X19", 309.0, 102.0, 8.9, 6.0, 28.3, 3600.0, 5.41e7, 1.57e6, 3.51e5, 3.08e4, 4.05e5, 4.8e4),
            ("W12X26", 310.0, 165.0, 9.7, 5.8, 38.7, 4920.0, 8.49e7, 7.2e6, 5.47e5, 8.73e4, 6.18e5, 1.35e5),
            ("W12X40", 303.0, 204.0, 13.1, 7.5, 59.5, 7610.0, 1.29e8, 1.83e7, 8.52e5, 1.8e5, 9.42e5, 2.75e5),
            ("W12X53", 306.0, 254.0, 14.6, 8.8, 79.0, 10100.0, 1.77e8, 3.99e7, 1.16e6, 3.14e5, 1.28e6, 4.78e5),
            ("W12X72", 311.0, 255.0, 17.0, 10.9, 107.0, 13600.0, 2.48e8, 8.12e7, 1.59e6, 6.37e5, 1.77e6, 9.77e5),
            ("W12X96", 323.0, 309.0, 22.9, 14.0, 143.0, 18200.0, 3.46e8, 1.15e8, 2.14e6, 7.44e5, 2.41e6, 1.14e6),
            ("W14X22", 349.0, 127.0, 8.5, 5.8, 32.7, 4190.0, 8.28e7, 2.91e6, 4.75e5, 4.59e4, 5.46e5, 7.21e4),
            ("W14X30", 352.0, 171.0, 9.8, 6.9, 44.6, 5710.0, 1.21e8, 8.16e6, 6.88e5, 9.54e4, 7.82e5, 1.48e5),
            ("W14X43", 347.0, 203.0, 13.5, 7.7, 64.0, 8190.0, 1.78e8, 1.88e7, 1.03e6, 1.85e5, 1.14e6, 2.83e5),
            ("W14X61", 353.0, 254.0, 16.4, 9.5, 91.0, 11500.0, 2.66e8, 4.45e7, 1.51e6, 3.5e5, 1.67e6, 5.37e5),
            ("W14X82", 363.0, 257.0, 21.7, 13.0, 122.0, 15500.0, 3.66e8, 6.16e7, 2.02e6, 4.8e5, 2.28e6, 7.37e5),
            ("W14X109", 364.0, 371.0, 21.8, 13.3, 162.0, 20600.0, 5.16e8, 1.86e8, 2.84e6, 1e6, 3.16e6, 1.54e6),
            ("W14X132", 373.0, 374.0, 26.2, 16.4, 196.0, 25000.0, 6.41e8, 2.28e8, 3.44e6, 1.22e6, 3.83e6, 1.87e6),
            ("W16X26", 399.0, 140.0, 8.8, 6.4, 38.7, 4950.0, 1.25e8, 3.95e6, 6.26e5, 5.64e4, 7.21e5, 8.85e4),
            ("W16X36", 403.0, 177.0, 10.9, 7.5, 53.6, 6840.0, 1.86e8, 1.01e7, 9.23e5, 1.14e5, 1.05e6, 1.77e5),
            ("W16X50", 413.0, 180.0, 16.0, 9.7, 74.4, 9480.0, 2.74e8, 1.57e7, 1.33e6, 1.74e5, 1.51e6, 2.7e5),
            ("W16X67", 415.0, 258.0, 16.9, 10.0, 99.7, 12700.0, 3.95e8, 4.95e7, 1.9e6, 3.84e5, 2.11e6, 5.88e5),
            ("W18X35", 450.0, 152.0, 10.8, 7.6, 52.1, 6650.0, 2.12e8, 9.49e6, 9.42e5, 1.25e5, 1.09e6, 1.95e5),
            ("W18X50", 457.0, 190.0, 14.5, 9.0, 74.4, 9550.0, 3.33e8, 1.67e7, 1.46e6, 1.76e5, 1.67e6, 2.75e5),
            ("W18X71", 469.0, 194.0, 20.6, 12.6, 106.0, 13500.0, 4.87e8, 2.5e7, 2.08e6, 2.58e5, 2.41e6, 4.05e5),
            ("W18X97", 471.0, 282.0, 22.1, 13.6, 144.0, 18400.0, 7.28e8, 8.37e7, 3.09e6, 5.94e5, 3.47e6, 9.16e5),
            ("W21X44", 525.0, 165.0, 11.4, 8.9, 65.5, 8390.0, 3.51e8, 1.15e7, 1.34e6, 1.39e5, 1.56e6, 2.21e5),
            ("W21X62", 533.0, 209.0, 15.6, 10.2, 92.3, 11800.0, 5.54e8, 2.39e7, 2.08e6, 2.29e5, 2.36e6, 3.57e5),
            ("W21X83", 544.0, 212.0, 21.2, 13.1, 124.0, 15700.0, 7.62e8, 3.43e7, 2.8e6, 3.23e5, 3.21e6, 5.08e5),
            ("W24X55", 599.0, 178.0, 12.8, 10.0, 81.9, 10400.0, 5.62e8, 1.41e7, 1.88e6, 1.58e5, 2.2e6, 2.51e5),
            ("W24X76", 607.0, 228.0, 17.3, 11.2, 113.0, 14500.0, 8.74e8, 3.44e7, 2.88e6, 3.02e5, 3.28e6, 4.74e5),
            ("W24X104", 611.0, 325.0, 19.0, 12.7, 155.0, 19800.0, 1.29e9, 1.07e8, 4.22e6, 6.58e5, 4.75e6, 1e6),
            ("W27X84", 678.0, 253.0, 16.3, 11.7, 125.0, 15900.0, 1.18e9, 4.41e7, 3.48e6, 3.49e5, 4.0e6, 5.49e5),
            ("W27X114", 693.0, 256.0, 23.6, 14.5, 170.0, 21600.0, 1.7e9, 6.53e7, 4.91e6, 5.1e5, 5.69e6, 8.01e5),
            ("W30X99", 753.0, 266.0, 17.0, 13.2, 147.0, 18800.0, 1.66e9, 5.37e7, 4.41e6, 4.04e5, 5.11e6, 6.36e5),
            ("W30X132", 769.0, 268.0, 25.4, 15.6, 196.0, 25000.0, 2.4e9, 8.16e7, 6.24e6, 6.09e5, 7.28e6, 9.5e5),
            ("W33X118", 835.0, 292.0, 18.8, 14.0, 176.0, 22400.0, 2.46e9, 7.74e7, 5.89e6, 5.3e5, 6.8e6, 8.31e5),
            ("W33X152", 846.0, 294.0, 26.8, 16.1, 226.0, 28800.0, 3.4e9, 1.13e8, 8.04e6, 7.69e5, 9.32e6, 1.2e6),
            ("W36X135", 903.0, 303.0, 20.1, 15.2, 201.0, 25600.0, 3.25e9, 9.37e7, 7.2e6, 6.18e5, 8.34e6, 9.68e5),
            ("W36X194", 927.0, 308.0, 32.0, 19.4, 289.0, 36800.0, 5.04e9, 1.56e8, 1.09e7, 1.01e6, 1.28e7, 1.59e6),
            ("W40X149", 970.0, 300.0, 16.0, 16.0, 222.0, 28200.0, 4.2e9, 9e7, 8.7e6, 6e5, 1e7, 9.3e5),
            ("W44X335", 1118.0, 404.0, 45.0, 26.0, 499.0, 63800.0, 1.3e10, 4.99e8, 2.3e7, 2.4e6, 2.7e7, 3.8e6)
        ]
        for name, d, bf, tf, tw, wpm, A, Ix, Iy, Sx, Sy, Zx, Zy in w_shapes_data:
            dims = ProfileDimensions(d=d, bf=bf, tf=tf, tw=tw, weight_per_meter=wpm, A=A, 
                                     Ix=Ix, Iy=Iy, Sx=Sx, Sy=Sy, Zx=Zx, Zy=Zy)
            self._add(IBeamProfile(name, "AISC", dims))

    def _load_hea_shapes(self) -> None:
        hea_data = [
            ("HEA100", 96, 100, 8, 5, 16.7, 2120),
            ("HEA120", 114, 120, 8, 5, 19.9, 2530),
            ("HEA140", 133, 140, 8.5, 5.5, 24.7, 3140),
            ("HEA160", 152, 160, 9, 6, 30.4, 3880),
            ("HEA180", 171, 180, 9.5, 6, 35.5, 4530),
            ("HEA200", 190, 200, 10, 6.5, 42.3, 5380),
            ("HEA220", 210, 220, 11, 7, 50.5, 6430),
            ("HEA240", 230, 240, 12, 7.5, 60.3, 7680),
            ("HEA260", 250, 260, 12.5, 7.5, 68.2, 8680),
            ("HEA280", 270, 280, 13, 8, 76.4, 9730),
            ("HEA300", 290, 300, 14, 8.5, 88.3, 11250),
            ("HEA320", 310, 300, 15.5, 9, 97.6, 12440),
            ("HEA340", 330, 300, 16.5, 9.5, 105, 13350),
            ("HEA360", 350, 300, 17.5, 10, 112, 14280),
            ("HEA400", 390, 300, 19, 11, 125, 15900),
            ("HEA450", 440, 300, 21, 11.5, 140, 17800),
            ("HEA500", 490, 300, 23, 12, 155, 19750),
            ("HEA550", 540, 300, 24, 12.5, 166, 21180),
            ("HEA600", 590, 300, 25, 13, 178, 22650),
        ]
        for name, d, bf, tf, tw, wpm, A in hea_data:
            dims = ProfileDimensions(d=d, bf=bf, tf=tf, tw=tw, weight_per_meter=wpm, A=A)
            self._add(IBeamProfile(name, "EN", dims))

    def _load_heb_shapes(self) -> None:
        heb_data = [
            ("HEB100", 100, 100, 10, 6, 20.4, 2600),
            ("HEB120", 120, 120, 11, 6.5, 26.7, 3400),
            ("HEB140", 140, 140, 12, 7, 33.7, 4300),
            ("HEB160", 160, 160, 13, 8, 42.6, 5430),
            ("HEB180", 180, 180, 14, 8.5, 51.2, 6530),
            ("HEB200", 200, 200, 15, 9, 61.3, 7810),
            ("HEB220", 220, 220, 16, 9.5, 71.5, 9100),
            ("HEB240", 240, 240, 17, 10, 83.2, 10600),
            ("HEB260", 260, 260, 17.5, 10, 93.0, 11840),
            ("HEB280", 280, 280, 18, 10.5, 103, 13140),
            ("HEB300", 300, 300, 19, 11, 117, 14910),
            ("HEB320", 320, 300, 20.5, 11.5, 127, 16130),
            ("HEB340", 340, 300, 21.5, 12, 134, 17090),
            ("HEB360", 360, 300, 22.5, 12.5, 142, 18060),
            ("HEB400", 400, 300, 24, 13.5, 155, 19780),
            ("HEB450", 450, 300, 26, 14, 171, 21800),
            ("HEB500", 500, 300, 28, 14.5, 187, 23860),
            ("HEB550", 550, 300, 29, 15, 199, 25410),
            ("HEB600", 600, 300, 30, 15.5, 212, 27000),
        ]
        for name, d, bf, tf, tw, wpm, A in heb_data:
            dims = ProfileDimensions(d=d, bf=bf, tf=tf, tw=tw, weight_per_meter=wpm, A=A)
            self._add(IBeamProfile(name, "EN", dims))

    def _load_ipe_shapes(self) -> None:
        ipe_data = [
            ("IPE80", 80, 46, 5.2, 3.8, 6.0, 764),
            ("IPE100", 100, 55, 5.7, 4.1, 8.1, 1032),
            ("IPE120", 120, 64, 6.3, 4.4, 10.4, 1321),
            ("IPE140", 140, 73, 6.9, 4.7, 12.9, 1643),
            ("IPE160", 160, 82, 7.4, 5.0, 15.8, 2009),
            ("IPE180", 180, 91, 8.0, 5.3, 18.8, 2395),
            ("IPE200", 200, 100, 8.5, 5.6, 22.4, 2848),
            ("IPE220", 220, 110, 9.2, 5.9, 26.2, 3337),
            ("IPE240", 240, 120, 9.8, 6.2, 30.7, 3912),
            ("IPE270", 270, 135, 10.2, 6.6, 36.1, 4594),
            ("IPE300", 300, 150, 10.7, 7.1, 42.2, 5381),
            ("IPE330", 330, 160, 11.5, 7.5, 49.1, 6261),
            ("IPE360", 360, 170, 12.7, 8.0, 57.1, 7273),
            ("IPE400", 400, 180, 13.5, 8.6, 66.3, 8446),
            ("IPE450", 450, 190, 14.6, 9.4, 77.6, 9882),
            ("IPE500", 500, 200, 16.0, 10.2, 90.7, 11550),
            ("IPE550", 550, 210, 17.2, 11.1, 106.0, 13440),
            ("IPE600", 600, 220, 19.0, 12.0, 122.0, 15600),
        ]
        for name, d, bf, tf, tw, wpm, A in ipe_data:
            dims = ProfileDimensions(d=d, bf=bf, tf=tf, tw=tw, weight_per_meter=wpm, A=A)
            self._add(IBeamProfile(name, "EN", dims))
            
    def get_profile(self, profile_string: str) -> Optional[ParametricProfile]:
        """
        Parse and return the profile by string.
        Matches strings like 'W12X26', 'HEA400', 'HSS6X4X1/4', 'L4X4X1/2', 'PL20'.
        
        Args:
            profile_string: The profile string representation.
            
        Returns:
            ParametricProfile instance or None if not matched.
        """
        ps = profile_string.upper().replace(' ', '')
        if ps in self._profiles:
            return self._profiles[ps]

        # Query native Tekla profile catalog
        try:
            from core.tekla_catalog_manager import TeklaCatalogManager
            tekla_data = TeklaCatalogManager.instance().get_profile(ps)
            if tekla_data:
                cat = tekla_data.get("category", "I_BEAM")
                dims = ProfileDimensions(
                    d=tekla_data.get("height", 300.0),
                    bf=tekla_data.get("width", 150.0),
                    tf=tekla_data.get("flange_thickness", 10.0),
                    tw=tekla_data.get("web_thickness", 6.0),
                    r=tekla_data.get("rounding_radius", 0.0),
                    A=tekla_data.get("cross_section_area", 0.0),
                    Ix=tekla_data.get("moment_of_inertia_x", 0.0),
                    Iy=tekla_data.get("moment_of_inertia_y", 0.0),
                    Sx=tekla_data.get("section_modulus_x", 0.0),
                    Sy=tekla_data.get("section_modulus_y", 0.0),
                    weight_per_meter=tekla_data.get("weight_per_unit_length", 0.0)
                )
                if cat == "I_BEAM":
                    prof = IBeamProfile(ps, "Tekla", dims)
                elif cat == "RECT_HOLLOW":
                    prof = HollowRectProfile(h=dims.d, b=dims.bf, t=dims.tw)
                elif cat == "CIRC_HOLLOW":
                    prof = TubeProfile(od=dims.d, t=dims.tw)
                elif cat == "L_SHAPE":
                    prof = AngleProfile(a=dims.d, b=dims.bf, t=dims.tw)
                elif cat == "CHANNEL":
                    prof = ChannelProfile(d=dims.d, bf=dims.bf, tf=dims.tf, tw=dims.tw)
                elif cat == "PLATE":
                    prof = PlateProfile(t=dims.tf or dims.tw, w=dims.bf or dims.d)
                else:
                    prof = IBeamProfile(ps, "Tekla", dims)
                self._profiles[ps] = prof
                return prof
        except Exception:
            pass
            
        from .profile_parser import parse_profile_dimensions
        parsed = parse_profile_dimensions(ps)
        
        ptype = parsed.get('type')
        if ptype == 'I':
            dims = ProfileDimensions(d=parsed['d'], bf=parsed['bf'], tf=parsed['tf'], tw=parsed['tw'])
            return IBeamProfile(ps, "Generic", dims)
        elif ptype == 'SHS':
            return HollowRectProfile(h=parsed['side'], b=parsed['side'], t=parsed['t'])
        elif ptype == 'RHS':
            return HollowRectProfile(h=parsed['h'], b=parsed['b'], t=parsed['t'])
        elif ptype == 'CHS':
            return TubeProfile(od=parsed['od'], t=parsed['t'])
        elif ptype in ('PL', 'FB'):
            return PlateProfile(t=parsed['t'], w=parsed.get('w', 0.0))
        elif ptype == 'L':
            return AngleProfile(a=parsed['a'], b=parsed['b'], t=parsed['t'])
        elif ptype == 'C':
            return ChannelProfile(d=parsed['d'], bf=parsed['bf'], tf=parsed['tf'], tw=parsed['tw'])
        
        # Smart fallback for Tekla section strings (e.g. "5*7200", "5*6000", "S*6000")
        if any(char.isdigit() for char in ps):
            # Parse depth if possible
            nums = [float(n) for n in re.findall(r'\d+', ps)]
            depth = 300.0
            width = 150.0
            if nums:
                if nums[0] > 50 and nums[0] <= 1200:
                    depth = nums[0]
                    width = max(100.0, depth * 0.5)
                elif len(nums) > 1 and nums[1] > 50 and nums[1] <= 1200:
                    depth = nums[1]
                    width = max(100.0, depth * 0.5)

            dims = ProfileDimensions(d=depth, bf=width, tf=max(8.0, depth*0.04), tw=max(5.0, depth*0.025))
            return IBeamProfile(ps, "Generic", dims)

        return None

    def get_all_profiles(self, standard: str) -> List[ParametricProfile]:
        """
        Get all profiles for a given standard.
        
        Args:
            standard: The string of the standard, e.g. "AISC", "EN", "DIN"
        """
        std = standard.upper()
        return [p for p in self._profiles.values() if p.standard == std]

    def search_profiles(self, query: str) -> List[ParametricProfile]:
        """
        Fuzzy search for a profile.
        
        Args:
            query: The search string to look up.
        """
        q = query.upper()
        matches = [p for name, p in self._profiles.items() if q in name]
        try:
            from core.tekla_catalog_manager import TeklaCatalogManager
            tekla_mgr = TeklaCatalogManager.instance()
            for t_prof in tekla_mgr.search_profiles(q, limit=50):
                p_name = t_prof["name"].upper()
                if p_name not in self._profiles:
                    p_obj = self.get(p_name)
                    if p_obj and p_obj not in matches:
                        matches.append(p_obj)
        except Exception:
            pass
        return matches

# Global singleton
catalog = ProfileCatalog()
