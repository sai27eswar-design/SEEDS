"""Idempotent MongoDB seed for demo accounts and campus data."""

from datetime import datetime, timezone
from bson import ObjectId
from pymongo.database import Database

from app.core.security import hash_password


def seed_database(db: Database) -> None:
    now = datetime.now(timezone.utc)
    role_defs = [
        ("STUDENT", "Student Innovator"), ("FACULTY", "Faculty Reviewer & Mentor"),
        ("LAB_ADMIN", "Laboratory Administrator"), ("INCUBATION_ADMIN", "Incubation Cell Admin"),
        ("MSME_PARTNER", "MSME Industry Partner"), ("NGO_PARTNER", "NGO Social Partner"),
        ("SUPER_ADMIN", "Super Administrator"),
    ]
    for name, display in role_defs:
        db["roles"].update_one({"name": name}, {"$set": {"name": name, "display_name": display, "updated_at": now}}, upsert=True)

    depts = [
        ("CSE", "Computer Science & Engineering", "Dr. K. Srinivas", "CSE Innovation Block"),
        ("ECE", "Electronics & Communication Engineering", "Dr. M. Padmavathi", "ECE & Embedded Block"),
        ("EEE", "Electrical & Electronics Engineering", "Dr. R. Venkatesh", "Power & Energy Wing"),
        ("MECH", "Mechanical Engineering", "Dr. P. Ramesh Babu", "Mechatronics Workshop"),
        ("CIVIL", "Civil Engineering", "Dr. S. Lakshmi", "Smart Infrastructure Block"),
        ("IT", "Information Technology", "Dr. A. Swapna", "IT Innovation Center"),
        ("AI&DS", "Artificial Intelligence & Data Science", "Dr. V. Karthik", "AI Research Wing"),
    ]
    for index, (code, name, head, building) in enumerate(depts, 1):
        db["departments"].update_one({"code": code}, {"$set": {"id": index, "code": code, "name": name, "head_name": head, "building": building, "is_active": True, "updated_at": now}}, upsert=True)

    categories = ["Artificial Intelligence", "Internet of Things", "Robotics", "Electronics", "Agriculture", "Healthcare", "Renewable Energy", "Environmental Sustainability", "Software Development", "Social Innovation", "Other"]
    for index, name in enumerate(categories, 1):
        db["project_categories"].update_one({"name": name}, {"$set": {"id": index, "name": name, "slug": name.lower().replace(" ", "-"), "description": f"{name} innovations and campus prototypes", "updated_at": now}}, upsert=True)

    db["system_settings"].update_one({"key": "require_institutional_email"}, {"$setOnInsert": {"value": "false", "description": "Enforce institutional student registration email"}}, upsert=True)
    if db["users"].find_one({"email": "student@vrsiddhartha.ac.in"}):
        return

    password_hash = hash_password("Seeds@2026")
    demos = [
        (1, "student@vrsiddhartha.ac.in", "Aarav Sai Kiran", "STUDENT", "Student Innovator", "CSE", "+91-98480-11223"),
        (2, "agri.squad@vrsiddhartha.ac.in", "Divya Sri Reddy", "STUDENT", "Student Innovator", "ECE", "+91-98480-22334"),
        (3, "faculty@vrsiddhartha.ac.in", "Prof. Nandini Rao", "FACULTY", "Faculty Reviewer & Mentor", "CSE", "+91-98480-33445"),
        (4, "labadmin@vrsiddhartha.ac.in", "Suresh Babu K.", "LAB_ADMIN", "Laboratory Administrator", "ECE", "+91-98480-44556"),
        (5, "incubation@vrsiddhartha.ac.in", "Dr. Raghavendra Prasad", "INCUBATION_ADMIN", "Incubation Cell Admin", "CSE", "+91-98480-55667"),
        (6, "msme@vrsiddhartha.ac.in", "Vikramaditya Mehta", "MSME_PARTNER", "MSME Industry Partner", None, "+91-99080-66778"),
        (7, "ngo@vrsiddhartha.ac.in", "Ananya Deshmukh", "NGO_PARTNER", "NGO Social Partner", None, "+91-99080-77889"),
        (8, "superadmin@vrsiddhartha.ac.in", "Dr. Principal Admin", "SUPER_ADMIN", "Super Administrator", "CSE", "+91-866-2582333"),
    ]
    dept_by_code = {d["code"]: d["id"] for d in db["departments"].find({})}
    created_ids = {}
    for numeric_id, email, name, role_name, role_display, dept_code, phone in demos:
        oid = ObjectId()
        created_ids[email] = oid
        db["users"].insert_one({"_id": oid, "id": numeric_id, "email": email, "password_hash": password_hash, "full_name": name, "phone": phone, "role_name": role_name, "role_display": role_display, "department_id": dept_by_code.get(dept_code), "is_active": True, "is_verified": True, "approval_status": "approved", "is_demo_account": True, "created_at": now, "updated_at": now})

    db["student_profiles"].insert_one({"_id": ObjectId(), "user_id": created_ids["student@vrsiddhartha.ac.in"], "roll_number": "238W1A0501", "program": "B.Tech", "year_of_study": 3, "section": "A", "skills": "Python, FastAPI, ESP32, React, Edge AI", "bio": "Lead Student Innovator.", "created_at": now, "updated_at": now})
    db["student_profiles"].insert_one({"_id": ObjectId(), "user_id": created_ids["agri.squad@vrsiddhartha.ac.in"], "roll_number": "238W1A0418", "program": "B.Tech", "year_of_study": 3, "section": "B", "skills": "Embedded C, Soil Sensors, Computer Vision", "bio": "", "created_at": now, "updated_at": now})
    for email, employee_id, designation, specialization in [
        ("faculty@vrsiddhartha.ac.in", "VRS-CSE-104", "Associate Professor", "Smart Campus Systems, Edge AI & IoT"),
        ("labadmin@vrsiddhartha.ac.in", "VRS-LAB-201", "Senior Technical Lab Administrator", "IoT Prototyping and Robotics"),
        ("incubation@vrsiddhartha.ac.in", "VRS-INC-001", "Director - Campus Incubation Cell", "Technology Commercialization"),
        ("superadmin@vrsiddhartha.ac.in", "VRS-ADM-000", "Institutional Super Administrator", "University ERP & Governance"),
    ]:
        db["faculty_profiles"].insert_one({"_id": ObjectId(), "user_id": created_ids[email], "employee_id": employee_id, "designation": designation, "specialization": specialization, "office_room": "", "is_available_mentor": True, "created_at": now, "updated_at": now})

    db["partner_profiles"].insert_one({"_id": ObjectId(), "user_id": created_ids["msme@vrsiddhartha.ac.in"], "organization_name": "Godavari SmartTech MSME Pvt Ltd", "partner_type": "MSME", "industry_sector": "Industrial IoT & CleanTech", "website": "", "registration_number": "", "location": "Vijayawada, Andhra Pradesh", "focus_areas": "Energy Optimization, Agro-IoT", "created_at": now, "updated_at": now})
    db["partner_profiles"].insert_one({"_id": ObjectId(), "user_id": created_ids["ngo@vrsiddhartha.ac.in"], "organization_name": "Haritha Grama Seva Foundation", "partner_type": "NGO", "industry_sector": "Rural Healthcare & Sustainable Agriculture", "website": "", "registration_number": "", "location": "Guntur & Krishna District, AP", "focus_areas": "Rural Diagnostics, Precision Farming", "created_at": now, "updated_at": now})

    lab_defs = [(1, "LAB-IOT-01", "Central IoT & Embedded Innovation Lab", dept_by_code["ECE"], "Block B, Ground Floor - Room 101", 40), (2, "LAB-ROB-02", "AI, Robotics & Autonomous Systems Lab", dept_by_code["CSE"], "CSE Innovation Wing - Room 204", 35), (3, "LAB-BIO-03", "Bio-Instrumentation & Smart Energy Lab", dept_by_code["EEE"], "EEE Block - Room 108", 30)]
    lab_ids = {}
    for numeric_id, code, name, department_id, location, capacity in lab_defs:
        oid = ObjectId()
        lab_ids[code] = oid
        db["laboratories"].insert_one({"_id": oid, "id": numeric_id, "code": code, "name": name, "department_id": department_id, "lab_admin_id": created_ids["labadmin@vrsiddhartha.ac.in"], "location": location, "capacity": capacity, "description": "SEEDS campus laboratory.", "created_at": now, "updated_at": now})

    equipment = [
        (lab_ids["LAB-IOT-01"], 1, "ESP32-WROOM-32 DevKit", "EQ-IOT-001", "Microcontrollers", 30, 24),
        (lab_ids["LAB-IOT-01"], 2, "Arduino Uno R3", "EQ-IOT-002", "Microcontrollers", 25, 19),
        (lab_ids["LAB-ROB-02"], 3, "Raspberry Pi 5 (8GB) Kit", "EQ-CMP-008", "Edge Compute", 18, 13),
        (lab_ids["LAB-BIO-03"], 4, "ECG Sensor Module", "EQ-BIO-013", "Healthcare Sensors", 14, 12),
    ]
    for laboratory_id, numeric_id, name, sku, category, total, available in equipment:
        db["equipment"].insert_one({"_id": ObjectId(), "id": numeric_id, "laboratory_id": laboratory_id, "name": name, "sku": sku, "category": category, "specifications": "", "total_quantity": total, "available_stock": available, "reserved_stock": total - available, "maintenance_status": "OPERATIONAL", "created_at": now, "updated_at": now})
