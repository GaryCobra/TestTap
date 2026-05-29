from dataclasses import dataclass, field
import json
import os


@dataclass
class Config:
    hotkey_modifiers: str = "Control|Shift"
    hotkey_key: str = "T"
    start_minimized: bool = False
    confirm_delete: bool = True
    window_width: int = 900
    window_height: int = 600
    chrome_path: str = ""


DEFAULT_CONFIG_TEMPLATE = """{
  "HotkeyModifiers": "Control|Shift",
  "HotkeyKey": "T",
  "StartMinimized": false,
  "ConfirmDelete": true,
  "WindowWidth": 900,
  "WindowHeight": 600,
  "ChromePath": ""
}
"""


class ConfigManager:
    KEY_MAP = {
        "HotkeyModifiers": "hotkey_modifiers",
        "HotkeyKey": "hotkey_key",
        "StartMinimized": "start_minimized",
        "ConfirmDelete": "confirm_delete",
        "WindowWidth": "window_width",
        "WindowHeight": "window_height",
        "ChromePath": "chrome_path",
    }

    REVERSE_KEY_MAP = {v: k for k, v in KEY_MAP.items()}

    @staticmethod
    def load(path: str) -> Config:
        try:
            if os.path.exists(path):
                with open(path, 'r', encoding='utf-8') as f:
                    raw = json.load(f)
                kwargs = {}
                for json_key, attr_key in ConfigManager.KEY_MAP.items():
                    if json_key in raw:
                        kwargs[attr_key] = raw[json_key]
                return Config(**kwargs)
        except Exception:
            pass
        ConfigManager._ensure_default(path)
        return Config()

    @staticmethod
    def save(path: str, config: Config):
        raw = {}
        for attr_key, json_key in ConfigManager.REVERSE_KEY_MAP.items():
            raw[json_key] = getattr(config, attr_key)
        dir_path = os.path.dirname(path)
        if dir_path and not os.path.exists(dir_path):
            os.makedirs(dir_path)
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(raw, f, indent=2, ensure_ascii=False)

    @staticmethod
    def _ensure_default(path: str):
        if os.path.exists(path):
            return
        dir_path = os.path.dirname(path)
        if dir_path and not os.path.exists(dir_path):
            os.makedirs(dir_path)
        with open(path, 'w', encoding='utf-8') as f:
            f.write(DEFAULT_CONFIG_TEMPLATE)
