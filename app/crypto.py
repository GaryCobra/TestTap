import ctypes
import ctypes.wintypes
import base64
import hashlib
import os

# === DPAPI ===

CRYPTPROTECT_UI_FORBIDDEN = 0x00000001


def _crypt_protect(data: bytes) -> bytes:
    class DATA_BLOB(ctypes.Structure):
        _fields_ = [("cbData", ctypes.wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_byte))]

    data_in = DATA_BLOB(len(data), ctypes.cast(data, ctypes.POINTER(ctypes.c_byte)))
    data_out = DATA_BLOB()

    if not ctypes.windll.crypt32.CryptProtectData(
        ctypes.byref(data_in), None, None, None, None,
        CRYPTPROTECT_UI_FORBIDDEN, ctypes.byref(data_out)
    ):
        raise ctypes.WinError()

    result = ctypes.string_at(data_out.pbData, data_out.cbData)
    ctypes.windll.kernel32.LocalFree(data_out.pbData)
    return result


def _crypt_unprotect(data: bytes) -> bytes | None:
    class DATA_BLOB(ctypes.Structure):
        _fields_ = [("cbData", ctypes.wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_byte))]

    data_in = DATA_BLOB(len(data), ctypes.cast(data, ctypes.POINTER(ctypes.c_byte)))
    data_out = DATA_BLOB()

    if not ctypes.windll.crypt32.CryptUnprotectData(
        ctypes.byref(data_in), None, None, None, None, 0, ctypes.byref(data_out)
    ):
        return None

    result = ctypes.string_at(data_out.pbData, data_out.cbData)
    ctypes.windll.kernel32.LocalFree(data_out.pbData)
    return result


def encrypt(plain_text: str) -> str:
    encrypted = _crypt_protect(plain_text.encode('utf-16-le'))
    return base64.b64encode(encrypted).decode()


def decrypt(encrypted_b64: str) -> str | None:
    try:
        encrypted = base64.b64decode(encrypted_b64)
        decrypted = _crypt_unprotect(encrypted)
        if decrypted is None:
            return None
        return decrypted.decode('utf-16-le')
    except Exception:
        return None


# === PBKDF2 Password Hashing ===

ITERATIONS = 100_000
HASH_SIZE = 32
SALT_SIZE = 16


def hash_password(password: str) -> tuple[str, str]:
    salt = os.urandom(SALT_SIZE)
    h = hashlib.pbkdf2_hmac('sha256', password.encode(), salt, ITERATIONS, dklen=HASH_SIZE)
    return base64.b64encode(h).decode(), base64.b64encode(salt).decode()


def verify_password(password: str, stored_hash: str, stored_salt: str) -> bool:
    salt = base64.b64decode(stored_salt)
    h = hashlib.pbkdf2_hmac('sha256', password.encode(), salt, ITERATIONS, dklen=HASH_SIZE)
    return base64.b64encode(h).decode() == stored_hash
