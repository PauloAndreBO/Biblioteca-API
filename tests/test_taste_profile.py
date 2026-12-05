from app.models.book import Book
from app.models.review import Review
from app.services.recommendation_service import build_taste_profile


def make_book(author, genre, rating):
    review = Review(rating=rating) if rating is not None else None
    return Book(title="Qualquer", author=author, genre=genre, review=review)


def test_no_books_returns_no_favorites():
    assert build_taste_profile([]) == (None, None)


def test_low_ratings_are_ignored():
    books = [make_book("Autor A", "Terror", 3), make_book("Autor B", "Drama", 1)]

    assert build_taste_profile(books) == (None, None)


def test_books_without_review_are_ignored():
    books = [make_book("Autor A", "Terror", None)]

    assert build_taste_profile(books) == (None, None)


def test_favorites_are_chosen_by_sum_of_ratings():
    books = [
        make_book("Autor A", "Terror", 4),
        make_book("Autor A", "Terror", 4),
        make_book("Autor B", "Drama", 5),
    ]

    assert build_taste_profile(books) == ("Autor A", "Terror")


def test_book_without_genre_still_counts_for_author():
    books = [make_book("Autor A", None, 5)]

    assert build_taste_profile(books) == ("Autor A", None)


def test_tie_keeps_the_first_inserted():
    books = [make_book("Autor A", "Terror", 5), make_book("Autor B", "Drama", 5)]

    assert build_taste_profile(books) == ("Autor A", "Terror")