from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QTreeWidget, QTreeWidgetItem,
    QPushButton, QInputDialog, QMessageBox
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
        self._all_item: QTreeWidgetItem | None = None
        self._project_items: dict[int, QTreeWidgetItem] = {}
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

        self._tree = QTreeWidget()
        self._tree.setObjectName("projectList")
        self._tree.setHeaderHidden(True)
        self._tree.setIndentation(16)
        self._tree.currentItemChanged.connect(self._on_selection_changed)
        layout.addWidget(self._tree)

        add_btn = QPushButton("+ 新建项目")
        add_btn.setObjectName("addProjectButton")
        add_btn.clicked.connect(self._on_add_project)
        layout.addWidget(add_btn)

        self.setLayout(layout)

    def refresh(self):
        current_id = None
        current_item = self._tree.currentItem()
        if current_item is not None:
            current_id = getattr(current_item, '_project_id', None)

        self._tree.blockSignals(True)
        self._tree.clear()
        self._project_items.clear()

        self._all_item = QTreeWidgetItem(["📁 全部"])
        self._all_item._project_id = None
        self._tree.addTopLevelItem(self._all_item)
        self._all_item.setExpanded(True)

        for project in self.db.get_all_projects():
            proj_item = QTreeWidgetItem([f"📁 {project.name}"])
            proj_item._project_id = project.id
            self._all_item.addChild(proj_item)
            self._project_items[project.id] = proj_item

        self._tree.blockSignals(False)

        if current_id is not None:
            for i in range(self._all_item.childCount()):
                item = self._all_item.child(i)
                if getattr(item, '_project_id', None) == current_id:
                    self._tree.setCurrentItem(item)
                    return
        self._tree.setCurrentItem(self._all_item)

    def _on_selection_changed(self, current, previous):
        if current is None:
            return
        project_id = getattr(current, '_project_id', None)
        if project_id is None:
            self.project_selected.emit(None)
        else:
            project = self.db.get_project_by_id(project_id)
            self.project_selected.emit(project)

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
        item = self._tree.currentItem()
        if item:
            return getattr(item, '_project_id', None)
        return None
