"""
project_properties_dialog.py

Project Properties dialog for NexTructures, a structural engineering CAD platform.
Provides a modern PySide6 dialog for viewing and editing project-level metadata
including project identification, engineering team, client details, revision status,
active construction phase, orientation (North angle), model measurement units,
and descriptive engineering notes.
"""

from typing import Dict, Any, Optional
from PySide6.QtWidgets import (
    QDialog,
    QWidget,
    QVBoxLayout,
    QFormLayout,
    QLabel,
    QLineEdit,
    QComboBox,
    QDateEdit,
    QDoubleSpinBox,
    QTextEdit,
    QDialogButtonBox,
    QPushButton,
)
from PySide6.QtCore import Qt, QDate


class ProjectPropertiesDialog(QDialog):
    """
    Dialog for configuring and editing structural project metadata in NexTructures.

    Parameters:
        parent (Optional[QWidget]): Parent widget or window.
        initial_properties (Optional[Dict[str, Any]]): Optional dictionary of metadata
            to pre-populate dialog fields.
    """

    def __init__(
        self,
        parent: Optional[QWidget] = None,
        initial_properties: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Project Properties")
        self.resize(500, 550)
        self.setMinimumSize(460, 520)

        self._create_ui()
        self._apply_stylesheet()

        if initial_properties:
            self.set_properties(initial_properties)

    def _create_ui(self) -> None:
        """Initialize form controls, layouts, and button actions."""
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(14)

        # Form Layout for Metadata Fields
        form_layout = QFormLayout()
        form_layout.setContentsMargins(0, 0, 0, 0)
        form_layout.setSpacing(10)
        form_layout.setLabelAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        form_layout.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.ExpandingFieldsGrow)

        # 1. Project Name (default: "Untitled Project")
        self.project_name_edit = QLineEdit("Untitled Project", self)
        self.project_name_edit.setPlaceholderText("Enter project name...")
        form_layout.addRow("Project Name:", self.project_name_edit)

        # 2. Job Number / Contract ID
        self.job_number_edit = QLineEdit(self)
        self.job_number_edit.setPlaceholderText("e.g. PRJ-2026-001")
        form_layout.addRow("Job Number / Contract ID:", self.job_number_edit)

        # 3. Engineer / Designer
        self.engineer_edit = QLineEdit(self)
        self.engineer_edit.setPlaceholderText("e.g. Lead Structural Engineer")
        form_layout.addRow("Engineer / Designer:", self.engineer_edit)

        # 4. Client / Owner
        self.client_edit = QLineEdit(self)
        self.client_edit.setPlaceholderText("e.g. Client Organization")
        form_layout.addRow("Client / Owner:", self.client_edit)

        # 5. Revision (e.g. "Rev A")
        self.revision_edit = QLineEdit("Rev A", self)
        self.revision_edit.setPlaceholderText("e.g. Rev A")
        form_layout.addRow("Revision:", self.revision_edit)

        # 6. Phase (QComboBox: ["Phase 1", "Phase 2", "Phase 3", "Phase 4", "Final"])
        self.phase_combo = QComboBox(self)
        self.phase_combo.addItems(["Phase 1", "Phase 2", "Phase 3", "Phase 4", "Final"])
        form_layout.addRow("Phase:", self.phase_combo)

        # 7. Date (QDateEdit, default today)
        self.date_edit = QDateEdit(self)
        self.date_edit.setDate(QDate.currentDate())
        self.date_edit.setCalendarPopup(True)
        self.date_edit.setDisplayFormat("yyyy-MM-dd")
        form_layout.addRow("Date:", self.date_edit)

        # 8. North Angle (QDoubleSpinBox, 0-360 degrees)
        self.north_angle_spin = QDoubleSpinBox(self)
        self.north_angle_spin.setRange(0.0, 360.0)
        self.north_angle_spin.setDecimals(1)
        self.north_angle_spin.setSingleStep(1.0)
        self.north_angle_spin.setSuffix("\u00b0")
        self.north_angle_spin.setValue(0.0)
        form_layout.addRow("North Angle:", self.north_angle_spin)

        # 9. Units (QComboBox: ["Metric (mm)", "Imperial (in)"])
        self.units_combo = QComboBox(self)
        self.units_combo.addItems(["Metric (mm)", "Imperial (in)"])
        form_layout.addRow("Units:", self.units_combo)

        # 10. Model Description / Notes (QTextEdit, 4 lines tall)
        self.description_edit = QTextEdit(self)
        self.description_edit.setPlaceholderText("Enter model description, design criteria, or notes...")
        self.description_edit.setTabChangesFocus(True)
        line_height = self.description_edit.fontMetrics().lineSpacing()
        self.description_edit.setFixedHeight(line_height * 4 + 18)
        form_layout.addRow("Model Description / Notes:", self.description_edit)

        main_layout.addLayout(form_layout)
        main_layout.addSpacing(6)

        # Dialog Buttons (OK / Cancel)
        self.button_box = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel,
            Qt.Orientation.Horizontal,
            self,
        )
        self.button_box.accepted.connect(self.accept)
        self.button_box.rejected.connect(self.reject)

        # Explicitly tag the OK button for custom accent styling
        ok_btn = self.button_box.button(QDialogButtonBox.StandardButton.Ok)
        if ok_btn is not None:
            ok_btn.setObjectName("btnOk")
            ok_btn.setDefault(True)

        main_layout.addWidget(self.button_box)

    def _apply_stylesheet(self) -> None:
        """Apply NexTructures dark theme stylesheet to dialog and controls."""
        self.setStyleSheet("""
            QDialog {
                background-color: #1e1e2e;
                color: #e2e8f0;
            }

            QLabel {
                color: #94a3b8;
                font-size: 13px;
                font-weight: 500;
            }

            QLineEdit,
            QComboBox,
            QDateEdit,
            QDoubleSpinBox,
            QTextEdit {
                background-color: #2a2a3e;
                color: #e2e8f0;
                border: 1px solid #3e3e52;
                border-radius: 4px;
                padding: 6px 10px;
                font-size: 13px;
                selection-background-color: #0284c7;
                selection-color: #ffffff;
            }

            QLineEdit:focus,
            QComboBox:focus,
            QDateEdit:focus,
            QDoubleSpinBox:focus,
            QTextEdit:focus {
                border: 1px solid #0284c7;
            }

            QLineEdit:hover,
            QComboBox:hover,
            QDateEdit:hover,
            QDoubleSpinBox:hover,
            QTextEdit:hover {
                border-color: #4e4e66;
            }

            QComboBox::drop-down,
            QDateEdit::drop-down {
                subcontrol-origin: padding;
                subcontrol-position: top right;
                width: 24px;
                border-left: 1px solid #3e3e52;
                border-top-right-radius: 4px;
                border-bottom-right-radius: 4px;
                background-color: #252538;
            }

            QComboBox::down-arrow,
            QDateEdit::down-arrow {
                width: 0;
                height: 0;
                border-left: 4px solid transparent;
                border-right: 4px solid transparent;
                border-top: 5px solid #94a3b8;
                margin-right: 2px;
            }

            QComboBox QAbstractItemView {
                background-color: #1e1e2e;
                color: #e2e8f0;
                border: 1px solid #3e3e52;
                selection-background-color: #0284c7;
                selection-color: #ffffff;
                padding: 4px;
                outline: none;
            }

            QDoubleSpinBox::up-button,
            QDoubleSpinBox::down-button {
                subcontrol-origin: border;
                width: 20px;
                background-color: #252538;
                border-left: 1px solid #3e3e52;
            }

            QDoubleSpinBox::up-button {
                subcontrol-position: top right;
                border-top-right-radius: 4px;
                border-bottom: 1px solid #3e3e52;
            }

            QDoubleSpinBox::down-button {
                subcontrol-position: bottom right;
                border-bottom-right-radius: 4px;
            }

            QDoubleSpinBox::up-button:hover,
            QDoubleSpinBox::down-button:hover {
                background-color: #35354d;
            }

            QDoubleSpinBox::up-arrow {
                width: 0;
                height: 0;
                border-left: 3px solid transparent;
                border-right: 3px solid transparent;
                border-bottom: 4px solid #94a3b8;
            }

            QDoubleSpinBox::down-arrow {
                width: 0;
                height: 0;
                border-left: 3px solid transparent;
                border-right: 3px solid transparent;
                border-top: 4px solid #94a3b8;
            }

            QDialogButtonBox QPushButton {
                background-color: #2a2a3e;
                color: #e2e8f0;
                border: 1px solid #3e3e52;
                border-radius: 4px;
                padding: 7px 18px;
                font-size: 13px;
                font-weight: 500;
                min-width: 80px;
            }

            QDialogButtonBox QPushButton:hover {
                background-color: #35354d;
                border-color: #505068;
            }

            QDialogButtonBox QPushButton:pressed {
                background-color: #212132;
            }

            QDialogButtonBox QPushButton#btnOk,
            QDialogButtonBox QPushButton:default {
                background-color: #0284c7;
                color: #ffffff;
                border: 1px solid #0284c7;
                font-weight: bold;
            }

            QDialogButtonBox QPushButton#btnOk:hover,
            QDialogButtonBox QPushButton:default:hover {
                background-color: #0369a1;
                border-color: #0369a1;
            }

            QDialogButtonBox QPushButton#btnOk:pressed,
            QDialogButtonBox QPushButton:default:pressed {
                background-color: #075985;
                border-color: #075985;
            }

            QCalendarWidget QWidget {
                background-color: #1e1e2e;
                color: #e2e8f0;
            }

            QCalendarWidget QAbstractItemView:enabled {
                background-color: #2a2a3e;
                color: #e2e8f0;
                selection-background-color: #0284c7;
                selection-color: #ffffff;
            }

            QCalendarWidget QMenu {
                background-color: #1e1e2e;
                color: #e2e8f0;
                border: 1px solid #3e3e52;
            }

            QCalendarWidget QSpinBox {
                background-color: #2a2a3e;
                color: #e2e8f0;
                border: 1px solid #3e3e52;
            }

            QCalendarWidget QToolButton {
                background-color: #2a2a3e;
                color: #e2e8f0;
                border: 1px solid #3e3e52;
                border-radius: 3px;
                padding: 3px;
            }

            QCalendarWidget QToolButton:hover {
                background-color: #35354d;
            }
        """)

    def get_properties(self) -> Dict[str, Any]:
        """
        Return all project property values as a dictionary.

        Returns:
            Dict[str, Any]: Dictionary containing all metadata fields:
                - "project_name" (str): Project Name
                - "job_number" (str): Job Number / Contract ID
                - "engineer" (str): Engineer / Designer
                - "client" (str): Client / Owner
                - "revision" (str): Revision label
                - "phase" (str): Active project phase
                - "date" (str): ISO formatted date (YYYY-MM-DD)
                - "north_angle" (float): North angle in degrees
                - "units" (str): Active measurement unit system
                - "description" (str): Model description / notes
        """
        return {
            "project_name": self.project_name_edit.text().strip(),
            "job_number": self.job_number_edit.text().strip(),
            "engineer": self.engineer_edit.text().strip(),
            "client": self.client_edit.text().strip(),
            "revision": self.revision_edit.text().strip(),
            "phase": self.phase_combo.currentText(),
            "date": self.date_edit.date().toString("yyyy-MM-dd"),
            "north_angle": self.north_angle_spin.value(),
            "units": self.units_combo.currentText(),
            "description": self.description_edit.toPlainText().strip(),
            "notes": self.description_edit.toPlainText().strip(),
        }

    def set_properties(self, properties: Dict[str, Any]) -> None:
        """
        Populate dialog fields from a dictionary of properties.

        Parameters:
            properties (Dict[str, Any]): Dictionary of project metadata values.
        """
        if not properties:
            return

        # Project Name
        for k in ("project_name", "Project Name"):
            if k in properties and properties[k] is not None:
                self.project_name_edit.setText(str(properties[k]))
                break

        # Job Number / Contract ID
        for k in ("job_number", "contract_id", "Job Number", "Job Number / Contract ID"):
            if k in properties and properties[k] is not None:
                self.job_number_edit.setText(str(properties[k]))
                break

        # Engineer / Designer
        for k in ("engineer", "designer", "Engineer", "Engineer / Designer"):
            if k in properties and properties[k] is not None:
                self.engineer_edit.setText(str(properties[k]))
                break

        # Client / Owner
        for k in ("client", "owner", "Client", "Client / Owner"):
            if k in properties and properties[k] is not None:
                self.client_edit.setText(str(properties[k]))
                break

        # Revision
        for k in ("revision", "Revision"):
            if k in properties and properties[k] is not None:
                self.revision_edit.setText(str(properties[k]))
                break

        # Phase
        for k in ("phase", "Phase"):
            if k in properties and properties[k] is not None:
                idx = self.phase_combo.findText(str(properties[k]))
                if idx >= 0:
                    self.phase_combo.setCurrentIndex(idx)
                break

        # Date
        for k in ("date", "Date"):
            if k in properties and properties[k] is not None:
                val = properties[k]
                if isinstance(val, QDate):
                    self.date_edit.setDate(val)
                elif isinstance(val, str):
                    parsed = QDate.fromString(val, "yyyy-MM-dd")
                    if not parsed.isValid():
                        parsed = QDate.fromString(val, Qt.DateFormat.ISODate)
                    if parsed.isValid():
                        self.date_edit.setDate(parsed)
                break

        # North Angle
        for k in ("north_angle", "North Angle", "north_rotation"):
            if k in properties and properties[k] is not None:
                try:
                    self.north_angle_spin.setValue(float(properties[k]))
                except (ValueError, TypeError):
                    pass
                break

        # Units
        for k in ("units", "Units"):
            if k in properties and properties[k] is not None:
                idx = self.units_combo.findText(str(properties[k]))
                if idx >= 0:
                    self.units_combo.setCurrentIndex(idx)
                break

        # Model Description / Notes
        for k in ("description", "notes", "model_description", "Model Description / Notes"):
            if k in properties and properties[k] is not None:
                self.description_edit.setPlainText(str(properties[k]))
                break


if __name__ == "__main__":
    import sys
    from PySide6.QtWidgets import QApplication

    app = QApplication(sys.argv)
    dialog = ProjectPropertiesDialog()
    if dialog.exec() == QDialog.DialogCode.Accepted:
        print("Accepted Properties:", dialog.get_properties())
    else:
        print("Cancelled")
