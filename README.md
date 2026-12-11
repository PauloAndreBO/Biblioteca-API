# Biblioteca Pessoal API

API REST para organizar livros lidos, avaliá-los e receber recomendações de leitura. Feita com FastAPI, autenticação JWT e integração com a Open Library.

## Funcionalidades

- Cadastro e login de usuários com JWT
- CRUD de livros, isolado por usuário (cada um só enxerga os próprios livros)
- Busca na Open Library para autocompletar o cadastro de um livro
- Avaliação de livros com nota de 1 a 5 e resenha curta
- Front-end simples (HTML, CSS e JavaScript puros), servido pela própria API
- Recomendações baseadas no autor e no gênero mais bem avaliados pelo usuário, com o motivo de cada sugestão
- Documentação interativa gerada automaticamente (Swagger)
![Documentação Swagger](docs/swagger.png)
![Front-end](docs/frontend.png)

## Tecnologias

Python, FastAPI, SQLAlchemy 2.0, Pydantic, PostgreSQL (SQLite em desenvolvimento), JWT (PyJWT), bcrypt, httpx, Pytest, Docker e Docker Compose.
Front-end em HTML, CSS e JavaScript puros (sem framework e sem build).

## Arquitetura

```mermaid
flowchart LR
    Cliente([Cliente]) -->|HTTP| Routers

    subgraph API
        Routers[routers<br/>HTTP e autenticação] --> Services[services<br/>regras de negócio]
        Routers -.valida com.-> Schemas[schemas<br/>Pydantic]
        Services --> Models[models<br/>SQLAlchemy]
    end

    Models --> DB[(PostgreSQL / SQLite)]
    Services -->|httpx| OL[Open Library API]
```

Cada camada tem uma responsabilidade:

| Pasta | Responsabilidade |
|---|---|
| `app/routers/` | Recebe requisições HTTP e devolve respostas. Não tem regra de negócio. |
| `app/schemas/` | Modelos Pydantic: o formato dos dados que entram e saem da API. |
| `app/services/` | Regras de negócio: recomendação, integração externa, autenticação. |
| `app/models/` | Tabelas do banco, como classes SQLAlchemy. |
| `app/database/` | Engine e sessão do banco. |
| `tests/` | Testes automatizados. |

## Como rodar

### Com Docker (recomendado)

Requer Docker e Docker Compose.

```bash
git clone https://github.com/PauloAndreBO/Blibioteca-API.git
cd Biblioteca-API 
cp .env.example .env
```

No Windows, use `copy .env.example .env`.

Preencha o `.env`:

```bash
# SECRET_KEY (mínimo de 32 caracteres)
python -c "import secrets; print(secrets.token_hex(32))"

# POSTGRES_PASSWORD (use só letras e números)
python -c "import secrets; print(secrets.token_hex(16))"
```

Depois:

```bash
docker compose up --build
```

A API sobe em `http://localhost:8000` e a documentação em `http://localhost:8000/docs`. Os dados ficam num volume do Docker e sobrevivem a reinicializações.


## Front-end

Com a API rodando, abra `http://localhost:8000/`. Não precisa de Node nem de build: são arquivos estáticos em `frontend/`, servidos pela FastAPI com `StaticFiles`.

Telas: cadastro e login, meus livros (lista paginada, cadastro, exclusão e avaliação), busca na Open Library para preencher o cadastro e recomendações com o motivo de cada sugestão. A documentação da API continua em `/docs`.

Decisões:

- **Mesma origem da API:** não precisa de CORS, e `docker compose up` sobe tudo.
- **Sem framework:** o foco do projeto é o backend, e o front mostra como a API é consumida. Todas as chamadas passam por um único módulo (`frontend/js/api.js`), que coloca o token e converte os erros (401, 409, 422, 429 e 502/504) em mensagens.
- **Sem `innerHTML` com dados externos:** títulos, autores e resenhas entram na página com `textContent`, para evitar XSS.

Limitação do token: ele fica em `sessionStorage`, então não sobrevive ao fechamento da aba, mas qualquer JavaScript da página consegue lê-lo (por isso o cuidado com XSS). Em produção, o mais seguro seria um cookie `HttpOnly` com HTTPS. O JWT dura 30 minutos e não há refresh token: ao expirar, o front volta ao login.


### Sem Docker

Requer Python 3.11 ou superior.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env             # preencha SECRET_KEY
uvicorn app.main:app --reload
```

Neste modo a API usa SQLite (`biblioteca.db`).

## Variáveis de ambiente

| Variável | Obrigatória | Descrição |
|---|---|---|
| `SECRET_KEY` | Sim | Chave de assinatura do JWT, com no mínimo 32 caracteres. |
| `POSTGRES_PASSWORD` | Só no Docker | Senha do PostgreSQL. |
| `DATABASE_URL` | Não | URL do banco. Padrão: `sqlite:///./biblioteca.db`. |
| `OPEN_LIBRARY_CONTACT` | Não | E-mail enviado no `User-Agent`, como a Open Library pede. |
| `CORS_ORIGINS` | Não | Lista JSON de origens permitidas. Desligado por padrão. |

## Endpoints

Todas as rotas, exceto cadastro, login e `/health`, exigem o cabeçalho `Authorization: Bearer <token>`.

| Método | Rota | Descrição |
|---|---|---|
| POST | `/users` | Cadastra um usuário |
| POST | `/auth/login` | Login (formulário `username` e `password`), devolve o JWT |
| GET | `/users/me` | Dados do usuário logado |
| GET | `/books/search?q=` | Busca livros na Open Library |
| POST | `/books` | Cadastra um livro |
| GET | `/books` | Lista seus livros (`skip` e `limit`) |
| GET | `/books/{id}` | Consulta um livro |
| PATCH | `/books/{id}` | Atualiza campos de um livro |
| DELETE | `/books/{id}` | Remove um livro e sua avaliação |
| PUT | `/books/{id}/review` | Cria ou substitui a avaliação |
| GET | `/books/{id}/review` | Consulta a avaliação |
| DELETE | `/books/{id}/review` | Remove a avaliação |
| GET | `/recommendations` | Recomendações de leitura |
| GET | `/health` | Verificação de funcionamento |

## Exemplos de uso

Também dá para testar tudo pelo Swagger, em `/docs`.

**Cadastro**

```bash
curl -X POST http://localhost:8000/users \
  -H "Content-Type: application/json" \
  -d '{"email": "ana@email.com", "password": "senha12345"}'
```

```json
{
  "id": 1,
  "email": "ana@email.com",
  "created_at": "2026-12-07T15:30:00Z"
}
```

**Login**

```bash
curl -X POST http://localhost:8000/auth/login \
  -d "username=ana@email.com&password=senha12345"
```

```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer"
}
```

**Cadastro de um livro**

```bash
curl -X POST http://localhost:8000/books \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"title": "Dom Casmurro", "author": "Machado de Assis", "genre": "Romance", "year": 1899}'
```

```json
{
  "title": "Dom Casmurro",
  "author": "Machado de Assis",
  "genre": "Romance",
  "year": 1899,
  "external_id": null,
  "id": 1
}
```

**Avaliação**

```bash
curl -X PUT http://localhost:8000/books/1/review \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"rating": 5, "comment": "Ótimo livro"}'
```

```json
{
  "id": 1,
  "book_id": 1,
  "rating": 5,
  "comment": "Ótimo livro"
}
```

**Recomendações** (resposta ilustrativa: os livros variam conforme a Open Library)

```bash
curl http://localhost:8000/recommendations -H "Authorization: Bearer $TOKEN"
```

```json
{
  "favorite_author": "Machado de Assis",
  "favorite_genre": "Romance",
  "recommendations": [
    {
      "title": "Memórias Póstumas de Brás Cubas",
      "author": "Machado de Assis",
      "genre": "Romance",
      "year": 1881,
      "external_id": "OL123W",
      "reason": "Porque você avaliou bem livros de Machado de Assis"
    }
  ]
}
```

## Como a recomendação funciona

1. Considera só os livros que o usuário avaliou com nota 4 ou 5.
2. Soma as notas por autor e por gênero. O de maior soma é o favorito, o que dá mais peso ao que o usuário mais gostou.
3. Busca na Open Library livros do autor favorito e do gênero favorito.
4. Descarta o que o usuário já tem, compara por identificador externo e por título e autor.
5. Devolve cada sugestão com o motivo (`reason`).

Se uma das duas buscas falhar, a outra ainda alimenta a resposta. A API só devolve 502 ou 504 quando as duas falham.

## Testes

```bash
python -m pytest -v
```

Ou dentro do container:

```bash
docker compose run --rm api python -m pytest -q
```

São 95 testes. Eles usam um banco SQLite em memória e simulam a Open Library (mock), então rodam sem internet. Cobrem autenticação, CRUD, isolamento entre usuários, avaliações, recomendação, falhas da API externa, limite de tentativas de login, CORS e a validação da chave secreta.

## Decisões técnicas

- **Arquitetura em camadas:** o router só lida com HTTP, e as regras ficam nos services. Os services levantam exceções próprias, e o router as traduz em status HTTP.
- **Schemas separados dos models:** a API nunca devolve o hash da senha, porque o schema de resposta não tem esse campo.
- **404 em vez de 403** para recurso de outro usuário: a API não revela que o id existe.
- **Isolamento no banco:** toda consulta de livros filtra por `user_id`, que vem do token e nunca do corpo da requisição.
- **Open Library em vez do Google Books:** não exige chave de API, então o projeto roda sem configuração externa.
- **Resiliência na API externa:** timeout, exceções próprias e tratamento de respostas malformadas, com 502 ou 504 em vez de 500.
- **Conflitos de gravação:** a regra final de unicidade é do banco. O `IntegrityError` é capturado e vira 409 (condição de corrida).
- **Segurança do login:** limite de tentativas por IP e e-mail (429 com `Retry-After`), mensagem de erro idêntica para e-mail inexistente e senha errada, e verificação de hash também para e-mail inexistente, para o tempo de resposta não revelar quais contas existem.
- **Configuração por ambiente:** a troca de SQLite para PostgreSQL é só uma variável (`DATABASE_URL`), sem mudar código.
- **Falha cedo:** a aplicação recusa iniciar com `SECRET_KEY` ausente ou curta.

## Limitações conhecidas

- O gênero vem do primeiro `subject` da Open Library, que é irregular. A recomendação por gênero tem qualidade variável.
- O limitador de login guarda dados em memória: reiniciar o servidor zera os contadores, e com vários workers cada um teria a sua contagem. Em produção se usaria Redis.
- Atrás de um proxy reverso, o IP lido seria o do proxy.
- Sem migrações de banco: as tabelas são criadas na inicialização (`create_all`). Para evoluir o esquema, o próximo passo é o Alembic.
- O token JWT dura 30 minutos, sem refresh token nem revogação.
- Em produção, a API deve ficar atrás de HTTPS.

## Próximos passos

- Estantes (lendo, quero ler, lido)
- Recomendação por similaridade de gêneros
- Migrações com Alembic
- Cache das buscas na Open Library
- Frontend simples consumindo a API