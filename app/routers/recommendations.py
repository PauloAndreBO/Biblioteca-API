from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.schemas.recommendation import RecommendationResponse
from app.services import open_library_service, recommendation_service

router = APIRouter(prefix="/recommendations", tags=["Recommendations"])


@router.get("", response_model=RecommendationResponse)
def get_recommendations(
    limit: int = Query(10, ge=1, le=20),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        author, genre, items = recommendation_service.get_recommendations(
            db, current_user.id, limit
        )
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

    return RecommendationResponse(
        favorite_author=author, favorite_genre=genre, recommendations=items
    )