import os
from collections.abc import Generator
from pathlib import Path

os.environ.__setitem__("APP_NAME", "PetScan AI Test")
os.environ.__setitem__("ENVIRONMENT", "test")
os.environ.__setitem__("API_V1_PREFIX", "/api/v1")
os.environ.__setitem__("SECRET_KEY", "test-secret-key-change-me")
os.environ.__setitem__("DATABASE_URL", "sqlite+pysqlite:///:memory:")
os.environ.__setitem__("CORS_ORIGINS", '["http://testserver"]')
os.environ.__setitem__("STORAGE_BACKEND", "local")
os.environ.__setitem__("LOCAL_STORAGE_PATH", "tests/tmp_storage")
os.environ.__setitem__("CONFIDENCE_THRESHOLD", "0.65")
os.environ.__setitem__("MIN_IMAGE_WIDTH", "64")
os.environ.__setitem__("MIN_IMAGE_HEIGHT", "64")
os.environ.__setitem__("MIN_QUALITY_SCORE", "0.10")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

import app.models  # noqa: F401
from app.db.base import Base
from app.db.session import get_db
from app.main import app

engine = create_engine(
    "sqlite+pysqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db() -> Generator[Session, None, None]:
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(autouse=True)
def database() -> Generator[None, None, None]:
    Base.metadata.create_all(bind=engine)
    app.dependency_overrides[get_db] = override_get_db
    yield
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


@pytest.fixture
def auth_headers(client: TestClient) -> dict[str, str]:
    payload = {"email": "owner@example.com", "password": "password123", "full_name": "Pet Owner"}
    client.post("/api/v1/auth/register", json=payload)
    response = client.post("/api/v1/auth/login", data={"username": payload["email"], "password": payload["password"]})
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(autouse=True)
def clean_tmp_storage() -> Generator[None, None, None]:
    path = Path("tests/tmp_storage")
    if path.exists():
        for file in path.rglob("*"):
            if file.is_file():
                file.unlink()
    yield
