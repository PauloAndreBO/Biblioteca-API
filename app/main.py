from fastapi import FastAPI

app = FastAPI(
    title="Biblioteca Pessoal API",
    description="API para gerenciar livros lidos, avaliações e recomendações.",
    version="0.1.0",
)


@app.get("/health")
def health_check():
    return {"status": "ok"}

