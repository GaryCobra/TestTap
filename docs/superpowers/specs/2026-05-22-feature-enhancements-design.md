# 功能增强设计：侧边栏折叠 / 类型感知表单 / 环境标签 / 图标

## 概述

在现有 TestTap PyQt6 版本基础上，做四项功能增强：侧边栏项目折叠、条目表单根据资源类型动态切换字段、引入测试/生产环境标签、以及固化的内置资源类型保护。

## 1. 侧边栏折叠

### 当前
- 扁平 `QListWidget`，项目竖向排列
- 项目多时列表很长，无折叠机制

### 改造
- 将 `QListWidget` 替换为 `QTreeWidget`
- 每个项目作为一级节点，可展开/折叠（点击箭头或双击项目名）
- 展开后直接显示两个子项："测试环境" 和 "生产环境"
- 点击环境子项时，右侧仅显示该环境下的条目（相当于预筛选）
- "全部" 项目始终固定在顶部
- 新建项目默认展开

### 数据关联
- 环境子项不关联独立数据表，仅作为 UI 快捷筛选
- 点击环境子项 → 同时设置项目筛选 + 切换右侧 tab 到对应环境
- "全部" 节点选中时：显示所有项目 + 当前 tab 环境筛选

## 2. 类型感知条目表单

### 当前
- 所有资源类型共用"标识名、内容、备注"三个输入框

### 改造
当用户在编辑面板中选择资源类型时，字段标签和输入类型动态切换：

| 资源类型 | 字段1 | 字段2 | 字段3 | 备注 |
|---------|-------|-------|-------|------|
| 账号 | 账户名 (`QLineEdit`) | 密码 (`QLineEdit`, Password掩码) | 备注 | 密码字段显示 `••••••` |
| 地址 | 网站名 (`QLineEdit`) | URL (`QLineEdit`) | 备注 | URL 可复制/打开 |
| 配置 | 配置项 (`QLineEdit`) | 内容 (`QLineEdit`) | 备注 | — |
| 用户自定义 | 标识名 (`QLineEdit`) | 内容 (`QLineEdit`) | 备注 | 保持现有逻辑 |

### 数据存储
- 数据库表不变，字段1→`EntryKey`，字段2→`Value`，字段3→`Notes`
- 密码字段加密后存入 `Value`，其余字段同样按现有加密逻辑处理
- 密码字段在卡片上显示为 `••••••` 而非明文

### 卡片展示
- 账号类型：显示账户名、密码掩码（`••••••`）、备注
- 地址类型：显示网站名、URL（可双击打开）、备注
- 配置类型：显示配置项、内容、备注
- 用户自定义：显示标识名、内容、备注（现有逻辑不变）

### 卡片点击行为（按资源类型）
| 类型 | 单击（复制） | 双击 |
|------|------------|------|
| 账号 | 账户名 | 复制密码 |
| 地址 | 网站名 | 浏览器打开 URL |
| 配置 | 配置项 | 复制内容 |
| 用户自定义 | 标识名 | 复制内容 |

## 3. 测试/生产环境标签

### 数据模型
- `entries` 表新增 `Environment TEXT` 列，默认值 `"测试"`
- 可选值：`"测试"`、`"生产"`
- 无需新建 `environments` 表

### 数据库迁移
- `DatabaseHelper.initialize()` 中需判断列是否存在（通过 `PRAGMA table_info(entries)`），不存在则执行 `ALTER TABLE entries ADD COLUMN Environment TEXT NOT NULL DEFAULT '测试'`
- 首次迁移时，已有条目的 Environment 自动设为 `"测试"`（向后兼容）
- `models.py` 中 `Entry` dataclass 增加 `environment: str = "测试"`

### 右侧 Tab 切换
- 右侧内容区顶部改为 `QTabWidget`，两个标签页：`[ 测试 ]`、`[ 生产 ]`
- 每个 tab 共享搜索框、类型筛选，但按 `entries.Environment` 过滤显示
- 切换 tab 时重新查询当前项目+当前环境的条目
- 搜索、类型筛选仅影响当前 tab 的显示结果
- 当前选中的项目不变，仅环境筛选条件变化

### 数据库查询调整
- `search_entries()` 和 `get_entries_by_project()` 新增 `environment: Optional[str]` 参数
- 调用方根据当前 tab 传入 `"测试"` 或 `"生产"`；传 `None` 则不过滤
- 删除旧条目时同时清理 `entry_projects` 关联（现有逻辑不变）

### 条目创建/编辑
- 编辑面板底部新增"环境"选项：两个 radio button（测试 / 生产），默认选中"测试"
- 保存时写入 `entries.Environment`

### 侧边栏联动
- 侧边栏展开项目后显示的"测试环境""生产环境"子项，点击时右侧自动切换对应 tab 并筛选该项目

## 4. 资源类型保护

### 内置类型
- 三个内置类型不可删除：账号、地址、配置
- `ManageTypesDialog` 中这三项的删除按钮置灰（`setEnabled(False)`）
- 数据库层 `delete_resource_type()` 不拦截（仅在 UI 层做防护）

### 用户自定义类型
- 用户可自由增删
- 删除时同时删除该类型下的所有条目（现有逻辑不变）

## 5. 应用图标

- 用 https://www.iconfont.cn/collections/detail?cid=19238 中的图标替换当前程序化生成的蓝色 "T" 图标
- 从该图标库选择一个钥匙/密码管理风格的图标，生成 `.ico` 文件
- 放置于 `resources/app.ico`
- `main.py` 中从文件加载：`QIcon("resources/app.ico")`
- PyInstaller `build.spec` 中通过 `datas` 包含该文件

## 文件变更清单

| 文件 | 变更 |
|------|------|
| `app/database.py` | `initialize()` 加 migration；新增 `get_entries_by_environment()` 等方法 |
| `app/models.py` | `Entry` 加 `environment` 字段 |
| `ui/sidebar.py` | 改为 `QTreeWidget`，每个项目下挂"测试环境""生产环境"子项 |
| `ui/entry_panel.py` | 字段标签/类型根据资源类型动态切换；新增环境 radio button |
| `ui/entry_card.py` | 卡片展示适配类型感知（密码掩码、URL 可点击等） |
| `ui/main_window.py` | 右侧改为 `QTabWidget`；tab 切换联动筛选 |
| `ui/manage_types.py` | 内置类型删除按钮置灰 |
| `main.py` | 无变更 |
| `resources/icon.ico` | 新增应用图标 |

## 不包含的范围

- 不做自定义字段系统（用户自定义类型仍用通用字段）
- 不做环境配置界面（测试/生产固定，不支持改名或新增）
- 不做批量编辑
