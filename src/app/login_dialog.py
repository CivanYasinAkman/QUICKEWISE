"""Operatör giriş penceresi: yalnızca giriş yapan kişi simülasyonu başlatabilir."""
from PySide6.QtWidgets import (QDialog, QFormLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton,
                               QVBoxLayout)

from src.app import labels
from src.app.auth import check_credentials


class LoginDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(labels.LOGIN_TITLE)
        self.setMinimumWidth(380)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(f"<b>{labels.LOGIN_HEADING}</b>"))
        form = QFormLayout()
        self.user = QLineEdit()
        self.password = QLineEdit()
        self.password.setEchoMode(QLineEdit.Password)
        form.addRow("Kullanıcı adı:", self.user)
        form.addRow("Şifre:", self.password)
        layout.addLayout(form)
        self.error = QLabel()
        self.error.setStyleSheet("color:#b3261e;")
        layout.addWidget(self.error)
        note = QLabel(labels.LOGIN_NOTE)
        note.setWordWrap(True)
        note.setStyleSheet("color:#666;font-size:11px;")
        layout.addWidget(note)
        row = QHBoxLayout()
        row.addStretch(1)
        cancel = QPushButton("Vazgeç")
        cancel.clicked.connect(self.reject)
        self.ok = QPushButton("Giriş")
        self.ok.setDefault(True)
        self.ok.clicked.connect(self._try)
        row.addWidget(cancel)
        row.addWidget(self.ok)
        layout.addLayout(row)
        self.password.returnPressed.connect(self._try)
        self.user.returnPressed.connect(self.password.setFocus)

    def _try(self):
        if check_credentials(self.user.text(), self.password.text()):
            self.accept()
        else:
            self.error.setText(labels.LOGIN_FAIL)
            self.password.clear()
            self.password.setFocus()
