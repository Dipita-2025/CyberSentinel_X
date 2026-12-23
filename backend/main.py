
import datetime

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
    RoleCreate,
    PermissionRequest,
    ApplicationCreate,
    UserRoleUpdate,
    UserCreate,
    SystemSettings
)


from database import (
    create_database,
    create_rbac_tables,
    seed_initial_roles,
    seed_initial_applications,
    seed_initial_permissions,
    save_access_log,
    get_user_access_logs,
    get_access_logs,
    get_network_flow_logs,
    get_user_by_username,
    check_application_permission,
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
    rename_user,
    update_user_role,
    create_user,
    rename_user,
    get_network_flow_logs,
    create_settings_table,
    get_system_settings,
    update_system_settings,
    create_users_table,
    get_login_status,
    record_failed_login,
    reset_login_attempts,
    delete_expired_access_logs,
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
create_rbac_tables()
create_settings_table()

# Apply configured log retention
saved_settings = get_system_settings()
settings = {**DEFAULT_SYSTEM_SETTINGS, **saved_settings}

delete_expired_access_logs(settings["logRetention"])

seed_initial_roles()
seed_initial_applications()
seed_initial_permissions()

@app.post("/login")
def login(request: LoginRequest):
    user = get_user_by_username(request.username)

    if user is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid username or password"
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
    # Load password policy settings
    saved_settings = get_system_settings()
    settings = {**DEFAULT_SYSTEM_SETTINGS, **saved_settings}

    # Validate password
    is_valid, message = validate_password(
        password=user.password,
        min_length=settings["passwordMinLength"],
        require_strong=settings["requireStrongPassword"]
    )

    if not is_valid:
        raise HTTPException(
            status_code=400,
            detail=message
        )

    # Hash password
    hashed_password = hash_password(user.password)

    # Create user
    success = create_user(
        user.username,
        hashed_password,
        user.role
    )

    if not success:
        raise HTTPException(
            status_code=400,
            detail="Username already exists or role does not exist"
        )

    return {
        "message": "User created successfully",
        "username": user.username,
        "role": user.role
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
def access(
    request: AccessRequest,
    current_user: dict = Depends(require_admin)
):
    if not check_application_permission(
        current_user["role"],
        request.app_name
    ):
        raise HTTPException(
            status_code=403,
            detail="You do not have permission to access this application"
        )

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