"""
NexTructures.py

Standalone Main Entry Launcher for NexTructures Free Open-Source Platform.
Next-Generation 3D Structural Steel & Concrete Modeling, Social Hub, & Tekla Parity Platform.

Run:
    py NexTructures.py
"""

import sys
import io
from pathlib import Path

# Safe stdout/stderr fallback for windowed executables
if sys.stdout is None:
    sys.stdout = io.StringIO()
if sys.stderr is None:
    sys.stderr = io.StringIO()

# Add project root to sys.path
if getattr(sys, 'frozen', False):
    PROJECT_ROOT = Path(getattr(sys, '_MEIPASS', Path(sys.executable).parent)).resolve()
    EXE_DIR = Path(sys.executable).parent.resolve()
else:
    PROJECT_ROOT = Path(__file__).parent.resolve()
    EXE_DIR = PROJECT_ROOT

sys.path.insert(0, str(PROJECT_ROOT))

from core.version import APP_NAME, APP_EDITION, __version__, DISPLAY_VERSION, APP_TITLE

def main():
    print("============================================================")
    print(f"  {DISPLAY_VERSION} (v{__version__}) Official Release")
    print("  Open-Source 3D Structural Steel & Concrete BIM Studio     ")
    print("============================================================")

    try:
        from PySide6.QtWidgets import QApplication
        from PySide6.QtGui import QIcon
    except ImportError as imp_err:
        print(f"\n[ERROR] Missing GUI dependency: {imp_err}")
        print("Install dependencies with:")
        print("  pip install -r requirements.txt")
        print("(Python 3.12 is recommended for PySide6 & IfcOpenShell wheels.)")
        sys.exit(1)

    from gui.home_screen import HomeScreenWindow
    from gui.main_window import MainWindow

    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(True)

    def _clean_shutdown():
        try:
            from core.telemetry import get_telemetry
            get_telemetry().stop()
        except Exception:
            pass

    app.aboutToQuit.connect(_clean_shutdown)

    ico_path = PROJECT_ROOT / "Nextructures.ico"
    if not ico_path.exists():
        ico_path = EXE_DIR / "Nextructures.ico"
    if ico_path.exists():
        app.setWindowIcon(QIcon(str(ico_path)))

    home_win = HomeScreenWindow()
    main_win = MainWindow()

    def _open_3d_workspace(imported_res=None):
        main_win.showMaximized()
        main_win.raise_()
        main_win.activateWindow()

        if hasattr(main_win, '_reset_viewport_and_project_state'):
            main_win._reset_viewport_and_project_state()
        else:
            main_win.viewport.scene_objects.clear()
            main_win.viewport.model_offset = (0.0, 0.0, 0.0)
            main_win.viewport.work_area = None
            main_win.viewport.rotation_point_3d = (0.0, 0.0, 0.0)

        if imported_res and isinstance(imported_res, dict):
            objs = imported_res.get("objects", [])
            grid_sys = imported_res.get("grid_system", [])
            model_name = imported_res.get("model_name", "Industry Model")
            if objs:
                cnt = main_win.viewport.load_imported_objects(
                    objs,
                    welds=imported_res.get("welds", []),
                    bolts=imported_res.get("bolts", []),
                    assemblies=imported_res.get("assemblies", []),
                    clear_existing=True
                )
                if grid_sys:
                    main_win.viewport.grid_system = grid_sys
                    if hasattr(main_win, 'viewport_2d') and main_win.viewport_2d:
                        main_win.viewport_2d.grid_system = grid_sys
                main_win.viewport.fit_work_area_to_entire_model()
                if hasattr(main_win, 'viewport_2d') and main_win.viewport_2d:
                    main_win.viewport_2d.fit_work_area_to_entire_model()
                if imported_res.get("project_info"):
                    main_win._project_properties = dict(imported_res["project_info"])
                    main_win.current_project_name = main_win._project_properties.get("project_name", model_name)
                else:
                    main_win.current_project_name = model_name
                if hasattr(main_win, 'model_tree'):
                    main_win.model_tree.populate_from_scene(main_win.viewport.scene_objects, main_win.current_project_name)
                main_win.log_console.append(f">>> SUCCESS: Loaded {cnt} structural elements from [{main_win.current_project_name}] into 3D Viewport!")
            if imported_res.get("filepath"):
                main_win.current_filepath = imported_res["filepath"]
                main_win.setWindowTitle(f"{DISPLAY_VERSION} - {main_win.current_project_name} [{imported_res['filepath']}]")
        else:
            # Start clean empty canvas for new model
            main_win.viewport.fit_work_area_to_entire_model()
            main_win.viewport.update()
            if hasattr(main_win, 'model_tree'):
                main_win.model_tree.populate_from_scene([], "New Empty Project")
            main_win.log_console.append(">>> New Clean Workspace Initialized.")
        
        home_win.hide()

    home_win.launch_3d_workspace.connect(lambda: _open_3d_workspace(None))
    home_win.launch_3d_workspace_data.connect(_open_3d_workspace)
    home_win.show()

    exit_code = app.exec()
    try:
        sys.stdout.flush()
        sys.stderr.flush()
    except Exception:
        pass
    sys.exit(exit_code if exit_code is not None else 0)

if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as exc:
        import traceback
        import os
        from core.version import get_app_data_dir

        tb_str = traceback.format_exc()
        print("\n" + "=" * 60)
        print(f"  [ERROR] {DISPLAY_VERSION} Startup Failure")
        print("=" * 60)
        print(tb_str)

        crash_file = get_app_data_dir() / "crash.log"
        try:
            with open(crash_file, "w", encoding="utf-8") as f:
                f.write(tb_str)
            print(f"\nCrash report written to: {crash_file}")
        except Exception:
            pass

        # If GUI is available, present user-friendly error message
        try:
            from PySide6.QtWidgets import QApplication, QMessageBox
            app_inst = QApplication.instance() or QApplication(sys.argv)
            QMessageBox.critical(
                None,
                f"{DISPLAY_VERSION} - Startup Error",
                f"An unexpected error occurred while launching {APP_NAME}:\n\n{exc}\n\n"
                f"Diagnostics written to:\n{crash_file}"
            )
        except Exception:
            pass

        # Prevent terminal window from closing immediately if interactive
        try:
            if sys.stdin and hasattr(sys.stdin, "isatty") and sys.stdin.isatty():
                input("\nPress Enter to exit...")
        except Exception:
            pass

        sys.exit(1)

