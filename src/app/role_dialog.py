"""Başlatıcıda rol seçimi: operatör (giriş gerekir) veya vatandaş (operatöre bağlanır)."""
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QDialog, QFrame, QLabel, QPushButton, QVBoxLayout

from src.app import labels


class RoleDialog(QDialog):
    """`exec()` sonrası `role` 'operator', 'citizen' ya da (kapatılırsa) None olur."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.role = None
        self.setWindowTitle(labels.ROLE_TITLE)
        self.setMinimumWidth(520)
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        heading = QLabel(labels.ROLE_HEADING)
        heading.setFont(QFont(heading.font().family(), 13, QFont.Bold))
        layout.addWidget(heading)
        self.buttons = {}
        for key, (title, text) in labels.ROLES.items():
            button = QPushButton(title)
            button.setMinimumHeight(40)
            button.setFont(QFont(button.font().family(), 11, QFont.Bold))
            button.clicked.connect(lambda _checked=False, k=key: self._choose(k))
            self.buttons[key] = button
            layout.addWidget(button)
            description = QLabel(text)
            description.setWordWrap(True)
            description.setStyleSheet("color:#444;margin:0 4px 8px 4px;")
            layout.addWidget(description)
        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        layout.addWidget(line)
        note = QLabel(labels.ROLE_NOTE)
        note.setWordWrap(True)
        note.setTextInteractionFlags(Qt.TextSelectableByMouse)
        note.setStyleSheet("background:#fff4d6;border:1px solid #e6c36a;border-radius:6px;padding:8px;color:#5a4300;")
        layout.addWidget(note)

    def _choose(self, role):
        self.role = role
        self.accept()
