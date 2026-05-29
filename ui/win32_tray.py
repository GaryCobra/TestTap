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
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self._main_window.show_and_focus_search()
        elif reason == QSystemTrayIcon.ActivationReason.Context:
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
