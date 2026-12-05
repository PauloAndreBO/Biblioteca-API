import httpx
from pydantic import ValidationError

from app.config import settings
from app.schemas.external import ExternalBook

SEARCH_URL = "https://openlibrary.org/search.json"
SEARCH_FIELDS = "key,title,author_name,first_publish_year,subject"


class ExternalServiceError(Exception):
    pass


class ExternalServiceTimeout(ExternalServiceError):
    pass


def _parse_doc(doc) -> ExternalBook | None:
    if not isinstance(doc, dict):
        return None

    key = doc.get("key")
    title = doc.get("title")
    if not isinstance(key, str) or not isinstance(title, str) or not key or not title:
        return None

    authors = doc.get("author_name") or ["Autor desconhecido"]
    subjects = doc.get("subject") or []

    try:
        return ExternalBook(
            title=title,
            author=authors[0],
            genre=subjects[0] if subjects else None,
            year=doc.get("first_publish_year"),
            external_id=key.removeprefix("/works/"),
        )
    except ValidationError:
        return None


def search_books(query: str, limit: int = 10) -> list[ExternalBook]:
    params = {"q": query, "fields": SEARCH_FIELDS, "limit": limit}
    headers = {"User-Agent": f"BibliotecaApi ({settings.open_library_contact})"}

    try:
        response = httpx.get(
            SEARCH_URL,
            params=params,
            headers=headers,
            timeout=settings.open_library_timeout,
        )
        response.raise_for_status()
        data = response.json()
    except httpx.TimeoutException:
        raise ExternalServiceTimeout()
    except (httpx.HTTPError, ValueError):
        raise ExternalServiceError()

    docs = data.get("docs") if isinstance(data, dict) else None
    if not isinstance(docs, list):
        raise ExternalServiceError()

    books = (_parse_doc(doc) for doc in docs)
    return [book for book in books if book is not None]