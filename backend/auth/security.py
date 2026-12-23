

import os
from datetime import datetime, timedelta, timezone

from dotenv import load_dotenv
from jose import JWTError, jwt
from passlib.context import CryptContext

# Load environment variables from backend/.env
load_dotenv()

SECRET_KEY = os.getenv("SECRET_KEY")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(
    os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30")
)

if not SECRET_KEY:
    raise RuntimeError("SECRET_KEY is missing from the .env file")

# Password hashing
pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto"
)


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(
    plain_password: str,
    hashed_password: str
) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


import re


def validate_password(password: str, min_length: int, require_strong: bool):
    if len(password) < min_length:
        return False, f"Password must contain at least {min_length} characters."

    if require_strong:
        requirements = [
            (r"[a-z]", "a lowercase letter"),
            (r"[A-Z]", "an uppercase letter"),
            (r"\d", "a number"),
            (r"[^A-Za-z0-9]", "a special character")
        ]

        missing = [
            description
            for pattern, description in requirements
            if not re.search(pattern, password)
        ]

        if missing:
            return False, (
                "Password must contain at least "
                + ", ".join(missing)
                + "."
            )

    return True, "Password meets the security requirements."

# Create JWT access token
def create_access_token(
    username: str,
    role: str,
    expires_minutes: int | None = None
) -> str:

    expiration_minutes = (
        expires_minutes
        if expires_minutes is not None
        else ACCESS_TOKEN_EXPIRE_MINUTES
    )

    expire = datetime.now(timezone.utc) + timedelta(
        minutes=expiration_minutes
    )

    payload = {
        "sub": username,
        "role": role,
        "iat": datetime.now(timezone.utc),
        "exp": expire
    }

    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)

# Decode and verify JWT access token
def decode_access_token(token: str) -> dict | None:
    try:
        return jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM]
        )
    except JWTError:
        return None
