import base64
import hashlib
import os
from pathlib import Path

from cryptography.fernet import Fernet
from pydantic_settings import BaseSettings

BASE_DIR = Path(__file__).resolve().parent.parent

# On serverless platforms (Vercel) only /tmp is writable, and it is per instance.
IS_SERVERLESS = bool(os.getenv("VERCEL") or os.getenv("VERCEL_ENV") or os.getenv("AWS_LAMBDA_FUNCTION_NAME"))
UPLOADS_DIR = Path(
    os.getenv("UPLOADS_DIR", "/tmp/findit_uploads" if IS_SERVERLESS else str(BASE_DIR / "uploads"))
)
try:
    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
except OSError:
    pass

# Built frontend (Vite) that FastAPI serves in production.
FRONTEND_DIST_DIR = Path(os.getenv("FRONTEND_DIST_DIR", str(BASE_DIR.parent / "frontend" / "dist")))


def _default_fernet_key() -> str:
    env_key = os.getenv("VERIFICATION_ENCRYPTION_KEY", "").strip()
    if env_key:
        return env_key
    key_file = BASE_DIR / ".fernet.key"
    try:
        if key_file.exists():
            return key_file.read_text(encoding="utf-8").strip()
        generated = Fernet.generate_key().decode("utf-8")
        key_file.write_text(generated, encoding="utf-8")
        return generated
    except OSError:
        # Read-only filesystem: derive a stable key from the JWT secret instead of writing a file.
        seed = os.getenv("JWT_SECRET_KEY", "findit-ai-dev-jwt-secret-change-in-production")
        digest = hashlib.sha256(f"findit-ai-fernet:{seed}".encode("utf-8")).digest()
        return base64.urlsafe_b64encode(digest).decode("utf-8")


# Serverless filesystems are read-only except /tmp, so the SQLite fallback lives there.
_DEFAULT_DB_DIR = Path("/tmp") if IS_SERVERLESS else BASE_DIR


class Settings(BaseSettings):
    app_name: str = "FindIt AI"
    database_url: str = os.getenv("DATABASE_URL", f"sqlite:///{(_DEFAULT_DB_DIR / 'findit_ai.db').as_posix()}")
    jwt_secret_key: str = os.getenv("JWT_SECRET_KEY", "findit-ai-dev-jwt-secret-change-in-production")
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24
    verification_encryption_key: str = _default_fernet_key()
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    openai_embedding_model: str = os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small")
    cors_origins: str = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")

    @property
    def ai_mode(self) -> str:
        return "live" if bool(self.openai_api_key.strip()) else "simulated"


settings = Settings()
