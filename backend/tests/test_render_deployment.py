"""Live Render deployment smoke test for SEEDS MongoDB workflows."""

import time

import httpx

from app.core.database import connect_database


BASE_URL = "https://seeds-r3p5.onrender.com"


def test_render_mongo_workflows():
    stamp = str(int(time.time()))
    student_email = f"render.verify.{stamp}@example.org"
    faculty_email = f"render.faculty.verify.{stamp}@example.org"
    db = connect_database()
    try:
        with httpx.Client(base_url=BASE_URL, timeout=60.0) as client:
            health = client.get("/health")
            assert health.status_code == 200
            assert health.json()["database_status"] == "connected"
            assert client.get("/").status_code == 200
            assert client.get("/docs").status_code == 200

            register = client.post("/api/v1/auth/register", json={
                "email": student_email,
                "password": "Verify@2026",
                "full_name": "Temporary Render Verification Student",
                "role_name": "STUDENT",
                "phone": "",
                "department_id": 1,
                "roll_number": f"RENDER-{stamp}",
                "program": "B.Tech",
                "year_of_study": 3,
            })
            assert register.status_code == 201, register.text
            login = client.post("/api/v1/auth/login", json={
                "email": student_email,
                "password": "Verify@2026",
            })
            assert login.status_code == 200, login.text
            student_headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

            metadata = client.get("/api/v1/auth/meta").json()
            categories = client.get("/api/v1/projects/categories").json()
            payload = {
                "title": f"Temporary Render Verification {stamp}",
                "description": "Temporary project used to verify the deployed MongoDB workflow.",
                "department_id": metadata["departments"][0]["id"],
                "team_name": "Render Verification Team",
                "team_leader_name": "Temporary Render Verification Student",
                "contact_email": student_email,
                "members": [{
                    "name": "Temporary Render Verification Student",
                    "roll_number": f"RENDER-{stamp}",
                    "email": student_email,
                    "role_in_team": "Team Leader",
                }],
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
                "submission_key": f"render-student-{stamp}",
            }
            created = client.post("/api/v1/projects", headers=student_headers, json=payload)
            assert created.status_code == 201, created.text
            project_id = created.json()["id"]

            pdf = b"%PDF-1.4\nTemporary Render proposal\n%%EOF"
            uploaded = client.post(
                f"/api/v1/projects/{project_id}/attachments",
                headers=student_headers,
                files={"file": ("render-verification.pdf", pdf, "application/pdf")},
                data={"file_type": "proposal_pdf", "is_confidential": "true"},
            )
            assert uploaded.status_code == 200, uploaded.text
            assert uploaded.json()["file_size_bytes"] == len(pdf)

            duplicate = client.post("/api/v1/projects", headers=student_headers, json=payload)
            assert duplicate.status_code == 201, duplicate.text
            assert duplicate.json()["id"] == project_id
            retrieved = client.get(f"/api/v1/projects/{project_id}", headers=student_headers)
            assert retrieved.status_code == 200, retrieved.text
            assert len(retrieved.json()["attachments"]) == 1
            assert "data" not in retrieved.json()["attachments"][0]
            my_projects = client.get("/api/v1/projects", headers=student_headers)
            assert my_projects.status_code == 200, my_projects.text
            assert project_id in {item["id"] for item in my_projects.json()["items"]}

            no_attachment = client.post(
                "/api/v1/projects",
                headers=student_headers,
                json={
                    **payload,
                    "title": f"Temporary Render No Attachment {stamp}",
                    "submission_key": f"render-no-file-{stamp}",
                },
            )
            assert no_attachment.status_code == 201, no_attachment.text
            assert no_attachment.json()["attachments"] == []

            faculty_register = client.post("/api/v1/auth/register", json={
                "email": faculty_email,
                "password": "Verify@2026",
                "full_name": "Temporary Render Verification Faculty",
                "role_name": "FACULTY",
                "phone": "",
                "department_id": metadata["departments"][0]["id"],
                "employee_id": f"RENDER-FAC-{stamp}",
            })
            assert faculty_register.status_code == 201, faculty_register.text
            faculty_login = client.post("/api/v1/auth/login", json={
                "email": faculty_email,
                "password": "Verify@2026",
            })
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
