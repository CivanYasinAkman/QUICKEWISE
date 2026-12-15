"""QUAKEWISE ana pencere: operatör paneli ve vatandaş sorgu sekmesi."""
import time

from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import QBrush, QColor, QFont
from PySide6.QtWidgets import (QComboBox, QDoubleSpinBox, QHBoxLayout, QHeaderView, QLabel,
                               QMainWindow, QProgressBar, QPushButton, QSplitter, QTableWidget,
                               QTableWidgetItem, QTabWidget, QTextBrowser, QVBoxLayout, QWidget)

from src.app import labels
from src.app.citizen_view import CitizenView
from src.app.help_dialog import HelpDialog
from src.app.map_view import MapView

TICK_MS = 50
SPEEDS = [("2 dk/sn", 2.0), ("5 dk/sn", 5.0), ("15 dk/sn", 15.0), ("40 dk/sn", 40.0)]
PRIORITY_BG = {3: "#fde4e1", 2: "#fff1cc", 1: "#e3edf8"}


def make_table(columns, widths):
    table = QTableWidget(0, len(columns))
    table.setHorizontalHeaderLabels(columns)
    table.setEditTriggers(QTableWidget.NoEditTriggers)
    table.setSelectionBehavior(QTableWidget.SelectRows)
    table.setSelectionMode(QTableWidget.SingleSelection)
    table.verticalHeader().setVisible(False)
    table.horizontalHeader().setSectionResizeMode(QHeaderView.Interactive)
    for i, w in enumerate(widths):
        table.setColumnWidth(i, w)
    table.horizontalHeader().setStretchLastSection(True)
    return table


class MainWindow(QMainWindow):
    def __init__(self, controller, share=None, addresses=()):
        """`share`: yerel ağda vatandaş anlık görüntüsünü yayınlayan ShareServer (yoksa ağ paylaşımı kapalı)."""
        super().__init__()
        self.controller = controller
        self.share = share
        self.addresses = list(addresses)
        self._last_publish = 0.0
        self.setWindowTitle("QUAKEWISE · Deprem Hasar Değerlendirme ve Müdahale (akademik simülasyon)")
        self.resize(1480, 860)
        self.timer = QTimer(self)
        self.timer.setInterval(TICK_MS)
        self.timer.timeout.connect(self._tick)

        tabs = QTabWidget()
        tabs.addTab(self._build_operator(), "Operatör paneli")
        self.citizen = CitizenView(controller)
        tabs.addTab(self.citizen, "Vatandaş ekranı (önizleme)")
        self.tabs = tabs
        self.setCentralWidget(tabs)
        self.statusBar().showMessage("Veriler: sentetik senaryo; görüntü sınıfları model tahmini; "
                                     "sensör verisi sentetik; yol olayları simüle. Gerçek müdahale emri üretmez.")
        self.reset()

    # ---------- yerleşim ----------
    def show_help(self):
        """Harita sembollerini ve ekranın kullanımını açıklayan pencere."""
        self.help_dialog = HelpDialog(self)
        self.help_dialog.show()

    def _build_operator(self):
        page = QWidget()
        layout = QVBoxLayout(page)

        bar = QHBoxLayout()
        self.scenario = QComboBox()
        self.scenario.addItems(self.controller.scenario_names())
        self.policy = QComboBox()
        self.policy.addItems(self.controller.policy_names())
        self.policy.setCurrentText("QUAKEWISE")
        self.service = QDoubleSpinBox()
        self.service.setRange(1, 120)
        self.service.setValue(30)
        self.service.setSuffix(" dk")
        self.speed = QComboBox()
        for text, _ in SPEEDS:
            self.speed.addItem(text)
        self.speed.setCurrentIndex(1)
        self.play = QPushButton("▶ Başlat")
        self.stepb = QPushButton("⏭ Adım")
        self.resetb = QPushButton("↺ Sıfırla")
        self.helpb = QPushButton("? Yardım")
        for widget, label in ((self.scenario, "Senaryo:"), (self.policy, "Politika:"),
                              (self.service, "Hizmet süresi:"), (self.speed, "Hız:")):
            bar.addWidget(QLabel(label))
            bar.addWidget(widget)
        bar.addStretch(1)
        for b in (self.play, self.stepb, self.resetb, self.helpb):
            bar.addWidget(b)
        layout.addLayout(bar)

        self.net_label = QLabel()
        self.net_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.net_label.setStyleSheet("background:#e8f1fb;border:1px solid #b6cde8;border-radius:6px;padding:5px 8px;")
        layout.addWidget(self.net_label)
        self._show_network()

        clock_row = QHBoxLayout()
        self.clock = QLabel()
        self.clock.setFont(QFont(self.font().family(), 13, QFont.Bold))
        self.progress = QProgressBar()
        self.progress.setTextVisible(False)
        self.progress.setFixedHeight(10)
        clock_row.addWidget(self.clock)
        clock_row.addWidget(self.progress, 1)
        layout.addLayout(clock_row)

        split = QSplitter(Qt.Horizontal)
        self.map = MapView()
        split.addWidget(self.map)
        side = QTabWidget()
        self.buildings = make_table(["Bina", "Durum", "Görüntü", "Sensör", "Öncelik",
                                     "İnceleme durumu", "Ekip", "Tahmini kişi*"],
                                    [175, 130, 72, 88, 62, 230, 48, 95])
        self.teams = make_table(["Ekip", "Durum", "Konum", "Hedef bina"], [60, 150, 260, 90])
        self.events = make_table(["Dk", "Olay", "Hedef", "Ayrıntı"], [50, 130, 80, 260])
        self.summary = QTextBrowser()
        side.addTab(self.buildings, "Binalar")
        side.addTab(self.teams, "Ekipler")
        side.addTab(self.events, "Olay günlüğü")
        side.addTab(self.summary, "Özet")
        split.addWidget(side)
        split.setSizes([620, 820])
        split.setStretchFactor(0, 5)
        split.setStretchFactor(1, 7)
        layout.addWidget(split, 1)
        note = QLabel("* Tahmini kişi sayısı: daire × ortalama kişi × doluluk varsayımıdır; doğrulanmış bir sayı değildir.")
        note.setStyleSheet("color:#666;font-size:11px;")
        layout.addWidget(note)

        self.play.clicked.connect(self.toggle_play)
        self.stepb.clicked.connect(self.step)
        self.resetb.clicked.connect(self.reset)
        self.helpb.clicked.connect(self.show_help)
        self.scenario.currentIndexChanged.connect(self.reset)
        self.policy.currentIndexChanged.connect(self.reset)
        self.service.editingFinished.connect(self.reset)
        self.buildings.itemSelectionChanged.connect(self._row_selected)
        self.map.buildingClicked.connect(self._map_clicked)
        return page

    def _show_network(self):
        if self.share is None:
            self.net_label.setText(f"<b>{labels.NETWORK_OFF}</b>")
            return
        if not self.addresses:
            self.net_label.setText(f"<b>{labels.NETWORK_LABEL}:</b> ağ adresi bulunamadı "
                                   f"(Wi-Fi'ye bağlı mısınız?) · port {self.share.port}")
            self.net_label.setToolTip(labels.NETWORK_INFO_HELP)
            return
        text = " &nbsp;veya&nbsp; ".join(f"<b>{a}:{self.share.port}</b>" for a in self.addresses)
        self.net_label.setText(f"{labels.NETWORK_LABEL}: {text}")
        self.net_label.setToolTip(labels.NETWORK_INFO_HELP)

    def _publish(self, force=False):
        """Vatandaş istemcileri için anlık görüntüyü yayınlar (en fazla ~4 kez/sn; durunca veya bitince hemen)."""
        if self.share is None:
            return
        now = time.monotonic()
        if force or not self.timer.isActive() or self.controller.finished or now - self._last_publish > 0.25:
            self.share.publish(self.controller.citizen_snapshot())
            self._last_publish = now

    # ---------- kontroller ----------
    def reset(self):
        self.timer.stop()
        self.play.setText("▶ Başlat")
        self.controller.start_run(self.scenario.currentText(), self.policy.currentText(),
                                  service_min=self.service.value())
        self.refresh()

    def toggle_play(self):
        if self.controller.finished:
            self.reset()
        if self.timer.isActive():
            self.timer.stop()
            self.play.setText("▶ Devam")
        else:
            self.timer.start()
            self.play.setText("⏸ Duraklat")

    def step(self):
        self.timer.stop()
        self.play.setText("▶ Devam")
        self.controller.step()
        self.refresh()

    def _tick(self):
        speed = SPEEDS[self.speed.currentIndex()][1]
        self.controller.advance(speed * TICK_MS / 1000.0)
        self.refresh()
        if self.controller.finished:
            self.timer.stop()
            self.play.setText("▶ Yeniden")

    # ---------- görüntü ----------
    def refresh(self):
        c = self.controller
        self.clock.setText(f"Dakika {c.clock:5.1f} / {c.horizon:.0f}"
                           + ("   · Koşu bitti" if c.finished else ""))
        self.progress.setMaximum(int(c.horizon * 10))
        self.progress.setValue(int(c.clock * 10))
        self.map.set_data(c.map_data())
        self._fill_buildings(c.building_rows())
        self._fill_teams(c.team_rows())
        self._fill_events(c.event_rows())
        self._fill_summary(c.summary())
        self.citizen.refresh()
        self._publish()

    def closeEvent(self, event):
        self.timer.stop()
        if self.share is not None:
            self.share.stop()
        super().closeEvent(event)

    def _cell(self, table, row, col, text, bg=None, bold=False, gray=False):
        item = QTableWidgetItem(str(text))
        if bg:
            item.setBackground(QBrush(QColor(bg)))
        if bold:
            font = item.font()
            font.setBold(True)
            item.setFont(font)
        if gray:
            item.setForeground(QBrush(QColor("#666" if bg else "#888")))
        elif bg:
            item.setForeground(QBrush(QColor("#1a1a1a")))
        table.setItem(row, col, item)

    def _fill_buildings(self, rows):
        table = self.buildings
        selected = self._selected_building()
        table.setRowCount(len(rows))
        for i, r in enumerate(rows):
            reported = r["mission_state"] != "NO_REPORT"
            bg = PRIORITY_BG.get(r["priority"]) if reported else None
            damage = labels.DAMAGE_SHORT.get(r["damage_class"], "—") if r["photo_min"] is not None else "—"
            sensor = labels.SENSOR_OPERATOR[r["sensor_status"]] if r["sensor_min"] is not None \
                else ("sensör yok" if not r["has_sensor"] else "—")
            values = [f"{r['building_id']} {r['building_name']}",
                      labels.MISSION[r["mission_state"]], damage, sensor,
                      r["priority"] if reported else "—",
                      labels.REVIEW[r["review_status"]] if reported else "—", r["team_id"] or "—",
                      r["estimated_people"]]
            for j, v in enumerate(values):
                self._cell(table, i, j, v, bg=bg, gray=not reported and j > 0)
            if r["building_id"] == selected:
                table.selectRow(i)

    def _fill_teams(self, rows):
        self.teams.setRowCount(len(rows))
        for i, r in enumerate(rows):
            bg = "#ffe3d1" if r["state"] == "STRANDED" else None
            for j, v in enumerate([r["team_id"], labels.TEAM_STATE[r["state"]], r["node_name"],
                                   r["building_id"] or "—"]):
                self._cell(self.teams, i, j, v, bg=bg)

    def _fill_events(self, rows):
        table = self.events
        at_bottom = table.verticalScrollBar().value() >= table.verticalScrollBar().maximum() - 2
        table.setRowCount(len(rows))
        for i, r in enumerate(rows):
            bg = "#fde4e1" if r["event_type"] in ("ROAD_CLOSURE", "STRANDED") else (
                "#e6f4ea" if r["event_type"] == "ROAD_REOPEN" else None)
            for j, v in enumerate([f"{r['time_min']:.0f}", labels.EVENT.get(r["event_type"], r["event_type"]),
                                   r["target_id"], r["detail"]]):
                self._cell(table, i, j, v, bg=bg)
        if at_bottom:
            table.scrollToBottom()

    def _fill_summary(self, s):
        st = s["mission_states"]
        run = s["run"]
        source = labels.SOURCE["SYNTHETIC_STRESS_TEST" if run["prediction_source"] == "SYNTHETIC_STRESS_TEST"
                               else "MODEL_PREDICTION"]
        html = [f"<h3>Koşu: {run['scenario']} · {run['policy']}</h3>",
                f"<p>Gelen raporlar: görüntü <b>{s['photo_reports']}</b>/{s['buildings']}, "
                f"sensör <b>{s['sensor_reports']}</b>/{s['sensored_buildings']}<br>"
                f"Kapalı yol: <b>{s['closed_roads']}</b></p>",
                "<p>Binalar: " + " · ".join(f"{labels.MISSION[k]} <b>{st.get(k, 0)}</b>" for k in labels.MISSION
                                           if st.get(k)) + "</p>",
                f"<p style='color:#666'>Görüntü sınıfları kaynağı: {source}. Sensör verisi sentetiktir; "
                f"yol olayları simüledir.</p>"]
        if s["kpis"]:
            k = s["kpis"]
            rows = [("Görev sayısı", k["missions"]), ("Ekip varışı", k["arrived"]),
                    ("Tamamlanan", k["completed"]), ("Ulaşılamayan (ufukta)", k["unserved"]),
                    ("Ort. bekleme (dk)", k["average_waiting_min"]),
                    ("Ort. varış süresi (dk)", k["average_response_min"]),
                    ("Yüksek öncelik varışı", f"{k['high_priority_arrived']}/{k['high_priority_missions']}"),
                    ("Yüksek öncelik ort. varış (dk)", k["high_priority_response_min"]),
                    ("Ekip kullanımı (%)", k["team_utilization_percent"]),
                    ("Toplam yol süresi (dk)", k["total_travel_min"]),
                    ("Rota yenileme", k["route_replanning_count"])]
            html.append("<h3>Koşu sonucu (KPI)</h3><table cellpadding='3'>"
                        + "".join(f"<tr><td>{a}</td><td align='right'><b>{b}</b></td></tr>" for a, b in rows)
                        + "</table><p style='color:#666'>Tek sentetik senaryo; genelleme değil, yöntem karşılaştırmasıdır.</p>")
        self.summary.setHtml("".join(html))

    # ---------- seçim eşgüdümü ----------
    def _selected_building(self):
        rows = self.buildings.selectionModel().selectedRows() if self.buildings.selectionModel() else []
        if rows:
            item = self.buildings.item(rows[0].row(), 0)
            return item.text().split()[0] if item else None
        return None

    def _row_selected(self):
        self.map.select(self._selected_building())

    def _map_clicked(self, building_id):
        for i in range(self.buildings.rowCount()):
            if self.buildings.item(i, 0).text().startswith(building_id):
                self.buildings.selectRow(i)
                break
