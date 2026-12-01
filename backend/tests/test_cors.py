from fastapi.testclient import TestClient
from app.main import app


def test_local_vite_port_is_allowed():
    response = TestClient(app).options(
        "/api/upload",
        headers={
            "Origin": "http://localhost:5175",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5175"
