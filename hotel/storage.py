"""Database engine and per-request session setup."""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from .models import Base


def build_store(database_url: str, create_schema: bool = False):
    opts = {"pool_pre_ping": True}
    # SQLite is provided for local demo and isolated unit tests, never as a MySQL concurrency benchmark.
    if database_url in {"sqlite://", "sqlite:///:memory:"}:
        opts.update(connect_args={"check_same_thread": False}, poolclass=StaticPool)
    engine = create_engine(database_url, **opts)
    if create_schema:
        Base.metadata.create_all(engine)
    return engine, sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
