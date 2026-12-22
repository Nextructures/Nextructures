import math
from typing import Optional, Dict, Any, List
from PySide6.QtWidgets import (
    QGraphicsItem, QGraphicsView, QGraphicsScene, QWidget, QVBoxLayout,
    QGraphicsTextItem, QGraphicsRectItem, QGraphicsLineItem, QGraphicsSimpleTextItem
)
from PySide6.QtGui import QPen, QBrush, QColor, QPainter, QPainterPath, QFont
from PySide6.QtCore import Qt, QPointF, QRectF

class EditableDimensionItem(QGraphicsItem):
    """Interactive dimension item supporting both point pairs and coordinate tuples."""
    def __init__(self, *args, text: str = ""):
        super().__init__()
        if len(args) >= 4:
            x1, y1, x2, y2 = args[0], args[1], args[2], args[3]
            self.start_pt = QPointF(x1, y1)
            self.end_pt = QPointF(x2, y2)
            if len(args) >= 5 and isinstance(args[4], str):
                text = args[4]
        elif len(args) >= 2 and isinstance(args[0], QPointF):
            self.start_pt = args[0]
            self.end_pt = args[1]
            if len(args) >= 3 and isinstance(args[2], str):
                text = args[2]
        else:
            self.start_pt = QPointF(0, 0)
            self.end_pt = QPointF(100, 0)

        self.text_label = text
        self.text = text
        self.setFlag(QGraphicsItem.ItemIsSelectable)
        self.setFlag(QGraphicsItem.ItemIsMovable)

        self.text_item = QGraphicsTextItem(text, self)
        self.text_item.setDefaultTextColor(QColor("#0f172a"))
        self.text_item.setFont(QFont("Arial", 9, QFont.Weight.Bold))
        mid = (self.start_pt + self.end_pt) / 2.0
        self.text_item.setPos(mid.x() - 20, mid.y() - 15)

    def boundingRect(self):
        rect = QRectF(self.start_pt, self.end_pt).normalized()
        return rect.adjusted(-20, -20, 20, 20)

    def paint(self, painter, option, widget):
        painter.setPen(QPen(QColor("#0284c7"), 1.5))
        painter.drawLine(self.start_pt, self.end_pt)
        # Handles
        painter.setBrush(QBrush(QColor("#0284c7")))
        painter.drawRect(self.start_pt.x()-3, self.start_pt.y()-3, 6, 6)
        painter.drawRect(self.end_pt.x()-3, self.end_pt.y()-3, 6, 6)


class WeldSymbolItem(QGraphicsItem):
    """Weld Symbol (ISO / AWS standard notation)."""
    def __init__(self, *args):
        super().__init__()
        if len(args) >= 3 and isinstance(args[0], (int, float)):
            self.setPos(args[0], args[1])
            self.text = str(args[2])
        elif len(args) >= 1 and isinstance(args[0], QPointF):
            self.setPos(args[0])
            self.text = str(args[1]) if len(args) > 1 else "a=6mm"
        else:
            self.setPos(0, 0)
            self.text = "a=6mm (Fillet)"

        self.setFlag(QGraphicsItem.ItemIsMovable)

    def boundingRect(self):
        return QRectF(-10, -30, 80, 40)

    def paint(self, painter, option, widget):
        painter.setPen(QPen(QColor("#d97706"), 1.5))
        painter.drawLine(0, 0, 15, -15)
        painter.drawLine(15, -15, 65, -15)
        painter.setFont(QFont("Arial", 8, QFont.Weight.Bold))
        painter.drawText(18, -18, self.text)


class SectionCutLineItem(QGraphicsItem):
    """Section cut line A-A with arrowheads."""
    def __init__(self, *args):
        super().__init__()
        if len(args) >= 4:
            self.start_pt = QPointF(args[0], args[1])
            self.end_pt = QPointF(args[2], args[3])
            self.label = str(args[4]) if len(args) >= 5 else "A-A"
        elif len(args) >= 2 and isinstance(args[0], QPointF):
            self.start_pt = args[0]
            self.end_pt = args[1]
            self.label = str(args[2]) if len(args) >= 3 else "A-A"
        else:
            self.start_pt = QPointF(0, 0)
            self.end_pt = QPointF(200, 0)
            self.label = "A-A"

        self.setFlag(QGraphicsItem.ItemIsMovable)

    def boundingRect(self):
        return QRectF(self.start_pt, self.end_pt).normalized().adjusted(-25, -25, 25, 25)

    def paint(self, painter, option, widget):
        painter.setPen(QPen(QColor("#059669"), 2, Qt.PenStyle.DashDotLine))
        painter.drawLine(self.start_pt, self.end_pt)
        
        painter.setPen(QPen(QColor("#059669"), 2))
        painter.setFont(QFont("Arial", 10, QFont.Weight.Bold))
        painter.drawText(self.start_pt - QPointF(15, 10), self.label.split('-')[0])
        painter.drawText(self.end_pt + QPointF(10, 10), self.label.split('-')[0])


class RevisionCloudItem(QGraphicsItem):
    """Revision cloud ☁️ for marking drawing updates."""
    def __init__(self, *args):
        super().__init__()
        if len(args) >= 4:
            self.rect = QRectF(args[0], args[1], args[2], args[3])
        elif len(args) >= 1 and isinstance(args[0], QRectF):
            self.rect = args[0]
        else:
            self.rect = QRectF(0, 0, 100, 60)

        self.setFlag(QGraphicsItem.ItemIsMovable)
        self.setFlag(QGraphicsItem.ItemIsSelectable)

    def boundingRect(self):
        return self.rect.adjusted(-10, -10, 10, 10)

    def paint(self, painter, option, widget):
        painter.setPen(QPen(QColor("#dc2626"), 1.5))
        painter.setBrush(QBrush(QColor(220, 38, 38, 25)))
        path = QPainterPath()
        path.addRoundedRect(self.rect, 20, 20)
        painter.drawPath(path)


class PartMarkItem(QGraphicsItem):
    """Part mark badge with leader line (Tekla drawing mark parity)."""
    def __init__(self, x: float = 0.0, y: float = 0.0, text: str = "[p1] W310x38.7"):
        super().__init__()
        self.setPos(x, y)
        self.text = text
        self.setFlag(QGraphicsItem.ItemIsMovable)
        self.setFlag(QGraphicsItem.ItemIsSelectable)

    def boundingRect(self):
        return QRectF(-5, -25, 140, 35)

    def paint(self, painter, option, widget):
        painter.setPen(QPen(QColor("#0284c7"), 1.2))
        painter.drawLine(0, 0, 15, -10)
        painter.drawLine(15, -10, 125, -10)
        painter.setBrush(QBrush(QColor("#f0f9ff")))
        painter.drawRoundedRect(15, -22, 110, 18, 3, 3)
        painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        painter.setPen(QColor("#0369a1"))
        painter.drawText(QPointF(20, -9), self.text)


class AssemblyMarkItem(QGraphicsItem):
    """Assembly mark badge with leader line (Tekla drawing mark parity)."""
    def __init__(self, x: float = 0.0, y: float = 0.0, text: str = "[B/1] MAIN BEAM"):
        super().__init__()
        self.setPos(x, y)
        self.text = text
        self.setFlag(QGraphicsItem.ItemIsMovable)
        self.setFlag(QGraphicsItem.ItemIsSelectable)

    def boundingRect(self):
        return QRectF(-5, -25, 150, 35)

    def paint(self, painter, option, widget):
        painter.setPen(QPen(QColor("#f59e0b"), 1.2))
        painter.drawLine(0, 0, 15, -10)
        painter.drawLine(15, -10, 135, -10)
        painter.setBrush(QBrush(QColor("#fffbeb")))
        painter.drawRoundedRect(15, -22, 120, 18, 3, 3)
        painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        painter.setPen(QColor("#b45309"))
        painter.drawText(QPointF(20, -9), self.text)


class ElevationMarkItem(QGraphicsItem):
    """Tekla 2D Elevation Datum Mark ∇ +3000."""
    def __init__(self, x: float = 0.0, y: float = 0.0, text: str = "∇ +3000"):
        super().__init__()
        self.setPos(x, y)
        self.text = text
        self.setFlag(QGraphicsItem.ItemIsMovable)
        self.setFlag(QGraphicsItem.ItemIsSelectable)

    def boundingRect(self):
        return QRectF(-15, -20, 100, 35)

    def paint(self, painter, option, widget):
        painter.setPen(QPen(QColor("#0f172a"), 1.5))
        path = QPainterPath()
        path.moveTo(0, 0)
        path.lineTo(-6, -10)
        path.lineTo(6, -10)
        path.closeSubpath()
        painter.setBrush(QBrush(QColor("#0f172a")))
        painter.drawPath(path)
        painter.drawLine(0, -10, 60, -10)
        painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        painter.setPen(QColor("#0f172a"))
        painter.drawText(QPointF(8, -13), self.text)


class DrawingGraphicsView(QGraphicsView):
    """Custom view forwarding interactive drawing tool clicks to the canvas widget."""
    def __init__(self, scene, canvas_widget, parent=None):
        super().__init__(scene, parent)
        self.canvas_widget = canvas_widget

    def mousePressEvent(self, event):
        if getattr(self.canvas_widget, "active_tool", "SELECT") != "SELECT":
            scene_pos = self.mapToScene(event.pos())
            self.canvas_widget.handle_canvas_click(scene_pos, event.button())
            return
        super().mousePressEvent(event)


class DrawingCanvasWidget(QWidget):
    """Interactive Shop & GA Drawing Canvas Widget."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.scene = QGraphicsScene(self)
        self.scene.setBackgroundBrush(QBrush(QColor("#1e293b")))
        
        self.view = DrawingGraphicsView(self.scene, self, self)
        self.view.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.view.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        
        layout = QVBoxLayout(self)
        layout.addWidget(self.view)
        layout.setContentsMargins(0, 0, 0, 0)
        
        self.drawing_data = {}
        self.active_tool: str = "SELECT"
        self.sheet_size_name: str = "A1"
        self.sheet_width: float = 841.0
        self.sheet_height: float = 594.0
        self.scale_factor: float = 0.05
        self._pick_points: List[QPointF] = []
        self._setup_a1_sheet()

    def _setup_a1_sheet(self) -> None:
        self.sheet_rect = self.scene.addRect(0, 0, self.sheet_width, self.sheet_height, QPen(QColor("#0f172a"), 2), QBrush(QColor("#ffffff")))
        self.margin_rect = self.scene.addRect(10, 10, self.sheet_width - 20, self.sheet_height - 20, QPen(QColor("#0f172a"), 1, Qt.PenStyle.DashLine))

    def set_tool(self, tool_name: str) -> None:
        """Sets the active interactive detailing tool (Dimensions, Marks, Welds, CAD)."""
        self.active_tool = tool_name
        self._pick_points.clear()
        if tool_name == "SELECT":
            self.view.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
            self.view.setCursor(Qt.CursorShape.ArrowCursor)
        else:
            self.view.setDragMode(QGraphicsView.DragMode.NoDrag)
            self.view.setCursor(Qt.CursorShape.CrossCursor)

    def set_sheet_size(self, size_name: str) -> None:
        """Configures the sheet boundary dimensions, border margins, and title block."""
        sizes = {
            "A0": (1189.0, 841.0),
            "A1": (841.0, 594.0),
            "A2": (594.0, 420.0),
            "A3": (420.0, 297.0),
            "A4": (297.0, 210.0),
        }
        if size_name in sizes:
            self.sheet_size_name = size_name
            self.sheet_width, self.sheet_height = sizes[size_name]
            if hasattr(self, "sheet_rect") and self.sheet_rect in self.scene.items():
                self.sheet_rect.setRect(0, 0, self.sheet_width, self.sheet_height)
            if hasattr(self, "margin_rect") and self.margin_rect in self.scene.items():
                self.margin_rect.setRect(10, 10, self.sheet_width - 20, self.sheet_height - 20)
            if hasattr(self, "tb_box") and self.tb_box in self.scene.items():
                self.tb_box.setRect(self.sheet_width - 210, self.sheet_height - 110, 200, 100)
            self.fit_sheet()

    def handle_canvas_click(self, pos: QPointF, button: Qt.MouseButton) -> None:
        """Processes interactive clicks on the 2D drawing sheet based on the active tool."""
        if button != Qt.MouseButton.LeftButton:
            self._pick_points.clear()
            self.set_tool("SELECT")
            return

        tool = self.active_tool
        if tool in ("DIM_HORIZ", "DIM_VERT", "DIM_ALIGNED", "DIM_CHAIN", "SECTION_CUT", "ADD_REV_CLOUD", "CAD_LINE"):
            self._pick_points.append(pos)
            if len(self._pick_points) == 2:
                p1, p2 = self._pick_points
                self._pick_points.clear()
                scale_inv = 1.0 / self.scale_factor if self.scale_factor > 0 else 20.0
                if tool == "DIM_HORIZ":
                    val = abs(p2.x() - p1.x()) * scale_inv
                    dim = EditableDimensionItem(p1.x(), p2.y(), p2.x(), p2.y(), text=f"{val:.0f}")
                    self.scene.addItem(dim)
                elif tool == "DIM_VERT":
                    val = abs(p2.y() - p1.y()) * scale_inv
                    dim = EditableDimensionItem(p1.x(), p1.y(), p1.x(), p2.y(), text=f"{val:.0f}")
                    self.scene.addItem(dim)
                elif tool in ("DIM_ALIGNED", "DIM_CHAIN"):
                    val = math.hypot(p2.x() - p1.x(), p2.y() - p1.y()) * scale_inv
                    dim = EditableDimensionItem(p1.x(), p1.y(), p2.x(), p2.y(), text=f"{val:.0f}")
                    self.scene.addItem(dim)
                elif tool == "SECTION_CUT":
                    cut = SectionCutLineItem(p1.x(), p1.y(), p2.x(), p2.y(), "A-A")
                    self.scene.addItem(cut)
                elif tool == "ADD_REV_CLOUD":
                    rect = QRectF(p1, p2).normalized()
                    cloud = RevisionCloudItem(rect)
                    self.scene.addItem(cloud)
                elif tool == "CAD_LINE":
                    self.scene.addLine(p1.x(), p1.y(), p2.x(), p2.y(), QPen(QColor("#0f172a"), 1.5))
                self.set_tool("SELECT")
        elif tool == "DIM_ELEVATION":
            scale_inv = 1.0 / self.scale_factor if self.scale_factor > 0 else 20.0
            datum_y = 280.0
            elev = (datum_y - pos.y()) * scale_inv
            sign = "+" if elev >= 0 else ""
            txt = f"∇ {sign}{elev:.0f}"
            mark = ElevationMarkItem(pos.x(), pos.y(), text=txt)
            self.scene.addItem(mark)
            self.set_tool("SELECT")
        elif tool == "ADD_PART_MARK":
            mark = PartMarkItem(pos.x(), pos.y(), text="[p1] W310x38.7")
            self.scene.addItem(mark)
            self.set_tool("SELECT")
        elif tool == "ADD_ASS_MARK":
            mark = AssemblyMarkItem(pos.x(), pos.y(), text="[B/1] MAIN BEAM")
            self.scene.addItem(mark)
            self.set_tool("SELECT")
        elif tool == "ADD_WELD_SYMBOL":
            weld = WeldSymbolItem(pos.x(), pos.y(), "a=6mm (Fillet)")
            self.scene.addItem(weld)
            self.set_tool("SELECT")
        elif tool == "CAD_TEXT":
            t_item = self.scene.addText("NOTE: ALL BOLTS GRADE 8.8 UNLESS NOTED")
            t_item.setFont(QFont("Arial", 9, QFont.Weight.Bold))
            t_item.setDefaultTextColor(QColor("#0f172a"))
            t_item.setPos(pos)
            self.set_tool("SELECT")

    def export_to_pdf(self, filepath: str) -> bool:
        """Exports current 2D drawing sheet to vector PDF."""
        try:
            from PySide6.QtGui import QPdfWriter, QPageSize, QPageLayout
            from PySide6.QtCore import QMarginsF
            
            writer = QPdfWriter(filepath)
            ps_map = {
                "A0": QPageSize.PageSizeId.A0,
                "A1": QPageSize.PageSizeId.A1,
                "A2": QPageSize.PageSizeId.A2,
                "A3": QPageSize.PageSizeId.A3,
                "A4": QPageSize.PageSizeId.A4,
            }
            page_id = ps_map.get(self.sheet_size_name, QPageSize.PageSizeId.A1)
            writer.setPageSize(QPageSize(page_id))
            writer.setPageOrientation(QPageLayout.Orientation.Landscape)
            writer.setPageMargins(QMarginsF(0, 0, 0, 0))
            
            painter = QPainter(writer)
            self.scene.render(painter, target=QRectF(0, 0, self.sheet_width, self.sheet_height), source=QRectF(0, 0, self.sheet_width, self.sheet_height))
            painter.end()
            return True
        except Exception as e:
            print(f"Notice exporting PDF: {e}")
            return False

    def export_to_dxf(self, filepath: str) -> bool:
        """Exports current 2D drawing sheet elements to ASCII DXF."""
        try:
            lines = [
                "0", "SECTION",
                "2", "HEADER",
                "0", "ENDSEC",
                "0", "SECTION",
                "2", "TABLES",
                "0", "TABLE",
                "2", "LAYER",
                "0", "LAYER", "2", "OUTLINE", "70", "0", "62", "7", "6", "CONTINUOUS",
                "0", "LAYER", "2", "GRIDS", "70", "0", "62", "8", "6", "CONTINUOUS",
                "0", "LAYER", "2", "DIMENSIONS", "70", "0", "62", "4", "6", "CONTINUOUS",
                "0", "LAYER", "2", "ANNOTATIONS", "70", "0", "62", "1", "6", "CONTINUOUS",
                "0", "ENDTAB",
                "0", "ENDSEC",
                "0", "SECTION",
                "2", "ENTITIES"
            ]
            lines.extend([
                "0", "LINE", "8", "OUTLINE",
                "10", "0.0", "20", "0.0", "30", "0.0",
                "11", str(self.sheet_width), "21", "0.0", "31", "0.0",
                "0", "LINE", "8", "OUTLINE",
                "10", str(self.sheet_width), "20", "0.0", "30", "0.0",
                "11", str(self.sheet_width), "21", str(self.sheet_height), "31", "0.0",
                "0", "LINE", "8", "OUTLINE",
                "10", str(self.sheet_width), "20", str(self.sheet_height), "30", "0.0",
                "11", "0.0", "21", str(self.sheet_height), "31", "0.0",
                "0", "LINE", "8", "OUTLINE",
                "10", "0.0", "20", str(self.sheet_height), "30", "0.0",
                "11", "0.0", "21", "0.0", "31", "0.0"
            ])
            for item in self.scene.items():
                if isinstance(item, EditableDimensionItem):
                    p1 = item.start_pt
                    p2 = item.end_pt
                    lines.extend([
                        "0", "LINE", "8", "DIMENSIONS",
                        "10", f"{p1.x():.2f}", "20", f"{self.sheet_height - p1.y():.2f}", "30", "0.0",
                        "11", f"{p2.x():.2f}", "21", f"{self.sheet_height - p2.y():.2f}", "31", "0.0",
                        "0", "TEXT", "8", "DIMENSIONS",
                        "10", f"{(p1.x()+p2.x())/2:.2f}", "20", f"{self.sheet_height - (p1.y()+p2.y())/2:.2f}", "30", "0.0",
                        "40", "12.0",
                        "1", str(item.text_label)
                    ])
                elif isinstance(item, (PartMarkItem, AssemblyMarkItem, WeldSymbolItem, ElevationMarkItem)):
                    pos = item.pos()
                    txt = getattr(item, "text", "MARK")
                    lines.extend([
                        "0", "TEXT", "8", "ANNOTATIONS",
                        "10", f"{pos.x():.2f}", "20", f"{self.sheet_height - pos.y():.2f}", "30", "0.0",
                        "40", "14.0",
                        "1", str(txt)
                    ])
            lines.extend([
                "0", "ENDSEC",
                "0", "EOF"
            ])
            with open(filepath, "w", encoding="utf-8") as f:
                f.write("\n".join(lines))
            return True
        except Exception as e:
            print(f"Notice exporting DXF: {e}")
            return False

    def load_drawing_data(self, drawing_data: dict) -> None:
        self.drawing_data = drawing_data
        self.scene.clear()

        # Paper Sheet Outline (configured sheet size)
        self.sheet_rect = self.scene.addRect(0, 0, self.sheet_width, self.sheet_height, QPen(QColor("#0f172a"), 2), QBrush(QColor("#ffffff")))
        self.margin_rect = self.scene.addRect(10, 10, self.sheet_width - 20, self.sheet_height - 20, QPen(QColor("#0f172a"), 1, Qt.PenStyle.DashLine))
        self.tb_box = self.scene.addRect(self.sheet_width - 210, self.sheet_height - 110, 200, 100, QPen(QColor("#0f172a"), 2), QBrush(QColor("#f8fafc")))

        # Title Block Box
        tb_box = self.scene.addRect(631, 484, 200, 100, QPen(QColor("#0f172a"), 2), QBrush(QColor("#f8fafc")))
        proj_name = drawing_data.get("project_name", "NexTructures Project")
        dwg_no = drawing_data.get("drawing_number", "GA-001")
        scale = drawing_data.get("scale", "1:50")

        tb_title = self.scene.addText(proj_name)
        tb_title.setFont(QFont("Arial", 10, QFont.Weight.Bold))
        tb_title.setPos(640, 490)

        tb_dwg = self.scene.addText(f"DWG NO: {dwg_no} | SCALE {scale}")
        tb_dwg.setFont(QFont("Arial", 8))
        tb_dwg.setPos(640, 520)

        # Draw Grid Lines
        scale_factor = 0.05
        offset_x, offset_y = 350, 280

        for gl in drawing_data.get("grid_lines", []):
            sx = gl["start"][0] * scale_factor + offset_x
            sy = -gl["start"][1] * scale_factor + offset_y
            ex = gl["end"][0] * scale_factor + offset_x
            ey = -gl["end"][1] * scale_factor + offset_y
            self.scene.addLine(sx, sy, ex, ey, QPen(QColor("#94a3b8"), 1, Qt.PenStyle.DashDotLine))

        # Draw Members
        for m in drawing_data.get("members", []):
            sx = m["start"][0] * scale_factor + offset_x
            sy = -m["start"][1] * scale_factor + offset_y
            ex = m["end"][0] * scale_factor + offset_x
            ey = -m["end"][1] * scale_factor + offset_y
            w = max(10, m.get("width", 200) * scale_factor)

            rect = self.scene.addRect(sx, sy - w/2, ex - sx if ex != sx else w, ey - sy if ey != sy else w, QPen(QColor("#0284c7"), 2), QBrush(QColor("#e0f2fe")))

        # Add Dimensions
        for d in drawing_data.get("dimensions", []):
            sx = d["start"][0] * scale_factor + offset_x
            sy = -d["start"][1] * scale_factor + offset_y
            ex = d["end"][0] * scale_factor + offset_x
            ey = -d["end"][1] * scale_factor + offset_y
            dim = EditableDimensionItem(sx, sy, ex, ey, text=d["text"])
            self.scene.addItem(dim)

        self.view.fitInView(self.sheet_rect, Qt.AspectRatioMode.KeepAspectRatio)

    def zoom_in(self) -> None:
        self.view.scale(1.2, 1.2)

    def zoom_out(self) -> None:
        self.view.scale(1.0 / 1.2, 1.0 / 1.2)

    def fit_sheet(self) -> None:
        self.view.fitInView(self.sheet_rect, Qt.AspectRatioMode.KeepAspectRatio)
