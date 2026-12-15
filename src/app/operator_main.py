"""Operatör uygulaması: giriş (admin/1234) ve ağ paylaşımı ile tam panel.  python -m src.app.operator_main"""
import argparse
import sys

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QMessageBox

from src.app.controller import AppController
from src.app.login_dialog import LoginDialog
from src.app.main_window import MainWindow
from src.app.share_server import DEFAULT_PORT, ShareServer, local_addresses


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", default=":memory:", help="SQLite dosyası (varsayılan: bellekte)")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help="vatandaşların bağlanacağı port")
    parser.add_argument("--no-login", action="store_true", help="giriş penceresini atla (yalnızca geliştirme/test)")
    parser.add_argument("--host", default="0.0.0.0", help="dinlenecek adres (varsayılan: tüm ağ arayüzleri)")
    args = parser.parse_args(argv)
    app = QApplication.instance() or QApplication(sys.argv[:1])
    app.setStyle("Fusion")
    app.styleHints().setColorScheme(Qt.ColorScheme.Light)  # koyu temada tablolar okunmaz olmasın
    if not args.no_login and not LoginDialog().exec():
        return 0
    controller = AppController(args.db)
    share = None
    try:
        share = ShareServer(args.host, args.port).start()
    except OSError as error:
        QMessageBox.warning(None, "Ağ paylaşımı", f"Ağ paylaşımı başlatılamadı; vatandaşlar bağlanamaz.\n\n{error}")
    window = MainWindow(controller, share=share, addresses=local_addresses() if share else ())
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
