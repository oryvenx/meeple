from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text

from app.core.config import settings
from app.core.database import Base, SessionLocal, engine, get_db
from app.main import app
from app.scripts.pipeline import run_import

SEED_FILE = Path(__file__).resolve().parents[2] / "seed" / "library.txt"
TEST_TABLES = ("loans", "games", "members", "member")


@pytest.fixture(name="anyio_backend")
def anyio_backend_fixture():
    return "asyncio"


@pytest.fixture(autouse=True)
def clear_database():
    if engine.dialect.name != "postgresql":
        raise RuntimeError("Tests require the PostgreSQL database from Docker Compose")
    if settings.POSTGRES_HOST != "db":
        raise RuntimeError("Tests truncate data and must use the Compose 'db' service")

    tables = [
        engine.dialect.identifier_preparer.quote(table)
        for table in TEST_TABLES
        if table in Base.metadata.tables
    ]
    if not tables:
        raise RuntimeError("No test tables were found in SQLAlchemy metadata")

    statement = text(f"TRUNCATE TABLE {', '.join(tables)} RESTART IDENTITY CASCADE")
    with engine.begin() as connection:
        connection.execute(statement)
    yield
    with engine.begin() as connection:
        connection.execute(statement)


@pytest.fixture(name="db")
async def db_fixture(anyio_backend):
    assert anyio_backend == "asyncio"
    session = SessionLocal()
    previous_overrides = app.dependency_overrides.copy()

    def override_get_db():
        request_session = SessionLocal()
        try:
            yield request_session
        finally:
            request_session.close()

    app.dependency_overrides[get_db] = override_get_db
    try:
        yield session
    finally:
        session.close()
        app.dependency_overrides.clear()
        app.dependency_overrides.update(previous_overrides)


@pytest.fixture(name="client")
async def client_fixture(db, anyio_backend):
    assert anyio_backend == "asyncio"
    assert db.get_bind() is engine
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://testserver",
    ) as async_client:
        yield async_client


@pytest.fixture
def seed():
    return run_import(str(SEED_FILE))
