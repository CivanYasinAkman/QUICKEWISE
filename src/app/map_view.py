"""Mahalle haritası: yollar, kapalı yollar, binalar ve ekipler (kurgusal senaryo koordinatları)."""
import math

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QFont, QPainter, QPen, QPolygonF
from PySide6.QtWidgets import QToolTip, QWidget

from src.app import labels

PRIORITY_COLOR = {1: QColor("#4c78a8"), 2: QColor("#f2a900"), 3: QColor("#d62728")}
CLOSED = QColor("#d62728")
HOOD_TINT = [QColor(76, 120, 168, 22), QColor(82, 163, 114, 22), QColor(160, 110, 190, 22)]


class MapView(QWidget):
    buildingClicked = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.data = None
        self.selected = None
        self._hit = []  # (x, y, building_dict)
        self.setMinimumSize(520, 420)
        self.setMouseTracking(True)

    def set_data(self, data):
        self.data = data
        self.update()

    def select(self, building_id):
        self.selected = building_id
        self.update()

    # ---------- dönüşüm ----------
    def _transform(self):
        xs = [n["x_km"] for n in self.data["nodes"]]
        ys = [n["y_km"] for n in self.data["nodes"]]
        pad_x, pad_y = 0.35, 0.45
        x0, x1, y0, y1 = min(xs) - pad_x, max(xs) + pad_x, min(ys) - pad_y, max(ys) + pad_y
        scale = min(self.width() / (x1 - x0), (self.height() - 28) / (y1 - y0))
        ox = (self.width() - scale * (x1 - x0)) / 2
        oy = (self.height() - 28 - scale * (y1 - y0)) / 2
        return lambda x, y: QPointF(ox + (x - x0) * scale, oy + (y1 - y) * scale), scale

    # ---------- çizim ----------
    def paintEvent(self, _):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.fillRect(self.rect(), QColor("#fbfbfa"))
        if not self.data:
            return
        to_px, scale = self._transform()
        nodes = {n["node_id"]: n for n in self.data["nodes"]}
        self._hit = []

        for index, (hood_id, name) in enumerate(self._neighborhoods(nodes)):
            members = [n for n in nodes.values() if n["neighborhood"] == name]
            a = to_px(min(n["x_km"] for n in members) - 0.2, max(n["y_km"] for n in members) + 0.22)
            b = to_px(max(n["x_km"] for n in members) + 0.2, min(n["y_km"] for n in members) - 0.2)
            rect = QRectF(a, b)
            painter.setPen(Qt.NoPen)
            painter.setBrush(HOOD_TINT[index % 3])
            painter.drawRoundedRect(rect, 10, 10)
            painter.setPen(QColor("#555"))
            painter.setFont(QFont(self.font().family(), 9, QFont.Bold))
            painter.drawText(rect.adjusted(8, 4, 0, 0), Qt.AlignTop | Qt.AlignLeft, name)

        for road in self.data["roads"]:
            a, b = nodes[road["from_node"]], nodes[road["to_node"]]
            pa, pb = to_px(a["x_km"], a["y_km"]), to_px(b["x_km"], b["y_km"])
            width = {"MAIN": 3.2, "LOCAL": 1.8, "ACCESS": 1.0}[road["road_type"]]
            if road["is_open"]:
                painter.setPen(QPen(QColor("#9a9a96") if road["road_type"] != "ACCESS" else QColor("#c9c9c4"), width))
            else:
                pen = QPen(CLOSED, max(width, 2.6), Qt.DashLine)
                painter.setPen(pen)
            painter.drawLine(pa, pb)
            if not road["is_open"]:
                mid = QPointF((pa.x() + pb.x()) / 2, (pa.y() + pb.y()) / 2)
                painter.setPen(QPen(CLOSED, 2))
                painter.setBrush(QColor("white"))
                painter.drawEllipse(mid, 7, 7)
                painter.drawLine(mid + QPointF(-3, -3), mid + QPointF(3, 3))
                painter.drawLine(mid + QPointF(-3, 3), mid + QPointF(3, -3))

        for n in nodes.values():  # kavşaklar
            if n["node_type"] == "JUNCTION":
                painter.setPen(Qt.NoPen)
                painter.setBrush(QColor("#b4b4af"))
                painter.drawEllipse(to_px(n["x_km"], n["y_km"]), 2.6, 2.6)

        center = next((n for n in nodes.values() if n["node_type"] == "CENTER"), None)
        if center:
            c = to_px(center["x_km"], center["y_km"])
            painter.setPen(QPen(QColor("#1f2937"), 1.5))
            painter.setBrush(QColor("#1f2937"))
            painter.drawPolygon(QPolygonF([c + QPointF(0, -11), c + QPointF(11, 0), c + QPointF(0, 11), c + QPointF(-11, 0)]))
            painter.setPen(QColor("#1f2937"))
            painter.setFont(QFont(self.font().family(), 8, QFont.Bold))
            painter.drawText(c + QPointF(-34, -16), "Koordinasyon Merkezi")

        for b in self.data["buildings"]:
            self._draw_building(painter, to_px, nodes, b)
        self._draw_teams(painter, to_px)
        self._draw_legend(painter)

    def _neighborhoods(self, nodes):
        seen = {}
        for n in nodes.values():
            if n["neighborhood"]:
                seen.setdefault(n["neighborhood_id"], n["neighborhood"])
        return sorted(seen.items())

    def _draw_building(self, painter, to_px, nodes, b):
        node = nodes[next(k for k, v in nodes.items() if v["node_name"] == b["building_name"])]
        p = to_px(node["x_km"], node["y_km"])
        self._hit.append((p.x(), p.y(), b))
        size, priority, state = 14, b["priority"], b["mission_state"]
        rect = QRectF(p.x() - size / 2, p.y() - size / 2, size, size)
        if state == "NO_REPORT":
            painter.setPen(QPen(QColor("#8d8d88"), 1.4, Qt.DashLine))
            painter.setBrush(QColor("#ffffff"))
        else:
            color = PRIORITY_COLOR.get(priority, QColor("#9aa0a6"))
            if state == "COMPLETE":
                color = QColor(color.red(), color.green(), color.blue(), 90)
            painter.setPen(QPen(QColor("#1f2937"), 2.2 if state in ("EN_ROUTE", "ON_SITE", "STRANDED") else 1.0))
            painter.setBrush(color)
        painter.drawRoundedRect(rect, 3, 3)
        if state == "COMPLETE":
            painter.setPen(QPen(QColor("#1f7a3d"), 2.2))
            painter.drawLine(p + QPointF(-4, 0), p + QPointF(-1, 3.5))
            painter.drawLine(p + QPointF(-1, 3.5), p + QPointF(5, -4))
        if b["review_status"] == "CONFLICTING_EVIDENCE" and state != "NO_REPORT":
            painter.setPen(QColor("white"))
            painter.setFont(QFont(self.font().family(), 8, QFont.Bold))
            painter.drawText(rect, Qt.AlignCenter, "?")
        if b["building_id"] == self.selected:
            painter.setPen(QPen(QColor("#0b57d0"), 2.4))
            painter.setBrush(Qt.NoBrush)
            painter.drawRoundedRect(rect.adjusted(-4, -4, 4, 4), 6, 6)
        painter.setPen(QColor("#444"))
        painter.setFont(QFont(self.font().family(), 7))
        painter.drawText(QRectF(p.x() - 22, p.y() + 8, 44, 12), Qt.AlignCenter, b["building_id"])

    def _draw_teams(self, painter, to_px):
        groups = {}
        for t in self.data["teams"]:
            groups.setdefault((round(t["x_km"], 3), round(t["y_km"], 3)), []).append(t)
        for members in groups.values():
            for i, t in enumerate(members):
                p = to_px(t["x_km"], t["y_km"]) + QPointF((i - (len(members) - 1) / 2) * 17 if len(members) > 1 else 15, 22 if len(members) > 1 else -15)
                stranded = t["state"] == "STRANDED"
                painter.setPen(QPen(QColor("white"), 1.2))
                painter.setBrush(QColor("#e8590c") if stranded else QColor("#111827"))
                painter.drawPolygon(QPolygonF([p + QPointF(0, -8), p + QPointF(8, 7), p + QPointF(-8, 7)]))
                painter.setPen(QColor("#111827"))
                painter.setFont(QFont(self.font().family(), 7, QFont.Bold))
                painter.drawText(QRectF(p.x() - 14, p.y() + 8, 28, 11), Qt.AlignCenter, t["team_id"])

    def _draw_legend(self, painter):
        items = [("Rapor yok", QColor("white"), True), ("Öncelik 1", PRIORITY_COLOR[1], False),
                 ("Öncelik 2", PRIORITY_COLOR[2], False), ("Öncelik 3", PRIORITY_COLOR[3], False)]
        x, y = 10, self.height() - 16
        painter.setFont(QFont(self.font().family(), 8))
        for text, color, dashed in items:
            painter.setPen(QPen(QColor("#8d8d88"), 1.2, Qt.DashLine if dashed else Qt.SolidLine))
            painter.setBrush(color)
            painter.drawRoundedRect(QRectF(x, y - 5, 10, 10), 2, 2)
            painter.setPen(QColor("#333"))
            painter.drawText(QPointF(x + 14, y + 4), text)
            x += 14 + painter.fontMetrics().horizontalAdvance(text) + 12
        for text, mark in (("Kapalı yol", "x"), ("Ekip", "t"), ("Çelişkili kanıt (?)", "")):
            if mark == "x":
                painter.setPen(QPen(CLOSED, 2, Qt.DashLine))
                painter.drawLine(QPointF(x, y), QPointF(x + 14, y))
                x += 18
            elif mark == "t":
                painter.setPen(Qt.NoPen)
                painter.setBrush(QColor("#111827"))
                painter.drawPolygon(QPolygonF([QPointF(x + 5, y - 5), QPointF(x + 10, y + 4), QPointF(x, y + 4)]))
                x += 14
            painter.setPen(QColor("#333"))
            painter.drawText(QPointF(x, y + 4), text)
            x += painter.fontMetrics().horizontalAdvance(text) + 12

    # ---------- fare ----------
    def _nearest(self, pos):
        best = None
        for x, y, b in self._hit:
            d = math.hypot(x - pos.x(), y - pos.y())
            if d <= 14 and (best is None or d < best[0]):
                best = (d, b)
        return best[1] if best else None

    def mouseMoveEvent(self, event):
        b = self._nearest(event.position())
        if b:
            QToolTip.showText(event.globalPosition().toPoint(), (
                f"{b['building_id']} · {b['building_name']}\n{b['street']} No: {b['door_no']}\n"
                f"Durum: {labels.MISSION[b['mission_state']]}\n"
                f"İnceleme: {labels.REVIEW[b['review_status']]}"), self)
        else:
            QToolTip.hideText()

    def mousePressEvent(self, event):
        b = self._nearest(event.position())
        if b:
            self.selected = b["building_id"]
            self.update()
            self.buildingClicked.emit(b["building_id"])
