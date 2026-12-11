from contextlib import asynccontextmanager

from fastapi import FastAPI

from pathlib import Path

from fastapi.staticfiles import StaticFiles
from app import models  # noqa: F401
from app.database.session import Base, engine
from app.routers import auth, books, recommendations, reviews, users
from app.config import settings
from app.cors import setup_cors

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"

@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="Biblioteca Pessoal API",
    description="API para gerenciar livros lidos, avaliações e recomendações.",
    version="0.2.0",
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

# SEMPRE por último: o Mount("/") captura qualquer caminho que as rotas acima não tratarem.
app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")