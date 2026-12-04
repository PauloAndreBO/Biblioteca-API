from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.schemas.external import ExternalBook
from app.services import open_library_service
from app.database.session import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.schemas.book import BookCreate, BookRead, BookUpdate
from app.services import book_service

router = APIRouter(prefix="/books", tags=["Books"])

BOOK_NOT_FOUND = HTTPException(
    status_code=status.HTTP_404_NOT_FOUND, detail="Livro não encontrado."
)


@router.post("", response_model=BookRead, status_code=status.HTTP_201_CREATED)
def create_book(
    book_in: BookCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        return book_service.create_book(db, current_user.id, book_in)
    except book_service.BookAlreadyExistsError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Você já cadastrou este livro.",
        )


@router.get("", response_model=list[BookRead])
def list_books(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return book_service.list_books(db, current_user.id, skip, limit)


from app.schemas.external import ExternalBook
from app.services import open_library_service


@router.get("/search", response_model=list[ExternalBook])
def search_external_books(
    q: str = Query(min_length=2, max_length=100),
    limit: int = Query(10, ge=1, le=20),
    current_user: User = Depends(get_current_user),
):
    try:
        return open_library_service.search_books(q, limit)
    except open_library_service.ExternalServiceTimeout:
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail="A Open Library demorou demais para responder.",
        )
    except open_library_service.ExternalServiceError:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Não foi possível consultar a Open Library.",
        )

    
@router.get("/{book_id}", response_model=BookRead)
def get_book(
    book_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    book = book_service.get_book(db, current_user.id, book_id)
    if book is None:
        raise BOOK_NOT_FOUND
    return book


@router.patch("/{book_id}", response_model=BookRead)
def update_book(
    book_id: int,
    book_in: BookUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    book = book_service.get_book(db, current_user.id, book_id)
    if book is None:
        raise BOOK_NOT_FOUND
    return book_service.update_book(db, book, book_in)


@router.delete("/{book_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_book(
    book_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    book = book_service.get_book(db, current_user.id, book_id)
    if book is None:
        raise BOOK_NOT_FOUND
    book_service.delete_book(db, book)