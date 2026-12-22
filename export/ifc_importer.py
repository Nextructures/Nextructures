"""
IFC4 Importer using IfcOpenShell.
Provides the IfcImporter class to import standard IFC4 files and map them to OpenBIM model data.
"""

from typing import Any, Dict, List, Optional

try:
    import ifcopenshell
except ImportError:
    ifcopenshell = None

class IfcImporter:
    """Import IFC4 files and convert to OpenBIM data model."""
    
    def __init__(self):
        if ifcopenshell is None:
            raise ImportError("ifcopenshell library is not installed. Please install it to use IfcImporter.")
        self.file: Optional['ifcopenshell.file'] = None
        self._elements: List[Dict[str, Any]] = []
    
    def open_file(self, filepath: str) -> None:
        """Open and parse an IFC file."""
        import ifcopenshell
        try:
            self.file = ifcopenshell.open(filepath)
        except Exception as e:
            raise RuntimeError(f"Failed to open IFC file at {filepath}: {e}")
    
    def get_project_info(self) -> Dict[str, str]:
        """Extract IfcProject metadata."""
        if not self.file:
            return {}
        projects = self.file.by_type('IfcProject')
        if not projects:
            return {}
        project = projects[0]
        return {
            'name': project.Name or '',
            'description': project.Description or '',
            'guid': project.GlobalId or ''
        }
    
    def get_all_beams(self) -> List[Dict[str, Any]]:
        """Extract all IfcBeam elements with geometry."""
        if not self.file:
            return []
        beams = []
        for beam in self.file.by_type('IfcBeam'):
            data = self._extract_element(beam)
            data['element_type'] = 'BEAM'
            beams.append(data)
        return beams
    
    def get_all_columns(self) -> List[Dict[str, Any]]:
        """Extract all IfcColumn elements with geometry."""
        if not self.file:
            return []
        columns = []
        for col in self.file.by_type('IfcColumn'):
            data = self._extract_element(col)
            data['element_type'] = 'COLUMN'
            columns.append(data)
        return columns
    
    def get_all_plates(self) -> List[Dict[str, Any]]:
        """Extract all IfcPlate elements with geometry."""
        if not self.file:
            return []
        plates = []
        for plate in self.file.by_type('IfcPlate'):
            data = self._extract_element(plate)
            data['element_type'] = 'PLATE'
            plates.append(data)
        return plates
        
    def get_all_fasteners(self) -> List[Dict[str, Any]]:
        """Extract all IfcMechanicalFastener elements."""
        if not self.file:
            return []
        fasteners = []
        for bolt in self.file.by_type('IfcMechanicalFastener'):
            data = self._extract_element(bolt)
            data['element_type'] = 'BOLT'
            fasteners.append(data)
        return fasteners
    
    def _extract_element(self, element: Any) -> Dict[str, Any]:
        """Extract common properties from any IFC element."""
        data = {
            'guid': getattr(element, 'GlobalId', ''),
            'name': getattr(element, 'Name', ''),
            'description': getattr(element, 'Description', ''),
            'material': self._get_material(element),
            'profile': self._get_profile_string(element),
            'placement': self._get_placement(element),
            'properties': self._get_property_sets(element),
        }
        return data
    
    def _get_material(self, element: Any) -> str:
        """Get material name from element associations."""
        if hasattr(element, 'HasAssociations'):
            for assoc in element.HasAssociations:
                if assoc.is_a('IfcRelAssociatesMaterial'):
                    mat_select = assoc.RelatingMaterial
                    if mat_select:
                        if mat_select.is_a('IfcMaterial'):
                            return mat_select.Name or ''
                        elif mat_select.is_a('IfcMaterialProfileSetUsage'):
                            if mat_select.ForProfileSet and mat_select.ForProfileSet.MaterialProfiles:
                                return mat_select.ForProfileSet.MaterialProfiles[0].Material.Name or ''
                        elif mat_select.is_a('IfcMaterialList'):
                            if mat_select.Materials:
                                return mat_select.Materials[0].Name or ''
        return ''
    
    def _get_profile_string(self, element: Any) -> str:
        """Get profile string from representation."""
        if hasattr(element, 'Representation') and element.Representation:
            for rep in element.Representation.Representations:
                if rep.RepresentationIdentifier == 'Body':
                    for item in rep.Items:
                        if item.is_a('IfcExtrudedAreaSolid'):
                            profile = item.SweptArea
                            if profile.is_a('IfcParameterizedProfileDef'):
                                return profile.ProfileName or profile.is_a()
                            elif profile.is_a('IfcArbitraryClosedProfileDef'):
                                return profile.ProfileName or 'ArbitraryClosed'
        return ''
    
    def _get_placement(self, element: Any) -> Dict[str, Any]:
        """Get element placement as dict."""
        placement_data = {
            'location': (0.0, 0.0, 0.0),
            'axis': (0.0, 0.0, 1.0),
            'ref_direction': (1.0, 0.0, 0.0)
        }
        if hasattr(element, 'ObjectPlacement') and element.ObjectPlacement:
            plc = element.ObjectPlacement
            if plc.is_a('IfcLocalPlacement') and plc.RelativePlacement:
                axis2 = plc.RelativePlacement
                if axis2.is_a('IfcAxis2Placement3D'):
                    loc = axis2.Location
                    if loc:
                        coords = loc.Coordinates
                        if len(coords) >= 3:
                            placement_data['location'] = (coords[0], coords[1], coords[2])
                    z_axis = axis2.Axis
                    if z_axis:
                        dirs = z_axis.DirectionRatios
                        if len(dirs) >= 3:
                            placement_data['axis'] = (dirs[0], dirs[1], dirs[2])
                    x_axis = axis2.RefDirection
                    if x_axis:
                        dirs = x_axis.DirectionRatios
                        if len(dirs) >= 3:
                            placement_data['ref_direction'] = (dirs[0], dirs[1], dirs[2])
        return placement_data
    
    def _get_property_sets(self, element: Any) -> Dict[str, Any]:
        """Get all property sets for an element."""
        properties = {}
        if hasattr(element, 'IsDefinedBy'):
            for rel in element.IsDefinedBy:
                if rel.is_a('IfcRelDefinesByProperties'):
                    prop_set = rel.RelatingPropertyDefinition
                    if prop_set and prop_set.is_a('IfcPropertySet'):
                        pset_name = prop_set.Name
                        pset_dict = {}
                        if hasattr(prop_set, 'HasProperties'):
                            for prop in prop_set.HasProperties:
                                if prop.is_a('IfcPropertySingleValue'):
                                    val = prop.NominalValue
                                    if val:
                                        pset_dict[prop.Name] = val.wrappedValue
                        properties[pset_name] = pset_dict
        return properties
    
    def import_all(self) -> Dict[str, Any]:
        """Import entire IFC file into OpenBIM data model."""
        return {
            'project': self.get_project_info(),
            'beams': self.get_all_beams(),
            'columns': self.get_all_columns(),
            'plates': self.get_all_plates(),
            'fasteners': self.get_all_fasteners(),
        }
