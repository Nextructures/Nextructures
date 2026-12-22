"""
openbim_cli.py

Master Command-Line Interface for the OpenBIM Structural Engine Platform.

Commands:
    gui              - Launch Social Home Hub & Project Launcher Screen
    3d               - Launch 3D Modeling Desktop Application directly
    canvas           - Launch Interactive 2D Shop Drawing Sheet Editor
    drawing-manager  - Launch Tekla-Style Drawing List Manager Dialog (Ctrl+L)
    mysql            - Connect & test optional MySQL Database (via flags or env vars)
    social           - Test Social Networking Engine & People You May Know recommendations
    auth             - Test User Registration, Login & PBKDF2 Password Hashing
    import           - Test Unified Model Importer (IFC4 & Tekla 2022)
    demo             - Run end-to-end portal frame model demo & generate 2D PDF drawing
    test             - Run PyTest unit & integration test suite
    components       - List registered Custom Component plugins & macros
    sync             - Record & test multi-user model transaction sync engine
    numbering        - Run deterministic assembly numbering on model JSON
    clash            - Run 3D spatial clash detector on model
    dstv             - Batch export model parts to DSTV .nc1 CNC files
    reinforcement    - Generate Concrete Rebar Bar Bending Schedule (BBS)
    report           - Generate HTML/CSV Bill of Materials (BOM) report
    bridge           - Invoke Tekla Structures 2022 C# bridge
"""
import sys as _sys
from pathlib import Path as _PathsPath
_openbim_root = _PathsPath(__file__).resolve().parent
while _openbim_root != _openbim_root.parent and not (_openbim_root / 'core' / 'paths.py').exists():
    _openbim_root = _openbim_root.parent
if str(_openbim_root) not in _sys.path:
    _sys.path.insert(0, str(_openbim_root))
from core.paths import ws_path

import sys
import argparse
import subprocess
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.resolve()
sys.path.insert(0, str(PROJECT_ROOT))

def launch_home_gui():
    print("Launching Social Home Hub & Project Launcher...")
    from PySide6.QtWidgets import QApplication
    from gui.home_screen import HomeScreenWindow
    from gui.main_window import MainWindow

    app = QApplication(sys.argv)
    home_win = HomeScreenWindow()
    main_win = MainWindow()

    def _open_3d():
        main_win.show()

    home_win.launch_3d_workspace.connect(_open_3d)
    home_win.show()
    sys.exit(app.exec())

def launch_3d_direct():
    print("Launching 3D Modeling Application directly...")
    from PySide6.QtWidgets import QApplication
    from gui.main_window import MainWindow

    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())

def launch_canvas():
    print("Launching Interactive 2D Shop Drawing Canvas...")
    from PySide6.QtWidgets import QApplication
    from drawings.drawing_canvas import DrawingCanvasWidget

    app = QApplication(sys.argv)
    canvas = DrawingCanvasWidget()
    canvas.setWindowTitle("Interactive 2D Shop Drawing Sheet Canvas — K2 OpenBIM")
    canvas.resize(1200, 800)
    canvas.show()
    sys.exit(app.exec())

def launch_drawing_manager():
    print("Launching Drawing List Manager Dialog (Ctrl+L)...")
    from PySide6.QtWidgets import QApplication
    from drawings.drawing_manager import DrawingManagerDialog

    app = QApplication(sys.argv)
    dlg = DrawingManagerDialog()
    dlg.exec()

def run_social_test():
    print("Testing Social Networking Engine & Recommendations...")
    from core.social_engine import SocialEngine
    engine = SocialEngine()
    recs = engine.get_people_you_may_know()
    print(f"Total People You May Know Recommended: {len(recs)}")
    for r in recs:
        print(f"  - [{r.affinity_score*100:.0f}% Match] {r.name} ({r.role} at {r.company}) -> {r.reason}")

def run_auth_test():
    print("Testing User Authentication & Password Hashing...")
    from core.auth_security import AuthManager
    auth = AuthManager()
    ok, msg = auth.register_user("test_engineer", "engineer@openbim.com", "SecurePwd123!")
    print(f"Registration Result: {ok} ({msg})")
    session, l_msg = auth.login("engineer@openbim.com", "SecurePwd123!", remember_me=True)
    if session:
        print(f"[SUCCESS] Authenticated Session Token: {session.session_token[:16]}... User={session.username}")

def run_policy_cli(args):
    from core.licensing import LicensePolicyManager, LicensePolicyMode, get_hardware_id
    mgr = LicensePolicyManager()
    if args.set:
        mode = LicensePolicyMode(args.set)
        mgr.set_policy_mode(mode)
        print(f"[UPDATED] Background Licensing Policy Mode switched to: {mode.value}")
    
    current_mode = mgr.get_current_policy()
    is_req = mgr.is_license_required()
    hwid = get_hardware_id()
    print("============================================================")
    print("         NexTructures Licensing Policy Status              ")
    print("============================================================")
    print(f" Current Policy Mode   : {current_mode.value}")
    print(f" License Required Gate : {'YES (ENFORCED)' if is_req else 'NO (FREE COMMUNITY MODE)'}")
    print(f" Current Machine HWID  : {hwid}")
    if mgr.active_license:
        lic = mgr.active_license
        print(f" Active Cached License : {lic.tier.value} (Expires in {lic.days_remaining()} days)")
        print(f" Key                   : {lic.key}")
    else:
        print(" Active Cached License : None")
    print("============================================================")

def run_license_gen_cli(args):
    import time
    from core.licensing import LicensePolicyManager, LicenseTier
    tier = LicenseTier(args.tier)
    key = LicensePolicyManager.generate_license_key(
        email=args.email,
        tier=tier,
        valid_days=args.days,
        bind_hwid=args.hwid
    )
    if args.days == 0:
        val_desc = "Perpetual / Lifetime"
    else:
        exp_date = time.strftime("%Y-%m-%d", time.localtime(time.time() + args.days * 86400))
        val_desc = f"{args.days} days (Expires {exp_date})"

    print("============================================================")
    print("         NexTructures Product License Key Generator         ")
    print("============================================================")
    print(f" Licensed To    : {args.email}")
    print(f" License Tier   : {tier.value}")
    print(f" Validity       : {val_desc}")
    print(f" Hardware Lock  : {args.hwid or 'Unlocked (Any Node)'}")
    print("------------------------------------------------------------")
    print(f" PRODUCT KEY    : {key}")
    print("============================================================")

def run_import_test():
    print("Testing Unified Model Importer...")
    from export.model_importer import ModelImporter
    importer = ModelImporter()
    res = importer.import_tekla_model_folder(str(ws_path(r"2022.0")))
    print(f"Extracted {res['objects_count']} objects from {res['source']}.")

def run_mysql_test(args):
    print(f"Connecting to MySQL Server on {args.host}:{args.port} (User: {args.user})...")
    from core.mysql_db import MySQLDatabaseManager
    db = MySQLDatabaseManager(
        host=args.host,
        port=args.port,
        user=args.user,
        password=args.password,
        db_name=args.db_name
    )

    if db.is_connected:
        print(f"[SUCCESS] Connected to MySQL database [{args.db_name}] at {args.host}:{args.port}")
        elem = {
            "id": 101,
            "name": "COLUMN C1",
            "type": "COLUMN",
            "profile": "W14X82",
            "material": "A992",
            "class": "1",
            "cx": 0, "cy": 0, "cz": 2000,
            "dx": 260, "dy": 260, "dz": 4000,
            "fill": "#0284c7", "border": "#0369a1"
        }
        ok = db.save_element(elem)
        print(f"  - Element [COLUMN C1] saved to MySQL `elements` table: {ok}")
        elems = db.load_all_elements()
        print(f"  - Total elements stored in MySQL `elements` table: {len(elems)}")
    else:
        print(f"⚠️ NOTICE: Could not reach active MySQL server at {args.host}:{args.port}. Ensure MySQL service is running.")

def run_demo():
    print("Running Full System Integration Demo...")
    import demo_building
    demo_building.main()

def run_tests():
    print("Executing PyTest Test Suite...")
    cmd = [sys.executable, "-m", "pytest", str(PROJECT_ROOT / "tests")]
    res = subprocess.run(cmd)
    sys.exit(res.returncode)

def list_components():
    print("Listing Registered Custom Component & Macro Plugins...")
    from core.components import COMPONENT_REGISTRY
    print(f"Total Components Registered: {len(COMPONENT_REGISTRY)}")
    for name, cls in COMPONENT_REGISTRY.items():
        print(f"  - [{cls.category}] {name}: {cls.description}")
        attrs = cls.get_attributes()
        for a in attrs:
            print(f"      * Param: {a.name} = {a.default_value} ({a.type_name})")

def run_sync_test():
    print("Testing Multi-User Transaction Synchronization Engine...")
    from core.sync_server import ModelSyncEngine
    sync = ModelSyncEngine()
    tx = sync.record_transaction("INSERT", element_id=101, element_type="COLUMN", data={"profile": "W14X82", "x": 0, "y": 0, "z": 0})
    print(f"Logged Transaction [{tx.tx_id}]: Action={tx.action} Element={tx.element_type} ID={tx.element_id}")
    packet = sync.create_sync_packet()
    print(f"Created Sync Packet with {len(packet)} pending transaction log entries.")

def run_clash_check(args):
    print("Running 3D Spatial Clash Detector...")
    from core.clash_detection import ClashDetector, AABB, ElementData
    detector = ClashDetector(
        hard_clash_tolerance=args.tolerance,
        soft_clash_clearance=args.clearance
    )
    e1 = ElementData(element_id=1, name="Column 1", aabb=AABB(0, 0, 0, 300, 300, 4000))
    e2 = ElementData(element_id=2, name="Beam 1", aabb=AABB(0, 0, 3900, 6000, 300, 4200))
    detector.add_element(e1)
    detector.add_element(e2)
    clashes = detector.run_detection()
    print(f"Clash Detection Complete: {len(clashes)} potential clash pairs found.")
    for c in clashes:
        print(f"  - [{c.clash_type.value}] {c.element_a.name} <-> {c.element_b.name}")

def run_dstv_export(args):
    print(f"Batch exporting DSTV NC1 CNC files to {args.output_dir}...")
    from export.dstv_exporter import DSTVExporter, DSTVPartData, DSTVHole
    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    exporter = DSTVExporter()
    part = DSTVPartData(
        piece_id="B1", profile_string="HEA300", material_grade="S355JR",
        length=6000.0, holes=[DSTVHole(flank='s', x=100.0, y=50.0, diameter=22.0)]
    )
    output_path = out_dir / "B1.nc1"
    exporter.export_part(part, str(output_path))
    print(f"Exported NC1 file: {output_path}")

def run_reinforcement(args):
    print("Generating Bar Bending Schedule (BBS)...")
    from core.reinforcement import RebarGroup, SingleRebar, Stirrup, BendingSchedule, Point3D
    bbs = BendingSchedule(project_name=args.project)
    group = RebarGroup(bar_size="20M", count=4, spacing=150.0)
    group.generate_parallel_group(Point3D(0,0,0), Point3D(4000,0,0), (0,1,0))
    bbs.add_group(group)
    report = bbs.generate_bbs_report()
    print(f"Generated {len(report)} BBS Bar Entries:")
    for entry in report:
        print(f"  - Bar [{entry['bar_mark']}]: Size {entry['type_and_size']}, Length {entry['total_length_mm']}mm, Weight {entry['total_weight_kg']}kg")

def run_report(args):
    print(f"Generating HTML Bill of Materials (BOM) Report...")
    from export.report_generator import ReportGenerator
    gen = ReportGenerator(project_name=args.project)
    items = [
        {"mark": "C1", "type": "COLUMN", "profile": "W14X82", "material": "A992", "quantity": 6, "length": 4000.0, "weight": 488.4},
        {"mark": "B1", "type": "BEAM", "profile": "HEA300", "material": "S355JR", "quantity": 4, "length": 6000.0, "weight": 529.8}
    ]
    html = gen.generate_html_bom(items)
    out_file = Path(args.output)
    out_file.write_text(html, encoding="utf-8")
    print(f"BOM HTML Report written to: {out_file.resolve()}")

def main():
    parser = argparse.ArgumentParser(
        description="K2 OpenBIM Structural Engine Platform CLI",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    subparsers = parser.add_subparsers(dest="command", help="Available subcommands")

    subparsers.add_parser("gui", help="Launch Social Home Hub & Project Launcher Screen")
    subparsers.add_parser("3d", help="Launch 3D Modeling Desktop Application directly")
    subparsers.add_parser("canvas", help="Launch Interactive 2D Shop Drawing Sheet Editor")
    subparsers.add_parser("drawing-manager", help="Launch Drawing List Manager Dialog (Ctrl+L)")
    subparsers.add_parser("social", help="Test Social Networking Engine & Recommendations")
    subparsers.add_parser("auth", help="Test User Registration, Login & PBKDF2 Password Hashing")
    subparsers.add_parser("import", help="Test Unified Model Importer (IFC4 & Tekla 2022)")

    policy_parser = subparsers.add_parser("policy", help="View or set background Licensing Policy switch")
    policy_parser.add_argument("--set", type=str, choices=["COMMUNITY_FREE", "TRIAL_GRACE", "LICENSE_REQUIRED"], help="Set policy mode")

    lic_gen_parser = subparsers.add_parser("license-gen", help="Generate cryptographically signed license keys")
    lic_gen_parser.add_argument("--email", type=str, required=True, help="User email to bind key to")
    lic_gen_parser.add_argument("--tier", type=str, default="PROFESSIONAL", choices=["COMMUNITY", "STUDENT", "PROFESSIONAL", "ENTERPRISE"], help="License Tier")
    lic_gen_parser.add_argument("--days", type=int, default=365, help="Validity duration in days (0 for perpetual)")
    lic_gen_parser.add_argument("--hwid", type=str, default=None, help="Optional Machine HWID lock")

    mysql_parser = subparsers.add_parser("mysql", help="Connect & test optional MySQL Database")
    mysql_parser.add_argument("--host", type=str, default="127.0.0.1", help="MySQL Host")
    mysql_parser.add_argument("--port", type=int, default=3306, help="MySQL Port")
    mysql_parser.add_argument("--user", type=str, default="root", help="MySQL User")
    mysql_parser.add_argument("--password", type=str, default="", help="MySQL Password (or set MYSQL_PASSWORD env var)")
    mysql_parser.add_argument("--db-name", type=str, default="openbim_db", help="MySQL Database Name")

    subparsers.add_parser("demo", help="Run full portal frame demo & generate 2D PDF drawing")
    subparsers.add_parser("test", help="Run PyTest test suite")
    subparsers.add_parser("components", help="List registered Custom Component plugins & macros")
    subparsers.add_parser("sync", help="Test multi-user transaction sync engine")

    clash_parser = subparsers.add_parser("clash", help="Run spatial clash detector")
    clash_parser.add_argument("--tolerance", type=float, default=1.0, help="Hard clash tolerance in mm")
    clash_parser.add_argument("--clearance", type=float, default=25.0, help="Soft clash clearance in mm")

    dstv_parser = subparsers.add_parser("dstv", help="Export DSTV NC1 CNC files")
    dstv_parser.add_argument("--output-dir", type=str, default="./nc1_out", help="Output directory")

    rebar_parser = subparsers.add_parser("reinforcement", help="Generate Bar Bending Schedule (BBS)")
    rebar_parser.add_argument("--project", type=str, default="OpenBIM Portal Frame", help="Project name")

    report_parser = subparsers.add_parser("report", help="Generate HTML Bill of Materials (BOM) report")
    report_parser.add_argument("--project", type=str, default="OpenBIM Portal Frame", help="Project name")
    report_parser.add_argument("--output", type=str, default="BOM_Report.html", help="Output HTML file path")

    args = parser.parse_args()

    if args.command == "gui":
        launch_home_gui()
    elif args.command == "3d":
        launch_3d_direct()
    elif args.command == "canvas":
        launch_canvas()
    elif args.command == "drawing-manager":
        launch_drawing_manager()
    elif args.command == "social":
        run_social_test()
    elif args.command == "auth":
        run_auth_test()
    elif args.command == "policy":
        run_policy_cli(args)
    elif args.command == "license-gen":
        run_license_gen_cli(args)
    elif args.command == "import":
        run_import_test()
    elif args.command == "mysql":
        run_mysql_test(args)
    elif args.command == "demo":
        run_demo()
    elif args.command == "test":
        run_tests()
    elif args.command == "components":
        list_components()
    elif args.command == "sync":
        run_sync_test()
    elif args.command == "clash":
        run_clash_check(args)
    elif args.command == "dstv":
        run_dstv_export(args)
    elif args.command == "reinforcement":
        run_reinforcement(args)
    elif args.command == "report":
        run_report(args)
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
