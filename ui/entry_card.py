from PyQt6.QtWidgets import QFrame, QVBoxLayout, QHBoxLayout, QLabel, QApplication
from PyQt6.QtCore import pyqtSignal, Qt
from app.models import Entry


_TYPE_ICONS = {
    "账号": "👤",
    "地址": "🔗",
    "配置": "⚙",
    "密钥": "🔑",
}

_TYPE_COLORS = {
    "地址": "#4a90d9",
    "配置": "#34a853",
}

_TYPE_FIELD_MAP = {
    "账号": {"label1": "账户名", "label2": "密码", "mask2": True},
    "地址": {"label1": "网站名", "label2": "URL"},
    "配置": {"label1": "配置项", "label2": "内容"},
}


class EntryCard(QFrame):
    clicked = pyqtSignal(object, str, str)
    double_clicked = pyqtSignal(object, str, str)

    def __init__(self, entry: Entry, decrypted_value: str, type_name: str, project_names: list[str], parent=None):
        super().__init__(parent)
        self._entry = entry
        self._entry_key = entry.entry_key
        self._decrypted_value = decrypted_value
        self._type_name = type_name
        self._type_config = _TYPE_FIELD_MAP.get(type_name, {})
        self._init_ui()

    def _init_ui(self):
        self.setObjectName("entryCard")
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        layout = QVBoxLayout()
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(4)

        top = QHBoxLayout()
        top.setSpacing(6)
        icon = _TYPE_ICONS.get(self._type_name, "📝")
        icon_label = QLabel(icon)
        icon_label.setObjectName("cardIcon")
        top.addWidget(icon_label)

        label1 = self._type_config.get("label1", "标识名")
        display_key = f"{label1}: {self._entry.entry_key}"
        key_label = QLabel(display_key)
        key_label.setObjectName("cardKey")
        top.addWidget(key_label, 1)
        layout.addLayout(top)

        mask2 = self._type_config.get("mask2", False)
        if mask2:
            display_value = "••••••"
        elif self._type_config.get("label2") == "URL":
            display_value = f"🔗 {self._decrypted_value}"
        else:
            display_value = self._decrypted_value

        value_label = QLabel(display_value)
        value_label.setObjectName("cardValue")
        color = _TYPE_COLORS.get(self._type_name, "#555555")
        value_label.setStyleSheet(f"color: {color};")
        layout.addWidget(value_label)

        if self._entry.notes:
            notes_label = QLabel(self._entry.notes)
            notes_label.setObjectName("cardNotes")
            layout.addWidget(notes_label)

        self.setLayout(layout)
        self.setFixedHeight(70)

    def mousePressEvent(self, event):
        super().mousePressEvent(event)
        self.clicked.emit(self._entry, self._entry.entry_key, self._decrypted_value)

    def mouseDoubleClickEvent(self, event):
        super().mouseDoubleClickEvent(event)
        QApplication.clipboard().setText(self._decrypted_value)
        self.double_clicked.emit(self._entry, self._entry.entry_key, self._decrypted_value)
