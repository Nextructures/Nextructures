# -*- mode: python ; coding: utf-8 -*-
"""
nextructures_2026.spec

PyInstaller Specification File for Nextructures Open-Source Standalone Distribution.
Produces a self-contained onedir distribution in dist/Nextructures_2026/.

LEGAL / MIT COMPLIANCE:
This spec intentionally NEVER bundles any proprietary Trimble/Tekla DLLs, XML docs,
or precompiled Tekla bridge binaries. Bridge source files (*.py, *.cs, *.csproj) are
included as optional developer resources; users with a licensed Tekla installation
compile the bridge locally against their own installed SDK.
"""

import os
from PyInstaller.utils.hooks import collect_all, collect_submodules

block_cipher = None
PROJECT_ROOT = os.path.abspath(SPECPATH) if 'SPECPATH' in globals() else os.path.abspath(os.getcwd())

# Explicitly exclude proprietary/build directories when collecting source data
FORBIDDEN_DIR_NAMES = {'bin', 'obj', '__pycache__', '.git', 'dist', 'build'}
FORBIDDEN_PREFIXES = (
    'tekla.structures',
    'tekla.common',
    'tekla.technology',
    'trimble.',
    'akit',
    'brepstorage',
    'ifcdatabase',
    'ifcreader',
    'ifcboolean',
    'ifcprimitives',
    'ifctrimbim',
    'semantictrimbim',
    'zkit',
)


def _safe_bridge_datas():
    """Collect only open-source bridge source files (never bin/, obj/, or proprietary DLLs)."""
    result = []
    bridge_root = os.path.join(PROJECT_ROOT, 'bridge')
    if not os.path.isdir(bridge_root):
        return result
    for root, dirs, files in os.walk(bridge_root):
        dirs[:] = [d for d in dirs if d.lower() not in FORBIDDEN_DIR_NAMES]
        for f in files:
            low = f.lower()
            if low.endswith(('.dll', '.exe', '.pdb', '.nupkg', '.cache')):
                continue
            if any(low.startswith(p) for p in FORBIDDEN_PREFIXES):
                continue
            src = os.path.join(root, f)
            rel_dir = os.path.relpath(root, PROJECT_ROOT)
            result.append((src, rel_dir))
    return result


# Data directories to bundle
datas = [
    (os.path.join(PROJECT_ROOT, 'core'), 'core'),
    (os.path.join(PROJECT_ROOT, 'gui'), 'gui'),
    (os.path.join(PROJECT_ROOT, 'drawings'), 'drawings'),
    (os.path.join(PROJECT_ROOT, 'export'), 'export'),
    (os.path.join(PROJECT_ROOT, 'pytekla'), 'pytekla'),
    (os.path.join(PROJECT_ROOT, 'tools'), 'tools'),
    (os.path.join(PROJECT_ROOT, 'sync_db'), 'sync_db'),
    (os.path.join(PROJECT_ROOT, 'README.md'), '.'),
    (os.path.join(PROJECT_ROOT, 'LICENSE'), '.'),
    (os.path.join(PROJECT_ROOT, 'Nextructures.ico'), '.'),
    (os.path.join(PROJECT_ROOT, 'Nextructures.png'), '.'),
]
if os.path.exists(os.path.join(PROJECT_ROOT, 'THIRD_PARTY_NOTICES.md')):
    datas.append((os.path.join(PROJECT_ROOT, 'THIRD_PARTY_NOTICES.md'), '.'))

datas += _safe_bridge_datas()

# Optional data directories if present
for opt_dir in ['Bitmaps', 'Environments']:
    full_path = os.path.join(PROJECT_ROOT, opt_dir)
    if os.path.exists(full_path):
        datas.append((full_path, opt_dir))

# No proprietary binaries bundled.
binaries = []

# Collect open-source native extensions/data/schemas so fresh Windows PCs
# work immediately with zero missing DLLs or Python installation required.
hiddenimports = [
    'PySide6.QtOpenGLWidgets',
    'PySide6.QtCore',
    'PySide6.QtGui',
    'PySide6.QtWidgets',
    'packaging',
    'packaging.version',
    'packaging.specifiers',
    'hashlib',
    'urllib.request',
    'urllib.error',
    'OpenGL.platform.win32',
    'OpenGL.arrays.ctypesarrays',
    'OpenGL.arrays.numpymodule',
]
for _pkg in ('ifcopenshell', 'shapely', 'ezdxf', 'OpenGL'):
    try:
        _p_datas, _p_bins, _p_hidden = collect_all(_pkg)
        datas += _p_datas
        binaries += _p_bins
        hiddenimports += _p_hidden
    except Exception:
        pass
hiddenimports += collect_submodules('core')
hiddenimports += collect_submodules('gui')
hiddenimports += collect_submodules('drawings')
hiddenimports += collect_submodules('export')
hiddenimports += collect_submodules('pytekla')
hiddenimports += collect_submodules('bridge')
hiddenimports += collect_submodules('gui.viewport')

a = Analysis(
    ['NexTructures.py'],
    pathex=[PROJECT_ROOT],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['tkinter', 'unittest', 'matplotlib', 'scipy', 'numpy.testing'],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='Nextructures',
    icon=os.path.join(PROJECT_ROOT, 'Nextructures.ico'),
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name='Nextructures_2026',
)
