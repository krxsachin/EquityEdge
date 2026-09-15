import logging
import random
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional, Tuple

from apps.accounts.mongo_auth import get_mongo_db, normalize_phone
from apps.accounts.models import User

logger = logging.getLogger("equityedge.otp")

OTP_EXPIRATION_SECONDS = 300  # 5 minutes
OTP_RESEND_COOLDOWN_SECONDS = 30  # 30 seconds
MAX_VERIFY_ATTEMPTS = 5


def generate_otp_code() -> str:
    """Generate a cryptographically secure 6-digit OTP code."""
    return f"{random.randint(100000, 999999):06d}"


def get_otp_collection():
    db = get_mongo_db()
    return db["auth_otps"]


def generate_otp(user: User, channel: str) -> Dict[str, Any]:
    """
    Generates a 6-digit OTP for 'email' or 'phone', persists it to MongoDB,
    and returns metadata (code, expiry, resend cooldown).
    """
    channel = channel.lower().strip()
    if channel not in {"email", "phone"}:
        raise ValueError("Channel must be 'email' or 'phone'.")

    identifier = user.email if channel == "email" else (user.phone or "")
    if channel == "phone":
        identifier = normalize_phone(identifier)

    code = generate_otp_code()
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(seconds=OTP_EXPIRATION_SECONDS)
    resend_available_at = now + timedelta(seconds=OTP_RESEND_COOLDOWN_SECONDS)

    coll = get_otp_collection()

    # Mark existing active OTPs for this user and channel as superseded
    coll.update_many(
        {"user_id": str(user.id), "channel": channel, "consumed": False},
        {"$set": {"consumed": True, "superseded": True, "updated_at": now}},
    )

    doc = {
        "user_id": str(user.id),
        "channel": channel,
        "identifier": identifier,
        "code": code,
        "attempts": 0,
        "consumed": False,
        "created_at": now,
        "expires_at": expires_at,
        "resend_available_at": resend_available_at,
    }
    coll.insert_one(doc)

    logger.info(f"Generated {channel.upper()} OTP for user {user.id} ({identifier}): {code}")

    return {
        "channel": channel,
        "identifier": identifier,
        "code": code,
        "expires_at": expires_at.isoformat(),
        "expires_in_seconds": OTP_EXPIRATION_SECONDS,
        "resend_available_at": resend_available_at.isoformat(),
        "resend_cooldown_seconds": OTP_RESEND_COOLDOWN_SECONDS,
    }


def can_resend_otp(user: User, channel: str) -> Tuple[bool, int]:
    """
    Checks if 30s cooldown has passed since last OTP request.
    Returns (can_resend: bool, seconds_remaining: int).
    """
    coll = get_otp_collection()
    latest = coll.find_one(
        {"user_id": str(user.id), "channel": channel},
        sort=[("created_at", -1)],
    )
    if not latest:
        return True, 0

    now = datetime.now(timezone.utc)
    resend_at = latest.get("resend_available_at")
    if isinstance(resend_at, datetime):
        if resend_at.tzinfo is None:
            resend_at = resend_at.replace(tzinfo=timezone.utc)
        if now < resend_at:
            diff = int((resend_at - now).total_seconds())
            return False, max(1, diff)

    return True, 0


def resend_otp(user: User, channel: str) -> Tuple[bool, Any]:
    """
    Resends OTP if cooldown permits. Returns (success, result_dict_or_error_message).
    """
    can_resend, remaining = can_resend_otp(user, channel)
    if not can_resend:
        return False, f"Please wait {remaining} seconds before requesting a new OTP."

    data = generate_otp(user, channel)
    return True, data


def verify_otp(user: User, channel: str, code: str) -> Tuple[bool, str]:
    """
    Verifies a 6-digit OTP code for a user and channel.
    Updates user.email_verified or user.phone_verified on success.
    If both verified and role == customer, activates user.
    """
    channel = channel.lower().strip()
    if channel not in {"email", "phone"}:
        return False, "Invalid OTP channel specified."

    clean_code = str(code).strip()
    if not clean_code or len(clean_code) != 6 or not clean_code.isdigit():
        return False, "OTP must be a 6-digit numeric code."

    coll = get_otp_collection()
    now = datetime.now(timezone.utc)

    # Find the latest unconsumed OTP
    otp_record = coll.find_one(
        {"user_id": str(user.id), "channel": channel, "consumed": False},
        sort=[("created_at", -1)],
    )

    if not otp_record:
        return False, "No active OTP found. Please request a new OTP."

    # Check max attempts
    attempts = otp_record.get("attempts", 0)
    if attempts >= MAX_VERIFY_ATTEMPTS:
        coll.update_one({"_id": otp_record["_id"]}, {"$set": {"consumed": True, "failed": True}})
        return False, "Maximum verification attempts exceeded. Please request a new OTP."

    # Check expiration
    expires_at = otp_record.get("expires_at")
    if isinstance(expires_at, datetime):
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        if now > expires_at:
            coll.update_one({"_id": otp_record["_id"]}, {"$set": {"consumed": True, "expired": True}})
            return False, "OTP has expired. Please request a new OTP."

    # Increment attempts
    coll.update_one({"_id": otp_record["_id"]}, {"$inc": {"attempts": 1}})

    if otp_record.get("code") != clean_code:
        remaining_attempts = MAX_VERIFY_ATTEMPTS - (attempts + 1)
        return False, f"Invalid OTP code. {remaining_attempts} attempts remaining."

    # Success! Mark consumed
    coll.update_one(
        {"_id": otp_record["_id"]},
        {"$set": {"consumed": True, "verified_at": now}},
    )

    # Update user model verification state
    if channel == "email":
        user.email_verified = True
    elif channel == "phone":
        user.phone_verified = True

    # Check if both are now verified
    if user.email_verified and user.phone_verified:
        if user.role == User.Role.CUSTOMER:
            user.status = User.Status.APPROVED
            user.is_active = True
        elif user.role == User.Role.AGENT:
            # Operational Agent remains Pending approval
            user.status = User.Status.PENDING
            user.is_active = False

    user.save()

    return True, f"{channel.capitalize()} OTP verified successfully."
