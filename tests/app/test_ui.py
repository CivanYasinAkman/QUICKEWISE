"""Arayüz testleri (ekransız Qt). Kök dizinden: python -m unittest tests.app.test_ui -v"""
import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
try:
    from PySide6.QtWidgets import QApplication
    from src.app.controller import AppController
    from src.app.main_window import MainWindow
except ImportError:  # PySide6 kurulu değil
    MainWindow = None


@unittest.skipIf(MainWindow is None, "PySide6 kurulu degil (pip install PySide6)")
class WindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.window = MainWindow(AppController())

    def test_tabs_open_and_switch(self):
        w = self.window
        self.assertEqual([w.tabs.tabText(i) for i in range(w.tabs.count())], ["Operatör paneli", "Vatandaş ekranı (önizleme)"])
        for i in (1, 0):
            w.tabs.setCurrentIndex(i)
            self.assertEqual(w.tabs.currentIndex(), i)

    def test_step_pause_and_reset(self):
        w = self.window
        w.reset()
        self.assertEqual(w.controller.clock, 0)
        self.assertEqual(w.buildings.rowCount(), 30)
        w.step()
        first = w.controller.clock
        self.assertGreater(first, 0)
        self.assertFalse(w.timer.isActive())
        w.toggle_play()
        self.assertTrue(w.timer.isActive())
        w.toggle_play()
        self.assertFalse(w.timer.isActive())
        w.reset()
        self.assertEqual(w.controller.clock, 0)

    def test_citizen_tab_shows_no_record_then_reports(self):
        w = self.window
        w.reset()
        cv = w.citizen
        cv.refresh()
        self.assertEqual({cv.table.item(i, 2).text() for i in range(cv.table.rowCount())}, {"Kayıt yok"})
        w.controller.advance_to(60)
        cv.refresh()
        statuses = {cv.table.item(i, 2).text() for i in range(cv.table.rowCount())}
        self.assertIn("Ön değerlendirme", statuses)
        cv.hood.setCurrentIndex(2)  # N2
        self.assertEqual(cv.table.rowCount(), 10)
        cv.search.setText("zzz")
        self.assertEqual(cv.table.rowCount(), 0)
        self.assertIn("bulunamadı", cv.empty.text())
        cv.search.setText("")
        cv.hood.setCurrentIndex(0)

    def test_run_to_end_shows_kpis(self):
        w = self.window
        w.reset()
        w.controller.advance_to(180)
        w.refresh()
        self.assertTrue(w.controller.finished)
        self.assertIn("Koşu sonucu", w.summary.toPlainText())

    def test_citizen_columns_have_no_occupancy(self):
        headers = [self.window.citizen.table.horizontalHeaderItem(i).text()
                   for i in range(self.window.citizen.table.columnCount())]
        self.assertFalse(any("kişi" in h.lower() or "ekip" in h.lower() or "öncelik" in h.lower() for h in headers))

    def test_help_dialog_explains_every_map_symbol(self):
        from src.app import labels
        w = self.window
        w.helpb.click()
        dialog = w.help_dialog
        self.assertTrue(dialog.isVisible())
        text = " ".join(label.text() for label in dialog.findChildren(type(w.clock)))
        for _kind, name, description in labels.HELP_SYMBOLS:
            self.assertIn(name, text)
            self.assertIn(description, text)
        for needle in ("resmî bir yapısal güvenlik", "gerçek bir yeri temsil etmez", "Başlat"):
            self.assertIn(needle, text)
        dialog.close()


if __name__ == "__main__":
    unittest.main()
