# 自动更新功能

**日期:** 2026-06-06
**状态:** 设计已批准
**框架:** Python 3 + PyQt6

## 概述

为 TestTap 增加自动更新功能：通过 GitHub API 检测最新 commit，有更新时自动拉取源码、编译新 exe 并自动替换重启。

## 方案

**方案 A：内联更新器**

单模块 `app/updater.py`，批处理脚本替换 exe，逻辑集中。

---

## 1. 版本信息嵌入

新增 `app/version.py`，在构建时自动生成：

```python
# 由构建脚本自动生成
CURRENT_COMMIT = "a518b89..."
CURRENT_TIMESTAMP = "2026-06-06T12:00:00"
```

生成方式：运行 `python scripts/generate_version.py`（内部调用 `git rev-parse HEAD`）。

## 2. 更新器模块 `app/updater.py`

| 方法 | 功能 |
|------|------|
| `check_update()` | 查询 GitHub API，返回 `(has_update, latest_sha)` |
| `perform_update(latest_sha)` | 下载源码 → 编译 → 替换 → 重启 |

### check_update 流程

```
GET https://api.github.com/repos/GaryCobra/TestTap/commits/master
→ 解析 JSON 获取 sha 字段
→ 与 app.version.CURRENT_COMMIT 比较
→ 返回 (True/False, latest_sha)
```

### perform_update 流程

| 步骤 | 实现 |
|------|------|
| 克隆源码 | `subprocess.run(["git", "clone", repo_url, temp_dir])` |
| 编译 | `subprocess.run([sys.executable, "-m", "PyInstaller", "build.spec"], cwd=temp_dir)` |
| 写替换脚本 | 生成 `replace.bat`，延迟等待后复制 exe 并重启 |
| 启动脚本 | `subprocess.Popen(["replace.bat"])` |
| 退出 | `QApplication.quit()` |

### replace.bat 模板

```bat
@echo off
timeout /t 3 /nobreak >nul
copy /Y "%TEMP_DIR%\dist\TestTap.exe" "%APP_DIR%\TestTap.exe"
rmdir /S /Q "%TEMP_DIR%"
start "" "%APP_DIR%\TestTap.exe"
del "%~f0"
```

## 3. UI 集成

在系统托盘菜单新增"检查更新"项：

```
托盘菜单：
├── 显示主窗口
├── ─────────
├── 锁定
├── 检查更新    ← 新增
├── ─────────
├── 设置
├── ─────────
└── 退出
```

交互流程：
1. 点击「检查更新」→ `Updater.check_update()`
2. 已是最新 → `QMessageBox.information("已是最新版本")`
3. 发现新版本 → `QMessageBox.question("发现新版本，是否立即更新？")`
4. 确认 → 进度提示 → 后台执行 → 替换 exe → 自动重启

## 4. 受影响的文件

| 文件 | 改动类型 | 说明 |
|------|---------|------|
| `app/version.py` | **新增** | 构建时生成的版本信息 |
| `scripts/generate_version.py` | **新增** | 生成 version.py 的脚本 |
| `app/updater.py` | **新增** | 更新器核心模块 |
| `main.py` | 修改 | 托盘菜单添加"检查更新"项 |

## 5. 不受影响范围

- 数据模型 (`models.py`) 无变化
- 数据库 (`database.py`) 无变化
- 其他 UI 组件 (`sidebar.py`、`entry_table.py` 等) 无变化
- 配置 (`config.py`) 无变化
