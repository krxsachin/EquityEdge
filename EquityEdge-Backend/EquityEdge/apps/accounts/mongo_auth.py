import re
from datetime import datetime, timezone
from typing import Optional
from django.conf import settings
from pymongo import MongoClient, ASCENDING


_mongo_client: Optional[MongoClient] = None


def get_mongo_db():
    global _mongo_client
    if _mongo_client is None:
        db_conf = settings.DATABASES.get("default", {})
        host = db_conf.get("HOST", "mongodb://127.0.0.1:27017/")
        _mongo_client = MongoClient(host)
    db_name = settings.DATABASES.get("default", {}).get("NAME", "equityedge")
    return _mongo_client[db_name]


def normalize_phone(raw_phone: Optional[str]) -> str:
    """Normalize phone numbers by stripping whitespace, dashes, and parentheses."""
    if not raw_phone:
        return ""
    cleaned = re.sub(r"[\s\-\(\)]", "", str(raw_phone).strip())
    return cleaned


def is_valid_phone(phone: str) -> bool:
    """Validate standard E.164 / international phone format."""
    normalized = normalize_phone(phone)
    # International phone format: optional +, followed by 8 to 15 digits
    return bool(re.match(r"^\+?[1-9]\d{7,14}$", normalized))


def is_token_blacklisted(jti: str) -> bool:
    """Check if a JWT JTI exists in the blacklisted tokens collection."""
    if not jti:
        return False
    try:
        db = get_mongo_db()
        return db["auth_blacklisted_tokens"].find_one({"jti": str(jti)}) is not None
    except Exception:
        return False


def blacklist_token(jti: str, expires_at: Optional[datetime] = None) -> bool:
    """Blacklist a JWT JTI in MongoDB with optional TTL expiration."""
    if not jti:
        return False
    try:
        db = get_mongo_db()
        doc = {
            "jti": str(jti),
            "blacklisted_at": datetime.now(timezone.utc),
        }
        if expires_at:
            doc["expires_at"] = expires_at
        db["auth_blacklisted_tokens"].update_one(
            {"jti": str(jti)},
            {"$set": doc},
            upsert=True,
        )
        return True
    except Exception:
        return False


def ensure_mongo_auth_indexes() -> dict:
    """Ensure unique indexes for email, phone (sparse), blacklisted tokens, and login attempts."""
    try:
        db = get_mongo_db()
        # 1. Accounts user collection
        users_col = db["accounts_user"]
        users_col.create_index([("email", ASCENDING)], unique=True, name="unique_user_email")
        users_col.create_index([("phone", ASCENDING)], unique=True, sparse=True, name="unique_user_phone")

        # 2. Blacklisted tokens collection
        blacklist_col = db["auth_blacklisted_tokens"]
        blacklist_col.create_index([("jti", ASCENDING)], unique=True, name="unique_blacklist_jti")
        blacklist_col.create_index([("expires_at", ASCENDING)], expireAfterSeconds=0, name="ttl_blacklist_expires")

        # 3. Login attempts collection (TTL after 10 minutes)
        attempts_col = db["auth_login_attempts"]
        attempts_col.create_index([("identifier", ASCENDING)], name="idx_attempt_identifier")
        attempts_col.create_index([("attempted_at", ASCENDING)], expireAfterSeconds=600, name="ttl_attempt_time")

        return {"status": "ok", "message": "Auth indexes verified in MongoDB"}
    except Exception as exc:
        return {"status": "error", "error": str(exc)}


def record_failed_login(identifier: str, ip: Optional[str] = None) -> int:
    """Record a failed login attempt for an identifier and return the recent failure count."""
    if not identifier:
        return 0
    try:
        db = get_mongo_db()
        clean_id = str(identifier).strip().lower()
        now = datetime.now(timezone.utc)
        db["auth_login_attempts"].insert_one({
            "identifier": clean_id,
            "ip": ip or "",
            "attempted_at": now,
        })
        return get_failed_login_count(clean_id)
    except Exception:
        return 0


def get_failed_login_count(identifier: str, window_seconds: int = 300) -> int:
    """Get the number of failed login attempts in the past window_seconds."""
    if not identifier:
        return 0
    try:
        db = get_mongo_db()
        clean_id = str(identifier).strip().lower()
        cutoff = datetime.fromtimestamp(datetime.now(timezone.utc).timestamp() - window_seconds, tz=timezone.utc)
        return db["auth_login_attempts"].count_documents({
            "identifier": clean_id,
            "attempted_at": {"$gte": cutoff}
        })
    except Exception:
        return 0


def clear_failed_logins(identifier: str) -> None:
    """Clear failed login attempts upon successful authentication."""
    if not identifier:
        return
    try:
        db = get_mongo_db()
        clean_id = str(identifier).strip().lower()
        db["auth_login_attempts"].delete_many({"identifier": clean_id})
    except Exception:
        pass


def is_login_rate_limited(identifier: str, max_attempts: int = 5, window_seconds: int = 300) -> bool:
    """Check whether an identifier is temporarily locked out due to excessive failed logins."""
    count = get_failed_login_count(identifier, window_seconds=window_seconds)
    return count >= max_attempts

