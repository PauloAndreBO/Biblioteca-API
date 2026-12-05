from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.models.book import Book
from app.schemas.book import BookCreate, BookUpdate


class BookAlreadyExistsError(Exception):
    pass


def create_book(db: Session, user_id: int, book_in: BookCreate) -> Book:
    if book_in.external_id:
        existing = db.scalar(
            select(Book).where(
                Book.user_id == user_id, Book.external_id == book_in.external_id
            )
        )
        if existing:
            raise BookAlreadyExistsError()

    book = Book(user_id=user_id, **book_in.model_dump())
    db.add(book)
    db.commit()
    db.refresh(book)
    return book


def list_books(db: Session, user_id: int, skip: int = 0, limit: int = 20) -> list[Book]:
    stmt = (
        select(Book)
        .where(Book.user_id == user_id)
        .order_by(Book.id)
        .offset(skip)
        .limit(limit)
    )
    return list(db.scalars(stmt))


def get_book(db: Session, user_id: int, book_id: int) -> Book | None:
    return db.scalar(
        select(Book).where(Book.id == book_id, Book.user_id == user_id)
    )


def update_book(db: Session, book: Book, book_in: BookUpdate) -> Book:
    for field, value in book_in.model_dump(exclude_unset=True).items():
        setattr(book, field, value)
    db.commit()
    db.refresh(book)
    return book


def delete_book(db: Session, book: Book) -> None:
    db.delete(book)
    db.commit()

def get_book_by_external_id(
    db: Session, user_id: int, external_id: str
) -> Book | None:
    return db.scalar(
        select(Book).where(Book.user_id == user_id, Book.external_id == external_id)
    )


def create_book(db: Session, user_id: int, book_in: BookCreate) -> Book:
    if book_in.external_id and get_book_by_external_id(
        db, user_id, book_in.external_id
    ):
        raise BookAlreadyExistsError()

    book = Book(user_id=user_id, **book_in.model_dump())
    db.add(book)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise BookAlreadyExistsError()
    db.refresh(book)
    return book