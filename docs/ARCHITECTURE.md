# TestTap 架构设计

## 一、项目概述

| 项 | 内容 |
|---|---|
| 名称 | TestTap |
| 类型 | Windows 桌面工具（系统托盘常驻） |
| 核心功能 | 加密存储测试环境 URL + 账号密码 + 配置文本，全局快捷键呼出搜索，一键复制/打开 |
| 目标 | 轻量、安全、开箱即用 |

## 二、技术栈

| 层 | 技术 | 理由 |
|---|---|---|
| 框架 | PyQt6 | 丰富的控件库，QSS 样式系统，跨平台潜力 |
| 数据库 | SQLite（`sqlite3`） | 嵌入式，零配置，无需独立服务 |
| 条目数据加密 | Windows DPAPI（`crypt32.dll`） | 绑定当前 Windows 用户，无密钥管理负担 |
| 应用密码 | PBKDF2 + SHA256 | 防暴力破解，慢哈希 |
| 全局热键 | Win32 `RegisterHotKey` | 系统级响应，程序隐藏也可呼出 |
| 配置 | JSON 文件 | 可手动编辑，结构简单 |
| 打包 | PyInstaller → 单 exe | 用户无需安装 Python |

## 三、数据模型

### ER 图

```
┌──────────────┐     ┌──────────────────────┐     ┌──────────────┐
│   projects   │     │    entry_projects    │     │   entries    │
├──────────────┤     ├──────────────────────┤     ├──────────────┤
│ Id           │──┐  │ EntryId (FK)         │  ┌──│ Id           │
│ Name         │  │  │ ProjectId (FK)       │──┘  │ EntryKey     │
│ Description  │  │  │ SortOrder            │     │ Value(加密)  │
│ CreatedAt    │  │  │ (联合主键)            │     │ ResourceTypeId│
│ SortOrder    │  └──┘                      │     │ Notes        │
└──────────────┘                          │     │ Environment  │
                                          │     │ CreatedAt    │
┌─────────────────────┐                   │     │ UpdatedAt    │
│   resource_types    │                   │     └──────────────┘
├─────────────────────┤                   │
│ Id                  │←──────────────────┘
│ Name                │
│ CreatedAt           │
└─────────────────────┘

┌──────────────┐
│   settings   │
├──────────────┤
│ Key (PK)     │
│ Value        │
└──────────────┘
```

### 表定义

#### `projects` — 项目

| 字段 | 类型 | 说明 |
|------|------|------|
| Id | INTEGER PK | 自增 |
| Name | TEXT UNIQUE | 项目名称（如"商城A项目"） |
| Description | TEXT | 备注 |
| CreatedAt | TEXT | ISO 8601 |
| SortOrder | INTEGER | 排序权重 |

#### `resource_types` — 资源类型

| 字段 | 类型 | 说明 |
|------|------|------|
| Id | INTEGER PK | |
| Name | TEXT UNIQUE | 类型名（账号/地址/配置/密钥...） |
| CreatedAt | TEXT | |

预置种子数据：账号、地址、配置。用户可自由新增。

#### `entries` — 条目

| 字段 | 类型 | 说明 |
|------|------|------|
| Id | INTEGER PK | |
| EntryKey | TEXT | 标识名（如登录 ID、环境名称） |
| Value | TEXT | 内容（DPAPI 加密后 Base64 存储） |
| ResourceTypeId | INTEGER FK | 资源类型 |
| Notes | TEXT | 备注 |
| Environment | TEXT | 环境：测试/生产 |
| CreatedAt | TEXT | |
| UpdatedAt | TEXT | |

#### `entry_projects` — 条目-项目关联（多对多）

| 字段 | 类型 | 说明 |
|------|------|------|
| EntryId | INTEGER FK | 条目 ID（级联删除） |
| ProjectId | INTEGER FK | 项目 ID（级联删除） |
| SortOrder | INTEGER | 条目在项目内的排序 |

联合主键：(EntryId, ProjectId)

#### `settings` — 应用设置

| 字段 | 类型 | 说明 |
|------|------|------|
| Key | TEXT PK | 键 |
| Value | TEXT | 值 |

存储内容：`password_hash`、`password_salt`、`chrome_path` 等。

## 四、加密策略

### 4.1 两层加密

| 层级 | 保护对象 | 算法 | 密钥来源 |
|------|----------|------|----------|
| 条目数据 | entries.Value | DPAPI `CurrentUser` | Windows 当前用户身份 |
| 应用密码 | 防止未授权访问 | PBKDF2 + SHA256 | 用户输入的主密码 |

### 4.2 条目数据加解密

条目 Value 字段在写入数据库前用 DPAPI 加密，读取后解密：

```python
# 加密（存入前）
encrypted = CryptProtectData(plain_text.encode('utf-16-le'))
value_b64 = base64.b64encode(encrypted).decode()

# 解密（读取后）
encrypted = base64.b64decode(value_b64)
plain_text = CryptUnprotectData(encrypted).decode('utf-16-le')
```

- DPAPI 绑定当前 Windows 用户标识
- 换用户或数据库文件被拷走均无法解密
- 使用 `CRYPTPROTECT_UI_FORBIDDEN` 标志，不弹出用户交互

### 4.3 应用密码（PBKDF2）

```python
ITERATIONS = 100_000
HASH_SIZE = 32  # 256 bits
SALT_SIZE = 16  # 128 bits

def hash_password(password):
    salt = os.urandom(SALT_SIZE)
    h = hashlib.pbkdf2_hmac('sha256', password.encode(), salt, ITERATIONS)
    return base64.b64encode(h), base64.b64encode(salt)

def verify_password(password, stored_hash, stored_salt):
    salt = base64.b64decode(stored_salt)
    h = hashlib.pbkdf2_hmac('sha256', password.encode(), salt, ITERATIONS)
    return base64.b64encode(h).decode() == stored_hash
```

### 4.4 应用密码流程

#### 首次启动（无密码记录）
1. 检测 `settings` 表无 `password_hash`
2. 弹出**设置密码窗口**（SetupDialog）
3. 用户输入密码 + 确认密码
4. 生成随机盐 → PBKDF2 哈希 → 存入 `settings` 表
5. 进入主程序

#### 后续启动
1. 弹出**密码验证窗口**（AuthDialog）
2. 用户输入密码，验证通过后进入主程序
3. 连续失败 5 次 → 强制退出应用

#### 忘记密码
- 不提供密码找回（本地工具，找回 = 安全漏洞）
- 手动删除 `%LocalAppData%\TestTap\data.db` 重新初始化（数据全部丢失）

## 五、系统架构

### 5.1 组件树

```
Program.main()
  │
  ├─ DatabaseHelper         数据层 — SQLite CRUD
  ├─ ConfigManager          配置 — JSON 读写
  ├─ AuthDialog/SetupDialog  安全 — 密码验证
  │
  ├─ TrayIcon               系统托盘
  │   ├─ 显示主窗口
  │   ├─ 锁定
  │   ├─ 设置
  │   └─ 退出
  │
  ├─ HotkeyEventFilter      全局热键
  │
  └─ MainWindow             主窗口
       ├─ Sidebar           项目列表（左 200px，QListWidget 扁平列表，右键重命名/删除）
       ├─ SearchBar         搜索框（顶部）
       ├─ EnvTabs           环境切换（测试/生产）
       ├─ TypeList          类型筛选（左 120px）
       ├─ EntryTable        条目表格（右，stretch）
       ├─ EntryEditPanel    内联编辑面板
       └─ StatusBar         状态栏
```

### 5.2 数据流

```
用户操作 → MainWindow 信号 → DatabaseHelper → SQLite
                                            ↓
                                    加密/解密 (crypto.py)
                                            ↓
MainWindow 刷新 ←─ load_entries ←─ get_filtered_entries()

搜索流程：
SearchBar.textChanged
    → 300ms 防抖 Timer
    → _refresh()
    → DatabaseHelper.search_entries() / get_entries_by_project()
    → EntryTable.load_entries()
```

### 5.3 信号连接

| 发送方 | 信号 | 接收方 | 响应 |
|--------|------|--------|------|
| Sidebar | `project_selected(Project\|None)` | MainWindow | `_refresh()` 重新加载条目 |
| Sidebar | `project_deleted` | MainWindow | `_refresh()` 刷新列表 |
| TypeList | `type_selected(type_id)` | MainWindow | `_refresh()` 按类型过滤 |
| EnvTabs | `currentChanged` | MainWindow | `_refresh()` 按环境过滤 |
| SearchBar | `textChanged` | MainWindow | 300ms 防抖后 `_refresh()` |
| EntryTable | `entry_deleted` | MainWindow | `_refresh()` 刷新列表 |
| EntryEditPanel | `saved` / `cancelled` | MainWindow | 刷新列表 |

## 六、界面布局

```
┌─────────────────────────────────────────────────────────────┐
│ TestTap                                           [—][ ][×] │
├──────────┬──────────────────────────────────────────────────┤
│          │  🔍 搜索...           [🔒隐藏] [+ 新增条目]     │
│          ├──────────────────────────────────────────────────┤
│          │  [测试] [生产]                                   │
│ 项目列表 ├──────────┬───────────────────────────────────────┤
│  📁 全部 │ 全部类型  │   标识名  │ 内容  │ 项目  │ 备注     │
│  📁 项目A │ 👤 账号   │──────────┼───────┼───────┼─────────│
│  📁 项目B │ 🔗 地址   │ test01   │ ●●●● │ 项目A │         │
│  📁 项目C │ ⚙ 配置   │ admin    │ ●●●● │ 项目A │         │
│          │          │──────────┼───────┼───────┼─────────│
│ + 新建   │          │ dev.shop │ url.. │ 项目B │         │
│          │          │──────────┼───────┼───────┼─────────│
│          │          │ redis.cfg│ conf..│ 项目C │         │
│          ├──────────┴───────────────────────────────────────┤
│          │ 状态栏: 项目A · 共 4 条记录                      │
└──────────┴──────────────────────────────────────────────────┘
```

### 交互

| 操作 | 行为 |
|------|------|
| 右键项目 | 菜单：重命名 / 删除 |
| 双击 URL 单元格 | 默认浏览器打开 |
| 右键表格行 | 菜单：编辑 / 删除 / 复制标识名 / 复制内容 |
| Ctrl+F | 聚焦搜索框 |
| Ctrl+N | 新增条目 |
| Escape | 清空搜索 → 收起编辑 → 隐藏窗口 |
| 关闭窗口 | 隐藏到托盘（不退出） |

## 七、启动与初始化流程

```
程序启动
    ↓
互斥锁检查（是否已有实例）
    ↓ 已有实例 → 通知用户 → 退出
无已有实例
    ↓
初始化数据库（创建 data.db + 5 张表 + 预设资源类型）
    ↓
检查 settings 表是否有 password_hash
    ↓ 无 → 弹出 SetupDialog → 设置密码 → 进入
    ↓ 有 → 弹出 AuthDialog → 验证
    ↓ 验证失败(5次) → 强制退出
验证通过
    ↓
读取 config.json（缺失补默认值）
    ↓
创建 TrayIcon + 注册热键
    ↓
主窗口根据 start_minimized 决定是否显示
    ↓
全局热键/托盘唤出 → 如锁定则弹出 AuthDialog
```

## 八、安全设计

| 攻击面 | 防护措施 |
|--------|----------|
| 数据库文件被拷走 | DPAPI 绑定 Windows 用户，其他用户无法解密 |
| 未授权启动程序 | 应用密码（PBKDF2 验证） |
| 暴力破解密码 | 连续 5 次失败强制退出 |
| 内存泄露 | 解密后的值存在 Python 变量中，GC 后释放 |
| 剪贴板泄露 | 复制后需手动粘贴，程序不清理剪贴板 |

## 九、配置文件

路径：`%LocalAppData%\TestTap\config.json`

```json
{
  "HotkeyModifiers": "Control|Shift",
  "HotkeyKey": "T",
  "StartMinimized": false,
  "ConfirmDelete": true,
  "WindowWidth": 900,
  "WindowHeight": 600,
  "ChromePath": ""
}
```

## 十、打包

```bash
pip install pyinstaller
pyinstaller build.spec
```

输出单文件 `dist/TestTap.exe`，约 30-50MB。包含 Python 运行时 + PyQt6 + SQLite，无需额外依赖。
