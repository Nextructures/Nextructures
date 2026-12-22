from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QPushButton, QListWidget,
    QListWidgetItem, QLabel, QMessageBox, QFileDialog, QComboBox, QGroupBox, QFormLayout
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor

from bridge.plugin_runner import TeklaPluginRunner, TeklaPluginInfo

class PluginManagerDialog(QDialog):
    def __init__(self, parent=None, active_model_version: str = "Detailing CAD 2022"):
        super().__init__(parent)
        self.setWindowTitle("NexTructures -- External C# Plugins & Version Manager")
        self.resize(650, 480)
        self.active_model_version = active_model_version
        self.runner = TeklaPluginRunner()
        self.plugins = self.runner.get_sample_plugins()
        self.setup_ui()

    def setup_ui(self):
        self.setStyleSheet("""
            QDialog { background-color: #12141a; color: #f1f5f9; }
            QLabel { color: #f1f5f9; font-weight: 500; }
            QGroupBox { color: #06b6d4; font-weight: bold; border: 1px solid rgba(255,255,255,0.1); margin-top: 10px; border-radius: 6px; }
            QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 5px; }
            QListWidget { background-color: #1a1d27; color: #ffffff; border: 1px solid rgba(255,255,255,0.1); border-radius: 6px; }
            QListWidget::item:selected { background-color: #252a36; border: 1px solid #6366f1; }
            QComboBox { background-color: #1a1d27; color: #ffffff; border: 1px solid rgba(255,255,255,0.15); padding: 5px; border-radius: 4px; }
            QPushButton { background-color: #1e293b; color: #ffffff; border: 1px solid rgba(255,255,255,0.15); padding: 8px 16px; border-radius: 6px; font-weight: bold; }
            QPushButton:hover { background-color: #334155; border-color: #06b6d4; }
            QPushButton#btnExec { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #6366f1, stop:1 #8b5cf6); border: none; }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        # Header Info
        header_lbl = QLabel(f"Active Model Target Version: <font color='#10b981'><b>{self.active_model_version}</b></font>")
        header_lbl.setStyleSheet("font-size: 13px; font-family: 'Segoe UI', sans-serif;")
        layout.addWidget(header_lbl)

        # Plugin List
        self.list_widget = QListWidget()
        self.list_widget.currentItemChanged.connect(self._on_plugin_selected)
        layout.addWidget(self.list_widget)

        # Plugin Details & Target Version Selection Box
        group_ver = QGroupBox("Open API Version Compatibility & Configuration")
        form_layout = QFormLayout(group_ver)
        form_layout.setContentsMargins(15, 15, 15, 15)

        self.combo_target_version = QComboBox()
        self.combo_target_version.addItems([
            "Universal (Auto-Adapter)",
            "Detailing CAD 2025", "Detailing CAD 2024", "Detailing CAD 2023", "Detailing CAD 2022",
            "Detailing CAD 2021", "Detailing CAD 2020", "Detailing CAD 2019", "Detailing CAD 2018",
            "Detailing CAD 2017", "Detailing CAD 2016"
        ])
        self.combo_target_version.currentTextChanged.connect(self._on_target_version_changed)

        self.lbl_compat_status = QLabel("100% Compatible")
        self.lbl_compat_status.setStyleSheet("color: #10b981; font-weight: bold;")

        form_layout.addRow("Target API Version:", self.combo_target_version)
        form_layout.addRow("API Compatibility:", self.lbl_compat_status)
        layout.addWidget(group_ver)

        self.populate_list()

        # Action Buttons
        btn_layout = QHBoxLayout()
        
        self.browse_btn = QPushButton("Browse .DLL Plugin...")
        self.browse_btn.clicked.connect(self.browse_plugin)
        btn_layout.addWidget(self.browse_btn)
        
        self.config_btn = QPushButton("Configure Attributes")
        self.config_btn.clicked.connect(self.configure_attributes)
        btn_layout.addWidget(self.config_btn)
        
        self.execute_btn = QPushButton("Execute Plugin")
        self.execute_btn.setObjectName("btnExec")
        self.execute_btn.clicked.connect(self.execute_plugin)
        btn_layout.addWidget(self.execute_btn)

        layout.addLayout(btn_layout)

    def populate_list(self):
        self.list_widget.clear()
        for plugin in self.plugins:
            item = QListWidgetItem(f"\U0001f50c {plugin.name} (v{plugin.version}) [{plugin.target_tekla_version}]")
            item.setData(1000, plugin)
            self.list_widget.addItem(item)
        if self.plugins:
            self.list_widget.setCurrentRow(0)

    def _on_plugin_selected(self, current: QListWidgetItem, previous: QListWidgetItem):
        if not current:
            return
        plugin: TeklaPluginInfo = current.data(1000)
        target_ver = plugin.target_tekla_version
        
        idx = self.combo_target_version.findText(target_ver)
        if idx >= 0:
            self.combo_target_version.setCurrentIndex(idx)
        else:
            self.combo_target_version.setCurrentIndex(0)

        is_compat, msg = self.runner.check_version_compatibility(plugin, self.active_model_version)
        self.lbl_compat_status.setText(msg)
        if is_compat:
            self.lbl_compat_status.setStyleSheet("color: #10b981; font-weight: bold;")
        else:
            self.lbl_compat_status.setStyleSheet("color: #f59e0b; font-weight: bold;")

    def _on_target_version_changed(self, text: str):
        current_item = self.list_widget.currentItem()
        if current_item:
            plugin: TeklaPluginInfo = current_item.data(1000)
            plugin.target_tekla_version = text
            current_item.setText(f"\U0001f50c {plugin.name} (v{plugin.version}) [{plugin.target_tekla_version}]")
            
            is_compat, msg = self.runner.check_version_compatibility(plugin, self.active_model_version)
            self.lbl_compat_status.setText(msg)
            if is_compat:
                self.lbl_compat_status.setStyleSheet("color: #10b981; font-weight: bold;")
            else:
                self.lbl_compat_status.setStyleSheet("color: #f59e0b; font-weight: bold;")

    def browse_plugin(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Select Detailing Plugin DLL", "", "DLL Files (*.dll)"
        )
        if file_path:
            name = os.path.basename(file_path).replace(".dll", "")
            target_ver = self.combo_target_version.currentText()
            new_plugin = TeklaPluginInfo(
                name=name,
                dll_path=file_path,
                class_name=f"Tekla.Plugins.{name}",
                version="1.0.0",
                author="Custom Assembly",
                description=f"Loaded assembly from {file_path}",
                target_tekla_version=target_ver
            )
            self.plugins.append(new_plugin)
            self.populate_list()
            QMessageBox.information(
                self, "Plugin Registered", 
                f"Successfully registered plugin '{name}' for target {target_ver}!"
            )

    def configure_attributes(self):
        current_item = self.list_widget.currentItem()
        if not current_item:
            QMessageBox.warning(self, "Warning", "Please select a plugin first.")
            return
        plugin: TeklaPluginInfo = current_item.data(1000)
        QMessageBox.information(self, "Configure Parameters", f"Configuring attributes & parameters for {plugin.name} ({plugin.target_tekla_version})...")

    def execute_plugin(self):
        current_item = self.list_widget.currentItem()
        if not current_item:
            QMessageBox.warning(self, "Warning", "Please select a plugin first.")
            return
        plugin: TeklaPluginInfo = current_item.data(1000)
        is_compat, msg = self.runner.check_version_compatibility(plugin, self.active_model_version)
        
        if not is_compat:
            reply = QMessageBox.question(
                self, "Version Mismatch Warning",
                f"{msg}\n\nDo you want to proceed with Open API Auto-Adapter execution?",
                QMessageBox.Yes | QMessageBox.No
            )
            if reply != QMessageBox.Yes:
                return

        success = self.runner.run_plugin(plugin.dll_path, plugin.class_name, plugin.attributes, plugin.target_tekla_version)
        if success:
            QMessageBox.information(self, "Execution Success", f"Plugin '{plugin.name}' ({plugin.target_tekla_version}) executed successfully on active model!")
        else:
            QMessageBox.critical(self, "Error", f"Failed to execute {plugin.name}.")
