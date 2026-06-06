# 自动更新功能 — 实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 为 TestTap 增加自动更新功能：GitHub API 检测最新 commit → 拉取源码 → 编译 → 替换 exe → 自动重启

**Architecture:** 新增 `app/updater.py`（更新器核心模块）和 `scripts/generate_version.py`（构建时版本生成）；修改 `main.py` 托盘菜单；构建前自动注入当前 commit hash。

**Tech Stack:** Python 3 + PyQt6 + GitHub API + PyInstaller

---

### Task 1: 创建版本生成脚本

**Files:**
- Create: `scripts/generate_version.py`
- Create: `scripts/__init__.py`

- [ ] **Step 1: 创建 `scripts/` 目录和生成脚本**

`scripts/generate_version.py`:

```python
import subprocess
import os

OUTPUT_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "app")
OUTPUT_FILE = os.path.join(OUTPUT_DIR, "version.py")


def main():
    commit = subprocess.run(
        ["git", "rev-parse", "--short", "HEAD"],
        capture_output=True, text=True, cwd=os.path.dirname(OUTPUT_DIR)
    ).stdout.strip()

    timestamp = subprocess.run(
        ["git", "log", "-1", "--format=%cd", "--date=iso"],
        capture_output=True, text=True, cwd=os.path.dirname(OUTPUT_DIR)
    ).stdout.strip()

    content = f'''"""Auto-generated version info. DO NOT EDIT."""
CURRENT_COMMIT = "{commit}"
CURRENT_TIMESTAMP = "{timestamp}"
'''

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write(content)

    print(f"Generated {OUTPUT_FILE}: commit={commit}")


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: 验证**

```bash
python scripts/generate_version.py
cat app/version.py
```

预期输出包含当前 git commit hash。

---

### Task 2: 创建 `app/updater.py` 更新器模块

**Files:**
- Create: `app/updater.py`

- [ ] **Step 1: 实现 `Updater` 类**

```python
import os
import subprocess
import tempfile
import json
import urllib.request
import urllib.error
import sys

from PyQt6.QtWidgets import QWidget, QMessageBox
from PyQt6.QtCore import QCoreApplication

from app import version


REPO = "GaryCobra/TestTap"
GITHUB_API = f"https://api.github.com/repos/{REPO}/commits/master"


class Updater:
    def __init__(self, parent: QWidget):
        self._parent = parent

    def check_update(self) -> tuple[bool, str | None]:
        try:
            req = urllib.request.Request(GITHUB_API)
            req.add_header("Accept", "application/vnd.github.v3+json")
            req.add_header("User-Agent", "TestTap-Updater")
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            latest_sha = data.get("sha", "")
            if not latest_sha:
                return False, None
            has_update = latest_sha != version.CURRENT_COMMIT
            return has_update, latest_sha
        except Exception:
            return False, None

    def perform_update(self, latest_sha: str):
        reply = QMessageBox.question(
            self._parent, "发现更新",
            "发现新版本，是否立即更新？\n\n"
            f"当前版本: {version.CURRENT_COMMIT[:8]}\n"
            f"最新版本: {latest_sha[:8]}\n\n"
            "更新将自动拉取源码、编译并替换当前程序。",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        temp_dir = tempfile.mkdtemp(prefix="TestTap-update-")
        app_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

        try:
            QMessageBox.information(
                self._parent, "更新中",
                "正在拉取最新源码并编译，请稍候...\n\n完成后将自动重启。"
            )

            repo_url = f"https://github.com/{REPO}.git"
            result = subprocess.run(
                ["git", "clone", "--depth", "1", repo_url, temp_dir],
                capture_output=True, text=True, timeout=120
            )
            if result.returncode != 0:
                raise RuntimeError(f"git clone failed: {result.stderr}")

            result = subprocess.run(
                [sys.executable, "-m", "PyInstaller", "build.spec"],
                cwd=temp_dir, capture_output=True, text=True, timeout=300
            )
            if result.returncode != 0:
                raise RuntimeError(f"build failed: {result.stderr}")

            new_exe = os.path.join(temp_dir, "dist", "TestTap.exe")
            if not os.path.exists(new_exe):
                raise RuntimeError("编译产物未找到")

            bat_content = (
                f'@echo off\n'
                f'timeout /t 3 /nobreak >nul\n'
                f'copy /Y "{new_exe}" "{app_dir}\\dist\\TestTap.exe"\n'
                f'rmdir /S /Q "{temp_dir}"\n'
                f'start "" "{app_dir}\\dist\\TestTap.exe"\n'
                f'del "%~f0"\n'
            )
            bat_path = os.path.join(app_dir, "_update.bat")
            with open(bat_path, "w", encoding="utf-8") as f:
                f.write(bat_content)

            subprocess.Popen([bat_path], shell=True)
            QCoreApplication.quit()

        except Exception as e:
            QMessageBox.warning(
                self._parent, "更新失败",
                f"自动更新失败:\n{e}\n\n请手动从 GitHub 拉取最新代码。"
            )
            for d in [temp_dir, bat_path]:
                if os.path.isdir(d):
                    import shutil
                    shutil.rmtree(d, ignore_errors=True)
                elif os.path.isfile(d):
                    os.remove(d)
```

---

### Task 3: 修改 `main.py` — 添加检查更新菜单项

**Files:**
- Modify: `main.py`

- [ ] **Step 1: 在 `setup_tray()` 中添加"检查更新"菜单项**

在 `main.py` 中：

```python
# 文件顶部添加导入
from app.updater import Updater

# 在 setup_tray() 函数中，在"锁定"和分隔线之间添加：
def setup_tray(window, icon_path):
    # ... 已有代码 ...
    tray.add_action("锁定", lambda: on_lock(window))

    # === 新增：检查更新 ===
    def on_check_update():
        updater = Updater(window)
        has_update, latest_sha = updater.check_update()
        if has_update and latest_sha:
            updater.perform_update(latest_sha)
        else:
            from PyQt6.QtWidgets import QMessageBox
            from app import version
            QMessageBox.information(
                window, "检查更新",
                f"已是最新版本。\n当前版本: {version.CURRENT_COMMIT[:8]}"
            )

    tray.add_action("检查更新", on_check_update)
    # === 结束 ===

    tray.add_separator()
    # ... 后续代码 ...
```

- [ ] **Step 2: 在 `main()` 函数中启动时调用版本生成**

```python
def main():
    # 生成版本信息（开发环境）
    if not os.path.exists(os.path.join(os.path.dirname(__file__), "app", "version.py")):
        subprocess.run([sys.executable, "scripts/generate_version.py"], cwd=os.path.dirname(__file__))
```

---

### Task 4: 验证与构建

- [ ] **Step 1: 验证导入**

```bash
python -c "from app.updater import Updater; print('OK')"
python -c "from app import version; print(version.CURRENT_COMMIT)"
```

- [ ] **Step 2: 构建 exe**

```bash
python scripts/generate_version.py
pyinstaller build.spec
```

- [ ] **Step 3: 提交并推送**

```bash
git add app/version.py app/updater.py scripts/ main.py
git commit -m "feat: add auto-update via GitHub commit check"
git push
```
