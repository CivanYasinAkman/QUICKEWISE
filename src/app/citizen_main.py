"""Vatandaş uygulaması: operatörün adresine bağlanır, yalnızca vatandaş ekranını gösterir.  python -m src.app.citizen_main"""
import argparse
import sys

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from src.app.citizen_remote import ConnectDialog, RemoteCitizenWindow, parse_address


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server", help="operatör adresi, örn. 192.168.1.20:8765 (verilmezse sorulur)")
    args = parser.parse_args(argv)
    app = QApplication.instance() or QApplication(sys.argv[:1])
    app.setStyle("Fusion")
    app.styleHints().setColorScheme(Qt.ColorScheme.Light)
    address = args.server
    if address:
        try:
            parse_address(address)
        except ValueError as error:
            parser.error(str(error))
    else:
        dialog = ConnectDialog()
        if not dialog.exec():
            return 0
        address = dialog.address
    window = RemoteCitizenWindow(address)
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
