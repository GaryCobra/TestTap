import json
import tempfile
import os
from app.config import Config, ConfigManager


def test_config_defaults():
    c = Config()
    assert c.hotkey_modifiers == "Control|Shift"
    assert c.hotkey_key == "T"
    assert c.start_minimized is False
    assert c.confirm_delete is True
    assert c.window_width == 900
    assert c.window_height == 600


def test_config_custom_values():
    c = Config(hotkey_modifiers="Alt", hotkey_key="P",
               start_minimized=False, confirm_delete=False,
               window_width=800, window_height=400)
    assert c.hotkey_modifiers == "Alt"


def test_load_save_roundtrip():
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        path = f.name
    try:
        c = Config(hotkey_key="A")
        ConfigManager.save(path, c)
        loaded = ConfigManager.load(path)
        assert loaded.hotkey_key == "A"
    finally:
        os.unlink(path)


def test_load_nonexistent_file_returns_default():
    c = ConfigManager.load("/nonexistent/path/config.json")
    assert isinstance(c, Config)
    assert c.hotkey_key == "T"


def test_save_creates_directory():
    with tempfile.TemporaryDirectory() as tmpdir:
        path = os.path.join(tmpdir, "subdir", "config.json")
        c = Config(confirm_delete=False)
        ConfigManager.save(path, c)
        assert os.path.exists(path)
        loaded = ConfigManager.load(path)
        assert loaded.confirm_delete is False
