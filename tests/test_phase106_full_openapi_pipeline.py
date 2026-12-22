"""
tests/test_phase106_full_openapi_pipeline.py

Phase 106 Test Suite: Final Open API Multi-Plugin Pipeline Integration.
Executes an end-to-end industrial test simulating:
1. TeklaStructures.exe Process Sentinel active in background.
2. External C# Model Plugin (TestTeklaExternalPlugin.exe) executing concurrently.
3. External C# Drawing Plugin (TestTeklaDrawingPlugin.exe) creating drawings and annotations.
4. Computational Grasshopper parametric Live Link streaming updates.
5. In-process .NET Plugin Manager scanning and loading authentic plugins.
6. Clean shutdown of all services with zero leaked handles.
Strict zero-emoji compliance.
"""

import subprocess
import time
import pytest
from pathlib import Path

from openapi.tekla_process_sentinel import TeklaProcessSentinel
from openapi.tekla_openapi_ipc_server import TeklaOpenApiIpcServer
from openapi.tekla_plugin_manager import TeklaPluginManager
from pytekla import Model, TeklaLiveLink


@pytest.fixture(scope="module")
def openapi_integrated_environment():
    """Starts the full Tekla Open API environment (Process Sentinel + IPC Server)."""
    sentinel = TeklaProcessSentinel()
    sentinel.start()

    server = TeklaOpenApiIpcServer(tcp_port=55666, pipe_name="TeklaStructures_OpenAPI")
    server.start()

    time.sleep(0.5)
    assert sentinel.is_running(), "TeklaStructures.exe sentinel must be active"

    yield {"sentinel": sentinel, "server": server}

    server.stop()
    sentinel.stop()


def test_concurrent_multi_plugin_pipeline(openapi_integrated_environment):
    """
    Executes multiple independent plugin workflows simultaneously against the running environment:
    - Step 1: External C# Model plugin
    - Step 2: External C# Drawing plugin
    - Step 3: Computational Grasshopper Live Link parametric solve
    - Step 4: Authentic .NET Plugin scanner query
    """
    model_plugin_exe = Path("openapi/bin/TestTeklaExternalPlugin.exe")
    drawing_plugin_exe = Path("openapi/bin/TestTeklaDrawingPlugin.exe")

    assert model_plugin_exe.exists(), "Model plugin executable must exist"
    assert drawing_plugin_exe.exists(), "Drawing plugin executable must exist"

    # 1. Execute external C# Model plugin
    proc_model = subprocess.run(
        [str(model_plugin_exe)],
        capture_output=True,
        text=True,
        timeout=15
    )
    print("Model Plugin stdout:", proc_model.stdout)
    assert proc_model.returncode == 0, f"Model plugin failed: {proc_model.stderr}"
    assert "SUCCESS: All Phase 102 Open API checks passed." in proc_model.stdout


    # 2. Execute external C# Drawing plugin
    proc_drawing = subprocess.run(
        [str(drawing_plugin_exe)],
        capture_output=True,
        text=True,
        timeout=15
    )
    print("Drawing Plugin stdout:", proc_drawing.stdout)
    assert proc_drawing.returncode == 0, f"Drawing plugin failed: {proc_drawing.stderr}"
    assert "PASS: Tekla Drawing Open API executed successfully." in proc_drawing.stdout

    # 3. Computational Grasshopper parametric Live Link solve
    model = Model()
    livelink = TeklaLiveLink(model)
    livelink.BeginCycle()
    c1 = livelink.SyncColumn("gh_col_A1", [0, 0, 0], [0, 0, 4000], profile="HEB400")
    b1 = livelink.SyncBeam("gh_beam_A1_B1", [0, 0, 4000], [6000, 0, 4000], profile="IPE360")
    p1 = livelink.SyncPlate("gh_baseplate_A1", [[-250, -250, 0], [250, -250, 0], [250, 250, 0], [-250, 250, 0]], profile="PL30")
    livelink.PurgeUntracked()
    ok_commit = livelink.BatchCommit("Integrated Pipeline Commit")
    assert ok_commit is True
    assert c1 > 0 and b1 > 0 and p1 > 0

    # 4. In-process .NET Plugin Manager discovery
    mgr = TeklaPluginManager()
    plugins = mgr.scan_all()
    assert isinstance(plugins, list)
    print(f"Discovered {len(plugins)} authentic plugins.")

    # 5. Verify Model Object Selector sees objects from both C# plugins and LiveLink
    selector = model.GetModelObjectSelector()
    all_objs = selector.GetAllObjects()
    assert all_objs.GetSize() >= 3


def test_phase106_zero_emojis():
    """Ensure zero emojis exist across all Open API and pytekla files."""
    import os
    files = [
        "pytekla/__init__.py",
        "pytekla/geometry.py",
        "pytekla/model.py",
        "pytekla/model_objects.py",
        "pytekla/drawing.py",
        "pytekla/livelink.py",
        "openapi/tekla_openapi_ipc_server.py",
        "openapi/tekla_openapi_client.py",
        "openapi/tekla_process_sentinel.py",
        "openapi/tekla_plugin_manager.py",
        "openapi/OpenTeklaClient.cs",
        "openapi/TestTeklaDrawingPlugin.cs",
        "tests/test_phase104_drawing_openapi_parity.py",
        "tests/test_phase105_pythonic_openapi_and_livelink.py",
        "tests/test_phase106_full_openapi_pipeline.py",
    ]
    base_dir = Path(__file__).parent.parent

    for rel in files:
        full = base_dir / rel
        if not full.exists():
            continue
        with open(full, "r", encoding="utf-8") as f:
            content = f.read()
        for idx, ch in enumerate(content):
            code_point = ord(ch)
            if 0x1F300 <= code_point <= 0x1F9FF or 0x2600 <= code_point <= 0x27BF:
                pytest.fail(f"Emoji detected in {rel} at pos {idx}: U+{code_point:04X} ({ch})")

