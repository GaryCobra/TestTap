# TestTap PyQt6 迁移实现方案

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 将 TestTap 从 .NET 8 WinForms 迁移到 PyQt6 + QSS，使用 Notion 风格 UI

**Architecture:** 三层架构 — `app/` 负责数据/加密/配置/热键，`ui/` 负责 PyQt6 界面组件，`resources/` 存放 QSS 和图标。`main.py` 组合所有组件并启动应用。

**Tech Stack:** PyQt6, SQLite (标准库), DPAPI (ctypes), PBKDF2 (hashlib), Win32 RegisterHotKey (ctypes), PyInstaller, pytest + pytest-qt

---

## 文件结构

```
TestTap_py/
├── main.py                       # 入口 + 启动流程
├── requirements.txt              # PyQt6, pyinstaller, pytest, pytest-qt
├── app/
│   ├── __init__.py
│   ├── models.py                 # Project, ResourceType, Entry dataclasses
│   ├── database.py               # SQLite CRUD (继承现有表结构)
│   ├── crypto.py                 # DPAPI 加解密 + PBKDF2 密码哈希
│   ├── config.py                 # Config dataclass + JSON 读写
│   └── hotkey.py                 # Win32 RegisterHotKey 封装
├── ui/
│   ├── __init__.py
│   ├── sidebar.py                # 项目列表侧栏 (QListWidget)
│   ├── entry_card.py             # 条目卡片 (QFrame)
│   ├── entry_panel.py            # 条目编辑面板 (QWidget)
│   ├── auth_dialog.py            # 启动密码验证 (QDialog)
│   ├── setup_dialog.py           # 首次设置密码 (QDialog)
│   ├── manage_types.py           # 资源类型管理 (QDialog)
│   └── main_window.py           # 主窗口 (QMainWindow)
├── resources/
│   ├── style.qss                 # Notion 风格 QSS
│   └── __init__.py
├── tests/
│   ├── __init__.py
│   ├── conftest.py               # pytest fixtures (临时数据库等)
│   ├── test_models.py
│   ├── test_database.py
│   ├── test_crypto.py
│   └── test_config.py
└── build.spec                    # PyInstaller 配置
```

---

### Task 1: 项目脚手架

**Files:**
- Create: `TestTap_py/requirements.txt`
- Create: `TestTap_py/app/__init__.py`
- Create: `TestTap_py/ui/__init__.py`
- Create: `TestTap_py/tests/__init__.py`
- Create: `TestTap_py/tests/conftest.py`
- Create: `TestTap_py/resources/__init__.py`

- [ ] **Step 1: 创建目录结构**

```bash
mkdir -p TestTap_py/app TestTap_py/ui TestTap_py/tests TestTap_py/resources/icons
```

- [ ] **Step 2: 创建 `requirements.txt`**

```
PyQt6==6.7.1
pyinstaller==6.10.0
pytest==8.3.4
pytest-qt==4.4.0
```

- [ ] **Step 3: 创建空 `__init__.py` 文件**

```bash
touch TestTap_py/app/__init__.py TestTap_py/ui/__init__.py TestTap_py/tests/__init__.py TestTap_py/resources/__init__.py
```

- [ ] **Step 4: 创建 `tests/conftest.py` — 提供临时数据库 fixture**

```python
import pytest
import tempfile
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from app.database import DatabaseHelper
from app.models import Project, ResourceType, Entry


@pytest.fixture
def db():
    """创建临时数据库，每个测试独立，自动清理。"""
    with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
        db_path = f.name
    db = DatabaseHelper(db_path)
    db.initialize()
    yield db
    os.unlink(db_path)
```

- [ ] **Step 5: 验证 pytest 可用**

Run: `cd TestTap_py && pip install -r requirements.txt && python -m pytest tests/ -v`
Expected: no tests collected (empty suite)

- [ ] **Step 6: Commit**

```bash
git add TestTap_py/
git commit -m "feat: scaffold PyQt6 project structure"
```

---

### Task 2: 数据模型 (models.py)

**Files:**
- Create: `TestTap_py/app/models.py`

- [ ] **Step 1: 创建 `app/models.py`**

```python
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class Project:
    id: int = 0
    name: str = ""
    description: str | None = None
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    sort_order: int = 0


@dataclass
class ResourceType:
    id: int = 0
    name: str = ""
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class Entry:
    id: int = 0
    entry_key: str = ""
    value: str = ""
    resource_type_id: int = 0
    notes: str | None = None
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class EntryProject:
    entry_id: int = 0
    project_id: int = 0
    sort_order: int = 0
```

- [ ] **Step 2: 创建 `tests/test_models.py`**

```python
from app.models import Project, ResourceType, Entry, EntryProject


def test_project_defaults():
    p = Project()
    assert p.id == 0
    assert p.name == ""
    assert p.description is None
    assert p.sort_order == 0
    assert p.created_at is not None


def test_project_with_values():
    p = Project(id=1, name="Test", description="Desc", sort_order=2)
    assert p.id == 1
    assert p.name == "Test"
    assert p.description == "Desc"
    assert p.sort_order == 2


def test_resource_type_defaults():
    rt = ResourceType()
    assert rt.id == 0
    assert rt.name == ""


def test_entry_defaults():
    e = Entry()
    assert e.id == 0
    assert e.entry_key == ""
    assert e.value == ""
    assert e.resource_type_id == 0
    assert e.notes is None


def test_entry_with_values():
    e = Entry(id=1, entry_key="key", value="val", resource_type_id=2, notes="note")
    assert e.entry_key == "key"
    assert e.value == "val"
    assert e.resource_type_id == 2
    assert e.notes == "note"


def test_entry_project():
    ep = EntryProject(entry_id=1, project_id=2, sort_order=3)
    assert ep.entry_id == 1
    assert ep.project_id == 2
    assert ep.sort_order == 3
```

- [ ] **Step 3: 运行测试验证通过**

Run: `cd TestTap_py && python -m pytest tests/test_models.py -v`
Expected: 6 passed

- [ ] **Step 4: Commit**

```bash
git add TestTap_py/app/models.py TestTap_py/tests/test_models.py
git commit -m "feat: add data models"
```

---

### Task 3: 加密模块 (crypto.py)

**Files:**
- Create: `TestTap_py/app/crypto.py`
- Create: `TestTap_py/tests/test_crypto.py`

- [ ] **Step 1: 创建 `tests/test_crypto.py` — 先写测试**

```python
from app.crypto import encrypt, decrypt, hash_password, verify_password


def test_encrypt_decrypt_roundtrip():
    original = "Hello World 123!@#"
    encrypted = encrypt(original)
    assert encrypted != original
    assert encrypted.count('=') > 0  # base64 特征
    decrypted = decrypt(encrypted)
    assert decrypted == original


def test_decrypt_invalid_data():
    result = decrypt("not-valid-base64!!!")
    assert result is None


def test_hash_and_verify():
    password = "MySecurePass123!"
    h, salt = hash_password(password)
    assert h is not None
    assert salt is not None
    assert verify_password(password, h, salt) is True


def test_wrong_password_fails():
    h, salt = hash_password("correct")
    assert verify_password("wrong", h, salt) is False
```

Run: `cd TestTap_py && python -m pytest tests/test_crypto.py -v`
Expected: FAIL (module not found)

- [ ] **Step 2: 运行测试验证失败**

```bash
cd TestTap_py && python -m pytest tests/test_crypto.py -v
```

Expected: ImportError — `from app.crypto import ...` fails

- [ ] **Step 3: 创建 `app/crypto.py`**

```python
import ctypes
import ctypes.wintypes
import base64
import hashlib
import os


# === DPAPI ===

CRYPTPROTECT_LOCAL_MACHINE = 0x00000004
CRYPTPROTECT_UI_FORBIDDEN = 0x00000001


def _crypt_protect(data: bytes) -> bytes:
    """调用 CryptProtectData (DPAPI) 加密。"""
    CRYPTPROTECTDATA = ctypes.windll.crypt32.CryptProtectData
    CRYPTPROTECTDATA.restype = ctypes.wintypes.BOOL
    CRYPTPROTECTDATA.argtypes = [
        ctypes.POINTER(ctypes.c_void_p),
        ctypes.c_wchar_p,
        ctypes.POINTER(ctypes.c_void_p),
        ctypes.c_void_p,
        ctypes.c_void_p,
        ctypes.wintypes.DWORD,
        ctypes.POINTER(ctypes.c_void_p),
    ]

    class DATA_BLOB(ctypes.Structure):
        _fields_ = [("cbData", ctypes.wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_byte))]

    data_in = DATA_BLOB(len(data), ctypes.cast(data, ctypes.POINTER(ctypes.c_byte)))
    data_out = DATA_BLOB()

    if not CRYPTPROTECTDATA(
        ctypes.byref(data_in), None, None, None, None,
        CRYPTPROTECT_UI_FORBIDDEN, ctypes.byref(data_out)
    ):
        raise ctypes.WinError()

    result = ctypes.string_at(data_out.pbData, data_out.cbData)
    ctypes.windll.kernel32.LocalFree(data_out.pbData)
    return result


def _crypt_unprotect(data: bytes) -> bytes:
    """调用 CryptUnprotectData (DPAPI) 解密。"""
    CRYPTUNPROTECTDATA = ctypes.windll.crypt32.CryptUnprotectData
    CRYPTUNPROTECTDATA.restype = ctypes.wintypes.BOOL
    CRYPTUNPROTECTDATA.argtypes = [
        ctypes.POINTER(ctypes.c_void_p),
        ctypes.POINTER(ctypes.c_wchar_p),
        ctypes.POINTER(ctypes.c_void_p),
        ctypes.c_void_p,
        ctypes.c_void_p,
        ctypes.wintypes.DWORD,
        ctypes.POINTER(ctypes.c_void_p),
    ]

    class DATA_BLOB(ctypes.Structure):
        _fields_ = [("cbData", ctypes.wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_byte))]

    data_in = DATA_BLOB(len(data), ctypes.cast(data, ctypes.POINTER(ctypes.c_byte)))
    data_out = DATA_BLOB()

    if not CRYPTUNPROTECTDATA(
        ctypes.byref(data_in), None, None, None, None, 0, ctypes.byref(data_out)
    ):
        return None

    result = ctypes.string_at(data_out.pbData, data_out.cbData)
    ctypes.windll.kernel32.LocalFree(data_out.pbData)
    return result


def encrypt(plain_text: str) -> str:
    """加密字符串 → base64。"""
    encrypted = _crypt_protect(plain_text.encode('utf-16-le'))
    return base64.b64encode(encrypted).decode()


def decrypt(encrypted_b64: str) -> str | None:
    """解密 base64 → 原文。失败返回 None。"""
    try:
        encrypted = base64.b64decode(encrypted_b64)
        decrypted = _crypt_unprotect(encrypted)
        if decrypted is None:
            return None
        return decrypted.decode('utf-16-le')
    except Exception:
        return None


# === PBKDF2 Password Hashing ===

ITERATIONS = 100_000
HASH_SIZE = 32
SALT_SIZE = 16


def hash_password(password: str) -> tuple[str, str]:
    """对密码做 PBKDF2+SHA256 哈希，返回 (hash_b64, salt_b64)。"""
    salt = os.urandom(SALT_SIZE)
    h = hashlib.pbkdf2_hmac('sha256', password.encode(), salt, ITERATIONS, dklen=HASH_SIZE)
    return base64.b64encode(h).decode(), base64.b64encode(salt).decode()


def verify_password(password: str, stored_hash: str, stored_salt: str) -> bool:
    """验证密码是否匹配存储的哈希。"""
    salt = base64.b64decode(stored_salt)
    h = hashlib.pbkdf2_hmac('sha256', password.encode(), salt, ITERATIONS, dklen=HASH_SIZE)
    return base64.b64encode(h).decode() == stored_hash
```

- [ ] **Step 4: 运行测试验证通过**

Run: `cd TestTap_py && python -m pytest tests/test_crypto.py -v`
Expected: 5 passed

- [ ] **Step 5: Commit**

```bash
git add TestTap_py/app/crypto.py TestTap_py/tests/test_crypto.py
git commit -m "feat: add DPAPI encryption and PBKDF2 password hashing"
```

---

### Task 4: 配置模块 (config.py)

**Files:**
- Create: `TestTap_py/app/config.py`
- Create: `TestTap_py/tests/test_config.py`

- [ ] **Step 1: 创建 `tests/test_config.py`**

```python
import json
import tempfile
import os
from app.config import Config, ConfigManager


def test_config_defaults():
    c = Config()
    assert c.hotkey_modifiers == "Control|Shift"
    assert c.hotkey_key == "T"
    assert c.start_minimized is True
    assert c.confirm_delete is True
    assert c.window_width == 900
    assert c.window_height == 600


def test_config_custom_values():
    c = Config(hotkey_modifiers="Alt", hotkey_key="P",
               start_minimized=False, confirm_delete=False,
               window_width=800, window_height=400)
    assert c.hotkey_modifiers == "Alt"


def test_load_save_roundtrip():
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        path = f.name
    try:
        c = Config(hotkey_key="A")
        ConfigManager.save(path, c)
        loaded = ConfigManager.load(path)
        assert loaded.hotkey_key == "A"
    finally:
        os.unlink(path)


def test_load_nonexistent_file_returns_default():
    c = ConfigManager.load("/nonexistent/path/config.json")
    assert isinstance(c, Config)
    assert c.hotkey_key == "T"


def test_save_creates_directory():
    with tempfile.TemporaryDirectory() as tmpdir:
        path = os.path.join(tmpdir, "subdir", "config.json")
        c = Config(confirm_delete=False)
        ConfigManager.save(path, c)
        assert os.path.exists(path)
        loaded = ConfigManager.load(path)
        assert loaded.confirm_delete is False
```

- [ ] **Step 2: 运行测试验证失败**

Run: `cd TestTap_py && python -m pytest tests/test_config.py -v`
Expected: ImportError

- [ ] **Step 3: 创建 `app/config.py`**

```python
from dataclasses import dataclass, field
import json
import os


@dataclass
class Config:
    hotkey_modifiers: str = "Control|Shift"
    hotkey_key: str = "T"
    start_minimized: bool = True
    confirm_delete: bool = True
    window_width: int = 900
    window_height: int = 600


DEFAULT_CONFIG_TEMPLATE = """{
  "HotkeyModifiers": "Control|Shift",
  "HotkeyKey": "T",
  "StartMinimized": true,
  "ConfirmDelete": true,
  "WindowWidth": 900,
  "WindowHeight": 600
}
"""


class ConfigManager:
    KEY_MAP = {
        "HotkeyModifiers": "hotkey_modifiers",
        "HotkeyKey": "hotkey_key",
        "StartMinimized": "start_minimized",
        "ConfirmDelete": "confirm_delete",
        "WindowWidth": "window_width",
        "WindowHeight": "window_height",
    }

    REVERSE_KEY_MAP = {v: k for k, v in KEY_MAP.items()}

    @staticmethod
    def load(path: str) -> Config:
        try:
            if os.path.exists(path):
                with open(path, 'r', encoding='utf-8') as f:
                    raw = json.load(f)
                kwargs = {}
                for json_key, attr_key in ConfigManager.KEY_MAP.items():
                    if json_key in raw:
                        kwargs[attr_key] = raw[json_key]
                return Config(**kwargs)
        except Exception:
            pass
        ConfigManager._ensure_default(path)
        return Config()

    @staticmethod
    def save(path: str, config: Config):
        raw = {}
        for attr_key, json_key in ConfigManager.REVERSE_KEY_MAP.items():
            raw[json_key] = getattr(config, attr_key)
        dir_path = os.path.dirname(path)
        if dir_path and not os.path.exists(dir_path):
            os.makedirs(dir_path)
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(raw, f, indent=2, ensure_ascii=False)

    @staticmethod
    def _ensure_default(path: str):
        if os.path.exists(path):
            return
        dir_path = os.path.dirname(path)
        if dir_path and not os.path.exists(dir_path):
            os.makedirs(dir_path)
        with open(path, 'w', encoding='utf-8') as f:
            f.write(DEFAULT_CONFIG_TEMPLATE)
```

- [ ] **Step 4: 运行测试验证通过**

Run: `cd TestTap_py && python -m pytest tests/test_config.py -v`
Expected: 5 passed

- [ ] **Step 5: Commit**

```bash
git add TestTap_py/app/config.py TestTap_py/tests/test_config.py
git commit -m "feat: add config module with JSON read/write"
```

---

### Task 5: 数据库层 (database.py)

**Files:**
- Create: `TestTap_py/app/database.py`
- Create: `TestTap_py/tests/test_database.py`

- [ ] **Step 1: 创建 `tests/test_database.py`**

```python
from app.database import DatabaseHelper
from app.models import Project, ResourceType, Entry


def test_initialize_creates_tables(db):
    """初始化后应有默认资源类型。"""
    types = db.get_all_resource_types()
    assert len(types) >= 3  # 账号、地址、配置


def test_insert_and_get_project(db):
    p = Project(name="TestProject", description="A test project")
    pid = db.insert_project(p)
    assert pid > 0
    got = db.get_project_by_id(pid)
    assert got is not None
    assert got.name == "TestProject"
    assert got.description == "A test project"


def test_get_all_projects(db):
    db.insert_project(Project(name="A"))
    db.insert_project(Project(name="B"))
    projects = db.get_all_projects()
    assert len(projects) >= 2


def test_update_project(db):
    pid = db.insert_project(Project(name="Old"))
    db.update_project(Project(id=pid, name="New", sort_order=1))
    got = db.get_project_by_id(pid)
    assert got.name == "New"


def test_delete_project(db):
    pid = db.insert_project(Project(name="DeleteMe"))
    assert db.delete_project(pid) is True
    assert db.get_project_by_id(pid) is None


def test_resource_type_crud(db):
    rtid = db.insert_resource_type("测试类型")
    assert rtid > 0
    types = db.get_all_resource_types()
    assert any(t.name == "测试类型" for t in types)
    db.delete_resource_type(rtid)
    types = db.get_all_resource_types()
    assert not any(t.id == rtid for t in types)


def test_insert_and_get_entry(db):
    rtid = db.get_all_resource_types()[0].id
    eid = db.insert_entry(Entry(entry_key="mykey", value="myval", resource_type_id=rtid))
    assert eid > 0
    got = db.get_entry_by_id(eid)
    assert got is not None
    assert got.entry_key == "mykey"
    assert got.value == "myval"


def test_update_entry(db):
    rtid = db.get_all_resource_types()[0].id
    eid = db.insert_entry(Entry(entry_key="old", value="oldval", resource_type_id=rtid))
    db.update_entry(Entry(id=eid, entry_key="new", value="newval", resource_type_id=rtid))
    got = db.get_entry_by_id(eid)
    assert got.entry_key == "new"
    assert got.value == "newval"


def test_delete_entry(db):
    rtid = db.get_all_resource_types()[0].id
    eid = db.insert_entry(Entry(entry_key="del", value="del", resource_type_id=rtid))
    assert db.delete_entry(eid) is True
    assert db.get_entry_by_id(eid) is None


def test_entry_project_association(db):
    rtid = db.get_all_resource_types()[0].id
    pid = db.insert_project(Project(name="Proj"))
    eid = db.insert_entry(Entry(entry_key="k", value="v", resource_type_id=rtid))
    db.set_entry_projects(eid, [pid])
    pids = db.get_project_ids_for_entry(eid)
    assert pid in pids


def test_get_entries_by_project(db):
    rtid = db.get_all_resource_types()[0].id
    pid = db.insert_project(Project(name="Proj"))
    eid1 = db.insert_entry(Entry(entry_key="a", value="1", resource_type_id=rtid))
    eid2 = db.insert_entry(Entry(entry_key="b", value="2", resource_type_id=rtid))
    db.set_entry_projects(eid1, [pid])
    db.set_entry_projects(eid2, [pid])
    entries = db.get_entries_by_project(pid)
    assert len(entries) == 2


def test_search_entries(db):
    rtid = db.get_all_resource_types()[0].id
    db.insert_entry(Entry(entry_key="findme", value="val", resource_type_id=rtid))
    db.insert_entry(Entry(entry_key="other", value="val", resource_type_id=rtid))
    results = db.search_entries("find")
    assert len(results) == 1
    assert results[0].entry_key == "findme"


def test_settings(db):
    db.set_setting("key1", "value1")
    assert db.get_setting("key1") == "value1"
    db.set_setting("key1", "value2")
    assert db.get_setting("key1") == "value2"
    assert db.get_setting("nonexistent") is None
```

- [ ] **Step 2: 运行测试验证失败**

Run: `cd TestTap_py && python -m pytest tests/test_database.py -v`
Expected: ImportError

- [ ] **Step 3: 创建 `app/database.py`**

```python
import sqlite3
from app.models import Project, ResourceType, Entry
from typing import Optional


class DatabaseHelper:
    def __init__(self, db_path: str):
        self._db_path = db_path

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self._db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def initialize(self):
        """创建表结构并插入默认资源类型。"""
        with self._connect() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS projects (
                    Id          INTEGER PRIMARY KEY AUTOINCREMENT,
                    Name        TEXT NOT NULL UNIQUE,
                    Description TEXT,
                    CreatedAt   TEXT NOT NULL,
                    SortOrder   INTEGER NOT NULL DEFAULT 0
                );
                CREATE TABLE IF NOT EXISTS resource_types (
                    Id          INTEGER PRIMARY KEY AUTOINCREMENT,
                    Name        TEXT NOT NULL UNIQUE,
                    CreatedAt   TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS entries (
                    Id              INTEGER PRIMARY KEY AUTOINCREMENT,
                    EntryKey        TEXT NOT NULL,
                    Value           TEXT NOT NULL,
                    ResourceTypeId  INTEGER NOT NULL REFERENCES resource_types(Id),
                    Notes           TEXT,
                    CreatedAt       TEXT NOT NULL,
                    UpdatedAt       TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS entry_projects (
                    EntryId     INTEGER NOT NULL REFERENCES entries(Id) ON DELETE CASCADE,
                    ProjectId   INTEGER NOT NULL REFERENCES projects(Id) ON DELETE CASCADE,
                    SortOrder   INTEGER NOT NULL DEFAULT 0,
                    PRIMARY KEY (EntryId, ProjectId)
                );
                CREATE TABLE IF NOT EXISTS settings (
                    Key     TEXT PRIMARY KEY,
                    Value   TEXT
                );
            """)
            for name in ("账号", "地址", "配置"):
                row = conn.execute(
                    "SELECT COUNT(*) FROM resource_types WHERE Name = ?", (name,)
                ).fetchone()
                if row[0] == 0:
                    from datetime import datetime
                    conn.execute(
                        "INSERT INTO resource_types (Name, CreatedAt) VALUES (?, ?)",
                        (name, datetime.now().isoformat())
                    )

    # === Projects ===

    def get_all_projects(self) -> list[Project]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT Id, Name, Description, CreatedAt, SortOrder FROM projects ORDER BY SortOrder, Name"
            ).fetchall()
            return [Project(id=r[0], name=r[1], description=r[2], created_at=r[3], sort_order=r[4]) for r in rows]

    def get_project_by_id(self, pid: int) -> Optional[Project]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT Id, Name, Description, CreatedAt, SortOrder FROM projects WHERE Id = ?", (pid,)
            ).fetchone()
            if row is None:
                return None
            return Project(id=row[0], name=row[1], description=row[2], created_at=row[3], sort_order=row[4])

    def insert_project(self, project: Project) -> int:
        with self._connect() as conn:
            from datetime import datetime
            cur = conn.execute(
                "INSERT INTO projects (Name, Description, CreatedAt, SortOrder) VALUES (?, ?, ?, ?)",
                (project.name, project.description, datetime.now().isoformat(), project.sort_order)
            )
            return cur.lastrowid

    def update_project(self, project: Project) -> bool:
        with self._connect() as conn:
            cur = conn.execute(
                "UPDATE projects SET Name = ?, Description = ?, SortOrder = ? WHERE Id = ?",
                (project.name, project.description, project.sort_order, project.id)
            )
            return cur.rowcount > 0

    def delete_project(self, pid: int) -> bool:
        with self._connect() as conn:
            conn.execute("DELETE FROM entry_projects WHERE ProjectId = ?", (pid,))
            cur = conn.execute("DELETE FROM projects WHERE Id = ?", (pid,))
            return cur.rowcount > 0

    # === Resource Types ===

    def get_all_resource_types(self) -> list[ResourceType]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT Id, Name, CreatedAt FROM resource_types ORDER BY Id"
            ).fetchall()
            return [ResourceType(id=r[0], name=r[1], created_at=r[2]) for r in rows]

    def insert_resource_type(self, name: str) -> int:
        with self._connect() as conn:
            from datetime import datetime
            cur = conn.execute(
                "INSERT INTO resource_types (Name, CreatedAt) VALUES (?, ?)",
                (name, datetime.now().isoformat())
            )
            return cur.lastrowid

    def delete_resource_type(self, rtid: int) -> bool:
        with self._connect() as conn:
            conn.execute("DELETE FROM entry_projects WHERE EntryId IN (SELECT Id FROM entries WHERE ResourceTypeId = ?)", (rtid,))
            conn.execute("DELETE FROM entries WHERE ResourceTypeId = ?", (rtid,))
            cur = conn.execute("DELETE FROM resource_types WHERE Id = ?", (rtid,))
            return cur.rowcount > 0

    # === Entries ===

    def get_entry_by_id(self, eid: int) -> Optional[Entry]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT Id, EntryKey, Value, ResourceTypeId, Notes, CreatedAt, UpdatedAt FROM entries WHERE Id = ?",
                (eid,)
            ).fetchone()
            if row is None:
                return None
            return Entry(id=row[0], entry_key=row[1], value=row[2], resource_type_id=row[3],
                         notes=row[4], created_at=row[5], updated_at=row[6])

    def get_entries_by_project(self, pid: int) -> list[Entry]:
        with self._connect() as conn:
            rows = conn.execute("""
                SELECT e.Id, e.EntryKey, e.Value, e.ResourceTypeId, e.Notes, e.CreatedAt, e.UpdatedAt
                FROM entries e
                JOIN entry_projects ep ON e.Id = ep.EntryId
                WHERE ep.ProjectId = ?
                ORDER BY ep.SortOrder, e.EntryKey
            """, (pid,)).fetchall()
            return [Entry(id=r[0], entry_key=r[1], value=r[2], resource_type_id=r[3],
                          notes=r[4], created_at=r[5], updated_at=r[6]) for r in rows]

    def search_entries(self, keyword: str, project_id: Optional[int] = None) -> list[Entry]:
        with self._connect() as conn:
            sql = """
                SELECT DISTINCT e.Id, e.EntryKey, e.Value, e.ResourceTypeId, e.Notes, e.CreatedAt, e.UpdatedAt
                FROM entries e
            """
            params: list = []
            if project_id is not None:
                sql += " JOIN entry_projects ep ON e.Id = ep.EntryId AND ep.ProjectId = ?"
                params.append(project_id)
            sql += " WHERE e.EntryKey LIKE ? OR e.Notes LIKE ? ORDER BY e.EntryKey"
            kw = f"%{keyword}%"
            params.extend([kw, kw])
            rows = conn.execute(sql, params).fetchall()
            return [Entry(id=r[0], entry_key=r[1], value=r[2], resource_type_id=r[3],
                          notes=r[4], created_at=r[5], updated_at=r[6]) for r in rows]

    def insert_entry(self, entry: Entry) -> int:
        with self._connect() as conn:
            from datetime import datetime
            now = datetime.now().isoformat()
            cur = conn.execute(
                "INSERT INTO entries (EntryKey, Value, ResourceTypeId, Notes, CreatedAt, UpdatedAt) VALUES (?, ?, ?, ?, ?, ?)",
                (entry.entry_key, entry.value, entry.resource_type_id, entry.notes, now, now)
            )
            return cur.lastrowid

    def update_entry(self, entry: Entry) -> bool:
        with self._connect() as conn:
            from datetime import datetime
            cur = conn.execute(
                "UPDATE entries SET EntryKey = ?, Value = ?, ResourceTypeId = ?, Notes = ?, UpdatedAt = ? WHERE Id = ?",
                (entry.entry_key, entry.value, entry.resource_type_id, entry.notes, datetime.now().isoformat(), entry.id)
            )
            return cur.rowcount > 0

    def delete_entry(self, eid: int) -> bool:
        with self._connect() as conn:
            conn.execute("DELETE FROM entry_projects WHERE EntryId = ?", (eid,))
            cur = conn.execute("DELETE FROM entries WHERE Id = ?", (eid,))
            return cur.rowcount > 0

    # === Entry-Project Association ===

    def get_project_ids_for_entry(self, eid: int) -> list[int]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT ProjectId FROM entry_projects WHERE EntryId = ? ORDER BY SortOrder", (eid,)
            ).fetchall()
            return [r[0] for r in rows]

    def set_entry_projects(self, eid: int, project_ids: list[int]):
        with self._connect() as conn:
            conn.execute("DELETE FROM entry_projects WHERE EntryId = ?", (eid,))
            for i, pid in enumerate(project_ids):
                conn.execute(
                    "INSERT INTO entry_projects (EntryId, ProjectId, SortOrder) VALUES (?, ?, ?)",
                    (eid, pid, i)
                )

    # === Settings ===

    def get_setting(self, key: str) -> Optional[str]:
        with self._connect() as conn:
            row = conn.execute("SELECT Value FROM settings WHERE Key = ?", (key,)).fetchone()
            return row[0] if row else None

    def set_setting(self, key: str, value: str):
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO settings (Key, Value) VALUES (?, ?) ON CONFLICT(Key) DO UPDATE SET Value = ?",
                (key, value, value)
            )
```

- [ ] **Step 4: 运行测试验证通过**

Run: `cd TestTap_py && python -m pytest tests/test_database.py -v`
Expected: 14 passed

- [ ] **Step 5: Commit**

```bash
git add TestTap_py/app/database.py TestTap_py/tests/test_database.py
git commit -m "feat: add SQLite database layer"
```

---

### Task 6: 全局热键模块 (hotkey.py)

**Files:**
- Create: `TestTap_py/app/hotkey.py`

- [ ] **Step 1: 创建 `app/hotkey.py`**

```python
import ctypes
import ctypes.wintypes
from ctypes import wintypes

# Win32 API 常量
WM_HOTKEY = 0x0312
MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
MOD_WIN = 0x0008

HOTKEY_ID = 1

_RegisterHotKey = ctypes.windll.user32.RegisterHotKey
_RegisterHotKey.restype = wintypes.BOOL
_RegisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT]

_UnregisterHotKey = ctypes.windll.user32.UnregisterHotKey
_UnregisterHotKey.restype = wintypes.BOOL
_UnregisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int]

_MODIFIER_MAP = {
    "alt": MOD_ALT,
    "control": MOD_CONTROL,
    "shift": MOD_SHIFT,
    "windows": MOD_WIN,
}


def parse_modifiers(modifiers_str: str) -> int:
    """解析 "Control|Shift" 格式的修饰键字符串为 Win32 flag。"""
    result = 0
    for part in modifiers_str.split("|"):
        mod = _MODIFIER_MAP.get(part.strip().lower())
        if mod is not None:
            result |= mod
    return result


def parse_key(key_str: str) -> int:
    """返回虚拟键码 (ord for A-Z, F1-F12 = 0x70-0x7B)。"""
    upper = key_str.strip().upper()
    if len(upper) == 1 and 'A' <= upper <= 'Z':
        return ord(upper)
    if upper.startswith('F') and 1 <= int(upper[1:]) <= 12:
        return 0x70 + int(upper[1:]) - 1
    return 0


def register(handle: int, modifiers: str, key: str) -> bool:
    """注册全局热键。"""
    mod = parse_modifiers(modifiers)
    vk = parse_key(key)
    return bool(_RegisterHotKey(handle, HOTKEY_ID, mod, vk))


def unregister(handle: int) -> bool:
    """注销全局热键。"""
    return bool(_UnregisterHotKey(handle, HOTKEY_ID))
```

- [ ] **Step 2: Commit**

```bash
git add TestTap_py/app/hotkey.py
git commit -m "feat: add Win32 global hotkey wrapper"
```

---

### Task 7: 认证对话框 (auth_dialog.py, setup_dialog.py)

**Files:**
- Create: `TestTap_py/ui/auth_dialog.py`
- Create: `TestTap_py/ui/setup_dialog.py`

- [ ] **Step 1: 创建 `ui/auth_dialog.py`**

```python
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QLineEdit, QPushButton, QMessageBox
)
from PyQt6.QtCore import Qt
from app.database import DatabaseHelper
from app.crypto import verify_password


class AuthDialog(QDialog):
    def __init__(self, db: DatabaseHelper, parent=None):
        super().__init__(parent)
        self.db = db
        self._failed_attempts = 0
        self._init_ui()

    def _init_ui(self):
        self.setWindowTitle("TestTap - 验证")
        self.setFixedSize(360, 200)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowType.WindowContextHelpButtonHint)

        layout = QVBoxLayout()
        layout.setSpacing(12)
        layout.setContentsMargins(24, 24, 24, 24)

        title = QLabel("请输入应用密码")
        title.setObjectName("dialogTitle")
        layout.addWidget(title)

        self._error_label = QLabel("")
        self._error_label.setObjectName("errorLabel")
        self._error_label.setVisible(False)
        layout.addWidget(self._error_label)

        self._password_input = QLineEdit()
        self._password_input.setPlaceholderText("密码")
        self._password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self._password_input.returnPressed.connect(self._on_ok)
        layout.addWidget(self._password_input)

        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        self._ok_btn = QPushButton("确定")
        self._ok_btn.setObjectName("primaryButton")
        self._ok_btn.clicked.connect(self._on_ok)
        btn_layout.addWidget(self._ok_btn)
        layout.addLayout(btn_layout)

        self.setLayout(layout)
        self._password_input.setFocus()

    def _on_ok(self):
        stored_hash = self.db.get_setting("password_hash")
        stored_salt = self.db.get_setting("password_salt")

        if stored_hash is None or stored_salt is None:
            self.accept()
            return

        if verify_password(self._password_input.text(), stored_hash, stored_salt):
            self.db.set_setting("failed_attempts", "0")
            self.accept()
        else:
            self._failed_attempts += 1
            self.db.set_setting("failed_attempts", str(self._failed_attempts))
            self._error_label.setText("密码错误")
            self._error_label.setVisible(True)
            self._password_input.clear()
            self._password_input.setFocus()
```

- [ ] **Step 2: 创建 `ui/setup_dialog.py`**

```python
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QLineEdit, QPushButton, QMessageBox
)
from PyQt6.QtCore import Qt
from app.database import DatabaseHelper
from app.crypto import hash_password


class SetupDialog(QDialog):
    def __init__(self, db: DatabaseHelper, parent=None):
        super().__init__(parent)
        self.db = db
        self._init_ui()

    def _init_ui(self):
        self.setWindowTitle("TestTap - 设置密码")
        self.setFixedSize(400, 280)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowType.WindowContextHelpButtonHint)

        layout = QVBoxLayout()
        layout.setSpacing(10)
        layout.setContentsMargins(24, 24, 24, 24)

        title = QLabel("首次使用，请设置应用密码")
        title.setObjectName("dialogTitle")
        layout.addWidget(title)

        layout.addWidget(QLabel("新密码（至少6位）："))
        self._pw_input = QLineEdit()
        self._pw_input.setEchoMode(QLineEdit.EchoMode.Password)
        layout.addWidget(self._pw_input)

        layout.addWidget(QLabel("确认密码："))
        self._confirm_input = QLineEdit()
        self._confirm_input.setEchoMode(QLineEdit.EchoMode.Password)
        layout.addWidget(self._confirm_input)

        self._strength_label = QLabel("强度：弱")
        self._strength_label.setObjectName("strengthLabel")
        layout.addWidget(self._strength_label)

        self._pw_input.textChanged.connect(self._update_strength)

        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        self._cancel_btn = QPushButton("退出")
        self._cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(self._cancel_btn)
        self._ok_btn = QPushButton("确定")
        self._ok_btn.setObjectName("primaryButton")
        self._ok_btn.clicked.connect(self._on_ok)
        btn_layout.addWidget(self._ok_btn)
        layout.addLayout(btn_layout)

        self.setLayout(layout)

    def _update_strength(self):
        pw = self._pw_input.text()
        if len(pw) < 6:
            self._strength_label.setText("强度：弱")
        elif len(pw) >= 8 and any(c.isupper() for c in pw) and any(c.islower() for c in pw) \
                and any(c.isdigit() for c in pw) and any(not c.isalnum() for c in pw):
            self._strength_label.setText("强度：强")
        elif len(pw) >= 6 and any(c.isalpha() for c in pw) and any(c.isdigit() for c in pw):
            self._strength_label.setText("强度：中")
        else:
            self._strength_label.setText("强度：弱")

    def _on_ok(self):
        pw = self._pw_input.text()
        if len(pw) < 6:
            QMessageBox.warning(self, "密码太弱", "密码长度至少6位。")
            return
        if pw != self._confirm_input.text():
            QMessageBox.warning(self, "密码不匹配", "两次密码输入不一致。")
            return

        h, salt = hash_password(pw)
        self.db.set_setting("password_hash", h)
        self.db.set_setting("password_salt", salt)
        self.db.set_setting("failed_attempts", "0")
        self.accept()
```

- [ ] **Step 3: Commit**

```bash
git add TestTap_py/ui/auth_dialog.py TestTap_py/ui/setup_dialog.py
git commit -m "feat: add auth and setup dialogs"
```

---

### Task 8: 侧栏组件 (sidebar.py)

**Files:**
- Create: `TestTap_py/ui/sidebar.py`

- [ ] **Step 1: 创建 `ui/sidebar.py`**

```python
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QListWidget, QListWidgetItem,
    QPushButton, QInputDialog, QMessageBox
)
from PyQt6.QtCore import pyqtSignal, Qt
from app.database import DatabaseHelper
from app.models import Project


class Sidebar(QWidget):
    project_selected = pyqtSignal(object)  # None 或 Project
    project_added = pyqtSignal()
    project_deleted = pyqtSignal()

    def __init__(self, db: DatabaseHelper, parent=None):
        super().__init__(parent)
        self.db = db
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
        self._list.currentRowChanged.connect(self._on_selection_changed)
        layout.addWidget(self._list)

        add_btn = QPushButton("+ 新建项目")
        add_btn.setObjectName("addProjectButton")
        add_btn.clicked.connect(self._on_add_project)
        layout.addWidget(add_btn)

        self.setLayout(layout)

    def refresh(self):
        current_id = None
        if self._list.currentItem() and self._list.currentItem().data(Qt.ItemDataRole.UserRole):
            current_id = self._list.currentItem().data(Qt.ItemDataRole.UserRole)

        self._list.blockSignals(True)
        self._list.clear()

        # "全部" 选项
        item = QListWidgetItem("📁 全部")
        item.setData(Qt.ItemDataRole.UserRole, None)
        self._list.addItem(item)

        for project in self.db.get_all_projects():
            item = QListWidgetItem(f"📁 {project.name}")
            item.setData(Qt.ItemDataRole.UserRole, project.id)
            self._list.addItem(item)

        self._list.blockSignals(False)

        if current_id is not None:
            for i in range(self._list.count()):
                if self._list.item(i).data(Qt.ItemDataRole.UserRole) == current_id:
                    self._list.setCurrentRow(i)
                    return
        self._list.setCurrentRow(0)

    def _on_selection_changed(self, row: int):
        if row < 0:
            return
        item = self._list.item(row)
        project_id = item.data(Qt.ItemDataRole.UserRole)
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
        item = self._list.currentItem()
        if item:
            return item.data(Qt.ItemDataRole.UserRole)
        return None
```

- [ ] **Step 2: Commit**

```bash
git add TestTap_py/ui/sidebar.py
git commit -m "feat: add sidebar component"
```

---

### Task 9: 条目卡片 (entry_card.py)

**Files:**
- Create: `TestTap_py/ui/entry_card.py`

- [ ] **Step 1: 创建 `ui/entry_card.py`**

```python
from PyQt6.QtWidgets import QFrame, QVBoxLayout, QHBoxLayout, QLabel
from PyQt6.QtCore import pyqtSignal, Qt
from app.models import Entry


_TYPE_ICONS = {
    "账号": "👤",
    "地址": "🔗",
    "配置": "⚙",
    "密钥": "🔑",
}

_TYPE_COLORS = {
    "地址": "#4a90d9",
    "配置": "#34a853",
}


class EntryCard(QFrame):
    clicked = pyqtSignal(object, str, str)     # Entry, key, value
    double_clicked = pyqtSignal(object, str, str)

    def __init__(self, entry: Entry, decrypted_value: str, type_name: str, project_names: list[str], parent=None):
        super().__init__(parent)
        self._entry = entry
        self._entry_key = entry.entry_key
        self._decrypted_value = decrypted_value
        self._type_name = type_name
        self._init_ui()

    def _init_ui(self):
        self.setObjectName("entryCard")
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        layout = QVBoxLayout()
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(4)

        # 第一行: 图标 + 标识名
        top = QHBoxLayout()
        top.setSpacing(6)
        icon = _TYPE_ICONS.get(self._type_name, "📝")
        icon_label = QLabel(icon)
        icon_label.setObjectName("cardIcon")
        top.addWidget(icon_label)

        key_label = QLabel(self._entry_key)
        key_label.setObjectName("cardKey")
        top.addWidget(key_label, 1)
        layout.addLayout(top)

        # 第二行: 值 (明文)
        value_label = QLabel(self._decrypted_value)
        value_label.setObjectName("cardValue")
        color = _TYPE_COLORS.get(self._type_name, "#555555")
        value_label.setStyleSheet(f"color: {color};")
        layout.addWidget(value_label)

        # 第三行: 项目标签
        if self._entry.notes:
            notes_label = QLabel(self._entry.notes)
            notes_label.setObjectName("cardNotes")
            layout.addWidget(notes_label)

        self.setLayout(layout)
        self.setFixedHeight(70)

    def mousePressEvent(self, event):
        super().mousePressEvent(event)
        self.clicked.emit(self._entry, self._entry_key, self._decrypted_value)

    def mouseDoubleClickEvent(self, event):
        super().mouseDoubleClickEvent(event)
        self.double_clicked.emit(self._entry, self._entry_key, self._decrypted_value)
```

- [ ] **Step 2: Commit**

```bash
git add TestTap_py/ui/entry_card.py
git commit -m "feat: add entry card widget"
```

---

### Task 10: 编辑面板 (entry_panel.py)

**Files:**
- Create: `TestTap_py/ui/entry_panel.py`

- [ ] **Step 1: 创建 `ui/entry_panel.py`**

```python
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QLineEdit, QComboBox, QPushButton, QCheckBox,
    QMessageBox, QScrollArea
)
from PyQt6.QtCore import pyqtSignal
from app.database import DatabaseHelper
from app.models import Entry, ResourceType
from app.crypto import encrypt
from ui.manage_types import ManageTypesDialog


class EntryEditPanel(QWidget):
    saved = pyqtSignal()
    cancelled = pyqtSignal()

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

        # Title + close
        title_row = QHBoxLayout()
        self._title_label = QLabel("新增条目")
        self._title_label.setObjectName("panelTitle")
        title_row.addWidget(self._title_label)
        title_row.addStretch()
        close_btn = QPushButton("✕")
        close_btn.setObjectName("closePanelButton")
        close_btn.clicked.connect(self.hide_panel)
        title_row.addWidget(close_btn)
        layout.addLayout(title_row)

        # Type
        layout.addWidget(QLabel("资源类型："))
        type_row = QHBoxLayout()
        self._type_combo = QComboBox()
        self._type_combo.setEditable(True)
        type_row.addWidget(self._type_combo, 1)
        manage_btn = QPushButton("+ 新建类型")
        manage_btn.setObjectName("linkButton")
        manage_btn.clicked.connect(self._on_manage_types)
        type_row.addWidget(manage_btn)
        layout.addLayout(type_row)

        # Key
        layout.addWidget(QLabel("标识名："))
        self._key_input = QLineEdit()
        layout.addWidget(self._key_input)

        # Value (always plain text)
        layout.addWidget(QLabel("内容："))
        self._value_input = QLineEdit()
        layout.addWidget(self._value_input)

        # Notes
        layout.addWidget(QLabel("备注："))
        self._notes_input = QLineEdit()
        layout.addWidget(self._notes_input)

        # Buttons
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

    def show_for_new(self):
        self._editing_entry_id = None
        self._title_label.setText("新增条目")
        self._clear_fields()
        self._load_types()
        self.setVisible(True)

    def show_for_edit(self, entry: Entry):
        from app.crypto import decrypt
        self._editing_entry_id = entry.id
        self._title_label.setText("编辑条目")
        self._load_types()
        idx = self._type_combo.findData(entry.resource_type_id)
        if idx >= 0:
            self._type_combo.setCurrentIndex(idx)
        self._key_input.setText(entry.entry_key)
        self._value_input.setText(decrypt(entry.value) or entry.value)
        self._notes_input.setText(entry.notes or "")
        self.setVisible(True)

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

    def _on_manage_types(self):
        dlg = ManageTypesDialog(self.db, self)
        dlg.exec()
        self._load_types()

    def _on_save(self):
        key = self._key_input.text().strip()
        value = self._value_input.text().strip()

        if not key or not value:
            QMessageBox.warning(self, "提示", "标识名和内容不能为空。")
            return

        type_id = self._type_combo.currentData()
        if type_id is None:
            type_id = self.db.insert_resource_type(self._type_combo.currentText().strip())

        encrypted_value = encrypt(value)

        if self._editing_entry_id is not None:
            entry = Entry(
                id=self._editing_entry_id,
                entry_key=key,
                value=encrypted_value,
                resource_type_id=type_id,
                notes=self._notes_input.text().strip() or None,
            )
            self.db.update_entry(entry)
        else:
            entry = Entry(
                entry_key=key,
                value=encrypted_value,
                resource_type_id=type_id,
                notes=self._notes_input.text().strip() or None,
            )
            eid = self.db.insert_entry(entry)
            self.db.set_entry_projects(eid, self._selected_project_ids)

        self.setVisible(False)
        self.saved.emit()
```

- [ ] **Step 2: Commit**

```bash
git add TestTap_py/ui/entry_panel.py
git commit -m "feat: add entry edit panel"
```

---

### Task 11: 类型管理对话框 (manage_types.py)

**Files:**
- Create: `TestTap_py/ui/manage_types.py`

- [ ] **Step 1: 创建 `ui/manage_types.py`**

```python
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QListWidget, QPushButton, QInputDialog, QMessageBox
)
from app.database import DatabaseHelper


class ManageTypesDialog(QDialog):
    def __init__(self, db: DatabaseHelper, parent=None):
        super().__init__(parent)
        self.db = db
        self.setWindowTitle("管理资源类型")
        self.setFixedSize(350, 300)
        self._init_ui()
        self._refresh()

    def _init_ui(self):
        layout = QVBoxLayout()
        layout.setContentsMargins(16, 16, 16, 16)

        layout.addWidget(QLabel("资源类型列表："))

        self._list = QListWidget()
        layout.addWidget(self._list)

        btn_layout = QHBoxLayout()
        add_btn = QPushButton("新增")
        add_btn.clicked.connect(self._on_add)
        btn_layout.addWidget(add_btn)

        delete_btn = QPushButton("删除")
        delete_btn.clicked.connect(self._on_delete)
        btn_layout.addWidget(delete_btn)

        btn_layout.addStretch()
        close_btn = QPushButton("关闭")
        close_btn.clicked.connect(self.accept)
        btn_layout.addWidget(close_btn)

        layout.addLayout(btn_layout)
        self.setLayout(layout)

    def _refresh(self):
        self._list.clear()
        for rt in self.db.get_all_resource_types():
            self._list.addItem(f"{rt.name}")

    def _on_add(self):
        name, ok = QInputDialog.getText(self, "新增类型", "类型名称：")
        if ok and name.strip():
            try:
                self.db.insert_resource_type(name.strip())
                self._refresh()
            except Exception:
                QMessageBox.warning(self, "错误", f"类型 '{name}' 已存在。")

    def _on_delete(self):
        item = self._list.currentItem()
        if item is None:
            return
        name = item.text()
        reply = QMessageBox.question(
            self, "确认删除", f"删除类型「{name}」将同时删除其下所有条目，确定？",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            types = self.db.get_all_resource_types()
            for rt in types:
                if rt.name == name:
                    self.db.delete_resource_type(rt.id)
                    break
            self._refresh()
```

- [ ] **Step 2: Commit**

```bash
git add TestTap_py/ui/manage_types.py
git commit -m "feat: add manage types dialog"
```

---

### Task 12: 主窗口 (main_window.py)

**Files:**
- Create: `TestTap_py/ui/main_window.py`

- [ ] **Step 1: 创建 `ui/main_window.py`**

```python
import webbrowser
import ctypes
import ctypes.wintypes
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
    QLineEdit, QComboBox, QLabel, QPushButton,
    QScrollArea, QFrame, QApplication, QMenu, QSystemTrayIcon,
    QMessageBox
)
from PyQt6.QtCore import Qt, QTimer, QPoint
from PyQt6.QtGui import QIcon, QAction, QClipboard
from app.database import DatabaseHelper
from app.crypto import decrypt
from app.models import Entry, Project
from app.config import Config
from ui.sidebar import Sidebar
from ui.entry_card import EntryCard
from ui.entry_panel import EntryEditPanel
from ui.auth_dialog import AuthDialog
from app.hotkey import WM_HOTKEY


class MainWindow(QMainWindow):
    def __init__(self, db: DatabaseHelper, config: Config):
        super().__init__()
        self.db = db
        self._config = config
        self._current_project_id: int | None = None
        self._current_type_filter_id: int | None = None
        self._type_names: dict[int, str] = {}
        self._init_ui()

    def _init_ui(self):
        self.setWindowTitle("TestTap")
        self.setObjectName("mainWindow")
        self.resize(self._config.window_width, self._config.window_height)

        central = QWidget()
        main_layout = QHBoxLayout()
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # 左侧边栏
        self._sidebar = Sidebar(self.db)
        self._sidebar.setFixedWidth(200)
        self._sidebar.project_selected.connect(self._on_project_selected)
        main_layout.addWidget(self._sidebar)

        # 右侧内容区
        right = QWidget()
        right_layout = QVBoxLayout()
        right_layout.setContentsMargins(16, 12, 16, 12)
        right_layout.setSpacing(8)

        # 搜索 + 筛选 + 新增
        toolbar = QHBoxLayout()
        self._search_input = QLineEdit()
        self._search_input.setPlaceholderText("🔍 搜索...")
        self._search_input.textChanged.connect(self._on_search_changed)
        toolbar.addWidget(self._search_input, 1)

        self._type_filter = QComboBox()
        self._type_filter.addItem("全部类型")
        self._type_filter.currentIndexChanged.connect(self._on_type_filter_changed)
        toolbar.addWidget(self._type_filter)

        add_btn = QPushButton("+ 新增条目")
        add_btn.setObjectName("primaryButton")
        add_btn.clicked.connect(self._on_add_entry)
        toolbar.addWidget(add_btn)
        right_layout.addLayout(toolbar)

        # 编辑面板
        self._edit_panel = EntryEditPanel(self.db)
        self._edit_panel.saved.connect(self._refresh)
        self._edit_panel.cancelled.connect(self._refresh)
        right_layout.addWidget(self._edit_panel)

        # 卡片列表 (滚动区域)
        self._card_scroll = QScrollArea()
        self._card_scroll.setWidgetResizable(True)
        self._card_scroll.setObjectName("cardScroll")
        self._card_container = QWidget()
        self._card_layout = QVBoxLayout()
        self._card_layout.setContentsMargins(0, 0, 0, 0)
        self._card_layout.setSpacing(4)
        self._card_layout.addStretch()
        self._card_container.setLayout(self._card_layout)
        self._card_scroll.setWidget(self._card_container)
        right_layout.addWidget(self._card_scroll, 1)

        # 状态栏
        self._status_label = QLabel("")
        self._status_label.setObjectName("statusBar")
        right_layout.addWidget(self._status_label)

        right.setLayout(right_layout)
        main_layout.addWidget(right, 1)

        central.setLayout(main_layout)
        self.setCentralWidget(central)

        # 搜索防抖
        self._search_timer = QTimer()
        self._search_timer.setSingleShot(True)
        self._search_timer.timeout.connect(self._refresh)

        # 加载数据
        self._load_filters()
        self._refresh()

    def _load_filters(self):
        self._type_filter.blockSignals(True)
        self._type_filter.clear()
        self._type_filter.addItem("全部类型")
        self._type_names.clear()
        for rt in self.db.get_all_resource_types():
            self._type_filter.addItem(rt.name, rt.id)
            self._type_names[rt.id] = rt.name
        self._type_filter.blockSignals(False)

    def _on_project_selected(self, project: Project | None):
        self._current_project_id = project.id if project else None
        self._refresh()

    def _on_type_filter_changed(self, index: int):
        self._current_type_filter_id = self._type_filter.currentData()
        self._refresh()

    def _on_search_changed(self, text: str):
        self._search_timer.stop()
        self._search_timer.start(300)

    def _on_add_entry(self):
        self._edit_panel.show_for_new()

    def _refresh(self):
        self._load_filters()

        # 清空卡片
        while self._card_layout.count() > 0:
            item = self._card_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self._card_layout.addStretch()

        # 获取条目
        entries = self._get_filtered_entries()
        # 按类型分组
        groups: dict[str, list[Entry]] = {}
        for e in entries:
            tname = self._type_names.get(e.resource_type_id, "其他")
            groups.setdefault(tname, []).append(e)

        for type_name in sorted(groups.keys()):
            group_entries = groups[type_name]
            # 分组标题
            header = QLabel(f"▾ {type_name} ({len(group_entries)})")
            header.setObjectName("groupHeader")
            self._card_layout.insertWidget(self._card_layout.count() - 1, header)

            for entry in group_entries:
                decrypted = decrypt(entry.value) or "[解密失败]"
                proj_ids = self.db.get_project_ids_for_entry(entry.id)
                proj_names = [self.db.get_project_by_id(pid).name for pid in proj_ids if self.db.get_project_by_id(pid)]
                card = EntryCard(entry, decrypted, self._type_names.get(entry.resource_type_id, "其他"), proj_names)
                card.clicked.connect(self._on_card_clicked)
                card.double_clicked.connect(self._on_card_double_clicked)
                card.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
                card.customContextMenuRequested.connect(
                    lambda pos, c=card, e=entry, d=decrypted: self._show_card_context_menu(c.mapToGlobal(pos), e, d)
                )
                self._card_layout.insertWidget(self._card_layout.count() - 1, card)

        # 状态栏
        proj_name = self.db.get_project_by_id(self._current_project_id).name \
            if self._current_project_id else "全部项目"
        self._status_label.setText(f"{proj_name} · 共 {len(entries)} 条记录")

    def _get_filtered_entries(self) -> list[Entry]:
        keyword = self._search_input.text().strip()
        if self._current_project_id:
            entries = self.db.get_entries_by_project(self._current_project_id)
            if keyword:
                kw = keyword.lower()
                entries = [e for e in entries if kw in e.entry_key.lower() or (e.notes and kw in e.notes.lower())]
        else:
            entries = self.db.search_entries(keyword) if keyword else self.db.search_entries("")

        if self._current_type_filter_id:
            entries = [e for e in entries if e.resource_type_id == self._current_type_filter_id]

        return entries

    def _on_card_clicked(self, entry: Entry, key: str, value: str):
        clipboard = QApplication.clipboard()
        clipboard.setText(key)
        self._flash_status(f"已复制: {key[:30]}...")

    def _on_card_double_clicked(self, entry: Entry, key: str, value: str):
        type_name = self._type_names.get(entry.resource_type_id, "")
        if type_name == "地址" and value:
            try:
                webbrowser.open(value)
            except Exception:
                pass
        else:
            clipboard = QApplication.clipboard()
            clipboard.setText(value)
            self._flash_status(f"已复制: {value[:30]}...")

    def _show_card_context_menu(self, global_pos: QPoint, entry: Entry, decrypted: str):
        menu = QMenu(self)
        edit_action = QAction("编辑", self)
        e = entry
        edit_action.triggered.connect(lambda: self._edit_panel.show_for_edit(e))
        menu.addAction(edit_action)

        delete_action = QAction("删除", self)
        delete_action.triggered.connect(lambda: self._on_delete_entry(e))
        menu.addAction(delete_action)

        menu.addSeparator()

        copy_key = QAction("复制标识名", self)
        copy_key.triggered.connect(lambda: QApplication.clipboard().setText(e.entry_key))
        menu.addAction(copy_key)

        copy_val = QAction("复制内容", self)
        copy_val.triggered.connect(lambda: QApplication.clipboard().setText(decrypted))
        menu.addAction(copy_val)

        menu.exec(global_pos)

    def _on_delete_entry(self, entry: Entry):
        if self._config.confirm_delete:
            reply = QMessageBox.question(
                self, "确认删除", f"确定删除「{entry.entry_key}」？",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if reply != QMessageBox.StandardButton.Yes:
                return
        self.db.delete_entry(entry.id)
        self._refresh()

    def _flash_status(self, msg: str):
        orig = self._status_label.text()
        self._status_label.setText(msg)
        self._status_label.setStyleSheet("color: #008800;")
        QTimer.singleShot(1500, lambda: self._status_label.setText(orig) or self._status_label.setStyleSheet(""))

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            if self._search_input.text():
                self._search_input.clear()
            elif self._edit_panel.isVisible():
                self._edit_panel.hide_panel()
            else:
                self.hide()
        elif event.modifiers() == Qt.KeyboardModifier.ControlModifier:
            if event.key() == Qt.Key.Key_F:
                self._search_input.setFocus()
                self._search_input.selectAll()
            elif event.key() == Qt.Key.Key_N:
                self._on_add_entry()
        super().keyPressEvent(event)

    def closeEvent(self, event):
        event.ignore()
        self.hide()

    def nativeEvent(self, event_type, message):
        if event_type == b"windows_generic_MSG":
            msg = ctypes.wintypes.MSG.from_address(message)
            if msg.message == WM_HOTKEY and msg.wParam == 1:
                if self.isVisible():
                    self.hide()
                else:
                    self.show_and_focus_search()
                return True, 0
        return super().nativeEvent(event_type, message)

    def show_and_focus_search(self):
        self.show()
        self.activateWindow()
        self._search_input.setFocus()
        self._search_input.selectAll()

def setup_tray(window: MainWindow, on_lock, on_exit):
    tray = QSystemTrayIcon()
    tray.setIcon(window.windowIcon())
    tray.setToolTip("TestTap")

    menu = QMenu()
    show_action = QAction("显示主窗口")
    show_action.triggered.connect(window.show_and_focus_search)
    menu.addAction(show_action)

    lock_action = QAction("锁定")
    lock_action.triggered.connect(on_lock)
    menu.addAction(lock_action)

    menu.addSeparator()

    exit_action = QAction("退出")
    exit_action.triggered.connect(on_exit)
    menu.addAction(exit_action)

    tray.setContextMenu(menu)
    tray.activated.connect(lambda reason: window.show_and_focus_search() if reason == QSystemTrayIcon.ActivationReason.DoubleClick else None)
    tray.show()
    return tray
```

- [ ] **Step 2: Commit**

```bash
git add TestTap_py/ui/main_window.py
git commit -m "feat: add main window with sidebar, cards, search"
```

---

### Task 13: 入口点 (main.py)

**Files:**
- Create: `TestTap_py/main.py`

- [ ] **Step 1: 创建 `main.py`**

```python
import sys
import os
from PyQt6.QtWidgets import QApplication, QMessageBox
from PyQt6.QtCore import Qt

from app.database import DatabaseHelper
from app.config import ConfigManager
from app.hotkey import register, unregister
from ui.main_window import MainWindow, setup_tray
from ui.auth_dialog import AuthDialog
from ui.setup_dialog import SetupDialog

APP_DATA_DIR = os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "TestTap")
DB_PATH = os.path.join(APP_DATA_DIR, "data.db")
CONFIG_PATH = os.path.join(APP_DATA_DIR, "config.json")
STYLE_PATH = os.path.join(os.path.dirname(__file__), "resources", "style.qss")


def main():
    # 确保数据目录存在
    os.makedirs(APP_DATA_DIR, exist_ok=True)

    # 初始化数据库
    db = DatabaseHelper(DB_PATH)
    db.initialize()

    # 加载配置
    config = ConfigManager.load(CONFIG_PATH)

    # 启动 Qt 应用
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

    # 加载 QSS 样式
    if os.path.exists(STYLE_PATH):
        with open(STYLE_PATH, 'r', encoding='utf-8') as f:
            app.setStyleSheet(f.read())

    # 检查是否有密码（首次使用）
    password_hash = db.get_setting("password_hash")
    if password_hash is None:
        setup_dlg = SetupDialog(db)
        if setup_dlg.exec() != SetupDialog.DialogCode.Accepted:
            return

    # 密码验证
    auth_dlg = AuthDialog(db)
    if auth_dlg.exec() != AuthDialog.DialogCode.Accepted:
        return

    # 创建主窗口
    window = MainWindow(db, config)

    # 系统托盘
    def on_lock():
        window.hide()

    def on_exit():
        unregister(window.winId())
        QApplication.quit()

    tray = setup_tray(window, on_lock, on_exit)

    # 注册全局热键
    if not register(int(window.winId()), config.hotkey_modifiers, config.hotkey_key):
        QMessageBox.warning(None, "热键冲突",
                            "快捷键注册失败，请检查是否与其他程序冲突。\n可在配置文件中修改快捷键。")

    if not config.start_minimized:
        window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Commit**

```bash
git add TestTap_py/main.py
git commit -m "feat: add application entry point"
```

---

### Task 14: QSS 样式表

**Files:**
- Create: `TestTap_py/resources/style.qss`

- [ ] **Step 1: 创建 `resources/style.qss`**

```qss
/* ===== TestTap QSS - Notion 风格 ===== */

QMainWindow#mainWindow {
    background: #ffffff;
}

/* Sidebar */
#sidebar {
    background: #f7f7f7;
    border-right: 1px solid #e8e8e8;
}

#sidebarHeader {
    background: transparent;
    border: none;
    font-size: 11px;
    font-weight: bold;
    color: #999;
    padding: 12px 16px 4px 16px;
    text-align: left;
}

#projectList {
    background: transparent;
    border: none;
    font-size: 13px;
    padding: 4px 8px;
    outline: none;
}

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

#addProjectButton {
    background: transparent;
    border: none;
    color: #2d7ff9;
    font-size: 12px;
    padding: 8px 16px;
    text-align: left;
}

#addProjectButton:hover {
    background: #e8e8e8;
}

/* Search input */
QLineEdit {
    padding: 8px 12px;
    border: 1px solid #e0e0e0;
    border-radius: 6px;
    font-size: 13px;
    background: #fafafa;
}

QLineEdit:focus {
    border-color: #2d7ff9;
    background: white;
}

/* ComboBox */
QComboBox {
    padding: 6px 12px;
    border: 1px solid #e0e0e0;
    border-radius: 6px;
    font-size: 13px;
    background: #fafafa;
    min-width: 100px;
}

QComboBox:focus {
    border-color: #2d7ff9;
}

QComboBox::drop-down {
    border: none;
    width: 24px;
}

/* Buttons */
#primaryButton {
    background: #2d7ff9;
    color: white;
    border: none;
    padding: 8px 16px;
    border-radius: 6px;
    font-size: 13px;
    font-weight: 500;
}

#primaryButton:hover {
    background: #1a6fe8;
}

#secondaryButton {
    background: #f0f0f0;
    color: #555;
    border: none;
    padding: 8px 16px;
    border-radius: 6px;
    font-size: 13px;
}

#secondaryButton:hover {
    background: #e0e0e0;
}

#linkButton {
    background: transparent;
    border: none;
    color: #2d7ff9;
    font-size: 12px;
    padding: 4px 8px;
}

/* Entry Card */
#entryCard {
    background: white;
    border: 1px solid #e8e8e8;
    border-radius: 8px;
    margin: 2px 0;
}

#entryCard:hover {
    border-color: #d0d0d0;
    background: #fafafa;
}

#cardIcon {
    font-size: 18px;
    min-width: 24px;
}

#cardKey {
    font-size: 13px;
    font-weight: 600;
    color: #333;
}

#cardValue {
    font-size: 13px;
    color: #555;
}

#cardNotes {
    font-size: 11px;
    color: #999;
}

/* Group Header */
#groupHeader {
    font-size: 12px;
    font-weight: bold;
    color: #666;
    padding: 8px 4px 2px 4px;
}

/* Entry Edit Panel */
#entryEditPanel {
    background: #fafafa;
    border: 1px solid #e0e0e0;
    border-radius: 8px;
    margin: 8px 0;
}

#panelTitle {
    font-size: 14px;
    font-weight: bold;
    color: #333;
}

#closePanelButton {
    background: transparent;
    border: none;
    color: #999;
    font-size: 16px;
    padding: 2px 6px;
}

#closePanelButton:hover {
    color: #333;
}

/* Status Bar */
#statusBar {
    font-size: 12px;
    color: #999;
    padding: 4px 0;
}

/* Dialogs */
#dialogTitle {
    font-size: 16px;
    font-weight: bold;
    color: #333;
    margin-bottom: 8px;
}

#errorLabel {
    color: #e74c3c;
    font-size: 12px;
}

#strengthLabel {
    font-size: 12px;
    color: #999;
}

/* Scroll Area */
#cardScroll {
    border: none;
    background: transparent;
}

/* Tooltip */
QToolTip {
    background: #333;
    color: white;
    border: none;
    border-radius: 4px;
    padding: 6px 10px;
    font-size: 12px;
}
```

- [ ] **Step 2: Commit**

```bash
git add TestTap_py/resources/style.qss
git commit -m "feat: add Notion-style QSS stylesheet"
```

---

### Task 15: PyInstaller 打包配置

**Files:**
- Create: `TestTap_py/build.spec`

- [ ] **Step 1: 创建 `build.spec`**

```python
# -*- mode: python ; coding: utf-8 -*-
import os

block_cipher = None

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('resources/style.qss', 'resources'),
    ],
    hiddenimports=[
        'app.database',
        'app.crypto',
        'app.config',
        'app.hotkey',
        'app.models',
        'ui.sidebar',
        'ui.entry_card',
        'ui.entry_panel',
        'ui.auth_dialog',
        'ui.setup_dialog',
        'ui.manage_types',
        'ui.main_window',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['PyQt6.QtWebEngineWidgets'],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='TestTap',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='resources/icons/app.ico' if os.path.exists('resources/icons/app.ico') else None,
)
```

- [ ] **Step 2: Commit**

```bash
git add TestTap_py/build.spec
git commit -m "feat: add PyInstaller build config"
```
