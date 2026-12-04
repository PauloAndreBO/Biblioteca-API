from pydantic import BaseModel

from app.schemas.external import ExternalBook


class Recommendation(ExternalBook):
    reason: str


class RecommendationResponse(BaseModel):
    favorite_author: str | None
    favorite_genre: str | None
    recommendations: list[Recommendation]