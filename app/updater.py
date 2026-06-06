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
        app_dir = os.path.dirname(os.path.abspath(sys.argv[0]))
        bat_path = ""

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
            import shutil
            for p in [temp_dir, bat_path]:
                if os.path.isdir(p):
                    shutil.rmtree(p, ignore_errors=True)
                elif os.path.isfile(p):
                    try:
                        os.remove(p)
                    except Exception:
                        pass
