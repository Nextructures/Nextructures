"""
gui/dialogs/update_dialog.py

Interactive Update Dialog for Nextructures 2026.
Provides:
- Non-blocking QThread background checking & downloading.
- Rich changelog presentation with theme-aware styling.
- Real-time download progress, transfer speed, and ETA.
- SHA-256 verification and automatic installer handoff.
"""

import sys
from pathlib import Path
from typing import Optional, Dict, Any

from PySide6.QtWidgets import (
    QDialog, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QProgressBar, QTextBrowser, QFrame, QMessageBox, QApplication
)
from PySide6.QtCore import Qt, QThread, Signal, QSize
from PySide6.QtGui import QFont, QColor, QIcon

from core.version import (
    APP_NAME,
    APP_EDITION,
    __version__,
    DISPLAY_VERSION,
    get_update_url,
)
from core.updater import (
    UpdateManifest,
    UpdateChecker,
    UpdateDownloader,
    InstallerRunner,
)


class CheckUpdateThread(QThread):
    """Background worker for querying update manifest."""
    check_finished = Signal(bool, object, str)  # (has_update, manifest, error_msg)

    def __init__(self, manifest_url: Optional[str] = None):
        super().__init__()
        self.manifest_url = manifest_url

    def run(self):
        checker = UpdateChecker(self.manifest_url)
        has_update, manifest, err = checker.check()
        self.check_finished.emit(has_update, manifest, err or "")


class DownloadUpdateThread(QThread):
    """Background worker for downloading the installer binary."""
    progress = Signal(int, int, float, float)  # (bytes, total_bytes, speed_bps, eta_sec)
    finished = Signal(bool, str, str)  # (success, target_path_str, error_msg)

    def __init__(self, manifest: UpdateManifest):
        super().__init__()
        self.manifest = manifest
        self.downloader = UpdateDownloader(manifest)

    def cancel(self):
        self.downloader.cancel()

    def run(self):
        def _cb(downloaded, total, speed, eta):
            self.progress.emit(downloaded, total, speed, eta)

        ok, target_path, err = self.downloader.download(progress_callback=_cb)
        self.finished.emit(ok, str(target_path) if target_path else "", err or "")


class UpdateDialog(QDialog):
    """High-Aesthetic Modern Update Dialog for Nextructures 2026."""

    def __init__(self, parent: Optional[QWidget] = None, auto_check: bool = True):
        super().__init__(parent)
        self.setWindowTitle(f"{DISPLAY_VERSION} -- Software Update")
        self.resize(560, 480)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowContextHelpButtonHint)

        self.manifest: Optional[UpdateManifest] = None
        self.installer_path: Optional[Path] = None
        self.check_thread: Optional[CheckUpdateThread] = None
        self.download_thread: Optional[DownloadUpdateThread] = None

        self._setup_ui()
        self._apply_styling()

        if auto_check:
            self.start_checking()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(14)

        # Header Section
        header_layout = QHBoxLayout()
        header_layout.setSpacing(14)

        self.lbl_icon = QLabel("\U0001f680")
        self.lbl_icon.setFont(QFont("Segoe UI Emoji", 32))
        self.lbl_icon.setAlignment(Qt.AlignCenter)
        self.lbl_icon.setFixedSize(54, 54)
        header_layout.addWidget(self.lbl_icon)

        title_col = QVBoxLayout()
        title_col.setSpacing(2)

        self.lbl_title = QLabel(f"{DISPLAY_VERSION} Update Engine")
        self.lbl_title.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
        self.lbl_title.setStyleSheet("color: #0284c7;")

        self.lbl_subtitle = QLabel(f"Installed Version: v{__version__}")
        self.lbl_subtitle.setStyleSheet("color: #64748b; font-size: 11px;")

        title_col.addWidget(self.lbl_title)
        title_col.addWidget(self.lbl_subtitle)
        header_layout.addLayout(title_col)
        header_layout.addStretch()
        layout.addLayout(header_layout)

        # Separator
        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setFrameShadow(QFrame.Sunken)
        line.setStyleSheet("color: #cbd5e1;")
        layout.addWidget(line)

        # Status Message Banner
        self.lbl_status = QLabel("Connecting to update server...")
        self.lbl_status.setFont(QFont("Segoe UI", 10, QFont.Weight.DemiBold))
        self.lbl_status.setStyleSheet("color: #334155; padding: 4px 0;")
        layout.addWidget(self.lbl_status)

        # Release Notes / Changelog Browser
        self.text_changelog = QTextBrowser()
        self.text_changelog.setOpenExternalLinks(True)
        self.text_changelog.setPlaceholderText("Release notes and changelog will appear here...")
        layout.addWidget(self.text_changelog)

        # Download Progress Bar Container
        self.progress_container = QWidget()
        prog_layout = QVBoxLayout(self.progress_container)
        prog_layout.setContentsMargins(0, 0, 0, 0)
        prog_layout.setSpacing(4)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(True)
        self.progress_bar.setFixedHeight(18)
        prog_layout.addWidget(self.progress_bar)

        self.lbl_progress_meta = QLabel("")
        self.lbl_progress_meta.setStyleSheet("color: #64748b; font-size: 10px;")
        prog_layout.addWidget(self.lbl_progress_meta)

        self.progress_container.hide()
        layout.addWidget(self.progress_container)

        # Action Buttons Row
        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)

        self.btn_check_again = QPushButton("[REFRESH] Check Again")
        self.btn_check_again.clicked.connect(self.start_checking)
        self.btn_check_again.hide()
        btn_row.addWidget(self.btn_check_again)

        btn_row.addStretch()

        self.btn_cancel = QPushButton("Close")
        self.btn_cancel.clicked.connect(self._on_cancel_clicked)
        btn_row.addWidget(self.btn_cancel)

        self.btn_action = QPushButton("Install Update")
        self.btn_action.setEnabled(False)
        self.btn_action.clicked.connect(self._on_action_clicked)
        btn_row.addWidget(self.btn_action)

        layout.addLayout(btn_row)

    def _apply_styling(self):
        self.setStyleSheet("""
            QDialog {
                background-color: #f8fafc;
                color: #0f172a;
                font-family: 'Segoe UI', sans-serif;
            }
            QTextBrowser {
                background-color: #ffffff;
                border: 1px solid #cbd5e1;
                border-radius: 8px;
                padding: 10px;
                color: #1e293b;
                font-size: 11px;
            }
            QProgressBar {
                border: 1px solid #cbd5e1;
                border-radius: 6px;
                text-align: center;
                background-color: #e2e8f0;
                font-size: 10px;
                font-weight: bold;
                color: #0f172a;
            }
            QProgressBar::chunk {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #0284c7, stop:1 #06b6d4);
                border-radius: 5px;
            }
            QPushButton {
                background-color: #f1f5f9;
                color: #334155;
                border: 1px solid #cbd5e1;
                border-radius: 6px;
                padding: 7px 18px;
                font-weight: 600;
                font-size: 11px;
            }
            QPushButton:hover {
                background-color: #e2e8f0;
                color: #0f172a;
            }
            QPushButton#primaryAction {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #0284c7, stop:1 #0057a8);
                color: #ffffff;
                border: none;
            }
            QPushButton#primaryAction:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #0369a1, stop:1 #004588);
            }
            QPushButton#primaryAction:disabled {
                background-color: #94a3b8;
                color: #f1f5f9;
            }
        """)
        self.btn_action.setObjectName("primaryAction")

    def start_checking(self):
        """Initiates async check for update."""
        self.lbl_status.setText("Checking for updates...")
        self.lbl_subtitle.setText(f"Installed Version: v{__version__}")
        self.btn_action.setEnabled(False)
        self.btn_check_again.hide()
        self.progress_container.hide()
        self.text_changelog.clear()

        self.check_thread = CheckUpdateThread()
        self.check_thread.check_finished.connect(self._on_check_finished)
        self.check_thread.start()

    def _on_check_finished(self, has_update: bool, manifest: Optional[UpdateManifest], error_msg: str):
        if error_msg:
            self.lbl_status.setText(f"[X] Update check failed: {error_msg}")
            self.lbl_status.setStyleSheet("color: #dc2626; font-weight: bold;")
            self.btn_check_again.show()
            self.text_changelog.setHtml(
                f"<p style='color: #dc2626;'><b>Unable to query updates from server:</b><br>{error_msg}</p>"
                f"<p style='color: #64748b;'>Update URL: <code>{get_update_url()}</code></p>"
            )
            return

        if not has_update or not manifest:
            self.lbl_status.setText("[OK] You're up to date!")
            self.lbl_status.setStyleSheet("color: #16a34a; font-weight: bold;")
            self.text_changelog.setHtml(
                f"<h3 style='color: #0284c7;'>{DISPLAY_VERSION} is Up to Date</h3>"
                f"<p>You are running the latest version <b>v{__version__}</b>.</p>"
                f"<p style='color: #64748b;'>No updates are currently required.</p>"
            )
            self.btn_action.setEnabled(False)
            self.btn_cancel.setText("Close")
            self.btn_check_again.show()
            return

        # An update is available!
        self.manifest = manifest
        self.lbl_status.setText(f"\U0001f31f New Update Available: v{manifest.version}!")
        self.lbl_status.setStyleSheet("color: #0284c7; font-weight: bold;")
        self.lbl_subtitle.setText(f"Current: v{__version__} \u2794 Available: v{manifest.version}")

        # Format release notes
        size_mb = f"{manifest.file_size / (1024*1024):.1f} MB" if manifest.file_size > 0 else "Unknown"
        date_str = f"Released on: {manifest.release_date}" if manifest.release_date else ""

        html = f"""
        <h3 style='color: #0284c7; margin-bottom: 2px;'>{manifest.title or f"{DISPLAY_VERSION} v{manifest.version}"}</h3>
        <p style='color: #64748b; font-size: 10px; margin-top: 0;'>{date_str} &bull; Download Size: <b>{size_mb}</b></p>
        <hr style='border: 0; border-top: 1px solid #e2e8f0;'>
        <div style='font-family: sans-serif; font-size: 11px;'>
            {self._format_markdown_notes(manifest.release_notes)}
        </div>
        """
        self.text_changelog.setHtml(html)

        self.btn_action.setText("Update Now")
        self.btn_action.setEnabled(True)
        self.btn_cancel.setText("Remind Me Later")

    def _format_markdown_notes(self, raw_notes: str) -> str:
        if not raw_notes:
            return "<p><i>No release notes provided for this version.</i></p>"
        lines = []
        for line in raw_notes.split("\n"):
            line = line.strip()
            if line.startswith("- ") or line.startswith("* "):
                lines.append(f"<li>{line[2:]}</li>")
            elif line:
                lines.append(f"<p>{line}</p>")
        return "<ul>" + "".join(lines) + "</ul>"

    def _on_action_clicked(self):
        if self.installer_path and self.installer_path.exists():
            # Already downloaded, launch installer
            self._execute_installer()
            return

        if not self.manifest:
            return

        # Start downloading
        self.btn_action.setEnabled(False)
        self.btn_action.setText("Downloading...")
        self.btn_cancel.setText("Cancel Download")
        self.btn_check_again.hide()
        self.progress_container.show()
        self.progress_bar.setValue(0)
        self.lbl_status.setText(f"Downloading {DISPLAY_VERSION} v{self.manifest.version}...")

        self.download_thread = DownloadUpdateThread(self.manifest)
        self.download_thread.progress.connect(self._on_download_progress)
        self.download_thread.finished.connect(self._on_download_finished)
        self.download_thread.start()

    def _on_download_progress(self, downloaded: int, total: int, speed: float, eta: float):
        if total > 0:
            pct = int((downloaded / total) * 100)
            self.progress_bar.setValue(min(pct, 100))
            dl_mb = downloaded / (1024 * 1024)
            tot_mb = total / (1024 * 1024)
            spd_mb = speed / (1024 * 1024)
            self.lbl_progress_meta.setText(f"{dl_mb:.1f} MB / {tot_mb:.1f} MB ({spd_mb:.1f} MB/s) -- ETA: {int(eta)}s")
        else:
            self.progress_bar.setRange(0, 0)  # indeterminate
            dl_mb = downloaded / (1024 * 1024)
            self.lbl_progress_meta.setText(f"{dl_mb:.1f} MB downloaded...")

    def _on_download_finished(self, success: bool, target_path_str: str, error_msg: str):
        self.progress_bar.setRange(0, 100)
        if not success:
            self.lbl_status.setText(f"[X] Download failed: {error_msg}")
            self.lbl_status.setStyleSheet("color: #dc2626; font-weight: bold;")
            self.btn_action.setText("Retry Download")
            self.btn_action.setEnabled(True)
            self.btn_cancel.setText("Close")
            return

        self.installer_path = Path(target_path_str)
        self.progress_bar.setValue(100)
        self.lbl_status.setText("[OK] Download verified! Ready to install.")
        self.lbl_status.setStyleSheet("color: #16a34a; font-weight: bold;")
        self.lbl_progress_meta.setText("SHA-256 Checksum Verified Successfully.")

        self.btn_action.setText("Restart & Install")
        self.btn_action.setEnabled(True)
        self.btn_cancel.setText("Install Later")

    def _execute_installer(self):
        if not self.installer_path or not self.installer_path.exists():
            QMessageBox.critical(self, "Error", "Installer executable could not be found.")
            return

        reply = QMessageBox.question(
            self,
            "Restart Required",
            f"{DISPLAY_VERSION} will now close and the update will be installed.\nDo you wish to proceed?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        ok, err = InstallerRunner.launch(self.installer_path, silent=False)
        if not ok:
            QMessageBox.critical(self, "Installation Error", f"Could not launch installer:\n{err}")
            return

        # Close all application windows and exit
        QApplication.quit()

    def _on_cancel_clicked(self):
        if self.download_thread and self.download_thread.isRunning():
            self.download_thread.cancel()
            self.download_thread.wait(2000)
        self.reject()
