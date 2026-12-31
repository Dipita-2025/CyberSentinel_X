
import datetime
import secrets
import hashlib
import hmac
import ipaddress
from typing import Any
import httpx
import logging
import time
import json

from fastapi import (
    FastAPI,
    HTTPException,
    Depends,
    Request,
    WebSocket,
    WebSocketDisconnect,
    BackgroundTasks
)

from fastapi.security import (
    HTTPBearer,
    HTTPAuthorizationCredentials
)

import secrets
import logging
import time

from email_service import (
    send_activation_email,
    send_password_reset_email
)
from fastapi import Request
from fastapi import FastAPI, HTTPException, Depends
from fastapi import UploadFile, File
from pathlib import Path
from threading import Lock
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware

from auth.security import (
    hash_password,
    verify_password,
    create_access_token,
    decode_access_token,
    validate_password
)

from schemas import (
    AccessRequest,
    LoginRequest,
    PasswordResetRequest,
    PasswordResetCompleteRequest,
    RoleCreate,
    PermissionRequest,
    ApplicationCreate,
    UserRoleUpdate,
    RoleChangeRequest,
    RoleChangeReview,
    ApplicationAccessRequest,
    ApplicationAccessReview,
    UserApplicationPermissionUpdate,
    UserCreate,
    SystemSettings,
    DeviceAssociationRequest,
    SystemSettings,
    ActivationRequest
)

from database import (
    record_login_attempt_history,
    create_database,
    create_activation_tokens_table,
    create_password_reset_request,
    approve_password_reset_request,
    reject_password_reset_request,
    create_password_reset_tokens_table,
    generate_password_reset_token,
    complete_password_reset,
    create_password_reset_requests_table,
    get_pending_password_reset_requests,
    activate_user_with_token,
    create_rbac_tables,
    create_role_change_requests_table,
    create_application_access_requests_table,
    create_user_application_permissions_table,
    submit_application_access_request,
    get_pending_application_access_requests,
    review_application_access_request,
    submit_role_change_request,
    get_pending_role_change_requests,
    review_role_change_request,
    seed_initial_roles,
    seed_initial_applications,
    seed_initial_permissions,
    save_access_log,
    get_user_access_logs,
    get_access_logs,
    get_user_by_username,
    check_application_permission,
    get_user_application_permissions,
    set_user_application_permission,
    check_user_application_permission,
    get_all_roles,
    create_role,
    grant_permission,
    revoke_permission,
    get_all_applications,
    create_application,
    get_role_permissions,
    get_all_users,
    update_user_role,
    create_user,
    create_pending_user,
    generate_activation_token,
    get_login_status,
    rename_user,
    update_user_role,
    create_settings_table,
    get_system_settings,
    update_system_settings,
    create_users_table,
    get_login_status,
    record_failed_login,
    reset_login_attempts,
    delete_expired_access_logs,
    register_agent_device,
    get_agent_device,
    update_agent_last_connected,
    associate_device_with_user,
    get_active_agent_for_user,
    get_user_access_context,
    get_user_access_contexts,
    save_user_access_context,
    approve_password_reset_request,
    invalidate_password_reset_token,
    get_approved_password_reset_requests,
)

from auth.security import (
    hash_password,
    verify_password,
    create_access_token,
    decode_access_token,
    validate_password
)

from trust_engine import calculate_trust_score

from ip_reputation_engine import (
    calculate_ip_reputation,
    validate_public_ip,
    IPReputationUnavailable
)

from decision_engine import make_decision
from ml_model import predict_network_risk

from agent_registry import (
    agent_registry,
    DEFAULT_CAPTURE_TIMEOUT
)

try:
    from .user_trust import calculate_user_trust
except ImportError:
    from user_trust import calculate_user_trust


# =========================================================
# CONFIGURATION
# =========================================================

DEFAULT_SYSTEM_SETTINGS = {
    "platformName": "CyberSentinel",
    "organizationName": "CyberSentinel Organization",
    "timezone": "Asia/Kolkata",
    "sessionTimeout": 30,
    "maxLoginAttempts": 5,
    "passwordMinLength": 8,
    "requireStrongPassword": True,
    "enableTwoFactor": False,
    "securityAlerts": True,
    "accessRequestAlerts": True,
    "systemNotifications": True,
    "maintenanceMode": False,
    "logRetention": 90
}

ASSESSMENT_TTL = datetime.timedelta(hours=24)

INITIAL_DEVICE_TRUST = 50.0
KNOWN_ENVIRONMENT_TRUST = 100.0
ENVIRONMENT_CHANGE_PENALTY = 25.0

PUBLIC_IP_DISCOVERY_URL = "https://api.ipify.org"


app = FastAPI()

security = HTTPBearer(auto_error=False)


# =========================================================
# CLIENT IP RESOLUTION
# =========================================================

async def resolve_client_ip(http_request: Request) -> str:
    """
    Resolve the observed client IP.

    Public client:
        Use the directly observed connection IP.

    Localhost:
        Discover the backend machine's public egress IP.

    Important:
        The localhost fallback identifies the backend machine's
        public egress IP, not the individual user's original IP.
    """

    if http_request.client is None:
        raise IPReputationUnavailable(
            "Unable to identify the client connection."
        )

    raw_ip = http_request.client.host

    try:
        parsed_ip = ipaddress.ip_address(raw_ip.strip())

    except (ValueError, AttributeError):
        raise IPReputationUnavailable(
            "Invalid client connection IP."
        )

    if parsed_ip.is_global:
        return validate_public_ip(str(parsed_ip))

    if not parsed_ip.is_loopback:
        raise IPReputationUnavailable(
            "Client connection uses a private or non-public IP."
        )

    try:
        async with httpx.AsyncClient(
            timeout=5.0,
            follow_redirects=False
        ) as client:

            response = await client.get(
                PUBLIC_IP_DISCOVERY_URL
            )

            response.raise_for_status()

            discovered_ip = response.text.strip()

        return validate_public_ip(discovered_ip)

    except (
        httpx.HTTPError,
        ValueError,
        IPReputationUnavailable
    ):

        logging.exception(
            "Unable to discover a valid public IP for localhost."
        )

        raise IPReputationUnavailable(
            "Unable to discover the machine's public IP address."
        )


# =========================================================
# CORS
# =========================================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =========================================================
# AUTHENTICATION
# =========================================================

def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(security)
):

    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Authentication token is missing"
        )

    payload = decode_access_token(
        credentials.credentials
    )

    if payload is None or not payload.get("sub"):
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token"
        )

    user = get_user_by_username(payload["sub"])

    if user is None:
        raise HTTPException(
            status_code=401,
            detail="User not found"
        )

    saved_settings = get_system_settings()

    settings = {
        **DEFAULT_SYSTEM_SETTINGS,
        **saved_settings
    }

    if (
        settings["maintenanceMode"]
        and user["role"] != "admin"
    ):

        raise HTTPException(
            status_code=503,
            detail=(
                "CyberSentinel is temporarily under maintenance. "
                "Please try again later."
            )
        )

    return {
        "sub": user["username"],
        "role": user["role"]
    }


@app.get("/get-user")
def get_user(
    current_user: dict = Depends(get_current_user)
):

    return {
        "message": "User details fetched successfully",
        "username": current_user["sub"],
        "role": current_user["role"]
    }


def require_admin(
    current_user: dict = Depends(get_current_user)
):

    if current_user.get("role") != "admin":
        raise HTTPException(
            status_code=403,
            detail="Admin access required"
        )

    return current_user


def require_admin_or_analyst(
    current_user: dict = Depends(get_current_user)
):

    if current_user.get("role") not in [
        "admin",
        "security_analyst"
    ]:

        raise HTTPException(
            status_code=403,
            detail="Admin or Security Analyst access required"
        )

    return current_user


# =========================================================
# DATABASE INITIALIZATION
# =========================================================

create_database()
create_users_table()
create_activation_tokens_table(),
create_password_reset_requests_table()
create_password_reset_tokens_table()
create_rbac_tables()
create_role_change_requests_table()
create_application_access_requests_table()
create_user_application_permissions_table()
create_settings_table()

saved_settings = get_system_settings()

settings = {
    **DEFAULT_SYSTEM_SETTINGS,
    **saved_settings
}

delete_expired_access_logs(
    settings["logRetention"]
)

seed_initial_roles()
seed_initial_applications()
seed_initial_permissions()


# =========================================================
# SECURITY CONTEXT HELPERS
# =========================================================

def get_device_context_data(device_info):
    """
    Extract browser environment information.

    This represents a browser environment, not a verified
    physical device identity.
    """

    if device_info is None:
        raise ValueError("Device information is missing.")

    values = {
        "browser": device_info.browser,
        "platform": device_info.platform,
        "user_agent": device_info.user_agent,
        "language": device_info.language
    }

    result = {}

    for key, value in values.items():

        if not isinstance(value, str) or not value.strip():
            raise ValueError(
                f"Invalid browser environment field: {key}"
            )

        result[key] = value.strip()

    return result


def generate_context_key(device_info: dict) -> str:
    """
    Generate a stable identifier for an exact browser environment.
    """

    serialized = json.dumps(
        device_info,
        sort_keys=True,
        separators=(",", ":")
    )

    return hashlib.sha256(
        serialized.encode("utf-8")
    ).hexdigest()


def validate_score(value, field_name: str) -> float:

    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not 0 <= value <= 100
    ):

        raise ValueError(
            f"Invalid {field_name} score."
        )

    return float(value)


def assessment_is_valid(context: dict | None) -> bool:
    """
    A stored ML assessment is reusable only when:
      - It exists.
      - ML risk is valid.
      - Assessment and expiry timestamps exist.
      - It has not expired.
    """

    if not context:
        return False

    try:

        ml_risk = validate_score(
            context.get("ml_risk"),
            "ML risk"
        )

        assessed_at = datetime.datetime.fromisoformat(
            context["assessed_at"]
        )

        expires_at = datetime.datetime.fromisoformat(
            context["expires_at"]
        )

        now = datetime.datetime.now(
            datetime.timezone.utc
        )

        if assessed_at.tzinfo is None:
            assessed_at = assessed_at.replace(
                tzinfo=datetime.timezone.utc
            )

        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(
                tzinfo=datetime.timezone.utc
            )

        return (
            0 <= ml_risk <= 100
            and assessed_at <= now
            and now < expires_at
        )

    except (TypeError, ValueError, KeyError):
        return False


def calculate_device_trust(
    username: str,
    device_info: dict
) -> tuple[float, str]:
    """
    Calculate device trust using previously stored browser
    environment information.

    First-ever environment:
        50

    Previously seen environment:
        100

    Each changed attribute:
        -25

    The closest previously stored environment is used.
    """

    contexts = get_user_access_contexts(username)

    if not contexts:
        return INITIAL_DEVICE_TRUST, "new_environment"

    attributes = (
        "browser",
        "platform",
        "user_agent",
        "language"
    )

    best_score = None

    for context in contexts:

        changed_attributes = sum(
            str(context.get(attribute, "")).strip()
            != str(device_info.get(attribute, "")).strip()
            for attribute in attributes
        )

        score = max(
            0.0,
            KNOWN_ENVIRONMENT_TRUST
            - (
                changed_attributes
                * ENVIRONMENT_CHANGE_PENALTY
            )
        )

        if best_score is None or score > best_score:
            best_score = score

    return best_score, "existing_environment"


def get_assessment_device_label(device_info: dict) -> str:
    """
    Human-readable browser environment label for access logs.
    """

    return (
        f"{device_info['browser']} "
        f"on {device_info['platform']}"
    )[:150]


# =========================================================
# SECURITY ASSESSMENT ENGINE
# =========================================================

async def perform_security_assessment(
    username: str,
    device_info: dict,
    client_ip: str,
    application: str,
    existing_context: dict | None = None
):
    """
    Perform a fresh security assessment.

    This always performs fresh network capture and ML inference.

    Reusable context stores only ML risk and environment/IP
    information. Other trust values are calculated dynamically.
    """

    started = time.perf_counter()

    context_key = generate_context_key(
        device_info
    )

    # -----------------------------------------------------
    # 1. DEVICE TRUST
    # -----------------------------------------------------

    device_trust, device_trust_source = calculate_device_trust(
        username,
        device_info
    )

    # -----------------------------------------------------
    # 2. SELECT ASSOCIATED AGENT INTERNALLY
    # -----------------------------------------------------

    associated_agent = get_active_agent_for_user(
        username
    )

    if not associated_agent:
        raise ConnectionError(
            "No active endpoint agent is associated with this user."
        )

    device_id = associated_agent["device_id"]

    connection = await agent_registry.get_agent(
        device_id
    )

    if connection is None:
        raise ConnectionError(
            "The associated endpoint agent is disconnected."
        )

    # -----------------------------------------------------
    # 3. NETWORK CAPTURE
    # -----------------------------------------------------

    agent_result = await timed_async(
        "network_capture",
        agent_registry.request_capture(
            device_id=device_id,
            username=username,
            application=application,
            timeout=DEFAULT_CAPTURE_TIMEOUT
        )
    )

    if not isinstance(agent_result, dict):
        raise ValueError(
            "Invalid endpoint network assessment response."
        )

    if agent_result.get("status") not in (
        "success",
        "cached"
    ):

        raise ValueError(
            agent_result.get(
                "message",
                "Network assessment unavailable."
            )
        )

    if agent_result.get("device_id") != device_id:
        raise ValueError(
            "Endpoint agent identity mismatch."
        )

    flows = agent_result.get("flows")

    if (
        not isinstance(flows, (list, tuple))
        or not flows
    ):

        raise ValueError(
            "No valid network flows were received."
        )

    # -----------------------------------------------------
    # 4. ML NETWORK RISK
    # -----------------------------------------------------

    ml_result = timed_sync(
        "ml_prediction",
        predict_network_risk,
        flows
    )

    if not isinstance(ml_result, dict):
        raise ValueError(
            "Invalid ML assessment result."
        )

    ml_risk = validate_score(
        ml_result.get("ml_risk"),
        "ML risk"
    )

    attack_probability = ml_result.get(
        "attack_probability"
    )

    if (
        isinstance(attack_probability, bool)
        or not isinstance(attack_probability, (int, float))
        or not 0 <= attack_probability <= 1
    ):

        raise ValueError(
            "Invalid attack probability."
        )

    prediction = ml_result.get("prediction")

    if prediction not in ("ATTACK", "BENIGN"):
        raise ValueError(
            "Invalid ML prediction."
        )

    # -----------------------------------------------------
    # 5. IP REPUTATION
    # -----------------------------------------------------

    ip_result = await timed_async(
        "ip_reputation",
        calculate_ip_reputation(client_ip)
    )

    if not isinstance(ip_result, dict):
        raise ValueError(
            "Invalid IP reputation result."
        )

    ip_reputation = validate_score(
        ip_result.get("ip_reputation"),
        "IP reputation"
    )

    # -----------------------------------------------------
    # 6. USER TRUST
    # -----------------------------------------------------

    user_trust = timed_sync(
        "user_trust",
        calculate_user_trust,
        username
    )

    user_trust = validate_score(
        user_trust,
        "user trust"
    )

    # -----------------------------------------------------
    # 7. FINAL TRUST SCORE
    # -----------------------------------------------------

    trust_result = timed_sync(
        "final_trust_calculation",
        calculate_trust_score,
        user_trust=user_trust,
        device_trust=device_trust,
        ip_reputation=ip_reputation,
        ml_risk=ml_risk
    )

    if not isinstance(trust_result, dict):
        raise ValueError(
            "Final trust calculation failed."
        )

    trust_score = validate_score(
        trust_result.get("trust_score"),
        "final trust"
    )

    # -----------------------------------------------------
    # 8. FINAL DECISION
    # -----------------------------------------------------

    decision = timed_sync(
        "access_decision",
        make_decision,
        trust_score
    )

    decision = str(decision).upper()

    if decision not in ("ALLOW", "REVIEW", "BLOCK"):
        raise ValueError(
            "Invalid access decision."
        )

    # -----------------------------------------------------
    # 9. SAVE ACCESS LOG
    # -----------------------------------------------------

    device_label = get_assessment_device_label(
        device_info
    )

    timed_sync(
        "save_access_log",
        save_access_log,
        username=username,
        device=device_label,
        user_trust=user_trust,
        device_trust=device_trust,
        ip_reputation=ip_reputation,
        ml_risk=ml_risk,
        attack_probability=attack_probability,
        prediction=prediction,
        trust_score=trust_score,
        decision=decision,
        ip_address=client_ip
    )

    # -----------------------------------------------------
    # 10. SAVE TRUSTED CONTEXT ONLY FOR ALLOW
    # -----------------------------------------------------

    now = datetime.datetime.now(
        datetime.timezone.utc
    )

    expires_at = now + ASSESSMENT_TTL

    context_saved = False

    if decision == "ALLOW":

        timed_sync(
            "save_trusted_context",
            save_user_access_context,
            username=username,
            context_key=context_key,
            browser=device_info["browser"],
            platform=device_info["platform"],
            user_agent=device_info["user_agent"],
            language=device_info["language"],
            ip_address=client_ip,
            ml_risk=ml_risk,
            assessed_at=now.isoformat(),
            expires_at=expires_at.isoformat()
        )

        context_saved = True

    logging.info(
        "[SECURITY ASSESSMENT] user=%s decision=%s "
        "trust=%.2f elapsed=%.3f seconds",
        username,
        decision,
        trust_score,
        time.perf_counter() - started
    )

    return {
        "username": username,
        "device": device_label,
        "device_id": device_id,
        "context_key": context_key,
        "application": application,
        "client_ip": client_ip,

        "network_assessment_status": agent_result["status"],
        "network_version": agent_result.get("network_version"),

        "flow_count": ml_result["flow_count"],
        "attack_flow_count": ml_result["attack_flow_count"],

        "ml_assessment": ml_result,

        "user_assessment": {
            "user_trust": user_trust
        },

        "device_assessment": {
            "device_trust": device_trust,
            "device_trust_source": device_trust_source,
            "environment": device_info
        },

        "ip_assessment": ip_result,

        "trust_assessment": trust_result,

        "decision": decision,

        "context_saved": context_saved,

        "assessment_expires_at": (
            expires_at.isoformat()
            if context_saved
            else None
        )
    }


# =========================================================
# LOGIN SECURITY ASSESSMENT
# =========================================================

async def run_login_security_assessment(
    username: str,
    device_info: Any,
    http_request: Request
):
    """
    Performs a fresh login security assessment in the background.

    Assessment failures must never affect authentication.
    """

    try:

        device_context = get_device_context_data(
            device_info
        )

        client_ip = await resolve_client_ip(
            http_request
        )

        context_key = generate_context_key(
            device_context
        )

        existing_context = get_user_access_context(
            username,
            context_key
        )

        assessment_result = await perform_security_assessment(
            username=username,
            device_info=device_context,
            client_ip=client_ip,
            application="LOGIN",
            existing_context=existing_context
        )

        logging.info(
            "Background login assessment completed for %s: %s",
            username,
            assessment_result.get("decision")
        )

    except Exception:

        logging.exception(
            "Background login security assessment failed for %s",
            username
        )


# =========================================================
# LOGIN
# =========================================================


@app.post("/request-password-reset")
def request_password_reset(request: PasswordResetRequest):

    result = create_password_reset_request(
        username=request.username,
        email=request.email,
        reason=request.reason
    )

    if not result["success"]:
        raise HTTPException(
            status_code=400,
            detail="Unable to submit request. Check your details."
        )

    return {
        "message": result["message"]
    }


@app.post("/reset-password")
def reset_password(request: PasswordResetCompleteRequest):
    # Load password policy settings
    saved_settings = get_system_settings()
    settings = {**DEFAULT_SYSTEM_SETTINGS, **saved_settings}

    # Validate the new password
    is_valid, message = validate_password(
        password=request.new_password,
        min_length=settings["passwordMinLength"],
        require_strong=settings["requireStrongPassword"]
    )

    if not is_valid:
        raise HTTPException(status_code=400, detail=message)

    # Hash the new password
    new_password_hash = hash_password(request.new_password)

    # Complete password reset using the one-time token
    result = complete_password_reset(
        token=request.token,
        new_password_hash=new_password_hash
    )

    if not result["success"]:
        raise HTTPException(
            status_code=400,
            detail=result["message"]
        )

    return {
        "message": "Password reset successfully. You can now log in."
    }


@app.get("/admin/password-reset-requests")
def view_password_reset_requests(
    current_user: dict = Depends(require_admin)
):

    requests = get_pending_password_reset_requests()

    return {
        "total": len(requests),
        "requests": requests
    }

@app.get("/admin/password-reset-requests/approved")
def view_approved_password_reset_requests(
    current_user: dict = Depends(require_admin)
):

    requests = get_approved_password_reset_requests()

    return {
        "total": len(requests),
        "requests": requests
    }



@app.post("/admin/password-reset-requests/{request_id}/approve")
def approve_password_reset(
    request_id: int,
    admin_note: str = "",
    current_user: dict = Depends(require_admin)
):

    # Step 1: Get the admin account
    admin = get_user_by_username(current_user["sub"])

    if not admin:
        raise HTTPException(
            status_code=404,
            detail="Admin account not found."
        )

    # Step 2: Approve the password reset request
    result = approve_password_reset_request(
        request_id=request_id,
        admin_id=admin["id"],
        admin_note=admin_note
    )

    if not result["success"]:
        raise HTTPException(
            status_code=404,
            detail=result["message"]
        )

    # Step 3: Generate a secure password reset token
    token_result = generate_password_reset_token(request_id)

    if not token_result["success"]:
        raise HTTPException(
            status_code=500,
            detail=(
                "Request approved, but reset token "
                "generation failed."
            )
        )

    # Step 4: Create the password reset link
    reset_link = (
        "http://localhost:5173/reset-password"
        f"?token={token_result['token']}"
    )

  
    # Step 5: Send the reset email
    try:
        send_password_reset_email(
            receiver_email=token_result["email"],
            username=token_result["username"],
            reset_link=reset_link
        )

    except Exception as e:
        print("PASSWORD RESET EMAIL ERROR:", repr(e))

        # Invalidate the unused reset token
        try:
            invalidate_password_reset_token(request_id)
        except Exception as token_error:
            print("TOKEN INVALIDATION ERROR:", repr(token_error))

        raise HTTPException(
            status_code=500,
            detail=(
                "Request approved, but password reset "
                "email could not be sent. Please contact "
                "the administrator."
            )
        )

    # Step 6: Return success
    return {
        "message": (
            "Request approved and password reset "
            "email sent successfully."
        )
    }


@app.post("/admin/password-reset-requests/{request_id}/resend")
def resend_password_reset_email(
    request_id: int,
    current_user: dict = Depends(require_admin)
):
    # Generate a fresh token for the approved request
    token_result = generate_password_reset_token(request_id)

    if not token_result["success"]:
        raise HTTPException(
            status_code=400,
            detail=token_result["message"]
        )

    # Create the reset link
    reset_link = (
        "http://localhost:5173/reset-password"
        f"?token={token_result['token']}"
    )

    # Send the reset email
    try:
        send_password_reset_email(
            receiver_email=token_result["email"],
            username=token_result["username"],
            reset_link=reset_link
        )

    except Exception as e:
        print("PASSWORD RESET RESEND ERROR:", repr(e))

        invalidate_password_reset_token(request_id)

        raise HTTPException(
            status_code=500,
            detail="Reset email could not be sent. Please try again."
        )

    return {
        "message": "Password reset email resent successfully."
    }




@app.post("/admin/password-reset-requests/{request_id}/reject")
def reject_password_reset(
    request_id: int,
    admin_note: str = "",
    current_user: dict = Depends(require_admin)
):

    admin = get_user_by_username(current_user["sub"])

    if not admin:
        raise HTTPException(
            status_code=404,
            detail="Admin account not found."
        )

    result = reject_password_reset_request(
        request_id=request_id,
        admin_id=admin["id"],
        admin_note=admin_note
    )

    if not result["success"]:
        raise HTTPException(
            status_code=404,
            detail=result["message"]
        )

    return {
        "message": result["message"]
    }


@app.post("/activate-account")
def activate_account(request: ActivationRequest):

    # Load password policy settings
    saved_settings = get_system_settings()
    settings = {**DEFAULT_SYSTEM_SETTINGS, **saved_settings}

    # Validate the new password
    is_valid, message = validate_password(
        password=request.new_password,
        min_length=settings["passwordMinLength"],
        require_strong=settings["requireStrongPassword"]
    )

    if not is_valid:
        raise HTTPException(
            status_code=400,
            detail=message
        )

    # Hash the new password
    hashed_password = hash_password(request.new_password)

    # Activate account using the one-time token
    result = activate_user_with_token(
        request.token,
        hashed_password
    )

    if result == "invalid_token":
        raise HTTPException(
            status_code=400,
            detail="Invalid or already used activation link"
        )

    if result == "expired_token":
        raise HTTPException(
            status_code=400,
            detail="Activation link has expired"
        )

    if result == "account_not_pending":
        raise HTTPException(
            status_code=400,
            detail="Account cannot be activated"
        )

    if result != "success":
        raise HTTPException(
            status_code=500,
            detail="Account activation failed"
        )

    return {
        "message": "Account activated successfully. You can now log in."
    }

@app.post("/login")
async def login(
    request: LoginRequest,
    http_request: Request,
    background_tasks: BackgroundTasks
):

    user = get_user_by_username(
        request.username
    )

    ip_address = (
        http_request.client.host
        if http_request.client
        else None
    )

    # -----------------------------------------------------
    # 1. USER VALIDATION
    # -----------------------------------------------------

    if user is None:

        record_login_attempt_history(
            username=request.username,
            success=False,
            ip_address=ip_address,
            failure_reason="invalid_username"
        )

        raise HTTPException(
            status_code=401,
            detail="Invalid username or password"
        )

    # Check whether the account is active
    if user.get("account_status") != "ACTIVE":
        raise HTTPException(
             status_code=403,
            detail="Account is not activated or is disabled."
      )

    saved_settings = get_system_settings()

    settings = {
        **DEFAULT_SYSTEM_SETTINGS,
        **saved_settings
    }

    max_attempts = settings["maxLoginAttempts"]

    # -----------------------------------------------------
    # 2. ACCOUNT LOCKOUT
    # -----------------------------------------------------

    login_status = get_login_status(
        request.username
    )

    if login_status and login_status["locked_until"]:

        locked_until = datetime.datetime.fromisoformat(
            login_status["locked_until"]
        )

        if locked_until.tzinfo is None:
            locked_until = locked_until.replace(
                tzinfo=datetime.timezone.utc
            )

        if locked_until > datetime.datetime.now(
            datetime.timezone.utc
        ):

            record_login_attempt_history(
                username=request.username,
                success=False,
                ip_address=ip_address,
                failure_reason="account_locked"
            )

            raise HTTPException(
                status_code=423,
                detail=(
                    "Account temporarily locked. "
                    "Please try again later."
                )
            )

        reset_login_attempts(
            request.username
        )

    # -----------------------------------------------------
    # 3. PASSWORD VERIFICATION
    # -----------------------------------------------------

    password_valid = verify_password(
        request.password,
        user["password_hash"]
    )

    if not password_valid:

        record_failed_login(
            request.username,
            max_attempts
        )

        record_login_attempt_history(
            username=request.username,
            success=False,
            ip_address=ip_address,
            failure_reason="invalid_password"
        )

        raise HTTPException(
            status_code=401,
            detail="Invalid username or password"
        )

    # -----------------------------------------------------
    # 4. SUCCESSFUL AUTHENTICATION
    # -----------------------------------------------------

    reset_login_attempts(
        request.username
    )

    record_login_attempt_history(
        username=request.username,
        success=True,
        ip_address=ip_address,
        failure_reason=None
    )

    access_token = create_access_token(
        username=user["username"],
        role=user["role"],
        expires_minutes=settings["sessionTimeout"]
    )

    # -----------------------------------------------------
    # 5. SCHEDULE BACKGROUND SECURITY ASSESSMENT
    # -----------------------------------------------------

    if request.device_info is not None:

        background_tasks.add_task(
            run_login_security_assessment,
            username=user["username"],
            device_info=request.device_info,
            http_request=http_request
        )

        assessment_status = {
            "status": "scheduled",
            "message": (
                "Security assessment is running in the background."
            )
        }

    else:

        assessment_status = {
            "status": "not_performed",
            "message": (
                "Browser environment information was not provided."
            )
        }

    # -----------------------------------------------------
    # 6. RETURN AUTHENTICATED SESSION IMMEDIATELY
    # -----------------------------------------------------

    return {
        "message": "Login successful",
        "access_token": access_token,
        "token_type": "bearer",
        "username": user["username"],
        "role": user["role"],
        "security_assessment": assessment_status
    }


# =========================================================
# ENDPOINT AGENT WEBSOCKET
# =========================================================

@app.websocket("/agent/ws")
async def endpoint_agent_websocket(
    websocket: WebSocket
):

    device_id = websocket.headers.get(
        "X-Device-ID", ""
    ).strip()

    agent_token = websocket.headers.get(
        "X-Agent-Token", ""
    )

    logger = logging.getLogger(
        "cybersentinel.backend.agent"
    )

    # -----------------------------------------------------
    # 1. VALIDATE HEADERS
    # -----------------------------------------------------

    if (
        not device_id
        or len(device_id) > 128
        or not agent_token
        or len(agent_token) > 256
    ):

        await websocket.close(code=1008)
        return

    # -----------------------------------------------------
    # 2. VALIDATE REGISTERED DEVICE
    # -----------------------------------------------------

    device = get_agent_device(device_id)

    if (
        device is None
        or device.get("is_active") != 1
    ):

        await websocket.close(code=1008)
        return

    # -----------------------------------------------------
    # 3. VALIDATE AGENT TOKEN
    # -----------------------------------------------------

    supplied_hash = hashlib.sha256(
        agent_token.encode("utf-8")
    ).hexdigest()

    stored_hash = device.get(
        "token_hash", ""
    )

    if not hmac.compare_digest(
        supplied_hash,
        stored_hash
    ):

        await websocket.close(code=1008)
        return

    # -----------------------------------------------------
    # 4. ACCEPT CONNECTION
    # -----------------------------------------------------

    await websocket.accept()

    connection = await agent_registry.register(
        device_id=device_id,
        websocket=websocket
    )

    update_agent_last_connected(
        device_id
    )

    logger.info(
        "Endpoint agent connected: %s",
        device_id
    )

    # -----------------------------------------------------
    # 5. HANDLE AGENT MESSAGES
    # -----------------------------------------------------

    try:

        while True:

            message = await websocket.receive_json()

            if not isinstance(message, dict):

                await websocket.close(
                    code=1003,
                    reason="Invalid message format"
                )

                break

            if message.get("device_id") != device_id:

                await websocket.close(
                    code=1008,
                    reason="Device identity mismatch"
                )

                break

            current_connection = await agent_registry.get_agent(
                device_id
            )

            if current_connection is not connection:
                break

            message_type = message.get("type")

            if message_type == "heartbeat":

                await agent_registry.update_heartbeat(
                    device_id
                )

            elif message_type == "capture_result":

                accepted = await agent_registry.handle_capture_result(
                    device_id=device_id,
                    message=message
                )

                if not accepted:

                    logger.warning(
                        "Rejected unmatched capture result from %s",
                        device_id
                    )

            else:

                await websocket.close(
                    code=1008,
                    reason="Unsupported message type"
                )

                break

    except WebSocketDisconnect:

        logger.info(
            "Endpoint agent disconnected: %s",
            device_id
        )

    except Exception:

        logger.exception(
            "Endpoint agent WebSocket error: %s",
            device_id
        )

    finally:

        await agent_registry.unregister(
            device_id=device_id,
            websocket=websocket
        )

        logger.info(
            "Endpoint agent connection cleaned up: %s",
            device_id
        )


# =========================================================
# ADMIN: ENDPOINT AGENT STATUS
# =========================================================

@app.get("/admin/agents/status")
async def get_agent_status(
    current_user: dict = Depends(require_admin)
):

    agents = await agent_registry.get_connected_agents()

    return {
        "connected_count": len(agents),
        "agents": agents
    }


# =========================================================
# ADMIN: ENDPOINT AGENT REGISTRATION
# =========================================================

@app.post("/admin/agents/register")
def register_endpoint_agent(
    device_id: str,
    current_user: dict = Depends(require_admin)
):

    device_id = device_id.strip()

    if not device_id or len(device_id) > 128:

        raise HTTPException(
            status_code=400,
            detail="Invalid device ID"
        )

    if get_agent_device(device_id):

        raise HTTPException(
            status_code=409,
            detail="Device is already registered"
        )

    agent_token = secrets.token_urlsafe(32)

    token_hash = hashlib.sha256(
        agent_token.encode("utf-8")
    ).hexdigest()

    success = register_agent_device(
        device_id=device_id,
        token_hash=token_hash
    )

    if not success:

        raise HTTPException(
            status_code=409,
            detail="Device registration failed"
        )

    return {
        "message": "Endpoint agent registered successfully",
        "device_id": device_id,
        "agent_token": agent_token,
        "warning": (
            "Store this token securely. "
            "It will not be displayed again."
        )
    }


# =========================================================
# ROLE ENDPOINTS
# =========================================================

@app.get("/roles")
def get_roles(
    current_user: dict = Depends(require_admin)
):

    roles = get_all_roles()

    return {
        "total_roles": len(roles),
        "roles": roles
    }


@app.post("/roles")
def add_role(
    request: RoleCreate,
    current_user: dict = Depends(require_admin)
):

    result = create_role(
        request.role_name,
        request.description
    )

    if not result:

        raise HTTPException(
            status_code=409,
            detail="Role already exists"
        )

    return {
        "message": "Role created successfully",
        "role_name": request.role_name
    }


@app.get("/roles/{role_name}/permissions")
def view_role_permissions(
    role_name: str,
    current_user: dict = Depends(require_admin)
):

    permissions = get_role_permissions(
        role_name
    )

    if permissions is None:

        raise HTTPException(
            status_code=404,
            detail="Role not found"
        )

    return {
        "role_name": role_name,
        "permissions": permissions
    }


# =========================================================
# USER ENDPOINTS
# =========================================================

@app.get("/users")
def get_users(
    current_user: dict = Depends(require_admin)
):

    users = get_all_users()

    return {
        "total_users": len(users),
        "users": users
    }






@app.post("/users")
def admin_create_user(
    user: UserCreate,
    current_user: dict = Depends(require_admin)
):
    # Step 1: Validate requested applications before creating the user
    available_applications = {
        app["app_name"] for app in get_all_applications()
    }

    invalid_applications = (
        set(user.applications) - available_applications
    )

    if invalid_applications:
        raise HTTPException(
            status_code=400,
            detail={
                "message": "Invalid application names",
                "invalid_applications": sorted(invalid_applications)
            }
        )

    # Step 2: Generate a temporary password internally
    temporary_password = secrets.token_urlsafe(32)
    temporary_password_hash = hash_password(temporary_password)

    # Step 3: Create pending user account
    user_id = create_pending_user(
        username=user.username,
        full_name=user.full_name,
        email=user.email,
        password_hash=temporary_password_hash,
        role=user.role,
        phone=user.phone,
        department=user.department
    )

    if user_id is None:
        raise HTTPException(
            status_code=400,
            detail="Username or email already exists, or role does not exist."
        )

    # Step 4: Assign additional applications to the new user
    for app_name in user.applications:
        success = set_user_application_permission(
            username=user.username,
            app_name=app_name,
            permission_status="GRANTED",
            admin_username=current_user["sub"],
            reason="Application assigned during user creation.",
            source="USER_CREATION"
        )

        if not success:
            raise HTTPException(
                status_code=500,
                detail=f"Failed to assign application: {app_name}"
            )

    # Step 5: Generate one-time activation token
    activation_token = generate_activation_token(user_id)

    if not activation_token:
        raise HTTPException(
            status_code=500,
            detail="Activation token generation failed."
        )

    # Step 6: Create activation link
    activation_link = (
        f"http://localhost:5173/activate-account"
        f"?token={activation_token}"
    )

    # Step 7: Send activation email
    try:
        send_activation_email(
            receiver_email=user.email,
            username=user.username,
            activation_link=activation_link
        )

    except Exception as e:
        print("EMAIL SENDING ERROR:", repr(e))

        raise HTTPException(
            status_code=500,
            detail="Account created, but activation email could not be sent. Contact administrator."
        )

    # Step 8: Return success response
    return {
        "message": "User created and activation email sent successfully.",
        "username": user.username,
        "role": user.role,
        "account_status": "PENDING_ACTIVATION",
        "assigned_applications": user.applications
    }


@app.put("/users/{username}/role")
def change_user_role(
    username: str,
    request: UserRoleUpdate,
    current_user: dict = Depends(require_admin)
):

    if (
        username == current_user["sub"]
        and request.role_name != "admin"
    ):

        raise HTTPException(
            status_code=403,
            detail="You cannot demote your own admin account"
        )

    result = update_user_role(
        username,
        request.role_name
    )

    if result == "user_not_found":

        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    if result == "role_not_found":

        raise HTTPException(
            status_code=404,
            detail="Role not found"
        )

    if result == "last_admin":

        raise HTTPException(
            status_code=403,
            detail="Cannot demote the last admin"
        )

    return {
        "message": f"Role of {username} updated successfully",
        "new_role": request.role_name
    }


@app.put("/users/{old_username}/rename")
def admin_rename_user(
    old_username: str,
    new_username: str,
    current_user: dict = Depends(require_admin)
):

    success = rename_user(
        old_username,
        new_username
    )

    if not success:

        raise HTTPException(
            status_code=400,
            detail=(
                "Old username not found or "
                "new username already exists"
            )
        )

    return {
        "message": "Username updated successfully",
        "old_username": old_username,
        "new_username": new_username
    }


# =========================================================
# APPLICATION ENDPOINTS
# =========================================================



@app.get("/applications")
def get_applications(
    current_user: dict = Depends(get_current_user)
):

    applications = get_all_applications()

    return {
        "total_applications": len(applications),
        "applications": applications
    }

@app.get("/my-applications")
def get_my_applications(
    current_user: dict = Depends(get_current_user)
):

    username = current_user["sub"]
    role_name = current_user["role"]

    # Retrieve every registered application.
    all_applications = get_all_applications()

    allowed_applications = []

    for application in all_applications:

        app_name = application["app_name"]

        # Admin has unrestricted application access.
        if role_name.lower() == "admin":
            allowed_applications.append(app_name)
            continue

        # Check individual permission and existing RBAC.
        has_permission = check_user_application_permission(
            username,
            role_name,
            app_name
        )

        if has_permission:
            allowed_applications.append(app_name)

    return {
        "username": username,
        "role": role_name,
        "total_applications": len(allowed_applications),
        "applications": allowed_applications
    }


@app.post("/applications")
def add_application(
    request: ApplicationCreate,
    current_user: dict = Depends(require_admin)
):

    result = create_application(
        request.app_name,
        request.description
    )

    if not result:

        raise HTTPException(
            status_code=409,
            detail="Application already exists"
        )

    return {
        "message": "Application created successfully",
        "app_name": request.app_name
    }


# =========================================================
# PERMISSION ENDPOINTS
# =========================================================

@app.post("/permissions")
def add_permission(
    request: PermissionRequest,
    current_user: dict = Depends(require_admin)
):

    result = grant_permission(
        request.role_name,
        request.app_name
    )

    if not result:

        raise HTTPException(
            status_code=404,
            detail="Role or application not found"
        )

    return {
        "message": "Permission granted successfully",
        "role_name": request.role_name,
        "app_name": request.app_name
    }


@app.delete("/permissions")
def remove_permission(
    request: PermissionRequest,
    current_user: dict = Depends(require_admin)
):

    result = revoke_permission(
        request.role_name,
        request.app_name
    )

    if not result:

        raise HTTPException(
            status_code=404,
            detail="Permission not found or already revoked"
        )

    return {
        "message": "Permission revoked successfully",
        "role_name": request.role_name,
        "app_name": request.app_name
    }


# =========================================================
# GENERAL ENDPOINTS
# =========================================================

@app.get("/")
def home():

    return {
        "message": "Secure Access Control API is running"
    }


@app.get("/test")
def test():

    return {
        "message": "Test endpoint is working"
    }


@app.post("/hello")
def hello():

    return {
        "message": "Hello from POST"
    }


# =========================================================
# ACCESS LOG ENDPOINTS
# =========================================================

@app.get("/logs")
def logs(
    current_user: dict = Depends(require_admin_or_analyst)
):

    saved_settings = get_system_settings()

    settings = {
        **DEFAULT_SYSTEM_SETTINGS,
        **saved_settings
    }

    delete_expired_access_logs(
        settings["logRetention"]
    )

    access_logs = get_access_logs()

    return {
        "username": current_user["sub"],
        "total_logs": len(access_logs),
        "logs": access_logs
    }


@app.get("/my-access-history")
def my_access_history(
    current_user: dict = Depends(get_current_user)
):

    saved_settings = get_system_settings()

    settings = {
        **DEFAULT_SYSTEM_SETTINGS,
        **saved_settings
    }

    delete_expired_access_logs(
        settings["logRetention"]
    )

    username = current_user["sub"]

    access_logs = get_user_access_logs(
        username
    )

    return {
        "username": username,
        "total_logs": len(access_logs),
        "logs": access_logs
    }


# =========================================================
# APPLICATION ACCESS DECISION
# =========================================================


@app.post("/access")
async def access(
    request: AccessRequest,
    http_request: Request,
    current_user: dict = Depends(get_current_user)
):

    total_started = time.perf_counter()

    username = current_user["sub"]
    user_role = current_user["role"]
    app_name = request.app_name.strip()

    if not app_name:
        raise HTTPException(
            status_code=400,
            detail="Application name is required."
        )

    # -----------------------------------------------------
    # 1. APPLICATION AUTHORIZATION
    # -----------------------------------------------------

    # Admin has unrestricted application access.
    if user_role.lower() != "admin":

        permission_granted = timed_sync(
            "permission",
            check_user_application_permission,
            username,
            user_role,
            app_name
        )

        if not permission_granted:
            raise HTTPException(
                status_code=403,
                detail=(
                    "You do not have permission "
                    "to access this application."
                )
            )

    # -----------------------------------------------------
    # 2. EXTRACT BROWSER ENVIRONMENT
    # -----------------------------------------------------

    try:

        device_info = get_device_context_data(
            request.device_info
        )

    except (AttributeError, ValueError) as exc:

        raise HTTPException(
            status_code=422,
            detail=str(exc)
        )

    context_key = generate_context_key(
        device_info
    )

    # -----------------------------------------------------
    # 3. IDENTIFY CLIENT IP
    # -----------------------------------------------------

    try:

        client_ip = await timed_async(
            "client_ip",
            resolve_client_ip(http_request)
        )

    except IPReputationUnavailable as exc:

        logging.warning(
            "Client IP resolution failed: %s",
            exc
        )

        raise HTTPException(
            status_code=503,
            detail={
                "status": "client_ip_unavailable",
                "message": str(exc)
            }
        )

    # -----------------------------------------------------
    # 4. LOOK UP EXISTING ENVIRONMENT
    # -----------------------------------------------------

    existing_context = timed_sync(
        "context_lookup",
        get_user_access_context,
        username,
        context_key
    )

    # -----------------------------------------------------
    # 5. REUSE VALID ML RISK ONLY
    # -----------------------------------------------------

    if (
        assessment_is_valid(existing_context)
        and existing_context.get("last_ip_address") == client_ip
    ):

        logging.info(
            "Reusing valid ML risk for %s",
            username
        )

        try:

            # Only ML risk is reused.
            ml_risk = validate_score(
                existing_context.get("ml_risk"),
                "ML risk"
            )

            # Recalculate device trust.
            device_trust, device_trust_source = (
                calculate_device_trust(
                    username,
                    device_info
                )
            )

            # Recalculate user trust.
            user_trust = timed_sync(
                "user_trust",
                calculate_user_trust,
                username
            )

            user_trust = validate_score(
                user_trust,
                "user trust"
            )

            # Recalculate IP reputation.
            ip_result = await timed_async(
                "ip_reputation",
                calculate_ip_reputation(client_ip)
            )

            if not isinstance(ip_result, dict):
                raise ValueError(
                    "Invalid IP reputation result."
                )

            ip_reputation = validate_score(
                ip_result.get("ip_reputation"),
                "IP reputation"
            )

            # Reconstruct probability from stored ML risk.
            attack_probability = ml_risk / 100.0

            prediction = (
                "ATTACK"
                if attack_probability >= 0.5
                else "BENIGN"
            )

            # Recalculate final trust.
            trust_result = timed_sync(
                "final_trust_calculation",
                calculate_trust_score,
                user_trust=user_trust,
                device_trust=device_trust,
                ip_reputation=ip_reputation,
                ml_risk=ml_risk
            )

            if not isinstance(trust_result, dict):
                raise ValueError(
                    "Final trust calculation failed."
                )

            trust_score = validate_score(
                trust_result.get("trust_score"),
                "final trust"
            )

            # Recalculate access decision.
            decision = timed_sync(
                "access_decision",
                make_decision,
                trust_score
            )

            decision = str(decision).upper()

            if decision not in ("ALLOW", "REVIEW", "BLOCK"):
                raise ValueError(
                    "Invalid access decision."
                )

            # Save the newly calculated values in audit history.
            timed_sync(
                "save_access_log",
                save_access_log,
                username=username,
                device=get_assessment_device_label(device_info),
                user_trust=user_trust,
                device_trust=device_trust,
                ip_reputation=ip_reputation,
                ml_risk=ml_risk,
                attack_probability=attack_probability,
                prediction=prediction,
                trust_score=trust_score,
                decision=decision,
                ip_address=client_ip
            )

            logging.info(
                "[ACCESS TIMING] TOTAL: %.3f seconds",
                time.perf_counter() - total_started
            )

            return {
                "username": username,
                "device": get_assessment_device_label(device_info),
                "application": app_name,
                "client_ip": client_ip,

                "assessment_source": "cached_ml_risk",
                "assessment_validity": "valid",

                "ml_assessment": {
                    "ml_risk": ml_risk,
                    "attack_probability": attack_probability,
                    "prediction": prediction
                },

                "user_assessment": {
                    "user_trust": user_trust
                },

                "device_assessment": {
                    "device_trust": device_trust,
                    "device_trust_source": device_trust_source
                },

                "ip_assessment": ip_result,

                "trust_assessment": trust_result,

                "decision": decision
            }

        except IPReputationUnavailable as exc:

            raise HTTPException(
                status_code=503,
                detail={
                    "status": "ip_reputation_unavailable",
                    "message": str(exc)
                }
            )

        except (TypeError, ValueError) as exc:

            logging.exception(
                "Cached ML risk assessment failed for %s",
                username
            )

            raise HTTPException(
                status_code=422,
                detail=str(exc)
            )

    # -----------------------------------------------------
    # 6. FRESH ASSESSMENT REQUIRED
    # -----------------------------------------------------

    try:

        assessment_result = await perform_security_assessment(
            username=username,
            device_info=device_info,
            client_ip=client_ip,
            application=app_name,
            existing_context=existing_context
        )

    except ConnectionError as exc:

        logging.warning(
            "Endpoint agent unavailable for %s: %s",
            username,
            exc
        )

        raise HTTPException(
            status_code=503,
            detail={
                "status": "agent_unavailable",
                "message": str(exc)
            }
        )

    except TimeoutError:

        raise HTTPException(
            status_code=504,
            detail="Endpoint network assessment timed out."
        )

    except IPReputationUnavailable as exc:

        raise HTTPException(
            status_code=503,
            detail={
                "status": "ip_reputation_unavailable",
                "message": str(exc)
            }
        )

    except (ValueError, TypeError) as exc:

        logging.exception(
            "Security assessment validation failed for %s",
            username
        )

        raise HTTPException(
            status_code=422,
            detail=str(exc)
        )

    except Exception:

        logging.exception(
            "Security assessment failed for %s",
            username
        )

        raise HTTPException(
            status_code=503,
            detail="Unable to complete security assessment."
        )

    # -----------------------------------------------------
    # 7. RETURN ACCESS DECISION
    # -----------------------------------------------------

    logging.info(
        "[ACCESS TIMING] TOTAL: %.3f seconds",
        time.perf_counter() - total_started
    )

    return {
        **assessment_result,
        "assessment_source": "fresh",
        "assessment_validity": (
            "24_hours"
            if assessment_result["context_saved"]
            else "not_cached"
        )
    }







@app.get("/my-access-history")
def my_access_history(
    current_user: dict = Depends(get_current_user)
):
    saved_settings = get_system_settings()
    settings = {**DEFAULT_SYSTEM_SETTINGS, **saved_settings}

    delete_expired_access_logs(settings["logRetention"])
    username = current_user["sub"]

    access_logs = get_user_access_logs(username)

    return {
        "username": username,
        "total_logs": len(access_logs),
        "logs": access_logs
    }




@app.post("/hello")
def hello():
    return {
        "message": "Hello from POST"
    }






@app.post("/access")
async def access(
    request: AccessRequest,
    http_request: Request,
    current_user: dict = Depends(get_current_user)
):
    total_started = time.perf_counter()

    username = current_user["sub"]
    app_name = request.app_name.strip()

    if not app_name:
        raise HTTPException(
            status_code=400,
            detail="Application name is required."
        )

    # -----------------------------------------------------
    # 1. APPLICATION AUTHORIZATION
    # -----------------------------------------------------

    # Admin has direct access.
    # Other users follow individual permission + RBAC rules.

    if current_user["role"] != "admin":
        permission_granted = timed_sync(
            "permission",
            check_user_application_permission,
            username,
            current_user["role"],
            app_name
        )

        if not permission_granted:
            raise HTTPException(
                status_code=403,
                detail=(
                    "You do not have permission "
                    "to access this application."
                )
            )

    # -----------------------------------------------------
    # 2. EXTRACT BROWSER ENVIRONMENT
    # -----------------------------------------------------

    try:
        device_info = get_device_context_data(
            request.device_info
        )

    except (AttributeError, ValueError) as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc)
        )

    context_key = generate_context_key(device_info)

    # -----------------------------------------------------
    # 3. IDENTIFY CLIENT IP
    # -----------------------------------------------------

    try:
        client_ip = await timed_async(
            "client_ip",
            resolve_client_ip(http_request)
        )

    except IPReputationUnavailable as exc:
        logging.warning(
            "Client IP resolution failed: %s",
            exc
        )

        raise HTTPException(
            status_code=503,
            detail={
                "status": "client_ip_unavailable",
                "message": str(exc)
            }
        )

    # -----------------------------------------------------
    # 4. LOOK UP EXISTING ENVIRONMENT
    # -----------------------------------------------------

    existing_context = timed_sync(
        "context_lookup",
        get_user_access_context,
        username,
        context_key
    )

    # -----------------------------------------------------
    # 5. REUSE VALID ML RISK ONLY
    # -----------------------------------------------------

    if (
        assessment_is_valid(existing_context)
        and existing_context.get("last_ip_address") == client_ip
    ):
        logging.info(
            "Reusing valid ML risk for %s",
            username
        )

        try:
            ml_risk = validate_score(
                existing_context.get("ml_risk"),
                "ML risk"
            )

            # Recalculate device trust.
            device_trust, device_trust_source = (
                calculate_device_trust(
                    username,
                    device_info
                )
            )

            # Recalculate user trust.
            user_trust = timed_sync(
                "user_trust",
                calculate_user_trust,
                username
            )

            user_trust = validate_score(
                user_trust,
                "user trust"
            )

            # Recalculate IP reputation.
            ip_result = await timed_async(
                "ip_reputation",
                calculate_ip_reputation(client_ip)
            )

            if not isinstance(ip_result, dict):
                raise ValueError(
                    "Invalid IP reputation result."
                )

            ip_reputation = validate_score(
                ip_result.get("ip_reputation"),
                "IP reputation"
            )

            # Reconstruct attack probability.
            attack_probability = ml_risk / 100.0

            prediction = (
                "ATTACK"
                if attack_probability >= 0.5
                else "BENIGN"
            )

            # Recalculate final trust.
            trust_result = timed_sync(
                "final_trust_calculation",
                calculate_trust_score,
                user_trust=user_trust,
                device_trust=device_trust,
                ip_reputation=ip_reputation,
                ml_risk=ml_risk
            )

            if not isinstance(trust_result, dict):
                raise ValueError(
                    "Final trust calculation failed."
                )

            trust_score = validate_score(
                trust_result.get("trust_score"),
                "final trust"
            )

            # Recalculate access decision.
            decision = timed_sync(
                "access_decision",
                make_decision,
                trust_score
            )

            decision = str(decision).upper()

            if decision not in ("ALLOW", "REVIEW", "BLOCK"):
                raise ValueError(
                    "Invalid access decision."
                )

            # Save audit history.
            timed_sync(
                "save_access_log",
                save_access_log,
                username=username,
                device=get_assessment_device_label(device_info),
                user_trust=user_trust,
                device_trust=device_trust,
                ip_reputation=ip_reputation,
                ml_risk=ml_risk,
                attack_probability=attack_probability,
                prediction=prediction,
                trust_score=trust_score,
                decision=decision,
                ip_address=client_ip
            )

            logging.info(
                "[ACCESS TIMING] TOTAL: %.3f seconds",
                time.perf_counter() - total_started
            )

            return {
                "username": username,
                "device": get_assessment_device_label(device_info),
                "application": app_name,
                "client_ip": client_ip,

                "assessment_source": "cached_ml_risk",
                "assessment_validity": "valid",

                "ml_assessment": {
                    "ml_risk": ml_risk,
                    "attack_probability": attack_probability,
                    "prediction": prediction
                },

                "user_assessment": {
                    "user_trust": user_trust
                },

                "device_assessment": {
                    "device_trust": device_trust,
                    "device_trust_source": device_trust_source
                },

                "ip_assessment": ip_result,
                "trust_assessment": trust_result,
                "decision": decision
            }

        except IPReputationUnavailable as exc:
            raise HTTPException(
                status_code=503,
                detail={
                    "status": "ip_reputation_unavailable",
                    "message": str(exc)
                }
            )

        except (TypeError, ValueError) as exc:
            logging.exception(
                "Cached ML risk assessment failed for %s",
                username
            )

            raise HTTPException(
                status_code=422,
                detail=str(exc)
            )

    # -----------------------------------------------------
    # 6. FRESH ASSESSMENT REQUIRED
    # -----------------------------------------------------

    try:
        assessment_result = await perform_security_assessment(
            username=username,
            device_info=device_info,
            client_ip=client_ip,
            application=app_name,
            existing_context=existing_context
        )

    except ConnectionError as exc:
        logging.warning(
            "Endpoint agent unavailable for %s: %s",
            username,
            exc
        )

        raise HTTPException(
            status_code=503,
            detail={
                "status": "agent_unavailable",
                "message": str(exc)
            }
        )

    except TimeoutError:
        raise HTTPException(
            status_code=504,
            detail="Endpoint network assessment timed out."
        )

    except IPReputationUnavailable as exc:
        raise HTTPException(
            status_code=503,
            detail={
                "status": "ip_reputation_unavailable",
                "message": str(exc)
            }
        )

    except (ValueError, TypeError) as exc:
        logging.exception(
            "Security assessment validation failed for %s",
            username
        )

        raise HTTPException(
            status_code=422,
            detail=str(exc)
        )

    except Exception:
        logging.exception(
            "Security assessment failed for %s",
            username
        )

        raise HTTPException(
            status_code=503,
            detail="Unable to complete security assessment."
        )

    # -----------------------------------------------------
    # 7. RETURN ACCESS DECISION
    # -----------------------------------------------------

    logging.info(
        "[ACCESS TIMING] TOTAL: %.3f seconds",
        time.perf_counter() - total_started
    )

    return {
        **assessment_result,
        "assessment_source": "fresh",
        "assessment_validity": (
            "24_hours"
            if assessment_result["context_saved"]
            else "not_cached"
        )
    }


@app.post("/role-change-requests")
def create_role_change_request(
    request: RoleChangeRequest,
    current_user: dict = Depends(get_current_user)
):
    result = submit_role_change_request(
        current_user["sub"],
        request.requested_role,
        request.reason
    )

    if result == "user_not_found":
        raise HTTPException(status_code=404, detail="User not found")

    if result == "role_not_found":
        raise HTTPException(status_code=404, detail="Requested role not found")

    if result == "same_role":
        raise HTTPException(status_code=400, detail="You already have this role")

    if result == "pending_request_exists":
        raise HTTPException(
            status_code=409,
            detail="You already have a pending role change request"
        )

    return {
        "message": "Role change request submitted successfully",
        "status": "PENDING"
    }


@app.get("/admin/role-change-requests")
def get_role_change_requests(
    current_user: dict = Depends(require_admin)
):
    requests = get_pending_role_change_requests()

    return {
        "total_requests": len(requests),
        "requests": requests
    }


@app.put("/admin/role-change-requests/{request_id}")
def review_role_change_request_api(
    request_id: int,
    request: RoleChangeReview,
    current_user: dict = Depends(require_admin)
):
    if request.status not in ["APPROVED", "REJECTED"]:
        raise HTTPException(
            status_code=400,
            detail="Status must be APPROVED or REJECTED"
        )

    result = review_role_change_request(
        request_id,
        current_user["sub"],
        request.status,
        request.admin_note
    )

    if result == "request_not_found":
        raise HTTPException(status_code=404, detail="Request not found")

    if result == "already_reviewed":
        raise HTTPException(status_code=409, detail="Request already reviewed")

    if result == "role_not_found":
        raise HTTPException(status_code=404, detail="Requested role not found")

    if result == "user_not_found":
        raise HTTPException(status_code=404, detail="User not found")

    if result == "role_changed":
        raise HTTPException(
            status_code=409,
            detail="User's role changed after this request was submitted"
        )

    if result == "last_admin":
        raise HTTPException(
            status_code=403,
            detail="Cannot demote the last admin"
        )

    return {
        "message": f"Role change request {request.status.lower()} successfully",
        "status": request.status
    }

@app.post("/application-access-requests")
def create_application_access_request(
    request: ApplicationAccessRequest,
    current_user: dict = Depends(get_current_user)
):
    result = submit_application_access_request(
        current_user["sub"],
        request.app_name,
        request.reason
    )

    if result == "user_not_found":
        raise HTTPException(status_code=404, detail="User not found")

    if result == "application_not_found":
        raise HTTPException(
            status_code=404,
            detail="Application not found"
        )

    if result == "already_has_access":
        raise HTTPException(
            status_code=409,
            detail="You already have approved access to this application"
        )

    if result == "request_already_pending":
        raise HTTPException(
            status_code=409,
            detail="You already have a pending request for this application"
        )

    return {
        "message": "Application access request submitted successfully",
        "status": "PENDING"
    }


@app.get("/admin/application-access-requests")
def get_application_access_requests(
    current_user: dict = Depends(require_admin)
):
    requests = get_pending_application_access_requests()

    return {
        "total_requests": len(requests),
        "requests": requests
    }


@app.put("/admin/application-access-requests/{request_id}")
def review_application_access_request_api(
    request_id: int,
    request: ApplicationAccessReview,
    current_user: dict = Depends(require_admin)
):
    if request.status not in ["APPROVED", "REJECTED"]:
        raise HTTPException(
            status_code=400,
            detail="Status must be APPROVED or REJECTED"
        )

    result = review_application_access_request(
        request_id,
        current_user["sub"],
        request.status,
        request.admin_note
    )

    if result == "request_not_found":
        raise HTTPException(
            status_code=404,
            detail="Request not found"
        )

    if result == "already_reviewed":
        raise HTTPException(
            status_code=409,
            detail="Request already reviewed"
        )

    return {
        "message": f"Application access request {request.status.lower()} successfully",
        "status": request.status
    }

@app.get("/admin/users/{username}/application-permissions")
def admin_get_user_application_permissions(
    username: str,
    current_user: dict = Depends(require_admin)
):
    permissions = get_user_application_permissions(username)

    # Verify that the user exists.
    if get_user_by_username(username) is None:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    return {
        "username": username,
        "total_permissions": len(permissions),
        "permissions": permissions
    }


@app.put("/admin/users/{username}/application-permissions")
def admin_update_user_application_permission(
    username: str,
    request: UserApplicationPermissionUpdate,
    current_user: dict = Depends(require_admin)
):
    if request.permission_status not in ["GRANTED", "REVOKED"]:
        raise HTTPException(
            status_code=400,
            detail="Permission status must be GRANTED or REVOKED"
        )

    success = set_user_application_permission(
        username=username,
        app_name=request.app_name,
        permission_status=request.permission_status,
        admin_username=current_user["sub"],
        reason=request.reason,
        source="ADMIN"
    )

    if not success:
        raise HTTPException(
            status_code=404,
            detail="User or application not found"
        )

    return {
        "message": (
            f"Application permission "
            f"{request.permission_status.lower()} successfully"
        ),
        "username": username,
        "app_name": request.app_name,
        "permission_status": request.permission_status,
        "updated_by": current_user["sub"]
    }


# =========================================================
# ADMIN: DEVICE ASSOCIATIONS
# =========================================================

@app.post("/admin/device-associations")
def create_device_association(
    request: DeviceAssociationRequest,
    current_user: dict = Depends(require_admin)
):

    try:

        associate_device_with_user(
            username=request.username.strip(),
            device_id=request.device_id.strip(),
            associated_by=current_user["sub"]
        )

        return {
            "success": True,
            "message": "Device successfully associated with user.",
            "username": request.username,
            "device_id": request.device_id
        }

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except PermissionError:

        raise HTTPException(
            status_code=403,
            detail="Administrator permission required."
        )

    except Exception:

        logging.exception(
            "Device association failed."
        )

        raise HTTPException(
            status_code=500,
            detail="Unable to associate device."
        )


# =========================================================
# SYSTEM SETTINGS
# =========================================================

@app.get("/settings")
def read_settings(
    current_user: dict = Depends(require_admin)
):

    saved_settings = get_system_settings()

    settings = {
        **DEFAULT_SYSTEM_SETTINGS,
        **saved_settings
    }

    return {
        "message": "Settings retrieved successfully",
        "settings": settings
    }


@app.put("/settings")
def save_settings_endpoint(
    request: SystemSettings,
    current_user: dict = Depends(require_admin)
):

    settings = request.dict()

    update_system_settings(
        settings
    )

    return {
        "message": "Settings updated successfully",
        "settings": settings
    }


@app.get("/notification-preferences")
def read_notification_preferences(
    current_user: dict = Depends(get_current_user)
):

    saved_settings = get_system_settings()

    settings = {
        **DEFAULT_SYSTEM_SETTINGS,
        **saved_settings
    }

    return {
        "securityAlerts": settings["securityAlerts"],
        "accessRequestAlerts": settings["accessRequestAlerts"],
        "systemNotifications": settings["systemNotifications"]
    }


# =========================================================
# TIMING HELPERS
# =========================================================

async def timed_async(label, awaitable):

    started = time.perf_counter()

    try:
        return await awaitable

    finally:

        elapsed = time.perf_counter() - started

        logging.info(
            "[ASSESSMENT TIMING] %s: %.3f seconds",
            label,
            elapsed
        )


def timed_sync(label, function, *args, **kwargs):

    started = time.perf_counter()

    try:
        return function(*args, **kwargs)

    finally:

        elapsed = time.perf_counter() - started

        logging.info(
            "[ASSESSMENT TIMING] %s: %.3f seconds",
            label,
            elapsed
        )




