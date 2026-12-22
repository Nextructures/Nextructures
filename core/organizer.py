from typing import Dict, List, Any

class ModelOrganizer:
    @staticmethod
    def _group_by_key(scene_objects: List[Dict[str, Any]], key: str, default: str = "Unassigned") -> Dict[str, List[Dict[str, Any]]]:
        groups = {}
        for obj in scene_objects:
            value = str(obj.get(key, default))
            if value not in groups:
                groups[value] = []
            groups[value].append(obj)
        return groups

    def group_by_type(self, scene_objects: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
        return self._group_by_key(scene_objects, 'type')

    def group_by_profile(self, scene_objects: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
        return self._group_by_key(scene_objects, 'profile')

    def group_by_material(self, scene_objects: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
        return self._group_by_key(scene_objects, 'material')

    def group_by_class(self, scene_objects: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
        return self._group_by_key(scene_objects, 'class')

    def group_by_phase(self, scene_objects: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
        return self._group_by_key(scene_objects, 'phase')

    def generate_summary_report(self, scene_objects: List[Dict[str, Any]]) -> Dict[str, Any]:
        report = {
            "total_objects": len(scene_objects),
            "total_length": 0.0,
            "total_weight": 0.0,
            "by_type": {},
            "by_material": {}
        }
        
        for obj in scene_objects:
            length = float(obj.get("length", 0.0))
            weight = float(obj.get("weight", 0.0))
            
            report["total_length"] += length
            report["total_weight"] += weight
            
            obj_type = str(obj.get("type", "Unassigned"))
            if obj_type not in report["by_type"]:
                report["by_type"][obj_type] = {"count": 0, "length": 0.0, "weight": 0.0}
            report["by_type"][obj_type]["count"] += 1
            report["by_type"][obj_type]["length"] += length
            report["by_type"][obj_type]["weight"] += weight
            
            material = str(obj.get("material", "Unassigned"))
            if material not in report["by_material"]:
                report["by_material"][material] = {"count": 0, "length": 0.0, "weight": 0.0}
            report["by_material"][material]["count"] += 1
            report["by_material"][material]["length"] += length
            report["by_material"][material]["weight"] += weight
            
        return report
