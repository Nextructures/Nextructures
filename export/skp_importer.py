"""
skp_importer.py

Placeholder guard for proprietary SketchUp (.skp) / Collada (.dae) formats.
Never fabricates geometry; directs users to export IFC4 or OBJ from SketchUp.
"""

from pathlib import Path
from typing import Any, Dict


class SKPImporter:
    """Honest handler reporting unsupported SKP/DAE files without fake geometry."""

    def import_file(self, file_path: str) -> Dict[str, Any]:
        p = Path(file_path)
        return {
            "source": f"SketchUp ({p.name})",
            "model_name": p.stem,
            "file_path": file_path,
            "objects_count": 0,
            "objects": [],
            "warnings": [
                f"{p.name}: Direct SketchUp (.skp/.dae) parsing is not yet implemented. "
                "Export the model as IFC4 or OBJ and import again."
            ],
        }
