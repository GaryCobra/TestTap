from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QLineEdit, QPushButton, QMessageBox
)
from PyQt6.QtCore import Qt
from app.database import DatabaseHelper
from app.crypto import verify_password


class AuthDialog(QDialog):
    def __init__(self, db: DatabaseHelper, parent=None):
        super().__init__(parent)
        self.db = db
        self._failed_attempts = 0
        self._init_ui()

    def _init_ui(self):
        self.setWindowTitle("TestTap - 验证")
        self.setFixedSize(360, 200)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowType.WindowContextHelpButtonHint)

        layout = QVBoxLayout()
        layout.setSpacing(12)
        layout.setContentsMargins(24, 24, 24, 24)

        title = QLabel("请输入应用密码")
        title.setObjectName("dialogTitle")
        layout.addWidget(title)

        self._error_label = QLabel("")
        self._error_label.setObjectName("errorLabel")
        self._error_label.setVisible(False)
        layout.addWidget(self._error_label)

        self._password_input = QLineEdit()
        self._password_input.setPlaceholderText("密码")
        self._password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self._password_input.returnPressed.connect(self._on_ok)
        layout.addWidget(self._password_input)

        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        self._ok_btn = QPushButton("确定")
        self._ok_btn.setObjectName("primaryButton")
        self._ok_btn.clicked.connect(self._on_ok)
        btn_layout.addWidget(self._ok_btn)
        layout.addLayout(btn_layout)

        self.setLayout(layout)
        self._password_input.setFocus()

    def _on_ok(self):
        stored_hash = self.db.get_setting("password_hash")
        stored_salt = self.db.get_setting("password_salt")

        if stored_hash is None or stored_salt is None:
            self.accept()
            return

        if verify_password(self._password_input.text(), stored_hash, stored_salt):
            self.db.set_setting("failed_attempts", "0")
            self.accept()
        else:
            self._failed_attempts += 1
            self.db.set_setting("failed_attempts", str(self._failed_attempts))
            self._error_label.setText("密码错误")
            self._error_label.setVisible(True)
            self._password_input.clear()
            self._password_input.setFocus()
