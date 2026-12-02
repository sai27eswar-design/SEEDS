"""CORS preflight tests for SEEDS frontend origins."""

from fastapi.testclient import TestClient

from app.main import app


ORIGINS = (
    "https://seeds-nu-nine.vercel.app",
    "https://seeds-git-main-fff-c201.vercel.app",
    "https://seeds-gvph9dqns-fff-c201.vercel.app",
)


def test_cors_preflight_from_vercel_origins():
    with TestClient(app) as client:
        for origin in ORIGINS:
            response = client.options(
                "/api/v1/auth/login",
                headers={
                    "Origin": origin,
                    "Access-Control-Request-Method": "POST",
                    "Access-Control-Request-Headers": "authorization,content-type,accept",
                },
            )
            assert response.status_code == 200
            assert response.headers["access-control-allow-origin"] == origin
            assert response.headers["access-control-allow-credentials"] == "true"
            allowed = response.headers["access-control-allow-methods"]
            for method in ("GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"):
                assert method in allowed
