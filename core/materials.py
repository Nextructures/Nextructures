"""
materials.py

Comprehensive materials database for structural engineering with native Tekla Structures parity.
Provides parametric and standard materials according to AISC, Eurocode (EN), DIN, ASTM, CSA, AS/NZS, and JIS standards.
Supports dynamic loading from Tekla matdb.bin, alias resolution, and comprehensive mechanical properties
for steel, stainless steel, aluminum, concrete, rebar, timber, and building materials.
"""

from __future__ import annotations
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Dict, Optional, Any

try:
    from export.tekla_matdb_reader import TeklaMatdbReader
except ImportError:
    try:
        from OpenBIM.export.tekla_matdb_reader import TeklaMatdbReader
    except ImportError:
        TeklaMatdbReader = None


@dataclass
class MaterialProperties:
    """
    Standard structural material properties.

    Attributes:
        name (str): Material name (e.g., 'A992', 'S355JR', 'C30/37')
        standard (str): Design standard ('AISC', 'EN', 'DIN', 'ASTM', 'JIS', 'CSA', 'AS/NZS')
        grade (str): Material grade identifier
        material_type (str): Type of material ('STEEL', 'CONCRETE', 'REBAR', 'TIMBER', 'STAINLESS', 'ALUMINUM', 'MISC')
        density (float): Density in kg/m^3
        yield_strength (float): Yield strength (Fy) in MPa
        tensile_strength (float): Ultimate tensile strength (Fu) in MPa
        elastic_modulus (float): Modulus of elasticity (E) in MPa
        poisson_ratio (float): Poisson ratio (nu)
        thermal_expansion (float): Coefficient of thermal expansion per deg C
        color_code (str): Hex color code for display purposes
        aliases (List[str]): Regional and historical aliases (e.g., Fe510B for S355JR)
        source (str): Origin of definition ('BUILTIN', 'TEKLA_MATDB', 'USER')
    """
    name: str
    standard: str
    grade: str
    material_type: str
    density: float
    yield_strength: float
    tensile_strength: float
    elastic_modulus: float
    poisson_ratio: float
    thermal_expansion: float
    color_code: str = "#808080"
    aliases: List[str] = field(default_factory=list)
    source: str = "BUILTIN"


class MaterialCatalog:
    """
    Database of structural materials with full Tekla Structures 2022 parity.
    Supports dynamic loading from matdb.bin and extensive international standard libraries.
    """

    def __init__(self) -> None:
        self._materials: Dict[str, MaterialProperties] = {}
        self._alias_map: Dict[str, str] = {}
        self._matdb_reader = TeklaMatdbReader() if TeklaMatdbReader is not None else None

        self._initialize_database()
        self._load_environment_materials()

    def _initialize_database(self) -> None:
        """
        Populates comprehensive international standard materials (300+ grades).
        """
        # =====================================================================
        # 1. Structural Steel - ASTM / AISC (USA)
        # =====================================================================
        astm_steels = [
            ("A36", "AISC", 250, 400, ["ASTM A36", "A-36"]),
            ("A992", "AISC", 345, 450, ["ASTM A992", "A992-50"]),
            ("A572-42", "AISC", 290, 415, ["ASTM A572-42"]),
            ("A572-50", "AISC", 345, 450, ["A572 GR 50", "ASTM A572-50"]),
            ("A572-55", "AISC", 380, 485, ["ASTM A572-55"]),
            ("A572-60", "AISC", 415, 520, ["ASTM A572-60"]),
            ("A572-65", "AISC", 450, 550, ["ASTM A572-65"]),
            ("A588", "AISC", 345, 485, ["CORTEN", "WEATHERING STEEL", "ASTM A588"]),
            ("A500 Gr A", "AISC", 228, 310, ["A500-A"]),
            ("A500 Gr B", "AISC", 290, 400, ["A500-B", "ASTM A500 B"]),
            ("A500 Gr C", "AISC", 317, 427, ["A500-C", "ASTM A500 C"]),
            ("A500 Gr D", "AISC", 250, 400, ["A500-D"]),
            ("A501 Gr A", "AISC", 250, 400, ["A501-A"]),
            ("A501 Gr B", "AISC", 345, 485, ["A501-B"]),
            ("A53 Gr B", "AISC", 240, 415, ["A53-B", "ASTM A53"]),
            ("A1085", "AISC", 345, 450, ["ASTM A1085"]),
            ("A913-50", "AISC", 345, 450, ["ASTM A913 Gr 50"]),
            ("A913-60", "AISC", 415, 520, ["ASTM A913 Gr 60"]),
            ("A913-65", "AISC", 450, 550, ["ASTM A913 Gr 65"]),
            ("A913-70", "AISC", 485, 620, ["ASTM A913 Gr 70"]),
            ("A514 Gr A", "ASTM", 690, 760, ["A514-A"]),
            ("A514 Gr B", "ASTM", 690, 760, ["A514-B"]),
            ("A514 Gr E", "ASTM", 690, 760, ["A514-E"]),
            ("A514 Gr F", "ASTM", 690, 760, ["A514-F"]),
            ("A514 Gr H", "ASTM", 690, 760, ["A514-H"]),
            ("A514 Gr Q", "ASTM", 690, 760, ["A514-Q", "T1 STEEL"]),
            ("A516 Gr 55", "ASTM", 205, 380, ["A516-55"]),
            ("A516 Gr 60", "ASTM", 220, 415, ["A516-60"]),
            ("A516 Gr 65", "ASTM", 240, 450, ["A516-65"]),
            ("A516 Gr 70", "ASTM", 260, 485, ["A516-70"]),
            ("A709 Gr 36", "ASTM", 250, 400, ["A709-36"]),
            ("A709 Gr 50", "ASTM", 345, 450, ["A709-50"]),
            ("A709 Gr 50W", "ASTM", 345, 485, ["A709-50W"]),
            ("A709 Gr HPS 50W", "ASTM", 345, 485, ["A709-HPS50W"]),
            ("A709 Gr HPS 70W", "ASTM", 485, 585, ["A709-HPS70W"]),
            ("A709 Gr HPS 100W", "ASTM", 690, 760, ["A709-HPS100W"]),
            ("F1554-36", "ASTM", 250, 400, ["F1554 GR 36", "ASTM F1554-36"]),
            ("F1554-55", "ASTM", 380, 515, ["F1554 GR 55", "ASTM F1554-55"]),
            ("F1554-105", "ASTM", 724, 860, ["F1554 GR 105", "ASTM F1554-105"])
        ]
        for name, std, fy, fu, aliases in astm_steels:
            self._add(MaterialProperties(
                name=name, standard=std, grade=name, material_type="STEEL",
                density=7850, yield_strength=fy, tensile_strength=fu,
                elastic_modulus=200000, poisson_ratio=0.3, thermal_expansion=1.2e-5, color_code="#808080",
                aliases=aliases
            ))

        # =====================================================================
        # 2. Structural Steel - Eurocode EN 10025, EN 10210, EN 10219 & DIN
        # =====================================================================
        en_grades = [
            (185, 185, 310, ["St33"]),
            (235, 235, 360, []),
            (275, 275, 430, []),
            (355, 355, 510, []),
            (420, 420, 520, []),
            (460, 460, 540, []),
            (500, 500, 580, []),
            (550, 550, 600, []),
            (620, 620, 700, []),
            (690, 690, 770, []),
            (890, 890, 940, []),
            (960, 960, 980, [])
        ]
        qualities = [
            ("JR", ""), ("J0", ""), ("J2", ""), ("K2", ""),
            ("N", "Normalized"), ("NL", "Normalized Low Temp"),
            ("M", "Thermomechanical"), ("ML", "Thermomechanical Low Temp"),
            ("Q", "Quenched & Tempered"), ("QL", "Quenched & Tempered Low Temp"),
            ("QL1", "Quenched & Tempered Special Low Temp"),
            ("W", "Weathering"), ("H", "Hollow Section")
        ]

        for g_num, fy, fu, base_aliases in en_grades:
            # Base Grade
            base_name = f"S{g_num}"
            self._add(MaterialProperties(
                name=base_name, standard="EN", grade=base_name, material_type="STEEL",
                density=7850, yield_strength=fy, tensile_strength=fu,
                elastic_modulus=210000, poisson_ratio=0.3, thermal_expansion=1.2e-5, color_code="#808080",
                aliases=base_aliases
            ))

            for qual, desc in qualities:
                name = f"S{g_num}{qual}"
                aliases = []
                if g_num == 235 and qual == "JR":
                    aliases = ["Fe360B", "St37-2", "40B", "S235JRG2", "S235JRG1"]
                elif g_num == 235 and qual == "J0":
                    aliases = ["Fe360C", "St37-3U", "40C"]
                elif g_num == 235 and qual == "J2":
                    aliases = ["Fe360D1", "Fe360D2", "St37-3N", "40D"]
                elif g_num == 275 and qual == "JR":
                    aliases = ["Fe430B", "St44-2", "43B"]
                elif g_num == 275 and qual == "J0":
                    aliases = ["Fe430C", "St44-3U", "43C"]
                elif g_num == 275 and qual == "J2":
                    aliases = ["Fe430D1", "Fe430D2", "St44-3N", "43D"]
                elif g_num == 355 and qual == "JR":
                    aliases = ["Fe510B", "50B"]
                elif g_num == 355 and qual == "J0":
                    aliases = ["Fe510C", "St52-3U", "50C"]
                elif g_num == 355 and qual == "J2":
                    aliases = ["Fe510D1", "Fe510D2", "St52-3N", "50D"]
                elif g_num == 355 and qual == "K2":
                    aliases = ["Fe510DD1", "Fe510DD2"]

                self._add(MaterialProperties(
                    name=name, standard="EN", grade=f"S{g_num}", material_type="STEEL",
                    density=7850, yield_strength=fy, tensile_strength=fu,
                    elastic_modulus=210000, poisson_ratio=0.3, thermal_expansion=1.2e-5, color_code="#808080",
                    aliases=aliases
                ))

        # Specialized EN Steel
        extra_en = [
            ("S355J2+N", 355, 510, ["S355J2N", "S355 J2+N"]),
            ("S355K2+N", 355, 510, ["S355K2N", "S355 K2+N"]),
            ("S275J2+N", 275, 430, ["S275J2N", "S275 J2+N"]),
            ("S350GD+Z", 350, 510, ["S350GD", "GALVANIZED 350"]),
            ("S280GD+Z", 280, 460, ["S280GD"]),
            ("S320GD+Z", 320, 480, ["S320GD"]),
            ("S390GD+Z", 390, 540, ["S390GD"]),
            ("S420MH", 420, 540, []),
            ("S460MH", 460, 580, []),
            ("S235JRH", 235, 360, []),
            ("S275J0H", 275, 430, []),
            ("S275J2H", 275, 430, []),
            ("S355J0H", 355, 510, []),
            ("S355J2H", 355, 510, []),
            ("S355K2H", 355, 510, []),
            ("S460NH", 460, 560, []),
            ("S460NLH", 460, 560, [])
        ]
        for name, fy, fu, aliases in extra_en:
            self._add(MaterialProperties(
                name=name, standard="EN", grade=name, material_type="STEEL",
                density=7850, yield_strength=fy, tensile_strength=fu,
                elastic_modulus=210000, poisson_ratio=0.3, thermal_expansion=1.2e-5, color_code="#808080",
                aliases=aliases
            ))

        # =====================================================================
        # 3. Japanese Industrial Standards (JIS) Steel
        # =====================================================================
        jis_steels = [
            ("SS400", 245, 400), ("SS490", 285, 490), ("SS540", 400, 540),
            ("SM400A", 245, 400), ("SM400B", 245, 400), ("SM400C", 245, 400),
            ("SM490A", 325, 490), ("SM490B", 325, 490), ("SM490C", 325, 490),
            ("SM490YA", 365, 490), ("SM490YB", 365, 490),
            ("SM520B", 365, 520), ("SM520C", 365, 520),
            ("SM570", 460, 570),
            ("SN400A", 235, 400), ("SN400B", 235, 400), ("SN400C", 235, 400),
            ("SN490B", 325, 490), ("SN490C", 325, 490),
            ("BCR295", 295, 400), ("BCP235", 235, 400), ("BCP325", 325, 490),
            ("STK400", 235, 400), ("STK490", 315, 490),
            ("STKR400", 245, 400), ("STKR490", 325, 490)
        ]
        for jname, jfy, jfu in jis_steels:
            self._add(MaterialProperties(
                name=jname, standard="JIS", grade=jname, material_type="STEEL",
                density=7850, yield_strength=jfy, tensile_strength=jfu,
                elastic_modulus=205000, poisson_ratio=0.3, thermal_expansion=1.2e-5, color_code="#808080"
            ))

        # =====================================================================
        # 4. Australian & New Zealand Standards (AS/NZS 3678, 3679.1, 1163)
        # =====================================================================
        aus_steels = [
            ("250", 250, 410), ("300", 300, 440), ("300PLUS", 320, 440),
            ("350", 350, 480), ("400", 400, 520), ("450", 450, 550),
            ("C250", 250, 320), ("C350", 350, 430), ("C450", 450, 500)
        ]
        for aname, afy, afu in aus_steels:
            self._add(MaterialProperties(
                name=aname, standard="AS/NZS", grade=f"Grade {aname}", material_type="STEEL",
                density=7850, yield_strength=afy, tensile_strength=afu,
                elastic_modulus=200000, poisson_ratio=0.3, thermal_expansion=1.2e-5, color_code="#808080"
            ))

        # =====================================================================
        # 5. Stainless Steel (ASTM & EN)
        # =====================================================================
        stainless_grades = [
            ("AISI304", "1.4301", 210, 520, ["1.4301", "X5CrNi18-10", "SUS304"]),
            ("AISI304L", "1.4307", 200, 500, ["1.4307", "X2CrNi18-9", "SUS304L"]),
            ("AISI316", "1.4401", 220, 530, ["1.4401", "X5CrNiMo17-12-2", "SUS316"]),
            ("AISI316L", "1.4404", 240, 550, ["1.4404", "X2CrNiMo17-12-2", "SUS316L"]),
            ("AISI316Ti", "1.4571", 240, 540, ["1.4571", "X6CrNiMoTi17-12-2"]),
            ("AISI321", "1.4541", 220, 520, ["1.4541", "X6CrNiTi18-10"]),
            ("1.4462", "2205 Duplex", 450, 680, ["2205", "X2CrNiMoN22-5-3", "UNS S31803"]),
            ("1.4162", "LDX 2101", 450, 650, ["LDX2101", "UNS S32101"]),
            ("1.4362", "EDX 2304", 400, 630, ["2304", "UNS S32304"]),
            ("1.4410", "2507 Super Duplex", 550, 750, ["2507", "UNS S32750"]),
            ("1.4529", "6Mo", 300, 650, ["Alloy 926", "UNS N08926"]),
            ("1.4000", "AISI 410S", 230, 450, ["AISI410S", "410S"]),
            ("1.4003", "3Cr12", 280, 480, ["3CR12", "1.4003"])
        ]
        for sname, sgrade, sfy, sfu, saliases in stainless_grades:
            self._add(MaterialProperties(
                name=sname, standard="ASTM", grade=sgrade, material_type="STAINLESS",
                density=8000, yield_strength=sfy, tensile_strength=sfu,
                elastic_modulus=200000, poisson_ratio=0.3, thermal_expansion=1.6e-5, color_code="#C0C0C0",
                aliases=saliases
            ))

        # =====================================================================
        # 6. Aluminum Alloys (EN 1999 & AA)
        # =====================================================================
        al_alloys = [
            ("EN AW-6060 T6", 150, 190, 69500, 2700),
            ("EN AW-6061 T6", 240, 290, 70000, 2700),
            ("EN AW-6063 T6", 170, 215, 69500, 2700),
            ("EN AW-6082 T6", 260, 310, 70000, 2700),
            ("EN AW-5083 H111", 125, 275, 71000, 2660),
            ("EN AW-7020 T6", 290, 350, 72000, 2780)
        ]
        for al_name, al_fy, al_fu, al_e, al_rho in al_alloys:
            self._add(MaterialProperties(
                name=al_name, standard="EN", grade=al_name, material_type="ALUMINUM",
                density=al_rho, yield_strength=al_fy, tensile_strength=al_fu,
                elastic_modulus=al_e, poisson_ratio=0.33, thermal_expansion=2.3e-5, color_code="#DCDCDC"
            ))

        # =====================================================================
        # 7. Concrete Materials (Eurocode EN 1992-1-1 & ACI)
        # =====================================================================
        euro_concretes = [
            ("C12/15", 12, 15, 27000), ("C16/20", 16, 20, 29000),
            ("C20/25", 20, 25, 30000), ("C25/30", 25, 30, 31000),
            ("C30/37", 30, 37, 33000), ("C35/45", 35, 45, 34000),
            ("C40/50", 40, 50, 35000), ("C45/55", 45, 55, 36000),
            ("C50/60", 50, 60, 37000), ("C55/67", 55, 67, 38000),
            ("C60/75", 60, 75, 39000), ("C70/85", 70, 85, 41000),
            ("C80/95", 80, 95, 42000), ("C90/105", 90, 105, 44000)
        ]
        for cname, fck, fck_cube, e_c in euro_concretes:
            self._add(MaterialProperties(
                name=cname, standard="EN", grade=cname, material_type="CONCRETE",
                density=2400, yield_strength=fck, tensile_strength=round(fck * 1.25, 1),
                elastic_modulus=e_c, poisson_ratio=0.2, thermal_expansion=1.0e-5, color_code="#A9A9A9"
            ))

        # Lightweight Concretes (EN 1992-1-1)
        light_concretes = [
            ("LC12/13", 12, 13, 16000, 1600), ("LC16/18", 16, 18, 18000, 1600),
            ("LC20/22", 20, 22, 20000, 1700), ("LC25/28", 25, 28, 22000, 1750),
            ("LC30/33", 30, 33, 24000, 1800), ("LC35/38", 35, 38, 25000, 1800),
            ("LC40/44", 40, 44, 27000, 1850), ("LC50/55", 50, 55, 30000, 1900)
        ]
        for lcname, lcfck, lcfck_cube, lce, lcrho in light_concretes:
            self._add(MaterialProperties(
                name=lcname, standard="EN", grade=lcname, material_type="CONCRETE",
                density=lcrho, yield_strength=lcfck, tensile_strength=round(lcfck * 1.2, 1),
                elastic_modulus=lce, poisson_ratio=0.2, thermal_expansion=0.8e-5, color_code="#C0C0C0"
            ))

        # ACI Imperial Concretes
        aci_concretes = [
            ("2500 PSI", 17.2, 20.7, 20000),
            ("3000 PSI", 20.7, 24.8, 22000), ("3500 PSI", 24.1, 29.0, 23500),
            ("4000 PSI", 27.6, 33.1, 25000), ("4500 PSI", 31.0, 37.2, 26500),
            ("5000 PSI", 34.5, 41.4, 28000), ("6000 PSI", 41.4, 49.7, 31000),
            ("7000 PSI", 48.3, 58.0, 33000), ("8000 PSI", 55.2, 66.2, 35000),
            ("10000 PSI", 69.0, 82.7, 39000)
        ]
        for ac_name, ac_fy, ac_fu, ac_e in aci_concretes:
            self._add(MaterialProperties(
                name=ac_name, standard="ACI", grade=ac_name, material_type="CONCRETE",
                density=2400, yield_strength=ac_fy, tensile_strength=ac_fu,
                elastic_modulus=ac_e, poisson_ratio=0.2, thermal_expansion=1.0e-5, color_code="#A9A9A9"
            ))

        self._add(MaterialProperties(
            name="Grout", standard="GENERIC", grade="Non-shrink Grout", material_type="CONCRETE",
            density=2200, yield_strength=40, tensile_strength=50,
            elastic_modulus=28000, poisson_ratio=0.2, thermal_expansion=1.0e-5, color_code="#BEBEBE"
        ))
        self._add(MaterialProperties(
            name="Existing_Concrete", standard="GENERIC", grade="Existing Concrete", material_type="CONCRETE",
            density=2350, yield_strength=20, tensile_strength=25,
            elastic_modulus=25000, poisson_ratio=0.2, thermal_expansion=1.0e-5, color_code="#9E9E9E"
        ))
        self._add(MaterialProperties(
            name="Concrete_Undefined", standard="GENERIC", grade="Undefined Concrete", material_type="CONCRETE",
            density=2400, yield_strength=25, tensile_strength=30,
            elastic_modulus=30000, poisson_ratio=0.2, thermal_expansion=1.0e-5, color_code="#A9A9A9"
        ))

        # =====================================================================
        # 8. Reinforcement Steel (Rebar) - Global Standards
        # =====================================================================
        rebars = [
            ("B500A", "EN", 500, 525), ("B500B", "EN", 500, 550), ("B500C", "EN", 500, 575),
            ("B500K", "EN", 500, 550), ("B500P", "EN", 500, 550),
            ("B450C", "EN", 450, 540), ("B550B", "EN", 550, 600),
            ("A400H", "EN", 400, 500), ("A500HW", "EN", 500, 580), ("A600H", "EN", 600, 700),
            ("Grade 40", "ASTM", 280, 420), ("Grade 60", "ASTM", 420, 620),
            ("Grade 75", "ASTM", 520, 690), ("Grade 80", "ASTM", 550, 725),
            ("Grade 100", "ASTM", 690, 790), ("Grade 120", "ASTM", 830, 930),
            ("300R", "CSA", 300, 450), ("400R", "CSA", 400, 540), ("500R", "CSA", 500, 650),
            ("400W", "CSA", 400, 540), ("500W", "CSA", 500, 650),
            ("250N", "AS/NZS", 250, 375), ("300E", "AS/NZS", 300, 440),
            ("500L", "AS/NZS", 500, 550), ("500N", "AS/NZS", 500, 575), ("500E", "AS/NZS", 500, 575),
            ("SD295A", "JIS", 295, 440), ("SD295B", "JIS", 295, 440),
            ("SD345", "JIS", 345, 490), ("SD390", "JIS", 390, 560), ("SD490", "JIS", 490, 620)
        ]
        for rname, rstd, rfy, rfu in rebars:
            self._add(MaterialProperties(
                name=rname, standard=rstd, grade=rname, material_type="REBAR",
                density=7850, yield_strength=rfy, tensile_strength=rfu,
                elastic_modulus=200000, poisson_ratio=0.3, thermal_expansion=1.2e-5, color_code="#8B4513"
            ))

        # =====================================================================
        # 9. Timber, Glulam & Engineered Wood (EN 338, EN 14080)
        # =====================================================================
        softwood_timbers = [
            ("C14", 14, 16, 7000, 350), ("C16", 16, 17, 8000, 370),
            ("C18", 18, 18, 9000, 380), ("C20", 20, 19, 9500, 390),
            ("C22", 22, 20, 10000, 410), ("C24", 24, 21, 11000, 420),
            ("C27", 27, 22, 11500, 450), ("C30", 30, 24, 12000, 460),
            ("C35", 35, 25, 13000, 480), ("C40", 40, 26, 14000, 500),
            ("C45", 45, 27, 15000, 520), ("C50", 50, 29, 16000, 550)
        ]
        for tname, tfy, tfu, te, trho in softwood_timbers:
            self._add(MaterialProperties(
                name=tname, standard="EN", grade=tname, material_type="TIMBER",
                density=trho, yield_strength=tfy, tensile_strength=tfu,
                elastic_modulus=te, poisson_ratio=0.35, thermal_expansion=5.0e-6, color_code="#DEB887"
            ))

        hardwood_timbers = [
            ("D18", 18, 18, 9500, 570), ("D24", 24, 21, 10000, 580),
            ("D30", 30, 24, 11000, 640), ("D35", 35, 25, 12000, 670),
            ("D40", 40, 26, 13000, 700), ("D50", 50, 29, 14000, 780),
            ("D60", 60, 32, 17000, 840), ("D70", 70, 34, 20000, 1080)
        ]
        for tname, tfy, tfu, te, trho in hardwood_timbers:
            self._add(MaterialProperties(
                name=tname, standard="EN", grade=tname, material_type="TIMBER",
                density=trho, yield_strength=tfy, tensile_strength=tfu,
                elastic_modulus=te, poisson_ratio=0.35, thermal_expansion=5.0e-6, color_code="#CD853F"
            ))

        glulams = [
            ("GL20h", 20, 20, 8400, 370), ("GL22h", 22, 22, 10500, 410),
            ("GL24h", 24, 24, 11500, 420), ("GL26h", 26, 26, 12000, 440),
            ("GL28h", 28, 28, 12600, 460), ("GL30h", 30, 30, 13000, 480),
            ("GL32h", 32, 32, 14200, 490),
            ("GL20c", 20, 20, 8400, 355), ("GL22c", 22, 22, 10400, 380),
            ("GL24c", 24, 24, 11000, 385), ("GL26c", 26, 26, 11500, 400),
            ("GL28c", 28, 28, 12500, 425), ("GL30c", 30, 30, 13000, 430),
            ("GL32c", 32, 32, 13500, 440),
            ("CLT-C24", 24, 24, 11000, 420), ("CLT-C30", 30, 30, 12000, 460),
            ("Wood", 20, 20, 10000, 500), ("Plywood", 15, 25, 6000, 650),
            ("Timber_Undefined", 20, 20, 10000, 600)
        ]
        for tname, tfy, tfu, te, trho in glulams:
            self._add(MaterialProperties(
                name=tname, standard="EN", grade=tname, material_type="TIMBER",
                density=trho, yield_strength=tfy, tensile_strength=tfu,
                elastic_modulus=te, poisson_ratio=0.35, thermal_expansion=5.0e-6, color_code="#D2B48C"
            ))

        # =====================================================================
        # 10. Miscellaneous Building & Insulation Materials
        # =====================================================================
        miscs = [
            ("Formwork_Undefined", 0, 0, 1000, 600),
            ("Zero_weight", 0, 0, 1000, 0),
            ("Mineral_wool", 0, 0, 50, 30),
            ("Insulation_soft", 0, 0, 50, 40),
            ("Insulation_hard", 0, 0, 100, 100),
            ("Gypsum", 0, 5, 2500, 800),
            ("Zn", 150, 200, 110000, 7140),
            ("Bitumen", 0, 0, 1000, 1300),
            ("Elastic putty", 0, 0, 500, 1200),
            ("EPDM", 0, 10, 500, 1400),
            ("Neoprene", 0, 15, 800, 1400),
            ("Tiles", 0, 20, 15000, 2000),
            ("Polyurethane", 0, 5, 100, 50),
            ("Polystyrene", 0, 3, 50, 50),
            ("Steel_Undefined", 355, 510, 210000, 7850),
            ("Misc_Undefined", 0, 0, 1000, 1000),
            ("Reinforcement_undefined", 500, 550, 200000, 7850),
            ("Existing_Steel", 235, 360, 210000, 7850)
        ]
        for mname, mfy, mfu, me, mrho in miscs:
            self._add(MaterialProperties(
                name=mname, standard="GENERIC", grade=mname, material_type="MISC",
                density=mrho, yield_strength=mfy, tensile_strength=mfu,
                elastic_modulus=me, poisson_ratio=0.3, thermal_expansion=1.0e-5, color_code="#D3D3D3"
            ))

    def _load_environment_materials(self) -> None:
        """
        Dynamically discovers and loads native Tekla matdb.bin from environment paths.
        """
        if self._matdb_reader is None:
            return

        env_mats = self._matdb_reader.find_and_load_environment_materials()
        for upper_name, data in env_mats.items():
            mat = MaterialProperties(
                name=data["name"],
                standard=data.get("standard", "GENERIC"),
                grade=data.get("grade", data["name"]),
                material_type=data.get("material_type", "STEEL"),
                density=data.get("density", 7850.0),
                yield_strength=data.get("yield_strength", 355.0),
                tensile_strength=data.get("tensile_strength", 510.0),
                elastic_modulus=data.get("elastic_modulus", 210000.0),
                poisson_ratio=data.get("poisson_ratio", 0.3),
                thermal_expansion=data.get("thermal_expansion", 1.2e-5),
                color_code=data.get("color_code", "#808080"),
                aliases=data.get("aliases", []),
                source="TEKLA_MATDB"
            )
            self._add(mat)

    def _add(self, material: MaterialProperties) -> None:
        """
        Registers a material and all its aliases into the catalog.
        """
        upper_name = material.name.strip().upper()
        self._materials[upper_name] = material

        # Register aliases
        for alias in material.aliases:
            clean_alias = alias.strip().upper()
            self._alias_map[clean_alias] = upper_name

    def load_custom_matdb_file(self, file_path: str) -> int:
        """
        Loads an external matdb.bin file into the catalog.
        Returns count of materials loaded.
        """
        if self._matdb_reader is None:
            return 0
        parsed = self._matdb_reader.parse_matdb_bin(file_path)
        count = 0
        for upper_name, data in parsed.items():
            mat = MaterialProperties(
                name=data["name"],
                standard=data.get("standard", "GENERIC"),
                grade=data.get("grade", data["name"]),
                material_type=data.get("material_type", "STEEL"),
                density=data.get("density", 7850.0),
                yield_strength=data.get("yield_strength", 355.0),
                tensile_strength=data.get("tensile_strength", 510.0),
                elastic_modulus=data.get("elastic_modulus", 210000.0),
                poisson_ratio=data.get("poisson_ratio", 0.3),
                thermal_expansion=data.get("thermal_expansion", 1.2e-5),
                color_code=data.get("color_code", "#808080"),
                aliases=data.get("aliases", []),
                source="TEKLA_MATDB"
            )
            self._add(mat)
            count += 1
        return count

    def get_material(self, name: str) -> Optional[MaterialProperties]:
        """
        Retrieves material properties by name or alias (case-insensitive).
        Supports direct match, alias map, and whitespace/hyphen normalization.
        """
        if not name:
            return None
        upper_name = name.strip().upper()

        # 1. Direct match
        if upper_name in self._materials:
            return self._materials[upper_name]

        # 2. Alias match
        if upper_name in self._alias_map:
            target_name = self._alias_map[upper_name]
            return self._materials.get(target_name)

        # 3. Normalized matching (ignoring spaces, hyphens, underscores)
        norm_key = re.sub(r'[\s\-_]', '', upper_name)
        for k, mat in self._materials.items():
            if re.sub(r'[\s\-_]', '', k) == norm_key:
                return mat

        for alias, target in self._alias_map.items():
            if re.sub(r'[\s\-_]', '', alias) == norm_key:
                return self._materials.get(target)

        return None

    def get_materials_by_type(self, material_type: str) -> List[MaterialProperties]:
        """
        Returns all materials matching the specified category ('STEEL', 'CONCRETE', etc.).
        """
        mt = material_type.strip().upper()
        return [m for m in self._materials.values() if m.material_type == mt]

    def get_all_materials(self) -> List[MaterialProperties]:
        """
        Returns all registered materials sorted by name.
        """
        return sorted(list(self._materials.values()), key=lambda m: m.name)

    def search_materials(self, query: str, limit: int = 150) -> List[MaterialProperties]:
        """
        Searches materials by substring across name, grade, standard, and aliases.
        """
        q = query.strip().upper()
        if not q:
            return self.get_all_materials()[:limit]

        results = []
        for mat in self._materials.values():
            if (q in mat.name.upper() or
                q in mat.grade.upper() or
                q in mat.standard.upper() or
                any(q in a.upper() for a in mat.aliases)):
                results.append(mat)
                if len(results) >= limit:
                    break
        return results

    def get_default_steel(self) -> MaterialProperties:
        mat = self.get_material("A992")
        if not mat:
            mat = self.get_material("S355JR")
        if not mat:
            mat = self.get_materials_by_type("STEEL")[0]
        return mat

    def get_default_concrete(self) -> MaterialProperties:
        mat = self.get_material("C30/37")
        if not mat:
            mat = self.get_materials_by_type("CONCRETE")[0]
        return mat

    def get_default_rebar(self) -> MaterialProperties:
        mat = self.get_material("B500B")
        if not mat:
            mat = self.get_material("Grade 60")
        if not mat:
            mat = self.get_materials_by_type("REBAR")[0]
        return mat

    def get_default_timber(self) -> MaterialProperties:
        mat = self.get_material("C24")
        if not mat:
            mat = self.get_materials_by_type("TIMBER")[0]
        return mat


# Global singleton instance of the material catalog
catalog = MaterialCatalog()
