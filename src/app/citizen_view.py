"""Vatandaş sorgu sekmesi: yalnızca ulaşmış ön bilgiler; veri girişi yoktur (tez 3.10.2).

`controller` yerine, aynı üç şeyi sağlayan herhangi bir kaynak verilebilir: `neighborhoods()`,
`citizen_lookup(neighborhood_id, query)` ve `clock` (yerel denetleyici veya uzaktan `RemoteCitizenSource`).
"""
from PySide6.QtCore import Qt
from PySide6.QtGui import QBrush, QColor, QFont
from PySide6.QtWidgets import (QComboBox, QHBoxLayout, QHeaderView, QLabel, QLineEdit,
                               QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

from src.app import labels

COLUMNS = ["Bina", "Adres", "Durum", "Görüntü değerlendirmesi", "Sensör", "Rapor zamanı"]


class CitizenView(QWidget):
    def __init__(self, controller, parent=None):
        super().__init__(parent)
        self.controller = controller
        layout = QVBoxLayout(self)
        banner = QLabel(labels.CITIZEN_BANNER)
        banner.setWordWrap(True)
        banner.setStyleSheet("background:#fff4d6;border:1px solid #e6c36a;border-radius:6px;padding:8px;color:#5a4300;")
        layout.addWidget(banner)

        bar = QHBoxLayout()
        self.hood = QComboBox()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Bina numarası (örn. B012) veya bina adı")
        self.search.setClearButtonEnabled(True)
        bar.addWidget(QLabel("Mahalle:"))
        bar.addWidget(self.hood)
        bar.addWidget(self.search, 1)
        layout.addLayout(bar)

        self.clock = QLabel()
        self.clock.setStyleSheet("color:#555;")
        layout.addWidget(self.clock)
        self.table = QTableWidget(0, len(COLUMNS))
        self.table.setHorizontalHeaderLabels(COLUMNS)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setWordWrap(True)
        self.table.verticalHeader().setVisible(False)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.Interactive)
        for i, w in enumerate((150, 190, 140, 300, 300, 90)):
            self.table.setColumnWidth(i, w)
        header.setStretchLastSection(True)
        layout.addWidget(self.table, 1)
        self.empty = QLabel()
        self.empty.setStyleSheet("color:#555;")
        layout.addWidget(self.empty)

        self.set_neighborhoods(controller.neighborhoods())
        self.hood.currentIndexChanged.connect(self.refresh)
        self.search.textChanged.connect(self.refresh)

    def set_neighborhoods(self, neighborhoods):
        """Mahalle listesini kurar (seçili mahalle varsa korunur). Uzaktan bağlantıda ilk veriyle gelir."""
        current = self.hood.currentData()
        self.hood.blockSignals(True)
        self.hood.clear()
        self.hood.addItem("Tüm mahalleler", None)
        for h in neighborhoods:
            self.hood.addItem(h["name"], h["neighborhood_id"])
        index = self.hood.findData(current)
        self.hood.setCurrentIndex(max(index, 0))
        self.hood.blockSignals(False)

    def refresh(self):
        rows = self.controller.citizen_lookup(self.hood.currentData(), self.search.text())
        self.clock.setText(f"Simülasyon saati: dakika {self.controller.clock:.0f}  ·  "
                           f"{sum(r['has_record'] for r in rows)} / {len(rows)} binada kayıt var")
        self.table.setRowCount(len(rows))
        for i, r in enumerate(rows):
            time = "—" if r["report_min"] is None else f"dk {r['report_min']:.0f}"
            cells = [f"{r['building_id']}\n{r['building_name']}", f"{r['address']}\n{r['neighborhood']}",
                     r["status"], r["image_text"] or "—", r["sensor_text"] or "—", time]
            for j, text in enumerate(cells):
                item = QTableWidgetItem(text)
                item.setFlags(item.flags() & ~Qt.ItemIsEditable)
                if j == 2:
                    font = QFont(item.font())
                    font.setBold(True)
                    if r["status"] == labels.NO_RECORD:
                        font.setItalic(True)
                        item.setForeground(QBrush(QColor("#6b7280")))
                    elif r["status"] == labels.STATUS_REVIEW:
                        item.setForeground(QBrush(QColor("#b45309")))
                    else:
                        item.setForeground(QBrush(QColor("#1d4ed8")))
                    item.setFont(font)
                self.table.setItem(i, j, item)
        self.table.resizeRowsToContents()
        self.empty.setText("" if rows else "Bu arama için bina bulunamadı.")
