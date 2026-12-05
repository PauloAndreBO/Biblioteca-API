import pytest

from app.schemas.external import ExternalBook
from app.services import open_library_service
from app.services.open_library_service import (
    ExternalServiceError,
    ExternalServiceTimeout,
)
from tests.test_books import create_book


class FakeSearch:
    """Substitui open_library_service.search_books nos testes."""

    def __init__(self):
        self.calls = []
        self.author_results = []
        self.genre_results = []
        self.author_error = None
        self.genre_error = None

    def __call__(self, query, limit=10):
        self.calls.append(query)
        if query.startswith("author:"):
            if self.author_error:
                raise self.author_error
            return self.author_results
        if self.genre_error:
            raise self.genre_error
        return self.genre_results


@pytest.fixture()
def fake_search(monkeypatch):
    fake = FakeSearch()
    monkeypatch.setattr(open_library_service, "search_books", fake)
    return fake


def ext(title, author, external_id, genre=None):
    return ExternalBook(
        title=title, author=author, genre=genre, external_id=external_id
    )


def rate_book(client, headers, rating, **book_fields):
    book = create_book(client, headers, **book_fields)
    response = client.put(
        f"/books/{book['id']}/review", json={"rating": rating}, headers=headers
    )
    assert response.status_code == 200, response.text
    return book


def test_requires_auth(client):
    assert client.get("/recommendations").status_code == 401


def test_user_without_ratings_gets_empty_list(client, auth_headers, fake_search):
    response = client.get("/recommendations", headers=auth_headers)

    assert response.status_code == 200
    assert response.json() == {
        "favorite_author": None,
        "favorite_genre": None,
        "recommendations": [],
    }
    assert fake_search.calls == []


def test_low_rating_does_not_trigger_recommendations(
    client, auth_headers, fake_search
):
    rate_book(client, auth_headers, 2)

    body = client.get("/recommendations", headers=auth_headers).json()

    assert body["favorite_author"] is None
    assert body["recommendations"] == []
    assert fake_search.calls == []


def test_searches_use_favorite_author_and_genre(client, auth_headers, fake_search):
    rate_book(client, auth_headers, 5)

    client.get("/recommendations", headers=auth_headers)

    assert fake_search.calls == [
        'author:"Machado de Assis"',
        'subject:"Romance"',
    ]


def test_quotes_are_removed_from_search_terms(client, auth_headers, fake_search):
    rate_book(client, auth_headers, 5, author='Fulano "Apelido" Silva', genre=None)

    client.get("/recommendations", headers=auth_headers)

    assert fake_search.calls == ['author:"Fulano Apelido Silva"']


def test_recommendations_have_reasons_and_skip_owned_book_by_title(
    client, auth_headers, fake_search
):
    rate_book(client, auth_headers, 5)
    fake_search.author_results = [
        ext("DOM CASMURRO", "machado de assis", "OL1W"),
        ext("Memórias Póstumas", "Machado de Assis", "OL2W"),
    ]
    fake_search.genre_results = [ext("Outro Romance", "Outro Autor", "OL3W")]

    response = client.get("/recommendations", headers=auth_headers)

    assert response.status_code == 200
    body = response.json()
    assert body["favorite_author"] == "Machado de Assis"
    assert body["favorite_genre"] == "Romance"
    reasons = {item["title"]: item["reason"] for item in body["recommendations"]}
    assert reasons == {
        "Memórias Póstumas": "Porque você avaliou bem livros de Machado de Assis",
        "Outro Romance": "Porque você avaliou bem livros de Romance",
    }


def test_skips_owned_book_by_external_id(client, auth_headers, fake_search):
    rate_book(client, auth_headers, 5, external_id="OL1W")
    fake_search.author_results = [
        ext("Título Diferente", "Outro Autor", "OL1W"),
        ext("Livro Novo", "Outro Autor", "OL2W"),
    ]

    body = client.get("/recommendations", headers=auth_headers).json()

    assert [item["title"] for item in body["recommendations"]] == ["Livro Novo"]


def test_same_book_from_both_searches_appears_once(client, auth_headers, fake_search):
    rate_book(client, auth_headers, 5)
    repeated = ext("Livro Repetido", "Outro Autor", "OL9W")
    fake_search.author_results = [repeated]
    fake_search.genre_results = [repeated]

    body = client.get("/recommendations", headers=auth_headers).json()

    assert len(body["recommendations"]) == 1


def test_limit_caps_the_number_of_recommendations(client, auth_headers, fake_search):
    rate_book(client, auth_headers, 5)
    fake_search.author_results = [
        ext(f"Livro {n}", "Outro Autor", f"OL{n}W") for n in range(5)
    ]

    body = client.get("/recommendations?limit=2", headers=auth_headers).json()

    assert len(body["recommendations"]) == 2


def test_works_when_only_one_source_fails(client, auth_headers, fake_search):
    rate_book(client, auth_headers, 5)
    fake_search.author_error = ExternalServiceError()
    fake_search.genre_results = [ext("Outro Romance", "Outro Autor", "OL3W")]

    response = client.get("/recommendations", headers=auth_headers)

    assert response.status_code == 200
    titles = [item["title"] for item in response.json()["recommendations"]]
    assert titles == ["Outro Romance"]


def test_returns_502_when_all_sources_fail(client, auth_headers, fake_search):
    rate_book(client, auth_headers, 5)
    fake_search.author_error = ExternalServiceError()
    fake_search.genre_error = ExternalServiceError()

    response = client.get("/recommendations", headers=auth_headers)

    assert response.status_code == 502


def test_returns_504_on_timeout(client, auth_headers, fake_search):
    rate_book(client, auth_headers, 5)
    fake_search.author_error = ExternalServiceTimeout()
    fake_search.genre_error = ExternalServiceTimeout()

    response = client.get("/recommendations", headers=auth_headers)

    assert response.status_code == 504


def test_other_users_ratings_do_not_affect_recommendations(
    client, auth_headers, other_auth_headers, fake_search
):
    rate_book(client, other_auth_headers, 5)

    body = client.get("/recommendations", headers=auth_headers).json()

    assert body["favorite_author"] is None
    assert body["recommendations"] == []
    assert fake_search.calls == []