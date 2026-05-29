# 侧边栏打平 / 右侧面板表格化 / 托盘图标修复

**日期:** 2026-05-27
**状态:** 设计已批准
**框架:** Python 3 + PyQt6

## 概述

对 PyQt6 TestTap 进行三处改动：
1. **侧边栏打平**：去掉项目下的 测试/生产 子节点，简化为 "全部 → 项目名" 两层
2. **右侧面板表格化**：类型筛选改为左侧列表 + 右侧 QTableWidget，替换卡片列表
3. **托盘图标修复**：raw Win32 API → QSystemTrayIcon，左键恢复/右键菜单

## 方案选择

**方案 B：组件化拆分**

新增独立组件 TypeList、EntryTable、ProjectCheckDelegate。Sidebar 精简，main_window 仅负责布局编排和事件连接。每个组件职责单一，可独立测试。

---

## 1. 侧边栏打平

**改动文件**: `ui/sidebar.py`

**现状**: 3 层结构：全部 → 项目 → 测试/生产

**改造**: 2 层结构：全部 → 项目名（叶子节点）

| 变更项 | 内容 |
|--------|------|
| 删除逻辑 | `refresh()` 中移除 `for env in self.ENVIRONMENTS` 循环 |
| 叶子标记 | 项目节点不添加子节点，自然成为叶子 |
| 选中信号 | 仅触发 `project_selected(project \| None)` |
| 移除 | `environment_selected` 信号及 emit |
| 环境切换 | 仅通过右侧 QTabWidget 控制 |

**main_window.py 适配**: 删除 `_on_environment_selected` 方法的绑定调用。

---

## 2. 右侧面板表格化

### 2.1 新增组件

| 文件 | 类 | 职责 |
|------|-----|------|
| `ui/type_list.py` | `TypeList(QListWidget)` | 左侧类型列表，固定 120px |
| `ui/entry_table.py` | `EntryTable(QTableWidget)` | 表格视图 + 编辑 delegate |
| `ui/project_check_delegate.py` | `ProjectCheckDelegate(QStyledItemDelegate)` | 项目多选编辑器 |

### 2.2 TypeList 设计

```
┌──────────┐
│ 全部类型  │  ← _type_id = None
│ 👤 账号   │  ← _type_id = rt.id
│ 🔗 地址   │
│ ⚙ 配置   │
└──────────┘
```

- 条目数据附加 `_type_id` 属性（通过 `setData(Qt.UserRole, type_id)`）
- 选中变化 → 信号 `type_selected(type_id: int | None)`
- 初始选中 "全部类型"
- `refresh()` 方法从数据库同步资源类型列表
- 固定宽度 120px，始终可见

### 2.3 EntryTable 设计

#### 列名映射

```python
TYPE_COLUMNS = {
    "账号": [("账户名", "entry_key"), ("密码", "value"), ("关联项目", "projects"), ("备注", "notes")],
    "地址": [("网站名", "entry_key"), ("URL", "value"), ("关联项目", "projects"), ("备注", "notes")],
    "配置": [("配置项", "entry_key"), ("内容", "value"), ("关联项目", "projects"), ("备注", "notes")],
    None:    [("标识名", "entry_key"), ("内容", "value"), ("类型", "type_name"), ("关联项目", "projects"), ("备注", "notes")],
}
```

- 选中具体类型 → 专属 4 列
- 选中 "全部类型" → 通用 5 列（含 "类型" 列）

#### 脱敏

- `show_values` 布尔属性，由主窗口工具栏 `[👁]` 按钮控制
- 敏感列（密码）在脱敏模式下显示 `••••••`，明文模式下显示解密值
- `EntryTable` 暴露 `set_show_values(bool)` 方法
- 非敏感列（URL、备注等）始终显示明文

#### 编辑

- 双击普通单元格 → 进入编辑（QStyledItemDelegate 默认行为）
- 编辑完成（回车/失焦）→ 调用 `DatabaseHelper.update_entry()`
- Esc → 取消编辑，恢复原值
- 双击"关联项目"列 → 弹出 ProjectCheckDelegate 面板

#### 右键菜单

| 菜单项 | 条件 | 行为 |
|--------|------|------|
| 编辑 | 始终 | 进入当前单元格编辑 |
| 删除 | 始终 | confirm_delete 检查后删除并刷新 |
| ───── | | |
| 复制标识名 | 始终 | 复制 entry_key 到剪贴板 |
| 复制内容 | 始终 | 解密并复制 value |
| ───── | | |
| 在 Chrome 中打开 | 类型=="地址" | subprocess.Popen([chrome, url]) |

#### 数据加载

- `load_entries(entries: list[Entry], type_name: str | None, show_values: bool)` 方法
- 内部处理列设置、数据填充、脱敏
- 支持 `_entry_id` 隐藏数据（通过 `setData(Qt.UserRole, entry_id)`）
- 搜索过滤通过重新调用 `load_entries(filtered_entries)` 实现

### 2.4 ProjectCheckDelegate 设计

- 继承 `QStyledItemDelegate`
- `createEditor()` 返回一个自定义 QWidget 面板
- 面板内容：QVBoxLayout 包含所有项目的 QCheckBox + "确定"/"取消" 按钮
- 面板出现在表格单元格位置
- "确定" → 调用 `DatabaseHelper.set_entry_projects()` → 单元格显示文本 `"项目A, 项目B"`
- "取消"或点击面板外 → 关闭，不保存

### 2.5 main_window.py 布局变更

**移除:**
- `_type_tree` (QTreeWidget) — 类型筛选树
- `_card_scroll` / `_card_container` / `_card_layout` — 卡片列表
- `_load_type_tree()` 方法
- 类型树信号绑定
- `_on_environment_selected` 方法绑定

**新增:**
- `self._type_list = TypeList()` — 左侧 120px
- `self._entry_table = EntryTable()` — 右侧表格
- `self._show_values_btn` — 工具栏 `[👁]` 切换按钮
- 两者放入 QHBoxLayout，置于 Tab 下方

**新布局结构:**
```
工具栏: [🔍 搜索]  [👁 显示/隐藏]  [+ 新增]
编辑面板 (可收起)
[测试] [生产]  ← QTabWidget
┌──────────┬────────────────────────┐
│ TypeList  │  EntryTable            │
│ (120px)  │  (stretch)            │
└──────────┴────────────────────────┘
状态栏
```

**搜索行为**: `txtSearch.textChanged` → 300ms 防抖 → `_refresh()` → `_entry_table.load_entries(filtered)`

---

## 3. 托盘图标修复

### 3.1 根因分析

当前 `Win32TrayIcon` 使用 raw Win32 API (`Shell_NotifyIconW`) + `RegisterWindowMessageW` + `MSG.from_address()` 方案，存在以下问题：

- `ctypes.wintypes.MSG.from_address()` 直接读原始内存，MSGC 结构体内存布局在 64 位 Windows 上可能因对齐/版本差异导致字段偏移错位
- 窗口 `hide()` 后 Qt 可能重建 native window handle，导致 `Shell_NotifyIconW` 注册的回调窗口句柄失效
- `lParam` 字段读取不稳定，导致左右键事件无法区分

### 3.2 修复方案

用 Qt 原生 `QSystemTrayIcon` 替换 raw Win32 API。

### 3.3 win32_tray.py 重写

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
        if reason == QSystemTrayIcon.ActivationReason.Trigger:      # 左键单击
            self._main_window.show_and_focus_search()
        elif reason == QSystemTrayIcon.ActivationReason.Context:    # 右键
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

### 3.4 main.py 适配

- 导入: `from ui.win32_tray import TrayIcon` (类名从 `Win32TrayIcon` 改为 `TrayIcon`)
- 实例化接口不变: `tray = TrayIcon(icon_path, main_window=window)`
- `tray.add_action()` / `tray.add_separator()` / `tray.show()` 接口不变

### 3.5 main_window.py 适配

`HotkeyEventFilter.nativeEventFilter()` 中删除托盘消息处理分支：

```python
# 删除以下代码：
if self._tray and msg.message == self._tray._WM_TRAYICON and msg.wParam == self._tray._uID:
    self._tray.handle_native_event(msg)
    return True, 0
```

保留热键处理 (`WM_HOTKEY`) 不变。

### 3.6 菜单行为

| 菜单项 | 行为 |
|--------|------|
| 显示主窗口 | `window.show_and_focus_search()` |
| 锁定 | `window._locked = True; window.hide()` |
| ───── | 分隔线 |
| 设置 | 打开 SettingsDialog |
| ───── | 分隔线 |
| 退出 | 注销热键 → `QApplication.quit()` |

---

## 受影响文件清单

| 文件 | 改动类型 | 说明 |
|------|---------|------|
| `ui/sidebar.py` | 修改 | 移除环境子节点逻辑 |
| `ui/main_window.py` | 重大修改 | 替换类型树+卡片为分栏+表格，脱敏开关，移除托盘过滤 |
| `ui/type_list.py` | **新增** | 类型列表组件 |
| `ui/entry_table.py` | **新增** | 表格视图组件 |
| `ui/project_check_delegate.py` | **新增** | 项目多选编辑器 |
| `ui/win32_tray.py` | **重写** | QSystemTrayIcon 替换 Win32 API |
| `main.py` | 微调 | 托盘类导入路径 |
| `resources/style.qss` | 微调 | 新增表格/类型列表样式 |

## 不受影响范围

- 数据模型 (`models.py`)、数据库 (`database.py`) 无变化
- 加密逻辑 (`crypto.py`) 无变化
- 编辑面板 (`entry_panel.py`) — 暂保留
- 认证/设置对话框 (`auth_dialog.py`, `settings_dialog.py`, `setup_dialog.py`) 无变化
- 热键注册逻辑 (`hotkey.py`) 无变化
- 样式表 (`style.qss`) — 需少量新增样式
