from pydantic import BaseModel, Field
from typing import List


class AccessRequest(BaseModel):
    device: str
    user_trust: float
    device_trust: float
    ip_reputation: float
    network_features: List[float]
    app_name: str


class LoginRequest(BaseModel):
    username: str
    password: str

from pydantic import BaseModel

class RoleCreate(BaseModel):
    role_name: str
    description: str 

class PermissionRequest(BaseModel):
    role_name: str
    app_name: str   


class ApplicationCreate(BaseModel):
    app_name: str
    description: str

class UserRoleUpdate(BaseModel):
    role_name: str

class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    full_name: str = Field(min_length=2, max_length=100)
    email: str = Field(min_length=5, max_length=254)
    role: str = "employee"
    phone: str | None = None
    department: str | None = None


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