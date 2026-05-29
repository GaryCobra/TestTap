import ctypes
import ctypes.wintypes

WM_HOTKEY = 0x0312
MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
MOD_WIN = 0x0008

HOTKEY_ID = 1

_RegisterHotKey = ctypes.windll.user32.RegisterHotKey
_RegisterHotKey.restype = ctypes.wintypes.BOOL
_RegisterHotKey.argtypes = [ctypes.wintypes.HWND, ctypes.c_int, ctypes.wintypes.UINT, ctypes.wintypes.UINT]

_UnregisterHotKey = ctypes.windll.user32.UnregisterHotKey
_UnregisterHotKey.restype = ctypes.wintypes.BOOL
_UnregisterHotKey.argtypes = [ctypes.wintypes.HWND, ctypes.c_int]

_MODIFIER_MAP = {
    "alt": MOD_ALT,
    "control": MOD_CONTROL,
    "shift": MOD_SHIFT,
    "windows": MOD_WIN,
}


def parse_modifiers(modifiers_str: str) -> int:
    result = 0
    for part in modifiers_str.split("|"):
        mod = _MODIFIER_MAP.get(part.strip().lower())
        if mod is not None:
            result |= mod
    return result


def parse_key(key_str: str) -> int:
    upper = key_str.strip().upper()
    if len(upper) == 1 and 'A' <= upper <= 'Z':
        return ord(upper)
    if upper.startswith('F') and 1 <= int(upper[1:]) <= 12:
        return 0x70 + int(upper[1:]) - 1
    return 0


def register(handle: int, modifiers: str, key: str) -> bool:
    mod = parse_modifiers(modifiers)
    vk = parse_key(key)
    return bool(_RegisterHotKey(handle, HOTKEY_ID, mod, vk))


def unregister(handle: int) -> bool:
    return bool(_UnregisterHotKey(handle, HOTKEY_ID))
