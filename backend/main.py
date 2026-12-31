
import datetime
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
from auth.security import hash_password
from live_capture_worker import (
    start_live_capture,
    stop_live_capture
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
    ActivationRequest
)


from database import (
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
    get_network_flow_logs,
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
    get_network_flow_logs,
    create_settings_table,
    get_system_settings,
    update_system_settings,
    create_users_table,
    get_login_status,
    record_failed_login,
    reset_login_attempts,
    delete_expired_access_logs,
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
from decision_engine import make_decision
from ml_model import predict_risk, feature_columns



# TEST_DATA_PATH = (
#     Path(__file__).parent.parent
#     / "data"
#     / "processed"
#     / "X_test.csv"
# )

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

app = FastAPI()

# Live network capture state

capture_lock = Lock()

capture_sniffer = None
capture_session = None
capture_running = False

UPLOAD_FOLDER = Path(__file__).parent / "uploads"

UPLOAD_FOLDER.mkdir(exist_ok=True)

security = HTTPBearer(auto_error=False)

# 1. Configure CORS
origins = [
    "http://localhost:5173",  # Vite default port
    "http://localhost:3000",  # Create React App / Next.js default port
]

def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(security)
):
    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Authentication token is missing"
        )

    token = credentials.credentials

    payload = decode_access_token(token)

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

    # Load current system settings
    saved_settings = get_system_settings()
    settings = {**DEFAULT_SYSTEM_SETTINGS, **saved_settings}

    # Restrict normal users during maintenance
    if settings["maintenanceMode"] and user["role"] != "admin":
        raise HTTPException(
            status_code=503,
            detail="CyberSentinel is temporarily under maintenance. Please try again later."
        )

    return {
        "sub": user["username"],
        "role": user["role"]
    }
    
@app.get("/get-user")
def get_user(current_user: dict = Depends(get_current_user)):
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
    if current_user.get("role") not in ["admin", "security_analyst"]:
        raise HTTPException(
            status_code=403,
            detail="Admin or Security Analyst access required"
        )

    return current_user


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize database tables
# Initialize database tables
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

# Apply configured log retention
saved_settings = get_system_settings()
settings = {**DEFAULT_SYSTEM_SETTINGS, **saved_settings}

delete_expired_access_logs(settings["logRetention"])

seed_initial_roles()
seed_initial_applications()
seed_initial_permissions()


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
def login(request: LoginRequest):
    user = get_user_by_username(request.username)

    if user is None:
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

    # Load configured system settings
    saved_settings = get_system_settings()
    settings = {**DEFAULT_SYSTEM_SETTINGS, **saved_settings}

    max_attempts = settings["maxLoginAttempts"]

    # Check account lockout status
    login_status = get_login_status(request.username)

    if login_status and login_status["locked_until"]:
        locked_until = datetime.fromisoformat(
            login_status["locked_until"]
        )

        if locked_until > datetime.now(datetime.timezone.utc):
            raise HTTPException(
                status_code=423,
                detail="Account temporarily locked. Please try again later."
            )

        # Lockout expired: reset previous failed attempts
        reset_login_attempts(request.username)

    # Verify password
    password_valid = verify_password(
        request.password,
        user["password_hash"]
    )

    if not password_valid:
        record_failed_login(request.username, max_attempts)

        raise HTTPException(
            status_code=401,
            detail="Invalid username or password"
        )

    # Successful login: clear failed attempts
    reset_login_attempts(request.username)

    access_token = create_access_token(
        username=user["username"],
        role=user["role"],
        expires_minutes=settings["sessionTimeout"]
    )

    return {
        "message": "Login successful",
        "access_token": access_token,
        "token_type": "bearer",
        "username": user["username"],
        "role": user["role"]
    }

@app.get("/roles")
def get_roles(current_user: dict = Depends(require_admin)):
    roles = get_all_roles()

    return {
        "total_roles": len(roles),
        "roles": roles
    }


@app.get("/users")
def get_users(current_user: dict = Depends(require_admin)):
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


@app.get("/applications")
def get_applications(current_user: dict = Depends(require_admin)):
    applications = get_all_applications()

    return {
        "total_applications": len(applications),
        "applications": applications
    }

@app.get("/my-applications")
def get_my_applications(
    current_user: dict = Depends(get_current_user)
):
    role_name = current_user["role"]

    permissions = get_role_permissions(role_name)

    allowed_applications = []

    if permissions:
        allowed_applications = [
            permission["app_name"]
            for permission in permissions
            if permission["app_name"] is not None
            and permission["can_access"] == 1
        ]

    return {
        "username": current_user["sub"],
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

# YOUR EXISTING CODE ABOVE


# NEW CODE STARTS HERE

@app.post("/upload-pcap")
async def upload_pcap(file: UploadFile = File(...)):

    if not file.filename.endswith(".pcap"):
        raise HTTPException(
            status_code=400,
            detail="Only PCAP files are allowed"
        )

    file_path = UPLOAD_FOLDER / file.filename

    contents = await file.read()

    with open(file_path, "wb") as f:
        f.write(contents)

    return {
        "message": "PCAP file uploaded successfully",
        "filename": file.filename
    }


# YOUR EXISTING CODE CONTINUES HERE

@app.get("/")
def home():
    return {
        "message": "Secure Access Control API is running"
    }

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


@app.get("/logs")
def logs(
    current_user: dict = Depends(require_admin_or_analyst)
):
    saved_settings = get_system_settings()
    settings = {**DEFAULT_SYSTEM_SETTINGS, **saved_settings}

    delete_expired_access_logs(settings["logRetention"])
    access_logs = get_access_logs()

    return {
        "username": current_user["sub"],
        "total_logs": len(access_logs),
        "logs": access_logs
    }


@app.get("/network-flows")
def get_network_flows(
    current_user: dict = Depends(require_admin_or_analyst)
):
    network_flows = get_network_flow_logs()

    return {
        "username": current_user["sub"],
        "total_flows": len(network_flows),
        "network_flows": network_flows
    }


@app.post("/start-capture")
def start_capture(
    current_user: dict = Depends(require_admin_or_analyst)
):
    global capture_sniffer, capture_session, capture_running

    with capture_lock:

        if capture_running:
            return {
                "message": "Network capture is already running",
                "status": "running"
            }

        try:
            capture_sniffer, capture_session = start_live_capture()
            capture_running = True

            return {
                "message": "Live network capture started successfully",
                "status": "running"
            }

        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Could not start network capture: {str(e)}"
            )


@app.post("/stop-capture")
def stop_capture(
    current_user: dict = Depends(require_admin_or_analyst)
):
    global capture_sniffer, capture_session, capture_running

    with capture_lock:

        if not capture_running:
            return {
                "message": "Network capture is not running",
                "status": "stopped"
            }

        try:
            stop_live_capture(capture_sniffer, capture_session)

            capture_sniffer = None
            capture_session = None
            capture_running = False

            return {
                "message": "Live network capture stopped successfully",
                "status": "stopped"
            }

        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Could not stop network capture: {str(e)}"
            )


@app.get("/capture-status")
def get_capture_status(
    current_user: dict = Depends(require_admin_or_analyst)
):
    return {
        "status": "running" if capture_running else "stopped",
        "is_capturing": capture_running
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

    # Admin has direct access to all applications.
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

            # Save newly calculated values in audit history.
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
        datetime.time.perf_counter() - total_started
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


    # Get the 70 network features from the request
    features = request.network_features
    
    # Check that exactly 70 features were provided
    if len(features) != len(feature_columns):
        raise HTTPException(
            status_code=422,
            detail=f"Expected {len(feature_columns)} network features, "
                f"but received {len(features)}."
        )

    # Get real ML prediction from XGBoost
    ml_result = predict_risk(features)

    # Get ML risk
    ml_risk = ml_result["ml_risk"]

    # Calculate trust score
    trust_result = calculate_trust_score(
        user_trust=request.user_trust,
        device_trust=request.device_trust,
        ip_reputation=request.ip_reputation,
        ml_risk=ml_risk
    )

    # Get trust score
    trust_score = trust_result["trust_score"]

    # Make final decision
    decision = make_decision(trust_score)

    # Save access request using authenticated username
    save_access_log(
    username=current_user["sub"],
    device=request.device,
    user_trust=request.user_trust,
    device_trust=request.device_trust,
    ip_reputation=request.ip_reputation,
    ml_risk=ml_risk,
    attack_probability=ml_result["attack_probability"],
    prediction=ml_result["prediction"],
    trust_score=trust_score,
    decision=decision
)

    # Return complete result
    return {
        "username": current_user["sub"],
        **ml_result,
        **trust_result,
        "decision": decision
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



@app.get("/roles/{role_name}/permissions")
def view_role_permissions(
    role_name: str,
    current_user: dict = Depends(require_admin)
):
    permissions = get_role_permissions(role_name)

    if permissions is None:
        raise HTTPException(
            status_code=404,
            detail="Role not found"
        )

    return {
        "role_name": role_name,
        "permissions": permissions
    }




@app.put("/users/{username}/role")
def change_user_role(
    username: str,
    request: UserRoleUpdate,
    current_user: dict = Depends(require_admin)
):
    # Prevent an admin from demoting their own account
    if (
        username == current_user["sub"]
        and request.role_name != "admin"
    ):
        raise HTTPException(
            status_code=403,
            detail="You cannot demote your own admin account"
        )

    result = update_user_role(username, request.role_name)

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
        "message": f"Application permission {request.permission_status.lower()} successfully",
        "username": username,
        "app_name": request.app_name,
        "permission_status": request.permission_status,
        "updated_by": current_user["sub"]
    }



@app.put("/users/{old_username}/rename")
def admin_rename_user(
    old_username: str,
    new_username: str,
    current_user: dict = Depends(require_admin)
):
    success = rename_user(old_username, new_username)

    if not success:
        raise HTTPException(
            status_code=400,
            detail="Old username not found or new username already exists"
        )

    return {
        "message": "Username updated successfully",
        "old_username": old_username,
        "new_username": new_username
    }


@app.get("/settings")
def read_settings(current_user: dict = Depends(require_admin)):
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
def save_settings(
    request: SystemSettings,
    current_user: dict = Depends(require_admin)
):
    settings = request.dict()

    update_system_settings(settings)

    return {
        "message": "Settings updated successfully",
        "settings": settings
    }


@app.get("/notification-preferences")
def read_notification_preferences(
    current_user: dict = Depends(get_current_user)
):
    saved_settings = get_system_settings()
    settings = {**DEFAULT_SYSTEM_SETTINGS, **saved_settings}

    return {
        "securityAlerts": settings["securityAlerts"],
        "accessRequestAlerts": settings["accessRequestAlerts"],
        "systemNotifications": settings["systemNotifications"]
    }



