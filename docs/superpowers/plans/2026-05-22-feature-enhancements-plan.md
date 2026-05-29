# 功能增强实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 四项功能增强：侧边栏项目折叠（QTreeWidget）、条目表单按资源类型动态切换字段、测试/生产环境标签（QTabWidget）、内置资源类型保护

**Architecture:** 数据层（models/database）先改底层字段和查询，UI 层各组件独立修改。所有 UI 修改通过传入/读取 `Entry.environment` 字段实现与环境联动。

**Tech Stack:** PyQt6, SQLite, pytest

---

### Task 1: 数据模型 + 数据库层

**Files:**
- Modify: `app/models.py`
- Modify: `app/database.py`
- Modify: `tests/test_models.py`
- Modify: `tests/test_database.py`

- [ ] **Step 1: Entry 模型加 environment 字段**

修改 `app/models.py`：

```python
@dataclass
class Entry:
    id: int = 0
    entry_key: str = ""
    value: str = ""
    resource_type_id: int = 0
    notes: str | None = None
    environment: str = "测试"
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now().isoformat())
```

- [ ] **Step 2: 写 model 测试**

修改 `tests/test_models.py`，在 `test_entry_defaults` 和 `test_entry_with_values` 中补上 `environment` 断言：

```python
def test_entry_defaults():
    e = Entry()
    assert e.id == 0
    assert e.entry_key == ""
    assert e.value == ""
    assert e.resource_type_id == 0
    assert e.notes is None
    assert e.environment == "测试"


def test_entry_with_values():
    e = Entry(id=1, entry_key="key", value="val", resource_type_id=2, notes="note", environment="生产")
    assert e.entry_key == "key"
    assert e.value == "val"
    assert e.resource_type_id == 2
    assert e.notes == "note"
    assert e.environment == "生产"
```

- [ ] **Step 3: Run model tests** → PASS

```bash
cd TestTap_py && python -m pytest tests/test_models.py -v
```

- [ ] **Step 4: DatabaseHelper 迁移 + 环境查询**

修改 `app/database.py`：

在 `initialize()` 中 `settings` 表创建之后，加列迁移：

```python
# Environment column migration for entries
cursor = conn.execute("PRAGMA table_info(entries)")
cols = [row[1] for row in cursor.fetchall()]
if "environment" not in cols:
    conn.execute("ALTER TABLE entries ADD COLUMN Environment TEXT NOT NULL DEFAULT '测试'")
```

给 `get_entries_by_project()` 加 `environment: Optional[str] = None` 参数：

```python
def get_entries_by_project(self, pid: int, environment: Optional[str] = None) -> list[Entry]:
    with self._connect() as conn:
        sql = """
            SELECT e.Id, e.EntryKey, e.Value, e.ResourceTypeId,
                   e.Notes, e.Environment, e.CreatedAt, e.UpdatedAt
            FROM entries e
            JOIN entry_projects ep ON e.Id = ep.EntryId
            WHERE ep.ProjectId = ?
        """
        params: list = [pid]
        if environment is not None:
            sql += " AND e.Environment = ?"
            params.append(environment)
        sql += " ORDER BY ep.SortOrder, e.EntryKey"
        rows = conn.execute(sql, params).fetchall()
        return [Entry(id=r[0], entry_key=r[1], value=r[2], resource_type_id=r[3],
                      notes=r[4], environment=r[5] or "测试",
                      created_at=r[6], updated_at=r[7]) for r in rows]
```

给 `search_entries()` 加 `environment: Optional[str] = None` 参数：

```python
def search_entries(self, keyword: str, project_id: Optional[int] = None,
                   environment: Optional[str] = None) -> list[Entry]:
    with self._connect() as conn:
        sql = """
            SELECT DISTINCT e.Id, e.EntryKey, e.Value, e.ResourceTypeId,
                            e.Notes, e.Environment, e.CreatedAt, e.UpdatedAt
            FROM entries e
        """
        params: list = []
        if project_id is not None:
            sql += " JOIN entry_projects ep ON e.Id = ep.EntryId AND ep.ProjectId = ?"
            params.append(project_id)
        sql += " WHERE e.EntryKey LIKE ? OR e.Notes LIKE ?"
        kw = f"%{keyword}%"
        params.extend([kw, kw])
        if environment is not None:
            sql += " AND e.Environment = ?"
            params.append(environment)
        sql += " ORDER BY e.EntryKey"
        rows = conn.execute(sql, params).fetchall()
        return [Entry(id=r[0], entry_key=r[1], value=r[2], resource_type_id=r[3],
                      notes=r[4], environment=r[5] or "测试",
                      created_at=r[6], updated_at=r[7]) for r in rows]
```

更新 `insert_entry()` 和 `update_entry()` 处理 environment 字段：

```python
def insert_entry(self, entry: Entry) -> int:
    with self._connect() as conn:
        from datetime import datetime
        now = datetime.now().isoformat()
        cur = conn.execute(
            "INSERT INTO entries (EntryKey, Value, ResourceTypeId, Notes, Environment, CreatedAt, UpdatedAt) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (entry.entry_key, entry.value, entry.resource_type_id, entry.notes, entry.environment, now, now)
        )
        return cur.lastrowid

def update_entry(self, entry: Entry) -> bool:
    with self._connect() as conn:
        from datetime import datetime
        cur = conn.execute(
            "UPDATE entries SET EntryKey = ?, Value = ?, ResourceTypeId = ?, Notes = ?, Environment = ?, UpdatedAt = ? WHERE Id = ?",
            (entry.entry_key, entry.value, entry.resource_type_id, entry.notes, entry.environment, datetime.now().isoformat(), entry.id)
        )
        return cur.rowcount > 0
```

更新 `get_entry_by_id()` 读取 Environment 列：

```python
def get_entry_by_id(self, eid: int) -> Optional[Entry]:
    with self._connect() as conn:
        row = conn.execute(
            "SELECT Id, EntryKey, Value, ResourceTypeId, Notes, Environment, CreatedAt, UpdatedAt FROM entries WHERE Id = ?",
            (eid,)
        ).fetchone()
        if row is None:
            return None
        return Entry(id=row[0], entry_key=row[1], value=row[2], resource_type_id=row[3],
                     notes=row[4], environment=row[5] or "测试",
                     created_at=row[6], updated_at=row[7])
```

- [ ] **Step 5: 写数据库测试**

在 `tests/test_database.py` 末尾加：

```python
def test_environment_filter(db):
    rtid = db.get_all_resource_types()[0].id
    pid = db.insert_project(Project(name="Proj"))
    e1 = db.insert_entry(Entry(entry_key="a", value="1", resource_type_id=rtid, environment="测试"))
    e2 = db.insert_entry(Entry(entry_key="b", value="2", resource_type_id=rtid, environment="生产"))
    db.set_entry_projects(e1, [pid])
    db.set_entry_projects(e2, [pid])

    test_entries = db.get_entries_by_project(pid, environment="测试")
    assert len(test_entries) == 1
    assert test_entries[0].environment == "测试"

    prod_entries = db.get_entries_by_project(pid, environment="生产")
    assert len(prod_entries) == 1
    assert prod_entries[0].environment == "生产"

    all_entries = db.get_entries_by_project(pid)
    assert len(all_entries) == 2


def test_environment_search(db):
    rtid = db.get_all_resource_types()[0].id
    db.insert_entry(Entry(entry_key="k1", value="v1", resource_type_id=rtid, environment="测试"))
    db.insert_entry(Entry(entry_key="k2", value="v2", resource_type_id=rtid, environment="生产"))
    results = db.search_entries("k", environment="测试")
    assert len(results) == 1
    assert results[0].environment == "测试"
```

- [ ] **Step 6: Run all tests** → all PASS

```bash
cd TestTap_py && python -m pytest tests/ -v
```

- [ ] **Step 7: Commit**

```bash
git add TestTap_py/app/models.py TestTap_py/app/database.py TestTap_py/tests/test_models.py TestTap_py/tests/test_database.py
git commit -m "feat: add environment field to Entry model and database layer"
```

---

### Task 2: 资源类型保护（UI）

**Files:**
- Modify: `ui/manage_types.py`

- [ ] **Step 1: 管理类型对话框加保护逻辑**

内置类型名称列表：`PROTECTED_TYPES = {"账号", "地址", "配置"}`

修改 `ui/manage_types.py`，在 `_refresh()` 中禁用内置类型的删除：

```python
PROTECTED_TYPES = {"账号", "地址", "配置"}

class ManageTypesDialog(QDialog):
    # ... existing code ...

    def _refresh(self):
        self._list.clear()
        for rt in self.db.get_all_resource_types():
            item = QListWidgetItem(rt.name)
            if rt.name in PROTECTED_TYPES:
                item.setForeground(QColor("#999"))
                item.setToolTip("内置类型，不可删除")
            self._list.addItem(item)

    def _on_delete(self):
        item = self._list.currentItem()
        if item is None:
            return
        name = item.text()
        if name in PROTECTED_TYPES:
            QMessageBox.information(self, "提示", f"「{name}」为内置类型，不可删除。")
            return
        # ... existing delete logic ...
```

添加 `QColor` 导入（如果还没有）：

```python
from PyQt6.QtGui import QColor
```

- [ ] **Step 2: Run tests** → all PASS

```bash
cd TestTap_py && python -m pytest tests/ -v
```

- [ ] **Step 3: Commit**

```bash
git add TestTap_py/ui/manage_types.py
git commit -m "feat: protect built-in resource types (账号/地址/配置) from deletion"
```

---

### Task 3: 侧边栏改为 QTreeWidget

**Files:**
- Modify: `ui/sidebar.py`

- [ ] **Step 1: 替换 QListWidget → QTreeWidget**

`ui/sidebar.py` 完整重写：

导入 `QTreeWidget`, `QTreeWidgetItem` 替换 `QListWidget`, `QListWidgetItem`。

```python
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QTreeWidget, QTreeWidgetItem,
    QPushButton, QInputDialog, QMessageBox
)
from PyQt6.QtCore import pyqtSignal, Qt
from app.database import DatabaseHelper
from app.models import Project
from typing import Optional


class Sidebar(QWidget):
    project_selected = pyqtSignal(object)   # Project | None
    project_added = pyqtSignal()
    project_deleted = pyqtSignal()
    environment_selected = pyqtSignal(object, str)  # (Project | None, env: str)

    ENVIRONMENTS = ["测试", "生产"]

    def __init__(self, db: DatabaseHelper, parent=None):
        super().__init__(parent)
        self.db = db
        self._all_item: Optional[QTreeWidgetItem] = None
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
        if current_item and hasattr(current_item, '_project_id'):
            current_id = current_item._project_id

        self._tree.blockSignals(True)
        self._tree.clear()
        self._project_items.clear()

        self._all_item = QTreeWidgetItem(["📁 全部"])
        self._all_item._project_id = None
        self._all_item._is_env = False
        self._tree.addTopLevelItem(self._all_item)

        for project in self.db.get_all_projects():
            proj_item = QTreeWidgetItem([f"📁 {project.name}"])
            proj_item._project_id = project.id
            proj_item._is_env = False
            proj_item.setExpanded(True)
            for env in self.ENVIRONMENTS:
                env_item = QTreeWidgetItem([f"  {env}"])
                env_item._project_id = project.id
                env_item._env = env
                env_item._is_env = True
                proj_item.addChild(env_item)
            self._tree.addTopLevelItem(proj_item)
            self._project_items[project.id] = proj_item

        self._tree.blockSignals(False)

        if current_id is not None:
            for i in range(self._tree.topLevelItemCount()):
                item = self._tree.topLevelItem(i)
                if hasattr(item, '_project_id') and item._project_id == current_id:
                    self._tree.setCurrentItem(item)
                    return
        self._tree.setCurrentItem(self._all_item)

    def _on_selection_changed(self, current, previous):
        if current is None:
            return
        if getattr(current, '_is_env', False):
            project = self.db.get_project_by_id(current._project_id)
            self.project_selected.emit(project)
            self.environment_selected.emit(project, current._env)
        else:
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
```

- [ ] **Step 2: Run tests** → all PASS

```bash
cd TestTap_py && python -m pytest tests/ -v
```

- [ ] **Step 4: Commit**

```bash
git add TestTap_py/ui/sidebar.py
git commit -m "feat: replace QListWidget with QTreeWidget in sidebar for collapsible projects with environment sub-items"
```

---

### Task 4: 条目编辑表单——类型感知字段

**Files:**
- Modify: `ui/entry_panel.py`

- [ ] **Step 1: 编辑面板按资源类型动态切换字段标签和类型**

修改 `ui/entry_panel.py`，定义类型→字段映射：

```python
TYPE_FIELD_MAP = {
    "账号": {"label1": "账户名", "label2": "密码", "mask2": True},
    "地址": {"label1": "网站名", "label2": "URL"},
    "配置": {"label1": "配置项", "label2": "内容"},
}
```

`_init_ui()` 中字段1和字段2改为可动态更新的 `QLabel` + `QLineEdit`，保存引用：

```python
self._field1_label = QLabel("标识名：")
self._field1_input = QLineEdit()
self._field2_label = QLabel("内容：")
self._field2_input = QLineEdit()
self._field3_label = QLabel("备注：")
self._field3_input = QLineEdit()
```

添加环境选择 radio button：

```python
self._env_test = QRadioButton("测试")
self._env_prod = QRadioButton("生产")
self._env_test.setChecked(True)
env_group = QButtonGroup(self)
env_group.addButton(self._env_test)
env_group.addButton(self._env_prod)
```

导入：`QRadioButton`, `QButtonGroup` from `PyQt6.QtWidgets`

`_on_type_changed()` 方法（连接到 `_type_combo.currentIndexChanged`）：

```python
def _on_type_changed(self, index):
    type_name = self._type_combo.currentText()
    mapping = TYPE_FIELD_MAP.get(type_name)
    if mapping:
        self._field1_label.setText(mapping["label1"] + "：")
        self._field2_label.setText(mapping["label2"] + "：")
        self._field2_input.setEchoMode(
            QLineEdit.EchoMode.Password if mapping.get("mask2") else QLineEdit.EchoMode.Normal
        )
    else:
        self._field1_label.setText("标识名：")
        self._field2_label.setText("内容：")
        self._field2_input.setEchoMode(QLineEdit.EchoMode.Normal)
```

`show_for_new()` 中清空 + 设默认环境：

```python
def show_for_new(self):
    self._editing_entry_id = None
    self._title_label.setText("新增条目")
    self._clear_fields()
    self._load_types()
    self._load_projects([])
    self._env_test.setChecked(True)
    self.setVisible(True)
```

`show_for_edit()` 中恢复环境：

```python
def show_for_edit(self, entry: Entry):
    self._editing_entry_id = entry.id
    self._title_label.setText("编辑条目")
    self._load_types()
    self._load_projects(self.db.get_project_ids_for_entry(entry.id))
    idx = self._type_combo.findData(entry.resource_type_id)
    if idx >= 0:
        self._type_combo.setCurrentIndex(idx)
    self._key_input.setText(entry.entry_key)
    self._value_input.setText(decrypt(entry.value) or entry.value)
    self._notes_input.setText(entry.notes or "")
    if entry.environment == "生产":
        self._env_prod.setChecked(True)
    else:
        self._env_test.setChecked(True)
    self.setVisible(True)
```

同时在 `show_for_edit` 中调用 `_on_type_changed` 以更新字段标签：

```python
self._on_type_changed(self._type_combo.currentIndex())
```

`_on_save()` 中采集环境字段：

```python
environment = "生产" if self._env_prod.isChecked() else "测试"
```

传入 entry 构造：

```python
entry = Entry(
    entry_key=key,
    value=encrypted_value,
    resource_type_id=type_id,
    notes=self._notes_input.text().strip() or None,
    environment=environment,
)
```

- [ ] **Step 2: Run tests** → all PASS

```bash
cd TestTap_py && python -m pytest tests/ -v
```

- [ ] **Step 3: Commit**

```bash
git add TestTap_py/ui/entry_panel.py
git commit -m "feat: type-aware entry form fields with environment selector"
```

---

### Task 5: 条目卡片——类型感知展示

**Files:**
- Modify: `ui/entry_card.py`

- [ ] **Step 1: 卡片按类型显示不同内容**

修改 `EntryCard.__init__` 接收 `entry.environment` 或计算展示方式：

```python
class EntryCard(QFrame):
    clicked = pyqtSignal(object, str, str)
    double_clicked = pyqtSignal(object, str, str)

    def __init__(self, entry: Entry, decrypted_value: str, type_name: str,
                 project_names: list[str], parent=None):
        super().__init__(parent)
        self._entry = entry
        self._type_name = type_name
        self._type_config = TYPE_FIELD_MAP.get(type_name, {})
        self._init_label()
        self._init_ui()

    def _init_label(self):
        # 根据类型决定卡片上显示什么
        label1 = self._type_config.get("label1", "标识名")
        label2 = self._type_config.get("label2", "内容")
        mask2 = self._type_config.get("mask2", False)
        self._display_label1 = f"{label1}: {self._entry.entry_key}"

        if mask2:
            self._display_value = "••••••"
        elif label2 == "URL":
            self._display_value = f"🔗 {self._decrypted_value}"
        else:
            self._display_value = self._decrypted_value

    def _init_ui(self):
        self.setObjectName("entryCard")
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        layout = QVBoxLayout()
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(4)

        top = QHBoxLayout()
        top.setSpacing(6)
        icon = _TYPE_ICONS.get(self._type_name, "📝")
        icon_label = QLabel(icon)
        icon_label.setObjectName("cardIcon")
        top.addWidget(icon_label)

        key_label = QLabel(self._display_label1)
        key_label.setObjectName("cardKey")
        top.addWidget(key_label, 1)
        layout.addLayout(top)

        value_label = QLabel(self._display_value)
        value_label.setObjectName("cardValue")
        color = _TYPE_COLORS.get(self._type_name, "#555555")
        value_label.setStyleSheet(f"color: {color};")
        layout.addWidget(value_label)

        if self._entry.notes:
            notes_label = QLabel(self._entry.notes)
            notes_label.setObjectName("cardNotes")
            layout.addWidget(notes_label)

        self.setLayout(layout)

    def _on_click(self):
        # 单击复制字段1（账户名/网站名/配置项/标识名）
        self.clicked.emit(self._entry, self._entry.entry_key, self._decrypted_value)

    def _on_double_click(self):
        type_name = self._type_name
        label2 = self._type_config.get("label2", "内容")
        if type_name == "地址":
            try:
                import webbrowser
                webbrowser.open(self._decrypted_value)
            except Exception:
                pass
        else:
            if self._type_config.get("mask2"):
                QApplication.clipboard().setText(self._decrypted_value)
            else:
                QApplication.clipboard().setText(self._decrypted_value)
        self.double_clicked.emit(self._entry, self._entry.entry_key, self._decrypted_value)

    def mousePressEvent(self, event):
        super().mousePressEvent(event)
        self._on_click()

    def mouseDoubleClickEvent(self, event):
        super().mouseDoubleClickEvent(event)
        self._on_double_click()
```

注意：需要在文件顶部定义 `TYPE_FIELD_MAP`（与 entry_panel.py 共享），或直接在 entry_card.py 定义一份：

```python
_TYPE_FIELD_MAP = {
    "账号": {"label1": "账户名", "label2": "密码", "mask2": True},
    "地址": {"label1": "网站名", "label2": "URL"},
    "配置": {"label1": "配置项", "label2": "内容"},
}
```

- [ ] **Step 2: Run tests** → all PASS

```bash
cd TestTap_py && python -m pytest tests/ -v
```

- [ ] **Step 3: Commit**

```bash
git add TestTap_py/ui/entry_card.py
git commit -m "feat: type-aware entry card display with password masking and URL handling"
```

---

### Task 6: 右侧 TabWidget + 环境筛选

**Files:**
- Modify: `ui/main_window.py`

- [ ] **Step 1: 添加 QTabWidget 和环境跟踪**

在 `_init_ui` 顶部声明环境跟踪字段：

```python
self._current_environment: str = "测试"
```

在右侧 layout 中，工具条下方、卡片滚动区上方插入 tab bar（作为环境筛选标签，不包裹卡片区）：

导入 `QTabWidget`：

```python
from PyQt6.QtWidgets import (
    ..., QTabWidget, ...
)
```

```python
self._env_tabs = QTabWidget()
self._env_tabs.setObjectName("envTabs")
self._env_tabs.addTab(QWidget(), "测试")
self._env_tabs.addTab(QWidget(), "生产")
self._env_tabs.currentChanged.connect(self._on_tab_changed)
self._env_tabs.setMaximumHeight(32)
right_layout.addWidget(self._env_tabs)
```

并将原有 `self._card_scroll` 放到 tab 下面：

```python
right_layout.addWidget(self._card_scroll, 1)
```

此后从 `right_layout` 移除旧布局，重新构建。或者直接替换整个右侧布局构建代码。

`_on_tab_changed`：

```python
def _on_tab_changed(self, index: int):
    self._current_environment = "测试" if index == 0 else "生产"
    self._refresh()
```

在 `_get_filtered_entries()` 中传环境筛选：

```python
def _get_filtered_entries(self) -> list[Entry]:
    keyword = self._search_input.text().strip()
    if self._current_project_id:
        entries = self.db.get_entries_by_project(
            self._current_project_id,
            environment=self._current_environment
        )
        if keyword:
            kw = keyword.lower()
            entries = [e for e in entries if kw in e.entry_key.lower() or (e.notes and kw in e.notes.lower())]
    else:
        entries = self.db.search_entries(
            keyword if keyword else "",
            environment=self._current_environment
        )

    if self._current_type_filter_id:
        entries = [e for e in entries if e.resource_type_id == self._current_type_filter_id]

    return entries
```

- [ ] **Step 2: 连接侧边栏环境选择信号**

在 `_init_ui` 中 `self._sidebar = Sidebar(self.db)` 之后添加：

```python
self._sidebar.environment_selected.connect(self._on_environment_selected)
```

实现：

```python
def _on_environment_selected(self, project, env: str):
    idx = 0 if env == "测试" else 1
    self._env_tabs.setCurrentIndex(idx)
```

注意：侧边栏点击环境子项时会同时触发 `environment_selected` 和 `project_selected` 信号。`project_selected` 触发 `_refresh()` 会携带正确的 `_current_environment`，所以 `_on_environment_selected` 只需切换 tab，无需重复刷新。

- [ ] **Step 3: Run tests** → all PASS

```bash
cd TestTap_py && python -m pytest tests/ -v
```

- [ ] **Step 4: Commit**

```bash
git add TestTap_py/ui/main_window.py
git commit -m "feat: add environment tab widget to main window for test/production filtering"
```

---

### Task 7: 应用图标

**Files:**
- Create: `resources/app.ico`

- [ ] **Step 1: 下载图标并转换为 .ico**

从 https://www.iconfont.cn/collections/detail?cid=19238 选一个钥匙/密码管理风格图标，用在线工具（如 https://convertio.co/）转 16x16 和 32x32 的 .ico 文件。

或使用当前程序化生成的图标（main.py 已生成蓝色 "T" 图标），暂时保留现有代码，等找到合适图标再替换。

**替代方案：使用一个内置 SVG 转 .ico，或暂时保持现有程序化图标。**

- [ ] **Step 2: 更新 main.py 从文件加载图标（当文件存在时）**

```python
icon_path = os.path.join(os.path.dirname(__file__), "resources", "app.ico")
if os.path.exists(icon_path):
    app_icon = QIcon(icon_path)
else:
    # fallback to programmatic icon
    pixmap = QPixmap(32, 32)
    pixmap.fill(QColor("#2d7ff9"))
    painter = QPainter(pixmap)
    painter.setPen(QColor("white"))
    font = QFont("Segoe UI", 18, QFont.Weight.Bold)
    painter.setFont(font)
    painter.drawText(pixmap.rect(), 0x0084, "T")
    painter.end()
    app_icon = QIcon(pixmap)
app.setWindowIcon(app_icon)
```

- [ ] **Step 3: 更新 build.spec 包含 icon**

```python
# 在 Analysis 的 datas 中加
datas=[('resources', 'resources')],
```

- [ ] **Step 4: Commit**

```bash
git add TestTap_py/resources/ TestTap_py/main.py TestTap_py/build.spec
git commit -m "feat: add application icon support with file-based fallback"
```

---

### Task 8: 构建验证

- [ ] **Step 1: 运行全部测试**

```bash
cd TestTap_py && python -m pytest tests/ -v
```
Expected: 全部通过（原有 28 个 + 新增测试）

- [ ] **Step 2: 重建 exe**

```bash
cd TestTap_py && pyinstaller build.spec --clean
```
Expected: 构建成功，`dist/TestTap.exe` 产出

- [ ] **Step 3: 最终 commit**

```bash
git add -A && git commit -m "feat: complete feature enhancements - sidebar tree, type-aware forms, environment tabs, protected types"
```
