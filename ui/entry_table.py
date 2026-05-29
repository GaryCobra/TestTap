from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QScrollArea, QTableWidget, QTableWidgetItem,
    QHeaderView, QAbstractItemView, QMenu, QApplication,
    QStyledItemDelegate, QComboBox
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QAction, QColor, QFont
from app.models import Entry
from app.database import DatabaseHelper
from app.crypto import decrypt, encrypt
from ui.project_check_delegate import ProjectDialog
import subprocess
import webbrowser


TYPE_COLUMNS = {
    "账号": [("账户名", "entry_key"), ("密码", "value"), ("环境", "environment"), ("关联项目", "projects"), ("备注", "notes")],
    "地址": [("网站名", "entry_key"), ("URL", "value"), ("环境", "environment"), ("关联项目", "projects"), ("备注", "notes")],
    "配置": [("配置项", "entry_key"), ("内容", "value"), ("环境", "environment"), ("关联项目", "projects"), ("备注", "notes")],
}

SENSITIVE_TYPES = {"账号"}


class TypeDelegate(QStyledItemDelegate):
    def __init__(self, db: DatabaseHelper, type_names: dict[int, str], parent=None):
        super().__init__(parent)
        self._db = db
        self._type_names = type_names

    def createEditor(self, parent, option, index):
        combo = QComboBox(parent)
        combo.addItem("")
        for rt in self._db.get_all_resource_types():
            combo.addItem(rt.name, rt.id)
        return combo

    def setEditorData(self, editor, index):
        current = index.data(Qt.ItemDataRole.DisplayRole)
        idx = editor.findText(current)
        if idx >= 0:
            editor.setCurrentIndex(idx)

    def setModelData(self, editor, model, index):
        entry_id = index.data(Qt.ItemDataRole.UserRole)
        if entry_id is None:
            return
        new_type_name = editor.currentText()
        new_type_id = editor.currentData()
        if new_type_id is None:
            return
        entry = self._db.get_entry_by_id(entry_id)
        if entry is None:
            return
        if entry.resource_type_id != new_type_id:
            entry.resource_type_id = new_type_id
            self._db.update_entry(entry)
            model.setData(index, new_type_name, Qt.ItemDataRole.DisplayRole)


class EntryTable(QWidget):
    entry_deleted = pyqtSignal()

    def __init__(self, db: DatabaseHelper, parent=None):
        super().__init__(parent)
        self._db = db
        self._entries: list[Entry] = []
        self._type_name: str | None = None
        self._show_values: bool = False
        self._chrome_path: str | None = None
        self._type_names: dict[int, str] = {}
        self._project_dialog = ProjectDialog(self._db)
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self._scroll_area = QScrollArea()
        self._scroll_area.setWidgetResizable(True)
        self._scroll_area.setObjectName("entryTableScroll")
        self._scroll_content = QWidget()
        self._scroll_layout = QVBoxLayout(self._scroll_content)
        self._scroll_layout.setContentsMargins(0, 0, 0, 0)
        self._scroll_layout.setSpacing(0)
        self._scroll_area.setWidget(self._scroll_content)

        layout.addWidget(self._scroll_area)

    def set_chrome_path(self, path: str | None):
        self._chrome_path = path

    def set_type_names(self, names: dict[int, str]):
        self._type_names = names

    def set_show_values(self, show: bool):
        self._show_values = show
        self._refresh_display()

    def load_entries(self, entries: list[Entry], type_name: str | None):
        self._entries = entries
        self._type_name = type_name
        self._refresh_display()

    def _clear_content(self):
        while self._scroll_layout.count():
            item = self._scroll_layout.takeAt(0)
            w = item.widget()
            if w:
                w.hide()
                w.deleteLater()

    def _make_table(self):
        table = QTableWidget()
        table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        table.setEditTriggers(QAbstractItemView.EditTrigger.DoubleClicked)
        table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        table.customContextMenuRequested.connect(self._show_context_menu)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        table.verticalHeader().setVisible(False)
        table.setAlternatingRowColors(True)
        table.itemChanged.connect(self._on_item_changed)
        table.cellDoubleClicked.connect(self._on_cell_double_clicked)
        table.cellClicked.connect(self._on_cell_clicked)
        return table

    def _populate_table(self, table: QTableWidget, entries: list[Entry], columns: list[tuple[str, str]]):
        table.blockSignals(True)
        table.setColumnCount(len(columns))
        table.setHorizontalHeaderLabels([c[0] for c in columns])
        table.setRowCount(len(entries))

        for row, entry in enumerate(entries):
            decrypted = decrypt(entry.value) or "[解密失败]"
            tname = self._type_names.get(entry.resource_type_id, "其他")
            is_sensitive = tname in SENSITIVE_TYPES

            for col, (hdr, field) in enumerate(columns):
                if field == "entry_key":
                    text = entry.entry_key
                elif field == "value":
                    text = decrypted if not is_sensitive or self._show_values else "••••••"
                elif field == "notes":
                    text = entry.notes or ""
                elif field == "environment":
                    text = entry.environment or ""
                elif field == "projects":
                    pids = self._db.get_project_ids_for_entry(entry.id)
                    pnames = [self._db.get_project_by_id(pid).name
                              for pid in pids if self._db.get_project_by_id(pid)]
                    text = ", ".join(pnames)
                else:
                    text = ""

                item = QTableWidgetItem(text)
                item.setData(Qt.ItemDataRole.UserRole, entry.id)
                if field == "environment":
                    item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                table.setItem(row, col, item)

        table.resizeRowsToContents()
        table.blockSignals(False)

    def _refresh_display(self):
        self._clear_content()

        if self._type_name is None:
            # 全部类型 → 每组独立一个表格
            groups: dict[str, list[Entry]] = {}
            for e in self._entries:
                tname = self._type_names.get(e.resource_type_id, "其他")
                groups.setdefault(tname, []).append(e)

            sorted_names = sorted(groups.keys())

            for tname in sorted_names:
                group_entries = groups[tname]
                columns = TYPE_COLUMNS.get(tname, [("标识名", "entry_key"), ("内容", "value"), ("备注", "notes")])

                # 分组标题
                title = QTableWidgetItem(f"  ▾ {tname} ({len(group_entries)})")
                title.setFlags(title.flags() & ~Qt.ItemFlag.ItemIsEditable)
                title.setData(Qt.ItemDataRole.UserRole, None)
                ft = QFont()
                ft.setBold(True)
                ft.setPointSize(ft.pointSize() + 1)
                title.setFont(ft)
                title.setBackground(QColor("#f0f0f0"))

                single_row = QTableWidget(1, len(columns))
                single_row.verticalHeader().setVisible(False)
                single_row.horizontalHeader().setVisible(False)
                single_row.setRowCount(1)
                single_row.setItem(0, 0, title)
                single_row.setMaximumHeight(32)
                single_row.setShowGrid(False)
                single_row.setStyleSheet("QTableWidget { border: none; background: transparent; }")
                self._scroll_layout.addWidget(single_row)

                # 数据表格
                sub_table = self._make_table()
                self._populate_table(sub_table, group_entries, columns)
                self._scroll_layout.addWidget(sub_table)

            self._scroll_layout.addStretch()
        else:
            # 单一类型 → 单表
            columns = TYPE_COLUMNS.get(self._type_name, [("标识名", "entry_key"), ("内容", "value"), ("备注", "notes")])
            table = self._make_table()
            self._populate_table(table, self._entries, columns)
            self._scroll_layout.addWidget(table)

    def _on_cell_double_clicked(self, row, col):
        sender_table = self.sender()
        if not isinstance(sender_table, QTableWidget):
            return
        item = sender_table.item(row, col)
        if item is None:
            return
        entry_id = item.data(Qt.ItemDataRole.UserRole)
        if entry_id is None:
            return
        entry = next((e for e in self._entries if e.id == entry_id), None)
        if entry is None:
            return

        columns = []
        for c in range(sender_table.columnCount()):
            header = sender_table.horizontalHeaderItem(c)
            if header is None:
                continue
            field = self._field_for_header(header.text(), entry.resource_type_id)
            columns.append((header.text(), field))
        if col >= len(columns):
            return
        hdr, field = columns[col]
        if field == "projects":
            text = self._project_dialog.edit_projects(entry.id, self)
            if text is not None:
                item.setText(text)

    def _field_for_header(self, header_text: str, type_id: int) -> str:
        tname = self._type_names.get(type_id, "")
        type_cols = TYPE_COLUMNS.get(tname, [])
        for hdr, field in type_cols:
            if hdr == header_text:
                return field
        for hdr, field in [("标识名", "entry_key"), ("内容", "value"), ("备注", "notes")]:
            if hdr == header_text:
                return field
        return ""

    def _on_cell_clicked(self, row, col):
        modifiers = QApplication.keyboardModifiers()
        if not (modifiers & Qt.KeyboardModifier.ControlModifier):
            return
        sender_table = self.sender()
        if not isinstance(sender_table, QTableWidget):
            return
        item = sender_table.item(row, col)
        if item is None:
            return
        entry_id = item.data(Qt.ItemDataRole.UserRole)
        if entry_id is None:
            return
        entry = next((e for e in self._entries if e.id == entry_id), None)
        if entry is not None:
            columns = []
            for c in range(sender_table.columnCount()):
                header = sender_table.horizontalHeaderItem(c)
                if header is None:
                    continue
                field = self._field_for_header(header.text(), entry.resource_type_id)
                columns.append((header.text(), field))
            if col < len(columns):
                hdr, field = columns[col]
                if field == "value":
                    val = decrypt(entry.value) or "[解密失败]"
                    QApplication.clipboard().setText(val)
                    return
        if item.text():
            QApplication.clipboard().setText(item.text())

    def _on_item_changed(self, item):
        entry_id = item.data(Qt.ItemDataRole.UserRole)
        if entry_id is None:
            return
        entry = self._db.get_entry_by_id(entry_id)
        if entry is None:
            return
        column = item.column()
        sender_table = item.tableWidget()
        if sender_table is None:
            return
        tname = self._type_names.get(entry.resource_type_id, "")
        type_cols = TYPE_COLUMNS.get(tname, [("标识名", "entry_key"), ("内容", "value"), ("备注", "notes")])
        if column >= len(type_cols):
            return
        hdr, field = type_cols[column]
        new_text = item.text()
        if field == "entry_key":
            if new_text != entry.entry_key:
                entry.entry_key = new_text
                self._db.update_entry(entry)
        elif field == "value":
            encrypted = encrypt(new_text)
            if encrypted != entry.value:
                entry.value = encrypted
                self._db.update_entry(entry)
        elif field == "notes":
            entry.notes = new_text or None
            self._db.update_entry(entry)

    def _show_context_menu(self, pos):
        sender_table = self.sender()
        if not isinstance(sender_table, QTableWidget):
            return
        item = sender_table.itemAt(pos)
        if item is None:
            return
        entry_id = item.data(Qt.ItemDataRole.UserRole)
        entry = next((e for e in self._entries if e.id == entry_id), None)
        if entry is None:
            return

        decrypted = decrypt(entry.value) or "[解密失败]"
        tname = self._type_names.get(entry.resource_type_id, "其他")

        menu = QMenu(self)
        edit_action = QAction("编辑", self)
        edit_action.triggered.connect(lambda: sender_table.editItem(item))
        menu.addAction(edit_action)

        delete_action = QAction("删除", self)
        delete_action.triggered.connect(lambda: self._delete_entry(entry))
        menu.addAction(delete_action)

        menu.addSeparator()

        copy_key = QAction("复制标识名", self)
        copy_key.triggered.connect(lambda: QApplication.clipboard().setText(entry.entry_key))
        menu.addAction(copy_key)

        copy_val = QAction("复制内容", self)
        copy_val.triggered.connect(lambda: QApplication.clipboard().setText(decrypted))
        menu.addAction(copy_val)

        if tname == "地址" and decrypted:
            menu.addSeparator()
            open_action = QAction("在 Chrome 中打开", self)
            open_action.triggered.connect(lambda: self._open_url(decrypted))
            menu.addAction(open_action)

        menu.exec(sender_table.viewport().mapToGlobal(pos))

    def _delete_entry(self, entry: Entry):
        from PyQt6.QtWidgets import QMessageBox
        reply = QMessageBox.question(
            self, "确认删除", f"确定删除「{entry.entry_key}」？",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        self._db.delete_entry(entry.id)
        self.entry_deleted.emit()

    def _open_url(self, url: str):
        if self._chrome_path:
            try:
                subprocess.Popen([self._chrome_path, url], shell=False)
                return
            except Exception:
                pass
        webbrowser.open(url)
