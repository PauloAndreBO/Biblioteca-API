from collections import defaultdict
from itertools import zip_longest

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.book import Book
from app.schemas.recommendation import Recommendation
from app.services import open_library_service
from app.services.open_library_service import ExternalServiceError

MIN_RATING = 4


def build_taste_profile(books: list[Book]) -> tuple[str | None, str | None]:
    author_score: dict[str, int] = defaultdict(int)
    genre_score: dict[str, int] = defaultdict(int)

    for book in books:
        if book.review is None or book.review.rating < MIN_RATING:
            continue
        author_score[book.author] += book.review.rating
        if book.genre:
            genre_score[book.genre] += book.review.rating

    favorite_author = max(author_score, key=author_score.get) if author_score else None
    favorite_genre = max(genre_score, key=genre_score.get) if genre_score else None
    return favorite_author, favorite_genre


def _safe_search(query: str, limit: int):
    try:
        return open_library_service.search_books(query, limit), None
    except ExternalServiceError as error:
        return [], error


def _clean(value: str) -> str:
    return value.replace('"', "")


def get_recommendations(db: Session, user_id: int, limit: int = 10):
    books = list(
        db.scalars(
            select(Book).options(joinedload(Book.review)).where(Book.user_id == user_id)
        )
    )
    favorite_author, favorite_genre = build_taste_profile(books)

    owned_ids = {b.external_id for b in books if b.external_id}
    owned_titles = {(b.title.lower(), b.author.lower()) for b in books}

    author_results, genre_results, errors = [], [], []

    if favorite_author:
        author_results, error = _safe_search(f'author:"{_clean(favorite_author)}"', 20)
        if error:
            errors.append(error)

    if favorite_genre:
        genre_results, error = _safe_search(f'subject:"{_clean(favorite_genre)}"', 20)
        if error:
            errors.append(error)

    if errors and not author_results and not genre_results:
        raise errors[0]

    author_reason = f"Porque você avaliou bem livros de {favorite_author}"
    genre_reason = f"Porque você avaliou bem livros de {favorite_genre}"
    labeled = (
        [(b, author_reason) for b in author_results],
        [(b, genre_reason) for b in genre_results],
    )

    recommendations: list[Recommendation] = []
    seen_ids: set[str] = set()

    for pair in zip_longest(*labeled):
        for item in pair:
            if item is None:
                continue
            candidate, reason = item
            already_owned = (
                candidate.external_id in owned_ids
                or (candidate.title.lower(), candidate.author.lower()) in owned_titles
            )
            if already_owned or candidate.external_id in seen_ids:
                continue
            seen_ids.add(candidate.external_id)
            recommendations.append(
                Recommendation(**candidate.model_dump(), reason=reason)
            )

    return favorite_author, favorite_genre, recommendations[:limit]