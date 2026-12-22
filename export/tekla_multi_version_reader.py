import os
import xml.etree.ElementTree as ET
from typing import Dict, Any
from export.tekla_offline_reader import TeklaOfflineReader

class TeklaVersionDetector:
    def detect_version(self, model_folder_path: str) -> Dict[str, Any]:
        result = {
            "version": "2022.0",
            "display_version": "Tekla Structures 2022",
            "year": 2022,
            "schema": "v2022"
        }
        xml_path = os.path.join(model_folder_path, "TeklaStructuresModel.xml")
        if os.path.exists(xml_path):
            try:
                tree = ET.parse(xml_path)
                root = tree.getroot()
                version_node = root.find(".//Version")
                if version_node is not None and version_node.text:
                    version_text = version_node.text.strip()
                    nums = [int(n) for n in version_text.replace('.', ' ').split() if n.isdigit()]
                    for n in nums:
                        if 2016 <= n <= 2025:
                            result["version"] = f"{n}.0"
                            result["display_version"] = f"Tekla Structures {n}"
                            result["year"] = n
                            result["schema"] = f"v{n}"
                            return result
            except Exception:
                pass
        return result

class TeklaMultiVersionReader:
    def __init__(self):
        self.detector = TeklaVersionDetector()
        self.offline_reader = TeklaOfflineReader()

    def read_model(self, model_folder_path: str) -> Dict[str, Any]:
        ver_info = self.detector.detect_version(model_folder_path)
        base_res = self.offline_reader.read_model(model_folder_path)
        base_res["tekla_version"] = ver_info["display_version"]
        base_res["source"] = f"Multi-Version Reader ({ver_info['display_version']})"
        return base_res
