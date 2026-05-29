# 侧边栏打平 / 右侧面板表格化 / 托盘图标修复 - 实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**目标:** 对 PyQt6 TestTap 完成三处 UI 改动：侧边栏打平、右侧面板从卡片列表改为表格视图、托盘图标从 raw Win32 API 迁移至 QSystemTrayIcon。

**架构:** 组件化拆分——新增 `TypeList`、`EntryTable`、`ProjectCheckDelegate` 三个独立组件；修改 `Sidebar` 精简层级；重写 `win32_tray.py` 使用 Qt 原生托盘 API。

**技术栈:** Python 3 + PyQt6 + SQLite (sqlite3)

---

## Task 依赖图

```
Task 1 (侧边栏)  ──┐
                    ├── 可并行
Task 2 (托盘修复) ──┘
                    ├── 可并行
Task 3 (TypeList)  ──┐
Task 4 (ProjectDelegate) ──┤
                    ├── Task 6 (main_window 整合) 依赖全部
Task 5 (EntryTable) ──┘
```

---

### Task 1: 侧边栏打平 — 移除环境子节点

**Files:**
- Modify: `ui/sidebar.py`

- [ ] **Step 1: 移除环境子节点循环**

在 `Sidebar.refresh()` 中，删除 `for env in self.ENVIRONMENTS` 循环，项目节点不再创建 测试/生产 子节点。

修改 `refresh()` 方法：

```python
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

    for project in self.db.get_all_projects():
        proj_item = QTreeWidgetItem([f"📁 {project.name}"])
        proj_item._project_id = project.id
        self._tree.addTopLevelItem(proj_item)
        self._project_items[project.id] = proj_item

    self._tree.blockSignals(False)

    if current_id is not None:
        for i in range(self._tree.topLevelItemCount()):
            item = self._tree.topLevelItem(i)
            if getattr(item, '_project_id', None) == current_id:
                self._tree.setCurrentItem(item)
                return
    self._tree.setCurrentItem(self._all_item)
```

- [ ] **Step 2: 简化选中事件处理**

`_on_selection_changed` 中移除环境节点判断逻辑（因为不再有 `_is_env` 节点）：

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

- [ ] **Step 3: 移除 `environment_selected` 信号**

从 `Sidebar` 类定义中删除 `environment_selected = pyqtSignal(object, str)` 信号声明。

- [ ] **Step 4: 验证改动**

运行 `python -c "from ui.sidebar import Sidebar; print('OK')"`，确保无导入错误。

- [ ] **Step 5: 提交**

```bash
git add ui/sidebar.py
git commit -m "refactor(sidebar): flatten tree to 2 levels, remove env sub-nodes"
```

---

### Task 2: 托盘图标修复 — QSystemTrayIcon 替换

**Files:**
- Rewrite: `ui/win32_tray.py`
- Modify: `main.py` (导入路径)
- Modify: `ui/main_window.py` (删除托盘消息处理)

- [ ] **Step 1: 重写 win32_tray.py**

删除所有 raw Win32 API 代码，替换为 QSystemTrayIcon 封装：

```python
from PyQt6.QtWidgets import QSystemTrayIcon, QMenu
from PyQt6.QtCore import QObject
from PyQt6.QtGui import QIcon, QAction, QCursor


class TrayIcon(QObject):
    def __init__(self, icon_path, main_window):
        super().__init__()
        self._main_window = main_window
        self._tray = QSystemTrayIcon(QIcon(icon_path), main_window)
        self._tray.setToolTip("TestTap")
        self._tray.activated.connect(self._on_activated)
        self._menu = QMenu()

    def _on_activated(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self._main_window.show_and_focus_search()
        elif reason == QSystemTrayIcon.ActivationReason.Context:
            self._menu.exec(QCursor.pos())

    def add_action(self, text, callback):
        action = QAction(text, self._menu)
        action.triggered.connect(callback)
        self._menu.addAction(action)
        return action

    def add_separator(self):
        self._menu.addSeparator()

    def show(self):
        self._tray.show()

    def hide(self):
        self._tray.hide()
```

- [ ] **Step 2: 更新 main.py 导入**

将 `from ui.win32_tray import Win32TrayIcon` 改为 `from ui.win32_tray import TrayIcon`。

```python
# main.py:10
from ui.win32_tray import TrayIcon
```

实例化行不变：`tray = TrayIcon(icon_path, main_window=window)` — 因为旧类 `Win32TrayIcon` 和新类 `TrayIcon` 的 `add_action` / `add_separator` / `show` 方法签名相同。

- [ ] **Step 3: 从 HotkeyEventFilter 中删除托盘消息处理**

在 `ui/main_window.py` 的 `HotkeyEventFilter.nativeEventFilter()` 中删除以下代码块：

```python
# 删除这 4 行：
if self._tray and msg.message == self._tray._WM_TRAYICON and msg.wParam == self._tray._uID:
    self._tray.handle_native_event(msg)
    return True, 0
```

同时从 `main_window.py` 头部删除不再需要的 `CTYPES` 导入（仅当导入仅用于托盘时才删）——当前 `main_window.py` 中 `ctypes` 在 `HotkeyEventFilter` 中使用，建议保留 `ctypes` 导入（热键仍需要）。

- [ ] **Step 4: 验证改动**

运行：`python -c "from ui.win32_tray import TrayIcon; print('OK')"`，确认无导入错误。

- [ ] **Step 5: 提交**

```bash
git add ui/win32_tray.py main.py ui/main_window.py
git commit -m "fix(tray): replace raw Win32 API with QSystemTrayIcon"
```

---

### Task 3: TypeList 组件 — 类型列表

**Files:**
- Create: `ui/type_list.py`

- [ ] **Step 1: 创建 TypeList 组件**

```python
from PyQt6.QtWidgets import QListWidget, QListWidgetItem
from PyQt6.QtCore import pyqtSignal, Qt
from app.database import DatabaseHelper


_TYPE_ICONS = {
    "账号": "👤",
    "地址": "🔗",
    "配置": "⚙",
    "密钥": "🔑",
}


class TypeList(QListWidget):
    type_selected = pyqtSignal(object)

    def __init__(self, db: DatabaseHelper, parent=None):
        super().__init__(parent)
        self._db = db
        self.setFixedWidth(120)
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
```

- [ ] **Step 2: 提交流**

```bash
git add ui/type_list.py
git commit -m "feat: add TypeList component for type filtering"
```

---

### Task 4: ProjectCheckDelegate — 项目多选编辑器

**Files:**
- Create: `ui/project_check_delegate.py`

- [ ] **Step 1: 创建 ProjectCheckDelegate**

```python
from PyQt6.QtWidgets import (
    QStyledItemDelegate, QWidget, QVBoxLayout,
    QCheckBox, QPushButton, QHBoxLayout
)
from PyQt6.QtCore import Qt
from app.database import DatabaseHelper


class ProjectCheckDelegate(QStyledItemDelegate):
    def __init__(self, db: DatabaseHelper, parent=None):
        super().__init__(parent)
        self._db = db

    def createEditor(self, parent, option, index):
        entry_id = index.data(Qt.ItemDataRole.UserRole)
        if entry_id is None:
            return None

        editor = QWidget(parent)
        editor.setStyleSheet("background: white; border: 1px solid #ccc;")
        layout = QVBoxLayout(editor)
        layout.setContentsMargins(8, 8, 8, 8)

        current_ids = self._db.get_project_ids_for_entry(entry_id)
        checkboxes = []
        for proj in self._db.get_all_projects():
            cb = QCheckBox(proj.name)
            cb.setChecked(proj.id in current_ids)
            cb._project_id = proj.id
            layout.addWidget(cb)
            checkboxes.append(cb)

        btn_layout = QHBoxLayout()
        ok_btn = QPushButton("确定")
        cancel_btn = QPushButton("取消")
        btn_layout.addStretch()
        btn_layout.addWidget(ok_btn)
        btn_layout.addWidget(cancel_btn)
        layout.addLayout(btn_layout)

        ok_btn.clicked.connect(lambda: self._save(editor, checkboxes, entry_id))
        cancel_btn.clicked.connect(lambda: self.closeEditor.emit(
            editor, QStyledItemDelegate.EndEditHint.NoHint))

        return editor

    def _save(self, editor, checkboxes, entry_id):
        selected = [
            cb._project_id for cb in checkboxes if cb.isChecked()
        ]
        self._db.set_entry_projects(entry_id, selected)
        self.commitData.emit(editor)
        self.closeEditor.emit(editor, QStyledItemDelegate.EndEditHint.SubmitModelCache)

    def setEditorData(self, editor, index):
        pass

    def setModelData(self, editor, model, index):
        pass
```

- [ ] **Step 2: 提交流**

```bash
git add ui/project_check_delegate.py
git commit -m "feat: add ProjectCheckDelegate for multi-select project editing"
```

---

### Task 5: EntryTable 组件 — 表格视图

**Files:**
- Create: `ui/entry_table.py`

- [ ] **Step 1: 创建 EntryTable 组件**

```python
from PyQt6.QtWidgets import QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView, QMenu
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QAction, QClipboard, QApplication
from app.models import Entry
from app.database import DatabaseHelper
from app.crypto import decrypt
from ui.project_check_delegate import ProjectCheckDelegate
import subprocess
import webbrowser


TYPE_COLUMNS = {
    "账号": [("账户名", "entry_key"), ("密码", "value"), ("关联项目", "projects"), ("备注", "notes")],
    "地址": [("网站名", "entry_key"), ("URL", "value"), ("关联项目", "projects"), ("备注", "notes")],
    "配置": [("配置项", "entry_key"), ("内容", "value"), ("关联项目", "projects"), ("备注", "notes")],
}

UNIVERSAL_COLUMNS = [("标识名", "entry_key"), ("内容", "value"), ("类型", "type_name"), ("关联项目", "projects"), ("备注", "notes")]

SENSITIVE_TYPES = {"账号"}


class EntryTable(QTableWidget):
    entry_deleted = pyqtSignal()

    def __init__(self, db: DatabaseHelper, parent=None):
        super().__init__(parent)
        self._db = db
        self._entries: list[Entry] = []
        self._type_name: str | None = None
        self._show_values: bool = False
        self._chrome_path: str | None = None
        self._type_names: dict[int, str] = {}
        self._configure_table()

    def _configure_table(self):
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.setEditTriggers(QAbstractItemView.EditTrigger.DoubleClicked)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self._show_context_menu)
        self.horizontalHeader().setStretchLastSection(True)
        self.verticalHeader().setVisible(False)
        self.setAlternatingRowColors(True)
        self.itemChanged.connect(self._on_item_changed)

    def set_chrome_path(self, path: str | None):
        self._chrome_path = path

    def set_type_names(self, names: dict[int, str]):
        self._type_names = names

    def set_show_values(self, show: bool):
        self._show_values = show
        self._refresh_display()

    def _get_columns(self) -> list[tuple[str, str]]:
        if self._type_name and self._type_name in TYPE_COLUMNS:
            return TYPE_COLUMNS[self._type_name]
        return UNIVERSAL_COLUMNS

    def load_entries(self, entries: list[Entry], type_name: str | None):
        self._entries = entries
        self._type_name = type_name
        self._refresh_display()

    def _on_item_changed(self, item):
        entry_id = item.data(Qt.ItemDataRole.UserRole)
        if entry_id is None:
            return
        column = item.column()
        columns = self._get_columns()
        if column >= len(columns):
            return
        header, field = columns[column]
        entry = self._db.get_entry_by_id(entry_id)
        if entry is None:
            return
        new_text = item.text()
        if field == "entry_key":
            if new_text != entry.entry_key:
                entry.entry_key = new_text
                self._db.update_entry(entry)
        elif field == "value":
            from app.crypto import encrypt
            encrypted = encrypt(new_text)
            if encrypted != entry.value:
                entry.value = encrypted
                self._db.update_entry(entry)
        elif field == "notes":
            entry.notes = new_text or None
            self._db.update_entry(entry)

    def _refresh_display(self):
        self.blockSignals(True)
        columns = self._get_columns()
        self.clear()
        self.setColumnCount(len(columns))
        self.setHorizontalHeaderLabels([c[0] for c in columns])
        self.setRowCount(len(self._entries))

        # 为"关联项目"列设置多选代理
        for col, (header, field) in enumerate(columns):
            if field == "projects":
                from ui.project_check_delegate import ProjectCheckDelegate
                self.setItemDelegateForColumn(col, ProjectCheckDelegate(self._db, self))

        for row, entry in enumerate(self._entries):
            decrypted = decrypt(entry.value) or "[解密失败]"
            tname = self._type_names.get(entry.resource_type_id, "其他")
            is_sensitive = tname in SENSITIVE_TYPES

            for col, (header, field) in enumerate(columns):
                if field == "entry_key":
                    text = entry.entry_key
                elif field == "value":
                    if is_sensitive and not self._show_values:
                        text = "••••••"
                    else:
                        text = decrypted
                elif field == "type_name":
                    text = tname
                elif field == "notes":
                    text = entry.notes or ""
                elif field == "projects":
                    pids = self._db.get_project_ids_for_entry(entry.id)
                    pnames = [self._db.get_project_by_id(pid).name
                              for pid in pids if self._db.get_project_by_id(pid)]
                    text = ", ".join(pnames)
                else:
                    text = ""

                item = QTableWidgetItem(text)
                item.setData(Qt.ItemDataRole.UserRole, entry.id)
                if field == "projects":
                    item.setData(Qt.ItemDataRole.UserRole + 1, True)
                self.setItem(row, col, item)

        self.resizeColumnsToContents()
        self.blockSignals(False)

    def _show_context_menu(self, pos):
        item = self.itemAt(pos)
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
        edit_action.triggered.connect(lambda: self.editItem(item))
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

        menu.exec(self.viewport().mapToGlobal(pos))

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
```

- [ ] **Step 2: 提交流**

```bash
git add ui/entry_table.py
git commit -m "feat: add EntryTable component with inline editing and masking"
```

---

### Task 6: main_window.py 布局重构

**Files:**
- Modify: `ui/main_window.py`

这是最大的改动——整合 TypeList、EntryTable 和新的 Sidebar/Tray，移除旧的类型树和卡片列表。

- [ ] **Step 1: 更新导入和类型列表创建**

在 `MainWindow._init_ui()` 中：

1. 从类字段中移除 `_type_names`（迁移到表格内部）
2. 移除 `_type_tree`、`_card_scroll`、`_card_container`、`_card_layout` 相关创建代码
3. 移除 `_load_type_tree()` 方法调用
4. 移除 `_on_environment_selected` 绑定

在 `_init_ui` 中，Tab 下方添加分栏布局：

```python
# 在 self._env_tabs 创建之后，替换原来类型树和卡片区域的代码：

# 分栏容器
self._content_split = QWidget()
split_layout = QHBoxLayout()
split_layout.setContentsMargins(0, 0, 0, 0)
split_layout.setSpacing(0)

# 左侧类型列表
from ui.type_list import TypeList
self._type_list = TypeList(self.db)
self._type_list.type_selected.connect(self._on_type_list_changed)
split_layout.addWidget(self._type_list)

# 分隔线
separator = QFrame()
separator.setFrameShape(QFrame.Shape.VLine)
separator.setStyleSheet("color: #ddd;")
split_layout.addWidget(separator)

# 右侧表格
from ui.entry_table import EntryTable
self._entry_table = EntryTable(self.db)
self._entry_table.entry_deleted.connect(self._refresh)
split_layout.addWidget(self._entry_table, 1)

self._content_split.setLayout(split_layout)
right_layout.addWidget(self._content_split, 1)
```

- [ ] **Step 2: 添加脱敏按钮到工具栏**

在 `_init_ui` 中，工具栏（`toolbar`）的搜索框和"+ 新增条目"按钮之间添加脱敏按钮：

```python
# 在 toolbar.addWidget(self._search_input, 1) 之后、add_btn 之前：
self._show_values_btn = QPushButton("👁")
self._show_values_btn.setObjectName("maskToggle")
self._show_values_btn.setCheckable(True)
self._show_values_btn.setToolTip("显示/隐藏敏感内容")
self._show_values_btn.toggled.connect(self._on_mask_toggled)
toolbar.addWidget(self._show_values_btn)
```

添加处理方法：

```python
def _on_mask_toggled(self, checked):
    self._entry_table.set_show_values(checked)
    self._show_values_btn.setText("🙈" if checked else "👁")
```

- [ ] **Step 3: 更新 `_load_filters()` 和移除 `_load_type_tree()`**

`_load_filters()` 精简为仅加载数据，不触发表格 UI 刷新（避免无限循环）：

```python
def _load_filters(self):
    self._type_names.clear()
    for rt in self.db.get_all_resource_types():
        self._type_names[rt.id] = rt.name
    self._entry_table.set_type_names(self._type_names)
```

在 `_init_ui()` 末尾（调用 `_sidebar.refresh()` 和 `_load_filters()` 和 `_refresh()` 之前）添加 TypeList 的首次刷新：

```python
self._sidebar.refresh()
self._type_list.refresh()   # 新增：初始化类型列表
self._load_filters()
self._refresh()
```

删除 `_load_type_tree()` 方法。

- [ ] **Step 4: 更新 `_on_type_list_changed`**

```python
def _on_type_list_changed(self, type_id):
    self._current_type_filter_id = type_id
    self._refresh()
```

- [ ] **Step 5: 更新 `_on_project_selected`**

移除对 `_on_environment_selected` 的调用：

```python
def _on_project_selected(self, project: Project | None):
    self._current_project_id = project.id if project else None
    self._refresh()
```

- [ ] **Step 6: 完全重写 `_refresh()` 方法**

新的 `_refresh()` 不再创建卡片，而是调用表格的 `load_entries()`：

```python
def _refresh(self):
    self._load_filters()

    entries = self._get_filtered_entries()
    type_name = None
    if self._current_type_filter_id is not None:
        type_name = self._type_names.get(self._current_type_filter_id)
    self._entry_table.load_entries(entries, type_name)
    self._entry_table.set_chrome_path(self._config.chrome_path)

    proj_name = self.db.get_project_by_id(self._current_project_id).name \
        if self._current_project_id else "全部项目"
    self._status_label.setText(f"{proj_name} · 共 {len(entries)} 条记录")
```

- [ ] **Step 7: 更新 `_on_type_tree_changed`（未使用）**

删除 `_on_type_tree_changed` 方法——已被 `_on_type_list_changed` 替代。

- [ ] **Step 8: 处理项目编辑面板与表格的同步**

编辑面板保存/取消后刷新表格：

```python
# 在 _init_ui 中
self._edit_panel.saved.connect(self._refresh)
self._edit_panel.cancelled.connect(self._refresh)
```

（这两行已存在，不需要额外改动。）

- [ ] **Step 9: 验证改动**

运行 Python 检查模块是否能正常导入：

```bash
python -c "from ui.main_window import MainWindow, HotkeyEventFilter; from ui.sidebar import Sidebar; from ui.type_list import TypeList; from ui.entry_table import EntryTable; print('OK')"
```

- [ ] **Step 10: 提交**

```bash
git add ui/main_window.py
git commit -m "refactor(main_window): replace card list with TypeList+EntryTable split view"
```

---

## Task 依赖图（快速参考）

```
Task 1 (sidebar flatten) ──┐  并行
                            ├── Task 6 (main_window)  — 依赖 Task 1, 3, 4, 5
Task 2 (tray fix)       ───┘  并行
Task 3 (TypeList)       ──┐
                          ├── Task 6 依赖
Task 4 (ProjectDelegate) ─┤
Task 5 (EntryTable)     ──┘
```

## 自检清单

- [ ] Task 1: 侧边栏打平后项目节点不再展开为 测试/生产
- [ ] Task 2: 左键托盘图标恢复窗口，右键弹出菜单，"退出"可关闭程序
- [ ] Task 3: TypeList 左侧显示类型图标列表，选中触发信号
- [ ] Task 4: ProjectCheckDelegate 在表格中弹出多选面板
- [ ] Task 5: EntryTable 按类型展示专属列，全部类型用通用列，脱敏开关生效
- [ ] Task 6: main_window 布局改为分栏，移除旧的类型树和卡片列表代码
