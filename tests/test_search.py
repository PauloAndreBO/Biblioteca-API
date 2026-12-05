import httpx
import pytest

from app.config import settings
from app.services import open_library_service

URL = open_library_service.SEARCH_URL


def make_response(status=200, **kwargs):
    return httpx.Response(status, request=httpx.Request("GET", URL), **kwargs)


class FakeGet:
    """Substitui httpx.get nos testes e registra como foi chamado."""

    def __init__(self, response=None, error=None):
        self.response = response
        self.error = error
        self.calls = []

    def __call__(self, url, **kwargs):
        self.calls.append({"url": url, **kwargs})
        if self.error:
            raise self.error
        return self.response


@pytest.fixture()
def fake_http(monkeypatch):
    def install(response=None, error=None):
        fake = FakeGet(response, error)
        monkeypatch.setattr(httpx, "get", fake)
        return fake

    return install


def test_search_requires_auth(client):
    assert client.get("/books/search?q=dom").status_code == 401


def test_search_with_short_query_returns_422(client, auth_headers):
    response = client.get("/books/search?q=a", headers=auth_headers)

    assert response.status_code == 422


def test_search_returns_parsed_books(client, auth_headers, fake_http):
    fake_http(
        make_response(
            json={
                "docs": [
                    {
                        "key": "/works/OL1W",
                        "title": "Dom Casmurro",
                        "author_name": ["Machado de Assis", "Outro"],
                        "first_publish_year": 1899,
                        "subject": ["Romance", "Brasil"],
                    }
                ]
            }
        )
    )

    response = client.get("/books/search?q=dom casmurro", headers=auth_headers)

    assert response.status_code == 200
    assert response.json() == [
        {
            "title": "Dom Casmurro",
            "author": "Machado de Assis",
            "genre": "Romance",
            "year": 1899,
            "external_id": "OL1W",
        }
    ]


def test_search_handles_missing_optional_fields(client, auth_headers, fake_http):
    fake_http(make_response(json={"docs": [{"key": "/works/OL2W", "title": "Sem Detalhes"}]}))

    response = client.get("/books/search?q=detalhes", headers=auth_headers)

    assert response.json() == [
        {
            "title": "Sem Detalhes",
            "author": "Autor desconhecido",
            "genre": None,
            "year": None,
            "external_id": "OL2W",
        }
    ]


def test_search_skips_malformed_docs(client, auth_headers, fake_http):
    fake_http(
        make_response(
            json={
                "docs": [
                    {"title": "Sem chave"},
                    {"key": "/works/OL3W"},
                    "texto solto",
                    {"key": "/works/OL4W", "title": "Válido"},
                ]
            }
        )
    )

    response = client.get("/books/search?q=livro", headers=auth_headers)

    assert [book["title"] for book in response.json()] == ["Válido"]


def test_search_skips_doc_with_invalid_year(client, auth_headers, fake_http):
    fake_http(
        make_response(
            json={
                "docs": [
                    {"key": "/works/OL5W", "title": "Ano ruim", "first_publish_year": "abc"},
                    {"key": "/works/OL6W", "title": "Ano bom", "first_publish_year": 2001},
                ]
            }
        )
    )

    response = client.get("/books/search?q=livro", headers=auth_headers)

    assert [book["title"] for book in response.json()] == ["Ano bom"]


def test_search_with_no_results_returns_empty_list(client, auth_headers, fake_http):
    fake_http(make_response(json={"docs": []}))

    response = client.get("/books/search?q=nadaencontrado", headers=auth_headers)

    assert response.status_code == 200
    assert response.json() == []


def test_search_sends_identification_and_params(client, auth_headers, fake_http):
    fake = fake_http(make_response(json={"docs": []}))

    client.get("/books/search?q=dom casmurro&limit=5", headers=auth_headers)

    call = fake.calls[0]
    assert call["url"] == URL
    assert call["params"]["q"] == "dom casmurro"
    assert call["params"]["limit"] == 5
    assert settings.open_library_contact in call["headers"]["User-Agent"]
    assert call["timeout"] == settings.open_library_timeout


def test_search_timeout_returns_504(client, auth_headers, fake_http):
    fake_http(error=httpx.ReadTimeout("demorou"))

    response = client.get("/books/search?q=dom", headers=auth_headers)

    assert response.status_code == 504


def test_search_connection_error_returns_502(client, auth_headers, fake_http):
    fake_http(error=httpx.ConnectError("sem rede"))

    response = client.get("/books/search?q=dom", headers=auth_headers)

    assert response.status_code == 502


def test_search_http_error_returns_502(client, auth_headers, fake_http):
    fake_http(make_response(status=500))

    response = client.get("/books/search?q=dom", headers=auth_headers)

    assert response.status_code == 502


def test_search_invalid_json_returns_502(client, auth_headers, fake_http):
    fake_http(make_response(text="<html>erro</html>"))

    response = client.get("/books/search?q=dom", headers=auth_headers)

    assert response.status_code == 502


@pytest.mark.parametrize("payload", [[], {"error": "x"}, {"docs": "texto"}])
def test_search_unexpected_json_shape_returns_502(
    client, auth_headers, fake_http, payload
):
    fake_http(make_response(json=payload))

    response = client.get("/books/search?q=dom", headers=auth_headers)

    assert response.status_code == 502