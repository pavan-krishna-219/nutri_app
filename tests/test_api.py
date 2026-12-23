from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

import app as app_module
from backend.db import Base, get_db


def test_health_and_demo_seed(tmp_path, monkeypatch):
    db_path = tmp_path / "test_nutrition.db"
    engine = create_engine(
        f"sqlite:///{db_path}",
        connect_args={"check_same_thread": False},
    )
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    monkeypatch.setattr(app_module, "SessionLocal", TestingSessionLocal, raising=False)
    app_module.app.dependency_overrides[get_db] = override_get_db

    try:
        client = TestClient(app_module.app)
        health = client.get("/api/health")
        assert health.status_code == 200
        assert health.json()["status"] == "ok"

        seed = client.post("/api/demo-seed")
        assert seed.status_code in (200, 201)

        progress = client.get("/api/progress")
        assert progress.status_code == 200
        payload = progress.json()
        assert "entries" in payload and "summary" in payload

        export = client.get("/api/export/meals.csv")
        assert export.status_code == 200
        assert "text/csv" in export.headers.get("content-type", "")
    finally:
        app_module.app.dependency_overrides.clear()
        engine.dispose()
