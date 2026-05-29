# TestTap PyQt6 迁移设计

## 概述

将 TestTap 从 .NET 8 WinForms 迁移到 **PyQt6 + QSS**，UI 风格仿 Notion / 有道笔记的简洁设计。

## 技术栈

| 层 | 技术 |
|---|---|
| 框架 | PyQt6 |
| UI 样式 | QSS 样式表 (Notion 风格) |
| 数据库 | SQLite (`sqlite3` 标准库) |
| 加密 | Windows DPAPI (ctypes → `crypt32.dll`) |
| 密码 | PBKDF2+SHA256 (`hashlib`) |
| 热键 | Win32 `RegisterHotKey` (ctypes) |
| 打包 | PyInstaller → 单 exe |

## 项目结构

```
TestTap/
├── main.py                 # 入口 + 启动流程
├── app/
│   ├── __init__.py
│   ├── database.py         # SQLite CRUD (沿用现有表结构)
│   ├── models.py           # 数据类 (Project, ResourceType, Entry)
│   ├── config.py           # JSON 配置读写
│   ├── hotkey.py           # 全局热键注册
│   └── crypto.py           # DPAPI 加解密 + PBKDF2 密码哈希
├── ui/
│   ├── __init__.py
│   ├── main_window.py      # 主窗口 (左侧导航 + 右侧内容)
│   ├── sidebar.py          # 项目列表侧栏
│   ├── entry_card.py       # 条目卡片组件
│   ├── entry_panel.py      # 条目编辑面板
│   ├── auth_dialog.py      # 启动密码对话框
│   ├── setup_dialog.py     # 首次设置密码
│   └── manage_types.py     # 资源类型管理
├── resources/
│   ├── style.qss           # QSS 样式表
│   └── icons/              # 图标
└── build.spec              # PyInstaller 打包配置
```

## 布局 (Notion 风格)

```
┌──────────────────────────────────────────────┐
│  ┌────────────┬─────────────────────────────┐ │
│  │  项目侧栏   │  🔍 搜索...  [类型筛选 v] │ │
│  │            │  + 新增条目                 │ │
│  │  📁 全部   ├─────────────────────────────┤ │
│  │  📁 项目A  │  ▾ 账号 (3)                │ │
│  │  📁 项目B  │  ┌──────┐ ┌──────┐         │ │
│  │  📁 项目C  │  │card  │ │card  │         │ │
│  │            │  └──────┘ └──────┘         │ │
│  │  + 新建    │  ▾ 配置 (1)                │ │
│  └────────────┴─────────────────────────────┘ │
│  状态栏: 项目A · 共 4 条记录                 │
└──────────────────────────────────────────────┘
```

### 组件

- **Sidebar** — QListWidget，显示项目列表，底部"+ 新建项目"
- **SearchBar** — QLineEdit，带搜索图标，300ms 防抖
- **TypeFilter** — QComboBox，资源类型下拉筛选
- **CardFlow** — QScrollArea + FlowLayout，按类型分组
- **EntryCard** — QFrame，显示图标+标识名+解密值(明文)，悬停效果
- **EntryPanel** — QWidget，内联编辑表单
- **StatusBar** — QLabel，底部信息

### 交互

| 操作 | 行为 |
|------|------|
| 单击卡片 | 复制标识名 |
| 双击卡片 | 非地址 → 复制值；地址 → 打开浏览器 |
| 右键卡片 | 菜单: 编辑 / 删除 / 复制标识名 / 复制值 |
| Ctrl+F | 聚焦搜索框 |
| Ctrl+N | 新增条目 |
| Escape | 清空搜索 / 收起编辑 / 隐藏窗口 |
| 关闭窗口 | 隐藏到托盘（不退出） |

## 数据层

沿用现有 SQLite 表结构 (`projects`, `resource_types`, `entries`, `entry_projects`, `settings`)。

### 数据模型

```python
@dataclass
class Project:
    id: int
    name: str
    description: str | None
    created_at: str
    sort_order: int

@dataclass
class ResourceType:
    id: int
    name: str
    created_at: str

@dataclass
class Entry:
    id: int
    entry_key: str
    value: str           # DPAPI 加密存储
    resource_type_id: int
    notes: str | None
    created_at: str
    updated_at: str
```

### CRUD 方法

`database.py` 提供与现有 `DatabaseHelper` 一致的接口：

- `get_all_projects()` / `get_project_by_id(id)`
- `insert_project(project)` / `update_project(project)` / `delete_project(id)`
- `get_all_resource_types()` / `insert_resource_type(name)` / `delete_resource_type(id)`
- `get_entries_by_project(project_id)` / `search_entries(keyword, project_id?)`
- `insert_entry(entry)` / `update_entry(entry)` / `delete_entry(id)`
- `set_entry_projects(entry_id, project_ids)` / `get_project_ids_for_entry(entry_id)`
- `get_setting(key)` / `set_setting(key, value)`

### 加密处理

DPAPI 通过 `ctypes` 调用 `crypt32.dll` 的 `CryptProtectData` / `CryptUnprotectData` 实现，作用域为 `CurrentUser`。

- 存储时: `db.insert_entry` 内部对 value 做 DPAPI 加密
- 读取时: `db.get_entry` 内部对 value 做 DPAPI 解密
- UI 层: 直接显示解密后的明文，不做 `●●` 掩码
- 编辑时: 编辑面板中 value 输入框不用 `PasswordChar` 模式，无「显示/隐藏」切换

## 安全性

- **启动密码**: PBKDF2+SHA256，验证通过才进入主界面
- **条目加密**: DPAPI `CurrentUser` 范围加密存储在 SQLite
- **应用锁**: 托盘菜单可手动锁定，锁定后需重新输入密码
- **不保留**: 自动锁定、失败次数限制

## 配置

```json
{
  "HotkeyModifiers": "Control|Shift",
  "HotkeyKey": "T",
  "StartMinimized": true,
  "ConfirmDelete": true,
  "WindowWidth": 900,
  "WindowHeight": 600
}
```

## QSS 样式 (Notion 风格)

- **底色**: 主区域白色 (#fff)，侧栏浅灰 (#f7f7f7)
- **强调色**: 蓝色 (#2d7ff9)
- **字体**: Segoe UI, -apple-system
- **卡片**: 白色背景，8px 圆角，1px 边框 (#e8e8e8)，悬停轻微阴影
- **间距**: 宽松内边距 (16-24px)

## 打包

```bash
pip install pyinstaller
pyinstaller build.spec
```

PyInstaller 单文件模式，约 30-50MB。
