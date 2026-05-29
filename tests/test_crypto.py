from app.crypto import encrypt, decrypt, hash_password, verify_password


def test_encrypt_decrypt_roundtrip():
    original = "Hello World 123!@#"
    encrypted = encrypt(original)
    assert encrypted != original
    assert encrypted.count('=') > 0  # base64 特征
    decrypted = decrypt(encrypted)
    assert decrypted == original


def test_decrypt_invalid_data():
    result = decrypt("not-valid-base64!!!")
    assert result is None


def test_hash_and_verify():
    password = "MySecurePass123!"
    h, salt = hash_password(password)
    assert h is not None
    assert salt is not None
    assert verify_password(password, h, salt) is True


def test_wrong_password_fails():
    h, salt = hash_password("correct")
    assert verify_password("wrong", h, salt) is False
