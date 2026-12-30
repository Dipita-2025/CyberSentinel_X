
import ipaddress
import logging
import os
import time
from pathlib import Path

import httpx

try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).resolve().parent / ".env")
except ImportError:
    pass


logger = logging.getLogger("cybersentinel.ip_reputation")

ABUSEIPDB_API_URL = "https://api.abuseipdb.com/api/v2/check"

REQUEST_TIMEOUT = 8.0
DEFAULT_MAX_AGE_DAYS = 30

# Cache successful IP reputation results for 15 minutes.
IP_REPUTATION_CACHE_TTL = 15 * 60

_ip_reputation_cache = {}
_cache_lock = __import__("threading").Lock()


class IPReputationUnavailable(Exception):
    """Raised when a reliable IP reputation score is unavailable."""


def validate_public_ip(ip_address: str) -> str:
    """Validate and normalize a globally routable IP address."""

    if not isinstance(ip_address, str) or not ip_address.strip():
        raise ValueError("IP address is required.")

    try:
        parsed_ip = ipaddress.ip_address(ip_address.strip())
    except ValueError:
        raise ValueError("Invalid IP address.")

    if not parsed_ip.is_global:
        raise IPReputationUnavailable(
            "IP reputation assessment requires a public, globally routable IP."
        )

    return str(parsed_ip)


def get_cached_reputation(ip_address: str):
    """Return a valid cached reputation result, if available."""

    now = time.monotonic()

    with _cache_lock:
        cached = _ip_reputation_cache.get(ip_address)

        if cached is None:
            return None

        cached_at, result = cached

        if now - cached_at >= IP_REPUTATION_CACHE_TTL:
            _ip_reputation_cache.pop(ip_address, None)
            return None

        return dict(result)


def cache_reputation(ip_address: str, result: dict):
    """Store a successful reputation result."""

    with _cache_lock:
        _ip_reputation_cache[ip_address] = (
            time.monotonic(),
            dict(result)
        )


async def calculate_ip_reputation(ip_address: str) -> dict:
    """
    Obtain IP reputation from AbuseIPDB.

    Successful results are cached for 15 minutes per IP.
    """

    normalized_ip = validate_public_ip(ip_address)

    cached_result = get_cached_reputation(normalized_ip)

    if cached_result is not None:
        logger.info(
            "Using cached IP reputation for %s.",
            normalized_ip
        )
        cached_result["cache_status"] = "cached"
        return cached_result

    api_key = os.getenv("ABUSEIPDB_API_KEY")

    if not api_key:
        raise IPReputationUnavailable(
            "AbuseIPDB API key is not configured."
        )

    try:
        max_age_days = int(
            os.getenv(
                "ABUSEIPDB_MAX_AGE_DAYS",
                str(DEFAULT_MAX_AGE_DAYS)
            )
        )
    except (TypeError, ValueError):
        raise IPReputationUnavailable(
            "Invalid AbuseIPDB maximum age configuration."
        )

    if not 1 <= max_age_days <= 365:
        raise IPReputationUnavailable(
            "AbuseIPDB maximum age must be between 1 and 365 days."
        )

    headers = {
        "Key": api_key,
        "Accept": "application/json"
    }

    params = {
        "ipAddress": normalized_ip,
        "maxAgeInDays": max_age_days
    }

    try:
        async with httpx.AsyncClient(
            timeout=REQUEST_TIMEOUT
        ) as client:

            response = await client.get(
                ABUSEIPDB_API_URL,
                headers=headers,
                params=params
            )

            response.raise_for_status()

    except httpx.TimeoutException:
        logger.warning("AbuseIPDB request timed out.")
        raise IPReputationUnavailable(
            "AbuseIPDB request timed out."
        )

    except httpx.HTTPStatusError as exc:
        logger.error(
            "AbuseIPDB returned HTTP status %s.",
            exc.response.status_code
        )
        raise IPReputationUnavailable(
            "AbuseIPDB rejected the reputation request."
        )

    except httpx.RequestError:
        logger.exception("Unable to connect to AbuseIPDB.")
        raise IPReputationUnavailable(
            "Unable to connect to AbuseIPDB."
        )

    try:
        result = response.json()
        data = result["data"]

        confidence_score = data["abuseConfidenceScore"]

        if (
            isinstance(confidence_score, bool)
            or not isinstance(confidence_score, int)
            or not 0 <= confidence_score <= 100
        ):
            raise ValueError("Invalid abuse confidence score.")

        if data.get("isPublic") is not True:
            raise ValueError("AbuseIPDB did not confirm a public IP.")

    except (ValueError, TypeError, KeyError):
        logger.exception("Invalid AbuseIPDB response.")
        raise IPReputationUnavailable(
            "AbuseIPDB returned invalid reputation data."
        )

    ip_reputation = 100 - confidence_score

    reputation_result = {
        "status": "success",
        "ip_address": normalized_ip,
        "ip_reputation": float(ip_reputation),
        "abuse_confidence_score": confidence_score,
        "total_reports": data.get("totalReports", 0),
        "is_tor": data.get("isTor", False),
        "country_code": data.get("countryCode"),
        "isp": data.get("isp"),
        "cache_status": "fresh"
    }

    cache_reputation(normalized_ip, reputation_result)

    return reputation_result
