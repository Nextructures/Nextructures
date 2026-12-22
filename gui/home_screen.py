from core.paths import ws_path
import sys
import time
from typing import Optional, Dict, Any, List
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QTabWidget, QLabel,
    QPushButton, QLineEdit, QDialog, QFileDialog, QListWidget, QListWidgetItem,
    QGroupBox, QFormLayout, QTextEdit, QTextBrowser, QTableWidget, QTableWidgetItem, QHeaderView,
    QMessageBox, QSplitter, QFrame, QScrollArea, QSizePolicy, QComboBox, QCheckBox
)
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QBrush, QPen, QRadialGradient, QLinearGradient
from PySide6.QtCore import Qt, Signal, QSize, QTimer

from core.auth_security import AuthManager, UserSession
from core.social_engine import SocialEngine, RecommendedPerson
from core.licensing import LicensePolicyManager, LicensePolicyMode, LicenseTier
from gui.license_dialog import LicenseManagerDialog
from export.model_importer import ModelImporter

# A helper for creating circular avatars
class AvatarWidget(QWidget):
    def __init__(self, letter: str, color_hex: str, size: int = 40):
        super().__init__()
        self.letter = letter.upper()[:1]
        self.color_hex = color_hex
        self.setFixedSize(size, size)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # Draw circle
        brush = QBrush(QColor(self.color_hex))
        painter.setBrush(brush)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(0, 0, self.width(), self.height())
        
        # Draw text
        painter.setPen(QColor("#ffffff"))
        font = QFont("Inter", int(self.width()*0.4), QFont.Weight.Bold)
        painter.setFont(font)
        painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, self.letter)


class LoginRegisterDialog(QDialog):
    """Enhanced Dynamic User Login and Registration Dialog."""
    authenticated = Signal(object) # Emits UserSession

    ROLE_OPTIONS = [
        "Lead Structural Engineer",
        "Senior Steel Detailer",
        "BIM Coordinator",
        "Structural Designer",
        "Fabrication Specialist",
        "Project Manager",
        "Student / Academic"
    ]

    AVATAR_COLORS = ["#0284c7", "#10b981", "#8b5cf6", "#f97316", "#ef4444", "#06b6d4"]

    def __init__(self, auth_mgr: AuthManager, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.auth_mgr = auth_mgr
        self.selected_avatar_color = self.AVATAR_COLORS[0]
        self.setWindowTitle("NexTructures -- Dynamic Account Sign In & Registration")
        self.resize(500, 620)
        self.setWindowFlags(self.windowFlags() | Qt.WindowType.FramelessWindowHint)
        self._setup_ui()

    def _setup_ui(self) -> None:
        self.setStyleSheet("""
            QDialog { 
                background-color: #ffffff; 
                border: 1px solid #cbd5e1;
                border-radius: 12px;
                color: #0f172a; 
                font-family: 'Inter', 'Segoe UI', sans-serif; 
            }
            QTabWidget::pane { 
                border: none; 
                background-color: transparent; 
            }
            QTabBar::tab { 
                background-color: #f1f5f9; 
                color: #475569; 
                padding: 10px 24px; 
                font-weight: 600; 
                font-size: 13px;
                border-radius: 18px;
                margin: 4px;
            }
            QTabBar::tab:selected { 
                background-color: #0057a8; 
                color: #ffffff; 
            }
            QLabel {
                color: #475569;
                font-size: 11px;
                font-weight: 600;
                margin-bottom: 2px;
            }
            QLineEdit, QComboBox { 
                background-color: #f8fafc; 
                color: #0f172a; 
                border: 1px solid #cbd5e1; 
                padding: 9px 12px; 
                border-radius: 8px; 
                font-size: 13px;
            }
            QLineEdit:focus, QComboBox:focus {
                border: 1.5px solid #0057a8;
                background-color: #ffffff;
            }
            QPushButton#btnPrimary { 
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #0057a8, stop:1 #0284c7);
                color: #ffffff; 
                border: none; 
                padding: 12px; 
                border-radius: 8px; 
                font-weight: 700; 
                font-size: 13px;
                margin-top: 10px;
            }
            QPushButton#btnPrimary:hover { 
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #004494, stop:1 #0369a1);
            }
            QPushButton#btnClose {
                background: transparent;
                border: none;
                color: #64748b;
                font-size: 14px;
                font-weight: bold;
                border-radius: 4px;
                padding: 4px;
            }
            QPushButton#btnClose:hover {
                color: #0f172a;
                background: #e2e8f0;
            }
            QCheckBox {
                color: #475569;
                font-size: 12px;
            }
        """)

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(24, 20, 24, 24)
        main_layout.setSpacing(14)

        # Header with close button
        header_layout = QHBoxLayout()
        title_layout = QVBoxLayout()
        title = QLabel("NexTructures Account Gateway")
        title.setStyleSheet("font-size: 16px; font-weight: bold; color: #0057a8;")
        sub = QLabel("100% Free Access -- Work with Industry Standard BIM & CAD natively")
        sub.setStyleSheet("font-size: 11px; color: #64748b; font-weight: normal;")
        title_layout.addWidget(title)
        title_layout.addWidget(sub)

        btn_close = QPushButton("[X]")
        btn_close.setObjectName("btnClose")
        btn_close.setFixedSize(30, 30)
        btn_close.clicked.connect(self.reject)
        
        header_layout.addLayout(title_layout)
        header_layout.addStretch()
        header_layout.addWidget(btn_close)
        main_layout.addLayout(header_layout)

        self.tabs = QTabWidget()
        
        # -------------------------------------------------------------
        # 1. Sign In Tab
        # -------------------------------------------------------------
        login_tab = QWidget()
        l_layout = QVBoxLayout(login_tab)
        l_layout.setSpacing(10)
        l_layout.setContentsMargins(10, 16, 10, 10)
        
        lbl_email = QLabel("EMAIL ADDRESS")
        self.login_email = QLineEdit()
        self.login_email.setPlaceholderText("name@company.com")
        
        lbl_pwd = QLabel("PASSWORD")
        self.login_pwd = QLineEdit()
        self.login_pwd.setPlaceholderText("Enter your password")
        self.login_pwd.setEchoMode(QLineEdit.EchoMode.Password)
        
        self.chk_remember = QCheckBox("Keep me signed in on this computer (Remember Me)")
        self.chk_remember.setChecked(True)

        btn_login = QPushButton("Sign In to NexTructures")
        btn_login.setObjectName("btnPrimary")
        btn_login.clicked.connect(self._do_login)

        # Pre-fill with remembered email if available
        last_session = self.auth_mgr.get_remembered_session()
        if last_session:
            self.login_email.setText(last_session.email)

        l_layout.addWidget(lbl_email)
        l_layout.addWidget(self.login_email)
        l_layout.addWidget(lbl_pwd)
        l_layout.addWidget(self.login_pwd)
        l_layout.addWidget(self.chk_remember)
        l_layout.addStretch()

        note_free = QLabel("[OK] Community Mode: All structural modeling & drafting tools are completely free.")
        note_free.setStyleSheet("color: #16a34a; font-size: 11px; font-weight: 500;")
        l_layout.addWidget(note_free)
        l_layout.addWidget(btn_login)
        
        self.tabs.addTab(login_tab, "Sign In")

        # -------------------------------------------------------------
        # 2. Register Tab
        # -------------------------------------------------------------
        reg_tab = QWidget()
        r_layout = QVBoxLayout(reg_tab)
        r_layout.setSpacing(8)
        r_layout.setContentsMargins(10, 12, 10, 10)
        
        lbl_r_user = QLabel("FULL NAME / USERNAME")
        self.reg_user = QLineEdit()
        self.reg_user.setPlaceholderText("e.g. John Miller")

        lbl_r_email = QLabel("WORK EMAIL")
        self.reg_email = QLineEdit()
        self.reg_email.setPlaceholderText("e.g. jmiller@apexdetailing.com")

        role_comp_row = QHBoxLayout()
        role_col = QVBoxLayout()
        role_lbl = QLabel("ROLE")
        self.reg_role = QComboBox()
        self.reg_role.addItems(self.ROLE_OPTIONS)
        role_col.addWidget(role_lbl)
        role_col.addWidget(self.reg_role)

        comp_col = QVBoxLayout()
        comp_lbl = QLabel("COMPANY / ORG")
        self.reg_company = QLineEdit()
        self.reg_company.setPlaceholderText("Apex Detailing Ltd")
        comp_col.addWidget(comp_lbl)
        comp_col.addWidget(self.reg_company)

        role_comp_row.addLayout(role_col, 1)
        role_comp_row.addLayout(comp_col, 1)

        pwd_row = QHBoxLayout()
        pwd_col1 = QVBoxLayout()
        lbl_r_pwd = QLabel("PASSWORD")
        self.reg_pwd = QLineEdit()
        self.reg_pwd.setEchoMode(QLineEdit.EchoMode.Password)
        self.reg_pwd.setPlaceholderText("Min. 6 characters")
        pwd_col1.addWidget(lbl_r_pwd)
        pwd_col1.addWidget(self.reg_pwd)

        pwd_col2 = QVBoxLayout()
        lbl_r_pwd2 = QLabel("CONFIRM PASSWORD")
        self.reg_pwd2 = QLineEdit()
        self.reg_pwd2.setEchoMode(QLineEdit.EchoMode.Password)
        self.reg_pwd2.setPlaceholderText("Repeat password")
        pwd_col2.addWidget(lbl_r_pwd2)
        pwd_col2.addWidget(self.reg_pwd2)

        pwd_row.addLayout(pwd_col1)
        pwd_row.addLayout(pwd_col2)

        # Avatar color picker row
        avatar_lbl = QLabel("CHOOSE AVATAR COLOR")
        color_row = QHBoxLayout()
        color_row.setSpacing(8)
        self.color_buttons = []
        for color in self.AVATAR_COLORS:
            btn_c = QPushButton()
            btn_c.setFixedSize(24, 24)
            btn_c.setStyleSheet(f"""
                QPushButton {{
                    background-color: {color};
                    border: {'3px solid #0f172a' if color == self.selected_avatar_color else '1px solid #cbd5e1'};
                    border-radius: 12px;
                }}
            """)
            btn_c.clicked.connect(lambda _, c=color: self._set_avatar_color(c))
            self.color_buttons.append((btn_c, color))
            color_row.addWidget(btn_c)
        color_row.addStretch()

        btn_reg = QPushButton("Create Free Account & Sign In")
        btn_reg.setObjectName("btnPrimary")
        btn_reg.clicked.connect(self._do_register)

        r_layout.addWidget(lbl_r_user)
        r_layout.addWidget(self.reg_user)
        r_layout.addWidget(lbl_r_email)
        r_layout.addWidget(self.reg_email)
        r_layout.addLayout(role_comp_row)
        r_layout.addLayout(pwd_row)
        r_layout.addWidget(avatar_lbl)
        r_layout.addLayout(color_row)
        r_layout.addStretch()
        r_layout.addWidget(btn_reg)
        
        self.tabs.addTab(reg_tab, "Create Account")
        main_layout.addWidget(self.tabs)

    def _set_avatar_color(self, color: str) -> None:
        self.selected_avatar_color = color
        for btn, c in self.color_buttons:
            btn.setStyleSheet(f"""
                QPushButton {{
                    background-color: {c};
                    border: {'3px solid #0f172a' if c == color else '1px solid #cbd5e1'};
                    border-radius: 12px;
                }}
            """)

    def _do_login(self) -> None:
        email = self.login_email.text().strip()
        pwd = self.login_pwd.text()
        remember = self.chk_remember.isChecked()

        if not email or not pwd:
            QMessageBox.warning(self, "Required Fields", "Please enter both your email address and password.")
            return

        session, msg = self.auth_mgr.login(email, pwd, remember_me=remember)
        if session:
            self.authenticated.emit(session)
            self.accept()
        else:
            QMessageBox.warning(self, "Login Failed", msg)

    def _do_register(self) -> None:
        username = self.reg_user.text().strip()
        email = self.reg_email.text().strip()
        role = self.reg_role.currentText()
        company = self.reg_company.text().strip() or "Independent Engineering"
        pwd1 = self.reg_pwd.text()
        pwd2 = self.reg_pwd2.text()

        if not username or not email or not pwd1:
            QMessageBox.warning(self, "Missing Fields", "Please fill in all required fields (Username, Email, Password).")
            return

        if pwd1 != pwd2:
            QMessageBox.warning(self, "Password Mismatch", "The passwords you entered do not match. Please re-enter them.")
            return

        ok, msg = self.auth_mgr.register_user(
            username=username,
            email=email,
            password=pwd1,
            role=role,
            company=company,
            avatar_color=self.selected_avatar_color
        )
        if ok:
            # Automatically sign in the newly registered user!
            session, _ = self.auth_mgr.login(email, pwd1, remember_me=True)
            if session:
                QMessageBox.information(
                    self, "Welcome to NexTructures!",
                    f"Welcome, {username}! Your account has been created with {role} access."
                )
                self.authenticated.emit(session)
                self.accept()
            else:
                QMessageBox.information(self, "Account Created", "Account registered! Please sign in with your password.")
                self.tabs.setCurrentIndex(0)
                self.login_email.setText(email)
        else:
            QMessageBox.warning(self, "Registration Failed", msg)


class ModelImportWizardDialog(QDialog):
    """Model Import Wizard for IFC and Tekla Structures 2022 Native Models."""
    model_imported = Signal(dict)

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.importer = ModelImporter()
        self.setWindowTitle("NexTructures -- Unified Model Import Wizard")
        self.resize(750, 500)
        self._setup_ui()

    def _setup_ui(self) -> None:
        self.setStyleSheet("""
            QDialog { 
                background-color: #f0f2f5; 
                color: #0f172a; 
                font-family: 'Inter', 'Segoe UI', sans-serif; 
            }
            QLabel#stepIndicator {
                color: #0057a8;
                font-weight: bold;
                font-size: 15px;
            }
            QGroupBox { 
                border: none; 
                font-weight: bold; 
                margin-top: 20px; 
            }
            QGroupBox::title { 
                color: #0f172a; 
                font-size: 15px;
                subcontrol-origin: margin; 
                left: 0px; 
            }
            QLineEdit, QTextEdit { 
                background-color: #ffffff; 
                color: #0f172a; 
                border: 1px solid #cbd5e1; 
                padding: 10px; 
                border-radius: 8px;
            }
            QTextEdit {
                font-family: 'Consolas', monospace;
                color: #047857;
            }
            QPushButton { 
                background-color: #e8ebef; 
                color: #0f172a; 
                border: 1px solid #cbd5e1; 
                padding: 12px 20px; 
                border-radius: 8px; 
                font-weight: 600; 
            }
            QPushButton:hover { 
                background-color: #d4dae3; 
                border: 1px solid #0057a8;
            }
            QPushButton#btnImport {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #0057a8, stop:1 #0284c7);
                color: #ffffff;
                border: none;
                padding: 14px 24px;
                font-size: 14px;
            }
            QPushButton#btnImport:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #004494, stop:1 #0369a1);
            }
            QPushButton#btnCancel {
                background: transparent;
                border: 1px solid #94a3b8;
            }
            QPushButton#btnCancel:hover {
                background: #e2e8f0;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setSpacing(15)

        # Step indicators
        step_label = QLabel("1 \u2500\u2500\u2500 2 \u2500\u2500\u2500 3")
        step_label.setObjectName("stepIndicator")
        step_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(step_label)

        # Source Selection
        group_src = QGroupBox("Select Model Source Type")
        g_layout = QHBoxLayout(group_src)
        g_layout.setSpacing(15)

        from gui.ribbon_icons import RibbonIconPainter

        self.btn_tekla = QPushButton("Industry Detailing Models\n(.db1 / 2016 - 2026)")
        self.btn_tekla.setIcon(RibbonIconPainter.get_icon("Column"))
        self.btn_tekla.setIconSize(QSize(28, 28))
        self.btn_tekla.setFixedSize(140, 90)
        self.btn_tekla.setToolTip("Select structural model directory; database (.db1) will be auto-detected")
        self.btn_tekla.clicked.connect(self._select_tekla_folder)

        self.btn_cad = QPushButton("AutoCAD & DGN\n(.dwg/.dxf/.dgn)")
        self.btn_cad.setIcon(RibbonIconPainter.get_icon("Plate"))
        self.btn_cad.setIconSize(QSize(28, 28))
        self.btn_cad.setFixedSize(120, 90)
        self.btn_cad.clicked.connect(self._select_cad_file)

        self.btn_step = QPushButton("STEP / IGES\n(.step/.stp/.iges)")
        self.btn_step.setIcon(RibbonIconPainter.get_icon("Polygon Void Cut"))
        self.btn_step.setIconSize(QSize(28, 28))
        self.btn_step.setFixedSize(120, 90)
        self.btn_step.clicked.connect(self._select_step_iges_file)

        self.btn_mesh = QPushButton("SketchUp & 3D\n(.skp/.obj/.stl)")
        self.btn_mesh.setIcon(RibbonIconPainter.get_icon("ref model"))
        self.btn_mesh.setIconSize(QSize(28, 28))
        self.btn_mesh.setFixedSize(120, 90)
        self.btn_mesh.clicked.connect(self._select_skp_file)

        self.btn_ifc = QPushButton("IFC / JSON\n(.ifc / .json)")
        self.btn_ifc.setIcon(RibbonIconPainter.get_icon("Extract .db1"))
        self.btn_ifc.setIconSize(QSize(28, 28))
        self.btn_ifc.setFixedSize(120, 90)
        self.btn_ifc.clicked.connect(self._select_ifc_file)

        g_layout.addWidget(self.btn_tekla)
        g_layout.addWidget(self.btn_cad)
        g_layout.addWidget(self.btn_step)
        g_layout.addWidget(self.btn_mesh)
        g_layout.addWidget(self.btn_ifc)
        g_layout.addStretch()
        layout.addWidget(group_src)

        # Selected Path Box
        self.path_edit = QLineEdit()
        self.path_edit.setPlaceholderText("Select model folder (.db1 auto-detected), IFC, STEP, DWG, DXF, SKP, JSON...")
        layout.addWidget(self.path_edit)

        # Log & Status Box
        self.log_edit = QTextEdit()
        self.log_edit.setReadOnly(True)
        self.log_edit.append("> Universal Model Importer Ready (Auto-Detecting .db1, IFC, STEP, DWG, DXF, SKP)...")
        layout.addWidget(self.log_edit)

        # Buttons
        b_layout = QHBoxLayout()
        btn_cancel = QPushButton("Cancel")
        btn_cancel.setObjectName("btnCancel")
        btn_cancel.clicked.connect(self.reject)
        
        btn_import = QPushButton("Execute Model Import")
        btn_import.setObjectName("btnImport")
        btn_import.clicked.connect(self._execute_import)
        
        b_layout.addStretch()
        b_layout.addWidget(btn_cancel)
        b_layout.addWidget(btn_import)
        layout.addLayout(b_layout)

    def _select_tekla_folder(self) -> None:
        from pathlib import Path
        from core.models_manager import get_default_models_dir, resolve_model_folder
        default_dir = str(get_default_models_dir())
        for cand in [r"C:\NextructuresModels", r"C:\TeklaStructuresModels", str(ws_path(r"TeklaStructuresModels")), str(ws_path(r"ModelsFromEngineers"))]:
            if Path(cand).exists():
                default_dir = cand
                break

        # Select model folder (the most common and natural industry flow)
        folder = QFileDialog.getExistingDirectory(self, "Select Structural Model Directory (.db1 Auto-Detected)", default_dir)
        if folder:
            inspection = resolve_model_folder(folder)
            if inspection["db1_path"]:
                self.path_edit.setText(inspection["db1_path"])
                self.log_edit.append(f"> [OK] Auto-detected Detailing Database: {inspection['db1_filename']} ({inspection['file_size_mb']} MB)")
            else:
                self.path_edit.setText(folder)
                self.log_edit.append(f"> Selected Model Directory: {folder}")
            self._execute_import()

    def _select_cad_file(self) -> None:
        file_path, _ = QFileDialog.getOpenFileName(self, "Select CAD Drawing File (DWG, DXF, DGN)", "", "CAD Files (*.dwg *.dxf *.dgn);;AutoCAD Files (*.dwg *.dxf);;MicroStation Files (*.dgn);;All Files (*)")
        if file_path:
            self.path_edit.setText(file_path)
            self.log_edit.append(f"> Selected CAD Drawing File: {file_path}")
            self._execute_import()

    def _select_step_iges_file(self) -> None:
        file_path, _ = QFileDialog.getOpenFileName(self, "Select STEP or IGES CAD File", "", "ISO CAD Files (*.step *.stp *.iges *.igs);;STEP Files (*.step *.stp);;IGES Files (*.iges *.igs);;All Files (*)")
        if file_path:
            self.path_edit.setText(file_path)
            self.log_edit.append(f"> Selected ISO STEP/IGES CAD File: {file_path}")
            self._execute_import()

    def _select_skp_file(self) -> None:
        file_path, _ = QFileDialog.getOpenFileName(self, "Select SketchUp or 3D Mesh File (SKP, OBJ, STL)", "", "3D Models (*.skp *.dae *.obj *.stl);;SketchUp Files (*.skp);;OBJ Files (*.obj);;STL Files (*.stl);;All Files (*)")
        if file_path:
            self.path_edit.setText(file_path)
            self.log_edit.append(f"> Selected 3D Model Mesh File: {file_path}")
            self._execute_import()

    def _select_ifc_file(self) -> None:
        file_path, _ = QFileDialog.getOpenFileName(self, "Select IFC or JSON Model File", "", "Supported Models (*.ifc *.ifcxml *.json);;IFC Files (*.ifc *.ifcxml);;JSON Files (*.json);;All Files (*)")
        if file_path:
            self.path_edit.setText(file_path)
            self.log_edit.append(f"> Selected Standard Model File: {file_path}")
            self._execute_import()

    def _execute_import(self) -> None:
        path = self.path_edit.text().strip()
        if not path:
            QMessageBox.warning(self, "No Path Selected", "Please select a structural model folder (.db1), IFC, or CAD file first.")
            return

        from gui.dialogs.import_progress_dialog import ImportProgressDialog
        dlg = ImportProgressDialog(path, parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted and dlg.result_data:
            res = dlg.result_data
            model_name = res.get('model_name', 'Model')
            obj_cnt = res.get('objects_count', 0)
            src = res.get('source', 'Offline Reader')

            # Register in persistent recent models
            from core.models_manager import register_opened_model
            register_opened_model(path, display_name=model_name, model_type=f"Other Software Model ({model_name})")

            self.log_edit.append(f"> SUCCESS: Imported {obj_cnt} elements from [{model_name}] via {src}!")
            QMessageBox.information(self, "Import Complete", f"Successfully imported {obj_cnt} structural elements from '{model_name}' into 3D Viewport!")
            self.model_imported.emit(res)
            self.accept()
        elif dlg.error_msg:
            self.log_edit.append(f"> ERROR: {dlg.error_msg}")
            QMessageBox.critical(self, "Import Failed", f"Failed to import selected file/folder:\n{dlg.error_msg}")


class HomeScreenWindow(QMainWindow):
    """
    NexTructures Social Home Hub & Project Launcher Screen.
    """
    launch_3d_workspace = Signal()
    launch_3d_workspace_data = Signal(object)

    def __init__(self, auth_mgr: Optional[AuthManager] = None) -> None:
        super().__init__()
        self.auth_mgr = auth_mgr or AuthManager()
        self.license_mgr = LicensePolicyManager(self.auth_mgr.mysql_db)
        self.social_engine = SocialEngine()
        self.current_session: Optional[UserSession] = None

        from core.version import DISPLAY_VERSION, __version__
        from pathlib import Path
        self.setWindowTitle(f"{DISPLAY_VERSION} (v{__version__}) -- Universal BIM Detailing Studio")
        ico_file = Path(__file__).parent.parent / "Nextructures.ico"
        if not ico_file.exists():
            import sys
            ico_file = Path(sys.executable).parent / "Nextructures.ico"
        if ico_file.exists():
            self.setWindowIcon(QIcon(str(ico_file)))
        self._setup_styles()
        self._setup_ui()
        self._auto_login_default()

        # Telemetry: announce workstation presence to master dashboard
        try:
            import getpass
            from core.telemetry import get_telemetry
            sys_user = getpass.getuser()
            get_telemetry().start_periodic_reporting(sys_user, f"{sys_user.lower()}@workstation")
        except Exception:
            pass

        self.showMaximized()

    def closeEvent(self, event) -> None:
        """Gracefully shut down application and stop telemetry when Home Screen is closed."""
        try:
            from core.telemetry import get_telemetry
            get_telemetry().stop()
        except Exception:
            pass
        event.accept()
        from PySide6.QtWidgets import QApplication
        app = QApplication.instance()
        if app:
            app.quit()

    def _setup_styles(self) -> None:
        self.setStyleSheet("""
            QMainWindow { 
                background-color: #f0f2f5; 
                color: #0f172a; 
                font-family: 'Inter', 'Segoe UI', sans-serif; 
            }
            QTabWidget::pane { 
                border: none; 
                background-color: transparent; 
            }
            QTabBar::tab { 
                background-color: #e8ebef; 
                color: #475569; 
                padding: 10px 24px; 
                font-weight: 600; 
                font-size: 13px; 
                border-radius: 16px;
                margin: 0px 6px;
                border: 1px solid #cbd5e1;
            }
            QTabBar::tab:selected { 
                background: #0057a8;
                color: #ffffff; 
                border: 1px solid #0057a8;
            }
            QTabBar::tab:hover:!selected {
                background-color: #d4dae3;
                color: #0f172a;
            }
            QGroupBox { 
                font-weight: bold; 
                font-size: 15px; 
                border: none; 
                margin-top: 15px; 
                padding-top: 15px; 
            }
            QGroupBox::title { 
                color: #0f172a; 
                subcontrol-origin: margin; 
                left: 5px; 
            }
            QPushButton { 
                background-color: #ffffff; 
                color: #0f172a; 
                border: 1px solid #cbd5e1; 
                padding: 10px 20px; 
                border-radius: 6px; 
                font-weight: 600; 
            }
            QPushButton:hover { 
                background-color: #f8fafc; 
                border: 1px solid #0057a8;
            }
            QListWidget, QTableWidget, QTextEdit, QLineEdit, QScrollArea { 
                background-color: transparent; 
                color: #0f172a; 
                border: none; 
            }
            QScrollBar:vertical {
                border: none;
                background: #e8ebef;
                width: 8px;
                margin: 0px 0px 0px 0px;
            }
            QScrollBar::handle:vertical {
                background: #cbd5e1;
                min-height: 20px;
                border-radius: 4px;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                border: none;
                background: none;
            }
        """)

    def _setup_ui(self) -> None:
        central = QWidget()
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(20)

        # Header Card: Logged In User Bio & Account Actions
        self._setup_header_card(main_layout)

        content_widget = QWidget()
        content_layout = QVBoxLayout(content_widget)
        content_layout.setContentsMargins(30, 10, 30, 30)

        # Main Hub Tabs
        self.tabs = QTabWidget()
        
        # Tab 1: Projects & Import Wizard
        self._setup_projects_tab()

        # Network and Feed tabs hidden per user request
        # self._setup_network_tab()
        # self._setup_feed_tab()

        if self.tabs.count() == 1:
            self.tabs.tabBar().setVisible(False)

        content_layout.addWidget(self.tabs)
        main_layout.addWidget(content_widget)
        
        self.setCentralWidget(central)

    def _setup_header_card(self, parent_layout: QVBoxLayout) -> None:
        header_container = QWidget()
        header_container.setStyleSheet("""
            QWidget {
                background: #ffffff;
                border-bottom: 1px solid #cbd5e1;
            }
        """)
        
        import getpass, socket, os
        pc_user = getpass.getuser().capitalize()
        pc_name = os.environ.get("COMPUTERNAME") or socket.gethostname() or "LocalPC"

        from PySide6.QtWidgets import QGridLayout
        grid_layout = QGridLayout(header_container)
        grid_layout.setContentsMargins(30, 10, 30, 10)
        grid_layout.setSpacing(16)

        # Left: Branding
        brand_layout = QVBoxLayout()
        brand_layout.setSpacing(2)
        
        lbl_logo = QLabel("<font color='#0057a8'>N</font>exTructures 2026")
        lbl_logo.setStyleSheet("font-size: 20px; font-weight: bold; color: #0f172a; background: transparent; border: none;")

        from core.version import DISPLAY_VERSION, __version__
        lbl_version = QLabel(f"v{__version__} Official First Release")
        lbl_version.setStyleSheet("font-size: 10px; color: #0284c7; font-weight: bold; background: transparent; border: none;")
        
        brand_layout.addWidget(lbl_logo)
        brand_layout.addWidget(lbl_version)

        # Center: User Bio (Centered in entrance)
        self.user_bio_container = QWidget()
        self.user_bio_container.setStyleSheet("background: transparent; border: none;")
        self.user_bio_layout = QHBoxLayout(self.user_bio_container)
        self.user_bio_layout.setSpacing(12)
        self.user_bio_layout.setContentsMargins(0, 0, 0, 0)
        self.user_bio_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        self.avatar_placeholder = AvatarWidget(pc_user[0] if pc_user else "U", "#0057a8", 36)
        
        bio_text_layout = QVBoxLayout()
        bio_text_layout.setSpacing(2)
        bio_text_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.lbl_username = QLabel(f"{pc_user} @ {pc_name}")
        self.lbl_username.setStyleSheet("font-weight: bold; font-size: 14px; color: #0f172a;")
        self.lbl_username.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        self.lbl_role_badge = QLabel(f"PC Workstation: {pc_name} (Local)")
        self.lbl_role_badge.setStyleSheet("""
            background-color: rgba(0, 87, 168, 0.1); 
            color: #0057a8; 
            padding: 2px 8px; 
            border-radius: 8px; 
            font-size: 10px; 
            font-weight: bold;
        """)
        self.lbl_role_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        bio_text_layout.addWidget(self.lbl_username)
        bio_text_layout.addWidget(self.lbl_role_badge)
        
        self.user_bio_layout.addWidget(self.avatar_placeholder)
        self.user_bio_layout.addLayout(bio_text_layout)

        # Right: Actions
        actions_layout = QHBoxLayout()
        actions_layout.setSpacing(12)
        
        # License Status Badge (Clickable)
        self.btn_license_badge = QPushButton()
        self.btn_license_badge.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_license_badge.setToolTip("Click to view software entitlement or activate license key")
        self.btn_license_badge.clicked.connect(self._open_license_dialog)
        self._refresh_license_badge()

        self.btn_auth = QPushButton("Sign In")
        self.btn_auth.setStyleSheet("""
            QPushButton {
                background: transparent;
                border: 1px solid #cbd5e1;
                color: #0f172a;
                padding: 7px 14px;
                border-radius: 6px;
                font-weight: 500;
            }
            QPushButton:hover {
                background: #f1f5f9;
                border: 1px solid #0057a8;
            }
        """)
        self.btn_auth.clicked.connect(self._open_auth_dialog)

        self.btn_logout = QPushButton("Sign Out")
        self.btn_logout.setStyleSheet("""
            QPushButton {
                background: transparent;
                border: 1px solid #cbd5e1;
                color: #64748b;
                padding: 7px 14px;
                border-radius: 6px;
                font-weight: 500;
            }
            QPushButton:hover {
                background: #fef2f2;
                border: 1px solid #ef4444;
                color: #ef4444;
            }
        """)
        self.btn_logout.clicked.connect(self._do_logout)
        self.btn_logout.setVisible(False)

        btn_launch = QPushButton("Launch 3D Workspace")
        btn_launch.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #0057a8, stop:1 #0284c7);
                border: none;
                color: #ffffff;
                font-weight: bold;
                padding: 8px 18px;
                border-radius: 6px;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #004494, stop:1 #0369a1);
            }
        """)
        btn_launch.clicked.connect(self._launch_3d)

        from gui.ribbon_icons import RibbonIconPainter

        # Update Status Badge (no emojis, with 3D icon)
        self.btn_update_badge = QPushButton("Updates")
        self.btn_update_badge.setIcon(RibbonIconPainter.get_icon("redraw"))
        self.btn_update_badge.setIconSize(QSize(16, 16))
        self.btn_update_badge.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_update_badge.setToolTip("Check for Nextructures 2026 software updates")
        self.btn_update_badge.setStyleSheet("""
            QPushButton {
                background: rgba(2, 132, 199, 0.08);
                border: 1px solid rgba(2, 132, 199, 0.35);
                color: #0284c7;
                padding: 6px 12px;
                border-radius: 6px;
                font-weight: 600;
                font-size: 11px;
            }
            QPushButton:hover {
                background: rgba(2, 132, 199, 0.18);
                border-color: #0284c7;
            }
        """)
        # Control Dashboard Hub Button (no emojis, with 3D icon)
        self.btn_dashboard = QPushButton("Dashboard")
        self.btn_dashboard.setIcon(RibbonIconPainter.get_icon("Organizer"))
        self.btn_dashboard.setIconSize(QSize(16, 16))
        self.btn_dashboard.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_dashboard.setToolTip("Open User, Corporate & Admin Control Dashboard Hub (Ctrl+D)")
        self.btn_dashboard.setStyleSheet("""
            QPushButton {
                background: rgba(16, 185, 129, 0.08);
                border: 1px solid rgba(16, 185, 129, 0.35);
                color: #059669;
                padding: 6px 12px;
                border-radius: 6px;
                font-weight: 600;
                font-size: 11px;
            }
            QPushButton:hover {
                background: rgba(16, 185, 129, 0.18);
                border-color: #059669;
            }
        """)
        self.btn_dashboard.clicked.connect(self._open_dashboard_dialog)

        actions_layout.addWidget(self.btn_license_badge)
        actions_layout.addWidget(self.btn_dashboard)
        actions_layout.addWidget(self.btn_update_badge)
        actions_layout.addWidget(self.btn_auth)
        actions_layout.addWidget(self.btn_logout)
        actions_layout.addWidget(btn_launch)

        grid_layout.addLayout(brand_layout, 0, 0, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        grid_layout.addWidget(self.user_bio_container, 0, 1, Qt.AlignmentFlag.AlignCenter | Qt.AlignmentFlag.AlignVCenter)
        grid_layout.addLayout(actions_layout, 0, 2, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

        grid_layout.setColumnStretch(0, 1)
        grid_layout.setColumnStretch(1, 0)
        grid_layout.setColumnStretch(2, 1)

        parent_layout.addWidget(header_container)

    def _setup_projects_tab(self) -> None:
        tab = QWidget()
        layout = QHBoxLayout(tab)
        layout.setSpacing(30)
        layout.setContentsMargins(10, 10, 10, 10)

        # Left Column: Recent Projects List
        left_box = QGroupBox("Recent BIM Projects & Models")
        l_layout = QVBoxLayout(left_box)
        l_layout.setSpacing(15)

        self.project_list = QListWidget()
        self.project_list.setSelectionMode(QListWidget.SelectionMode.NoSelection)
        self.project_list.setStyleSheet("""
            QListWidget::item { background: transparent; border: none; outline: none; }
        """)
        
        from pathlib import Path
        self.project_list.setSelectionMode(QListWidget.SelectionMode.SingleSelection)

        # Discover models across C:\NextructuresModels, Other Software Models, and external software directories
        from core.models_manager import discover_all_models, ensure_model_directories
        ensure_model_directories()
        real_models = discover_all_models()

        self.project_paths = {}
        for idx, (name, p_type, status, full_path) in enumerate(real_models):
            item = QListWidgetItem(self.project_list)
            item.setData(Qt.ItemDataRole.UserRole, full_path)
            card = QFrame()
            card.setStyleSheet("""
                QFrame {
                    background-color: #ffffff;
                    border: 1px solid #cbd5e1;
                    border-radius: 8px;
                }
                QFrame:hover {
                    background-color: #f8fafc;
                    border: 1px solid #0057a8;
                }
            """)
            c_layout = QHBoxLayout(card)
            c_layout.setContentsMargins(15, 15, 15, 15)
            
            from gui.ribbon_icons import RibbonIconPainter
            icon_lbl = QLabel()
            icon_lbl.setPixmap(RibbonIconPainter.get_icon("Steel").pixmap(28, 28))
            icon_lbl.setStyleSheet("background: transparent; border: none;")
            
            info_layout = QVBoxLayout()
            title_lbl = QLabel(name)
            title_lbl.setStyleSheet("font-weight: bold; font-size: 14px; color: #0f172a; background: transparent; border: none;")
            sub_lbl = QLabel(p_type)
            sub_lbl.setStyleSheet("color: #64748b; font-size: 11px; background: transparent; border: none;")
            info_layout.addWidget(title_lbl)
            info_layout.addWidget(sub_lbl)
            
            status_dot = QLabel("\u25cf")
            status_color = "#10b981" if status == "ACTIVE" else "#94a3b8"
            status_dot.setStyleSheet(f"color: {status_color}; font-size: 18px; background: transparent; border: none;")
            
            c_layout.addWidget(icon_lbl)
            c_layout.addLayout(info_layout)
            c_layout.addStretch()
            c_layout.addWidget(status_dot)
            
            item.setSizeHint(card.sizeHint())
            self.project_list.addItem(item)
            self.project_list.setItemWidget(item, card)

        self.project_list.setCurrentRow(0)
        self.project_list.itemDoubleClicked.connect(self._open_selected_recent_project)
        l_layout.addWidget(self.project_list)

        btn_open_prj = QPushButton("Open Selected Project")
        btn_open_prj.clicked.connect(self._open_selected_recent_project)
        l_layout.addWidget(btn_open_prj)

        layout.addWidget(left_box, 5)

        # Right Column: Direct 1-Click Import & Project Creation Studio
        right_box = QGroupBox("Quick Ingestion & Studio Creation")
        right_box.setMinimumWidth(320)
        r_layout = QVBoxLayout(right_box)
        r_layout.setSpacing(10)

        def make_action_card(title, subtitle, icon_key, callback, badge_text=None, badge_color="#0057a8"):
            btn = QPushButton()
            btn.clicked.connect(callback)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
            btn.setStyleSheet("""
                QPushButton {
                    background-color: #ffffff;
                    border: 1px solid #cbd5e1;
                    border-radius: 8px;
                    text-align: left;
                    padding: 8px 12px;
                }
                QPushButton:hover {
                    background-color: #f8fafc;
                    border: 1.5px solid #0057a8;
                }
            """)
            b_layout = QHBoxLayout(btn)
            b_layout.setContentsMargins(10, 8, 10, 8)
            b_layout.setSpacing(12)
            
            from gui.ribbon_icons import RibbonIconPainter
            i_lbl = QLabel()
            icon_obj = RibbonIconPainter.get_icon(icon_key)
            i_lbl.setPixmap(icon_obj.pixmap(28, 28))
            i_lbl.setFixedSize(28, 28)
            i_lbl.setStyleSheet("background: transparent; border: none;")
            
            t_layout = QVBoxLayout()
            t_layout.setSpacing(3)
            
            hdr_lyt = QHBoxLayout()
            hdr_lyt.setSpacing(6)
            t_lbl = QLabel(title)
            t_lbl.setWordWrap(True)
            t_lbl.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
            t_lbl.setStyleSheet("font-weight: bold; font-size: 12px; color: #0f172a; background: transparent; border: none;")
            hdr_lyt.addWidget(t_lbl, 1)
            
            if badge_text:
                b_badge = QLabel(badge_text)
                b_badge.setStyleSheet(f"""
                    background-color: rgba(0, 87, 168, 0.08);
                    color: {badge_color};
                    font-size: 9px;
                    font-weight: bold;
                    padding: 2px 6px;
                    border-radius: 4px;
                    border: 1px solid rgba(0, 87, 168, 0.2);
                """)
                hdr_lyt.addWidget(b_badge, 0, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            
            s_lbl = QLabel(subtitle)
            s_lbl.setWordWrap(True)
            s_lbl.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
            s_lbl.setStyleSheet("color: #64748b; font-size: 10.5px; background: transparent; border: none;")
            t_layout.addLayout(hdr_lyt)
            t_layout.addWidget(s_lbl)
            
            b_layout.addWidget(i_lbl, 0, Qt.AlignmentFlag.AlignVCenter)
            b_layout.addLayout(t_layout, 1)
            return btn

        btn_imp_tekla = make_action_card(
            "Import Industry Detailing Model", 
            "Direct native folder (.db1 auto-detected) with high-speed ingestion", 
            "ref model", 
            self._direct_import_industry_detailing,
            badge_text="\u2605 Auto-Detect .db1",
            badge_color="#0057a8"
        )
        btn_imp_ifc = make_action_card(
            "Import IFC / OpenBIM File", 
            "Standard buildingSMART IFC4 & IFC2x3 structural models", 
            "Extract .db1", 
            self._direct_import_ifc,
            badge_text="ISO 16739",
            badge_color="#10b981"
        )
        btn_imp_cad = make_action_card(
            "Import CAD Drawing / Reference", 
            "2D/3D AutoCAD & MicroStation vector files (DWG, DXF, DGN)", 
            "Plate", 
            self._direct_import_cad,
            badge_text="DWG / DXF",
            badge_color="#f59e0b"
        )
        btn_imp_step = make_action_card(
            "Import STEP / IGES / 3D Mesh", 
            "Manufacturing solids (.stp, .iges) and 3D meshes (.skp, .obj, .stl)", 
            "Polygon Void Cut", 
            self._direct_import_step_mesh,
            badge_text="STEP / SKP",
            badge_color="#8b5cf6"
        )
        btn_create = make_action_card(
            "Create New Tekla Model", 
            "Create a native Tekla Structures (.db1) model with full directory structure", 
            "New view", 
            self._direct_create_blank,
            badge_text="Tekla .db1",
            badge_color="#ea580c"
        )

        r_layout.addWidget(btn_imp_tekla)
        r_layout.addWidget(btn_imp_ifc)
        r_layout.addWidget(btn_imp_cad)
        r_layout.addWidget(btn_imp_step)
        r_layout.addWidget(btn_create)

        # Secondary Tools Row
        aux_frame = QFrame()
        aux_layout = QHBoxLayout(aux_frame)
        aux_layout.setContentsMargins(0, 4, 0, 0)
        aux_layout.setSpacing(8)

        btn_compare_meta = QPushButton("[SEARCH] Metadata Parity (Admin)")
        btn_compare_meta.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_compare_meta.setToolTip("Compare structural schema and metadata between 2 detailing models")
        btn_compare_meta.setStyleSheet("""
            QPushButton {
                background-color: #f1f5f9;
                border: 1px solid #cbd5e1;
                border-radius: 6px;
                padding: 8px;
                font-size: 11px;
                font-weight: 600;
                color: #334155;
            }
            QPushButton:hover {
                background-color: #e2e8f0;
                border-color: #0057a8;
                color: #0057a8;
            }
        """)
        btn_compare_meta.clicked.connect(self._open_metadata_comparator)

        btn_plugins = QPushButton("[CONFIG] External C# Plugins")
        btn_plugins.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_plugins.setToolTip("Browse and execute external structural Detailing Open API C# plugin .dlls")
        btn_plugins.setStyleSheet("""
            QPushButton {
                background-color: #f1f5f9;
                border: 1px solid #cbd5e1;
                border-radius: 6px;
                padding: 8px;
                font-size: 11px;
                font-weight: 600;
                color: #334155;
            }
            QPushButton:hover {
                background-color: #e2e8f0;
                border-color: #0057a8;
                color: #0057a8;
            }
        """)
        btn_plugins.clicked.connect(self._open_plugin_manager)

        aux_layout.addWidget(btn_compare_meta)
        aux_layout.addWidget(btn_plugins)
        r_layout.addWidget(aux_frame)

        r_layout.addStretch()

        layout.addWidget(right_box, 1)
        self.tabs.addTab(tab, "Projects")

    # --- Direct 1-Click Import Actions (No redundant wizard dialog) ---
    def _direct_import_industry_detailing(self) -> None:
        if not self._can_access_workspace():
            return
        from pathlib import Path
        from core.models_manager import get_default_models_dir, resolve_model_folder, register_opened_model
        
        default_dir = str(get_default_models_dir())
        for cand in [r"C:\NextructuresModels", r"C:\TeklaStructuresModels", str(ws_path(r"TeklaStructuresModels")), str(ws_path(r"ModelsFromEngineers"))]:
            if Path(cand).exists():
                default_dir = cand
                break

        folder = QFileDialog.getExistingDirectory(self, "Select Industry Detailing Model Directory (.db1 Auto-Detected)", default_dir)
        if not folder:
            return

        inspection = resolve_model_folder(folder)
        target_path = inspection["db1_path"] if inspection["db1_path"] else folder

        from gui.dialogs.import_progress_dialog import ImportProgressDialog
        dlg = ImportProgressDialog(target_path, parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted and dlg.result_data:
            res = dlg.result_data
            model_name = res.get('model_name', Path(folder).name)
            register_opened_model(target_path, display_name=model_name, model_type=f"Industry Detailing Model ({model_name})")
            self.launch_3d_workspace_data.emit(res)
            self.hide()
        elif dlg.error_msg:
            QMessageBox.critical(self, "Import Error", f"Failed to import structural model:\n{dlg.error_msg}")

    def _direct_import_ifc(self) -> None:
        if not self._can_access_workspace():
            return
        from pathlib import Path
        from core.models_manager import get_default_models_dir, register_opened_model
        default_dir = str(get_default_models_dir())
        file_path, _ = QFileDialog.getOpenFileName(self, "Select IFC / OpenBIM Model File", default_dir, "Supported BIM Models (*.ifc *.ifcxml *.json);;IFC Files (*.ifc *.ifcxml);;All Files (*.*)")
        if not file_path:
            return

        from gui.dialogs.import_progress_dialog import ImportProgressDialog
        dlg = ImportProgressDialog(file_path, parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted and dlg.result_data:
            res = dlg.result_data
            model_name = res.get('model_name', Path(file_path).name)
            register_opened_model(file_path, display_name=model_name, model_type=f"OpenBIM IFC ({model_name})")
            self.launch_3d_workspace_data.emit(res)
            self.hide()
        elif dlg.error_msg:
            QMessageBox.critical(self, "Import Error", f"Failed to import IFC file:\n{dlg.error_msg}")

    def _direct_import_cad(self) -> None:
        if not self._can_access_workspace():
            return
        from pathlib import Path
        from core.models_manager import get_default_models_dir, register_opened_model
        default_dir = str(get_default_models_dir())
        file_path, _ = QFileDialog.getOpenFileName(self, "Select 2D/3D CAD Drawing File", default_dir, "CAD Drawings (*.dwg *.dxf *.dgn);;AutoCAD Files (*.dwg *.dxf);;All Files (*.*)")
        if not file_path:
            return

        from gui.dialogs.import_progress_dialog import ImportProgressDialog
        dlg = ImportProgressDialog(file_path, parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted and dlg.result_data:
            res = dlg.result_data
            model_name = res.get('model_name', Path(file_path).name)
            register_opened_model(file_path, display_name=model_name, model_type=f"CAD Drawing ({model_name})")
            self.launch_3d_workspace_data.emit(res)
            self.hide()
        elif dlg.error_msg:
            QMessageBox.critical(self, "Import Error", f"Failed to import CAD file:\n{dlg.error_msg}")

    def _direct_import_step_mesh(self) -> None:
        if not self._can_access_workspace():
            return
        from pathlib import Path
        from core.models_manager import get_default_models_dir, register_opened_model
        default_dir = str(get_default_models_dir())
        file_path, _ = QFileDialog.getOpenFileName(self, "Select STEP / IGES / 3D Model", default_dir, "3D / Solid Models (*.step *.stp *.iges *.skp *.obj *.stl);;STEP Files (*.step *.stp);;All Files (*.*)")
        if not file_path:
            return

        from gui.dialogs.import_progress_dialog import ImportProgressDialog
        dlg = ImportProgressDialog(file_path, parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted and dlg.result_data:
            res = dlg.result_data
            model_name = res.get('model_name', Path(file_path).name)
            register_opened_model(file_path, display_name=model_name, model_type=f"3D Model ({model_name})")
            self.launch_3d_workspace_data.emit(res)
            self.hide()
        elif dlg.error_msg:
            QMessageBox.critical(self, "Import Error", f"Failed to import 3D model:\n{dlg.error_msg}")

    def _direct_create_blank(self) -> None:
        if not self._can_access_workspace():
            return
        from pathlib import Path
        from gui.dialogs.new_model_dialog import NewModelDialog
        dlg = NewModelDialog(self)
        if dlg.exec() == QDialog.DialogCode.Accepted and dlg.created_model_path:
            db1_path = dlg.created_model_path
            from export.tekla_offline_reader import TeklaOfflineReader
            reader = TeklaOfflineReader()
            res = reader.read_model(db1_path)
            res["filepath"] = db1_path
            model_name = res.get('model_name', Path(db1_path).stem)
            from core.models_manager import register_opened_model
            register_opened_model(db1_path, display_name=model_name, model_type=f"Tekla Model ({model_name})")
            self.launch_3d_workspace_data.emit(res)
            self.hide()

    def _setup_network_tab(self) -> None:
        tab = QWidget()
        layout = QHBoxLayout(tab)
        layout.setSpacing(24)
        layout.setContentsMargins(10, 10, 10, 10)

        # Left: Dynamic Organization Team Roster
        left_box = QGroupBox("Corporate Engineering Team Mates")
        l_layout = QVBoxLayout(left_box)
        l_layout.setSpacing(10)

        # Filter & Action bar
        net_top_bar = QHBoxLayout()
        self.net_search_input = QLineEdit()
        self.net_search_input.setPlaceholderText("[SEARCH] Search team mates by name, email, or role...")
        self.net_search_input.setClearButtonEnabled(True)
        self.net_search_input.textChanged.connect(self._filter_network_table)
        self.net_search_input.setStyleSheet("background-color: #ffffff; border: 1px solid #cbd5e1; padding: 8px 12px; border-radius: 6px; font-size: 12px;")
        net_top_bar.addWidget(self.net_search_input, 1)

        btn_refresh_team = QPushButton("[REFRESH] Refresh")
        btn_refresh_team.setToolTip("Reload team members from organization database")
        btn_refresh_team.clicked.connect(self._refresh_network_tab)
        btn_refresh_team.setStyleSheet("background-color: #ffffff; border: 1px solid #cbd5e1; padding: 8px 14px; border-radius: 6px; font-weight: 600;")
        net_top_bar.addWidget(btn_refresh_team)

        btn_hub = QPushButton("\U0001f3e2 Team Hub")
        btn_hub.setToolTip("Open Corporate Organization & Seat Allocation Hub")
        btn_hub.clicked.connect(self._open_dashboard_dialog)
        btn_hub.setStyleSheet("background-color: #0057a8; color: #ffffff; border: none; padding: 8px 14px; border-radius: 6px; font-weight: 600;")
        net_top_bar.addWidget(btn_hub)

        l_layout.addLayout(net_top_bar)

        self.net_stats_lbl = QLabel("Loading team members...")
        self.net_stats_lbl.setStyleSheet("color: #64748b; font-size: 11px; font-weight: 600;")
        l_layout.addWidget(self.net_stats_lbl)

        # Dynamic Team Table
        self.conn_table = QTableWidget()
        self.conn_table.setColumnCount(3)
        self.conn_table.setHorizontalHeaderLabels(["Team Member", "Role / Department", "Seat & Status"])
        self.conn_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.conn_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.conn_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.conn_table.horizontalHeader().setStyleSheet("QHeaderView::section { background-color: #f1f5f9; color: #475569; padding: 8px; font-weight: bold; border: 1px solid #cbd5e1; }")
        self.conn_table.verticalHeader().setVisible(False)
        self.conn_table.setShowGrid(False)
        self.conn_table.setStyleSheet("""
            QTableWidget { background-color: #ffffff; border: 1px solid #cbd5e1; border-radius: 8px; }
            QTableWidget::item { padding: 8px; border-bottom: 1px solid #f1f5f9; color: #0f172a; }
        """)

        l_layout.addWidget(self.conn_table)
        layout.addWidget(left_box, 3)

        # Right: People You May Know Recommendation Cards
        right_box = QGroupBox("Recommended Engineering Peers")
        r_layout = QVBoxLayout(right_box)
        r_layout.setSpacing(10)

        self.recs_area = QScrollArea()
        self.recs_area.setWidgetResizable(True)
        self.recs_container = QWidget()
        self.rc_container_layout = QVBoxLayout(self.recs_container)
        self.rc_container_layout.setSpacing(10)
        self.rc_container_layout.setContentsMargins(0, 0, 8, 0)
        self.recs_area.setWidget(self.recs_container)
        r_layout.addWidget(self.recs_area)

        layout.addWidget(right_box, 2)
        self.tabs.addTab(tab, "Network")

        self._refresh_network_tab()

    def _refresh_network_tab(self) -> None:
        """Dynamically loads teammates from OrganizationManager."""
        if not hasattr(self, 'conn_table'):
            return

        org_id = getattr(self.current_session, 'org_id', 1) or 1
        org = self.auth_mgr.org_mgr.get_organization(org_id)
        org_name = org.name if org else "Corporate Team"
        members = self.auth_mgr.org_mgr.get_organization_members(org_id)

        ROLE_TITLES = {
            "ORG_ADMIN": "Corporate Administrator",
            "BIM_MANAGER": "BIM Coordinator",
            "LEAD_ENGINEER": "Lead Structural Engineer",
            "DETAILER": "Senior Steel Detailer",
            "VIEWER": "Project Inspector",
        }

        AVATAR_PALETTE = ["#0057a8", "#0284c7", "#10b981", "#8b5cf6", "#f97316", "#06b6d4"]

        self.conn_table.setRowCount(len(members))
        active_seats = 0

        for row, m in enumerate(members):
            clean_role = ROLE_TITLES.get(str(m.role).replace("OrgRole.", ""), str(m.role))
            if m.seat_assigned:
                active_seats += 1

            # Name Column Widget with Avatar
            name_widget = QWidget()
            nw_layout = QHBoxLayout(name_widget)
            nw_layout.setContentsMargins(6, 4, 6, 4)
            nw_layout.setSpacing(10)

            col_hex = AVATAR_PALETTE[m.user_id % len(AVATAR_PALETTE)]
            initial = (m.username or "U")[0].upper()
            nw_layout.addWidget(AvatarWidget(initial, col_hex, 32))

            text_box = QVBoxLayout()
            text_box.setSpacing(1)
            name_lbl = QLabel(m.username)
            name_lbl.setStyleSheet("font-weight: bold; font-size: 12px; color: #0f172a;")
            email_lbl = QLabel(m.email)
            email_lbl.setStyleSheet("color: #64748b; font-size: 10px;")
            text_box.addWidget(name_lbl)
            text_box.addWidget(email_lbl)
            nw_layout.addLayout(text_box)
            nw_layout.addStretch()

            self.conn_table.setCellWidget(row, 0, name_widget)
            # Store search text in UserRole
            search_token = f"{m.username} {m.email} {clean_role}".lower()
            cell_item = QTableWidgetItem(m.username)
            cell_item.setData(Qt.ItemDataRole.UserRole, search_token)
            self.conn_table.setItem(row, 0, cell_item)

            # Role Column
            role_item = QTableWidgetItem(clean_role)
            role_item.setTextAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
            self.conn_table.setItem(row, 1, role_item)

            # Seat & Status Column
            status_widget = QWidget()
            sw_layout = QHBoxLayout(status_widget)
            sw_layout.setContentsMargins(6, 4, 6, 4)
            status_chip = QLabel("[OK] Active Corporate Seat" if m.seat_assigned else "\u25cf Standard Seat")
            if m.seat_assigned:
                status_chip.setStyleSheet("background-color: rgba(16, 185, 129, 0.12); color: #059669; font-weight: bold; font-size: 10px; padding: 3px 8px; border-radius: 4px; border: 1px solid rgba(16, 185, 129, 0.3);")
            else:
                status_chip.setStyleSheet("background-color: rgba(100, 116, 139, 0.1); color: #475569; font-size: 10px; padding: 3px 8px; border-radius: 4px;")
            sw_layout.addWidget(status_chip)
            sw_layout.addStretch()
            self.conn_table.setCellWidget(row, 2, status_widget)
            self.conn_table.setItem(row, 2, QTableWidgetItem("ACTIVE" if m.seat_assigned else "INACTIVE"))

        if hasattr(self, 'net_stats_lbl'):
            self.net_stats_lbl.setText(f"\U0001f465 {len(members)} Team Members in '{org_name}' * {active_seats} Active Corporate Seats")

        # Refresh Recommended Peers dynamically
        self._refresh_recommendations()

    def _filter_network_table(self, text: str) -> None:
        query = text.strip().lower()
        for row in range(self.conn_table.rowCount()):
            item = self.conn_table.item(row, 0)
            token = item.data(Qt.ItemDataRole.UserRole) if item else ""
            matches = (query in token) if query else True
            self.conn_table.setRowHidden(row, not matches)

    def _refresh_recommendations(self) -> None:
        if not hasattr(self, 'rc_container_layout'):
            return

        # Clear existing
        while self.rc_container_layout.count():
            child = self.rc_container_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

        curr_role = self.current_session.role if self.current_session else "Lead Structural Engineer"
        curr_co = self.current_session.company if self.current_session else "NexTructures Engineering"
        recs = self.social_engine.get_people_you_may_know(current_user_role=curr_role, current_company=curr_co)

        for r in recs:
            rec_card = QFrame()
            rec_card.setStyleSheet("""
                QFrame {
                    background-color: #ffffff; 
                    border: 1px solid #cbd5e1; 
                    border-radius: 8px;
                }
                QFrame:hover {
                    border: 1px solid #0057a8;
                }
            """)
            rc_layout = QHBoxLayout(rec_card)
            rc_layout.setContentsMargins(12, 10, 12, 10)
            rc_layout.setSpacing(10)

            av = AvatarWidget(r.name[0], r.avatar_color or "#0284c7", 36)
            
            info_lyt = QVBoxLayout()
            info_lyt.setSpacing(2)
            header_lyt = QHBoxLayout()
            name_lbl = QLabel(r.name)
            name_lbl.setStyleSheet("font-weight: bold; font-size: 12px; color: #0f172a; background: transparent; border: none;")
            match_pill = QLabel(f"{int(r.affinity_score * 100)}% Match")
            match_pill.setStyleSheet("background-color: rgba(16, 185, 129, 0.12); color: #059669; padding: 1px 5px; border-radius: 4px; font-size: 9px; font-weight: bold;")
            header_lyt.addWidget(name_lbl)
            header_lyt.addWidget(match_pill)
            header_lyt.addStretch()

            role_lbl = QLabel(f"{r.role} * {r.company}")
            role_lbl.setStyleSheet("color: #64748b; font-size: 10px; background: transparent; border: none;")
            
            reason_lbl = QLabel(r.reason)
            reason_lbl.setStyleSheet("color: #0057a8; font-size: 10px; background: transparent; border: none;")
            reason_lbl.setWordWrap(True)

            info_lyt.addLayout(header_lyt)
            info_lyt.addWidget(role_lbl)
            info_lyt.addWidget(reason_lbl)

            btn_connect = QPushButton("Connect")
            btn_connect.setStyleSheet("""
                QPushButton {
                    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #0057a8, stop:1 #0284c7);
                    color: #ffffff;
                    padding: 6px 12px;
                    border: none;
                    border-radius: 6px;
                    font-weight: bold;
                    font-size: 11px;
                }
                QPushButton:hover {
                    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #004494, stop:1 #0369a1);
                }
            """)
            btn_connect.clicked.connect(lambda _, name=r.name: QMessageBox.information(self, "Peer Network Connection", f"Sent connection request to {name}!"))

            rc_layout.addWidget(av)
            rc_layout.addLayout(info_lyt, 1)
            rc_layout.addWidget(btn_connect)
            self.rc_container_layout.addWidget(rec_card)

        self.rc_container_layout.addStretch()

    def _setup_feed_tab(self) -> None:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setSpacing(15)
        layout.setContentsMargins(10, 10, 10, 10)

        # Publisher Card
        pub_box = QFrame()
        pub_box.setStyleSheet("background-color: #ffffff; border: 1px solid #cbd5e1; border-radius: 10px; padding: 12px;")
        p_layout = QVBoxLayout(pub_box)
        p_layout.setContentsMargins(0, 0, 0, 0)
        p_layout.setSpacing(8)

        self.lbl_posting_as = QLabel("Post a project milestone or model check-in:")
        self.lbl_posting_as.setStyleSheet("color: #475569; font-size: 11px; font-weight: 600;")
        p_layout.addWidget(self.lbl_posting_as)

        row_input = QHBoxLayout()
        self.feed_input = QLineEdit()
        self.feed_input.setPlaceholderText("Share connection designs, element locks, or detailing updates with team...")
        self.feed_input.setStyleSheet("background-color: #f8fafc; border: 1px solid #cbd5e1; padding: 10px; border-radius: 6px; font-size: 12px; color: #0f172a;")
        self.feed_input.returnPressed.connect(self._publish_post)

        btn_post = QPushButton("Publish Post")
        btn_post.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #0057a8, stop:1 #0284c7);
                color: #ffffff;
                padding: 10px 20px;
                border: none;
                border-radius: 6px;
                font-weight: bold;
                font-size: 12px;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #004494, stop:1 #0369a1);
            }
        """)
        btn_post.clicked.connect(self._publish_post)

        row_input.addWidget(self.feed_input, 1)
        row_input.addWidget(btn_post)
        p_layout.addLayout(row_input)

        layout.addWidget(pub_box)

        # Activity Header
        hdr_box = QHBoxLayout()
        feed_lbl = QLabel("Live Engineering Activity & Audit Stream")
        feed_lbl.setStyleSheet("font-weight: bold; font-size: 14px; color: #0f172a;")
        hdr_box.addWidget(feed_lbl)
        hdr_box.addStretch()

        btn_refresh_feed = QPushButton("[REFRESH] Refresh Feed")
        btn_refresh_feed.setStyleSheet("background-color: #ffffff; border: 1px solid #cbd5e1; padding: 6px 12px; border-radius: 4px; font-size: 11px; font-weight: 600;")
        btn_refresh_feed.clicked.connect(self.refresh_feed)
        hdr_box.addWidget(btn_refresh_feed)
        layout.addLayout(hdr_box)

        self.feed_text = QTextBrowser()
        self.feed_text.setOpenExternalLinks(False)
        self.feed_text.setReadOnly(True)
        self.feed_text.anchorClicked.connect(self._on_anchor_clicked)
        self.feed_text.setStyleSheet("""
            QTextBrowser {
                background-color: transparent;
                border: none;
                font-size: 12px;
            }
        """)
        self.refresh_feed()
        layout.addWidget(self.feed_text, 1)

        self.tabs.addTab(tab, "Feed")

    def refresh_feed(self) -> None:
        if not hasattr(self, 'feed_text'):
            return
        self.feed_text.clear()

        # Update posting as label
        if hasattr(self, 'lbl_posting_as'):
            curr_user = self.current_session.username if self.current_session else "Local Workstation Engineer"
            curr_role = self.current_session.role if self.current_session else "Lead Engineer"
            self.lbl_posting_as.setText(f"Posting as: <b>{curr_user}</b> ({curr_role})")

        html = ""

        # 1. Social Engineering Posts
        for p in self.social_engine.posts:
            snap_str = ""
            if p.has_3d_snapshot:
                snap_str = (
                    f"<div style='margin-top: 8px; background: rgba(0, 87, 168, 0.06); border: 1px solid #0284c7; padding: 8px 12px; border-radius: 6px; color: #0057a8;'>"
                    f"<b>\U0001f4f8 3D Structural Snapshot:</b> {p.snapshot_model_name} "
                    f"<i>(Click <a href='snap:{p.post_id}' style='color:#0284c7; font-weight:bold;'>[Inspect Interactive 3D Model]</a>)</i></div>"
                )
            
            comments_html = ""
            for c in p.comments:
                comments_html += f"<div style='margin-top: 4px; padding: 4px 8px; background: #f8fafc; border-left: 2px solid #0057a8; font-size: 11px; color: #475569;'><b>{c.author}:</b> {c.content}</div>"

            html += f"""
            <div style='background-color: #ffffff; padding: 12px 16px; margin-bottom: 12px; border-radius: 8px; border: 1px solid #cbd5e1;'>
                <table width='100%' border='0' cellspacing='0' cellpadding='0'>
                <tr>
                    <td width='38' valign='top'>
                        <div style='width: 32px; height: 32px; background-color: {p.author_avatar_color}; color: white; text-align: center; line-height: 32px; font-weight: bold; border-radius: 16px; font-family: sans-serif;'>
                            {p.author[0]}
                        </div>
                    </td>
                    <td valign='top'>
                        <span style='color: #0f172a; font-weight: bold; font-size: 13px; font-family: sans-serif;'>{p.author}</span>
                        <span style='color: #64748b; font-size: 11px; font-family: sans-serif;'> * {p.author_role}</span>
                        <div style='margin-top: 6px; color: #334155; font-size: 12px; font-family: sans-serif; line-height: 1.4;'>{p.content}</div>
                        {snap_str}
                        {comments_html}
                        <div style='margin-top: 10px; color: #64748b; font-size: 11px; font-family: sans-serif;'>
                            \u2665 {p.likes_count} Likes &nbsp;&nbsp;&nbsp; \U0001f4ac {len(p.comments)} Comments
                        </div>
                    </td>
                </tr>
                </table>
            </div>
            """

        # 2. Corporate Audit Trail Events
        org_id = getattr(self.current_session, 'org_id', 1) or 1
        audit_logs = self.auth_mgr.org_mgr.get_audit_logs(org_id)
        if audit_logs:
            html += "<div style='margin: 12px 0 8px 0; color: #0057a8; font-weight: bold; font-size: 12px; font-family: sans-serif;'>\u2500\u2500 Corporate System & Detailing Audit Trail \u2500\u2500</div>"
            for log in audit_logs[:6]:
                action = log.get("action", "EVENT")
                details = log.get("details", "")
                created = time.strftime("%H:%M:%S", time.localtime(log.get("created_at", time.time())))
                html += f"""
                <div style='background-color: #f8fafc; padding: 8px 12px; margin-bottom: 6px; border-radius: 6px; border-left: 3px solid #10b981; border: 1px solid #e2e8f0;'>
                    <span style='background-color: #dcfce7; color: #15803d; font-size: 9px; font-weight: bold; padding: 2px 5px; border-radius: 3px;'>{action}</span>
                    <span style='color: #64748b; font-size: 10px; margin-left: 6px;'>{created}</span>
                    <div style='color: #334155; font-size: 11px; margin-top: 4px; font-family: sans-serif;'>{details}</div>
                </div>
                """

        self.feed_text.setHtml(html)

    def _on_anchor_clicked(self, url) -> None:
        url_str = url.toString()
        if url_str.startswith("snap:"):
            post_id = url_str.split(":", 1)[1]
            post = next((p for p in self.social_engine.posts if p.post_id == post_id), None)
            if post:
                from gui.dialogs.snapshot_dialog import Snapshot3DDialog
                dlg = Snapshot3DDialog(post.snapshot_model_name or "3D Element Snapshot", parent=self)
                dlg.exec()

    def _publish_post(self) -> None:
        txt = self.feed_input.text().strip()
        if txt:
            import getpass
            author = self.current_session.username if self.current_session else getpass.getuser().capitalize()
            role = self.current_session.role if self.current_session else "Lead Structural Engineer"
            color = getattr(self.current_session, "avatar_color", "#0284c7") if self.current_session else "#0284c7"
            self.social_engine.create_post(author, role, color, txt)
            self.feed_input.clear()
            self.refresh_feed()

    def _auto_login_default(self) -> None:
        import os
        import getpass
        # 1. Check if user has an active remembered session
        remembered = self.auth_mgr.get_remembered_session()
        if remembered:
            self._update_header_for_session(remembered)
            return

        # 2. Check if dynamic user credentials are provided via environment variables
        env_email = os.environ.get("NEXTRUCTURES_USER_EMAIL") or os.environ.get("OPENBIM_USER_EMAIL")
        env_pwd = os.environ.get("NEXTRUCTURES_USER_PASS") or os.environ.get("OPENBIM_USER_PASS")
        if env_email and env_pwd:
            session, _ = self.auth_mgr.login(env_email, env_pwd)
            if session:
                self._update_header_for_session(session)
                return

        # 3. Dynamic Local System User Profile (no hardcoded demo account)
        self._do_logout()

    def _open_auth_dialog(self) -> None:
        dlg = LoginRegisterDialog(self.auth_mgr, self)
        dlg.authenticated.connect(self._on_user_authenticated)
        dlg.exec()

    def _on_user_authenticated(self, session: UserSession) -> None:
        self._update_header_for_session(session)

    def _update_header_for_session(self, session: UserSession) -> None:
        self.current_session = session
        
        # Replace avatar with personalized color and initial
        old_avatar = self.user_bio_layout.itemAt(0).widget()
        old_avatar.setParent(None)
        
        avatar_col = getattr(session, "avatar_color", "#10b981") or "#10b981"
        new_avatar = AvatarWidget(session.username[0], avatar_col, 36)
        self.user_bio_layout.insertWidget(0, new_avatar)
        
        import os, socket
        pc_name = os.environ.get("COMPUTERNAME") or socket.gethostname() or "LocalPC"
        self.lbl_username.setText(f"{session.username} ({pc_name})")
        self.lbl_username.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_role_badge.setText(f"{session.role} @ {session.company}")
        self.lbl_role_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_role_badge.setStyleSheet("""
            background-color: rgba(2, 132, 199, 0.15); 
            color: #0284c7; 
            padding: 2px 8px; 
            border-radius: 8px; 
            font-size: 10px; 
            font-weight: bold;
        """)

        if hasattr(self, "btn_auth"):
            self.btn_auth.setText("Switch User")
        if hasattr(self, "btn_logout"):
            self.btn_logout.setVisible(True)

        if hasattr(self, '_refresh_network_tab'):
            self._refresh_network_tab()
        if hasattr(self, 'refresh_feed'):
            self.refresh_feed()

        # Telemetry: report presence to admin dashboard
        try:
            from core.telemetry import get_telemetry
            get_telemetry().start_periodic_reporting(session.username, session.email)
        except Exception:
            pass

        # Backward compatibility label (clean text, no emojis)
        if not hasattr(self, 'lbl_user_bio'):
            self.lbl_user_bio = QLabel()
        self.lbl_user_bio.setText(f"Engineer: {session.username} ({session.role}) -- {session.company}")

    def _do_logout(self) -> None:
        if self.current_session:
            self.auth_mgr.logout(self.current_session.session_token)
        self.current_session = None

        old_avatar = self.user_bio_layout.itemAt(0).widget()
        old_avatar.setParent(None)
        self.user_bio_layout.insertWidget(0, AvatarWidget("?", "#64748b", 36))

        import getpass, os, socket
        sys_user = getpass.getuser().capitalize()
        pc_name = os.environ.get("COMPUTERNAME") or socket.gethostname() or "LocalPC"
        self.lbl_username.setText(f"{sys_user} @ {pc_name}")
        self.lbl_username.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_role_badge.setText(f"PC Workstation: {pc_name} (Local)")
        self.lbl_role_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_role_badge.setStyleSheet("""
            background-color: rgba(100, 116, 139, 0.15); 
            color: #64748b; 
            padding: 2px 8px; 
            border-radius: 8px; 
            font-size: 10px; 
            font-weight: bold;
        """)
        if hasattr(self, "btn_auth"):
            self.btn_auth.setText("Sign In")
        if hasattr(self, "btn_logout"):
            self.btn_logout.setVisible(False)
        self._refresh_license_badge()
        if hasattr(self, '_refresh_network_tab'):
            self._refresh_network_tab()
        if hasattr(self, 'refresh_feed'):
            self.refresh_feed()

    def _refresh_license_badge(self) -> None:
        if not hasattr(self, "btn_license_badge"):
            return
        from gui.ribbon_icons import RibbonIconPainter
        self.btn_license_badge.setIcon(RibbonIconPainter.get_icon("Properties"))
        self.btn_license_badge.setIconSize(QSize(16, 16))
        policy = self.license_mgr.get_current_policy()
        lic = self.license_mgr.active_license

        if policy == LicensePolicyMode.COMMUNITY_FREE:
            self.btn_license_badge.setText("Community Edition (Free Access)")
            self.btn_license_badge.setStyleSheet("""
                QPushButton {
                    background-color: rgba(22, 163, 74, 0.12);
                    color: #16a34a;
                    border: 1px solid #86efac;
                    padding: 6px 14px;
                    border-radius: 14px;
                    font-size: 11px;
                    font-weight: bold;
                }
                QPushButton:hover {
                    background-color: rgba(22, 163, 74, 0.22);
                }
            """)
        elif policy == LicensePolicyMode.TRIAL_GRACE:
            self.btn_license_badge.setText("14-Day Free Evaluation")
            self.btn_license_badge.setStyleSheet("""
                QPushButton {
                    background-color: rgba(217, 119, 6, 0.12);
                    color: #d97706;
                    border: 1px solid #fde68a;
                    padding: 6px 14px;
                    border-radius: 14px;
                    font-size: 11px;
                    font-weight: bold;
                }
                QPushButton:hover {
                    background-color: rgba(217, 119, 6, 0.22);
                }
            """)
        else: # LICENSE_REQUIRED
            if lic and not lic.is_expired():
                self.btn_license_badge.setText(f"Licensed ({lic.tier.value})")
                self.btn_license_badge.setStyleSheet("""
                    QPushButton {
                        background-color: rgba(22, 163, 74, 0.12);
                        color: #16a34a;
                        border: 1px solid #86efac;
                        padding: 6px 14px;
                        border-radius: 14px;
                        font-size: 11px;
                        font-weight: bold;
                    }
                    QPushButton:hover {
                        background-color: rgba(22, 163, 74, 0.22);
                    }
                """)
            else:
                self.btn_license_badge.setText("License Required -- Activate")
                self.btn_license_badge.setStyleSheet("""
                    QPushButton {
                        background-color: rgba(220, 38, 38, 0.12);
                        color: #dc2626;
                        border: 1px solid #fca5a5;
                        padding: 6px 14px;
                        border-radius: 14px;
                        font-size: 11px;
                        font-weight: bold;
                    }
                    QPushButton:hover {
                        background-color: rgba(220, 38, 38, 0.22);
                    }
                """)

    def _open_license_dialog(self) -> None:
        dlg = LicenseManagerDialog(self.license_mgr, self.current_session, self)
        dlg.license_updated.connect(lambda _: self._refresh_license_badge())
        dlg.exec()

    def _can_access_workspace(self) -> bool:
        allowed, msg = self.license_mgr.check_feature_access("3D_WORKSPACE", self.current_session)
        if not allowed:
            QMessageBox.warning(self, "NexTructures License Required", msg)
            self._open_license_dialog()
            return False
        return True

    def _open_selected_recent_project(self) -> None:
        if not self._can_access_workspace():
            return
        curr_item = self.project_list.currentItem()
        if curr_item:
            full_path = curr_item.data(Qt.ItemDataRole.UserRole)
            if full_path:
                try:
                    from core.models_manager import register_opened_model
                    register_opened_model(full_path)

                    from gui.dialogs.import_progress_dialog import ImportProgressDialog
                    dlg = ImportProgressDialog(full_path, parent=self)
                    if dlg.exec() == QDialog.DialogCode.Accepted and dlg.result_data:
                        self.launch_3d_workspace_data.emit(dlg.result_data)
                        self.hide()
                        return
                except Exception as ex:
                    print(f"Notice loading recent project: {ex}")
        self._launch_3d()

    def _open_import_wizard(self) -> None:
        if not self._can_access_workspace():
            return
        dlg = ModelImportWizardDialog(self)
        def on_imported(res):
            self.launch_3d_workspace_data.emit(res)
            self.hide()
        dlg.model_imported.connect(on_imported)
        dlg.exec()

    def _open_metadata_comparator(self) -> None:
        is_admin = False
        if self.current_session:
            role = (self.current_session.role or "").lower()
            if "admin" in role or getattr(self.current_session, "is_admin", False):
                is_admin = True

        if not is_admin:
            QMessageBox.warning(
                self,
                "Administrator Access Required",
                "Structural Schema & Metadata Comparator is restricted to Administrator accounts only.\n\n"
                "Please sign in with an Administrator profile to access schema analysis and metadata validation tools."
            )
            return

        from gui.dialogs.metadata_comparator_dialog import MetadataComparatorDialog
        dlg = MetadataComparatorDialog(parent=self)
        dlg.exec()

    def _open_plugin_manager(self) -> None:
        from gui.dialogs.plugin_manager_dialog import PluginManagerDialog
        dlg = PluginManagerDialog(parent=self)
        dlg.exec()

    def _launch_3d(self) -> None:
        if not self._can_access_workspace():
            return
        self.launch_3d_workspace.emit()
        self.hide()

    def _open_update_dialog(self) -> None:
        """Opens the software update check dialog."""
        from gui.dialogs.update_dialog import UpdateDialog
        dlg = UpdateDialog(self, auto_check=True)
        dlg.exec()

    def _open_dashboard_dialog(self) -> None:
        """Opens the Unified Control Dashboard Hub (User, Corporate & Admin)."""
        from gui.dashboard.dashboard_window import DashboardWindow
        dlg = DashboardWindow(
            auth_mgr=self.auth_mgr,
            license_mgr=self.license_mgr,
            session=self.current_session,
            parent=self
        )
        dlg.workspace_changed.connect(self._on_workspace_updated)
        dlg.exec()

    _open_dashboard = _open_dashboard_dialog

    def _on_workspace_updated(self, session: Optional[UserSession]) -> None:
        """Refreshes home screen bio and workspace indicators when workspace changes."""
        if session:
            self._update_header_for_session(session)
            if session.active_org_name:
                self.lbl_role_badge.setText(f"{session.active_org_name} ({session.org_role or 'Member'})")
            else:
                self.lbl_role_badge.setText(f"Personal: {session.role}")
            self.lbl_role_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)

if __name__ == "__main__":
    from PySide6.QtWidgets import QApplication
    import os
    app = QApplication(sys.argv)
    win = HomeScreenWindow()
    win.show()
    exit_code = app.exec()
    os._exit(exit_code if exit_code is not None else 0)
