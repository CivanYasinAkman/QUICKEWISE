"""QUAKEWISE masaüstü uygulaması (rol seçimli başlatıcı).

  python -m src.app.main                  # rol sorulur
  python -m src.app.main --role operator  # giriş + ağ paylaşımı
  python -m src.app.main --role citizen [--server 192.168.1.20:8765]
Ayrı çalıştırılabilir dosyalar için: src.app.operator_main, src.app.citizen_main.
"""
import argparse
import sys

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from src.app import citizen_main, operator_main
from src.app.role_dialog import RoleDialog


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--role", choices=["operator", "citizen"], help="rol (verilmezse sorulur)")
    parser.add_argument("--server", help="vatandaş rolü için operatör adresi")
    parser.add_argument("--db", default=":memory:", help="operatör rolü için SQLite dosyası")
    args = parser.parse_args(argv)
    role = args.role
    if role is None:
        app = QApplication(sys.argv[:1])
        app.setStyle("Fusion")
        app.styleHints().setColorScheme(Qt.ColorScheme.Light)
        dialog = RoleDialog()
        if not dialog.exec():
            return 0
        role = dialog.role
    if role == "operator":
        return operator_main.main(["--db", args.db])
    return citizen_main.main(["--server", args.server] if args.server else [])


if __name__ == "__main__":
    sys.exit(main())
