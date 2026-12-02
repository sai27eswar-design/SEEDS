"""Idempotent startup seed script for V.R. Siddhartha Deemed to be University SEEDS portal."""

import json
from datetime import datetime, timezone
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.labs import Equipment, EquipmentAllocation, LabRequest, Laboratory
from app.models.partners import CollaborationRequest, PartnerEvaluation
from app.models.projects import (
    Project,
    ProjectCategory,
    ProjectMember,
    ProjectReview,
    ProjectStatusHistory,
)
from app.models.system import AuditLog, EmailOutbox, Notification, SystemSetting
from app.models.users import (
    Department,
    FacultyProfile,
    PartnerProfile,
    Role,
    StudentProfile,
    User,
)
from app.services.notifications import render_seeds_email_html


def seed_database(db: Session) -> None:
    # 1. Roles (all 7 required RBAC roles)
    role_defs = [
        ("STUDENT", "Student Innovator", "Submit ideas, track 4-stage lifecycle, request lab access, connect with mentors."),
        ("FACULTY", "Faculty Reviewer & Mentor", "Review proposals, approve/reject projects, mentor student teams."),
        ("LAB_ADMIN", "Laboratory Administrator", "Manage campus lab inventory, approve equipment allocations, track returns."),
        ("INCUBATION_ADMIN", "Incubation Cell Admin", "Oversee campus innovation analytics, partner verification, reports."),
        ("MSME_PARTNER", "MSME Industry Partner", "Discover prototypes, evaluate readiness, initiate industry collaborations."),
        ("NGO_PARTNER", "NGO Social Partner", "Evaluate social impact prototypes and partner on field deployments."),
        ("SUPER_ADMIN", "Super Administrator", "Full institutional system administration and configuration."),
    ]
    roles_by_name: dict[str, Role] = {}
    for name, display, desc in role_defs:
        r = db.query(Role).filter(Role.name == name).first()
        if not r:
            r = Role(name=name, display_name=display, description=desc)
            db.add(r)
            db.flush()
        roles_by_name[name] = r

    # 2. Departments
    dept_defs = [
        ("CSE", "Computer Science & Engineering", "Dr. K. Srinivas", "CSE Innovation Block"),
        ("ECE", "Electronics & Communication Engineering", "Dr. M. Padmavathi", "ECE & Embedded Block"),
        ("EEE", "Electrical & Electronics Engineering", "Dr. R. Venkatesh", "Power & Energy Wing"),
        ("MECH", "Mechanical Engineering", "Dr. P. Ramesh Babu", "Mechatronics Workshop"),
        ("CIVIL", "Civil Engineering", "Dr. S. Lakshmi", "Smart Infrastructure Block"),
        ("IT", "Information Technology", "Dr. A. Swapna", "IT Innovation Center"),
        ("AI&DS", "Artificial Intelligence & Data Science", "Dr. V. Karthik", "AI Research Wing"),
    ]
    depts_by_code: dict[str, Department] = {}
    for code, name, head, bldg in dept_defs:
        d = db.query(Department).filter(Department.code == code).first()
        if not d:
            d = Department(code=code, name=name, head_name=head, building=bldg)
            db.add(d)
            db.flush()
        depts_by_code[code] = d

    # 3. Project Categories
    cat_names = [
        "Artificial Intelligence",
        "Internet of Things",
        "Robotics",
        "Electronics",
        "Agriculture",
        "Healthcare",
        "Renewable Energy",
        "Environmental Sustainability",
        "Software Development",
        "Social Innovation",
        "Other",
    ]
    cats_by_name: dict[str, ProjectCategory] = {}
    for cname in cat_names:
        slug = cname.lower().replace(" ", "-")
        c = db.query(ProjectCategory).filter(ProjectCategory.name == cname).first()
        if not c:
            c = ProjectCategory(name=cname, slug=slug, description=f"{cname} innovations and campus prototypes")
            db.add(c)
            db.flush()
        cats_by_name[cname] = c

    # 4. System Settings
    if not db.query(SystemSetting).filter(SystemSetting.key == "require_institutional_email").first():
        db.add(SystemSetting(key="require_institutional_email", value="false", description="Enforce @vrsiddhartha.ac.in/@vrsec.ac.in for student registration"))

    # If demo users already exist, skip recreating demo seed records
    if db.query(User).filter(User.email == "student@vrsiddhartha.ac.in").first():
        db.commit()
        return

    demo_pwd_hash = hash_password("Seeds@2026")

    def create_user(email: str, full_name: str, role_name: str, dept_code: str | None, phone: str) -> User:
        u = User(
            email=email,
            password_hash=demo_pwd_hash,
            full_name=full_name,
            phone=phone,
            role_id=roles_by_name[role_name].id,
            department_id=depts_by_code[dept_code].id if dept_code else None,
            is_active=True,
            is_verified=True,
            approval_status="approved",
            is_demo_account=True,
        )
        db.add(u)
        db.flush()
        return u

    student_main = create_user("student@vrsiddhartha.ac.in", "Aarav Sai Kiran", "STUDENT", "CSE", "+91-98480-11223")
    db.add(StudentProfile(user_id=student_main.id, roll_number="238W1A0501", program="B.Tech", year_of_study=3, section="A", skills="Python, FastAPI, ESP32, React, Edge AI", bio="Lead Student Innovator at V.R. Siddhartha Campus Incubation Cell."))

    student_agri = create_user("agri.squad@vrsiddhartha.ac.in", "Divya Sri Reddy", "STUDENT", "ECE", "+91-98480-22334")
    db.add(StudentProfile(user_id=student_agri.id, roll_number="238W1A0418", program="B.Tech", year_of_study=3, section="B", skills="Embedded C, Soil Sensors, Computer Vision, Raspberry Pi"))

    faculty_nandini = create_user("faculty@vrsiddhartha.ac.in", "Prof. Nandini Rao", "FACULTY", "CSE", "+91-98480-33445")
    db.add(FacultyProfile(user_id=faculty_nandini.id, employee_id="VRS-CSE-104", designation="Associate Professor & Innovation Coordinator", specialization="Smart Campus Systems, Edge AI & IoT", office_room="CSE-302"))

    lab_admin = create_user("labadmin@vrsiddhartha.ac.in", "Suresh Babu K.", "LAB_ADMIN", "ECE", "+91-98480-44556")
    db.add(FacultyProfile(user_id=lab_admin.id, employee_id="VRS-LAB-201", designation="Senior Technical Lab Administrator", specialization="IoT Prototyping, Robotics & Instrumentation", office_room="Central Innovation Lab 101"))

    incubation_admin = create_user("incubation@vrsiddhartha.ac.in", "Dr. Raghavendra Prasad", "INCUBATION_ADMIN", "CSE", "+91-98480-55667")
    db.add(FacultyProfile(user_id=incubation_admin.id, employee_id="VRS-INC-001", designation="Director - Campus Incubation Cell", specialization="Technology Commercialization & MSME Partnerships", office_room="Incubation Center Hub"))

    msme_partner = create_user("msme@vrsiddhartha.ac.in", "Vikramaditya Mehta", "MSME_PARTNER", None, "+91-99080-66778")
    db.add(PartnerProfile(user_id=msme_partner.id, organization_name="Godavari SmartTech MSME Pvt Ltd", partner_type="MSME", industry_sector="Industrial IoT & CleanTech", website="https://godavarismarttech.example.in", registration_number="UDYAM-AP-06-004192", location="Vijayawada, Andhra Pradesh", focus_areas="Energy Optimization, Agro-IoT, Campus Automation"))

    ngo_partner = create_user("ngo@vrsiddhartha.ac.in", "Ananya Deshmukh", "NGO_PARTNER", None, "+91-99080-77889")
    db.add(PartnerProfile(user_id=ngo_partner.id, organization_name="Haritha Grama Seva Foundation", partner_type="NGO", industry_sector="Rural Healthcare & Sustainable Agriculture", website="https://harithagrama.example.org", registration_number="AP-NGO-2021-884", location="Guntur & Krishna District, AP", focus_areas="Rural Diagnostics, Precision Farming, Clean Campus"))

    super_admin = create_user("superadmin@vrsiddhartha.ac.in", "Dr. Principal Admin", "SUPER_ADMIN", "CSE", "+91-866-2582333")
    db.add(FacultyProfile(user_id=super_admin.id, employee_id="VRS-ADM-000", designation="Institutional Super Administrator", specialization="University ERP & Governance", office_room="Administrative Block"))

    # Pending partner for Admin verification demonstration
    pending_partner = User(
        email="greenfutures.ngo@example.org",
        password_hash=demo_pwd_hash,
        full_name="Karthikeya Varma",
        phone="+91-97010-99881",
        role_id=roles_by_name["NGO_PARTNER"].id,
        is_active=True,
        is_verified=True,
        approval_status="pending",
        is_demo_account=False,
    )
    db.add(pending_partner)
    db.flush()
    db.add(PartnerProfile(user_id=pending_partner.id, organization_name="Green Futures Rural NGO", partner_type="NGO", industry_sector="Clean Water & Waste", location="Mangalagiri, AP"))

    # 5. Laboratories
    lab_iot = Laboratory(
        name="Central IoT & Embedded Innovation Lab",
        code="LAB-IOT-01",
        department_id=depts_by_code["ECE"].id,
        location="Block B, Ground Floor - Room 101",
        lab_admin_id=lab_admin.id,
        capacity=40,
        description="Equipped with microcontrollers, environmental sensors, oscilloscopes, and edge computing stations.",
    )
    lab_robotics = Laboratory(
        name="AI, Robotics & Autonomous Systems Lab",
        code="LAB-ROB-02",
        department_id=depts_by_code["CSE"].id,
        location="CSE Innovation Wing - Room 204",
        lab_admin_id=lab_admin.id,
        capacity=35,
        description="Dedicated to autonomous robotics, LiDAR navigation, GPU inference nodes, and vision prototypes.",
    )
    lab_health = Laboratory(
        name="Bio-Instrumentation & Smart Energy Lab",
        code="LAB-BIO-03",
        department_id=depts_by_code["EEE"].id,
        location="EEE Block - Room 108",
        lab_admin_id=lab_admin.id,
        capacity=30,
        description="Biomedical sensor testbeds, solar microgrid benches, and power electronics instrumentation.",
    )
    db.add_all([lab_iot, lab_robotics, lab_health])
    db.flush()

    # 6. Equipment Inventory
    equip_defs = [
        (lab_iot, "ESP32-WROOM-32 DevKit", "EQ-IOT-001", "Microcontrollers", "Dual-core Wi-Fi + BLE MCU, 38-pin", 30, 24),
        (lab_iot, "Arduino Uno R3", "EQ-IOT-002", "Microcontrollers", "ATmega328P, 14 Digital I/O, 6 Analog", 25, 19),
        (lab_iot, "Soil Moisture & NPK Sensor Kit", "EQ-AGR-003", "Sensors", "Capacitive moisture + RS485 NPK probe", 16, 12),
        (lab_iot, "IR Proximity & Ultrasonic Sensor Pack", "EQ-SEN-004", "Sensors", "HC-SR04 + IR Obstacle array", 40, 32),
        (lab_iot, "Digital Storage Oscilloscope (100MHz)", "EQ-INS-005", "Test Instruments", "4-Channel 1GSa/s Benchtop DSO", 8, 7),
        (lab_iot, "Digital Multimeter (True RMS)", "EQ-INS-006", "Test Instruments", "Fluke/Keysight precision bench multimeter", 20, 17),
        (lab_iot, "Function Generator (25MHz)", "EQ-INS-007", "Test Instruments", "Dual-channel arbitrary waveform generator", 6, 5),
        (lab_robotics, "Raspberry Pi 5 (8GB) Kit", "EQ-CMP-008", "Edge Compute", "Quad-core ARM Cortex-A76 + Power + Case", 18, 13),
        (lab_robotics, "2D LiDAR Scanner (RPLIDAR A1)", "EQ-ROB-009", "Robotics Sensors", "360-degree 12m range laser scanner", 8, 6),
        (lab_robotics, "High-Torque Servo Motor & Conveyor Kit", "EQ-ROB-010", "Actuators", "MG996R Metal Gear + Aluminum Conveyor", 12, 9),
        (lab_robotics, "Pi Camera Module v3 (12MP Autofocus)", "EQ-VIS-011", "Vision", "Sony IMX708 wide-angle camera", 15, 12),
        (lab_robotics, "Xilinx Artix-7 FPGA Development Board", "EQ-FPG-012", "FPGA Boards", "Basys 3 / Arty A7 prototyping board", 10, 9),
        (lab_health, "ECG Sensor Module (AD8232)", "EQ-BIO-013", "Healthcare Sensors", "Single-lead heart rate monitor + electrodes", 14, 12),
        (lab_health, "SpO2 & Pulse Oximeter (MAX30102)", "EQ-BIO-014", "Healthcare Sensors", "I2C optical pulse & blood oxygen sensor", 16, 14),
        (lab_health, "OLED/TFT LCD Display & Li-Ion Battery Module", "EQ-PWR-015", "Display & Power", "3.5-inch SPI TFT + 18650 BMS Shield", 22, 18),
        (lab_health, "100W Solar PV Panel & MPPT Charge Controller", "EQ-ENR-016", "Renewable Energy", "Monocrystalline PV + 20A MPPT Telemetry", 10, 7),
    ]
    eq_by_sku: dict[str, Equipment] = {}
    for lab, name, sku, cat, specs, total, avail in equip_defs:
        eq = Equipment(
            laboratory_id=lab.id,
            name=name,
            sku=sku,
            category=cat,
            specifications=specs,
            total_quantity=total,
            available_stock=avail,
            reserved_stock=total - avail,
            maintenance_status="OPERATIONAL",
        )
        db.add(eq)
        db.flush()
        eq_by_sku[sku] = eq

    # 7. Pre-Seeded Realistic V.R. Siddhartha Campus Projects
    # Project 1: BEN CAMPUS (Harvest / Completed)
    p1 = Project(
        reference_id="SEEDS-2026-0001",
        approval_reference_id="SEEDS-APP-2026-0001",
        title="BEN CAMPUS (Building Energy Negotiator)",
        description="AI-assisted smart campus energy management system monitoring classroom occupancy, temperature, AC status, and solar output to recommend energy-efficient room bookings across V.R. Siddhartha blocks.",
        department_id=depts_by_code["CSE"].id,
        team_name="EcoGrid Innovators",
        team_leader_name="Aarav Sai Kiran",
        contact_email="student@vrsiddhartha.ac.in",
        owner_id=student_main.id,
        mentor_id=faculty_nandini.id,
        problem_statement="University lecture halls and labs frequently run HVAC and lighting for small groups when energy-efficient, solar-powered rooms sit vacant, wasting 22-30% peak campus electricity.",
        proposed_solution="Deploy ESP32 occupancy + ambient telemetry nodes integrated with a FastAPI & Gemini optimization engine that negotiates room bookings against real-time rooftop solar generation.",
        category_id=cats_by_name["Renewable Energy"].id,
        technologies_used="Python, FastAPI, ESP32, MQTT, React, Solar MPPT Telemetry, Edge AI",
        innovation_description="Automated occupancy-solar energy negotiation algorithm reducing campus HVAC waste by 28%.",
        expected_impact="Saves ~18,500 kWh annually across 40 classrooms at V.R. Siddhartha campus.",
        project_objectives="1. Real-time classroom telemetry. 2. Solar-aware room scheduling. 3. Live Energy Dashboard.",
        preferred_lab_id=lab_health.id,
        required_components="ESP32-WROOM-32, Solar MPPT Telemetry, Current Transformers",
        expected_usage_duration="8 Weeks",
        preferred_dates="Aug 2026 - Oct 2026",
        estimated_budget=28500.0,
        funding_requirements="Campus Green Energy Seed Grant",
        lifecycle_stage="HARVEST",
        status="COLLABORATING",
        completion_percentage=100,
        is_public_discoverable=True,
        is_featured=True,
        share_contact_with_partners=True,
        is_demo_seed=True,
        ai_suggested_category="Renewable Energy",
        ai_summary=json.dumps({
            "problem": "Campus classrooms waste 22-30% HVAC energy due to uncoordinated room allocation.",
            "proposed_solution": "IoT + AI room booking negotiator matching occupancy with live solar generation.",
            "technology": "ESP32, MQTT, Python FastAPI, React, Solar MPPT Telemetry",
            "innovation": "Real-time Building Energy Negotiator balancing comfort and carbon footprint.",
            "expected_impact": "28% peak electricity reduction across academic blocks.",
            "equipment_requirements": "ESP32-WROOM-32 (x4), 100W Solar PV & MPPT Controller (x2)",
            "provider": "seed-verified-brief",
            "is_fallback": False,
        }),
        faculty_remarks="Flagship smart-campus deployment ready for MSME replication across regional colleges.",
    )
    db.add(p1)
    db.flush()
    db.add_all([
        ProjectMember(project_id=p1.id, name="Aarav Sai Kiran", roll_number="238W1A0501", email="student@vrsiddhartha.ac.in", role_in_team="Team Lead & Backend"),
        ProjectMember(project_id=p1.id, name="Sneha Latha P.", roll_number="238W1A0514", role_in_team="IoT Firmware"),
        ProjectMember(project_id=p1.id, name="Rohan Verma", roll_number="238W1A0209", role_in_team="Solar & Power Telemetry"),
    ])

    # Project 2: BEN — Campus Autonomous Assistant Robot (Sapling)
    p2 = Project(
        reference_id="SEEDS-2026-0002",
        approval_reference_id="SEEDS-APP-2026-0002",
        title="BEN — Campus Autonomous Assistant Robot",
        description="Autonomous indoor campus guide and lab-delivery rover using 2D LiDAR SLAM, Raspberry Pi 5 edge vision, and conversational voice guidance for visitors and students.",
        department_id=depts_by_code["CSE"].id,
        team_name="Siddhartha Robotics Guild",
        team_leader_name="Aarav Sai Kiran",
        contact_email="student@vrsiddhartha.ac.in",
        owner_id=student_main.id,
        mentor_id=faculty_nandini.id,
        problem_statement="New students, visiting industry delegates, and lab technicians spend significant time locating departmental labs and transporting small hardware kits across blocks.",
        proposed_solution="A differential-drive autonomous assistant robot running ROS2 on Raspberry Pi 5 with 2D LiDAR SLAM and obstacle avoidance.",
        category_id=cats_by_name["Robotics"].id,
        technologies_used="ROS2, Raspberry Pi 5, RPLIDAR A1, Python, OpenCV, Servo Actuators",
        innovation_description="Low-cost LiDAR SLAM campus concierge with secure RFID compartment delivery.",
        expected_impact="Assists 500+ visitors per semester and automates inter-lab component transfers.",
        project_objectives="1. Map Academic Block B. 2. Autonomous waypoint navigation. 3. Touch + Voice UI.",
        preferred_lab_id=lab_robotics.id,
        required_components="Raspberry Pi 5, RPLIDAR A1, Servo Motor Kit, Pi Camera",
        expected_usage_duration="6 Weeks",
        estimated_budget=42000.0,
        lifecycle_stage="SAPLING",
        status="PROTOTYPE_READY",
        completion_percentage=75,
        is_public_discoverable=True,
        is_featured=True,
        is_demo_seed=True,
        ai_suggested_category="Robotics",
        faculty_remarks="Prototype navigation demonstrated successfully in CSE corridor trials.",
    )
    db.add(p2)
    db.flush()
    db.add_all([
        ProjectMember(project_id=p2.id, name="Aarav Sai Kiran", roll_number="238W1A0501", role_in_team="Lead Architect"),
        ProjectMember(project_id=p2.id, name="Tejaswi N.", roll_number="238W1A0432", role_in_team="SLAM & Motor Control"),
    ])

    # Project 3: Solar-Powered Smart IoT Irrigation & Soil Analytics (Sapling)
    p3 = Project(
        reference_id="SEEDS-2026-0003",
        approval_reference_id="SEEDS-APP-2026-0003",
        title="Solar-Powered Smart IoT Irrigation & Soil Analytics",
        description="Off-grid solar-powered soil moisture, NPK nutrient, and evapotranspiration telemetry system automating drip irrigation valves for smallholder farms in Krishna district.",
        department_id=depts_by_code["ECE"].id,
        team_name="KrishiPulse Labs",
        team_leader_name="Divya Sri Reddy",
        contact_email="agri.squad@vrsiddhartha.ac.in",
        owner_id=student_agri.id,
        mentor_id=faculty_nandini.id,
        problem_statement="Smallholder farmers face 35-45% water wastage and uneven fertilizer application due to lack of real-time soil moisture and NPK data in off-grid fields.",
        proposed_solution="Solar-charged ESP32 sensor nodes paired with capacitive soil moisture & RS485 NPK probes triggering automated solenoid valves and mobile alerts.",
        category_id=cats_by_name["Agriculture"].id,
        technologies_used="ESP32, Capacitive Soil Sensors, RS485 NPK, Solar MPPT, LoRa/MQTT, React",
        innovation_description="Zero-grid maintenance solar irrigation node engineered under ₹6,500 per acre.",
        expected_impact="Reduces agricultural water consumption by 38% and increases crop yield consistency.",
        project_objectives="1. Field-rugged sensor enclosure. 2. Automated pump scheduling. 3. Telugu/English advisory alerts.",
        preferred_lab_id=lab_iot.id,
        required_components="ESP32, Soil Moisture & NPK Kit, 100W Solar PV & MPPT",
        expected_usage_duration="6 Weeks",
        estimated_budget=24000.0,
        lifecycle_stage="SAPLING",
        status="PROTOTYPE_READY",
        completion_percentage=75,
        is_public_discoverable=True,
        is_featured=True,
        is_demo_seed=True,
        ai_suggested_category="Agriculture",
        faculty_remarks="Bench validation complete; ready for NGO rural farm pilot deployment.",
    )
    db.add(p3)
    db.flush()
    db.add_all([
        ProjectMember(project_id=p3.id, name="Divya Sri Reddy", roll_number="238W1A0418", role_in_team="Team Lead & Hardware"),
        ProjectMember(project_id=p3.id, name="Manoj Kumar G.", roll_number="238W1A0241", role_in_team="Solar & Valve Control"),
    ])

    # Project 4: Smart Waste Management (Sprout / Lab Approved)
    p4 = Project(
        reference_id="SEEDS-2026-0004",
        approval_reference_id="SEEDS-APP-2026-0004",
        title="Smart Waste Management",
        description="Automated campus waste segregation conveyor using IR proximity arrays, moisture detection, and servo-actuated sorting chutes with bin fill-level telemetry.",
        department_id=depts_by_code["MECH"].id,
        team_name="CleanCampus MechSquad",
        team_leader_name="Aarav Sai Kiran",
        contact_email="student@vrsiddhartha.ac.in",
        owner_id=student_main.id,
        mentor_id=faculty_nandini.id,
        problem_statement="Mixed dry and wet campus waste reduces recycling recovery rates and causes overflowing bins near hostel and canteen blocks.",
        proposed_solution="Arduino-controlled miniature conveyor belt with IR detection, inductive metal sensing, and dual servo diverter gates.",
        category_id=cats_by_name["Environmental Sustainability"].id,
        technologies_used="Arduino Uno, IR Sensors, Servo Motor, Conveyor Kit, Ultrasonic Level Sensing",
        innovation_description="Modular retrofit sorting lid and conveyor unit compatible with existing university bins.",
        expected_impact="Improves campus dry-waste recyclability above 82% across dining and hostel zones.",
        project_objectives="1. Build sorting conveyor. 2. Calibrate wet/dry/metal sensors. 3. Campus canteen trial.",
        preferred_lab_id=lab_iot.id,
        required_components="Arduino Uno, IR Sensors, Servo Motor, Conveyor Kit",
        expected_usage_duration="5 Weeks",
        estimated_budget=16500.0,
        lifecycle_stage="SPROUT",
        status="APPROVED",
        completion_percentage=50,
        is_public_discoverable=False,
        is_demo_seed=True,
        ai_suggested_category="Environmental Sustainability",
        faculty_remarks="Approved for Central IoT Lab fabrication; permission SEEDS-LAB-2026-0014 issued.",
    )
    db.add(p4)
    db.flush()

    # Project 5: AI-Based Crop Monitoring (Seed / Pending Review - ideal for live demo pitch!)
    p5 = Project(
        reference_id="SEEDS-2026-0005",
        title="AI-Based Crop Monitoring",
        description="Edge-AI leaf disease detection and micro-climate crop health monitoring station combining Raspberry Pi vision inference with ESP32 soil moisture telemetry.",
        department_id=depts_by_code["ECE"].id,
        team_name="AgriTech Squad",
        team_leader_name="Divya Sri Reddy",
        contact_email="agri.squad@vrsiddhartha.ac.in",
        owner_id=student_agri.id,
        problem_statement="Farmers detect foliar crop diseases too late after visible spread, losing 20-35% of paddy and chilli harvests in coastal Andhra Pradesh.",
        proposed_solution="Deploy an edge Raspberry Pi 5 + Camera Module running quantized CNN disease detection alongside ESP32 soil moisture sensors for early localized treatment.",
        category_id=cats_by_name["Artificial Intelligence"].id,
        technologies_used="Raspberry Pi 5, ESP32, Soil Moisture Sensors, Pi Camera Module, TensorFlow Lite",
        innovation_description="Offline-capable edge disease classifier combined with soil stress correlation.",
        expected_impact="Early 7-day warning window for blight and leaf curl in regional farms.",
        project_objectives="1. Train TFLite leaf model. 2. Integrate ESP32 sensor stream. 3. Field enclosure testing.",
        preferred_lab_id=lab_iot.id,
        required_components="ESP32, Soil Moisture Sensors, Camera Module, Raspberry Pi",
        expected_usage_duration="6 Weeks",
        preferred_dates="Jan 2027 - Feb 2027",
        estimated_budget=21000.0,
        lifecycle_stage="SEED",
        status="SUBMITTED",
        completion_percentage=25,
        is_public_discoverable=False,
        is_demo_seed=True,
        ai_suggested_category="Artificial Intelligence",
    )
    db.add(p5)
    db.flush()
    db.add_all([
        ProjectMember(project_id=p5.id, name="Divya Sri Reddy", roll_number="238W1A0418", role_in_team="Team Lead"),
        ProjectMember(project_id=p5.id, name="Harsha Vardhan", roll_number="238W1A0422", role_in_team="Edge Vision"),
        ProjectMember(project_id=p5.id, name="Keerthi S.", roll_number="238W1A0540", role_in_team="ML Model Training"),
        ProjectMember(project_id=p5.id, name="Pranav R.", roll_number="238W1A0451", role_in_team="Sensor Integration"),
    ])

    # Project 6: Portable Health Monitoring Device (Seed / Pending Review)
    p6 = Project(
        reference_id="SEEDS-2026-0006",
        title="Portable Health Monitoring Device",
        description="Low-cost battery-powered multi-parameter vitals monitor capturing single-lead ECG waveforms, SpO2 blood oxygen, and heart rate on a portable TFT display for rural health camps.",
        department_id=depts_by_code["ECE"].id,
        team_name="MediSense",
        team_leader_name="Aarav Sai Kiran",
        contact_email="student@vrsiddhartha.ac.in",
        owner_id=student_main.id,
        problem_statement="Primary rural health camps lack affordable, portable multi-parameter ECG + SpO2 screening devices with instant local waveform visualization.",
        proposed_solution="ESP32 microcontroller interfacing AD8232 ECG and MAX30102 SpO2 sensors with real-time filtering, TFT waveform plotting, and Li-ion battery backup.",
        category_id=cats_by_name["Healthcare"].id,
        technologies_used="ESP32, AD8232 ECG Sensor, MAX30102 SpO2 Sensor, SPI TFT LCD, Li-Ion BMS",
        innovation_description="Sub-₹4,000 portable triage monitor with BLE sync to physician tablets.",
        expected_impact="Enables rapid cardiac & hypoxia screening across 25+ rural medical outreach camps.",
        project_objectives="1. Clean ECG signal filtering. 2. SpO2 calibration. 3. 8-hour battery enclosure.",
        preferred_lab_id=lab_health.id,
        required_components="ESP32, ECG Sensor, SpO2 Sensor, LCD Display, Battery Module",
        expected_usage_duration="6 Weeks",
        preferred_dates="Jan 2027 - Feb 2027",
        estimated_budget=18000.0,
        lifecycle_stage="SEED",
        status="SUBMITTED",
        completion_percentage=25,
        is_public_discoverable=False,
        is_demo_seed=True,
        ai_suggested_category="Healthcare",
    )
    db.add(p6)
    db.flush()
    db.add_all([
        ProjectMember(project_id=p6.id, name="Aarav Sai Kiran", roll_number="238W1A0501", role_in_team="Firmware & BLE"),
        ProjectMember(project_id=p6.id, name="Niharika M.", roll_number="238W1A0412", role_in_team="Analog Signal Conditioning"),
        ProjectMember(project_id=p6.id, name="Sai Charan T.", roll_number="238W1A0439", role_in_team="PCB & Enclosure"),
        ProjectMember(project_id=p6.id, name="Bhavana K.", roll_number="238W1A0558", role_in_team="Triage App UI"),
    ])

    # 8. Lab Requests & Allocations (matching pre-seeded stock levels)
    lr_smart_waste = LabRequest(
        permission_id="SEEDS-LAB-2026-0014",
        project_id=p4.id,
        requested_by=student_main.id,
        laboratory_id=lab_iot.id,
        status="APPROVED",
        usage_duration="5 Weeks",
        preferred_dates="Nov 2026 - Dec 2026",
        scheduled_slot="Tue & Thu, 2:00 PM - 5:00 PM",
        purpose="Fabrication and sensor calibration for Smart Waste Management conveyor",
        faculty_reviewer_id=faculty_nandini.id,
        lab_admin_reviewer_id=lab_admin.id,
        remarks="Safety briefing completed.",
    )
    db.add(lr_smart_waste)
    db.flush()
    db.add_all([
        EquipmentAllocation(lab_request_id=lr_smart_waste.id, project_id=p4.id, equipment_id=eq_by_sku["EQ-IOT-002"].id, quantity=2, status="ALLOCATED", permission_code="SEEDS-LAB-2026-0014", allocated_by=lab_admin.id, allocated_at=datetime.now(timezone.utc)),
        EquipmentAllocation(lab_request_id=lr_smart_waste.id, project_id=p4.id, equipment_id=eq_by_sku["EQ-SEN-004"].id, quantity=4, status="ALLOCATED", permission_code="SEEDS-LAB-2026-0014", allocated_by=lab_admin.id, allocated_at=datetime.now(timezone.utc)),
        EquipmentAllocation(lab_request_id=lr_smart_waste.id, project_id=p4.id, equipment_id=eq_by_sku["EQ-ROB-010"].id, quantity=2, status="ALLOCATED", permission_code="SEEDS-LAB-2026-0014", allocated_by=lab_admin.id, allocated_at=datetime.now(timezone.utc)),
    ])

    lr_crop = LabRequest(
        project_id=p5.id,
        requested_by=student_agri.id,
        laboratory_id=lab_iot.id,
        status="PENDING_FACULTY",
        usage_duration="6 Weeks",
        preferred_dates="Jan 2027 - Feb 2027",
        purpose="Edge-AI crop leaf imaging and soil moisture telemetry bench setup",
    )
    db.add(lr_crop)
    db.flush()
    db.add_all([
        EquipmentAllocation(lab_request_id=lr_crop.id, project_id=p5.id, equipment_id=eq_by_sku["EQ-IOT-001"].id, quantity=2, status="REQUESTED"),
        EquipmentAllocation(lab_request_id=lr_crop.id, project_id=p5.id, equipment_id=eq_by_sku["EQ-AGR-003"].id, quantity=2, status="REQUESTED"),
        EquipmentAllocation(lab_request_id=lr_crop.id, project_id=p5.id, equipment_id=eq_by_sku["EQ-CMP-008"].id, quantity=1, status="REQUESTED"),
        EquipmentAllocation(lab_request_id=lr_crop.id, project_id=p5.id, equipment_id=eq_by_sku["EQ-VIS-011"].id, quantity=1, status="REQUESTED"),
    ])

    lr_health = LabRequest(
        project_id=p6.id,
        requested_by=student_main.id,
        laboratory_id=lab_health.id,
        status="PENDING_FACULTY",
        usage_duration="6 Weeks",
        preferred_dates="Jan 2027 - Feb 2027",
        purpose="Portable ECG + SpO2 biomedical triage device prototyping",
    )
    db.add(lr_health)
    db.flush()
    db.add_all([
        EquipmentAllocation(lab_request_id=lr_health.id, project_id=p6.id, equipment_id=eq_by_sku["EQ-IOT-001"].id, quantity=1, status="REQUESTED"),
        EquipmentAllocation(lab_request_id=lr_health.id, project_id=p6.id, equipment_id=eq_by_sku["EQ-BIO-013"].id, quantity=1, status="REQUESTED"),
        EquipmentAllocation(lab_request_id=lr_health.id, project_id=p6.id, equipment_id=eq_by_sku["EQ-BIO-014"].id, quantity=1, status="REQUESTED"),
        EquipmentAllocation(lab_request_id=lr_health.id, project_id=p6.id, equipment_id=eq_by_sku["EQ-PWR-015"].id, quantity=1, status="REQUESTED"),
    ])

    # 9. Partner Evaluations (matching prompt scores)
    db.add_all([
        PartnerEvaluation(
            project_id=p2.id,
            partner_id=msme_partner.id,
            feasibility_score=9.2,
            innovation_score=9.1,
            social_impact_score=9.0,
            market_potential_score=8.8,
            scalability_score=8.9,
            overall_score=9.0,
            technical_feedback="Impressive indoor SLAM accuracy and clean ROS2 modular design. Ready for pilot trials in multi-building tech parks.",
            suggested_improvements="Add IP54 dust protection around LiDAR mount for semi-outdoor corridors.",
            deployment_interest=True,
        ),
        PartnerEvaluation(
            project_id=p3.id,
            partner_id=ngo_partner.id,
            feasibility_score=8.7,
            innovation_score=8.8,
            social_impact_score=8.9,
            market_potential_score=8.5,
            scalability_score=8.6,
            overall_score=8.7,
            technical_feedback="Strong cost-performance ratio for Krishna district farmer collectives. Solar sizing handles 3 cloudy days well.",
            suggested_improvements="Include regional Telugu voice summary in farmer SMS alerts.",
            deployment_interest=True,
        ),
    ])

    # 10. Collaboration Request on BEN CAMPUS (Harvest)
    db.add(
        CollaborationRequest(
            project_id=p1.id,
            partner_id=msme_partner.id,
            collaboration_type="Commercialization & Pilot Deployment",
            proposal_message="Godavari SmartTech MSME proposes co-deploying BEN CAMPUS across 3 partner engineering institutions in Andhra Pradesh.",
            proposed_support="₹1,50,000 commercial pilot grant + hardware enclosure tooling",
            status="IN_DISCUSSION",
            response_note="Incubation Cell scheduled joint MoU review with CSE faculty mentor.",
        )
    )

    # 11. Status Histories & Reviews
    db.add_all([
        ProjectStatusHistory(project_id=p1.id, changed_by=incubation_admin.id, from_status="PROTOTYPE_READY", to_status="COLLABORATING", from_stage="SAPLING", to_stage="HARVEST", note="MSME pilot deployment initiated with Godavari SmartTech."),
        ProjectStatusHistory(project_id=p2.id, changed_by=faculty_nandini.id, from_status="APPROVED", to_status="PROTOTYPE_READY", from_stage="SPROUT", to_stage="SAPLING", note="Robot prototype cleared lab evaluation and published to partner showcase."),
        ProjectStatusHistory(project_id=p3.id, changed_by=faculty_nandini.id, from_status="APPROVED", to_status="PROTOTYPE_READY", from_stage="SPROUT", to_stage="SAPLING", note="Solar irrigation bench prototype verified."),
        ProjectStatusHistory(project_id=p4.id, changed_by=faculty_nandini.id, from_status="SUBMITTED", to_status="APPROVED", from_stage="SEED", to_stage="SPROUT", note="Approved and granted Lab Permission SEEDS-LAB-2026-0014."),
        ProjectStatusHistory(project_id=p5.id, changed_by=student_agri.id, from_status="", to_status="SUBMITTED", from_stage="", to_stage="SEED", note="Submitted AI-Based Crop Monitoring proposal for faculty review."),
        ProjectStatusHistory(project_id=p6.id, changed_by=student_main.id, from_status="", to_status="SUBMITTED", from_stage="", to_stage="SEED", note="Submitted Portable Health Monitoring Device proposal for faculty review."),
        ProjectReview(project_id=p4.id, reviewer_id=faculty_nandini.id, decision="APPROVED", comments="Well-scoped mechanical + Arduino prototype. Cleared for Central IoT Lab."),
    ])

    # 12. Sample Notifications, Audit Log & Email Outbox
    db.add_all([
        Notification(user_id=student_main.id, title="MSME Collaboration Interest on BEN CAMPUS", message="Godavari SmartTech MSME proposed a ₹1,50,000 commercial pilot deployment.", notification_type="COLLABORATION_REQUEST", link_url=f"/student/projects/{p1.id}"),
        Notification(user_id=faculty_nandini.id, title="2 New Proposals Awaiting Review", message="AI-Based Crop Monitoring (SEEDS-2026-0005) and Portable Health Monitoring Device (SEEDS-2026-0006) are in your review queue.", notification_type="REVIEW_QUEUE", link_url="/faculty/review-queue"),
        AuditLog(actor_id=faculty_nandini.id, actor_email=faculty_nandini.email, actor_role="FACULTY", action="PROJECT_REVIEW_APPROVED", entity_type="Project", entity_id="SEEDS-2026-0004", details="Approved Smart Waste Management and issued SEEDS-LAB-2026-0014"),
        EmailOutbox(
            recipient_email=student_main.email,
            recipient_name=student_main.full_name,
            subject="SEEDS Lab Permission Granted - SEEDS-LAB-2026-0014",
            html_body=render_seeds_email_html(
                student_main.full_name,
                "Lab Access Approved for Smart Waste Management",
                ["Your laboratory allocation request has been approved by Central IoT & Embedded Innovation Lab."],
                [("Project Reference", "SEEDS-2026-0004"), ("Lab Permission ID", "SEEDS-LAB-2026-0014"), ("Scheduled Slot", "Tue & Thu, 2:00 PM - 5:00 PM")],
            ),
            delivery_status="OUTBOX_PREVIEW",
        ),
    ])

    db.commit()
