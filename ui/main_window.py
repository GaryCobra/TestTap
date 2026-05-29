import ctypes
import ctypes.wintypes
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
    QLineEdit, QLabel, QPushButton,
    QFrame, QTabWidget, QCompleter
)
from PyQt6.QtCore import Qt, QTimer, QAbstractNativeEventFilter
from app.database import DatabaseHelper
from app.models import Entry, Project
from app.config import Config
from ui.sidebar import Sidebar
from ui.type_list import TypeList
from ui.entry_table import EntryTable
from ui.entry_panel import EntryEditPanel
from ui.auth_dialog import AuthDialog
from app.hotkey import WM_HOTKEY


class MainWindow(QMainWindow):
    def __init__(self, db: DatabaseHelper, config: Config):
        super().__init__()
        self.db = db
        self._config = config
        self._current_project_id: int | None = None
        self._current_type_filter_id: int | None = None
        self._type_names: dict[int, str] = {}
        self._locked: bool = False
        self._init_ui()

    def _init_ui(self):
        self._current_environment: str = "测试"
        self.setWindowTitle("TestTap")
        self.setObjectName("mainWindow")
        self.resize(self._config.window_width, self._config.window_height)

        central = QWidget()
        main_layout = QHBoxLayout()
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        self._sidebar = Sidebar(self.db)
        self._sidebar.setFixedWidth(200)
        self._sidebar.project_selected.connect(self._on_project_selected)
        main_layout.addWidget(self._sidebar)

        right = QWidget()
        right_layout = QVBoxLayout()
        right_layout.setContentsMargins(16, 12, 16, 12)
        right_layout.setSpacing(8)

        toolbar = QHBoxLayout()
        self._search_input = QLineEdit()
        self._search_input.setPlaceholderText("🔍 搜索...")
        self._search_input.textChanged.connect(self._on_search_changed)

        toolbar.addWidget(self._search_input, 1)

        self._show_values_btn = QPushButton("🔒 隐藏中")
        self._show_values_btn.setObjectName("maskToggle")
        self._show_values_btn.setCheckable(True)
        self._show_values_btn.setToolTip("切换显示敏感内容")
        self._show_values_btn.toggled.connect(self._on_mask_toggled)
        toolbar.addWidget(self._show_values_btn)

        add_btn = QPushButton("+ 新增条目")
        add_btn.setObjectName("primaryButton")
        add_btn.clicked.connect(self._on_add_entry)
        toolbar.addWidget(add_btn)
        right_layout.addLayout(toolbar)

        self._edit_panel = EntryEditPanel(self.db)
        self._edit_panel.saved.connect(self._refresh)
        self._edit_panel.cancelled.connect(self._refresh)
        self._edit_panel.type_added.connect(self._on_type_added)
        right_layout.addWidget(self._edit_panel)

        self._env_tabs = QTabWidget()
        self._env_tabs.setObjectName("envTabs")
        self._env_tabs.addTab(QWidget(), "测试")
        self._env_tabs.addTab(QWidget(), "生产")
        self._env_tabs.currentChanged.connect(self._on_tab_changed)
        self._env_tabs.setMaximumHeight(32)
        right_layout.addWidget(self._env_tabs)

        self._content_split = QWidget()
        split_layout = QHBoxLayout()
        split_layout.setContentsMargins(0, 0, 0, 0)
        split_layout.setSpacing(0)

        self._type_list = TypeList(self.db)
        self._type_list.type_selected.connect(self._on_type_list_changed)
        split_layout.addWidget(self._type_list)

        separator = QFrame()
        separator.setFrameShape(QFrame.Shape.VLine)
        separator.setStyleSheet("color: #ddd;")
        split_layout.addWidget(separator)

        self._entry_table = EntryTable(self.db)
        self._entry_table.entry_deleted.connect(self._refresh)
        split_layout.addWidget(self._entry_table, 1)

        self._content_split.setLayout(split_layout)
        right_layout.addWidget(self._content_split, 1)

        self._status_label = QLabel("")
        self._status_label.setObjectName("statusBar")
        right_layout.addWidget(self._status_label)

        right.setLayout(right_layout)
        main_layout.addWidget(right, 1)

        central.setLayout(main_layout)
        self.setCentralWidget(central)

        self._search_timer = QTimer()
        self._search_timer.setSingleShot(True)
        self._search_timer.timeout.connect(self._refresh)

        self._sidebar.refresh()
        self._type_list.refresh()
        self._load_filters()
        self._refresh()

    def _load_filters(self):
        self._type_names.clear()
        for rt in self.db.get_all_resource_types():
            self._type_names[rt.id] = rt.name
        self._entry_table.set_type_names(self._type_names)

    def _on_project_selected(self, project: Project | None):
        self._current_project_id = project.id if project else None
        self._refresh()

    def _on_type_list_changed(self, type_id):
        self._current_type_filter_id = type_id
        self._refresh()

    def _on_tab_changed(self, index: int):
        self._current_environment = "测试" if index == 0 else "生产"
        self._refresh()

    def _on_mask_toggled(self, checked):
        self._entry_table.set_show_values(checked)
        self._show_values_btn.setText("🔓 显示中" if checked else "🔒 隐藏中")

    def _on_type_added(self):
        self._type_list.refresh()
        self._refresh()

    def _on_search_changed(self, text: str):
        self._search_timer.stop()
        self._search_timer.start(300)

    def _on_add_entry(self):
        self._edit_panel.show_for_new(self._current_environment)

    def _refresh(self):
        self._load_filters()

        entries = self._get_filtered_entries()
        type_name = None
        if self._current_type_filter_id is not None:
            type_name = self._type_names.get(self._current_type_filter_id)
        self._entry_table.load_entries(entries, type_name)
        self._entry_table.set_chrome_path(self._config.chrome_path)

        proj_name = self.db.get_project_by_id(self._current_project_id).name \
            if self._current_project_id else "全部项目"
        self._status_label.setText(f"{proj_name} · 共 {len(entries)} 条记录")

    def _get_filtered_entries(self) -> list[Entry]:
        keyword = self._search_input.text().strip()
        if self._current_project_id:
            entries = self.db.get_entries_by_project(
                self._current_project_id,
                environment=self._current_environment
            )
            if keyword:
                kw = keyword.lower()
                entries = [e for e in entries if kw in e.entry_key.lower() or (e.notes and kw in e.notes.lower())]
        else:
            entries = self.db.search_entries(
                keyword if keyword else "",
                environment=self._current_environment
            )

        if self._current_type_filter_id:
            entries = [e for e in entries if e.resource_type_id == self._current_type_filter_id]

        return entries

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            if self._search_input.text():
                self._search_input.clear()
            elif self._edit_panel.isVisible():
                self._edit_panel.hide_panel()
            else:
                self.hide()
        elif event.modifiers() == Qt.KeyboardModifier.ControlModifier:
            if event.key() == Qt.Key.Key_F:
                self._search_input.setFocus()
                self._search_input.selectAll()
            elif event.key() == Qt.Key.Key_N:
                self._on_add_entry()
        super().keyPressEvent(event)

    def closeEvent(self, event):
        event.ignore()
        self.hide()

    def show_and_focus_search(self):
        if self._locked:
            from ui.auth_dialog import AuthDialog
            dlg = AuthDialog(self.db, self)
            if dlg.exec() != AuthDialog.DialogCode.Accepted:
                return
            self._locked = False
        self.show()
        self.activateWindow()
        self._search_input.setFocus()
        self._search_input.selectAll()


class HotkeyEventFilter(QAbstractNativeEventFilter):
    def __init__(self, window: MainWindow):
        super().__init__()
        self._window = window

    def nativeEventFilter(self, eventType, message):
        if eventType == b"windows_generic_MSG":
            addr = int(message)
            msg = ctypes.wintypes.MSG.from_address(addr)
            if msg.message == WM_HOTKEY and msg.wParam == 1:
                if self._window.isVisible():
                    self._window.hide()
                else:
                    self._window.show_and_focus_search()
                return True, 0

        return False, 0



