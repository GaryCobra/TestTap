# 侧边栏拍平 / 项目编辑删除 — 实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 替换侧边栏 QTreeWidget 为 QListWidget，增加项目重命名和删除功能，去除展开/折叠

**Architecture:** 仅修改 `ui/sidebar.py`（重构项目列表控件，增加右键菜单）和 `resources/style.qss`（适配 QListWidget 样式）。数据库已有 `update_project()` 和 `delete_project()` 方法，无需修改。

**Tech Stack:** Python 3 + PyQt6 + SQLite

---

### Task 1: 替换 QTreeWidget 为 QListWidget + 右键菜单

**Files:**
- Modify: `ui/sidebar.py`
- Modify: `resources/style.qss`

- [ ] **Step 1: 修改 `ui/sidebar.py` 导入**

```python
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QListWidget, QListWidgetItem,
    QPushButton, QInputDialog, QMessageBox, QMenu
)
from PyQt6.QtCore import pyqtSignal, Qt
from app.database import DatabaseHelper
from app.models import Project
```

- [ ] **Step 2: 更新类定义 — 移除 `_all_item`，`_project_items` 改为 `dict[int, QListWidgetItem]`**

- [ ] **Step 3: 重写 `_init_ui()` — QTreeWidget → QListWidget，设置 ContextMenuPolicy**

```python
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
```

- [ ] **Step 4: 重写 `refresh()`**

```python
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
```

- [ ] **Step 5: 实现 `_show_context_menu()`**

```python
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
        self._rename_project(project_id, item)
    elif action == delete_action:
        self._delete_project(project_id, item)
```

- [ ] **Step 6: 实现 `_rename_project()`**

```python
def _rename_project(self, project_id, item):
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
```

- [ ] **Step 7: 实现 `_delete_project()`**

```python
def _delete_project(self, project_id, item):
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
```

- [ ] **Step 8: 更新 `_on_selection_changed()`**

```python
def _on_selection_changed(self, current, previous):
    if current is None:
        return
    project_id = getattr(current, '_project_id', None)
    if project_id is None:
        self.project_selected.emit(None)
    else:
        project = self.db.get_project_by_id(project_id)
        self.project_selected.emit(project)
```

- [ ] **Step 9: 更新 `current_project_id()`**

```python
def current_project_id(self):
    item = self._list.currentItem()
    if item:
        return getattr(item, '_project_id', None)
    return None
```

- [ ] **Step 10: 更新 `style.qss` — QListWidget item 样式保持与原来一致**

将 `#projectList::item` 规则适配 QListWidget（QTreeWidget::item 和 QListWidget::item 的 QSS 语法相同）：

```
#projectList::item {
    padding: 6px 12px;
    border-radius: 4px;
    margin: 1px 4px;
}

#projectList::item:selected {
    background: #e8e8e8;
    color: #333;
}

#projectList::item:hover:!selected {
    background: #eee;
}
```

- [ ] **Step 11: 验证**

```bash
python -c "from ui.sidebar import Sidebar; print('OK')"
```
