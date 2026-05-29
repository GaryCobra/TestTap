from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QLineEdit, QPushButton, QMessageBox
)
from PyQt6.QtCore import Qt
from app.database import DatabaseHelper
from app.crypto import hash_password


class SetupDialog(QDialog):
    def __init__(self, db: DatabaseHelper, parent=None):
        super().__init__(parent)
        self.db = db
        self._init_ui()

    def _init_ui(self):
        self.setWindowTitle("TestTap - 设置密码")
        self.setFixedSize(400, 280)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowType.WindowContextHelpButtonHint)

        layout = QVBoxLayout()
        layout.setSpacing(10)
        layout.setContentsMargins(24, 24, 24, 24)

        title = QLabel("首次使用，请设置应用密码")
        title.setObjectName("dialogTitle")
        layout.addWidget(title)

        layout.addWidget(QLabel("新密码（至少6位）："))
        self._pw_input = QLineEdit()
        self._pw_input.setEchoMode(QLineEdit.EchoMode.Password)
        layout.addWidget(self._pw_input)

        layout.addWidget(QLabel("确认密码："))
        self._confirm_input = QLineEdit()
        self._confirm_input.setEchoMode(QLineEdit.EchoMode.Password)
        layout.addWidget(self._confirm_input)

        self._strength_label = QLabel("强度：弱")
        self._strength_label.setObjectName("strengthLabel")
        layout.addWidget(self._strength_label)

        self._pw_input.textChanged.connect(self._update_strength)

        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        self._cancel_btn = QPushButton("退出")
        self._cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(self._cancel_btn)
        self._ok_btn = QPushButton("确定")
        self._ok_btn.setObjectName("primaryButton")
        self._ok_btn.clicked.connect(self._on_ok)
        btn_layout.addWidget(self._ok_btn)
        layout.addLayout(btn_layout)

        self.setLayout(layout)

    def _update_strength(self):
        pw = self._pw_input.text()
        if len(pw) < 6:
            self._strength_label.setText("强度：弱")
        elif len(pw) >= 8 and any(c.isupper() for c in pw) and any(c.islower() for c in pw) \
                and any(c.isdigit() for c in pw) and any(not c.isalnum() for c in pw):
            self._strength_label.setText("强度：强")
        elif len(pw) >= 6 and any(c.isalpha() for c in pw) and any(c.isdigit() for c in pw):
            self._strength_label.setText("强度：中")
        else:
            self._strength_label.setText("强度：弱")

    def _on_ok(self):
        pw = self._pw_input.text()
        if len(pw) < 6:
            QMessageBox.warning(self, "密码太弱", "密码长度至少6位。")
            return
        if pw != self._confirm_input.text():
            QMessageBox.warning(self, "密码不匹配", "两次密码输入不一致。")
            return

        h, salt = hash_password(pw)
        self.db.set_setting("password_hash", h)
        self.db.set_setting("password_salt", salt)
        self.db.set_setting("failed_attempts", "0")
        self.accept()
