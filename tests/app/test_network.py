"""Ağ paylaşımı: sunucu, vatandaş istemcisi ve giriş denetimi."""
import json
import os
import unittest
import urllib.error
import urllib.request

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from src.app import auth
from src.app.controller import AppController
from src.app.share_server import ShareServer

try:
    from PySide6.QtWidgets import QApplication
    from src.app.citizen_remote import (RemoteCitizenSource, RemoteCitizenWindow, parse_address,
                                        validate_snapshot)
    HAVE_QT = True
except ImportError:  # pragma: no cover
    HAVE_QT = False

FORBIDDEN = {"estimated_people", "units", "people_per_unit", "team_id", "priority", "mission_state",
             "dispatch_min", "route_edges", "occupancy", "policy", "scenario"}


def get(port, path):
    return urllib.request.urlopen(f"http://127.0.0.1:{port}{path}", timeout=3)


def keys(value):
    found = set()
    if isinstance(value, dict):
        for k, v in value.items():
            found.add(k)
            found |= keys(v)
    elif isinstance(value, list):
        for v in value:
            found |= keys(v)
    return found


class AuthTest(unittest.TestCase):
    def test_default_credentials(self):
        self.assertTrue(auth.check_credentials("admin", "1234"))
        for bad in (("admin", "12345"), ("Admin", "1234"), ("", ""), (None, None), ("admin", "")):
            self.assertFalse(auth.check_credentials(*bad))

    def test_env_override(self):
        os.environ["QUAKEWISE_ADMIN_PASSWORD"] = "x"
        try:
            self.assertTrue(auth.check_credentials("admin", "x"))
            self.assertFalse(auth.check_credentials("admin", "1234"))
        finally:
            del os.environ["QUAKEWISE_ADMIN_PASSWORD"]


class ServerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.controller = AppController(":memory:")
        cls.controller.start_run(cls.controller.scenario_names()[0], "QUAKEWISE", service_min=30)
        cls.server = ShareServer("127.0.0.1", 0).start()
        cls.port = cls.server.port

    @classmethod
    def tearDownClass(cls):
        cls.server.stop()

    def test_503_before_publish(self):
        empty = ShareServer("127.0.0.1", 0).start()
        try:
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                get(empty.port, "/api/citizen")
            self.assertEqual(ctx.exception.code, 503)
        finally:
            empty.stop()

    def test_ping_and_unknown_path(self):
        self.assertEqual(json.load(get(self.port, "/api/ping"))["ok"], True)
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            get(self.port, "/api/operator")
        self.assertEqual(ctx.exception.code, 404)

    def test_only_get_allowed(self):
        for method in ("POST", "PUT", "DELETE"):
            request = urllib.request.Request(f"http://127.0.0.1:{self.port}/api/citizen", data=b"{}", method=method)
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                urllib.request.urlopen(request, timeout=3)
            self.assertEqual(ctx.exception.code, 501)

    def test_snapshot_is_citizen_safe_and_current(self):
        self.controller.advance(90)
        self.server.publish(self.controller.citizen_snapshot())
        data = json.load(get(self.port, "/api/citizen"))
        self.assertEqual(data["version"], 1)
        self.assertAlmostEqual(data["clock_min"], self.controller.clock)
        self.assertEqual(len(data["rows"]), len(self.controller.citizen_lookup()))
        self.assertFalse(FORBIDDEN & keys(data), FORBIDDEN & keys(data))
        validate_snapshot(data)

    def test_port_fallback_when_busy(self):
        second = ShareServer("127.0.0.1", self.port).start()
        try:
            self.assertNotEqual(second.port, self.port)
        finally:
            second.stop()


@unittest.skipUnless(HAVE_QT, "PySide6 yok")
class RemoteTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.controller = AppController(":memory:")
        self.controller.start_run(self.controller.scenario_names()[0], "QUAKEWISE", service_min=30)

    def test_parse_address(self):
        self.assertEqual(parse_address("192.168.1.20"), ("192.168.1.20", 8765))
        self.assertEqual(parse_address(" http://10.0.0.5:9000/ "), ("10.0.0.5", 9000))
        for bad in ("", "  ", "host:abc", "host:0", "host:70000", "a b"):
            with self.assertRaises(ValueError):
                parse_address(bad)

    def test_validate_rejects_garbage(self):
        for bad in (None, [], {}, {"version": 2, "rows": [], "neighborhoods": []},
                    {"version": 1, "rows": [{}], "neighborhoods": []}):
            with self.assertRaises(ValueError):
                validate_snapshot(bad)

    def test_remote_lookup_equals_local(self):
        self.controller.advance(120)
        source = RemoteCitizenSource()
        source.update(json.loads(json.dumps(self.controller.citizen_snapshot())))
        self.assertEqual(source.clock, self.controller.clock)
        hoods = [None] + [h["neighborhood_id"] for h in self.controller.neighborhoods()]
        for hood in hoods:
            for query in ("", "b00", "BİNA", "okul", "zzzz"):
                self.assertEqual(source.citizen_lookup(hood, query),
                                 self.controller.citizen_lookup(hood, query), (hood, query))

    def _wait(self, condition, timeout=5.0):
        import time
        end = time.time() + timeout
        while time.time() < end and not condition():
            self.app.processEvents()
            time.sleep(0.01)
        return condition()

    def test_window_follows_server_and_reports_offline(self):
        server = ShareServer("127.0.0.1", 0).start()
        server.publish(self.controller.citizen_snapshot())
        window = RemoteCitizenWindow(f"127.0.0.1:{server.port}", poll_ms=50)
        try:
            self.assertTrue(self._wait(lambda: window.last_ok is not None))
            self.assertIn("bağlı", window.status.text())
            self.assertEqual(window.view.table.rowCount(), len(self.controller.citizen_lookup(None, "")))
            self.controller.advance(150)
            server.publish(self.controller.citizen_snapshot())
            self.assertTrue(self._wait(lambda: abs(window.source.clock - self.controller.clock) < 1e-6))
            local = [r["status"] for r in self.controller.citizen_lookup(None, "")]
            shown = [window.view.table.item(i, 2).text() for i in range(window.view.table.rowCount())]
            self.assertEqual(len(shown), len(local))
            server.stop()
            self.assertTrue(self._wait(lambda: bool(window.error_text)))
            self.assertIn("bağlanılamıyor", window.status.text())
            self.assertGreater(window.view.table.rowCount(), 0)  # son bilinen veri korunur
        finally:
            window.close()


if __name__ == "__main__":
    unittest.main()


@unittest.skipUnless(HAVE_QT, "PySide6 yok")
class LoginDialogTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_wrong_then_right_password(self):
        from PySide6.QtWidgets import QDialog
        from src.app.login_dialog import LoginDialog
        dialog = LoginDialog()
        dialog.user.setText("admin")
        dialog.password.setText("yanlis")
        dialog.ok.click()
        self.assertNotEqual(dialog.result(), QDialog.Accepted)
        self.assertIn("hatalı", dialog.error.text())
        dialog.password.setText("1234")
        dialog.ok.click()
        self.assertEqual(dialog.result(), QDialog.Accepted)
