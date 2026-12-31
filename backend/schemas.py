from pydantic import BaseModel, Field
from typing import List


class DeviceInfo(BaseModel):
    browser: str = Field(min_length=1, max_length=100)
    platform: str = Field(min_length=1, max_length=150)
    user_agent: str = Field(min_length=1, max_length=1000)
    language: str = Field(min_length=1, max_length=50)

# Authentication

class LoginRequest(BaseModel):
    username: str
    password: str
    device_info: DeviceInfo | None = None


class DeviceAssociationRequest(BaseModel):
    username: str = Field(min_length=1, max_length=150)
    device_id: str = Field(min_length=1, max_length=128)

# Access control



class AccessRequest(BaseModel):
    agent_device_id: str | None = Field(
        default=None,
        min_length=1,
        max_length=128
    )
    app_name: str = Field(min_length=1, max_length=150)
    device_info: DeviceInfo
# Role management

class RoleCreate(BaseModel):
    role_name: str
    description: str


# Permission management

class PermissionRequest(BaseModel):
    role_name: str
    app_name: str


# Application management

class ApplicationCreate(BaseModel):
    app_name: str
    description: str


# User management

class UserRoleUpdate(BaseModel):
    role_name: str


class RoleChangeRequest(BaseModel):
    requested_role: str
    reason: str = Field(min_length=5, max_length=500)

class ApplicationAccessRequest(BaseModel):
    app_name: str
    reason: str = Field(min_length=5, max_length=500)


class ApplicationAccessReview(BaseModel):
    status: str
    admin_note: str | None = None


class UserApplicationPermissionUpdate(BaseModel):
    app_name: str = Field(min_length=2, max_length=100)
    permission_status: str
    reason: str | None = Field(default=None, max_length=500)

    @classmethod
    def validate_permission_status(cls, value):
        if value not in ("GRANTED", "REVOKED"):
            raise ValueError("Status must be GRANTED or REVOKED")
        return value

    from pydantic import field_validator

    _validate_status = field_validator("permission_status")(
        validate_permission_status
    )

class RoleChangeReview(BaseModel):
    status: str
    admin_note: str | None = None


class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    full_name: str = Field(min_length=2, max_length=100)
    email: str = Field(min_length=5, max_length=254)
    role: str = "employee"
    phone: str | None = None
    department: str | None = None
    applications: List[str] = Field(default_factory=list)


# System settings

class SystemSettings(BaseModel):
    platformName: str = Field(min_length=1, max_length=100)
    organizationName: str = Field(min_length=1, max_length=150)
    timezone: str = Field(min_length=1, max_length=100)

    sessionTimeout: int = Field(ge=5, le=1440)
    maxLoginAttempts: int = Field(ge=1, le=20)
    passwordMinLength: int = Field(ge=8, le=32)

    requireStrongPassword: bool
    enableTwoFactor: bool

    securityAlerts: bool
    accessRequestAlerts: bool
    systemNotifications: bool

    maintenanceMode: bool
    logRetention: int = Field(ge=30, le=365)


class ActivationRequest(BaseModel):
    token: str = Field(min_length=20, max_length=200)
    new_password: str = Field(min_length=8, max_length=128)

class PasswordResetRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    email: str = Field(..., min_length=5, max_length=254)
    reason: str = Field(..., min_length=5, max_length=500)

class PasswordResetCompleteRequest(BaseModel):
    token: str = Field(..., min_length=20)
    new_password: str = Field(..., min_length=8, max_length=128)