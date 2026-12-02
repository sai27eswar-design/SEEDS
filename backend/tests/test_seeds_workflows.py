"""End-to-end API integration tests for SEEDS authentication, RBAC, projects, labs, AI, partners, and admin."""

import os
from pathlib import Path
import pytest
from fastapi.testclient import TestClient

os.environ["ENVIRONMENT"] = "test"
os.environ["DATABASE_URL"] = "sqlite:///./test_seeds.db"
os.environ["UPLOAD_DIR"] = "./test_uploads"

from app.core.database import Base, engine, SessionLocal  # noqa: E402
from app.db.seed import seed_database  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="module")
def client():
    test_db = Path("./test_seeds.db")
    if test_db.exists():
        test_db.unlink()
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()

    with TestClient(app) as c:
        yield c

    engine.dispose()
    if test_db.exists():
        test_db.unlink()


def _login(client: TestClient, email: str, password: str = "Seeds@2026") -> dict:
    resp = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, resp.text
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_authentication_and_demo_accounts(client: TestClient):
    # Invalid password rejected
    bad = client.post("/api/v1/auth/login", json={"email": "student@vrsiddhartha.ac.in", "password": "wrong"})
    assert bad.status_code == 401

    # Valid login + /me + logout revocation
    headers = _login(client, "student@vrsiddhartha.ac.in")
    me = client.get("/api/v1/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["role_name"] == "STUDENT"

    logout_res = client.post("/api/v1/auth/logout", headers=headers)
    assert logout_res.status_code == 200
    me_after = client.get("/api/v1/auth/me", headers=headers)
    assert me_after.status_code == 401


def test_rbac_and_partner_approval_gate(client: TestClient):
    student_headers = _login(client, "student@vrsiddhartha.ac.in")
    partner_headers = _login(client, "msme@vrsiddhartha.ac.in")

    # Student cannot access admin analytics or faculty review endpoints
    assert client.get("/api/v1/admin/users", headers=student_headers).status_code == 403
    assert client.post("/api/v1/projects/1/review", json={"decision": "APPROVED"}, headers=student_headers).status_code == 403

    # Pending partner account cannot log in until approved
    pending_login = client.post("/api/v1/auth/login", json={"email": "greenfutures.ngo@example.org", "password": "Seeds@2026"})
    assert pending_login.status_code == 403

    # Partner cannot access Seed-stage (non-public) project SEEDS-2026-0005
    all_student_projects = client.get("/api/v1/projects", headers=_login(client, "faculty@vrsiddhartha.ac.in")).json()["items"]
    crop_proj = next(p for p in all_student_projects if p["title"] == "AI-Based Crop Monitoring")
    assert client.get(f"/api/v1/projects/{crop_proj['id']}", headers=partner_headers).status_code == 403


def test_project_submission_ai_and_tracking(client: TestClient):
    student_headers = _login(client, "student@vrsiddhartha.ac.in")
    meta = client.get("/api/v1/auth/meta").json()
    cats = client.get("/api/v1/projects/categories").json()
    eqs = client.get("/api/v1/labs/equipment").json()
    esp32 = next(e for e in eqs if "ESP32" in e["name"])

    # AI Assistant checks
    ai_cat = client.post(
        "/api/v1/ai/categorize",
        json={"title": "Smart Solar Grid Monitor", "description": "ESP32 telemetry for solar inverter", "problem_statement": "Power loss in campus panels"},
        headers=student_headers,
    )
    assert ai_cat.status_code == 200
    assert "suggested_category" in ai_cat.json()

    # Submit 5-step project
    payload = {
        "title": "Smart Campus Rainwater Harvesting Telemetry",
        "description": "Ultrasonic cistern level monitoring and automated overflow routing for campus blocks.",
        "department_id": meta["departments"][0]["id"],
        "team_name": "HydroGuard VR",
        "team_leader_name": "Aarav Sai Kiran",
        "contact_email": "student@vrsiddhartha.ac.in",
        "members": [{"name": "Aarav Sai Kiran", "roll_number": "238W1A0501", "role_in_team": "Lead"}],
        "problem_statement": "Campus overhead rainwater tanks overflow during monsoon storms without live alerts.",
        "proposed_solution": "ESP32 + ultrasonic level sensors publishing tank capacity telemetry to SEEDS campus dashboard.",
        "category_id": cats[1]["id"],
        "technologies_used": "ESP32, Ultrasonic Sensors, FastAPI",
        "expected_impact": "Saves 120,000 liters of harvested rainwater per semester.",
        "preferred_lab_id": esp32["laboratory_id"],
        "requested_equipment": [{"equipment_id": esp32["id"], "quantity": 2}],
        "estimated_budget": 9500,
        "is_draft": False,
    }
    created = client.post("/api/v1/projects", json=payload, headers=student_headers)
    assert created.status_code == 201, created.text
    proj = created.json()
    assert proj["reference_id"].startswith("SEEDS-")
    assert proj["lifecycle_stage"] == "SEED"
    assert proj["status"] == "SUBMITTED"

    # Notification and Email Outbox generated
    notifs = client.get("/api/v1/notifications", headers=student_headers).json()
    assert any(proj["reference_id"] in n["title"] for n in notifs["items"])
    outbox = client.get("/api/v1/notifications/email-outbox", headers=student_headers).json()
    assert any("SEEDS Project Submission Successful" in e["subject"] for e in outbox)


def test_faculty_approval_lab_stock_and_rejection(client: TestClient):
    faculty_headers = _login(client, "faculty@vrsiddhartha.ac.in")
    projects = client.get("/api/v1/projects", headers=faculty_headers).json()["items"]
    crop = next(p for p in projects if p["title"] == "AI-Based Crop Monitoring")

    eq_before = {e["id"]: e for e in client.get("/api/v1/labs/equipment").json()}
    requested_allocs = crop["lab_requests"][0]["allocations"]

    # Approve AI-Based Crop Monitoring & grant lab access
    approve_res = client.post(
        f"/api/v1/projects/{crop['id']}/review",
        json={"decision": "APPROVED", "comments": "Cleared for Central IoT Lab prototyping."},
        headers=faculty_headers,
    )
    assert approve_res.status_code == 200, approve_res.text
    approved = approve_res.json()
    assert approved["lifecycle_stage"] == "SPROUT"
    assert approved["approval_reference_id"].startswith("SEEDS-APP-")
    assert approved["lab_requests"][0]["permission_id"].startswith("SEEDS-LAB-")

    # Verify inventory stock deducted accurately
    eq_after = {e["id"]: e for e in client.get("/api/v1/labs/equipment").json()}
    for alloc in requested_allocs:
        assert eq_after[alloc["equipment_id"]]["available_stock"] == eq_before[alloc["equipment_id"]]["available_stock"] - alloc["quantity"]

    # Test return equipment restores stock
    alloc_id = approved["lab_requests"][0]["allocations"][0]["id"]
    ret_res = client.post(f"/api/v1/labs/allocations/{alloc_id}/return", headers=faculty_headers)
    assert ret_res.status_code == 200
    eq_restored = {e["id"]: e for e in client.get("/api/v1/labs/equipment").json()}
    first_alloc = requested_allocs[0]
    assert eq_restored[first_alloc["equipment_id"]]["available_stock"] == eq_before[first_alloc["equipment_id"]]["available_stock"]

    # Test rejection requires reason
    rain_proj = next(p for p in projects if p["title"] == "Smart Campus Rainwater Harvesting Telemetry")
    bad_reject = client.post(
        f"/api/v1/projects/{rain_proj['id']}/review",
        json={"decision": "REJECTED", "rejection_reason": ""},
        headers=faculty_headers,
    )
    assert bad_reject.status_code == 400

    good_reject = client.post(
        f"/api/v1/projects/{rain_proj['id']}/review",
        json={"decision": "REJECTED", "rejection_reason": "Please include waterproof sensor enclosure specs."},
        headers=faculty_headers,
    )
    assert good_reject.status_code == 200
    assert good_reject.json()["status"] == "REJECTED"


def test_over_allocation_prevented(client: TestClient):
    student_headers = _login(client, "student@vrsiddhartha.ac.in")
    projects = client.get("/api/v1/projects", headers=student_headers).json()["items"]
    eqs = client.get("/api/v1/labs/equipment").json()
    dso = next(e for e in eqs if "Oscilloscope" in e["name"])

    res = client.post(
        "/api/v1/labs/requests",
        json={
            "project_id": projects[0]["id"],
            "laboratory_id": dso["laboratory_id"],
            "items": [{"equipment_id": dso["id"], "quantity": dso["available_stock"] + 10}],
        },
        headers=student_headers,
    )
    assert res.status_code == 400
    assert "exceeds available stock" in res.json()["detail"]


def test_partner_evaluation_and_collaboration(client: TestClient):
    partner_headers = _login(client, "msme@vrsiddhartha.ac.in")
    discoverable = client.get("/api/v1/projects", headers=partner_headers).json()["items"]
    assert len(discoverable) >= 2
    target = next(p for p in discoverable if p["lifecycle_stage"] == "SAPLING")

    eval_res = client.post(
        f"/api/v1/partners/projects/{target['id']}/evaluate",
        json={
            "feasibility_score": 9.0,
            "innovation_score": 9.2,
            "social_impact_score": 8.8,
            "market_potential_score": 9.0,
            "scalability_score": 8.5,
            "technical_feedback": "Strong commercial readiness.",
            "deployment_interest": True,
        },
        headers=partner_headers,
    )
    assert eval_res.status_code == 201

    collab_res = client.post(
        "/api/v1/partners/collaborations",
        json={
            "project_id": target["id"],
            "collaboration_type": "Pilot Deployment",
            "proposal_message": "We would like to sponsor a 60-day MSME pilot.",
            "proposed_support": "₹75,000 field trial grant",
        },
        headers=partner_headers,
    )
    assert collab_res.status_code == 201

    updated = client.get(f"/api/v1/projects/{target['id']}", headers=partner_headers).json()
    assert updated["lifecycle_stage"] == "HARVEST"


def test_admin_exports_and_audit_logs(client: TestClient):
    admin_headers = _login(client, "incubation@vrsiddhartha.ac.in")
    csv_res = client.get("/api/v1/admin/export/csv", headers=admin_headers)
    assert csv_res.status_code == 200
    assert "SEEDS-2026-0001" in csv_res.text

    pdf_res = client.get("/api/v1/admin/export/pdf", headers=admin_headers)
    assert pdf_res.status_code == 200
    assert pdf_res.content[:4] == b"%PDF"

    logs = client.get("/api/v1/admin/audit-logs", headers=admin_headers)
    assert logs.status_code == 200
    assert len(logs.json()) >= 3
