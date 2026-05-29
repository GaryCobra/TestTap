# TestTap 设计文档

## 一、项目概述

**名称**：TestTap  
**类型**：Windows 桌面工具（系统托盘常驻）  
**核心功能**：加密存储测试环境 URL + 账号密码 + 配置文本，项目化组织，全局快捷键呼出搜索，一键复制/打开  
**目标**：轻量（exe < 10MB）、低内存（< 40MB）、无外部运行时依赖、双击即用  
**用户场景**：按项目（如"商城A项目"）组织资源，每条资源属于"账号/地址/配置"等用户自建类型，支持多项目关联

---

## 二、技术栈

| 项 | 选型 | 理由 |
|---|---|---|
| 框架 | .NET 8 WinForms | 开发快、体积小、够用 |
| 发布方式 | NativeAOT（单 exe） | 无运行时依赖，双击即用 |
| 数据库 | SQLite（`Microsoft.Data.Sqlite`） | 嵌入式，零配置 |
| 条目数据加密 | Windows DPAPI `CurrentUser` | 绑定当前 Windows 用户，无密钥管理 |
| 应用密码 | PBKDF2 + SHA256 + 随机盐（16字节） | 防暴力破解 |
| 全局热键 | `RegisterHotKey` + `WndProc` | 系统级响应 |
| 配置 | JSON 文件（`%AppData%\TestTap\config.json`） | 手动编辑，带注释 |
| 剪贴板 | `Clipboard.SetText` | 直接写入 |

**关键指标**：单 exe < 10MB，空闲内存 < 40MB，单实例运行。

---

## 三、数据模型

### 3.1 总览

```
┌─────────────────┐     ┌───────────────────┐     ┌──────────────────┐
│    projects     │     │  entry_projects   │     │     entries      │
├─────────────────┤     ├───────────────────┤     ├──────────────────┤
│ Id              │──┐  │ EntryId (FK)     │  ┌──│ Id               │
│ Name            │  │  │ ProjectId (FK)   │──┘  │ EntryKey         │
│ Description     │  │  │ SortOrder        │     │ Value (DPAPI加密)│
│ CreatedAt       │  │  │(联合主键)         │     │ ResourceTypeId   │
│ SortOrder       │  └──┘                   │     │ Notes            │
└─────────────────┘                          │     │ CreatedAt        │
                                             │     │ UpdatedAt        │
┌──────────────────────┐                    │     └──────────────────┘
│   resource_types     │                    │
├──────────────────────┤                    │
│ Id                   │←───────────────────┘
│ Name                 │
│ CreatedAt            │
└──────────────────────┘
```

### 3.2 表定义

#### `projects`

| 字段 | 类型 | 说明 |
|------|------|------|
| Id | INTEGER PRIMARY KEY AUTOINCREMENT | |
| Name | TEXT NOT NULL UNIQUE | 项目名（如"商城A项目"） |
| Description | TEXT | 备注 |
| CreatedAt | TEXT NOT NULL | ISO 8601 |
| SortOrder | INTEGER NOT NULL DEFAULT 0 | 左侧列表排序 |

#### `resource_types`

| 字段 | 类型 | 说明 |
|------|------|------|
| Id | INTEGER PRIMARY KEY AUTOINCREMENT | |
| Name | TEXT NOT NULL UNIQUE | 类型名（账号/地址/配置/密钥...） |
| CreatedAt | TEXT NOT NULL | |

用户可自由新增类型。预置种子数据：账号、地址、配置。

#### `entries`

| 字段 | 类型 | 说明 |
|------|------|------|
| Id | INTEGER PRIMARY KEY AUTOINCREMENT | |
| EntryKey | TEXT NOT NULL | 标识名（如登录ID、环境名称、配置类型名） |
| Value | TEXT NOT NULL | 具体内容（DPAPI 加密后 Base64 存储） |
| ResourceTypeId | INTEGER NOT NULL REFERENCES resource_types(Id) | |
| Notes | TEXT | 备注 |
| CreatedAt | TEXT NOT NULL | |
| UpdatedAt | TEXT NOT NULL | |

#### `entry_projects`（多对多关联）

| 字段 | 类型 | 说明 |
|------|------|------|
| EntryId | INTEGER NOT NULL REFERENCES entries(Id) ON DELETE CASCADE | |
| ProjectId | INTEGER NOT NULL REFERENCES projects(Id) ON DELETE CASCADE | |
| SortOrder | INTEGER NOT NULL DEFAULT 0 | 条目在项目内的排序 |

联合主键：(EntryId, ProjectId)

---

## 四、加密策略

### 4.1 两层加密

| 层级 | 保护对象 | 算法 | 密钥来源 |
|------|----------|------|----------|
| **条目数据** | entries.Value | DPAPI `CurrentUser` | Windows 当前用户身份 |
| **应用密码** | 防止未授权访问程序 | PBKDF2 + SHA256 | 用户输入的主密码 |

### 4.2 条目数据加解密

```csharp
// 加密（存入前）
byte[] plainBytes = Encoding.UTF8.GetBytes(value);
byte[] encrypted = ProtectedData.Protect(plainBytes, null, DataProtectionScope.CurrentUser);
string encryptedBase64 = Convert.ToBase64String(encrypted);

// 解密（读取后）
byte[] encrypted = Convert.FromBase64String(encryptedBase64);
byte[] plainBytes = ProtectedData.Unprotect(encrypted, null, DataProtectionScope.CurrentUser);
return Encoding.UTF8.GetString(plainBytes);
```

所有 entry 的 Value 字段统一加密。DPAPI 绑定当前 Windows 用户，换用户或数据库文件被拷走均无法解密。

### 4.3 应用密码（PBKDF2）

```csharp
private const int Iterations = 100000;  // .NET 8 默认推荐值
private const int HashSize = 32;        // 256 bits
private const int SaltSize = 16;        // 128 bits

public static (string hash, string salt) CreateHash(string password)
{
    byte[] salt = RandomNumberGenerator.GetBytes(SaltSize);
    byte[] hash = Rfc2898DeriveBytes.Pbkdf2(
        password, salt, Iterations, HashAlgorithmName.SHA256, HashSize);
    return (Convert.ToBase64String(hash), Convert.ToBase64String(salt));
}

public static bool VerifyPassword(string password, string storedHash, string storedSalt)
{
    byte[] salt = Convert.FromBase64String(storedSalt);
    byte[] hash = Rfc2898DeriveBytes.Pbkdf2(
        password, salt, Iterations, HashAlgorithmName.SHA256, HashSize);
    return Convert.ToBase64String(hash) == storedHash;
}
```

### 4.4 应用密码流程

#### 首次启动（无密码记录）
1. 检测 `settings` 表无 `password_hash`
2. 弹出**设置密码窗口**（SetupForm）
3. 用户输入密码 + 确认密码，动态显示强度
4. 生成随机盐 → PBKDF2 哈希 → 存入 `settings` 表
5. 进入主程序

#### 后续启动
1. 弹出**密码验证窗口**（AuthForm）
2. 用户输入密码，验证通过后进入主程序
3. 连续失败 5 次 → 强制退出应用（防暴力破解）
4. 锁定期间（3分钟）再次启动 → 直接提示退出

#### 密码强度规则

| 等级 | 规则 | 允许使用 |
|------|------|----------|
| 弱 | 长度 < 6 | 不允许 |
| 中 | 长度 ≥ 6 且包含字母+数字 | 允许 |
| 强 | 长度 ≥ 8 且包含大小写+数字+特殊字符 | 允许 |

#### 忘记密码
- 不提供密码找回（本地工具，找回 = 安全漏洞）
- 如需重置：手动删除 `%AppData%\TestTap\data.db` 重新初始化（原数据全部丢失）

---

## 五、界面设计

### 5.1 主窗口（MainForm）

```
 ┌──────────────────────────────────────────────────────────┐
 │ TestTap                                     [—][□][×]   │
 ├───────────────┬──────────────────────────────────────────┤
 │ 🔍 搜索...    │  商城A项目                  [管理类型]  │
 │───────────────│ ──────────────────────────────────────── │
 │ 📁 项目       │                                          │
 │               │  ▾ 账号  [⋮]                    [+新增]  │
 │ ▸ 商城A项目   │    ID: test01    ●●●●●●●●  [右键菜单]   │
 │   B项目后台   │    ID: admin     ●●●●●●●●  [右键菜单]   │
 │   C项目API    │    ID: merchant  ●●●●●●●●  [右键菜单]   │
 │               │                                          │
 │  [全部条目]   │  ▾ 地址  [⋮]                    [+新增]  │
 │               │    测试环境   dev.shop.com     [右键菜单] │
 │               │    测试APP    app-dev.shop.    [右键菜单] │
 │               │    测试BPM    bpm-dev.shop     [右键菜单] │
 │──────────────│                                          │
 │ [+ 新项目]    │  ▾ 配置  [⋮]                    [+新增]  │
 │               │    BPM配置   (3行文本预览...)   [右键菜单] │
 │               │                                          │
 ├───────────────┴──────────────────────────────────────────┤
 │ 状态栏: 商城A项目 · 账号3 地址3 配置1 · 共7条            │
 └──────────────────────────────────────────────────────────┘
```

**关键交互**：
- **左侧**：项目列表（点击切换）+ 全局搜索框
- **右侧**：按资源类型分组的折叠面板，每个面板内条目列表
- **右键条目** → 弹出菜单：复制 / 编辑 / 删除
- **双击地址类型条目** → 默认浏览器打开 URL
- **拖拽**：条目在面板内可拖拽排序
- **[全部条目]**：跨项目全局浏览模式
- **[管理类型]**：打开 ManageTypesForm 管理资源类型列表
- **关闭按钮 (X)**：隐藏到托盘，不退出程序

**MainForm 尺寸**：初始 700×500，可调整大小，最小 500×350。

### 5.2 新增/编辑条目窗口（EntryForm）

```
 ┌───────────────────────────────────────┐
 │  新增条目     [×]                      │
 ├───────────────────────────────────────┤
 │                                       │
 │  资源类型: [账号        ▾]   [+新类型] │
 │                                       │
 │  标识名:   [test01______________]      │
 │                                       │
 │  内容:     [●●●●●●___________] [👁]   │
 │                                       │
 │  关联项目:  ☑ 商城A项目                │
 │             ☐ B项目后台                 │
 │             ☐ C项目API                  │
 │                                       │
 │  备注:     [______________________]    │
 │                                       │
 ├───────────────────────────────────────┤
 │              [保存]  [取消]            │
 └───────────────────────────────────────┘
```

- 资源类型下拉框，支持手动输入不存在的类型名 → 自动创建新类型
- 标识名必填，内容必填
- 关联项目多选：条目可同时挂到多个项目下
- 编辑时自动加载已有数据

### 5.3 资源类型管理窗口（ManageTypesForm）

小窗口列出所有已有类型，支持重命名和删除（删除类型时其下条目一并删除）。

### 5.4 项目右键菜单

```
 ┌──────────────┐
 │  📝 重命名   │
 │  🗑️ 删除     │
 └──────────────┘
```

### 5.5 条目右键菜单

```
 ┌──────────────┐
 │  📋 复制     │
 │  ✏️ 编辑     │
 │  🗑️ 删除     │
 └──────────────┘
```

复制：将 `EntryKey` 和 `Value`（解密后）以 `标识名\t内容` 格式复制到剪贴板。

### 5.6 密码设置窗口（SetupForm）

- 新密码输入 + 确认密码输入
- 实时密码强度提示（弱/中/强）
- 强度为弱时不允许确认
- 取消即退出程序

### 5.7 密码验证窗口（AuthForm）

- 密码输入框 + 确定 / 退出按钮
- 错误提示（"密码错误，还剩 X 次尝试"）
- 5 次失败后强制退出

### 5.8 修改密码窗口（ChangePasswordForm）

- 旧密码 + 新密码 + 确认新密码
- 验证旧密码正确后才更新

---

## 六、全局快捷键

| 项 | 设定 |
|---|---|
| 默认热键 | `Ctrl + Shift + T` |
| 注册方式 | `RegisterHotKey` + `WndProc` 处理 `WM_HOTKEY` |
| 行为 | 主窗口可见→隐藏；隐藏→显示并聚焦搜索框 |
| 超时锁定状态 | 先弹出 AuthForm 验证，通过后再显示 |
| 注册失败 | 弹窗提示"快捷键冲突"，程序继续运行（仅热键不可用） |
| 注销时机 | 程序退出前、主窗口销毁时确保注销 |

### 热键 ID

只注册一个热键，ID = 1。修饰键：`MOD_CONTROL | MOD_SHIFT`，主键：`Keys.T`。可在配置文件中修改。

---

## 七、系统托盘（NotifyIcon）

- **图标**：嵌入资源 `.ico`
- **工作方式**：
  - 关闭按钮（X）→ 隐藏到托盘
  - 双击托盘图标 → 显示主窗口
  - 右键托盘图标 → 显示菜单

**托盘右键菜单**：
- 显示主窗口
- 锁定（立即锁定，需重新输入应用密码）
- 退出（确认弹窗后退出程序）

---

## 八、自动锁定

| 配置项 | 默认值 | 说明 |
|--------|--------|------|
| `auto_lock_timeout_minutes` | 15 | 无操作后自动锁定，0=禁用 |

**实现**：以 Timer 每秒检查。监听主窗口的鼠标移动和按键事件，超时后隐藏主窗口。下次通过热键或托盘唤出时先弹出 AuthForm。

---

## 九、配置文件 `config.json`

路径：`%AppData%\TestTap\config.json`

```jsonc
{
  // 快捷键：修饰键组合 (Control|Shift|Alt|Windows)，主键字符
  "hotkey": {
    "modifiers": "Control|Shift",
    "key": "T"
  },

  // 自动锁定：无操作多少分钟后锁定，0=禁用
  "auto_lock_timeout_minutes": 15,

  // 启动后直接最小化到托盘，不显示主窗口
  "start_minimized": true,

  // 删除条目或项目时弹确认框
  "confirm_delete": true,

  // 主窗口初始尺寸（像素）
  "window_width": 700,
  "window_height": 500
}
```

JSON 注释使用 `//`。程序启动时读取，缺失的配置项使用代码中的默认值。

---

## 十、启动与初始化流程

```
程序启动
    ↓
互斥锁检查（是否已有实例）
    ↓ 已有实例 → 激活已有窗口 → 退出
无已有实例
    ↓
初始化数据库（检查/创建 data.db + 四表 + 预设资源类型种子数据）
    ↓
检查 settings 表是否有 password_hash
    ↓ 无 → 弹出 SetupForm → 密码设置 → 进入主程序
    ↓ 有 → 弹出 AuthForm → 验证通过 → 进入主程序
    ↓ 验证失败（5次）→ 强制退出
验证通过后，重置 failed_attempts = 0，清除 lock_until
    ↓
读取 config.json（缺失补默认值）
    ↓
创建 NotifyIcon + 注册热键
    ↓
主窗口根据 start_minimized 决定是否显示（默认隐藏，仅托盘）
    ↓
全局快捷键或托盘图标唤出 → 检查自动锁定状态 → 如锁定则弹出 AuthForm
```

---

## 十一、项目文件结构

```
TestTap/
├── TestTap.csproj
├── Program.cs                    # 入口 + Mutex + 启动流程
├── Forms/
│   ├── AuthForm.cs               # 密码验证
│   ├── SetupForm.cs              # 首次设置密码
│   ├── MainForm.cs               # 主窗口（项目列表 + 类型面板 + 条目）
│   ├── EntryForm.cs              # 新增/编辑条目
│   ├── ManageTypesForm.cs        # 管理资源类型
│   └── ChangePasswordForm.cs     # 修改密码
├── Data/
│   ├── DatabaseHelper.cs         # SQLite 初始化 + CRUD
│   └── Models.cs                 # 实体类
├── Security/
│   ├── PasswordHasher.cs         # PBKDF2 哈希
│   └── DpapiEncryption.cs        # DPAPI 加解密
├── Helpers/
│   ├── HotkeyManager.cs          # 注册/注销热键
│   ├── ConfigManager.cs          # 配置文件读写
│   └── AutoLockManager.cs        # 超时锁定
└── Resources/
    └── tray_icon.ico
```

---

## 十二、错误处理原则

- 轻量工具原则：不写日志文件
- 所有异常通过 `MessageBox.Show` 展示给用户
- 数据库操作统一的 try-catch，失败时提示"数据库错误，请检查"
- DPAPI 解密失败时提示"数据解密失败，可能是用户环境变更导致"
- 热键注册失败弹一次提示，不再重复

---

## 十三、实现优先级

| 优先级 | 模块 | 说明 |
|--------|------|------|
| P0 | DatabaseHelper + Models | 四表初始化 + CRUD |
| P0 | DpapiEncryption + PasswordHasher | 加密模块 |
| P0 | Program.cs + Mutex | 入口和单实例 |
| P0 | AuthForm + SetupForm | 密码验证和设置 |
| P1 | MainForm | 项目列表 + 类型折叠面板 + 条目列表 |
| P1 | EntryForm | 新增/编辑 + 多项目关联 |
| P1 | ConfigManager | 配置文件读写 |
| P1 | HotkeyManager | 全局快捷键 |
| P2 | 右键菜单 | 复制/编辑/删除 |
| P2 | ManageTypesForm | 类型管理 |
| P2 | ChangePasswordForm | 修改密码 |
| P2 | 拖拽排序 | SortOrder 持久化 |
| P3 | AutoLockManager | 超时锁定 |
