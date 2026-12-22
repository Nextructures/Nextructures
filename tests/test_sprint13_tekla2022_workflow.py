import pytest
from PySide6.QtWidgets import QApplication, QMessageBox
import sys

from gui.components_catalog_dock import ComponentsCatalogDock
from gui.selection_snap_toolbar import SelectionSnapToolbar
from gui.dialogs.master_drawing_catalog_dialog import MasterDrawingCatalogDialog
from gui.dialogs.dstv_preview_dialog import DSTVPreviewDialog
from gui.main_window import MainWindow

app = QApplication.instance() or QApplication(sys.argv)

def test_components_catalog_dock():
    dock = ComponentsCatalogDock()
    assert dock.tree.topLevelItemCount() >= 4
    dock.search_edit.setText("144")
    # Category containing '144' (Steel) should be visible
    visible_items = [dock.tree.topLevelItem(i).text(0) for i in range(dock.tree.topLevelItemCount()) if not dock.tree.topLevelItem(i).isHidden()]
    assert "Steel" in visible_items
    dock.close()

def test_selection_snap_toolbar():
    bar = SelectionSnapToolbar()
    assert bar.btn_sel_assemblies.isChecked()
    assert bar.btn_ortho.isCheckable()
    bar.close()

def test_master_drawing_catalog_dialog(monkeypatch):
    monkeypatch.setattr(QMessageBox, "information", lambda *args, **kwargs: None)
    elements = [{"id": 1, "name": "BEAM B1", "type": "BEAM"}]
    dlg = MasterDrawingCatalogDialog(selected_elements=elements)
    assert dlg.preset_list.count() >= 3
    dlg._on_generate_drawings()
    assert len(dlg.generated_drawings) == 1
    dlg.close()

def test_dstv_preview_dialog():
    dlg = DSTVPreviewDialog()
    assert dlg.canvas is not None
    assert "DSTV NC1" in dlg.code_edit.toPlainText()
    dlg.close()

def test_main_window_tekla_2022_shortcuts():
    win = MainWindow()
    win.show()
    assert hasattr(win, 'comp_catalog_dock')
    assert hasattr(win, 'selection_snap_bar')
    win._toggle_comp_catalog()
    assert win.comp_catalog_dock.isVisible()
    win.close()
