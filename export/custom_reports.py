import csv

class CustomReportEngine:
    def generate_material_takeoff_html(self, scene_objects: list, project_name: str) -> str:
        takeoff = {}
        total_weight = 0.0
        
        for obj in scene_objects:
            prof = obj.get("profile", "Unknown")
            mat = obj.get("material", "Unknown")
            key = (prof, mat)
            
            if key not in takeoff:
                takeoff[key] = {"count": 0, "length": 0.0, "weight": 0.0}
            
            takeoff[key]["count"] += 1
            
            if obj.get("type", "").upper() == "COLUMN":
                length = obj.get("dz", 0)
            else:
                length = obj.get("dx", 0)
                
            takeoff[key]["length"] += length
            weight = (length / 1000.0) * 50.0  # approximate 50 kg/m
            takeoff[key]["weight"] += weight
            total_weight += weight
            
        html = f"<html><head><title>Material Takeoff - {project_name}</title></head><body>"
        html += f"<h1>Material Takeoff: {project_name}</h1>"
        html += "<table border='1'><tr><th>Profile</th><th>Material</th><th>Count</th><th>Total Length (mm)</th><th>Total Weight (kg)</th></tr>"
        
        for (prof, mat), data in takeoff.items():
            html += f"<tr><td>{prof}</td><td>{mat}</td><td>{data['count']}</td><td>{data['length']:.2f}</td><td>{data['weight']:.2f}</td></tr>"
            
        html += f"</table><h3>Total Weight: {total_weight:.2f} kg</h3></body></html>"
        return html

    def generate_phase_summary_html(self, scene_objects: list, project_name: str) -> str:
        phase_data = {}
        for obj in scene_objects:
            phase = obj.get("phase", "Phase 1")
            if phase not in phase_data:
                phase_data[phase] = 0
            phase_data[phase] += 1
            
        html = f"<html><head><title>Phase Summary - {project_name}</title></head><body>"
        html += f"<h1>Phase Summary: {project_name}</h1>"
        html += "<table border='1'><tr><th>Phase</th><th>Element Count</th></tr>"
        for phase, count in sorted(phase_data.items()):
            html += f"<tr><td>{phase}</td><td>{count}</td></tr>"
        html += "</table></body></html>"
        return html

    def generate_bolt_schedule_html(self, connections: list) -> str:
        bolt_data = {}
        for conn in connections:
            bolts = conn.get("bolts", [])
            for bolt in bolts:
                dia = bolt.get("diameter", 20)
                length = bolt.get("length", 60)
                grade = bolt.get("grade", "8.8")
                
                key = (dia, length, grade)
                if key not in bolt_data:
                    bolt_data[key] = 0
                bolt_data[key] += 1
                
        html = f"<html><head><title>Bolt Schedule</title></head><body>"
        html += f"<h1>Bolt Schedule</h1>"
        html += "<table border='1'><tr><th>Diameter (mm)</th><th>Length (mm)</th><th>Grade</th><th>Quantity</th></tr>"
        for (dia, length, grade), count in sorted(bolt_data.items()):
            html += f"<tr><td>M{dia}</td><td>{length}</td><td>{grade}</td><td>{count}</td></tr>"
        html += "</table></body></html>"
        return html

    def export_to_csv(self, data_rows: list, headers: list, output_path: str) -> str:
        try:
            with open(output_path, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(headers)
                writer.writerows(data_rows)
            return output_path
        except Exception as e:
            return str(e)
