import sys as _sys
from pathlib import Path as _PathsPath
_openbim_root = _PathsPath(__file__).resolve().parent
while _openbim_root != _openbim_root.parent and not (_openbim_root / 'core' / 'paths.py').exists():
    _openbim_root = _openbim_root.parent
if str(_openbim_root) not in _sys.path:
    _sys.path.insert(0, str(_openbim_root))
from core.paths import ws_path
import os, shutil

src_root = str(ws_path(r"OpenBIM"))
dist_internal = str(ws_path(r"OpenBIM/dist/Nextructures_2026/_internal"))

folders = ['core', 'drawings', 'export', 'gui', 'sync_db']

for folder in folders:
    src_dir = os.path.join(src_root, folder)
    dst_dir = os.path.join(dist_internal, folder)
    if os.path.exists(src_dir):
        print(f"Syncing {folder} -> {dst_dir}...")
        # Copy directory tree, overwriting existing files
        shutil.copytree(src_dir, dst_dir, dirs_exist_ok=True, ignore=shutil.ignore_patterns('__pycache__', '*.pyc', '.pytest_cache'))

# Also copy top-level python files if needed
for f in ['NexTructures.py', 'app_icon.png']:
    s = os.path.join(src_root, f)
    d = os.path.join(dist_internal, f)
    if os.path.exists(s):
        shutil.copy2(s, d)

print("Sync to dist _internal complete!")
