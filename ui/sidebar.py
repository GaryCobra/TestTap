from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QListWidget, QListWidgetItem,
    QPushButton, QInputDialog, QMessageBox, QMenu
)
from PyQt6.QtCore import pyqtSignal, Qt
from app.database import DatabaseHelper
from app.models import Project


class Sidebar(QWidget):
    project_selected = pyqtSignal(object)
    project_added = pyqtSignal()
    project_deleted = pyqtSignal()

    def __init__(self, db: DatabaseHelper, parent=None):
        super().__init__(parent)
        self.db = db
        self._project_items: dict[int, QListWidgetItem] = {}
        self._init_ui()

    def _init_ui(self):
        self.setObjectName("sidebar")
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        header = QPushButton("项目")
        header.setObjectName("sidebarHeader")
        header.setEnabled(False)
        layout.addWidget(header)

        self._list = QListWidget()
        self._list.setObjectName("projectList")
        self._list.currentItemChanged.connect(self._on_selection_changed)
        self._list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self._list.customContextMenuRequested.connect(self._show_context_menu)
        layout.addWidget(self._list)

        add_btn = QPushButton("+ 新建项目")
        add_btn.setObjectName("addProjectButton")
        add_btn.clicked.connect(self._on_add_project)
        layout.addWidget(add_btn)

        self.setLayout(layout)

    def refresh(self):
        current_id = None
        current_item = self._list.currentItem()
        if current_item is not None:
            current_id = getattr(current_item, '_project_id', None)

        self._list.blockSignals(True)
        self._list.clear()
        self._project_items.clear()

        all_item = QListWidgetItem("📁 全部")
        all_item._project_id = None
        self._list.addItem(all_item)

        for project in self.db.get_all_projects():
            proj_item = QListWidgetItem(f"📁 {project.name}")
            proj_item._project_id = project.id
            self._list.addItem(proj_item)
            self._project_items[project.id] = proj_item

        self._list.blockSignals(False)

        if current_id is not None:
            for i in range(self._list.count()):
                item = self._list.item(i)
                if getattr(item, '_project_id', None) == current_id:
                    self._list.setCurrentItem(item)
                    return
        self._list.setCurrentItem(self._list.item(0))

    def _on_selection_changed(self, current, previous):
        if current is None:
            return
        project_id = getattr(current, '_project_id', None)
        if project_id is None:
            self.project_selected.emit(None)
        else:
            project = self.db.get_project_by_id(project_id)
            self.project_selected.emit(project)

    def _show_context_menu(self, pos):
        item = self._list.itemAt(pos)
        if item is None:
            return
        project_id = getattr(item, '_project_id', None)
        if project_id is None:
            return

        menu = QMenu(self)
        rename_action = menu.addAction("重命名")
        delete_action = menu.addAction("删除")

        action = menu.exec(self._list.viewport().mapToGlobal(pos))
        if action == rename_action:
            self._rename_project(project_id)
        elif action == delete_action:
            self._delete_project(project_id)

    def _rename_project(self, project_id):
        project = self.db.get_project_by_id(project_id)
        if project is None:
            return
        name, ok = QInputDialog.getText(
            self, "重命名项目", "项目名称：", text=project.name
        )
        if ok and name.strip():
            project.name = name.strip()
            try:
                self.db.update_project(project)
                self.refresh()
            except Exception:
                QMessageBox.warning(self, "错误", f"项目名称 '{name}' 已存在。")

    def _delete_project(self, project_id):
        project = self.db.get_project_by_id(project_id)
        if project is None:
            return
        reply = QMessageBox.question(
            self, "确认删除",
            f"确定删除项目「{project.name}」？\n注意：条目与项目的关联关系将被删除，但条目本身不会丢失。",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        self.db.delete_project(project_id)
        self.refresh()
        self.project_deleted.emit()

    def _on_add_project(self):
        name, ok = QInputDialog.getText(self, "新建项目", "项目名称：")
        if ok and name.strip():
            try:
                self.db.insert_project(Project(name=name.strip()))
                self.refresh()
                self.project_added.emit()
            except Exception:
                QMessageBox.warning(self, "错误", f"项目 '{name}' 已存在。")

    def current_project_id(self):
        item = self._list.currentItem()
        if item:
            return getattr(item, '_project_id', None)
        return None
