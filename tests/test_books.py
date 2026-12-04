BOOK = {
    "title": "Dom Casmurro",
    "author": "Machado de Assis",
    "genre": "Romance",
    "year": 1899,
}


def create_book(client, headers, **overrides):
    response = client.post("/books", json={**BOOK, **overrides}, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()


def test_create_book_success(client, auth_headers):
    response = client.post("/books", json=BOOK, headers=auth_headers)

    assert response.status_code == 201
    body = response.json()
    assert body["id"]
    assert body["title"] == BOOK["title"]
    assert body["author"] == BOOK["author"]


def test_create_book_requires_auth(client):
    response = client.post("/books", json=BOOK)

    assert response.status_code == 401


def test_create_book_with_empty_title_returns_422(client, auth_headers):
    response = client.post("/books", json={**BOOK, "title": ""}, headers=auth_headers)

    assert response.status_code == 422


def test_list_returns_only_own_books(client, auth_headers, other_auth_headers):
    create_book(client, auth_headers, title="Livro da Ana")
    create_book(client, other_auth_headers, title="Livro do Bruno")

    response = client.get("/books", headers=auth_headers)

    assert response.status_code == 200
    titles = [book["title"] for book in response.json()]
    assert titles == ["Livro da Ana"]


def test_list_pagination(client, auth_headers):
    for number in range(3):
        create_book(client, auth_headers, title=f"Livro {number}")

    first_page = client.get("/books?limit=2", headers=auth_headers).json()
    second_page = client.get("/books?skip=2&limit=2", headers=auth_headers).json()

    assert [b["title"] for b in first_page] == ["Livro 0", "Livro 1"]
    assert [b["title"] for b in second_page] == ["Livro 2"]


def test_list_with_invalid_limit_returns_422(client, auth_headers):
    response = client.get("/books?limit=0", headers=auth_headers)

    assert response.status_code == 422


def test_get_book(client, auth_headers):
    book = create_book(client, auth_headers)

    response = client.get(f"/books/{book['id']}", headers=auth_headers)

    assert response.status_code == 200
    assert response.json()["title"] == BOOK["title"]


def test_get_missing_book_returns_404(client, auth_headers):
    response = client.get("/books/999", headers=auth_headers)

    assert response.status_code == 404


def test_patch_updates_only_sent_fields(client, auth_headers):
    book = create_book(client, auth_headers)

    response = client.patch(
        f"/books/{book['id']}", json={"year": 1900}, headers=auth_headers
    )

    assert response.status_code == 200
    body = response.json()
    assert body["year"] == 1900
    assert body["title"] == BOOK["title"]
    assert body["genre"] == BOOK["genre"]


def test_duplicate_external_id_returns_409(client, auth_headers):
    create_book(client, auth_headers, external_id="OL123W")

    response = client.post(
        "/books", json={**BOOK, "external_id": "OL123W"}, headers=auth_headers
    )

    assert response.status_code == 409


def test_same_external_id_is_allowed_for_different_users(
    client, auth_headers, other_auth_headers
):
    create_book(client, auth_headers, external_id="OL123W")

    response = client.post(
        "/books",
        json={**BOOK, "external_id": "OL123W"},
        headers=other_auth_headers,
    )

    assert response.status_code == 201


def test_delete_book(client, auth_headers):
    book = create_book(client, auth_headers)

    delete_response = client.delete(f"/books/{book['id']}", headers=auth_headers)
    get_response = client.get(f"/books/{book['id']}", headers=auth_headers)

    assert delete_response.status_code == 204
    assert get_response.status_code == 404


def test_other_user_cannot_get_book(client, auth_headers, other_auth_headers):
    book = create_book(client, auth_headers)

    response = client.get(f"/books/{book['id']}", headers=other_auth_headers)

    assert response.status_code == 404


def test_other_user_cannot_update_book(client, auth_headers, other_auth_headers):
    book = create_book(client, auth_headers)

    response = client.patch(
        f"/books/{book['id']}", json={"title": "Hackeado"}, headers=other_auth_headers
    )

    assert response.status_code == 404
    unchanged = client.get(f"/books/{book['id']}", headers=auth_headers).json()
    assert unchanged["title"] == BOOK["title"]


def test_other_user_cannot_delete_book(client, auth_headers, other_auth_headers):
    book = create_book(client, auth_headers)

    response = client.delete(f"/books/{book['id']}", headers=other_auth_headers)

    assert response.status_code == 404
    still_there = client.get(f"/books/{book['id']}", headers=auth_headers)
    assert still_there.status_code == 200