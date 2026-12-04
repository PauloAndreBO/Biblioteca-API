from sqlalchemy import select

from app.models.user import User

USER = {"email": "ana@email.com", "password": "senha12345"}


def test_health_check(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_register_user_success(client):
    response = client.post("/users", json=USER)

    assert response.status_code == 201
    body = response.json()
    assert body["email"] == USER["email"]
    assert "password" not in body
    assert "hashed_password" not in body


def test_register_duplicate_email_returns_409(client):
    client.post("/users", json=USER)

    response = client.post("/users", json=USER)

    assert response.status_code == 409


def test_register_invalid_data_returns_422(client):
    response = client.post("/users", json={"email": "invalido", "password": "123"})

    assert response.status_code == 422


def test_password_is_stored_hashed(client, session_factory):
    client.post("/users", json=USER)

    with session_factory() as db:
        user = db.scalar(select(User).where(User.email == USER["email"]))

    assert user.hashed_password != USER["password"]
    assert user.hashed_password.startswith("$2")


def test_login_success_returns_token(client):
    client.post("/users", json=USER)

    response = client.post(
        "/auth/login", data={"username": USER["email"], "password": USER["password"]}
    )

    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"
    assert response.json()["access_token"]


def test_login_wrong_password_returns_401(client):
    client.post("/users", json=USER)

    response = client.post(
        "/auth/login", data={"username": USER["email"], "password": "errada12345"}
    )

    assert response.status_code == 401


def test_login_unknown_email_gives_same_error_as_wrong_password(client):
    client.post("/users", json=USER)

    wrong_password = client.post(
        "/auth/login", data={"username": USER["email"], "password": "errada12345"}
    )
    unknown_email = client.post(
        "/auth/login", data={"username": "ninguem@email.com", "password": "senha12345"}
    )

    assert unknown_email.status_code == 401
    assert unknown_email.json() == wrong_password.json()


def test_me_requires_token(client):
    response = client.get("/users/me")

    assert response.status_code == 401


def test_me_rejects_invalid_token(client):
    response = client.get("/users/me", headers={"Authorization": "Bearer token-falso"})

    assert response.status_code == 401


def test_me_returns_current_user(client, auth_headers):
    response = client.get("/users/me", headers=auth_headers)

    assert response.status_code == 200
    assert response.json()["email"] == "ana@email.com"