import base64
from cryptography.fernet import Fernet
from backend.app.core.config import settings

def get_cipher_suite() -> Fernet:
    key = settings.ENCRYPTION_KEY
    if isinstance(key, str):
        key = key.encode("utf-8")
    return Fernet(key)

def encrypt_password(plain_password: str) -> str:
    """Encrypts an app password using Fernet symmetric encryption."""
    if not plain_password:
        return ""
    cipher = get_cipher_suite()
    encrypted = cipher.encrypt(plain_password.strip().encode("utf-8"))
    return encrypted.decode("utf-8")

def decrypt_password(encrypted_password: str) -> str:
    """Decrypts an app password."""
    if not encrypted_password:
        return ""
    cipher = get_cipher_suite()
    decrypted = cipher.decrypt(encrypted_password.encode("utf-8"))
    return decrypted.decode("utf-8")
