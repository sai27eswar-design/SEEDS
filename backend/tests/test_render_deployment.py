"""Live Render deployment smoke test for SEEDS MongoDB workflows."""

import time

import httpx

from app.core.database import connect_database


BASE_URL = "https://seeds-r3p5.onrender.com"


def test_render_mongo_workflows():
    stamp = str(int(time.time()))
    email = f"render.verify.{stamp}@example.org"

    with httpx.Client(base_url=BASE_URL, timeout=30.0) as client:
        health = client.get("/health")
        assert health.status_code == 200
        assert health.json()["database_status"] == "connected"
        assert client.get("/").status_code == 200
        assert client.get("/docs").status_code == 200

        register = client.post("/api/v1/auth/register", json={
            "email": email,
            "password": "Verify@2026",
            "full_name": "Temporary Render Verification",
            "role_name": "STUDENT",
            "phone": "",
            "department_id": 1,
            "roll_number": f"RENDER-{stamp}",
            "program": "B.Tech",
            "year_of_study": 3,
        })
        assert register.status_code == 201, register.text

        login = client.post("/api/v1/auth/login", json={"email": email, "password": "Verify@2026"})
        assert login.status_code == 200, login.text
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

        metadata = client.get("/api/v1/auth/meta").json()
        categories = client.get("/api/v1/projects/categories").json()
        created = client.post("/api/v1/projects", headers=headers, json={
            "title": f"Temporary Render Verification {stamp}",
            "description": "Temporary project used to verify the deployed MongoDB workflow.",
            "department_id": metadata["departments"][0]["id"],
            "team_name": "Render Verification Team",
            "team_leader_name": "Temporary Render Verification",
            "contact_email": email,
            "members": [],
            "problem_statement": "Verify deployed project submission and retrieval.",
            "proposed_solution": "Store and retrieve the project through MongoDB Atlas.",
            "category_id": categories[0]["id"],
            "technologies_used": "FastAPI, MongoDB, Render",
            "innovation_description": "Temporary deployment verification",
            "expected_impact": "No production impact",
            "project_objectives": "Verify deployed CRUD",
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
    assert user is not None
    db["projects"].delete_many({"owner_id": user["_id"]})
    db["student_profiles"].delete_many({"user_id": user["_id"]})
    db["notifications"].delete_many({"recipient_id": user["_id"]})
    db["audit_logs"].delete_many({"actor_id": str(user["_id"])} )
    db["user_sessions"].delete_many({"user_id": user["_id"]})
    db["password_resets"].delete_many({"user_id": user["_id"]})
    db["users"].delete_one({"_id": user["_id"]})
