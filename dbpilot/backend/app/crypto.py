from cryptography.fernet import Fernet
from .config import settings


def _key() -> bytes:
    if settings.app_secret_key:
        return settings.app_secret_key.encode()
    p = settings.data_dir / ".secret"
    if not p.exists():
        p.write_bytes(Fernet.generate_key())
        p.chmod(0o600)
    return p.read_bytes()


_f = Fernet(_key())
encrypt = lambda s: _f.encrypt(s.encode()).decode()
decrypt = lambda s: _f.decrypt(s.encode()).decode()
