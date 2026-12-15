"""Vatandaş istemcisi: operatörün ağda paylaştığı anlık görüntüyü okur ve vatandaş ekranını gösterir.

Bu modül simülasyon, veritabanı veya sensör kodunu içermez; yalnızca arayüz, `labels` ve ağ istemcisi kullanır.
Hiçbir şey göndermez (yalnızca GET), bu yüzden vatandaş tarafından simülasyon başlatılamaz veya veri girilemez.
"""
import json
import time

from PySide6.QtCore import QSettings, QTimer, QUrl
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkReply, QNetworkRequest
from PySide6.QtWidgets import (QDialog, QHBoxLayout, QLabel, QLineEdit, QMainWindow, QPushButton,
                               QVBoxLayout, QWidget)

from src.app import labels
from src.app.citizen_view import CitizenView

DEFAULT_PORT = 8765
POLL_MS = 1000
TIMEOUT_MS = 3000
SUPPORTED_VERSION = 1
STALE_SECONDS = 5


def parse_address(text):
    """'192.168.1.20' veya '192.168.1.20:8765' (başında http:// olabilir) → (host, port). Geçersizse ValueError."""
    value = (text or "").strip()
    for prefix in ("http://", "https://"):
        if value.lower().startswith(prefix):
            value = value[len(prefix):]
    value = value.split("/", 1)[0].strip()
    if not value:
        raise ValueError("Adres boş")
    host, _, port_text = value.partition(":")
    if not host or any(ch.isspace() for ch in host):
        raise ValueError("Adres geçersiz")
    if port_text:
        if not port_text.isdigit() or not 0 < int(port_text) < 65536:
            raise ValueError("Port geçersiz")
        return host, int(port_text)
    return host, DEFAULT_PORT


def validate_snapshot(data):
    """Beklenen biçimi doğrular; bozuksa ValueError (istemci hiç çökmesin, 'bağlantı sorunu' desin)."""
    if not isinstance(data, dict) or data.get("version") != SUPPORTED_VERSION:
        raise ValueError("Desteklenmeyen veri sürümü")
    if not isinstance(data.get("rows"), list) or not isinstance(data.get("neighborhoods"), list):
        raise ValueError("Eksik alanlar")
    needed = {"building_id", "building_name", "address", "neighborhood", "neighborhood_id", "has_record",
              "status", "image_text", "sensor_text", "report_min"}
    for row in data["rows"]:
        if not isinstance(row, dict) or not needed <= set(row):
            raise ValueError("Bozuk satır")
    return data


class RemoteCitizenSource:
    """`CitizenView`in beklediği arayüz; veriyi son alınan anlık görüntüden verir (süzme yerelde yapılır)."""

    def __init__(self):
        self.snapshot = None

    @property
    def clock(self):
        return float(self.snapshot["clock_min"]) if self.snapshot else 0.0

    def update(self, snapshot):
        self.snapshot = validate_snapshot(snapshot)

    def neighborhoods(self):
        return list(self.snapshot["neighborhoods"]) if self.snapshot else []

    def citizen_lookup(self, neighborhood_id=None, query=""):
        if not self.snapshot:
            return []
        needle = labels.normalize(query)
        result = []
        for row in self.snapshot["rows"]:
            if neighborhood_id is not None and row["neighborhood_id"] != neighborhood_id:
                continue
            if needle and needle not in labels.normalize(row["building_id"]) \
                    and needle not in labels.normalize(row["building_name"]):
                continue
            result.append(row)
        return result


class ConnectDialog(QDialog):
    """Operatörün adresini sorar (örn. 192.168.1.20:8765). Son kullanılan adres hatırlanır."""

    def __init__(self, parent=None, address=None):
        super().__init__(parent)
        self.address = None
        self.setWindowTitle(labels.CONNECT_TITLE)
        self.setMinimumWidth(480)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(f"<b>{labels.CONNECT_HEADING}</b>"))
        help_text = QLabel(labels.CONNECT_HELP)
        help_text.setWordWrap(True)
        help_text.setStyleSheet("color:#444;")
        layout.addWidget(help_text)
        self.edit = QLineEdit(address or QSettings("QUAKEWISE", "Citizen").value("last_address", "", str))
        self.edit.setPlaceholderText("örn. 192.168.1.20:8765")
        self.edit.returnPressed.connect(self._accept)
        layout.addWidget(self.edit)
        self.error = QLabel()
        self.error.setStyleSheet("color:#b3261e;")
        layout.addWidget(self.error)
        row = QHBoxLayout()
        row.addStretch(1)
        self.ok = QPushButton("Bağlan")
        self.ok.setDefault(True)
        self.ok.clicked.connect(self._accept)
        cancel = QPushButton("Vazgeç")
        cancel.clicked.connect(self.reject)
        row.addWidget(cancel)
        row.addWidget(self.ok)
        layout.addLayout(row)

    def _accept(self):
        try:
            host, port = parse_address(self.edit.text())
        except ValueError as error:
            self.error.setText(f"{error}. Operatörün ekranında yazan adresi girin.")
            return
        self.address = f"{host}:{port}"
        QSettings("QUAKEWISE", "Citizen").setValue("last_address", self.address)
        self.accept()


class RemoteCitizenWindow(QMainWindow):
    def __init__(self, address, poll_ms=POLL_MS):
        super().__init__()
        self.host, self.port = parse_address(address)
        self.source = RemoteCitizenSource()
        self.last_ok = None
        self.error_text = ""
        self.setWindowTitle("QUAKEWISE · Vatandaş sorgusu (akademik simülasyon)")
        self.resize(1180, 760)
        root = QWidget()
        layout = QVBoxLayout(root)
        layout.setContentsMargins(0, 0, 0, 0)
        bar = QHBoxLayout()
        bar.setContentsMargins(10, 8, 10, 0)
        self.status = QLabel()
        self.change = QPushButton("Adresi değiştir…")
        self.change.clicked.connect(self.change_address)
        bar.addWidget(self.status, 1)
        bar.addWidget(self.change)
        layout.addLayout(bar)
        self.view = CitizenView(self.source)
        layout.addWidget(self.view, 1)
        self.setCentralWidget(root)
        self.statusBar().showMessage(labels.CITIZEN_FOOTER)

        self.net = QNetworkAccessManager(self)
        self.reply = None
        self.timer = QTimer(self)
        self.timer.setInterval(poll_ms)
        self.timer.timeout.connect(self.poll)
        self._show_status()
        self.timer.start()
        QTimer.singleShot(0, self.poll)

    # ---------- ağ ----------
    def poll(self):
        if self.reply is not None:  # önceki istek sürüyor
            return
        request = QNetworkRequest(QUrl(f"http://{self.host}:{self.port}/api/citizen"))
        request.setTransferTimeout(TIMEOUT_MS)
        self.reply = self.net.get(request)
        self.reply.finished.connect(self._finished)

    def _finished(self):
        reply, self.reply = self.reply, None
        try:
            if reply.error() != QNetworkReply.NoError:
                raise ValueError(labels.CONNECT_FAIL)
            self.source.update(json.loads(bytes(reply.readAll()).decode("utf-8")))
            self.view.set_neighborhoods(self.source.neighborhoods())
            self.view.refresh()
            self.last_ok = time.time()
            self.error_text = ""
        except (ValueError, UnicodeDecodeError) as error:
            self.error_text = str(error) or labels.CONNECT_FAIL
        finally:
            reply.deleteLater()
        self._show_status()

    def _show_status(self):
        address = f"{self.host}:{self.port}"
        if self.error_text:
            stale = f" Son güncel veri: {time.strftime('%H:%M:%S', time.localtime(self.last_ok))}." if self.last_ok else ""
            self.status.setText(f"● Operatöre bağlanılamıyor ({address}). {self.error_text}{stale}")
            self.status.setStyleSheet("color:#b3261e;font-weight:bold;")
        elif self.last_ok:
            when = time.strftime("%H:%M:%S", time.localtime(self.last_ok))
            self.status.setText(f"● Operatöre bağlı ({address}) · son güncelleme {when}")
            self.status.setStyleSheet("color:#1f7a3d;font-weight:bold;")
        else:
            self.status.setText(f"● Operatöre bağlanılıyor ({address})…")
            self.status.setStyleSheet("color:#8a5a00;font-weight:bold;")

    def change_address(self):
        dialog = ConnectDialog(self, address=f"{self.host}:{self.port}")
        if dialog.exec() and dialog.address:
            self.host, self.port = parse_address(dialog.address)
            self.source = RemoteCitizenSource()
            self.view.controller = self.source
            self.last_ok, self.error_text = None, ""
            self.view.set_neighborhoods([])
            self.view.refresh()
            self._show_status()
            self.poll()

    def closeEvent(self, event):
        self.timer.stop()
        if self.reply is not None:
            self.reply.abort()
        super().closeEvent(event)
