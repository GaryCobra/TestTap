from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QLineEdit, QComboBox, QPushButton, QMessageBox, QCheckBox,
    QRadioButton, QButtonGroup, QInputDialog
)
from PyQt6.QtCore import pyqtSignal
from app.database import DatabaseHelper
from app.models import Entry
from app.crypto import encrypt, decrypt

TYPE_FIELD_MAP = {
    "账号": {"label1": "账户名", "label2": "密码", "mask2": True},
    "地址": {"label1": "网站名", "label2": "URL"},
    "配置": {"label1": "配置项", "label2": "内容"},
}


class EntryEditPanel(QWidget):
    saved = pyqtSignal()
    cancelled = pyqtSignal()
    type_added = pyqtSignal()

    def __init__(self, db: DatabaseHelper, parent=None):
        super().__init__(parent)
        self.db = db
        self._editing_entry_id: int | None = None
        self._selected_project_ids: list[int] = []
        self._init_ui()

    def _init_ui(self):
        self.setObjectName("entryEditPanel")
        self.setVisible(False)

        layout = QVBoxLayout()
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(8)

        title_row = QHBoxLayout()
        self._title_label = QLabel("新增条目")
        self._title_label.setObjectName("panelTitle")
        title_row.addWidget(self._title_label)
        title_row.addStretch()
        close_btn = QPushButton("\u2715")
        close_btn.setObjectName("closePanelButton")
        close_btn.clicked.connect(self.hide_panel)
        title_row.addWidget(close_btn)
        layout.addLayout(title_row)

        layout.addWidget(QLabel("资源类型："))
        type_row = QHBoxLayout()
        self._type_combo = QComboBox()
        self._type_combo.currentIndexChanged.connect(self._on_type_changed)
        type_row.addWidget(self._type_combo, 1)
        manage_btn = QPushButton("+ 新建类型")
        manage_btn.setObjectName("linkButton")
        manage_btn.clicked.connect(self._on_add_type)
        type_row.addWidget(manage_btn)
        layout.addLayout(type_row)

        self._field1_label = QLabel("标识名：")
        layout.addWidget(self._field1_label)
        self._key_input = QLineEdit()
        layout.addWidget(self._key_input)

        self._field2_label = QLabel("内容：")
        layout.addWidget(self._field2_label)
        self._value_input = QLineEdit()
        layout.addWidget(self._value_input)

        self._field3_label = QLabel("备注：")
        layout.addWidget(self._field3_label)
        self._notes_input = QLineEdit()
        layout.addWidget(self._notes_input)

        layout.addWidget(QLabel("关联项目："))
        self._project_container = QWidget()
        project_layout = QVBoxLayout()
        project_layout.setContentsMargins(0, 0, 0, 0)
        project_layout.setSpacing(2)
        self._project_container.setLayout(project_layout)
        layout.addWidget(self._project_container)

        layout.addWidget(QLabel("环境："))
        env_row = QHBoxLayout()
        self._env_test = QRadioButton("测试")
        self._env_prod = QRadioButton("生产")
        self._env_test.setChecked(True)
        env_group = QButtonGroup(self)
        env_group.addButton(self._env_test)
        env_group.addButton(self._env_prod)
        env_row.addWidget(self._env_test)
        env_row.addWidget(self._env_prod)
        env_row.addStretch()
        layout.addLayout(env_row)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        cancel_btn = QPushButton("取消")
        cancel_btn.setObjectName("secondaryButton")
        cancel_btn.clicked.connect(self.hide_panel)
        btn_row.addWidget(cancel_btn)
        self._save_btn = QPushButton("保存")
        self._save_btn.setObjectName("primaryButton")
        self._save_btn.clicked.connect(self._on_save)
        btn_row.addWidget(self._save_btn)
        layout.addLayout(btn_row)

        self.setLayout(layout)

    def show_for_new(self, environment: str = "测试"):
        self._editing_entry_id = None
        self._title_label.setText("新增条目")
        self._clear_fields()
        self._load_types()
        self._load_projects([])
        if environment == "生产":
            self._env_prod.setChecked(True)
        else:
            self._env_test.setChecked(True)
        self.setVisible(True)

    def show_for_edit(self, entry: Entry):
        self._editing_entry_id = entry.id
        self._title_label.setText("编辑条目")
        self._load_types()
        self._load_projects(self.db.get_project_ids_for_entry(entry.id))
        idx = self._type_combo.findData(entry.resource_type_id)
        if idx >= 0:
            self._type_combo.setCurrentIndex(idx)
        self._on_type_changed(self._type_combo.currentIndex())
        self._key_input.setText(entry.entry_key)
        self._value_input.setText(decrypt(entry.value) or entry.value)
        self._notes_input.setText(entry.notes or "")
        if entry.environment == "生产":
            self._env_prod.setChecked(True)
        else:
            self._env_test.setChecked(True)
        self.setVisible(True)

    def _load_projects(self, checked_ids: list[int] | None = None):
        project_layout = self._project_container.layout()
        while project_layout.count():
            item = project_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        for p in self.db.get_all_projects():
            cb = QCheckBox(p.name)
            cb.setChecked(checked_ids is not None and p.id in checked_ids)
            cb.toggled.connect(self._update_selected_projects)
            project_layout.addWidget(cb)

    def _update_selected_projects(self):
        self._selected_project_ids = []
        project_layout = self._project_container.layout()
        for i in range(project_layout.count()):
            w = project_layout.itemAt(i).widget()
            if w and hasattr(w, 'isChecked') and w.isChecked():
                for p in self.db.get_all_projects():
                    if p.name == w.text():
                        self._selected_project_ids.append(p.id)
                        break

    def hide_panel(self):
        self.setVisible(False)
        self.cancelled.emit()

    def _clear_fields(self):
        self._key_input.clear()
        self._value_input.clear()
        self._notes_input.clear()

    def _load_types(self):
        self._type_combo.clear()
        for rt in self.db.get_all_resource_types():
            self._type_combo.addItem(rt.name, rt.id)

    def _on_type_changed(self, index):
        type_name = self._type_combo.currentText()
        mapping = TYPE_FIELD_MAP.get(type_name)
        if mapping:
            self._field1_label.setText(mapping["label1"] + "：")
            self._field2_label.setText(mapping["label2"] + "：")
            self._value_input.setEchoMode(
                QLineEdit.EchoMode.Password if mapping.get("mask2") else QLineEdit.EchoMode.Normal
            )
        else:
            self._field1_label.setText("标识名：")
            self._field2_label.setText("内容：")
            self._value_input.setEchoMode(QLineEdit.EchoMode.Normal)

    def _on_add_type(self):
        name, ok = QInputDialog.getText(self, "新建类型", "请输入新类型名称：")
        if ok and name.strip():
            try:
                self.db.insert_resource_type(name.strip())
                self._load_types()
                self.type_added.emit()
                QMessageBox.information(self, "成功", f"类型「{name}」已创建。")
            except Exception:
                QMessageBox.warning(self, "错误", f"类型「{name}」已存在。")

    def _on_save(self):
        key = self._key_input.text().strip()
        value = self._value_input.text().strip()

        if not key or not value:
            QMessageBox.warning(self, "提示", "标识名和内容不能为空。")
            return

        type_id = self._type_combo.currentData()
        if type_id is None:
            QMessageBox.warning(self, "提示", "请选择或新建一个资源类型。")
            return

        encrypted_value = encrypt(value)
        environment = "生产" if self._env_prod.isChecked() else "测试"

        if self._editing_entry_id is not None:
            entry = Entry(
                id=self._editing_entry_id,
                entry_key=key,
                value=encrypted_value,
                resource_type_id=type_id,
                notes=self._notes_input.text().strip() or None,
                environment=environment,
            )
            self.db.update_entry(entry)
        else:
            entry = Entry(
                entry_key=key,
                value=encrypted_value,
                resource_type_id=type_id,
                notes=self._notes_input.text().strip() or None,
                environment=environment,
            )
            eid = self.db.insert_entry(entry)
            self.db.set_entry_projects(eid, self._selected_project_ids)

        self.setVisible(False)
        self.saved.emit()
