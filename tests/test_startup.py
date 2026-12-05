from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect
from sqlalchemy.pool import StaticPool

import app.main as main_module


def test_tables_are_created_on_startup(monkeypatch):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    monkeypatch.setattr(main_module, "engine", engine)

    with TestClient(main_module.app):
        tables = set(inspect(engine).get_table_names())

    assert {"users", "books", "reviews"} <= tables