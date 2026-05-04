"""
conftest.py

Shared fixtures — pytest picks these up automatically in every test file,
so you never need to import them manually.

We use SQLite in-memory here so tests run without a live Postgres container.
The trade-off: a few Postgres-specific features (like RETURNING) won't work in tests,
but for this codebase that's fine because we're not using any of them.
"""

import base64
import io

import pytest
from PIL import Image
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.database import Base, get_db

# SQLite is fast, zero-config, and gets wiped at the end of the run.
# check_same_thread=False is needed because pytest may share the connection across threads.
SQLALCHEMY_DATABASE_URL = "sqlite:///./test_visobox.db"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="session", autouse=True)
def create_test_db():
    """
    Runs once before any test in the session.
    Creates the schema, yields so tests can run, then tears everything down.
    scope="session" means this doesn't repeat for every test function.
    """
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def db_session():
    """
    Gives each test its own transaction that gets rolled back at the end.
    No cleanup code needed in test teardown — the rollback handles it.
    """
    connection  = engine.connect()
    transaction = connection.begin()
    session     = TestingSessionLocal(bind=connection)
    yield session
    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture()
def client(db_session):
    """
    FastAPI test client wired up to the SQLite session.
    The dependency override swaps out get_db() so every request
    in a test uses the same rolled-back session as the test itself.
    """
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture()
def sample_jpeg_bytes() -> bytes:
    """
    100×100 white JPEG — small enough to be fast, large enough to be a valid image.
    Deliberately has no face in it, so face-detection tests can verify the 'no detection' path.
    """
    img = Image.new("RGB", (100, 100), color=(255, 255, 255))
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    return buf.getvalue()


@pytest.fixture()
def sample_jpeg_base64(sample_jpeg_bytes) -> str:
    """Plain base64 string — no data URL prefix. Some callers send it this way."""
    return base64.b64encode(sample_jpeg_bytes).decode("utf-8")


@pytest.fixture()
def sample_jpeg_dataurl(sample_jpeg_base64) -> str:
    """Full data URL as the browser sends it, including the mime-type header."""
    return f"data:image/jpeg;base64,{sample_jpeg_base64}"
