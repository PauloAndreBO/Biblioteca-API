"""Garante que a API serve o front-end sem engolir as rotas da API."""
import pytest
from fastapi.testclient import TestClient

from app.main import FRONTEND_DIR, app

# Sem "with": o lifespan (create_all) não roda, então nenhum banco é usado.
client = TestClient(app)


def test_frontend_directory_exists():
    assert (FRONTEND_DIR / "index.html").is_file()


def test_root_serves_index_html():
    response = client.get("/")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "Biblioteca Pessoal" in response.text


@pytest.mark.parametrize(
    "path",
    ["/js/api.js", "/css/style.css", "/livros.html", "/recomendacoes.html"],
)
def test_serves_static_files(path):
    assert client.get(path).status_code == 200


def test_health_still_served_by_api():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_docs_still_available():
    assert client.get("/docs").status_code == 200


def test_openapi_still_available():
    response = client.get("/openapi.json")
    assert response.status_code == 200
    assert "/books" in response.json()["paths"]


@pytest.mark.parametrize("path", ["/users/me", "/books"])
def test_protected_routes_still_answer_as_api(path):
    # Sem token: tem que ser o 401 JSON da API, não um 404 do StaticFiles.
    response = client.get(path)
    assert response.status_code == 401
    assert "detail" in response.json()


def test_unknown_path_returns_404():
    assert client.get("/nao-existe").status_code == 404     