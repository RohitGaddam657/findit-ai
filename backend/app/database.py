from sqlalchemy import create_engine, event
from sqlalchemy.orm import declarative_base, sessionmaker

from .config import settings


def _normalize_url(url: str) -> str:
    if url.startswith("postgres://"):
        return "postgresql://" + url[len("postgres://") :]
    return url


DATABASE_URL = _normalize_url(settings.database_url)
IS_SQLITE = DATABASE_URL.startswith("sqlite")

connect_args = {}
engine_options = {"future": True, "pool_pre_ping": True}

if IS_SQLITE:
    connect_args = {"check_same_thread": False}
else:
    # Small pool: serverless functions open few connections and recycle them often.
    engine_options.update({"pool_size": 1, "max_overflow": 2, "pool_recycle": 300, "pool_timeout": 10})
    if "sslmode=" not in DATABASE_URL and any(h in DATABASE_URL for h in ("neon.tech", "supabase.co", "render.com")):
        connect_args = {"sslmode": "require"}

engine = create_engine(DATABASE_URL, connect_args=connect_args, **engine_options)

if IS_SQLITE:
    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
