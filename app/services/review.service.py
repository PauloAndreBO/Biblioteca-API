from sqlalchemy.orm import Session

from app.models.book import Book
from app.models.review import Review
from app.schemas.review import ReviewUpsert


def upsert_review(db: Session, book: Book, review_in: ReviewUpsert) -> Review:
    if book.review is None:
        book.review = Review(**review_in.model_dump())
    else:
        book.review.rating = review_in.rating
        book.review.comment = review_in.comment
    db.commit()
    db.refresh(book.review)
    return book.review


def delete_review(db: Session, book: Book) -> None:
    db.delete(book.review)
    db.commit()