from pydantic import BaseModel


class ExternalBook(BaseModel):
    title: str
    author: str
    genre: str | None = None
    year: int | None = None
    external_id: str