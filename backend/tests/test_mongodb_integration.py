"""Live MongoDB integration checks for SEEDS workflows."""

import time

import pytest
from fastapi.testclient import TestClient

from app.core.database import connect_database
from app.main import app


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_health_root_docs_and_mongodb_crud(client: TestClient):
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["database_status"] == "connected"
    assert client.get("/").status_code == 200
    assert client.get("/docs").status_code == 200

    db = connect_database()
    ping = db.command("ping")
    assert ping.get("ok") == 1.0


def test_registration_login_project_submission_and_retrieval(client: TestClient):
    stamp = str(int(time.time()))
    email = f"copilot.verify.{stamp}@example.org"

    register = client.post("/api/v1/auth/register", json={
        "email": email,
        "password": "Verify@2026",
        "full_name": "Temporary Verification",
        "role_name": "STUDENT",
        "phone": "",
        "department_id": 1,
        "roll_number": f"VERIFY-{stamp}",
        "program": "B.Tech",
        "year_of_study": 3,
    })
    assert register.status_code == 201, register.text

    login = client.post("/api/v1/auth/login", json={"email": email, "password": "Verify@2026"})
    assert login.status_code == 200, login.text

    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    categories = client.get("/api/v1/projects/categories").json()
    metadata = client.get("/api/v1/auth/meta").json()

    created = client.post("/api/v1/projects", headers=headers, json={
        "title": f"Temporary MongoDB Verification {stamp}",
        "description": "Temporary project used to verify MongoDB registration authentication and CRUD workflows.",
        "department_id": metadata["departments"][0]["id"],
        "team_name": "Verification Team",
        "team_leader_name": "Temporary Verification",
        "contact_email": email,
        "members": [],
        "problem_statement": "Verify the MongoDB project lifecycle end to end.",
        "proposed_solution": "Store and retrieve a temporary project in MongoDB.",
        "category_id": categories[0]["id"],
        "technologies_used": "FastAPI, MongoDB",
        "innovation_description": "Temporary verification",
        "expected_impact": "No production impact",
        "project_objectives": "Verify CRUD",
        "preferred_lab_id": None,
        "required_components": "",
        "expected_usage_duration": "1 Day",
        "preferred_dates": "",
        "additional_requirements": "",
        "requested_equipment": [],
        "estimated_budget": 0,
        "funding_requirements": "",
        "is_draft": False,
    })
    assert created.status_code == 201, created.text

    project_id = created.json()["id"]
    retrieved = client.get(f"/api/v1/projects/{project_id}", headers=headers)
    assert retrieved.status_code == 200, retrieved.text

    db = connect_database()
    user = db["users"].find_one({"email": email})
    project = db["projects"].find_one({"id": project_id})
    assert user is not None
    assert project is not None

    db["projects"].delete_many({"owner_id": user["_id"]})
    db["student_profiles"].delete_many({"user_id": user["_id"]})
    db["notifications"].delete_many({"recipient_id": user["_id"]})
    db["audit_logs"].delete_many({"actor_id": str(user["_id"])})
    db["user_sessions"].delete_many({"user_id": user["_id"]})
    db["password_resets"].delete_many({"user_id": user["_id"]})
    db["users"].delete_one({"_id": user["_id"]})
