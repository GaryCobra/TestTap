# Search / Type Tree / Chrome / Tray Lock Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implement 4 improvements: type filter tree replacing dropdown, search autocomplete dropdown, Chrome URL opening with settings dialog, tray menu fix with lock functionality.

**Architecture:** Add a `QTreeWidget` type filter panel below env tabs, overlay `QCompleter` on search input, create `SettingsDialog` for Chrome path config, fix tray `activated` signal handling. No schema changes needed.

**Tech Stack:** PyQt6, sqlite3, subprocess, winreg

---

### Task 1: Database — `search_entries_quick()` method

**Files:**
- Modify: `TestTap_py/app/database.py` (add new method after `search_entries`)

- [ ] **Add `search_entries_quick()` method**

After line 192, add:

```python
def search_entries_quick(self, keyword: str) -> list[tuple[Entry, str]]:
    with self._connect() as conn:
        kw = f"%{keyword}%"
        rows = conn.execute("""
            SELECT e.Id, e.EntryKey, e.Value, e.ResourceTypeId, e.Notes, e.Environment, e.CreatedAt, e.UpdatedAt,
                   rt.Name as TypeName
            FROM entries e
            JOIN resource_types rt ON e.ResourceTypeId = rt.Id
            WHERE e.EntryKey LIKE ?
            ORDER BY e.EntryKey
            LIMIT 8
        """, (kw,)).fetchall()
        result = []
        for r in rows:
            entry = Entry(id=r[0], entry_key=r[1], value=r[2], resource_type_id=r[3],
                           notes=r[4], environment=r[5] or DEFAULT_ENVIRONMENT, created_at=r[6], updated_at=r[7])
            result.append((entry, r[8]))
        return result
```

- [ ] **Commit**

```bash
git add TestTap_py/app/database.py
git commit -m "feat: add search_entries_quick for autocomplete"
```

---

### Task 2: Config — add `chrome_path` field

**Files:**
- Modify: `TestTap_py/app/config.py`

- [ ] **Read config.py to understand current structure**

Read the file first.

- [ ] **Add `chrome_path` field to `Config` class**

```python
@dataclass
class Config:
    window_width: int = 1024
    window_height: int = 768
    hotkey_modifiers: int = MOD_ALT
    hotkey_key: int = 0x5A  # VK_Z
    start_minimized: bool = False
    confirm_delete: bool = True
    chrome_path: str = ""
```

In `ConfigManager`, when loading/saving, ensure `chrome_path` is handled. The existing code uses `dataclasses.asdict` so `chrome_path` will automatically be included in save.

- [ ] **Load `chrome_path` from DB on startup in main.py**

In main.py, after `config = ConfigManager.load(CONFIG_PATH)`:
```python
stored_chrome = db.get_setting("chrome_path")
if stored_chrome:
    config.chrome_path = stored_chrome
```

- [ ] **Commit**

```bash
git add TestTap_py/app/config.py TestTap_py/main.py
git commit -m "feat: add chrome_path to config, load from db"
```

---

### Task 3: SettingsDialog — new file

**Files:**
- Create: `TestTap_py/ui/settings_dialog.py`
- Modify: `TestTap_py/main.py` (import and add to tray)

- [ ] **Create `SettingsDialog` class**

```python
import os
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QLineEdit, QPushButton, QFileDialog
)
from PyQt6.QtCore import Qt
from app.database import DatabaseHelper
from app.config import Config


class SettingsDialog(QDialog):
    def __init__(self, db: DatabaseHelper, config: Config, parent=None):
        super().__init__(parent)
        self.db = db
        self.config = config
        self._init_ui()

    def _init_ui(self):
        self.setWindowTitle("设置")
        self.setFixedSize(500, 160)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowType.WindowContextHelpButtonHint)

        layout = QVBoxLayout()
        layout.setSpacing(12)
        layout.setContentsMargins(20, 20, 20, 20)

        chrome_layout = QHBoxLayout()
        chrome_label = QLabel("Chrome 路径：")
        chrome_layout.addWidget(chrome_label)

        self._path_input = QLineEdit()
        self._path_input.setText(self.config.chrome_path)
        self._path_input.setPlaceholderText("留空则自动检测")
        chrome_layout.addWidget(self._path_input, 1)

        browse_btn = QPushButton("浏览...")
        browse_btn.clicked.connect(self._on_browse)
        chrome_layout.addWidget(browse_btn)

        layout.addLayout(chrome_layout)

        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        save_btn = QPushButton("保存")
        save_btn.setObjectName("primaryButton")
        save_btn.clicked.connect(self._on_save)
        btn_layout.addWidget(save_btn)

        cancel_btn = QPushButton("取消")
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(cancel_btn)

        layout.addLayout(btn_layout)
        self.setLayout(layout)

    def _on_browse(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "选择 Chrome 可执行文件", "",
            "Executable (*.exe);;All Files (*)"
        )
        if path:
            self._path_input.setText(path)

    def _on_save(self):
        path = self._path_input.text().strip()
        self.db.set_setting("chrome_path", path)
        self.config.chrome_path = path
        self.accept()
```

- [ ] **Commit**

```bash
git add TestTap_py/ui/settings_dialog.py
git commit -m "feat: add settings dialog for chrome path config"
```

---

### Task 4: MainWindow — type filter tree, search completer, chrome open, lock

**Files:**
- Modify: `TestTap_py/ui/main_window.py`

- [ ] **Read current file to confirm starting state**

- [ ] **Add imports at top**

```python
import subprocess
import winreg
```

Replace `import webbrowser` with `import webbrowser` (keep it as fallback, but also add the above).

- [ ] **Remove type filter QComboBox from toolbar**

Replace lines 62-65:
```python
        self._type_filter = QComboBox()
        self._type_filter.addItem("全部类型")
        self._type_filter.currentIndexChanged.connect(self._on_type_filter_changed)
        toolbar.addWidget(self._type_filter)
```

With nothing (remove the combo box from toolbar). Also adjust the signal for `_on_type_filter_changed`.

- [ ] **Add type filter tree below env tabs**

After line 83 (`right_layout.addWidget(self._env_tabs)`), add:
```python
        from PyQt6.QtWidgets import QTreeWidget, QTreeWidgetItem

        self._type_tree = QTreeWidget()
        self._type_tree.setObjectName("typeTree")
        self._type_tree.setHeaderHidden(True)
        self._type_tree.setIndentation(0)
        self._type_tree.setFixedHeight(100)
        self._type_tree.currentItemChanged.connect(self._on_type_tree_changed)
        right_layout.addWidget(self._type_tree)
```

- [ ] **Add `_load_type_tree()` method**

```python
    def _load_type_tree(self):
        self._type_tree.blockSignals(True)
        self._type_tree.clear()

        all_item = QTreeWidgetItem(["📋 全部类型"])
        all_item._type_id = None
        self._type_tree.addTopLevelItem(all_item)

        for rt in self.db.get_all_resource_types():
            item = QTreeWidgetItem([f"{self._type_icon(rt.name)} {rt.name}"])
            item._type_id = rt.id
            self._type_tree.addTopLevelItem(item)

        self._type_tree.blockSignals(False)

        # restore selection
        if self._current_type_filter_id is not None:
            for i in range(self._type_tree.topLevelItemCount()):
                item = self._type_tree.topLevelItem(i)
                if getattr(item, '_type_id', None) == self._current_type_filter_id:
                    self._type_tree.setCurrentItem(item)
                    return
        self._type_tree.setCurrentItem(self._type_tree.topLevelItem(0))

    def _type_icon(self, name: str) -> str:
        icons = {"账号": "👤", "地址": "🔗", "配置": "⚙", "密钥": "🔑"}
        return icons.get(name, "📝")

    def _on_type_tree_changed(self, current, previous):
        if current is None:
            return
        self._current_type_filter_id = getattr(current, '_type_id', None)
        self._refresh()
```

- [ ] **Set type tree height dynamically**

Replace `self._type_tree.setFixedHeight(100)` with a calculated height:
```python
        type_count = len(self.db.get_all_resource_types()) + 1  # +1 for "全部类型"
        self._type_tree.setFixedHeight(min(type_count * 32, 200))
```

- [ ] **Add search QCompleter**

After line 58-59 (`self._search_input = QLineEdit()` / `.textChanged.connect`), add:
```python
        from PyQt6.QtCore import QStringListModel
        from PyQt6.QtWidgets import QCompleter
        from PyQt6.QtGui import QStyledItemDelegate, QPainter, QPalette

        self._search_model = QStringListModel()
        self._search_completer = QCompleter()
        self._search_completer.setModel(self._search_model)
        self._search_completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self._search_completer.setMaxVisibleItems(8)
        self._search_completer.popup().setStyleSheet("font-size: 13px;")
        self._search_completer.activated.connect(self._on_search_completer_activated)
        self._search_input.setCompleter(self._search_completer)
```

Modify `_on_search_changed`:
```python
    def _on_search_changed(self, text: str):
        self._search_timer.stop()
        self._search_timer.start(300)
        if text.strip():
            results = self.db.search_entries_quick(text.strip())
            items = [f"{e.entry_key}  ·  {tname}  ·  {e.environment}" for e, tname in results]
            self._search_model.setStringList(items)
            self._search_completer_data = results
        else:
            self._search_model.setStringList([])
            self._search_completer_data = []
```

Add `__init__` field:
```python
        self._search_completer_data: list[tuple[Entry, str]] = []
```

Add completer activation handler:
```python
    def _on_search_completer_activated(self, text: str):
        for entry, tname in self._search_completer_data:
            needle = f"{entry.entry_key}  ·  {tname}  ·  {entry.environment}"
            if needle == text:
                idx = 0 if entry.environment == "测试" else 1
                self._env_tabs.setCurrentIndex(idx)
                break
```

- [ ] **Update `_init_ui` — add `_locked` field**

```python
        self._locked: bool = False
```

- [ ] **Update URL double-click logic**

Replace the URL opening in `_on_card_double_clicked` (lines 220-229):
```python
    def _on_card_double_clicked(self, entry: Entry, key: str, value: str):
        type_name = self._type_names.get(entry.resource_type_id, "")
        if type_name == "地址" and value:
            self._open_url(value)
        else:
            QApplication.clipboard().setText(value)
            self._flash_status(f"已复制: {value[:30]}...")

    def _open_url(self, url: str):
        chrome = self._get_chrome_path()
        if chrome:
            try:
                subprocess.Popen([chrome, url], shell=False)
                return
            except Exception:
                pass
        webbrowser.open(url)

    def _get_chrome_path(self) -> str | None:
        if self._config.chrome_path:
            return self._config.chrome_path
        try:
            key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\chrome.exe")
            path, _ = winreg.QueryValueEx(key, "")
            winreg.CloseKey(key)
            return path
        except Exception:
            pass
        return None
```

- [ ] **Add lock check in `show_and_focus_search()`**

```python
    def show_and_focus_search(self):
        if self._locked:
            from ui.auth_dialog import AuthDialog
            dlg = AuthDialog(self.db, self)
            if dlg.exec() != AuthDialog.DialogCode.Accepted:
                return
            self._locked = False
        self.show()
        self.activateWindow()
        self._search_input.setFocus()
        self._search_input.selectAll()
```

- [ ] **Update `_refresh()` to also refresh type tree**

Add `self._load_type_tree()` inside `_refresh()`:

```python
    def _refresh(self):
        self._load_type_tree()
        self._load_filters()
        # ... rest unchanged
```

- [ ] **Remove `_load_filters()` type combo population** (keep the method but clean up)

Since the type combo is gone, `_load_filters()` only needs to clear `_current_type_filter_id` and populate `_type_names` (still needed for card display), but not the combo box. Actually the combo is gone so remove the combo-related lines:

```python
    def _load_filters(self):
        self._type_names.clear()
        for rt in self.db.get_all_resource_types():
            self._type_names[rt.id] = rt.name
```

Remove the `QComboBox` import from the top.

- [ ] **Commit**

```bash
git add TestTap_py/ui/main_window.py
git commit -m "feat: type tree, search completer, chrome open, lock mechanism"
```

---

### Task 5: EntryCard — remove URL open logic from double-click

**Files:**
- Modify: `TestTap_py/ui/entry_card.py`

- [ ] **Simplify `mouseDoubleClickEvent`**

Replace lines 86-96:
```python
    def mouseDoubleClickEvent(self, event):
        super().mouseDoubleClickEvent(event)
        QApplication.clipboard().setText(self._decrypted_value)
        self.double_clicked.emit(self._entry, self._entry.entry_key, self._decrypted_value)
```

Remove the `webbrowser` import from the top of the file (it's only used in `mouseDoubleClickEvent`).

- [ ] **Commit**

```bash
git add TestTap_py/ui/entry_card.py
git commit -m "refactor: remove url open from entry card, delegate to main_window"
```

---

### Task 6: MainWindow — remove unused QComboBox import

**Files:**
- Modify: `TestTap_py/ui/main_window.py`

- [ ] **Remove `QComboBox` from imports**

Replace:
```python
    QLineEdit, QComboBox, QLabel, QPushButton,
```
With:
```python
    QLineEdit, QLabel, QPushButton,
```

- [ ] **Commit**

```bash
git add TestTap_py/ui/main_window.py
git commit -m "cleanup: remove unused QComboBox import"
```

---

### Task 7: Tray menu fix and lock integration

**Files:**
- Modify: `TestTap_py/ui/main_window.py` (`setup_tray` function)
- Modify: `TestTap_py/main.py`

- [ ] **Update `setup_tray` in main_window.py**

Replace the `activated` signal handling:
```python
    tray.activated.connect(
        lambda reason: (
            menu.exec(QCursor.pos())
            if reason == QSystemTrayIcon.ActivationReason.Context
            else window.show_and_focus_search()
            if reason == QSystemTrayIcon.ActivationReason.DoubleClick
            else None
        )
    )
```

With:
```python
    tray.activated.connect(
        lambda reason: (
            menu.exec(QCursor.pos())
            if reason in (QSystemTrayIcon.ActivationReason.Context,
                          QSystemTrayIcon.ActivationReason.Trigger)
            else window.show_and_focus_search()
            if reason == QSystemTrayIcon.ActivationReason.DoubleClick
            else None
        )
    )
```

Add "设置" menu item:
```python
    settings_action = QAction("设置")
    settings_action.triggered.connect(lambda: _open_settings())
    menu.addAction(settings_action)
```

Update function signature and body to accept the settings callback, and add after lock_action:
```python
    menu.addSeparator()
```

Actually, looking at the current structure, let me redesign `setup_tray` to accept the settings callback.

Change signature:
```python
def setup_tray(window: MainWindow, on_lock, on_exit, on_settings=None):
```

After the lock action is added:
```python
    menu.addAction(lock_action)

    menu.addSeparator()

    settings_action = QAction("设置")
    if on_settings:
        settings_action.triggered.connect(on_settings)
    menu.addAction(settings_action)

    menu.addSeparator()

    exit_action = QAction("退出")
    exit_action.triggered.connect(on_exit)
    menu.addAction(exit_action)
```

- [ ] **Update `on_lock` in main.py**

```python
    def on_lock():
        window._locked = True
        window.hide()
```

- [ ] **Add settings callback in main.py**

```python
    from ui.settings_dialog import SettingsDialog

    def on_settings():
        dlg = SettingsDialog(db, config, window)
        dlg.exec()

    tray = setup_tray(window, on_lock, on_exit, on_settings)
```

- [ ] **Commit**

```bash
git add TestTap_py/ui/main_window.py TestTap_py/main.py
git commit -m "fix: tray context menu, add settings, fix lock mechanism"
```

---

### Task 8: Spec commit

- [ ] **Commit the spec and plan docs**

```bash
git add docs/superpowers/specs/2026-05-25-search-type-tree-chrome-lock-design.md docs/superpowers/plans/2026-05-25-search-type-tree-chrome-lock.md
git commit -m "docs: spec and implementation plan for search/type-tree/chrome/lock"
```
