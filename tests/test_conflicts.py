from app.services import book_service, user_service
from tests.test_books import BOOK, create_book

USER = {"email": "ana@email.com", "password": "senha12345"}


def test_register_race_condition_returns_409(client, monkeypatch):
    client.post("/users", json=USER)
    # Simula a corrida: a checagem do service "não vê" o usuário já gravado,
    # então quem decide é a restrição UNIQUE do banco.
    monkeypatch.setattr(user_service, "get_user_by_email", lambda db, email: None)

    response = client.post("/users", json=USER)

    assert response.status_code == 409


def test_create_book_race_condition_returns_409(client, auth_headers, monkeypatch):
    create_book(client, auth_headers, external_id="OL1W")
    monkeypatch.setattr(
        book_service, "get_book_by_external_id", lambda db, user_id, external_id: None
    )

    response = client.post(
        "/books", json={**BOOK, "external_id": "OL1W"}, headers=auth_headers
    )

    assert response.status_code == 409