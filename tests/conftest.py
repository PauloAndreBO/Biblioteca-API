import os

# Precisa vir antes de importar o app: a configuração exige SECRET_KEY.
os.environ.setdefault("SECRET_KEY", "chave-usada-apenas-nos-testes-com-mais-de-32-bytes")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.rate_limit import login_limiter

from app import models  # noqa: F401
from app.database.session import Base, get_db
from app.main import app

DEFAULT_PASSWORD = "senha12345"


@pytest.fixture()
def session_factory():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    yield sessionmaker(bind=engine, autoflush=False, autocommit=False)
    engine.dispose()


@pytest.fixture()
def client(session_factory):
    def override_get_db():
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()


def register_and_login(client: TestClient, email: str) -> dict:
    client.post("/users", json={"email": email, "password": DEFAULT_PASSWORD})
    response = client.post(
        "/auth/login", data={"username": email, "password": DEFAULT_PASSWORD}
    )
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def auth_headers(client):
    return register_and_login(client, "ana@email.com")


@pytest.fixture()
def other_auth_headers(client):
    return register_and_login(client, "bruno@email.com")

@pytest.fixture(autouse=True)
def reset_login_limiter():
    login_limiter.clear()
    yield