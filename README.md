# TestTap

> 轻量级 Windows 桌面凭证管理器 — 安全加密存储测试环境账号、URL、配置等敏感信息。全局快捷键一键呼出，搜索即复制。

## 特性

- **搜索优先** — `Ctrl+Shift+T` 全局热键呼出，输入即搜，点击复制
- **安全加密** — 条目值使用 Windows DPAPI 加密，绑定当前 Windows 用户，应用密码使用 PBKDF2+SHA256
- **项目组织** — 条目按项目分组管理，支持多条目标注同一个项目
- **资源类型** — 自定义类型（账号、地址、配置、密钥等），按类型分组展示
- **环境切换** — 测试/生产环境一键切换，条目自动过滤
- **多项目关联** — 一条凭证可同时归属多个项目
- **系统托盘** — 常驻系统托盘，全局热键切换，手动锁定
- **自动更新** — 托盘菜单一键检查更新，自动拉取源码编译替换
- **隐私保护** — 敏感内容默认隐藏，点击切换明文
- **轻量单 exe** — PyInstaller 打包为独立 exe，开箱即用

## 截图

> （待补充）

## 快速开始

### 环境要求

- Windows 10 / Windows 11
- Python 3.10+

### 安装

```bash
pip install -r requirements.txt
python main.py
```

### 首次使用

1. 启动程序，设置应用密码
2. 左侧点击"+ 新建项目"创建项目
3. 右侧点击"+ 新增条目"添加凭证
4. 按 `Ctrl+Shift+T` 随时呼出，搜索并复制凭证

### 构建单 exe

```bash
pip install pyinstaller
pyinstaller build.spec
```

输出在 `dist/TestTap.exe`，约 30-50MB（因包含 Python 运行时）。

## 技术栈

| 层 | 技术 |
|---|---|
| 框架 | PyQt6 |
| 数据库 | SQLite（标准库 `sqlite3`） |
| 条目加密 | Windows DPAPI（`crypt32.dll`） |
| 密码哈希 | PBKDF2 + SHA256（`hashlib`） |
| 全局热键 | Win32 `RegisterHotKey` |
| 打包 | PyInstaller → 单 exe |

## 项目结构

```
TestTap/
├── main.py              # 入口 + 启动流程
├── app/                 # 业务逻辑层
│   ├── database.py      # SQLite CRUD
│   ├── models.py        # 数据模型
│   ├── config.py        # JSON 配置读写
│   ├── crypto.py        # DPAPI 加解密 + PBKDF2
│   ├── hotkey.py        # 全局热键注册
│   └── __init__.py
├── ui/                  # 界面层（PyQt6）
│   ├── main_window.py   # 主窗口
│   ├── sidebar.py       # 项目列表侧栏
│   ├── type_list.py     # 类型筛选列表
│   ├── entry_table.py   # 条目表格
│   ├── entry_card.py    # 旧版条目卡片（保留）
│   ├── entry_panel.py   # 内联编辑面板
│   ├── auth_dialog.py   # 密码验证对话框
│   ├── setup_dialog.py  # 首次设置密码
│   ├── settings_dialog.py# 设置对话框
│   ├── manage_types.py  # 类型管理
│   └── win32_tray.py    # 系统托盘
├── tests/               # 单元测试
├── resources/           # 资源文件（QSS 样式表、图标）
├── docs/                # 文档
└── build.spec           # PyInstaller 打包配置
```

## 设计文档

详见 `docs/` 目录。

## License

[MIT](LICENSE)
