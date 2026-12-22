"""
IFC4 Exporter using IfcOpenShell.
Provides the IfcExporter class to export OpenBIM model data to standard IFC4 files.
"""
import math
import uuid
from datetime import datetime
from typing import Any, Dict, List, Tuple, Optional

try:
    import ifcopenshell
except ImportError:
    ifcopenshell = None

def create_guid() -> str:
    """Create a new globally unique identifier (GUID) for IFC elements."""
    if ifcopenshell is None:
        raise ImportError("ifcopenshell is required to generate IFC GUIDs.")
    return ifcopenshell.guid.compress(uuid.uuid1().hex)

class IfcExporter:
    """Export OpenBIM model to IFC4 format using IfcOpenShell."""
    
    def __init__(self, schema: str = 'IFC4'):
        if ifcopenshell is None:
            raise ImportError("ifcopenshell library is not installed. Please install it to use IfcExporter.")
        self.schema = schema
        self.file: Optional['ifcopenshell.file'] = None
        self.owner_history = None
        self.project = None
        self.site = None
        self.building = None
        self.storey = None
        self.context = None
        self.body_context = None
        self._materials: Dict[str, Any] = {}
        self._profiles: Dict[str, Any] = {}
        self._next_id = 1
    
    def create_new_file(self, project_name: str = 'OpenBIM Project',
                        organization: str = 'K2 OpenBIM',
                        author: str = 'K2 OpenBIM Engine') -> None:
        """Initialize a new IFC file with project hierarchy."""
        import ifcopenshell
        self.file = ifcopenshell.file(schema=self.schema)
        
        # Create OwnerHistory
        self._create_owner_history(organization, author)
        
        # Create Units
        unit_assignment = self._create_units()
        
        # Create Context
        self.body_context = self._create_geometric_context()
        
        # Create Project
        self.project = self.file.createIfcProject(
            create_guid(), self.owner_history, project_name, None, None, None, None,
            [self.context], unit_assignment
        )
        
        # Create Site
        site_placement = self._create_placement()
        self.site = self.file.createIfcSite(
            create_guid(), self.owner_history, "Default Site", None, None, site_placement, None, None,
            "ELEMENT", None, None, None, None, None
        )
        self.file.createIfcRelAggregates(create_guid(), self.owner_history, "Project Container", None, self.project, [self.site])
        
        # Create Building
        building_placement = self._create_placement()
        self.building = self.file.createIfcBuilding(
            create_guid(), self.owner_history, "Default Building", None, None, building_placement, None, None,
            "ELEMENT", None, None, None
        )
        self.file.createIfcRelAggregates(create_guid(), self.owner_history, "Site Container", None, self.site, [self.building])
        
        # Create Storey
        storey_placement = self._create_placement()
        self.storey = self.file.createIfcBuildingStorey(
            create_guid(), self.owner_history, "Default Storey", None, None, storey_placement, None, None,
            "ELEMENT", 0.0
        )
        self.file.createIfcRelAggregates(create_guid(), self.owner_history, "Building Container", None, self.building, [self.storey])
    
    def _create_owner_history(self, org_name: str, author: str):
        """Create IfcOwnerHistory with application info."""
        person = self.file.createIfcPerson(None, 'OpenBIM', author)
        org = self.file.createIfcOrganization(None, org_name)
        person_org = self.file.createIfcPersonAndOrganization(person, org)
        app = self.file.createIfcApplication(org, '1.0', 'K2 OpenBIM Engine', 'OpenBIM')
        timestamp = int(datetime.now().timestamp())
        self.owner_history = self.file.createIfcOwnerHistory(
            person_org, app, None, 'READWRITE', None, None, None, timestamp
        )
    
    def _create_units(self):
        """Create SI units: MILLIMETRE for length, RADIAN for angles."""
        length = self.file.createIfcSIUnit(None, 'LENGTHUNIT', 'MILLI', 'METRE')
        area = self.file.createIfcSIUnit(None, 'AREAUNIT', None, 'SQUARE_METRE')
        volume = self.file.createIfcSIUnit(None, 'VOLUMEUNIT', None, 'CUBIC_METRE')
        angle = self.file.createIfcSIUnit(None, 'PLANEANGLEUNIT', None, 'RADIAN')
        unit_assignment = self.file.createIfcUnitAssignment([length, area, volume, angle])
        return unit_assignment
    
    def _create_geometric_context(self):
        """Create 3D geometric representation context."""
        origin = self.file.createIfcCartesianPoint((0.0, 0.0, 0.0))
        z_dir = self.file.createIfcDirection((0.0, 0.0, 1.0))
        x_dir = self.file.createIfcDirection((1.0, 0.0, 0.0))
        world_cs = self.file.createIfcAxis2Placement3D(origin, z_dir, x_dir)
        self.context = self.file.createIfcGeometricRepresentationContext(
            'Model', 'Model', 3, 1.e-5, world_cs, None
        )
        body_context = self.file.createIfcGeometricRepresentationSubContext(
            'Body', 'Model', None, None, None, None, self.context, None, 'MODEL_VIEW', None
        )
        return body_context
    
    def _get_or_create_material(self, material_name: str) -> Any:
        """Get existing or create new IfcMaterial."""
        if material_name not in self._materials:
            mat = self.file.createIfcMaterial(material_name)
            self._materials[material_name] = mat
        return self._materials[material_name]
    
    def _create_i_profile(self, name: str, d: float, bf: float, 
                          tf: float, tw: float, r: float = 0) -> Any:
        """Create IfcIShapeProfileDef."""
        if name in self._profiles:
            return self._profiles[name]
        profile = self.file.createIfcIShapeProfileDef(
            'AREA', name, None, bf, d, tw, tf, r
        )
        self._profiles[name] = profile
        return profile
    
    def _create_placement(self, x: float = 0.0, y: float = 0.0, z: float = 0.0,
                          dir_x: Tuple[float, float, float] = (1.0, 0.0, 0.0),
                          dir_z: Tuple[float, float, float] = (0.0, 0.0, 1.0)) -> Any:
        """Create IfcLocalPlacement."""
        origin = self.file.createIfcCartesianPoint((float(x), float(y), float(z)))
        z_direction = self.file.createIfcDirection((float(dir_z[0]), float(dir_z[1]), float(dir_z[2])))
        x_direction = self.file.createIfcDirection((float(dir_x[0]), float(dir_x[1]), float(dir_x[2])))
        axis2 = self.file.createIfcAxis2Placement3D(origin, z_direction, x_direction)
        placement = self.file.createIfcLocalPlacement(None, axis2)
        return placement
    
    def _create_extruded_solid(self, profile, length: float,
                               direction: Tuple[float, float, float] = (0.0, 0.0, 1.0)) -> Any:
        """Create IfcExtrudedAreaSolid from profile and length."""
        origin = self.file.createIfcCartesianPoint((0.0, 0.0, 0.0))
        z = self.file.createIfcDirection((0.0, 0.0, 1.0))
        x = self.file.createIfcDirection((1.0, 0.0, 0.0))
        position = self.file.createIfcAxis2Placement3D(origin, z, x)
        extrude_dir = self.file.createIfcDirection((float(direction[0]), float(direction[1]), float(direction[2])))
        solid = self.file.createIfcExtrudedAreaSolid(profile, position, extrude_dir, float(length))
        return solid
        
    def _calculate_vector_length(self, p1: Tuple[float, float, float], p2: Tuple[float, float, float]) -> float:
        return math.sqrt(sum((a - b) ** 2 for a, b in zip(p1, p2)))
        
    def _calculate_direction(self, p1: Tuple[float, float, float], p2: Tuple[float, float, float], length: float) -> Tuple[float, float, float]:
        if length == 0:
            return (0.0, 0.0, 1.0)
        return ((p2[0]-p1[0])/length, (p2[1]-p1[1])/length, (p2[2]-p1[2])/length)
    
    @staticmethod
    def _ortho_ref_x(dir_z: Tuple[float, float, float]) -> Tuple[float, float, float]:
        """Compute a unit vector strictly orthogonal to dir_z for IfcAxis2Placement3D."""
        ref = (0.0, 0.0, 1.0) if abs(dir_z[2]) < 0.9 else (1.0, 0.0, 0.0)
        dot = ref[0] * dir_z[0] + ref[1] * dir_z[1] + ref[2] * dir_z[2]
        vx, vy, vz = ref[0] - dir_z[0] * dot, ref[1] - dir_z[1] * dot, ref[2] - dir_z[2] * dot
        mag = math.sqrt(vx * vx + vy * vy + vz * vz)
        if mag < 1e-12:
            return (1.0, 0.0, 0.0)
        return (vx / mag, vy / mag, vz / mag)

    def export_beam(self, beam_data: Dict[str, Any]) -> Any:
        """Export a structural beam to IFC."""
        name = beam_data.get('name', 'Beam')
        profile_name = beam_data.get('profile', 'UnknownProfile')
        mat_name = beam_data.get('material', 'Steel')
        
        sp = beam_data.get('start_point', (0.0, 0.0, 0.0))
        ep = beam_data.get('end_point', (1000.0, 0.0, 0.0))
        
        length = self._calculate_vector_length(sp, ep)
        if length < 1e-6:
            return None
        dir_z = self._calculate_direction(sp, ep, length)
        dir_x = self._ortho_ref_x(dir_z)
            
        profile = self._create_i_profile(
            profile_name, 
            beam_data.get('profile_d', 200.0), 
            beam_data.get('profile_bf', 100.0),
            beam_data.get('profile_tf', 10.0), 
            beam_data.get('profile_tw', 6.0)
        )
        
        solid = self._create_extruded_solid(profile, length)
        
        shape_rep = self.file.createIfcShapeRepresentation(
            self.body_context, 'Body', 'SweptSolid', [solid]
        )
        product_rep = self.file.createIfcProductDefinitionShape(None, None, [shape_rep])
        
        placement = self._create_placement(sp[0], sp[1], sp[2], dir_x, dir_z)
        
        beam = self.file.createIfcBeam(
            create_guid(), self.owner_history, name, None, None, placement, product_rep, create_guid(), None
        )
        
        material = self._get_or_create_material(mat_name)
        self.file.createIfcRelAssociatesMaterial(
            create_guid(), self.owner_history, None, None, [beam], material
        )
        
        self.file.createIfcRelContainedInSpatialStructure(
            create_guid(), self.owner_history, None, None, [beam], self.storey
        )
        
        if 'class' in beam_data or 'part_mark' in beam_data:
            props = {}
            if 'class' in beam_data:
                props['Reference'] = str(beam_data['class'])
            if 'part_mark' in beam_data:
                props['PartMark'] = str(beam_data['part_mark'])
            self.add_property_set(beam, "Pset_BeamCommon", props)
            
        return beam
    
    def export_column(self, column_data: Dict[str, Any]) -> Any:
        """Export a structural column to IFC."""
        name = column_data.get('name', 'Column')
        profile_name = column_data.get('profile', 'UnknownProfile')
        mat_name = column_data.get('material', 'Steel')
        
        sp = column_data.get('start_point', (0.0, 0.0, 0.0))
        ep = column_data.get('end_point', (0.0, 0.0, 3000.0))
        
        length = self._calculate_vector_length(sp, ep)
        if length < 1e-6:
            return None
        dir_z = self._calculate_direction(sp, ep, length)
        dir_x = self._ortho_ref_x(dir_z)
        
        profile = self._create_i_profile(
            profile_name, 
            column_data.get('profile_d', 200.0), 
            column_data.get('profile_bf', 200.0),
            column_data.get('profile_tf', 10.0), 
            column_data.get('profile_tw', 10.0)
        )
        
        solid = self._create_extruded_solid(profile, length)
        shape_rep = self.file.createIfcShapeRepresentation(self.body_context, 'Body', 'SweptSolid', [solid])
        product_rep = self.file.createIfcProductDefinitionShape(None, None, [shape_rep])
        placement = self._create_placement(sp[0], sp[1], sp[2], dir_x, dir_z)
        
        column = self.file.createIfcColumn(
            create_guid(), self.owner_history, name, None, None, placement, product_rep, create_guid()
        )
        
        material = self._get_or_create_material(mat_name)
        self.file.createIfcRelAssociatesMaterial(create_guid(), self.owner_history, None, None, [column], material)
        self.file.createIfcRelContainedInSpatialStructure(create_guid(), self.owner_history, None, None, [column], self.storey)
        
        return column
    
    def export_plate(self, plate_data: Dict[str, Any]) -> Any:
        """Export a plate to IFC as IfcPlate."""
        name = plate_data.get('name', 'Plate')
        thickness = plate_data.get('thickness', 10.0)
        mat_name = plate_data.get('material', 'Steel')
        contour_points = plate_data.get('contour_points', [(0.0,0.0,0.0), (100.0,0.0,0.0), (100.0,100.0,0.0), (0.0,100.0,0.0)])
        
        if len(contour_points) < 3:
            return None
            
        pts = [self.file.createIfcCartesianPoint((float(p[0]), float(p[1]), 0.0)) for p in contour_points]
        polyline = self.file.createIfcPolyline(pts)
        profile = self.file.createIfcArbitraryClosedProfileDef('AREA', name, polyline)
        
        solid = self._create_extruded_solid(profile, thickness, (0.0, 0.0, 1.0))
        shape_rep = self.file.createIfcShapeRepresentation(self.body_context, 'Body', 'SweptSolid', [solid])
        product_rep = self.file.createIfcProductDefinitionShape(None, None, [shape_rep])
        
        # Base placement on first point
        base_p = contour_points[0]
        placement = self._create_placement(base_p[0], base_p[1], base_p[2])
        
        plate = self.file.createIfcPlate(
            create_guid(), self.owner_history, name, None, None, placement, product_rep, create_guid()
        )
        
        material = self._get_or_create_material(mat_name)
        self.file.createIfcRelAssociatesMaterial(create_guid(), self.owner_history, None, None, [plate], material)
        self.file.createIfcRelContainedInSpatialStructure(create_guid(), self.owner_history, None, None, [plate], self.storey)
        
        return plate
    
    def export_bolt(self, bolt_data: Dict[str, Any]) -> Any:
        """Export a bolt as IfcMechanicalFastener."""
        name = bolt_data.get('name', 'Bolt')
        sp = bolt_data.get('point', (0.0, 0.0, 0.0))
        
        placement = self._create_placement(sp[0], sp[1], sp[2])
        
        fastener = self.file.createIfcMechanicalFastener(
            create_guid(), self.owner_history, name, None, None, placement, None, create_guid()
        )
        self.file.createIfcRelContainedInSpatialStructure(create_guid(), self.owner_history, None, None, [fastener], self.storey)
        
        return fastener
    
    def add_property_set(self, element, pset_name: str, properties: Dict[str, Any]) -> None:
        """Add an IfcPropertySet to an element."""
        props = []
        for key, value in properties.items():
            if isinstance(value, float):
                prop = self.file.createIfcPropertySingleValue(
                    key, None, self.file.create_entity('IfcReal', float(value)), None
                )
            elif isinstance(value, str):
                prop = self.file.createIfcPropertySingleValue(
                    key, None, self.file.create_entity('IfcLabel', str(value)), None
                )
            elif isinstance(value, bool):
                prop = self.file.createIfcPropertySingleValue(
                    key, None, self.file.create_entity('IfcBoolean', bool(value)), None
                )
            else:
                continue
            props.append(prop)
            
        pset = self.file.createIfcPropertySet(
            create_guid(), self.owner_history, pset_name, None, props
        )
        self.file.createIfcRelDefinesByProperties(
            create_guid(), self.owner_history, None, None, [element], pset
        )
    
    def export_model(self, model_data: Dict[str, Any], output_path: str) -> str:
        """Export complete model to IFC file."""
        self.create_new_file(
            project_name=model_data.get('project_name', 'OpenBIM Project')
        )
        for beam in model_data.get('beams', []):
            self.export_beam(beam)
        for column in model_data.get('columns', []):
            self.export_column(column)
        for plate in model_data.get('plates', []):
            self.export_plate(plate)
        for bolt in model_data.get('bolts', []):
            self.export_bolt(bolt)
        self.file.write(output_path)
        return output_path
    
    def export_scene_objects(self, scene_objects: List[Dict[str, Any]], project_name: str = 'Nextructures Model') -> int:
        """Populate this IFC file from normalized scene object dicts. Returns exported entity count."""
        if self.file is None:
            self.create_new_file(project_name=project_name)
        exported = 0
        for obj in scene_objects:
            if not isinstance(obj, dict):
                continue
            otype = str(obj.get('type', 'BEAM') or 'BEAM').upper()
            dims = obj.get('dims') if isinstance(obj.get('dims'), dict) else {}
            cx = float(obj.get('cx', 0.0) or 0.0)
            cy = float(obj.get('cy', 0.0) or 0.0)
            cz = float(obj.get('cz', 0.0) or 0.0)
            dx = abs(float(obj.get('dx', 300.0) or 300.0))
            dy = abs(float(obj.get('dy', 300.0) or 300.0))
            dz = abs(float(obj.get('dz', 300.0) or 300.0))
            sp = obj.get('start_point')
            ep = obj.get('end_point')

            if otype in ('BOLT', 'BOLT_GROUP', 'BOLTGROUP', 'BOLTARRAY'):
                pt = tuple(sp) if isinstance(sp, (list, tuple)) and len(sp) == 3 else (cx, cy, cz)
                if self.export_bolt({'name': obj.get('name', 'Bolt'), 'point': pt}):
                    exported += 1
            elif otype in ('WELD', 'SHOP_WELD', 'SITE_WELD', 'FITTING', 'CUT', 'CUTPLANE'):
                continue
            elif 'PLATE' in otype or otype in ('SLAB', 'BASEPLATE', 'ENDPLATE', 'GUSSET', 'STIFFENER'):
                contour = obj.get('contour_points')
                if not (isinstance(contour, list) and len(contour) >= 3):
                    hx, hy = max(10.0, dx / 2.0), max(10.0, dy / 2.0)
                    contour = [
                        (cx - hx, cy - hy, cz),
                        (cx + hx, cy - hy, cz),
                        (cx + hx, cy + hy, cz),
                        (cx - hx, cy + hy, cz),
                    ]
                thickness = float(obj.get('thickness', dims.get('thickness', dz if dz > 0 else 10.0)) or 10.0)
                if self.export_plate({
                    'name': obj.get('name', 'Plate'),
                    'material': obj.get('material', 'S355JR'),
                    'thickness': thickness,
                    'contour_points': contour,
                }):
                    exported += 1
            elif 'COLUMN' in otype or otype == 'FOOTING':
                if not (isinstance(sp, (list, tuple)) and len(sp) == 3 and isinstance(ep, (list, tuple)) and len(ep) == 3):
                    sp, ep = (cx, cy, cz - dz / 2.0), (cx, cy, cz + dz / 2.0)
                d = float(dims.get('depth', dims.get('h', 200.0)) or 200.0)
                bf = float(dims.get('width', dims.get('b', 200.0)) or 200.0)
                tf = float(dims.get('flange_thickness', dims.get('tf', max(6.0, d * 0.05))) or 10.0)
                tw = float(dims.get('web_thickness', dims.get('tw', max(4.0, bf * 0.03))) or 8.0)
                if self.export_column({
                    'name': obj.get('name', 'Column'),
                    'profile': obj.get('profile', 'HEA200'),
                    'material': obj.get('material', 'S355JR'),
                    'start_point': tuple(sp),
                    'end_point': tuple(ep),
                    'profile_d': d, 'profile_bf': bf, 'profile_tf': tf, 'profile_tw': tw,
                }):
                    exported += 1
            else:
                if not (isinstance(sp, (list, tuple)) and len(sp) == 3 and isinstance(ep, (list, tuple)) and len(ep) == 3):
                    sp, ep = (cx - dx / 2.0, cy, cz), (cx + dx / 2.0, cy, cz)
                d = float(dims.get('depth', dims.get('h', max(100.0, dz))) or 200.0)
                bf = float(dims.get('width', dims.get('b', max(80.0, dy))) or 100.0)
                tf = float(dims.get('flange_thickness', dims.get('tf', max(6.0, d * 0.05))) or 10.0)
                tw = float(dims.get('web_thickness', dims.get('tw', max(4.0, bf * 0.03))) or 6.0)
                if self.export_beam({
                    'name': obj.get('name', 'Beam'),
                    'profile': obj.get('profile', 'IPE200'),
                    'material': obj.get('material', 'S355JR'),
                    'start_point': tuple(sp),
                    'end_point': tuple(ep),
                    'profile_d': d, 'profile_bf': bf, 'profile_tf': tf, 'profile_tw': tw,
                    'class': str(obj.get('class', '1')),
                    'part_mark': str(obj.get('part_mark', '')),
                }):
                    exported += 1
        return exported

    def write(self, output_path: str) -> str:
        """Write the IFC file to disk."""
        if self.file:
            self.file.write(output_path)
        return output_path
