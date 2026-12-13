"""QUAKEWISE masaüstü uygulaması.  Kök dizinden:  python -m src.app.main [--db dosya.db]"""
import argparse
import sys

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from src.app.controller import AppController
from src.app.main_window import MainWindow


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", default=":memory:", help="SQLite dosyası (varsayılan: bellekte)")
    args = parser.parse_args(argv)
    app = QApplication(sys.argv[:1])
    app.setStyle("Fusion")
    # Windows koyu temasında renkli tablo satırları okunmaz olmasın diye açık tema sabitlenir.
    app.styleHints().setColorScheme(Qt.ColorScheme.Light)
    window = MainWindow(AppController(args.db))
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
