from fastapi import FastAPI

from app.database.session import Base, engine
from app import models  # noqa: F401
from app.routers import users
from app.routers import auth, users
from app.routers import auth, books, users
from app.routers import auth, books, reviews, users
from app.routers import auth, books, recommendations, reviews, users



Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Biblioteca Pessoal API",
    description="API para gerenciar livros lidos, avaliações e recomendações.",
    version="0.1.0",
)

app.include_router(users.router)
app.include_router(users.router)
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(auth.router)
app.include_router(books.router)
app.include_router(books.router)
app.include_router(reviews.router)
app.include_router(reviews.router)
app.include_router(recommendations.router)



@app.get("/health")
def health_check():
    return {"status": "ok"}