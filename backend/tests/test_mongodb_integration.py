"""Live MongoDB integration checks for SEEDS workflows."""

from datetime import datetime
import time

import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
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


def test_registration_login_project_submission_and_retrieval(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
):
    stamp = str(int(time.time()))
    student_email = f"copilot.verify.{stamp}@example.org"
    faculty_email = f"copilot.faculty.verify.{stamp}@example.org"
    db = connect_database()
    try:
        student_register = client.post("/api/v1/auth/register", json={
            "email": student_email,
            "password": "Verify@2026",
            "full_name": "Temporary Verification Student",
            "role_name": "STUDENT",
            "phone": "",
            "department_id": 1,
            "roll_number": f"VERIFY-{stamp}",
            "program": "B.Tech",
            "year_of_study": 3,
        })
        assert student_register.status_code == 201, student_register.text
        student_login = client.post(
            "/api/v1/auth/login",
            json={"email": student_email, "password": "Verify@2026"},
        )
        assert student_login.status_code == 200, student_login.text
        student_headers = {"Authorization": f"Bearer {student_login.json()['access_token']}"}

        categories = client.get("/api/v1/projects/categories").json()
        metadata = client.get("/api/v1/auth/meta").json()
        equipment = db["equipment"].find_one({"maintenance_status": "OPERATIONAL"})
        assert equipment is not None
        payload = {
            "title": f"Temporary MongoDB Verification {stamp}",
            "description": "Temporary project used to verify MongoDB project submission and retrieval.",
            "department_id": metadata["departments"][0]["id"],
            "team_name": "Verification Team",
            "team_leader_name": "Temporary Verification Student",
            "contact_email": student_email,
            "members": [{
                "name": "Temporary Verification Student",
                "roll_number": f"VERIFY-{stamp}",
                "email": student_email,
                "role_in_team": "Team Leader",
            }],
            "problem_statement": "Verify the MongoDB project lifecycle end to end.",
            "proposed_solution": "Store and retrieve a temporary project in MongoDB.",
            "category_id": categories[0]["id"],
            "technologies_used": "FastAPI, MongoDB",
            "innovation_description": "Temporary verification",
            "expected_impact": "No production impact",
            "project_objectives": "Verify CRUD",
            "preferred_lab_id": None,
            "required_components": "Test equipment",
            "expected_usage_duration": "1 Day",
            "preferred_dates": "",
            "additional_requirements": "",
            "requested_equipment": [{"equipment_id": equipment["id"], "quantity": 1}],
            "estimated_budget": 1000,
            "funding_requirements": "",
            "is_draft": False,
            "submission_key": f"verify-student-{stamp}",
        }
        created = client.post("/api/v1/projects", headers=student_headers, json=payload)
        assert created.status_code == 201, created.text
        project_id = created.json()["id"]
        assert created.json()["reference_id"].startswith(f"SEEDS-{datetime.now().year}-")
        assert created.json()["owner_id"] == student_login.json()["user"]["id"]

        unsupported = client.post(
            f"/api/v1/projects/{project_id}/attachments",
            headers=student_headers,
            files={"file": ("unsupported.exe", b"test", "application/octet-stream")},
        )
        assert unsupported.status_code == 400
        invalid_contents = client.post(
            f"/api/v1/projects/{project_id}/attachments",
            headers=student_headers,
            files={"file": ("invalid.pdf", b"not a PDF", "application/pdf")},
        )
        assert invalid_contents.status_code == 400

        monkeypatch.setattr(get_settings(), "MAX_UPLOAD_SIZE_MB", 1)
        oversized = client.post(
            f"/api/v1/projects/{project_id}/attachments",
            headers=student_headers,
            files={"file": ("oversized.pdf", b"x" * (1024 * 1024 + 1), "application/pdf")},
        )
        assert oversized.status_code == 400

        pdf = b"%PDF-1.4\nTemporary test proposal\n%%EOF"
        uploaded = client.post(
            f"/api/v1/projects/{project_id}/attachments",
            headers=student_headers,
            files={"file": ("verification.pdf", pdf, "application/pdf")},
            data={"file_type": "proposal_pdf", "is_confidential": "true"},
        )
        assert uploaded.status_code == 200, uploaded.text
        assert uploaded.json()["file_size_bytes"] == len(pdf)
        assert "data" not in uploaded.json()
        duplicate_upload = client.post(
            f"/api/v1/projects/{project_id}/attachments",
            headers=student_headers,
            files={"file": ("verification.pdf", pdf, "application/pdf")},
            data={"file_type": "proposal_pdf", "is_confidential": "true"},
        )
        assert duplicate_upload.status_code == 200, duplicate_upload.text
        assert duplicate_upload.json()["id"] == uploaded.json()["id"]

        retrieved = client.get(f"/api/v1/projects/{project_id}", headers=student_headers)
        assert retrieved.status_code == 200, retrieved.text
        assert len(retrieved.json()["attachments"]) == 1
        assert "data" not in retrieved.json()["attachments"][0]
        downloaded = client.get(
            f"/api/v1/projects/{project_id}/attachments/{uploaded.json()['id']}/download",
            headers=student_headers,
        )
        assert downloaded.status_code == 200
        assert downloaded.content == pdf

        duplicate_submission = client.post(
            "/api/v1/projects", headers=student_headers, json=payload
        )
        assert duplicate_submission.status_code == 201, duplicate_submission.text
        assert duplicate_submission.json()["id"] == project_id
        assert db["projects"].count_documents({"submission_key": payload["submission_key"]}) == 1

        saved = db["projects"].find_one({"id": project_id})
        assert saved["owner_id"] == db["users"].find_one({"email": student_email})["_id"]
        assert saved["members"][0]["roll_number"] == f"VERIFY-{stamp}"
        assert saved["requested_equipment"] == payload["requested_equipment"]
        assert saved["estimated_budget"] == 1000
        assert saved["faculty_review_status"] == "PENDING"
        assert saved["attachments"][0]["data"] == pdf
        assert saved["attachments"][0]["is_confidential"] is True

        no_attachment_payload = {
            **payload,
            "title": f"Temporary No Attachment Verification {stamp}",
            "submission_key": f"verify-no-file-{stamp}",
        }
        no_attachment = client.post(
            "/api/v1/projects", headers=student_headers, json=no_attachment_payload
        )
        assert no_attachment.status_code == 201, no_attachment.text
        assert no_attachment.json()["attachments"] == []

        faculty_register = client.post("/api/v1/auth/register", json={
            "email": faculty_email,
            "password": "Verify@2026",
            "full_name": "Temporary Verification Faculty",
            "role_name": "FACULTY",
            "phone": "",
            "department_id": metadata["departments"][0]["id"],
            "employee_id": f"FAC-VERIFY-{stamp}",
        })
        assert faculty_register.status_code == 201, faculty_register.text
        faculty_login = client.post(
            "/api/v1/auth/login",
            json={"email": faculty_email, "password": "Verify@2026"},
        )
        assert faculty_login.status_code == 200, faculty_login.text
        faculty_headers = {"Authorization": f"Bearer {faculty_login.json()['access_token']}"}
        faculty_queue = client.get("/api/v1/projects", headers=faculty_headers)
        assert faculty_queue.status_code == 200, faculty_queue.text
        queued_ids = {item["id"] for item in faculty_queue.json()["items"]}
        assert project_id in queued_ids
        assert no_attachment.json()["id"] in queued_ids
    finally:
        users = list(db["users"].find({"email": {"$in": [student_email, faculty_email]}}))
        owner_ids = [user["_id"] for user in users]
        project_ids = [
            project["_id"]
            for project in db["projects"].find({"owner_id": {"$in": owner_ids}})
        ]
        if project_ids:
            for collection in (
                "project_status_history",
                "project_reviews",
                "partner_evaluations",
                "lab_requests",
                "messages",
                "collaboration_requests",
                "mentorship_requests",
                "ai_analysis",
            ):
                db[collection].delete_many({"project_id": {"$in": project_ids}})
            db["projects"].delete_many({"_id": {"$in": project_ids}})
        for user in users:
            user_id = user["_id"]
            db["student_profiles"].delete_many({"user_id": user_id})
            db["faculty_profiles"].delete_many({"user_id": user_id})
            db["partner_profiles"].delete_many({"user_id": user_id})
            db["notifications"].delete_many({"recipient_id": user_id})
            db["audit_logs"].delete_many({"actor_id": str(user_id)})
            db["user_sessions"].delete_many({"user_id": user_id})
            db["password_resets"].delete_many({"user_id": user_id})
            db["users"].delete_one({"_id": user_id})
