import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.config import Settings, settings
from app.cors import setup_cors
from app.rate_limit import LoginRateLimiter
from app.services import auth_service

USER = {"email": "ana@email.com", "password": "senha12345"}


def login(client, email, password):
    return client.post("/auth/login", data={"username": email, "password": password})


# --- Chave secreta ---------------------------------------------------------


def test_short_secret_key_is_rejected():
    with pytest.raises(ValidationError):
        Settings(secret_key="curta", _env_file=None)


def test_empty_secret_key_is_rejected():
    with pytest.raises(ValidationError):
        Settings(secret_key="", _env_file=None)


def test_long_secret_key_is_accepted():
    assert Settings(secret_key="x" * 32, _env_file=None).secret_key == "x" * 32


# --- CORS ------------------------------------------------------------------


def make_cors_client(origins):
    app = FastAPI()
    setup_cors(app, origins)

    @app.get("/ping")
    def ping():
        return {"ok": True}

    return TestClient(app)


def test_allowed_origin_receives_cors_header():
    client = make_cors_client(["http://localhost:3000"])

    response = client.get("/ping", headers={"Origin": "http://localhost:3000"})

    assert response.headers["access-control-allow-origin"] == "http://localhost:3000"


def test_unknown_origin_receives_no_cors_header():
    client = make_cors_client(["http://localhost:3000"])

    response = client.get("/ping", headers={"Origin": "http://site-malicioso.com"})

    assert "access-control-allow-origin" not in response.headers


def test_cors_is_off_when_no_origins_are_configured():
    client = make_cors_client([])

    response = client.get("/ping", headers={"Origin": "http://localhost:3000"})

    assert "access-control-allow-origin" not in response.headers


# --- Limitador (unitário, com relógio falso) --------------------------------


class FakeClock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


def make_limiter(clock):
    return LoginRateLimiter(max_attempts=3, window_seconds=60, clock=clock)


def test_limiter_allows_attempts_below_the_limit():
    limiter = make_limiter(FakeClock())

    limiter.register_failure("k")
    limiter.register_failure("k")

    assert limiter.retry_after("k") == 0


def test_limiter_blocks_when_limit_is_reached():
    limiter = make_limiter(FakeClock())

    for _ in range(3):
        limiter.register_failure("k")

    assert limiter.retry_after("k") == 60


def test_limiter_retry_after_counts_down():
    clock = FakeClock()
    limiter = make_limiter(clock)
    for _ in range(3):
        limiter.register_failure("k")

    clock.now += 10

    assert limiter.retry_after("k") == 50


def test_limiter_block_expires_after_the_window():
    clock = FakeClock()
    limiter = make_limiter(clock)
    for _ in range(3):
        limiter.register_failure("k")

    clock.now += 61

    assert limiter.retry_after("k") == 0


def test_limiter_reset_clears_failures():
    limiter = make_limiter(FakeClock())
    for _ in range(3):
        limiter.register_failure("k")

    limiter.reset("k")

    assert limiter.retry_after("k") == 0


# --- Limitador no endpoint de login -----------------------------------------


def test_login_is_blocked_after_too_many_failures(client):
    client.post("/users", json=USER)
    for _ in range(settings.login_max_attempts):
        assert login(client, USER["email"], "errada12345").status_code == 401

    blocked = login(client, USER["email"], "errada12345")
    correct_password = login(client, USER["email"], USER["password"])

    assert blocked.status_code == 429
    assert int(blocked.headers["Retry-After"]) > 0
    assert correct_password.status_code == 429


def test_successful_login_resets_the_failure_counter(client):
    client.post("/users", json=USER)
    almost_blocked = settings.login_max_attempts - 1
    for _ in range(almost_blocked):
        login(client, USER["email"], "errada12345")

    assert login(client, USER["email"], USER["password"]).status_code == 200

    for _ in range(almost_blocked):
        assert login(client, USER["email"], "errada12345").status_code == 401


def test_block_applies_per_email(client):
    client.post("/users", json=USER)
    client.post("/users", json={"email": "bruno@email.com", "password": "senha12345"})
    for _ in range(settings.login_max_attempts):
        login(client, USER["email"], "errada12345")

    assert login(client, USER["email"], "errada12345").status_code == 429
    assert login(client, "bruno@email.com", "senha12345").status_code == 200


# --- Tempo de resposta ------------------------------------------------------


def test_login_verifies_a_hash_even_for_unknown_email(client, monkeypatch):
    calls = []
    real_verify = auth_service.verify_password

    def spy(password, hashed_password):
        calls.append(hashed_password)
        return real_verify(password, hashed_password)

    monkeypatch.setattr(auth_service, "verify_password", spy)

    response = login(client, "ninguem@email.com", "senha12345")

    assert response.status_code == 401
    assert len(calls) == 1