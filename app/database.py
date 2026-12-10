import os
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from app.config import settings

# Penanganan otomatis untuk SQLite dan PostgreSQL / Neon / Supabase (Sesuai SDD Bab III)
db_url = (settings.DATABASE_URL or "").strip()
if db_url.startswith("postgres://"):
    db_url = db_url.replace("postgres://", "postgresql://", 1)

connect_args = {}
engine_kwargs = {"echo": False}
if db_url.startswith("sqlite"):
    connect_args = {"check_same_thread": False}
    if db_url == "sqlite:///./kickdiary.db":
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        project_db = os.path.join(base_dir, "kickdiary.db").replace("\\", "/")
        db_url = f"sqlite:///{project_db}"
else:
    # Cloud PostgreSQL (Neon / Supabase): aktifkan pool_pre_ping & recycle agar koneksi tidak drop saat idle
    engine_kwargs["pool_pre_ping"] = True
    engine_kwargs["pool_recycle"] = 300

engine = create_engine(
    db_url,
    connect_args=connect_args,
    **engine_kwargs
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def get_db():
    """Dependency injection untuk koneksi database per-request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
