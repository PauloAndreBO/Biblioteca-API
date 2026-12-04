import pytest
from sqlalchemy import select

from app.models.review import Review
from tests.test_books import create_book


def test_create_review(client, auth_headers):
    book = create_book(client, auth_headers)

    response = client.put(
        f"/books/{book['id']}/review",
        json={"rating": 5, "comment": "Ótimo livro"},
        headers=auth_headers,
    )

    assert response.status_code == 200
    body = response.json()
    assert body["rating"] == 5
    assert body["comment"] == "Ótimo livro"
    assert body["book_id"] == book["id"]


def test_put_replaces_existing_review(client, auth_headers):
    book = create_book(client, auth_headers)
    url = f"/books/{book['id']}/review"
    client.put(url, json={"rating": 5, "comment": "Ótimo livro"}, headers=auth_headers)

    response = client.put(url, json={"rating": 3}, headers=auth_headers)

    assert response.status_code == 200
    assert response.json()["rating"] == 3
    assert response.json()["comment"] is None


@pytest.mark.parametrize("invalid_rating", [0, 6])
def test_rating_out_of_range_returns_422(client, auth_headers, invalid_rating):
    book = create_book(client, auth_headers)

    response = client.put(
        f"/books/{book['id']}/review",
        json={"rating": invalid_rating},
        headers=auth_headers,
    )

    assert response.status_code == 422


def test_get_review(client, auth_headers):
    book = create_book(client, auth_headers)
    url = f"/books/{book['id']}/review"
    client.put(url, json={"rating": 4}, headers=auth_headers)

    response = client.get(url, headers=auth_headers)

    assert response.status_code == 200
    assert response.json()["rating"] == 4


def test_get_review_of_unreviewed_book_returns_404(client, auth_headers):
    book = create_book(client, auth_headers)

    response = client.get(f"/books/{book['id']}/review", headers=auth_headers)

    assert response.status_code == 404


def test_delete_review(client, auth_headers):
    book = create_book(client, auth_headers)
    url = f"/books/{book['id']}/review"
    client.put(url, json={"rating": 4}, headers=auth_headers)

    delete_response = client.delete(url, headers=auth_headers)
    get_response = client.get(url, headers=auth_headers)

    assert delete_response.status_code == 204
    assert get_response.status_code == 404


def test_delete_review_of_unreviewed_book_returns_404(client, auth_headers):
    book = create_book(client, auth_headers)

    response = client.delete(f"/books/{book['id']}/review", headers=auth_headers)

    assert response.status_code == 404


def test_review_of_missing_book_returns_404(client, auth_headers):
    response = client.put("/books/999/review", json={"rating": 4}, headers=auth_headers)

    assert response.status_code == 404


def test_other_user_cannot_review_book(client, auth_headers, other_auth_headers):
    book = create_book(client, auth_headers)
    url = f"/books/{book['id']}/review"

    response = client.put(url, json={"rating": 1}, headers=other_auth_headers)

    assert response.status_code == 404
    assert client.get(url, headers=auth_headers).status_code == 404


def test_other_user_cannot_read_review(client, auth_headers, other_auth_headers):
    book = create_book(client, auth_headers)
    url = f"/books/{book['id']}/review"
    client.put(url, json={"rating": 5}, headers=auth_headers)

    response = client.get(url, headers=other_auth_headers)

    assert response.status_code == 404


def test_deleting_book_also_deletes_its_review(client, auth_headers, session_factory):
    book = create_book(client, auth_headers)
    client.put(f"/books/{book['id']}/review", json={"rating": 5}, headers=auth_headers)

    client.delete(f"/books/{book['id']}", headers=auth_headers)

    with session_factory() as db:
        assert db.scalars(select(Review)).all() == []