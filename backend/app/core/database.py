"""Centralized MongoDB Atlas/PyMongo connection and FastAPI dependency."""

from urllib.parse import quote_plus, unquote

from pymongo import ASCENDING, DESCENDING, MongoClient
from pymongo.database import Database
from pymongo.errors import ConnectionFailure, PyMongoError

from app.core.config import get_settings

settings = get_settings()

mongo_client: MongoClient | None = None
mongo_database: Database | None = None


def normalize_mongodb_uri(uri: str) -> str:
    """Percent-encode an unescaped MongoDB username/password in an SRV URI."""
    if "://" not in uri:
        return uri
    scheme, remainder = uri.split("://", 1)
    if "@" not in remainder:
        return uri

    userinfo, host_and_path = remainder.rsplit("@", 1)
    if ":" not in userinfo:
        return uri

    username, password = userinfo.split(":", 1)
    username = quote_plus(unquote(username))
    password = quote_plus(unquote(password))
    return f"{scheme}://{username}:{password}@{host_and_path}"


def connect_database() -> Database:
    """Create the single pooled PyMongo client and verify connectivity."""
    global mongo_client, mongo_database
    if mongo_database is not None:
        return mongo_database

    uri = normalize_mongodb_uri(settings.mongodb_url)
    if not uri:
        raise RuntimeError("MONGODB_URL or MONGODB_URI must be configured")

    try:
        uri = normalize_mongodb_uri(uri)
        mongo_client = MongoClient(
            uri,
            maxPoolSize=50,
            minPoolSize=5,
            serverSelectionTimeoutMS=8000,
            connectTimeoutMS=10000,
            retryWrites=True,
        )
        mongo_client.admin.command("ping")
        mongo_database = mongo_client[settings.DATABASE_NAME]
        create_indexes(mongo_database)
        return mongo_database
    except (ConnectionFailure, PyMongoError) as exc:
        close_database()
        raise RuntimeError("Unable to connect to MongoDB") from exc


def create_indexes(db: Database) -> None:
    index_specs = {
        "users": [([("email", ASCENDING)], {"unique": True}), ([("role_name", ASCENDING)], {}), ([("department_id", ASCENDING)], {})],
        "student_profiles": [([("user_id", ASCENDING)], {"unique": True}), ([("roll_number", ASCENDING)], {"unique": True})],
        "faculty_profiles": [([("user_id", ASCENDING)], {"unique": True}), ([("employee_id", ASCENDING)], {"unique": True})],
        "partner_profiles": [([("user_id", ASCENDING)], {"unique": True})],
        "departments": [([("code", ASCENDING)], {"unique": True})],
        "projects": [([("reference_id", ASCENDING)], {"unique": True}), ([("owner_id", ASCENDING)], {}), ([("status", ASCENDING)], {}), ([("category_id", ASCENDING)], {}), ([("department_id", ASCENDING)], {})],
        "project_members": [([("project_id", ASCENDING)], {})],
        "project_reviews": [([("project_id", ASCENDING)], {})],
        "project_status_history": [([("project_id", ASCENDING)], {})],
        "laboratories": [([("code", ASCENDING)], {"unique": True}), ([("department_id", ASCENDING)], {})],
        "equipment": [([("laboratory_id", ASCENDING)], {}), ([("sku", ASCENDING)], {"unique": True})],
        "equipment_allocations": [([("equipment_id", ASCENDING)], {}), ([("lab_request_id", ASCENDING)], {})],
        "lab_requests": [([("project_id", ASCENDING)], {}), ([("laboratory_id", ASCENDING)], {}), ([("status", ASCENDING)], {})],
        "notifications": [([("recipient_id", ASCENDING), ("created_at", DESCENDING)], {})],
        "partner_evaluations": [([("project_id", ASCENDING)], {}), ([("partner_id", ASCENDING)], {})],
        "collaboration_requests": [([("status", ASCENDING)], {}), ([("project_id", ASCENDING)], {})],
        "mentorship_requests": [([("project_id", ASCENDING)], {}), ([("mentor_id", ASCENDING)], {})],
        "messages": [([("project_id", ASCENDING)], {}), ([("recipient_id", ASCENDING), ("created_at", DESCENDING)], {})],
        "ai_analysis": [([("project_id", ASCENDING)], {})],
        "audit_logs": [([("created_at", DESCENDING)], {})],
    }
    for name, specs in index_specs.items():
        collection = db[name]
        for keys, options in specs:
            collection.create_index(keys, **options)
    db["projects"].create_index(
        [("owner_id", ASCENDING), ("submission_key", ASCENDING)],
        unique=True,
        partialFilterExpression={"submission_key": {"$type": "string"}},
    )


def get_db() -> Database:
    return connect_database()


def mongodb_healthcheck() -> dict:
    try:
        db = connect_database()
        db.command("ping")
        return {"status": "ok", "database": settings.DATABASE_NAME}
    except Exception:
        return {"status": "unavailable", "database": settings.DATABASE_NAME}


def close_database() -> None:
    global mongo_client, mongo_database
    if mongo_client is not None:
        mongo_client.close()
    mongo_client = None
    mongo_database = None
