from PyQt6.QtWidgets import (
    QWidget, QDialog, QVBoxLayout, QCheckBox, QPushButton, QHBoxLayout
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QCursor
from app.database import DatabaseHelper


class ProjectDialog(QWidget):
    def __init__(self, db: DatabaseHelper):
        super().__init__()
        self._db = db

    def edit_projects(self, entry_id: int, parent_widget) -> str | None:
        dialog = QDialog(parent_widget)
        dialog.setWindowTitle("关联项目")
        dialog.setWindowFlags(Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint)
        dialog.setStyleSheet("""
            QDialog {
                background: white;
                border: 1px solid #ccc;
                border-radius: 4px;
            }
            QPushButton#primaryButton {
                background: #2d7ff9;
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 6px;
                font-size: 13px;
                font-weight: 500;
            }
            QPushButton#primaryButton:hover {
                background: #1a6fe8;
            }
            QPushButton {
                padding: 6px 14px;
                border: 1px solid #ddd;
                border-radius: 4px;
                background: #f0f0f0;
                font-size: 13px;
            }
        """)
        dialog.setModal(True)

        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(4)

        current_ids = self._db.get_project_ids_for_entry(entry_id)
        checkboxes = []
        for proj in self._db.get_all_projects():
            cb = QCheckBox(proj.name)
            cb.setChecked(proj.id in current_ids)
            cb._project_id = proj.id
            checkboxes.append(cb)
            layout.addWidget(cb)

        layout.addSpacing(8)
        btn_layout = QHBoxLayout()
        ok_btn = QPushButton("确定")
        ok_btn.setObjectName("primaryButton")
        cancel_btn = QPushButton("取消")
        btn_layout.addStretch()
        btn_layout.addWidget(ok_btn)
        btn_layout.addWidget(cancel_btn)
        layout.addLayout(btn_layout)

        dialog.setFixedWidth(220)
        dialog.move(QCursor.pos())

        selected_ids: list[int] = []

        def on_ok():
            nonlocal selected_ids
            selected_ids[:] = [cb._project_id for cb in checkboxes if cb.isChecked()]
            self._db.set_entry_projects(entry_id, selected_ids)
            dialog.accept()

        ok_btn.clicked.connect(on_ok)
        cancel_btn.clicked.connect(dialog.reject)

        if dialog.exec() == QDialog.DialogCode.Accepted:
            pnames = [self._db.get_project_by_id(pid).name
                      for pid in selected_ids if self._db.get_project_by_id(pid)]
            return ", ".join(pnames)
        return None
