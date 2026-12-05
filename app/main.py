from contextlib import asynccontextmanager

from fastapi import FastAPI

from app import models  # noqa: F401
from app.database.session import Base, engine
from app.routers import auth, books, recommendations, reviews, users
from app.config import settings
from app.cors import setup_cors

@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="Biblioteca Pessoal API",
    description="API para gerenciar livros lidos, avaliações e recomendações.",
    version="0.1.0",
    lifespan=lifespan,
)

setup_cors(app, settings.cors_origins)

app.include_router(users.router)
app.include_router(auth.router)
app.include_router(books.router)
app.include_router(reviews.router)
app.include_router(recommendations.router)


@app.get("/health")
def health_check():
    return {"status": "ok"}