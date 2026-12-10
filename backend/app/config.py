import os
from pathlib import Path
from cryptography.fernet import Fernet
from pydantic_settings import BaseSettings

BASE_DIR = Path(__file__).resolve().parent.parent
UPLOADS_DIR = BASE_DIR / "uploads"
UPLOADS_DIR.mkdir(parents=True, exist_ok=True)


def _default_fernet_key() -> str:
    env_key = os.getenv("VERIFICATION_ENCRYPTION_KEY", "").strip()
    if env_key:
        return env_key
    key_file = BASE_DIR / ".fernet.key"
    if key_file.exists():
        return key_file.read_text(encoding="utf-8").strip()
    generated = Fernet.generate_key().decode("utf-8")
    key_file.write_text(generated, encoding="utf-8")
    return generated


class Settings(BaseSettings):
    app_name: str = "FindIt AI"
    database_url: str = os.getenv("DATABASE_URL", f"sqlite:///{(BASE_DIR / 'findit_ai.db').as_posix()}")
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
