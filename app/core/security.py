import hashlib
from cryptography.fernet import Fernet
from app.core.config import settings

if not settings.SECRET_KEY:
    raise RuntimeError("SECRET_KEY must be set in environment")

try:
    _cipher = Fernet(settings.SECRET_KEY.encode())
except Exception:
    raise RuntimeError("Invalid SECRET_KEY format. Must be valid Fernet key.")

def compute_hash(normalized_text: str) -> str:
    if not normalized_text:
        raise ValueError("Cannot hash empty text")
    return hashlib.sha256(normalized_text.encode()).hexdigest()

def encrypt_text(text: str) -> str:
    if not text:
        return ""
    return _cipher.encrypt(text.encode()).decode()

def decrypt_text(encrypted_text: str) -> str:
    if not encrypted_text:
        return ""
    return _cipher.decrypt(encrypted_text.encode()).decode()
