from PyQt6.QtWidgets import QListWidget, QListWidgetItem, QMenu, QInputDialog, QMessageBox
from PyQt6.QtCore import pyqtSignal, Qt
from PyQt6.QtGui import QAction, QColor
from app.database import DatabaseHelper


_TYPE_ICONS = {
    "账号": "👤",
    "地址": "🔗",
    "配置": "⚙",
    "密钥": "🔑",
}

PROTECTED_TYPES = {"账号", "地址", "配置"}


class TypeList(QListWidget):
    type_selected = pyqtSignal(object)

    def __init__(self, db: DatabaseHelper, parent=None):
        super().__init__(parent)
        self._db = db
        self.setFixedWidth(120)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self._show_context_menu)
        self.currentItemChanged.connect(self._on_selection_changed)

    def _on_selection_changed(self, current, previous):
        if current is None:
            return
        type_id = current.data(Qt.ItemDataRole.UserRole)
        self.type_selected.emit(type_id)

    def refresh(self):
        self.blockSignals(True)
        self.clear()

        all_item = QListWidgetItem("📋 全部类型")
        all_item.setData(Qt.ItemDataRole.UserRole, None)
        self.addItem(all_item)

        for rt in self._db.get_all_resource_types():
            icon = _TYPE_ICONS.get(rt.name, "📝")
            item = QListWidgetItem(f"{icon} {rt.name}")
            item.setData(Qt.ItemDataRole.UserRole, rt.id)
            self.addItem(item)

        self.blockSignals(False)
        self.setCurrentRow(0)

    def _show_context_menu(self, pos):
        item = self.itemAt(pos)
        if item is None:
            return
        type_id = item.data(Qt.ItemDataRole.UserRole)
        if type_id is None:
            return
        type_name = item.text()
        # 去掉图标前缀
        for icon_char in _TYPE_ICONS.values():
            if type_name.startswith(icon_char + " "):
                type_name = type_name[len(icon_char) + 1:]
                break

        is_protected = type_name in PROTECTED_TYPES

        menu = QMenu(self)

        edit_action = QAction("编辑", self)
        edit_action.setEnabled(not is_protected)
        edit_action.triggered.connect(lambda: self._on_rename_type(type_id, type_name))
        menu.addAction(edit_action)

        delete_action = QAction("删除", self)
        delete_action.setEnabled(not is_protected)
        delete_action.triggered.connect(lambda: self._on_delete_type(type_id, type_name))
        menu.addAction(delete_action)

        if is_protected:
            menu.addSeparator()
            info_action = QAction("内置类型不可编辑", self)
            info_action.setEnabled(False)
            menu.addAction(info_action)

        menu.exec(self.viewport().mapToGlobal(pos))

    def _on_rename_type(self, type_id, old_name):
        name, ok = QInputDialog.getText(self, "编辑类型", "类型名称：", text=old_name)
        if ok and name.strip() and name.strip() != old_name:
            try:
                types = self._db.get_all_resource_types()
                for rt in types:
                    if rt.id == type_id:
                        rt.name = name.strip()
                        self._db.update_resource_type(rt)
                        break
                self.refresh()
            except Exception:
                QMessageBox.warning(self, "错误", f"类型「{name}」已存在。")

    def _on_delete_type(self, type_id, type_name):
        reply = QMessageBox.question(
            self, "确认删除",
            f"删除类型「{type_name}」将同时删除其下所有条目，确定？",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            self._db.delete_resource_type(type_id)
            self.refresh()
