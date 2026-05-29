from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QListWidget, QPushButton, QInputDialog, QMessageBox
)
from app.database import DatabaseHelper

PROTECTED_TYPES = {"账号", "地址", "配置"}


class ManageTypesDialog(QDialog):
    def __init__(self, db: DatabaseHelper, parent=None):
        super().__init__(parent)
        self.db = db
        self.setWindowTitle("管理资源类型")
        self.setFixedSize(350, 300)
        self._init_ui()
        self._refresh()

    def _init_ui(self):
        layout = QVBoxLayout()
        layout.setContentsMargins(16, 16, 16, 16)

        layout.addWidget(QLabel("资源类型列表："))

        self._list = QListWidget()
        layout.addWidget(self._list)

        btn_layout = QHBoxLayout()
        add_btn = QPushButton("新增")
        add_btn.clicked.connect(self._on_add)
        btn_layout.addWidget(add_btn)

        delete_btn = QPushButton("删除")
        delete_btn.clicked.connect(self._on_delete)
        btn_layout.addWidget(delete_btn)

        btn_layout.addStretch()
        close_btn = QPushButton("关闭")
        close_btn.clicked.connect(self.accept)
        btn_layout.addWidget(close_btn)

        layout.addLayout(btn_layout)
        self.setLayout(layout)

    def _refresh(self):
        self._list.clear()
        for rt in self.db.get_all_resource_types():
            item = self._list.addItem(rt.name)
            if rt.name in PROTECTED_TYPES:
                item.setForeground(QColor("#999"))
                item.setToolTip("内置类型，不可删除")

    def _on_add(self):
        name, ok = QInputDialog.getText(self, "新增类型", "类型名称：")
        if ok and name.strip():
            try:
                self.db.insert_resource_type(name.strip())
                self._refresh()
            except Exception:
                QMessageBox.warning(self, "错误", f"类型 '{name}' 已存在。")

    def _on_delete(self):
        item = self._list.currentItem()
        if item is None:
            return
        name = item.text()
        if name in PROTECTED_TYPES:
            QMessageBox.information(self, "提示", f"「{name}」为内置类型，不可删除。")
            return
        reply = QMessageBox.question(
            self, "确认删除", f"删除类型「{name}」将同时删除其下所有条目，确定？",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            types = self.db.get_all_resource_types()
            for rt in types:
                if rt.name == name:
                    self.db.delete_resource_type(rt.id)
                    break
            self._refresh()
