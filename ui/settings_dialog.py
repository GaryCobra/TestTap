from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QLineEdit, QPushButton, QFileDialog
)
from PyQt6.QtCore import Qt
from app.database import DatabaseHelper
from app.config import Config


class SettingsDialog(QDialog):
    def __init__(self, db: DatabaseHelper, config: Config, parent=None):
        super().__init__(parent)
        self.db = db
        self.config = config
        self._init_ui()

    def _init_ui(self):
        self.setWindowTitle("设置")
        self.setFixedSize(500, 160)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowType.WindowContextHelpButtonHint)

        layout = QVBoxLayout()
        layout.setSpacing(12)
        layout.setContentsMargins(20, 20, 20, 20)

        chrome_layout = QHBoxLayout()
        chrome_label = QLabel("Chrome 路径：")
        chrome_layout.addWidget(chrome_label)

        self._path_input = QLineEdit()
        self._path_input.setText(self.config.chrome_path)
        self._path_input.setPlaceholderText("留空则自动检测")
        chrome_layout.addWidget(self._path_input, 1)

        browse_btn = QPushButton("浏览...")
        browse_btn.clicked.connect(self._on_browse)
        chrome_layout.addWidget(browse_btn)

        layout.addLayout(chrome_layout)

        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        save_btn = QPushButton("保存")
        save_btn.setObjectName("primaryButton")
        save_btn.clicked.connect(self._on_save)
        btn_layout.addWidget(save_btn)

        cancel_btn = QPushButton("取消")
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(cancel_btn)

        layout.addLayout(btn_layout)
        self.setLayout(layout)

    def _on_browse(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "选择 Chrome 可执行文件", "",
            "Executable (*.exe);;All Files (*)"
        )
        if path:
            self._path_input.setText(path)

    def _on_save(self):
        path = self._path_input.text().strip()
        self.db.set_setting("chrome_path", path)
        self.config.chrome_path = path
        self.accept()
