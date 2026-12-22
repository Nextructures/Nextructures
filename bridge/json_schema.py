from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional, Any
import json
import os

@dataclass
class Point3D:
    X: float = 0.0
    Y: float = 0.0
    Z: float = 0.0
    
    def to_tuple(self) -> tuple[float, float, float]:
        return (self.X, self.Y, self.Z)
    
    def distance_to(self, other: Point3D) -> float:
        return ((self.X - other.X)**2 + (self.Y - other.Y)**2 + (self.Z - other.Z)**2) ** 0.5

@dataclass
class StructuralObject:
    Id: int = 0
    GUID: str = ''
    ObjectType: str = ''        # 'Beam', 'PolyBeam', 'ContourPlate', 'Column'
    Name: str = ''
    Profile: str = ''
    Material: str = ''
    Class: str = ''
    Finish: str = ''
    StartPoint: Optional[Point3D] = None
    EndPoint: Optional[Point3D] = None
    ContourPoints: list[Point3D] = field(default_factory=list)
    PartMark: str = ''
    PartNumber: str = ''
    AssemblyNumber: str = ''
    Phase: int = 0
    Length: float = 0.0
    Thickness: float = 0.0
    BeamType: str = ''
    BoltIds: list[int] = field(default_factory=list)
    WeldIds: list[int] = field(default_factory=list)
    BooleanIds: list[int] = field(default_factory=list)
    ReinforcementIds: list[int] = field(default_factory=list)

@dataclass
class BoltGroupData:
    Id: int = 0
    GUID: str = ''
    BoltSize: float = 0.0
    Standard: str = ''
    Type: str = ''
    Tolerance: float = 0.0
    FirstPosition: Optional[Point3D] = None
    SecondPosition: Optional[Point3D] = None
    Positions: list[Point3D] = field(default_factory=list)
    PartToBoltToId: int = 0
    PartToBeBoltedId: int = 0
    ThreadInMaterial: str = ''

@dataclass
class WeldData:
    Id: int = 0
    GUID: str = ''
    MainPartId: int = 0
    SecondaryPartId: int = 0
    SizeAbove: float = 6.0
    SizeBelow: float = 0.0
    TypeAbove: str = 'WELD_TYPE_FILLET'
    ShopWeld: bool = True

@dataclass
class CutPlaneData:
    Id: int = 0
    FatherId: int = 0
    Origin: Optional[Point3D] = None
    AxisX: Optional[Point3D] = None
    AxisY: Optional[Point3D] = None

@dataclass
class FittingData:
    Id: int = 0
    FatherId: int = 0
    Origin: Optional[Point3D] = None
    AxisX: Optional[Point3D] = None
    AxisY: Optional[Point3D] = None

@dataclass
class AssemblyData:
    Id: int = 0
    GUID: str = ''
    AssemblyMark: str = ''
    Type: str = ''
    MainPartId: int = 0
    SecondaryIds: list[int] = field(default_factory=list)
    SubAssemblyIds: list[int] = field(default_factory=list)

@dataclass
class ProjectInfoData:
    Name: str = ''
    Number: str = ''
    Designer: str = ''
    Description: str = ''
    Builder: str = ''
    Location: str = ''
    Address: str = ''
    Town: str = ''
    Region: str = ''
    PostalCode: str = ''
    Country: str = ''
    Info1: str = ''
    Info2: str = ''
    GUID: str = ''

@dataclass
class ModelExportData:
    ConnectionStatus: str = ''
    ProjectInfo: Optional[ProjectInfoData] = None
    StructuralObjects: list[StructuralObject] = field(default_factory=list)
    BoltGroups: list[BoltGroupData] = field(default_factory=list)
    Assemblies: list[AssemblyData] = field(default_factory=list)
    Welds: list[WeldData] = field(default_factory=list)
    CutPlanes: list[CutPlaneData] = field(default_factory=list)
    Fittings: list[FittingData] = field(default_factory=list)
    Errors: list[str] = field(default_factory=list)
    
    @classmethod
    def _parse_point(cls, data: dict[str, Any] | None) -> Optional[Point3D]:
        if not data:
            return None
        return Point3D(
            X=float(data.get('X', 0.0)),
            Y=float(data.get('Y', 0.0)),
            Z=float(data.get('Z', 0.0))
        )

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ModelExportData:
        """Parse dictionary into ModelExportData."""
        project_info_data = data.get('ProjectInfo')
        project_info = None
        if project_info_data:
            project_info = ProjectInfoData(**project_info_data)

        structural_objects = []
        for obj_data in data.get('StructuralObjects', []):
            start_point = cls._parse_point(obj_data.get('StartPoint'))
            end_point = cls._parse_point(obj_data.get('EndPoint'))
            contour_points = [cls._parse_point(p) for p in obj_data.get('ContourPoints', []) if p]
            
            kwargs = {k: v for k, v in obj_data.items() if k not in ('StartPoint', 'EndPoint', 'ContourPoints')}
            structural_objects.append(StructuralObject(
                StartPoint=start_point,
                EndPoint=end_point,
                ContourPoints=contour_points,  # type: ignore
                **kwargs
            ))

        bolt_groups = []
        for bolt_data in data.get('BoltGroups', []):
            first_pos = cls._parse_point(bolt_data.get('FirstPosition'))
            second_pos = cls._parse_point(bolt_data.get('SecondPosition'))
            positions = [cls._parse_point(p) for p in bolt_data.get('Positions', []) if p]
            
            kwargs = {k: v for k, v in bolt_data.items() if k not in ('FirstPosition', 'SecondPosition', 'Positions')}
            bolt_groups.append(BoltGroupData(
                FirstPosition=first_pos,
                SecondPosition=second_pos,
                Positions=positions,  # type: ignore
                **kwargs
            ))

        assemblies = []
        for asm_data in data.get('Assemblies', []):
            assemblies.append(AssemblyData(**asm_data))

        welds = []
        for w_data in data.get('Welds', []):
            welds.append(WeldData(
                Id=int(w_data.get('Id', 0)),
                GUID=str(w_data.get('GUID', '')),
                MainPartId=int(w_data.get('MainPartId', 0)),
                SecondaryPartId=int(w_data.get('SecondaryPartId', 0)),
                SizeAbove=float(w_data.get('SizeAbove', 6.0)),
                SizeBelow=float(w_data.get('SizeBelow', 0.0)),
                TypeAbove=str(w_data.get('TypeAbove', 'WELD_TYPE_FILLET')),
                ShopWeld=bool(w_data.get('ShopWeld', True))
            ))

        cut_planes = []
        for c_data in data.get('CutPlanes', []):
            cut_planes.append(CutPlaneData(
                Id=int(c_data.get('Id', 0)),
                FatherId=int(c_data.get('FatherId', 0)),
                Origin=cls._parse_point(c_data.get('Origin')),
                AxisX=cls._parse_point(c_data.get('AxisX')),
                AxisY=cls._parse_point(c_data.get('AxisY'))
            ))

        fittings = []
        for f_data in data.get('Fittings', []):
            fittings.append(FittingData(
                Id=int(f_data.get('Id', 0)),
                FatherId=int(f_data.get('FatherId', 0)),
                Origin=cls._parse_point(f_data.get('Origin')),
                AxisX=cls._parse_point(f_data.get('AxisX')),
                AxisY=cls._parse_point(f_data.get('AxisY'))
            ))

        return cls(
            ConnectionStatus=data.get('ConnectionStatus', ''),
            ProjectInfo=project_info,
            StructuralObjects=structural_objects,
            BoltGroups=bolt_groups,
            Assemblies=assemblies,
            Welds=welds,
            CutPlanes=cut_planes,
            Fittings=fittings,
            Errors=data.get('Errors', [])
        )

    @classmethod
    def from_json(cls, json_str: str) -> ModelExportData:
        """Parse JSON string from TeklaBridge.exe output."""
        data = json.loads(json_str)
        return cls.from_dict(data)
    
    @classmethod
    def from_file(cls, filepath: str) -> ModelExportData:
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return cls.from_dict(data)
    
    def get_beams(self) -> list[StructuralObject]:
        return [obj for obj in self.StructuralObjects if obj.ObjectType == 'Beam' and not obj.Name.upper() in ('COLUMN', 'COL')]

    def get_columns(self) -> list[StructuralObject]:
        return [obj for obj in self.StructuralObjects if obj.ObjectType in ('Column',) or (obj.ObjectType == 'Beam' and obj.Name.upper() in ('COLUMN', 'COL'))]

    def get_plates(self) -> list[StructuralObject]:
        return [obj for obj in self.StructuralObjects if obj.ObjectType in ('ContourPlate', 'Plate')]

    def get_object_by_id(self, obj_id: int) -> Optional[StructuralObject]:
        for obj in self.StructuralObjects:
            if obj.Id == obj_id:
                return obj
        return None

    def get_assembly_by_id(self, asm_id: int) -> Optional[AssemblyData]:
        for asm in self.Assemblies:
            if asm.Id == asm_id:
                return asm
        return None
