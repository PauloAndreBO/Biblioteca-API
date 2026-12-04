from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.dependencies import get_current_user
from app.models.book import Book
from app.models.user import User
from app.schemas.review import ReviewRead, ReviewUpsert
from app.services import book_service, review_service

router = APIRouter(prefix="/books/{book_id}/review", tags=["Reviews"])


def get_user_book(
    book_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Book:
    book = book_service.get_book(db, current_user.id, book_id)
    if book is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Livro não encontrado."
        )
    return book


@router.put("", response_model=ReviewRead)
def upsert_review(
    review_in: ReviewUpsert,
    book: Book = Depends(get_user_book),
    db: Session = Depends(get_db),
):
    return review_service.upsert_review(db, book, review_in)


@router.get("", response_model=ReviewRead)
def get_review(book: Book = Depends(get_user_book)):
    if book.review is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Este livro ainda não foi avaliado.",
        )
    return book.review


@router.delete("", status_code=status.HTTP_204_NO_CONTENT)
def delete_review(
    book: Book = Depends(get_user_book),
    db: Session = Depends(get_db),
):
    if book.review is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Este livro ainda não foi avaliado.",
        )
    review_service.delete_review(db, book)