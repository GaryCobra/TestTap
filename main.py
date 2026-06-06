import sys
import os
import traceback
from PyQt6.QtWidgets import QApplication, QMessageBox
from PyQt6.QtCore import Qt

from app.database import DatabaseHelper
from app.config import ConfigManager
from app.hotkey import register, unregister
from app.updater import Updater
from app import version
from ui.main_window import MainWindow, HotkeyEventFilter
from ui.win32_tray import TrayIcon
from ui.auth_dialog import AuthDialog
from ui.setup_dialog import SetupDialog
from ui.settings_dialog import SettingsDialog

APP_DATA_DIR = os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "TestTap")
DB_PATH = os.path.join(APP_DATA_DIR, "data.db")
CONFIG_PATH = os.path.join(APP_DATA_DIR, "config.json")
STYLE_PATH = os.path.join(os.path.dirname(__file__), "resources", "style.qss")


def excepthook(exc_type, exc_value, exc_tb):
    msg = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
    try:
        QMessageBox.critical(None, "Python 异常", msg)
    except Exception:
        sys.stderr.write(msg)

sys.excepthook = excepthook


def main():
    os.makedirs(APP_DATA_DIR, exist_ok=True)

    db = DatabaseHelper(DB_PATH)
    db.initialize()

    config = ConfigManager.load(CONFIG_PATH)

    stored_chrome = db.get_setting("chrome_path")
    if stored_chrome:
        config.chrome_path = stored_chrome

    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

    from PyQt6.QtGui import QIcon, QPixmap, QPainter, QColor, QFont

    icon_path = os.path.join(os.path.dirname(__file__), "resources", "app.ico")
    if not os.path.exists(icon_path):
        icon_path = os.path.join(os.path.dirname(__file__), "resources", "app_icon.png")

    if os.path.exists(icon_path):
        app_icon = QIcon(icon_path)
    else:
        pixmap = QPixmap(32, 32)
        pixmap.fill(QColor("#2d7ff9"))
        painter = QPainter(pixmap)
        painter.setPen(QColor("white"))
        font = QFont("Segoe UI", 18, QFont.Weight.Bold)
        painter.setFont(font)
        painter.drawText(pixmap.rect(), 0x0084, "T")
        painter.end()
        app_icon = QIcon(pixmap)
    app.setWindowIcon(app_icon)

    if os.path.exists(STYLE_PATH):
        with open(STYLE_PATH, 'r', encoding='utf-8') as f:
            app.setStyleSheet(f.read())

    password_hash = db.get_setting("password_hash")
    if password_hash is None:
        setup_dlg = SetupDialog(db)
        if setup_dlg.exec() != SetupDialog.DialogCode.Accepted:
            return

    auth_dlg = AuthDialog(db)
    if auth_dlg.exec() != AuthDialog.DialogCode.Accepted:
        return

    try:
        window = MainWindow(db, config)
        print(f"[DEBUG] MainWindow created", flush=True)

        def on_lock():
            window._locked = True
            window.hide()

        def on_exit():
            unregister(int(window.winId()))
            QApplication.quit()

        def on_check_update():
            updater = Updater(window)
            has_update, latest_sha = updater.check_update()
            if has_update and latest_sha:
                updater.perform_update(latest_sha)
            else:
                QMessageBox.information(
                    window, "检查更新",
                    f"已是最新版本。\n当前版本: {version.CURRENT_COMMIT[:8]}"
                )

        def on_settings():
            dlg = SettingsDialog(db, config, window)
            dlg.exec()

        tray = TrayIcon(icon_path, main_window=window)
        tray.add_action("显示主窗口", window.show_and_focus_search)
        tray.add_action("锁定", on_lock)
        tray.add_action("检查更新", on_check_update)
        tray.add_separator()
        tray.add_action("设置", on_settings)
        tray.add_separator()
        tray.add_action("退出", on_exit)
        print(f"[DEBUG] Menu actions added, calling tray.show()...", flush=True)
        tray.show()
        print(f"[DEBUG] Tray show() done", flush=True)

        hotkey_filter = HotkeyEventFilter(window)
        app.installNativeEventFilter(hotkey_filter)
        print(f"[DEBUG] HotkeyFilter installed", flush=True)

        if not register(int(window.winId()), config.hotkey_modifiers, config.hotkey_key):
            QMessageBox.warning(None, "热键冲突",
                                "快捷键注册失败，请检查是否与其他程序冲突。\n可在配置文件中修改快捷键。")
        print(f"[DEBUG] Hotkey registered", flush=True)

        if not config.start_minimized:
            window.show()
            print(f"[DEBUG] Window shown", flush=True)

        sys.exit(app.exec())
    except Exception:
        traceback.print_exc()
        QMessageBox.critical(None, "启动失败",
                             traceback.format_exc())


if __name__ == "__main__":
    main()
