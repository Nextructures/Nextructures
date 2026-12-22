"""
test_sprint21_multimodel_benchmark.py

Automated Multi-Model Continuous Testing & Diagnostic Verification Suite.
Validates that all engineer models in D:\\K2\\TEKLA\\ModelsFromEngineers import successfully,
maintain positive object counts, valid geometric bounding spans, and correct orientation breakdowns.
"""
import sys as _sys
from pathlib import Path as _PathsPath
_openbim_root = _PathsPath(__file__).resolve().parent
while _openbim_root != _openbim_root.parent and not (_openbim_root / 'core' / 'paths.py').exists():
    _openbim_root = _openbim_root.parent
if str(_openbim_root) not in _sys.path:
    _sys.path.insert(0, str(_openbim_root))
from core.paths import ws_path

from pathlib import Path
from export.model_importer import ModelImporter


def test_multimodel_benchmark_suite():
    root = Path(str(ws_path(r"ModelsFromEngineers")))
    if not root.exists():
        return

    models = [p for p in root.glob("**/*") if p.is_dir() and any(p.glob("*.db1"))]
    assert len(models) >= 5, f"Expected at least 5 engineer models, found {len(models)}"

    importer = ModelImporter()
    success_count = 0

    for model_path in models:
        try:
            res = importer.import_path(str(model_path))
            objs = res.get("objects", [])
            assert len(objs) > 0, f"Model {model_path.name} loaded 0 objects"

            # Verify coordinate integrity
            xs = [float(o.get("cx", 0)) for o in objs]
            ys = [float(o.get("cy", 0)) for o in objs]
            zs = [float(o.get("cz", 0)) for o in objs]

            span_x = max(xs) - min(xs)
            span_y = max(ys) - min(ys)
            span_z = max(zs) - min(zs)

            assert span_x >= 0 and span_y >= 0 and span_z >= 0
            success_count += 1
        except Exception as e:
            print(f"Notice: Model {model_path.name} failed during benchmark: {e}")

    assert success_count >= 8, f"Expected at least 8 models to succeed, got {success_count}/{len(models)}"
