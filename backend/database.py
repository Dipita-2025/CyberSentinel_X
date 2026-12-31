import secrets
import hashlib
from datetime import datetime, timedelta, timezone

import sqlite3
from pathlib import Path
import json


# Database location
DATABASE_PATH = (
    Path(__file__).parent
    / "logs"
    / "access_logs.db"
)


def create_database():

    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(DATABASE_PATH)
    cursor = connection.cursor()

    # Create access_logs table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS access_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT,
            device TEXT,
            user_trust REAL,
            device_trust REAL,
            ip_reputation REAL,
            ml_risk REAL,
            attack_probability REAL,
            prediction TEXT,
            trust_score REAL,
            decision TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Create network_flow_logs table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS network_flow_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            src_ip TEXT,
            dst_ip TEXT,
            src_port INTEGER,
            dst_port INTEGER,
            protocol TEXT,
            flow_duration REAL,
            prediction TEXT,
            attack_probability REAL,
            ml_risk REAL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Check existing access_logs columns
    cursor.execute("PRAGMA table_info(access_logs)")
    existing_columns = [
        column[1] for column in cursor.fetchall()
    ]

    # Add new columns to an existing database
    if "attack_probability" not in existing_columns:
        cursor.execute("""
            ALTER TABLE access_logs
            ADD COLUMN attack_probability REAL
        """)

    if "prediction" not in existing_columns:
        cursor.execute("""
            ALTER TABLE access_logs
            ADD COLUMN prediction TEXT
        """)

    connection.commit()
    connection.close()


def save_access_log(
    username,
    device,
    user_trust,
    device_trust,
    ip_reputation,
    ml_risk,
    attack_probability,
    prediction,
    trust_score,
    decision
):
    connection = sqlite3.connect(DATABASE_PATH)
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO access_logs (
            username,
            device,
            user_trust,
            device_trust,
            ip_reputation,
            ml_risk,
            attack_probability,
            prediction,
            trust_score,
            decision

        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        username,
        device,
        user_trust,
        device_trust,
        ip_reputation,
        ml_risk,
        attack_probability,
        prediction,
        trust_score,
        decision,

        
    ))

    connection.commit()
    connection.close()


def get_user_access_logs(username):

    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row

    cursor = connection.cursor()

    cursor.execute("""
        SELECT *
        FROM access_logs
        WHERE username = ?
        ORDER BY id DESC
    """, (username,))

    logs = cursor.fetchall()

    connection.close()

    return [dict(log) for log in logs]


def get_access_logs():

    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row

    cursor = connection.cursor()

    cursor.execute("""
        SELECT *
        FROM access_logs
        ORDER BY id DESC
    """)

    logs = cursor.fetchall()

    connection.close()

    return [dict(log) for log in logs]



def delete_expired_access_logs(retention_days: int):
    connection = sqlite3.connect(DATABASE_PATH)

    try:
        cursor = connection.cursor()

        cursor.execute("""
            DELETE FROM access_logs
            WHERE created_at < datetime('now', ?)
        """, (f"-{retention_days} days",))

        deleted_count = cursor.rowcount

        connection.commit()

        return deleted_count

    finally:
        connection.close()
        

def create_users_table():
    connection = sqlite3.connect(DATABASE_PATH)

    try:
        cursor = connection.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT,
                role TEXT DEFAULT 'user',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                failed_attempts INTEGER DEFAULT 0,
                locked_until TEXT,
                last_failed_login TEXT,
                full_name TEXT,
                email TEXT,
                phone TEXT,
                department TEXT,
                account_status TEXT DEFAULT 'ACTIVE',
                email_verified INTEGER DEFAULT 0,
                activated_at TEXT,
                updated_at TEXT
            )
        """)

        cursor.execute("PRAGMA table_info(users)")

        existing_columns = {
            column[1] for column in cursor.fetchall()
        }

        new_columns = {
            "failed_attempts": "INTEGER DEFAULT 0",
            "locked_until": "TEXT",
            "last_failed_login": "TEXT",
            "full_name": "TEXT",
            "email": "TEXT",
            "phone": "TEXT",
            "department": "TEXT",
            "account_status": "TEXT DEFAULT 'ACTIVE'",
            "email_verified": "INTEGER DEFAULT 0",
            "activated_at": "TEXT",
            "updated_at": "TEXT"
        }

        for column_name, column_type in new_columns.items():
            if column_name not in existing_columns:
                cursor.execute(
                    f"ALTER TABLE users ADD COLUMN {column_name} {column_type}"
                )

        # Preserve existing accounts as active.
        cursor.execute("""
            UPDATE users
            SET account_status = 'ACTIVE'
            WHERE account_status IS NULL
        """)

        connection.commit()

    finally:
        connection.close()


def create_activation_tokens_table():
    connection = sqlite3.connect(DATABASE_PATH)

    try:
        cursor = connection.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS account_activation_tokens (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                token_hash TEXT NOT NULL UNIQUE,
                expires_at TEXT NOT NULL,
                used_at TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (user_id)
                REFERENCES users(id)
                ON DELETE CASCADE
            )
        """)

        connection.commit()

    finally:
        connection.close()



def generate_activation_token(user_id):
    # Generate a secure random token
    token = secrets.token_urlsafe(32)

    # Store only the SHA-256 hash
    token_hash = hashlib.sha256(
        token.encode()
    ).hexdigest()

    # Set expiry to 24 hours
    expires_at = (
        datetime.now(timezone.utc) + timedelta(hours=24)
    ).isoformat()

    connection = sqlite3.connect(DATABASE_PATH)

    try:
        cursor = connection.cursor()

        # Invalidate previous unused activation tokens
        cursor.execute("""
            UPDATE account_activation_tokens
            SET used_at = ?
            WHERE user_id = ? AND used_at IS NULL
        """, (datetime.now(timezone.utc).isoformat(), user_id))

        # Save the new token hash
        cursor.execute("""
            INSERT INTO account_activation_tokens (
                user_id,
                token_hash,
                expires_at
            )
            VALUES (?, ?, ?)
        """, (user_id, token_hash, expires_at))

        connection.commit()

    finally:
        connection.close()

    # Return raw token only to the caller for email delivery
    return token


def create_password_reset_requests_table():
    connection = sqlite3.connect(DATABASE_PATH)

    try:
        cursor = connection.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS password_reset_requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                submitted_email TEXT NOT NULL,
                reason TEXT NOT NULL,
                status TEXT DEFAULT 'PENDING',
                requested_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                reviewed_by INTEGER,
                reviewed_at TEXT,
                admin_note TEXT,
                completed_at TEXT,

                FOREIGN KEY (user_id)
                REFERENCES users(id),

                FOREIGN KEY (reviewed_by)
                REFERENCES users(id)
            )
        """)

        connection.commit()

    finally:
        connection.close()



def validate_activation_token(token):
    token_hash = hashlib.sha256(
        token.encode()
    ).hexdigest()

    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT id, user_id, expires_at
            FROM account_activation_tokens
            WHERE token_hash = ?
            AND used_at IS NULL
        """, (token_hash,))

        record = cursor.fetchone()

        if record is None:
            return None

        expiry = datetime.fromisoformat(record["expires_at"])

        if expiry <= datetime.now(timezone.utc):
            return None

        return {
            "token_id": record["id"],
            "user_id": record["user_id"]
        }

    finally:
        connection.close()

def activate_user_with_token(token, new_password_hash):

    token_hash = hashlib.sha256(
        token.encode()
    ).hexdigest()

    connection = sqlite3.connect(DATABASE_PATH)

    try:
        cursor = connection.cursor()

        # Start an exclusive write transaction
        cursor.execute("BEGIN IMMEDIATE")

        # Find an unused activation token
        cursor.execute("""
            SELECT id, user_id, expires_at
            FROM account_activation_tokens
            WHERE token_hash = ?
            AND used_at IS NULL
        """, (token_hash,))

        record = cursor.fetchone()

        if record is None:
            return "invalid_token"

        token_id, user_id, expires_at = record

        # Check token expiry
        expiry = datetime.fromisoformat(expires_at)

        if expiry <= datetime.now(timezone.utc):
            return "expired_token"

        # Check account status
        cursor.execute("""
            SELECT account_status
            FROM users
            WHERE id = ?
        """, (user_id,))

        user = cursor.fetchone()

        if user is None or user[0] != "PENDING_ACTIVATION":
            return "account_not_pending"

        current_time = datetime.now(timezone.utc).isoformat()

        # Activate the account and save the new password
        cursor.execute("""
            UPDATE users
            SET password_hash = ?,
                account_status = 'ACTIVE',
                email_verified = 1,
                activated_at = ?,
                updated_at = ?
            WHERE id = ?
            AND account_status = 'PENDING_ACTIVATION'
        """, (
            new_password_hash,
            current_time,
            current_time,
            user_id
        ))

        if cursor.rowcount != 1:
            connection.rollback()
            return "activation_failed"

        # Consume the activation token
        cursor.execute("""
            UPDATE account_activation_tokens
            SET used_at = ?
            WHERE id = ?
            AND used_at IS NULL
        """, (current_time, token_id))

        if cursor.rowcount != 1:
            connection.rollback()
            return "activation_failed"

        connection.commit()

        return "success"

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def get_login_status(username):
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT failed_attempts, locked_until
            FROM users
            WHERE username = ?
        """, (username,))

        user = cursor.fetchone()

        return dict(user) if user else None

    finally:
        connection.close()


def record_failed_login(username, max_attempts):
    connection = sqlite3.connect(DATABASE_PATH)

    try:
        cursor = connection.cursor()

        cursor.execute("""
            UPDATE users
            SET failed_attempts = failed_attempts + 1,
                last_failed_login = ?
            WHERE username = ?
        """, (datetime.now(timezone.utc).isoformat(), username))

        cursor.execute("""
            SELECT failed_attempts
            FROM users
            WHERE username = ?
        """, (username,))

        result = cursor.fetchone()

        if result and result[0] >= max_attempts:
            locked_until = (
                datetime.now(timezone.utc) + timedelta(minutes=15)
            ).isoformat()

            cursor.execute("""
                UPDATE users
                SET locked_until = ?
                WHERE username = ?
            """, (locked_until, username))

        connection.commit()

    finally:
        connection.close()


def reset_login_attempts(username):
    connection = sqlite3.connect(DATABASE_PATH)

    try:
        cursor = connection.cursor()

        cursor.execute("""
            UPDATE users
            SET failed_attempts = 0,
                locked_until = NULL,
                last_failed_login = NULL
            WHERE username = ?
        """, (username,))

        connection.commit()

    finally:
        connection.close()


def create_user(username, password_hash, role="user"):

    connection = sqlite3.connect(DATABASE_PATH)

    try:
        cursor = connection.cursor()

        # Check whether the role exists
        cursor.execute("""
            SELECT role_id FROM roles
            WHERE role_name = ?
        """, (role,))

        existing_role = cursor.fetchone()

        if existing_role is None:
            return False

        # Create the user
        cursor.execute("""
            INSERT INTO users (username, password_hash, role)
            VALUES (?, ?, ?)
        """, (username, password_hash, role))

        connection.commit()
        return True

    except sqlite3.IntegrityError:
        return False

    finally:
        connection.close()



def create_pending_user(
    username,
    full_name,
    email,
    password_hash,
    role="user",
    phone=None,
    department=None
):
    connection = sqlite3.connect(DATABASE_PATH)

    try:
        cursor = connection.cursor()

        # Check whether the role exists
        cursor.execute("""
            SELECT role_id FROM roles
            WHERE role_name = ?
        """, (role,))

        if cursor.fetchone() is None:
            return None

        # Check duplicate username or email
        cursor.execute("""
            SELECT id FROM users
            WHERE username = ? OR email = ?
        """, (username, email))

        if cursor.fetchone() is not None:
            return None

        # Create pending account with a valid password hash
        cursor.execute("""
            INSERT INTO users (
                username,
                password_hash,
                role,
                full_name,
                email,
                phone,
                department,
                account_status,
                email_verified
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, 'PENDING_ACTIVATION', 0)
        """, (
            username,
            password_hash,
            role,
            full_name,
            email,
            phone,
            department
        ))

        user_id = cursor.lastrowid
        connection.commit()

        return user_id

    except sqlite3.IntegrityError:
        return None

    finally:
        connection.close()


def get_user_by_username(username):

    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row

    try:
        cursor = connection.cursor()

        cursor.execute(
            "SELECT * FROM users WHERE username = ?",
            (username,)
        )

        user = cursor.fetchone()
        return dict(user) if user else None

    finally:
        connection.close()


def create_rbac_tables():

    connection = sqlite3.connect(DATABASE_PATH)

    try:
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys = ON")

        # 1. Roles table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS roles (
                role_id INTEGER PRIMARY KEY AUTOINCREMENT,
                role_name TEXT UNIQUE NOT NULL,
                description TEXT
            )
        """)

        # 2. Applications table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS applications (
                app_id INTEGER PRIMARY KEY AUTOINCREMENT,
                app_name TEXT UNIQUE NOT NULL,
                description TEXT
            )
        """)

        # 3. Role permissions table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS role_permissions (
                permission_id INTEGER PRIMARY KEY AUTOINCREMENT,
                role_id INTEGER NOT NULL,
                app_id INTEGER NOT NULL,
                can_access INTEGER NOT NULL DEFAULT 0,

                FOREIGN KEY (role_id) REFERENCES roles(role_id),
                FOREIGN KEY (app_id) REFERENCES applications(app_id),

                UNIQUE(role_id, app_id),
                CHECK (can_access IN (0, 1))
            )
        """)

        connection.commit()
        print("RBAC tables created successfully!")

    finally:
        connection.close()


def create_role_change_requests_table():

    connection = sqlite3.connect(DATABASE_PATH)

    try:
        cursor = connection.cursor()

        cursor.execute("PRAGMA foreign_keys = ON")

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS role_change_requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,

                user_id INTEGER NOT NULL,

                current_role TEXT NOT NULL,
                requested_role TEXT NOT NULL,

                reason TEXT NOT NULL,

                status TEXT NOT NULL DEFAULT 'PENDING',

                requested_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                reviewed_by TEXT,
                reviewed_at TIMESTAMP,

                admin_note TEXT,

                FOREIGN KEY (user_id)
                    REFERENCES users(id)
                    ON DELETE CASCADE,

                CHECK (
                    status IN ('PENDING', 'APPROVED', 'REJECTED')
                )
            )
        """)

        connection.commit()

        print("Role change requests table created successfully!")

    finally:
        connection.close()
def create_application_access_requests_table():

    connection = sqlite3.connect(DATABASE_PATH)

    try:
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys = ON")

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS application_access_requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,

                user_id INTEGER NOT NULL,
                app_id INTEGER NOT NULL,

                reason TEXT NOT NULL,

                status TEXT NOT NULL DEFAULT 'PENDING',

                requested_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                reviewed_by TEXT,
                reviewed_at TIMESTAMP,

                admin_note TEXT,

                FOREIGN KEY (user_id)
                    REFERENCES users(id)
                    ON DELETE CASCADE,

                FOREIGN KEY (app_id)
                    REFERENCES applications(app_id),

                CHECK (
                    status IN ('PENDING', 'APPROVED', 'REJECTED')
                )
            )
        """)

        connection.commit()

        print("Application access requests table created successfully!")

    finally:
        connection.close()


def create_user_application_permissions_table():

    connection = sqlite3.connect(DATABASE_PATH)

    try:
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys = ON")

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS user_application_permissions (
                permission_id INTEGER PRIMARY KEY AUTOINCREMENT,

                user_id INTEGER NOT NULL,
                app_id INTEGER NOT NULL,

                permission_status TEXT NOT NULL,

                source TEXT NOT NULL,

                updated_by TEXT NOT NULL,

                reason TEXT,

                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (user_id)
                    REFERENCES users(id)
                    ON DELETE CASCADE,

                FOREIGN KEY (app_id)
                    REFERENCES applications(app_id),

                UNIQUE(user_id, app_id),

                CHECK (
                    permission_status IN ('GRANTED', 'REVOKED')
                )
            )
        """)

        connection.commit()

        print("User application permissions table created successfully!")

    finally:
        connection.close()

        
def submit_role_change_request(username, requested_role, reason):

    connection = sqlite3.connect(DATABASE_PATH)

    try:
        cursor = connection.cursor()

        # Find the user
        cursor.execute("""
            SELECT id, role
            FROM users
            WHERE username = ?
        """, (username,))

        user = cursor.fetchone()

        if user is None:
            return "user_not_found"

        user_id, current_role = user

        # Check whether the requested role exists
        cursor.execute("""
            SELECT role_id
            FROM roles
            WHERE role_name = ?
        """, (requested_role,))

        if cursor.fetchone() is None:
            return "role_not_found"

        if current_role == requested_role:
            return "same_role"

        # Prevent duplicate pending requests
        cursor.execute("""
            SELECT id
            FROM role_change_requests
            WHERE user_id = ?
            AND status = 'PENDING'
        """, (user_id,))

        if cursor.fetchone() is not None:
            return "pending_request_exists"

        # Save the request
        cursor.execute("""
            INSERT INTO role_change_requests (
                user_id,
                current_role,
                requested_role,
                reason
            )
            VALUES (?, ?, ?, ?)
        """, (
            user_id,
            current_role,
            requested_role,
            reason
        ))

        connection.commit()

        return "success"

    finally:
        connection.close()


def get_pending_role_change_requests():

    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                r.id,
                r.user_id,
                u.username,
                u.full_name,
                u.email,
                r.current_role,
                r.requested_role,
                r.reason,
                r.status,
                r.requested_at
            FROM role_change_requests r
            JOIN users u ON r.user_id = u.id
            WHERE r.status = 'PENDING'
            ORDER BY r.requested_at ASC
        """)

        return [dict(row) for row in cursor.fetchall()]

    finally:
        connection.close()


def review_role_change_request(
    request_id,
    admin_username,
    status,
    admin_note=None
):

    connection = sqlite3.connect(DATABASE_PATH)

    try:
        cursor = connection.cursor()

        # Prevent simultaneous reviews of the same request
        cursor.execute("BEGIN IMMEDIATE")

        cursor.execute("""
            SELECT
                user_id,
                current_role,
                requested_role,
                status
            FROM role_change_requests
            WHERE id = ?
        """, (request_id,))

        request = cursor.fetchone()

        if request is None:
            return "request_not_found"

        user_id, current_role, requested_role, current_status = request

        if current_status != "PENDING":
            return "already_reviewed"

        if status == "APPROVED":

            # Confirm that the requested role still exists
            cursor.execute("""
                SELECT role_id
                FROM roles
                WHERE role_name = ?
            """, (requested_role,))

            if cursor.fetchone() is None:
                return "role_not_found"

            # Confirm the user's role has not changed meanwhile
            cursor.execute("""
                SELECT role
                FROM users
                WHERE id = ?
            """, (user_id,))

            user = cursor.fetchone()

            if user is None:
                return "user_not_found"

            if user[0] != current_role:
                return "role_changed"

            # Prevent demoting the last administrator
            if current_role == "admin" and requested_role != "admin":

                cursor.execute("""
                    SELECT COUNT(*)
                    FROM users
                    WHERE role = 'admin'
                """)

                admin_count = cursor.fetchone()[0]

                if admin_count <= 1:
                    return "last_admin"

            # Apply the approved role change
            cursor.execute("""
                UPDATE users
                SET role = ?
                WHERE id = ?
            """, (requested_role, user_id))

        # Update the request status
        cursor.execute("""
            UPDATE role_change_requests
            SET
                status = ?,
                reviewed_by = ?,
                reviewed_at = CURRENT_TIMESTAMP,
                admin_note = ?
            WHERE id = ?
            AND status = 'PENDING'
        """, (
            status,
            admin_username,
            admin_note,
            request_id
        ))

        connection.commit()

        return "success"

    finally:
        connection.close()

def submit_application_access_request(username, app_name, reason):

    connection = sqlite3.connect(DATABASE_PATH)

    try:
        cursor = connection.cursor()

        # Find the user
        cursor.execute("""
            SELECT id
            FROM users
            WHERE username = ?
        """, (username,))

        user = cursor.fetchone()

        if user is None:
            return "user_not_found"

        user_id = user[0]

        # Find the application
        cursor.execute("""
            SELECT app_id
            FROM applications
            WHERE app_name = ?
        """, (app_name,))

        application = cursor.fetchone()

        if application is None:
            return "application_not_found"

        app_id = application[0]

        # Check whether access has already been approved
        cursor.execute("""
            SELECT id
            FROM application_access_requests
            WHERE user_id = ?
            AND app_id = ?
            AND status = 'APPROVED'
        """, (user_id, app_id))

        if cursor.fetchone():
            return "already_has_access"

        # Prevent duplicate pending requests
        cursor.execute("""
            SELECT id
            FROM application_access_requests
            WHERE user_id = ?
            AND app_id = ?
            AND status = 'PENDING'
        """, (user_id, app_id))

        if cursor.fetchone():
            return "request_already_pending"

        # Submit the request
        cursor.execute("""
            INSERT INTO application_access_requests
            (user_id, app_id, reason)
            VALUES (?, ?, ?)
        """, (user_id, app_id, reason))

        connection.commit()

        return "success"

    finally:
        connection.close()


def get_pending_application_access_requests():

    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                aar.id,
                aar.user_id,
                u.username,
                u.full_name,
                u.email,
                a.app_name,
                aar.reason,
                aar.status,
                aar.requested_at

            FROM application_access_requests aar

            JOIN users u
                ON aar.user_id = u.id

            JOIN applications a
                ON aar.app_id = a.app_id

            WHERE aar.status = 'PENDING'

            ORDER BY aar.requested_at DESC
        """)

        return [dict(row) for row in cursor.fetchall()]

    finally:
        connection.close()



def review_application_access_request(
    request_id,
    admin_username,
    status,
    admin_note=None
):

    connection = sqlite3.connect(DATABASE_PATH)

    try:
        cursor = connection.cursor()

        # Prevent simultaneous reviews
        cursor.execute("BEGIN IMMEDIATE")

        # Get request details
        cursor.execute("""
            SELECT
                status,
                user_id,
                app_id,
                reason
            FROM application_access_requests
            WHERE id = ?
        """, (request_id,))

        request = cursor.fetchone()

        if request is None:
            return "request_not_found"

        current_status, user_id, app_id, reason = request

        if current_status != "PENDING":
            return "already_reviewed"

        # Update application request
        cursor.execute("""
            UPDATE application_access_requests
            SET
                status = ?,
                reviewed_by = ?,
                reviewed_at = CURRENT_TIMESTAMP,
                admin_note = ?
            WHERE id = ?
            AND status = 'PENDING'
        """, (
            status,
            admin_username,
            admin_note,
            request_id
        ))

        # Grant individual permission only after approval
        if status == "APPROVED":

            cursor.execute("""
                INSERT INTO user_application_permissions (
                    user_id,
                    app_id,
                    permission_status,
                    source,
                    updated_by,
                    reason
                )
                VALUES (?, ?, 'GRANTED', 'REQUEST', ?, ?)

                ON CONFLICT(user_id, app_id)
                DO UPDATE SET
                    permission_status = 'GRANTED',
                    source = 'REQUEST',
                    updated_by = excluded.updated_by,
                    reason = excluded.reason,
                    updated_at = CURRENT_TIMESTAMP
            """, (
                user_id,
                app_id,
                admin_username,
                reason
            ))

        connection.commit()

        return "success"

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def seed_initial_roles():

    connection = sqlite3.connect(DATABASE_PATH)

    try:
        cursor = connection.cursor()

        roles = [
            ("admin", "Full system administration"),
            ("user", "Basic user access"),
            ("security_analyst", "Security monitoring and analysis"),
            ("developer", "Development application access"),
            ("employee", "Employee application access")
        ]

        cursor.executemany("""
            INSERT OR IGNORE INTO roles (role_name, description)
            VALUES (?, ?)
        """, roles)

        connection.commit()
        print("Initial roles added successfully!")

    finally:
        connection.close()


def seed_initial_applications():

    connection = sqlite3.connect(DATABASE_PATH)

    try:
        cursor = connection.cursor()

        applications = [
            ("Source Code Management", "Manage development code"),
            ("Database Management", "Access permitted databases"),
            ("Employee Management", "Manage employee information"),
            ("Security Analytics Dashboard", "Monitor threats and security events")
        ]

        cursor.executemany("""
            INSERT OR IGNORE INTO applications (app_name, description)
            VALUES (?, ?)
        """, applications)

        connection.commit()
        print("Initial applications added successfully!")

    finally:
        connection.close()


def seed_initial_permissions():

    connection = sqlite3.connect(DATABASE_PATH)

    try:
        cursor = connection.cursor()

        permissions = [
            ("admin", "Source Code Management", 1),
            ("admin", "Database Management", 1),
            ("admin", "Employee Management", 1),
            ("admin", "Security Analytics Dashboard", 1),

            ("security_analyst", "Security Analytics Dashboard", 1),

            ("developer", "Source Code Management", 1),

            ("employee", "Employee Management", 1)
        ]

        for role_name, app_name, can_access in permissions:

            cursor.execute(
                "SELECT role_id FROM roles WHERE role_name = ?",
                (role_name,)
            )
            role = cursor.fetchone()

            cursor.execute(
                "SELECT app_id FROM applications WHERE app_name = ?",
                (app_name,)
            )
            application = cursor.fetchone()

            if role and application:
                cursor.execute("""
                    INSERT OR IGNORE INTO role_permissions
                    (role_id, app_id, can_access)
                    VALUES (?, ?, ?)
                """, (role[0], application[0], can_access))

        connection.commit()
        print("Initial permissions added successfully!")

    finally:
        connection.close()


def check_application_permission(role_name, app_name):

    connection = sqlite3.connect(DATABASE_PATH)

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT role_permissions.can_access
            FROM role_permissions
            JOIN roles
                ON role_permissions.role_id = roles.role_id
            JOIN applications
                ON role_permissions.app_id = applications.app_id
            WHERE roles.role_name = ?
            AND applications.app_name = ?
        """, (role_name, app_name))

        result = cursor.fetchone()

        if result is None:
            return False

        return result[0] == 1

    finally:
        connection.close()


# settings table
def create_settings_table():
    connection = sqlite3.connect(DATABASE_PATH)

    try:
        cursor = connection.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS system_settings (
                setting_key TEXT PRIMARY KEY,
                setting_value TEXT NOT NULL,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        connection.commit()

    finally:
        connection.close()




if __name__ == "__main__":
    create_database()
    create_users_table()
    create_rbac_tables()
    seed_initial_roles()
    seed_initial_applications()
    seed_initial_permissions()

    connection = sqlite3.connect(DATABASE_PATH)
    cursor = connection.cursor()

    cursor.execute("""
        SELECT
            roles.role_name,
            applications.app_name,
            role_permissions.can_access
        FROM role_permissions
        JOIN roles
            ON role_permissions.role_id = roles.role_id
        JOIN applications
            ON role_permissions.app_id = applications.app_id
    """)

    permissions = cursor.fetchall()

    print("Stored permissions:")

    for permission in permissions:
        print(permission)

    connection.close()

    # Test permission checking
    print("\nPermission Testing:")

    print(
        "Developer -> Source Code:",
        check_application_permission(
            "developer",
            "Source Code Management"
        )
    )

    print(
        "Employee -> Source Code:",
        check_application_permission(
            "employee",
            "Source Code Management"
        )
    )

    print(
        "Security Analyst -> Security Dashboard:",
        check_application_permission(
            "security_analyst",
            "Security Analytics Dashboard"
        )
    )

def get_all_roles():

    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT role_id, role_name, description
            FROM roles
            ORDER BY role_id
        """)

        roles = cursor.fetchall()

        return [dict(role) for role in roles]

    finally:
        connection.close()


def get_all_users():

    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT id, username, role, created_at
            FROM users
            ORDER BY id
        """)

        users = cursor.fetchall()

        return [dict(user) for user in users]

    finally:
        connection.close()


def update_user_role(username, role_name):

    connection = sqlite3.connect(DATABASE_PATH)

    try:
        cursor = connection.cursor()

        # Check whether the requested role exists
        cursor.execute("""
            SELECT role_id FROM roles
            WHERE role_name = ?
        """, (role_name,))

        if cursor.fetchone() is None:
            return "role_not_found"

        # Check whether the user exists
        cursor.execute("""
            SELECT role FROM users
            WHERE username = ?
        """, (username,))

        user = cursor.fetchone()

        if user is None:
            return "user_not_found"

        current_role = user[0]

        # Prevent demoting the last admin
        if current_role == "admin" and role_name != "admin":

            cursor.execute("""
                SELECT COUNT(*) FROM users
                WHERE role = 'admin'
            """)

            admin_count = cursor.fetchone()[0]

            if admin_count <= 1:
                return "last_admin"

        # Update the role
        cursor.execute("""
            UPDATE users
            SET role = ?
            WHERE username = ?
        """, (role_name, username))

        connection.commit()
        return "success"

    finally:
        connection.close()


def create_role(role_name, description):

    connection = sqlite3.connect(DATABASE_PATH)

    try:
        cursor = connection.cursor()

        cursor.execute(
            "INSERT INTO roles (role_name, description) VALUES (?, ?)",
            (role_name, description)
        )

        connection.commit()
        return True

    except sqlite3.IntegrityError:
        return False

    finally:
        connection.close()


def grant_permission(role_name, app_name):

    connection = sqlite3.connect(DATABASE_PATH)

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT role_id FROM roles
            WHERE role_name = ?
        """, (role_name,))

        role = cursor.fetchone()

        cursor.execute("""
            SELECT app_id FROM applications
            WHERE app_name = ?
        """, (app_name,))

        app = cursor.fetchone()

        if role is None or app is None:
            return False

        cursor.execute("""
            INSERT INTO role_permissions
            (role_id, app_id, can_access)
            VALUES (?, ?, 1)
            ON CONFLICT(role_id, app_id)
            DO UPDATE SET can_access = 1
        """, (role[0], app[0]))

        connection.commit()
        return True

    finally:
        connection.close()


def revoke_permission(role_name, app_name):

    connection = sqlite3.connect(DATABASE_PATH)

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT role_id FROM roles
            WHERE role_name = ?
        """, (role_name,))

        role = cursor.fetchone()

        cursor.execute("""
            SELECT app_id FROM applications
            WHERE app_name = ?
        """, (app_name,))

        app = cursor.fetchone()

        if role is None or app is None:
            return False

        cursor.execute("""
            UPDATE role_permissions
            SET can_access = 0
            WHERE role_id = ? AND app_id = ?
        """, (role[0], app[0]))

        connection.commit()

        return cursor.rowcount > 0

    finally:
        connection.close()


def get_user_application_permissions(username):

    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                applications.app_name,
                user_application_permissions.permission_status,
                user_application_permissions.source,
                user_application_permissions.updated_by,
                user_application_permissions.reason,
                user_application_permissions.updated_at
            FROM user_application_permissions
            JOIN users
                ON user_application_permissions.user_id = users.id
            JOIN applications
                ON user_application_permissions.app_id = applications.app_id
            WHERE users.username = ?
            ORDER BY applications.app_name
        """, (username,))

        return [dict(row) for row in cursor.fetchall()]

    finally:
        connection.close()


def set_user_application_permission(
    username,
    app_name,
    permission_status,
    admin_username,
    reason=None,
    source="ADMIN"
):

    if permission_status not in ("GRANTED", "REVOKED"):
        return False

    connection = sqlite3.connect(DATABASE_PATH)

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT id FROM users
            WHERE username = ?
        """, (username,))

        user = cursor.fetchone()

        cursor.execute("""
            SELECT app_id FROM applications
            WHERE app_name = ?
        """, (app_name,))

        application = cursor.fetchone()

        if user is None or application is None:
            return False

        cursor.execute("""
            INSERT INTO user_application_permissions (
                user_id,
                app_id,
                permission_status,
                source,
                updated_by,
                reason
            )
            VALUES (?, ?, ?, ?, ?, ?)

            ON CONFLICT(user_id, app_id)
            DO UPDATE SET
                permission_status = excluded.permission_status,
                source = excluded.source,
                updated_by = excluded.updated_by,
                reason = excluded.reason,
                updated_at = CURRENT_TIMESTAMP
        """, (
            user[0],
            application[0],
            permission_status,
            source,
            admin_username,
            reason
        ))

        connection.commit()
        return True

    finally:
        connection.close()


def check_user_application_permission(
    username,
    role_name,
    app_name
):

    connection = sqlite3.connect(DATABASE_PATH)

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT user_application_permissions.permission_status
            FROM user_application_permissions
            JOIN users
                ON user_application_permissions.user_id = users.id
            JOIN applications
                ON user_application_permissions.app_id = applications.app_id
            WHERE users.username = ?
            AND applications.app_name = ?
        """, (username, app_name))

        individual_permission = cursor.fetchone()

        # Individual REVOKED overrides role permission.
        if individual_permission is not None:
            if individual_permission[0] == "REVOKED":
                return False

            if individual_permission[0] == "GRANTED":
                return True

        # No individual override: use existing RBAC.
        return check_application_permission(role_name, app_name)

    finally:
        connection.close()




def get_all_applications():

    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT app_id, app_name, description
            FROM applications
            ORDER BY app_id
        """)

        applications = cursor.fetchall()

        return [dict(app) for app in applications]

    finally:
        connection.close()


def create_application(app_name, description):

    connection = sqlite3.connect(DATABASE_PATH)

    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            INSERT INTO applications (app_name, description)
            VALUES (?, ?)
            """,
            (app_name, description)
        )

        connection.commit()
        return True

    except sqlite3.IntegrityError:
        return False

    finally:
        connection.close()


def get_role_permissions(role_name):

    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                r.role_name,
                a.app_name,
                rp.can_access
            FROM roles r
            LEFT JOIN role_permissions rp
                ON r.role_id = rp.role_id
            LEFT JOIN applications a
                ON rp.app_id = a.app_id
            WHERE r.role_name = ?
        """, (role_name,))

        permissions = cursor.fetchall()

        if not permissions:
            return None

        return [dict(permission) for permission in permissions]

    finally:
        connection.close()


def rename_user(old_username, new_username):

    connection = sqlite3.connect(DATABASE_PATH)

    try:
        cursor = connection.cursor()

        cursor.execute("""
            UPDATE users
            SET username = ?
            WHERE username = ?
        """, (new_username, old_username))

        connection.commit()

        return cursor.rowcount > 0

    except sqlite3.IntegrityError:
        return False

    finally:
        connection.close()
        
        
# settings function
def get_system_settings():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT setting_key, setting_value
            FROM system_settings
        """)

        rows = cursor.fetchall()

        return {
            row["setting_key"]: json.loads(row["setting_value"])
            for row in rows
        }

    finally:
        connection.close()


def update_system_settings(settings):
    connection = sqlite3.connect(DATABASE_PATH)

    try:
        cursor = connection.cursor()

        for key, value in settings.items():
            cursor.execute("""
                INSERT INTO system_settings (
                    setting_key,
                    setting_value,
                    updated_at
                )
                VALUES (?, ?, CURRENT_TIMESTAMP)

                ON CONFLICT(setting_key)
                DO UPDATE SET
                    setting_value = excluded.setting_value,
                    updated_at = CURRENT_TIMESTAMP
            """, (key, json.dumps(value)))

        connection.commit()
        return True

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()





def save_network_flow_log(
    src_ip,
    dst_ip,
    src_port,
    dst_port,
    protocol,
    flow_duration,
    prediction,
    attack_probability,
    ml_risk
):
    connection = sqlite3.connect(DATABASE_PATH)

    try:
        cursor = connection.cursor()

        cursor.execute("""
            INSERT INTO network_flow_logs (
                src_ip,
                dst_ip,
                src_port,
                dst_port,
                protocol,
                flow_duration,
                prediction,
                attack_probability,
                ml_risk
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            src_ip,
            dst_ip,
            src_port,
            dst_port,
            protocol,
            flow_duration,
            prediction,
            attack_probability,
            ml_risk
        ))

        connection.commit()

    finally:
        connection.close()


def get_network_flow_logs():

    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT *
            FROM network_flow_logs
            ORDER BY id DESC
        """)

        logs = cursor.fetchall()

        return [dict(log) for log in logs]

    finally:
        connection.close()


def create_password_reset_request(username, email, reason):

    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT id, email, account_status, email_verified
            FROM users
            WHERE username = ?
        """, (username,))

        user = cursor.fetchone()

        if (
            not user
            or not user["email"]
            or user["email"].strip().lower() != email.strip().lower()
            or user["account_status"] != "ACTIVE"
            or user["email_verified"] != 1
        ):
            return {"success": False, "message": "Unable to submit request."}

        cursor.execute("""
            SELECT id
            FROM password_reset_requests
            WHERE user_id = ? AND status = 'PENDING'
        """, (user["id"],))

        if cursor.fetchone():
            return {
                "success": True,
                "message": "A password reset request is already pending."
            }

        cursor.execute("""
            INSERT INTO password_reset_requests (
                user_id, submitted_email, reason, status
            )
            VALUES (?, ?, ?, 'PENDING')
        """, (user["id"], user["email"], reason.strip()))

        connection.commit()

        return {
            "success": True,
            "message": "Password reset request submitted successfully."
        }

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()

def get_pending_password_reset_requests():

    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                pr.id,
                u.username,
                pr.submitted_email,
                pr.reason,
                pr.status,
                pr.requested_at
            FROM password_reset_requests pr
            JOIN users u ON pr.user_id = u.id
            WHERE pr.status = 'PENDING'
            ORDER BY pr.requested_at ASC
        """)

        requests = cursor.fetchall()

        return [dict(request) for request in requests]

    finally:
        connection.close()

def get_approved_password_reset_requests():

    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                pr.id,
                u.username,
                pr.submitted_email,
                pr.reason,
                pr.status,
                pr.requested_at,
                pr.reviewed_at
            FROM password_reset_requests pr
            JOIN users u ON pr.user_id = u.id
            WHERE pr.status = 'APPROVED'
              AND pr.completed_at IS NULL
            ORDER BY pr.reviewed_at DESC
        """)

        requests = cursor.fetchall()

        return [dict(request) for request in requests]

    finally:
        connection.close()

def approve_password_reset_request(request_id, admin_id, admin_note=None):

    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT id
            FROM password_reset_requests
            WHERE id = ? AND status = 'PENDING'
        """, (request_id,))

        request = cursor.fetchone()

        if not request:
            return {
                "success": False,
                "message": "Pending request not found."
            }

        cursor.execute("""
            UPDATE password_reset_requests
            SET
                status = 'APPROVED',
                reviewed_by = ?,
                reviewed_at = CURRENT_TIMESTAMP,
                admin_note = ?
            WHERE id = ? AND status = 'PENDING'
        """, (admin_id, admin_note, request_id))

        if cursor.rowcount != 1:
            return {
                "success": False,
                "message": "Request could not be approved."
            }

        connection.commit()

        return {
            "success": True,
            "message": "Password reset request approved."
        }

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def reject_password_reset_request(request_id, admin_id, admin_note=None):

    connection = sqlite3.connect(DATABASE_PATH)

    try:
        cursor = connection.cursor()

        cursor.execute("""
            UPDATE password_reset_requests
            SET
                status = 'REJECTED',
                reviewed_by = ?,
                reviewed_at = CURRENT_TIMESTAMP,
                admin_note = ?
            WHERE id = ? AND status = 'PENDING'
        """, (admin_id, admin_note, request_id))

        if cursor.rowcount != 1:
            return {
                "success": False,
                "message": "Pending request not found."
            }

        connection.commit()

        return {
            "success": True,
            "message": "Password reset request rejected."
        }

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()

def create_password_reset_tokens_table():

    connection = sqlite3.connect(DATABASE_PATH)

    try:
        cursor = connection.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS password_reset_tokens (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                request_id INTEGER NOT NULL,
                token_hash TEXT NOT NULL UNIQUE,
                expires_at TEXT NOT NULL,
                used INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (user_id) REFERENCES users(id),
                FOREIGN KEY (request_id)
                    REFERENCES password_reset_requests(id)
            )
        """)

        connection.commit()

    finally:
        connection.close()



def generate_password_reset_token(request_id):

    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                pr.id AS request_id,
                pr.user_id,
                pr.status,
                u.username,
                u.email
            FROM password_reset_requests pr
            JOIN users u ON pr.user_id = u.id
            WHERE pr.id = ?
        """, (request_id,))

        request = cursor.fetchone()

        if not request or request["status"] != "APPROVED":
            return {
                "success": False,
                "message": "Approved password reset request not found."
            }

        if not request["email"]:
            return {
                "success": False,
                "message": "Registered email not found."
            }

        # Generate a secure random token
        token = secrets.token_urlsafe(32)

        # Store only the SHA-256 hash
        token_hash = hashlib.sha256(
            token.encode("utf-8")
        ).hexdigest()

        # Token expires after 15 minutes
        expires_at = (
            datetime.now(timezone.utc) + timedelta(minutes=15)
        ).isoformat()

        # Invalidate previous unused tokens for this request
        cursor.execute("""
            UPDATE password_reset_tokens
            SET used = 1
            WHERE request_id = ? AND used = 0
        """, (request_id,))

        cursor.execute("""
            INSERT INTO password_reset_tokens (
                user_id,
                request_id,
                token_hash,
                expires_at
            )
            VALUES (?, ?, ?, ?)
        """, (
            request["user_id"],
            request_id,
            token_hash,
            expires_at
        ))

        connection.commit()

        return {
            "success": True,
            "token": token,
            "username": request["username"],
            "email": request["email"]
        }

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def complete_password_reset(token, new_password_hash):

    token_hash = hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()

    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row

    try:
        cursor = connection.cursor()

        # Prevent two requests from using the same token simultaneously
        cursor.execute("BEGIN IMMEDIATE")

        # Find the reset token and related request
        cursor.execute("""
            SELECT
                t.id AS token_id,
                t.user_id,
                t.expires_at,
                t.used,
                pr.status,
                pr.completed_at
            FROM password_reset_tokens t
            JOIN password_reset_requests pr
                ON t.request_id = pr.id
            WHERE t.token_hash = ?
        """, (token_hash,))

        reset_data = cursor.fetchone()

        if not reset_data:
            connection.rollback()
            return {
                "success": False,
                "message": "Invalid password reset link."
            }

        if reset_data["used"] == 1:
            connection.rollback()
            return {
                "success": False,
                "message": "This password reset link has already been used."
            }

        if reset_data["status"] != "APPROVED":
            connection.rollback()
            return {
                "success": False,
                "message": "Password reset request is not approved."
            }

        if reset_data["completed_at"] is not None:
            connection.rollback()
            return {
                "success": False,
                "message": "Password reset is already completed."
            }

        # Check token expiry
        expiry_time = datetime.fromisoformat(
            reset_data["expires_at"]
        )

        if expiry_time.tzinfo is None:
            expiry_time = expiry_time.replace(
                tzinfo=timezone.utc
            )

        if expiry_time <= datetime.now(timezone.utc):
            connection.rollback()
            return {
                "success": False,
                "message": "Password reset link has expired."
            }

        # Mark token as used
        cursor.execute("""
            UPDATE password_reset_tokens
            SET used = 1
            WHERE id = ? AND used = 0
        """, (reset_data["token_id"],))

        if cursor.rowcount != 1:
            connection.rollback()
            return {
                "success": False,
                "message": "Invalid or already used password reset link."
            }

        # Update employee password
        cursor.execute("""
            UPDATE users
            SET password_hash = ?
            WHERE id = ?
        """, (
            new_password_hash,
            reset_data["user_id"]
        ))

        if cursor.rowcount != 1:
            connection.rollback()
            return {
                "success": False,
                "message": "User account not found."
            }

        # Mark password reset request as completed
        completed_at = datetime.now(timezone.utc).isoformat()

        cursor.execute("""
            UPDATE password_reset_requests
            SET completed_at = ?
            WHERE id = (
                SELECT request_id
                FROM password_reset_tokens
                WHERE id = ?
            )
        """, (
            completed_at,
            reset_data["token_id"]
        ))

        connection.commit()

        return {
            "success": True,
            "message": "Password reset successfully."
        }

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def invalidate_password_reset_token(request_id):
    connection = sqlite3.connect(DATABASE_PATH)

    try:
        cursor = connection.cursor()

        cursor.execute("""
            UPDATE password_reset_tokens
            SET used = 1
            WHERE request_id = ? AND used = 0
        """, (request_id,))

        connection.commit()

        return True

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()
