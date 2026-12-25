from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db import Base, get_session
from app.main import app


def test_liveness_and_validation_error_shape():
    client = TestClient(app)
    assert client.get("/health/live").json() == {"status": "ok"}
    response = client.get("/openings", params={"moves": "e2e5"})
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


def test_openings_endpoint_with_empty_database():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine)

    def override_session():
        with session_factory() as session:
            yield session

    app.dependency_overrides[get_session] = override_session
    try:
        response = TestClient(app).get("/openings")
        assert response.status_code == 200
        assert response.json() == {"prefix": [], "color": None, "games": 0, "next_moves": []}
    finally:
        app.dependency_overrides.clear()
