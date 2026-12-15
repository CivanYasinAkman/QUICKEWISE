"""Yardım penceresi: haritadaki sembollerin ve ekranın kısa açıklaması."""
from PySide6.QtCore import QPointF, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen, QPolygonF
from PySide6.QtWidgets import (QDialog, QDialogButtonBox, QFrame, QGridLayout, QLabel, QScrollArea,
                               QVBoxLayout, QWidget)

from src.app import labels
from src.app.map_view import CLOSED, PRIORITY_COLOR

INK = QColor("#1f2937")


class Swatch(QWidget):
    """Haritadaki bir sembolün küçük bir kopyasını (aynı renk ve şekille) çizer."""

    def __init__(self, kind, parent=None):
        super().__init__(parent)
        self.kind = kind
        self.setFixedSize(QSize(46, 26))

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        c = QPointF(self.width() / 2, self.height() / 2)
        square = QRectF(c.x() - 7, c.y() - 7, 14, 14)
        k = self.kind
        if k == "no_report":
            p.setPen(QPen(QColor("#8d8d88"), 1.4, Qt.DashLine))
            p.setBrush(QColor("white"))
            p.drawRoundedRect(square, 3, 3)
        elif k in ("p1", "p2", "p3"):
            p.setPen(QPen(INK, 1.0))
            p.setBrush(PRIORITY_COLOR[int(k[1])])
            p.drawRoundedRect(square, 3, 3)
        elif k == "active":
            p.setPen(QPen(INK, 2.2))
            p.setBrush(PRIORITY_COLOR[3])
            p.drawRoundedRect(square, 3, 3)
        elif k == "done":
            base = PRIORITY_COLOR[3]
            p.setPen(QPen(INK, 1.0))
            p.setBrush(QColor(base.red(), base.green(), base.blue(), 90))
            p.drawRoundedRect(square, 3, 3)
            p.setPen(QPen(QColor("#1f7a3d"), 2.2))
            p.drawLine(c + QPointF(-4, 0), c + QPointF(-1, 3.5))
            p.drawLine(c + QPointF(-1, 3.5), c + QPointF(5, -4))
        elif k == "conflict":
            p.setPen(QPen(INK, 1.0))
            p.setBrush(PRIORITY_COLOR[3])
            p.drawRoundedRect(square, 3, 3)
            p.setPen(QColor("white"))
            p.setFont(QFont(self.font().family(), 8, QFont.Bold))
            p.drawText(square, Qt.AlignCenter, "?")
        elif k in ("team", "stranded"):
            p.setPen(QPen(QColor("white"), 1.2))
            p.setBrush(QColor("#e8590c") if k == "stranded" else QColor("#111827"))
            p.drawPolygon(QPolygonF([c + QPointF(0, -9), c + QPointF(9, 8), c + QPointF(-9, 8)]))
        elif k == "center":
            p.setPen(QPen(INK, 1.5))
            p.setBrush(INK)
            p.drawPolygon(QPolygonF([c + QPointF(0, -11), c + QPointF(11, 0), c + QPointF(0, 11), c + QPointF(-11, 0)]))
        elif k == "road":
            p.setPen(QPen(QColor("#9a9a96"), 3.2))
            p.drawLine(QPointF(4, c.y()), QPointF(self.width() - 4, c.y()))
        elif k == "closed":
            p.setPen(QPen(CLOSED, 2.6, Qt.DashLine))
            p.drawLine(QPointF(4, c.y()), QPointF(self.width() - 4, c.y()))
            p.setPen(QPen(CLOSED, 2))
            p.setBrush(QColor("white"))
            p.drawEllipse(c, 7, 7)
            p.drawLine(c + QPointF(-3, -3), c + QPointF(3, 3))
            p.drawLine(c + QPointF(-3, 3), c + QPointF(3, -3))
        elif k == "selected":
            p.setPen(QPen(INK, 1.0))
            p.setBrush(PRIORITY_COLOR[2])
            p.drawRoundedRect(square, 3, 3)
            p.setPen(QPen(QColor("#0b57d0"), 2.4))
            p.setBrush(Qt.NoBrush)
            p.drawRoundedRect(square.adjusted(-4, -4, 4, 4), 6, 6)


def _heading(text):
    label = QLabel(text)
    label.setFont(QFont(label.font().family(), 12, QFont.Bold))
    return label


def _paragraph(text, bullet=True):
    label = QLabel(("•  " if bullet else "") + text)
    label.setWordWrap(True)
    label.setTextInteractionFlags(Qt.TextSelectableByMouse)
    return label


class HelpDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(labels.HELP_TITLE)
        self.resize(760, 720)
        outer = QVBoxLayout(self)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        body = QWidget()
        layout = QVBoxLayout(body)

        layout.addWidget(_heading(labels.HELP_MAP_TITLE))
        grid = QGridLayout()
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(8)
        grid.setColumnStretch(2, 1)
        for row, (kind, name, text) in enumerate(labels.HELP_SYMBOLS):
            grid.addWidget(Swatch(kind), row, 0, Qt.AlignCenter)
            title = QLabel(f"<b>{name}</b>")
            title.setMinimumWidth(190)
            grid.addWidget(title, row, 1, Qt.AlignTop)
            grid.addWidget(_paragraph(text, bullet=False), row, 2)
        layout.addLayout(grid)
        layout.addWidget(_paragraph("Renkli zemin panelleri üç mahalleyi (Çınar, Papatya, Yıldız) gösterir."
                                    , bullet=False))

        layout.addSpacing(6)
        layout.addWidget(_heading(labels.HELP_USE_TITLE))
        for text in labels.HELP_USE:
            layout.addWidget(_paragraph(text))

        layout.addSpacing(6)
        layout.addWidget(_heading(labels.HELP_NOTE_TITLE))
        for text in labels.HELP_NOTES:
            layout.addWidget(_paragraph(text))
        layout.addStretch(1)

        scroll.setWidget(body)
        outer.addWidget(scroll)
        buttons = QDialogButtonBox(QDialogButtonBox.Close)
        buttons.rejected.connect(self.reject)
        buttons.button(QDialogButtonBox.Close).setText("Kapat")
        outer.addWidget(buttons)
