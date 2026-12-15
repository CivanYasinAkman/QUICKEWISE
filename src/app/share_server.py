"""Operatörün yerel ağda paylaştığı salt okunur vatandaş anlık görüntüsü (yalnızca standart kütüphane).

Sunucu yalnızca `publish()` ile verilen anlık görüntüyü (JSON) sunar; simülasyonu, veritabanını veya
operatör verisini görmez, hiçbir yazma/kontrol uç noktası yoktur. Qt iş parçacığından bağımsızdır.
"""
import json
import os
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

DEFAULT_PORT = 8765
PORT_TRIES = 10


class _Handler(BaseHTTPRequestHandler):
    server_version = "QuakewiseShare/1"

    def log_message(self, *_args):  # konsolu doldurmasın
        pass

    def _send(self, code, body, content_type="application/json; charset=utf-8"):
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path == "/api/ping":
            self._send(200, b'{"ok": true, "service": "quakewise-share"}')
        elif path == "/api/citizen":
            body = self.server.share.current()
            if body is None:
                self._send(503, b'{"error": "henuz veri yayinlanmadi"}')
            else:
                self._send(200, body)
        else:
            self._send(404, b'{"error": "bulunamadi"}')


class _Server(ThreadingHTTPServer):
    # Windows'ta SO_REUSEADDR, dolu bir portu ikinci kez açmaya izin verir; bunun yerine portu özel (exclusive) alırız.
    allow_reuse_address = os.name != "nt"
    daemon_threads = True

    def server_bind(self):
        if os.name == "nt" and hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


class ShareServer:
    def __init__(self, host="0.0.0.0", port=DEFAULT_PORT):
        self.host = host
        self._lock = threading.Lock()
        self._body = None
        self.httpd = None
        last_error = None
        for candidate in range(port, port + PORT_TRIES) if port else (0,):
            try:
                self.httpd = _Server((host, candidate), _Handler)
                break
            except OSError as error:  # port dolu
                last_error = error
        if self.httpd is None:
            raise OSError(f"Paylaşım için boş port bulunamadı: {last_error}")
        self.httpd.share = self
        self.port = self.httpd.server_address[1]
        self._thread = None

    def start(self):
        self._thread = threading.Thread(target=self.httpd.serve_forever, name="quakewise-share", daemon=True)
        self._thread.start()
        return self

    def stop(self):
        self.httpd.shutdown()
        self.httpd.server_close()

    def publish(self, snapshot):
        """Son anlık görüntüyü (dict) güvenli biçimde değiştirir; sunucu iş parçacığı yalnızca bunu okur."""
        payload = dict(snapshot, updated_at=time.time())
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        with self._lock:
            self._body = body

    def current(self):
        with self._lock:
            return self._body


def local_addresses():
    """Bu bilgisayarın yerel ağdaki IPv4 adresleri (loopback hariç), en olası olan başta."""
    found = []

    def add(address):
        if address and not address.startswith(("127.", "169.254.")) and address not in found:
            found.append(address)

    try:  # varsayılan çıkış arayüzü (veri göndermeden yalnızca yönlendirmeyi sorgular)
        probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        probe.connect(("10.255.255.255", 9))
        add(probe.getsockname()[0])
        probe.close()
    except OSError:
        pass
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            add(info[4][0])
    except OSError:
        pass
    return found
