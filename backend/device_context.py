
from datetime import datetime, timezone

from fastapi import Request

try:
    from .database import get_device_trust_profile
except ImportError:
    from database import get_device_trust_profile


def get_client_ip(request: Request):
    """
    Get the client IP address from the ASGI connection.
    Do not trust X-Forwarded-For directly.
    """

    if request.client:
        return request.client.host

    return None


def normalize_device_info(device_info):
    """
    Convert the Pydantic DeviceInfo model into a dictionary.
    Supports both Pydantic v1 and v2.
    """

    if device_info is None:
        return None

    if hasattr(device_info, "model_dump"):
        information = device_info.model_dump()
    elif hasattr(device_info, "dict"):
        information = device_info.dict()
    elif isinstance(device_info, dict):
        information = device_info
    else:
        return None

    device_id = information.get("device_id")

    if not isinstance(device_id, str) or not device_id.strip():
        return None

    return {
        "device_id": device_id.strip(),
        "browser": information.get("browser"),
        "platform": information.get("platform"),
        "user_agent": information.get("user_agent"),
        "language": information.get("language"),
    }


def collect_device_context(request: Request, device_info):
    """
    Collect device information and the current client IP.
    """

    normalized_info = normalize_device_info(device_info)

    if normalized_info is None:
        return None

    return {
        **normalized_info,
        "ip_address": get_client_ip(request),
    }


def is_profile_expired(profile):
    """
    Check whether the stored assessment has expired.
    """

    expires_at = profile.get("expires_at")

    if not expires_at:
        return True

    try:
        expiry = datetime.fromisoformat(
            str(expires_at).replace("Z", "+00:00")
        )

        if expiry.tzinfo is None:
            expiry = expiry.replace(tzinfo=timezone.utc)

        return datetime.now(timezone.utc) >= expiry

    except (ValueError, TypeError):
        return True


def evaluate_device_context(username: str, current_context: dict):
    """
    Compare current device and network context with
    the user's stored device trust profile.
    """

    if not current_context:
        return {
            "profile_exists": False,
            "is_new_device": True,
            "device_changed": False,
            "ip_changed": False,
            "requires_assessment": True,
            "reason": "device_information_unavailable",
            "profile": None,
        }

    device_id = current_context["device_id"]

    profile = get_device_trust_profile(
        username,
        device_id
    )

    if profile is None:
        return {
            "profile_exists": False,
            "is_new_device": True,
            "device_changed": False,
            "ip_changed": False,
            "requires_assessment": True,
            "reason": "new_device",
            "profile": None,
        }

    device_changed = any(
        profile.get(field) != current_context.get(field)
        for field in (
            "browser",
            "platform",
            "user_agent",
        )
        if current_context.get(field) is not None
    )

    old_ip = profile.get("ip_address")
    new_ip = current_context.get("ip_address")

    ip_changed = (
        old_ip is not None
        and new_ip is not None
        and old_ip != new_ip
    )

    expired = is_profile_expired(profile)

    assessment_status = profile.get("assessment_status")

    requires_assessment = (
        device_changed
        or ip_changed
        or expired
        or assessment_status != "valid"
    )

    if device_changed:
        reason = "device_context_changed"
    elif ip_changed:
        reason = "ip_address_changed"
    elif expired:
        reason = "assessment_expired"
    elif assessment_status != "valid":
        reason = "assessment_not_valid"
    else:
        reason = "context_unchanged"

    return {
        "profile_exists": True,
        "is_new_device": False,
        "device_changed": device_changed,
        "ip_changed": ip_changed,
        "expired": expired,
        "requires_assessment": requires_assessment,
        "reason": reason,
        "profile": profile,
    }
