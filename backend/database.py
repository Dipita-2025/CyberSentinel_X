
import secrets
import hashlib
import json
import sqlite3

from datetime import datetime, timedelta, timezone
from pathlib import Path


# =========================================================
# DATABASE LOCATION
# =========================================================

DATABASE_PATH = (
    Path(__file__).parent
    / "logs"
    / "access_logs.db"
)


# =========================================================
# DATABASE CONNECTION
# =========================================================

def get_connection(row_factory=False):

    DATABASE_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    connection = sqlite3.connect(
        DATABASE_PATH,
        timeout=30
    )

    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA busy_timeout = 30000")

    if row_factory:
        connection.row_factory = sqlite3.Row

    return connection


def get_current_timestamp():
    return datetime.now(timezone.utc).isoformat()


# =========================================================
# DATABASE INITIALIZATION
# =========================================================

def create_database():

    connection = get_connection()

    try:
        cursor = connection.cursor()

        # Remove obsolete continuous network-capture storage.
        cursor.execute("""
            DROP TABLE IF EXISTS network_flow_logs
        """)

        cursor.execute("""
            DROP TABLE IF EXISTS ip_reputation_assessments
        """)

        # Login history.
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS login_attempt_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL,
                success INTEGER NOT NULL CHECK (success IN (0, 1)),
                ip_address TEXT,
                failure_reason TEXT,
                created_at TEXT NOT NULL
            )
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_login_history_username_time
            ON login_attempt_history(username, created_at)
        """)

        # Login lockout state.
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS login_attempt_state (
                username TEXT PRIMARY KEY,
                failed_attempts INTEGER NOT NULL DEFAULT 0,
                locked_until TEXT,
                last_failed_login TEXT
            )
        """)

        # Access logs.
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
                ip_address TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Migrate older access_logs tables.
        cursor.execute("PRAGMA table_info(access_logs)")

        access_columns = {
            column[1]
            for column in cursor.fetchall()
        }

        access_migrations = {
            "device": "TEXT",
            "user_trust": "REAL",
            "device_trust": "REAL",
            "ip_reputation": "REAL",
            "ml_risk": "REAL",
            "attack_probability": "REAL",
            "prediction": "TEXT",
            "trust_score": "REAL",
            "decision": "TEXT",
            "ip_address": "TEXT",
            "created_at": "TIMESTAMP DEFAULT CURRENT_TIMESTAMP"
        }

        for column_name, column_type in access_migrations.items():

            if column_name not in access_columns:

                cursor.execute(f"""
                    ALTER TABLE access_logs
                    ADD COLUMN {column_name} {column_type}
                """)

        # User access contexts.
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS user_access_contexts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL,
                context_key TEXT NOT NULL,
                browser TEXT NOT NULL,
                platform TEXT NOT NULL,
                user_agent TEXT NOT NULL,
                language TEXT NOT NULL,
                last_ip_address TEXT,
                previous_ip_address TEXT,
                last_ip_changed_at TEXT,
                ml_risk REAL,
                assessed_at TEXT,
                expires_at TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                UNIQUE(username, context_key)
            )
        """)

        cursor.execute("""
            PRAGMA table_info(user_access_contexts)
        """)

        context_columns = {
            column[1]
            for column in cursor.fetchall()
        }

        required_context_columns = [
            "id",
            "username",
            "context_key",
            "browser",
            "platform",
            "user_agent",
            "language",
            "last_ip_address",
            "previous_ip_address",
            "last_ip_changed_at",
            "ml_risk",
            "assessed_at",
            "expires_at",
            "created_at",
            "updated_at"
        ]

        if set(context_columns) != set(required_context_columns):

            cursor.execute("""
                CREATE TABLE user_access_contexts_new (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT NOT NULL,
                    context_key TEXT NOT NULL,
                    browser TEXT NOT NULL DEFAULT '',
                    platform TEXT NOT NULL DEFAULT '',
                    user_agent TEXT NOT NULL DEFAULT '',
                    language TEXT NOT NULL DEFAULT '',
                    last_ip_address TEXT,
                    previous_ip_address TEXT,
                    last_ip_changed_at TEXT,
                    ml_risk REAL,
                    assessed_at TEXT,
                    expires_at TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    UNIQUE(username, context_key)
                )
            """)

            defaults = {
                "username": "''",
                "context_key": "''",
                "browser": "''",
                "platform": "''",
                "user_agent": "''",
                "language": "''",
                "last_ip_address": "NULL",
                "previous_ip_address": "NULL",
                "last_ip_changed_at": "NULL",
                "ml_risk": "NULL",
                "assessed_at": "NULL",
                "expires_at": "NULL",
                "created_at": "CURRENT_TIMESTAMP",
                "updated_at": "CURRENT_TIMESTAMP"
            }

            select_expressions = []

            for column_name in required_context_columns:

                if column_name == "id":
                    if column_name in context_columns:
                        select_expressions.append("id")
                    else:
                        select_expressions.append("NULL")

                elif column_name in context_columns:
                    select_expressions.append(column_name)

                else:
                    select_expressions.append(
                        defaults[column_name]
                    )

            # Preserve valid existing records.
            if "username" in context_columns and "context_key" in context_columns:

                cursor.execute(f"""
                    INSERT OR IGNORE INTO user_access_contexts_new (
                        {", ".join(required_context_columns)}
                    )
                    SELECT
                        {", ".join(select_expressions)}
                    FROM user_access_contexts
                    WHERE username IS NOT NULL
                      AND context_key IS NOT NULL
                      AND username != ''
                      AND context_key != ''
                """)

            cursor.execute("""
                DROP TABLE user_access_contexts
            """)

            cursor.execute("""
                ALTER TABLE user_access_contexts_new
                RENAME TO user_access_contexts
            """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_user_access_contexts_username
            ON user_access_contexts(username)
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_user_access_contexts_ip
            ON user_access_contexts(last_ip_address)
        """)

        # Registered endpoint agents.
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS agent_devices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                device_id TEXT UNIQUE NOT NULL,
                token_hash TEXT NOT NULL,
                is_active INTEGER NOT NULL DEFAULT 1
                    CHECK (is_active IN (0, 1)),
                created_at TEXT NOT NULL,
                last_connected_at TEXT
            )
        """)

        # User-device associations.
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS device_user_associations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL,
                device_id TEXT NOT NULL,
                associated_by TEXT NOT NULL,
                associated_at TEXT NOT NULL,
                UNIQUE(username, device_id)
            )
        """)

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# =========================================================
# ACCESS LOG FUNCTIONS
# =========================================================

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
    decision,
    ip_address=None
):

    connection = get_connection()

    try:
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
                decision,
                ip_address
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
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
            ip_address
        ))

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def get_user_access_logs(username):

    connection = get_connection(row_factory=True)

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT *
            FROM access_logs
            WHERE username = ?
            ORDER BY id DESC
        """, (username,))

        return [
            dict(log)
            for log in cursor.fetchall()
        ]

    finally:
        connection.close()


def get_access_logs():

    connection = get_connection(row_factory=True)

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT *
            FROM access_logs
            ORDER BY id DESC
        """)

        return [
            dict(log)
            for log in cursor.fetchall()
        ]

    finally:
        connection.close()


def delete_expired_access_logs(retention_days: int):

    if (
        isinstance(retention_days, bool)
        or not isinstance(retention_days, int)
        or retention_days < 0
    ):
        raise ValueError("Invalid log retention period.")

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            DELETE FROM access_logs
            WHERE created_at < datetime('now', ?)
        """, (f"-{retention_days} days",))

        deleted_count = cursor.rowcount

        connection.commit()

        return deleted_count

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# =========================================================
# USER TABLE
# =========================================================

def create_users_table():

    connection = get_connection()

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
            column[1]
            for column in cursor.fetchall()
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

        cursor.execute("""
            UPDATE users
            SET account_status = 'ACTIVE'
            WHERE account_status IS NULL
        """)

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# =========================================================
# ACCOUNT ACTIVATION
# =========================================================

def create_activation_tokens_table():

    connection = get_connection()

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

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def generate_activation_token(user_id):

    token = secrets.token_urlsafe(32)

    token_hash = hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()

    expires_at = (
        datetime.now(timezone.utc) + timedelta(hours=24)
    ).isoformat()

    connection = get_connection()

    try:
        cursor = connection.cursor()

        current_time = get_current_timestamp()

        cursor.execute("""
            UPDATE account_activation_tokens
            SET used_at = ?
            WHERE user_id = ?
              AND used_at IS NULL
        """, (current_time, user_id))

        cursor.execute("""
            INSERT INTO account_activation_tokens (
                user_id,
                token_hash,
                expires_at
            )
            VALUES (?, ?, ?)
        """, (user_id, token_hash, expires_at))

        connection.commit()

        return token

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def validate_activation_token(token):

    token_hash = hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()

    connection = get_connection(row_factory=True)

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

        if expiry.tzinfo is None:
            expiry = expiry.replace(tzinfo=timezone.utc)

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
        token.encode("utf-8")
    ).hexdigest()

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("BEGIN IMMEDIATE")

        cursor.execute("""
            SELECT id, user_id, expires_at
            FROM account_activation_tokens
            WHERE token_hash = ?
              AND used_at IS NULL
        """, (token_hash,))

        record = cursor.fetchone()

        if record is None:
            connection.rollback()
            return "invalid_token"

        token_id, user_id, expires_at = record

        expiry = datetime.fromisoformat(expires_at)

        if expiry.tzinfo is None:
            expiry = expiry.replace(tzinfo=timezone.utc)

        if expiry <= datetime.now(timezone.utc):
            connection.rollback()
            return "expired_token"

        cursor.execute("""
            SELECT account_status
            FROM users
            WHERE id = ?
        """, (user_id,))

        user = cursor.fetchone()

        if user is None or user[0] != "PENDING_ACTIVATION":
            connection.rollback()
            return "account_not_pending"

        current_time = get_current_timestamp()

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


# =========================================================
# LOGIN ATTEMPT STATE
# =========================================================

def get_login_status(username):

    connection = get_connection(row_factory=True)

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                COALESCE(s.failed_attempts, 0) AS failed_attempts,
                s.locked_until
            FROM users u
            LEFT JOIN login_attempt_state s
                ON u.username = s.username
            WHERE u.username = ?
        """, (username,))

        result = cursor.fetchone()

        return dict(result) if result else None

    finally:
        connection.close()


def record_failed_login(username, max_attempts):

    if (
        isinstance(max_attempts, bool)
        or not isinstance(max_attempts, int)
        or max_attempts < 1
    ):
        raise ValueError("Invalid maximum login attempts.")

    connection = get_connection()

    try:
        cursor = connection.cursor()

        current_time = get_current_timestamp()

        cursor.execute("""
            INSERT INTO login_attempt_state (
                username,
                failed_attempts,
                last_failed_login
            )
            VALUES (?, 1, ?)

            ON CONFLICT(username)
            DO UPDATE SET
                failed_attempts =
                    login_attempt_state.failed_attempts + 1,
                last_failed_login = excluded.last_failed_login
        """, (username, current_time))

        cursor.execute("""
            SELECT failed_attempts
            FROM login_attempt_state
            WHERE username = ?
        """, (username,))

        result = cursor.fetchone()

        if result and result[0] >= max_attempts:

            locked_until = (
                datetime.now(timezone.utc)
                + timedelta(minutes=15)
            ).isoformat()

            cursor.execute("""
                UPDATE login_attempt_state
                SET locked_until = ?
                WHERE username = ?
            """, (locked_until, username))

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def reset_login_attempts(username):

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            INSERT INTO login_attempt_state (
                username,
                failed_attempts,
                locked_until,
                last_failed_login
            )
            VALUES (?, 0, NULL, NULL)

            ON CONFLICT(username)
            DO UPDATE SET
                failed_attempts = 0,
                locked_until = NULL,
                last_failed_login = NULL
        """, (username,))

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# =========================================================
# USER MANAGEMENT
# =========================================================

def create_user(username, password_hash, role="user"):

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT role_id
            FROM roles
            WHERE role_name = ?
        """, (role,))

        if cursor.fetchone() is None:
            return False

        cursor.execute("""
            INSERT INTO users (
                username,
                password_hash,
                role
            )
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

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT role_id
            FROM roles
            WHERE role_name = ?
        """, (role,))

        if cursor.fetchone() is None:
            return None

        cursor.execute("""
            SELECT id
            FROM users
            WHERE username = ?
               OR LOWER(email) = LOWER(?)
        """, (username, email))

        if cursor.fetchone() is not None:
            return None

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
        connection.rollback()
        return None

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def get_user_by_username(username):

    connection = get_connection(row_factory=True)

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT *
            FROM users
            WHERE username = ?
        """, (username,))

        user = cursor.fetchone()

        return dict(user) if user else None

    finally:
        connection.close()


# =========================================================
# RBAC TABLES
# =========================================================

def create_rbac_tables():

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS roles (
                role_id INTEGER PRIMARY KEY AUTOINCREMENT,
                role_name TEXT UNIQUE NOT NULL,
                description TEXT
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS applications (
                app_id INTEGER PRIMARY KEY AUTOINCREMENT,
                app_name TEXT UNIQUE NOT NULL,
                description TEXT
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS role_permissions (
                permission_id INTEGER PRIMARY KEY AUTOINCREMENT,
                role_id INTEGER NOT NULL,
                app_id INTEGER NOT NULL,
                can_access INTEGER NOT NULL DEFAULT 0,

                FOREIGN KEY (role_id)
                    REFERENCES roles(role_id),

                FOREIGN KEY (app_id)
                    REFERENCES applications(app_id),

                UNIQUE(role_id, app_id),

                CHECK (can_access IN (0, 1))
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS endpoint_device_assessments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                device_id TEXT NOT NULL,
                device_version INTEGER NOT NULL,
                security_posture_json TEXT NOT NULL,
                device_trust REAL,
                assessment_status TEXT NOT NULL
                    CHECK (
                        assessment_status IN (
                            'available',
                            'unavailable'
                        )
                    ),
                assessment_reason TEXT,
                assessed_at TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                received_at TEXT NOT NULL,

                UNIQUE(device_id, device_version),

                FOREIGN KEY (device_id)
                    REFERENCES agent_devices(device_id)
            )
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS
            idx_endpoint_assessments_device_version
            ON endpoint_device_assessments(
                device_id,
                device_version DESC
            )
        """)

        connection.commit()

        print("RBAC tables created successfully!")

    except Exception:
        connection.rollback()
        raise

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

    connection = get_connection()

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
            INSERT OR IGNORE INTO roles (
                role_name,
                description
            )
            VALUES (?, ?)
        """, roles)

        connection.commit()

        print("Initial roles added successfully!")

    finally:
        connection.close()


def seed_initial_applications():

    connection = get_connection()

    try:
        cursor = connection.cursor()

        applications = [
            ("Source Code Management", "Manage development code"),
            ("Database Management", "Access permitted databases"),
            ("Employee Management", "Manage employee information"),
            (
                "Security Analytics Dashboard",
                "Monitor threats and security events"
            )
        ]

        cursor.executemany("""
            INSERT OR IGNORE INTO applications (
                app_name,
                description
            )
            VALUES (?, ?)
        """, applications)

        connection.commit()

        print("Initial applications added successfully!")

    finally:
        connection.close()


def seed_initial_permissions():

    connection = get_connection()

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

            cursor.execute("""
                SELECT role_id
                FROM roles
                WHERE role_name = ?
            """, (role_name,))

            role = cursor.fetchone()

            cursor.execute("""
                SELECT app_id
                FROM applications
                WHERE app_name = ?
            """, (app_name,))

            application = cursor.fetchone()

            if role and application:

                cursor.execute("""
                    INSERT OR IGNORE INTO role_permissions (
                        role_id,
                        app_id,
                        can_access
                    )
                    VALUES (?, ?, ?)
                """, (role[0], application[0], can_access))

        connection.commit()

    finally:
        connection.close()


def check_application_permission(role_name, app_name):

    connection = get_connection()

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

        return result is not None and result[0] == 1

    finally:
        connection.close()


# =========================================================
# SETTINGS
# =========================================================

def create_settings_table():

    connection = get_connection()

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


def get_system_settings():

    connection = get_connection(row_factory=True)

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

    connection = get_connection()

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


# =========================================================
# ROLE AND APPLICATION MANAGEMENT
# =========================================================

def get_all_roles():

    connection = get_connection(row_factory=True)

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT role_id, role_name, description
            FROM roles
            ORDER BY role_id
        """)

        return [
            dict(role)
            for role in cursor.fetchall()
        ]

    finally:
        connection.close()


def get_all_users():

    connection = get_connection(row_factory=True)

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT id, username, role, created_at
            FROM users
            ORDER BY id
        """)

        return [
            dict(user)
            for user in cursor.fetchall()
        ]

    finally:
        connection.close()


def update_user_role(username, role_name):

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT role_id
            FROM roles
            WHERE role_name = ?
        """, (role_name,))

        if cursor.fetchone() is None:
            return "role_not_found"

        cursor.execute("""
            SELECT role
            FROM users
            WHERE username = ?
        """, (username,))

        user = cursor.fetchone()

        if user is None:
            return "user_not_found"

        current_role = user[0]

        if current_role == "admin" and role_name != "admin":

            cursor.execute("""
                SELECT COUNT(*)
                FROM users
                WHERE role = 'admin'
            """)

            admin_count = cursor.fetchone()[0]

            if admin_count <= 1:
                return "last_admin"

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

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            INSERT INTO roles (
                role_name,
                description
            )
            VALUES (?, ?)
        """, (role_name, description))

        connection.commit()

        return True

    except sqlite3.IntegrityError:
        return False

    finally:
        connection.close()


def grant_permission(role_name, app_name):

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT role_id
            FROM roles
            WHERE role_name = ?
        """, (role_name,))

        role = cursor.fetchone()

        cursor.execute("""
            SELECT app_id
            FROM applications
            WHERE app_name = ?
        """, (app_name,))

        app = cursor.fetchone()

        if role is None or app is None:
            return False

        cursor.execute("""
            INSERT INTO role_permissions (
                role_id,
                app_id,
                can_access
            )
            VALUES (?, ?, 1)

            ON CONFLICT(role_id, app_id)
            DO UPDATE SET can_access = 1
        """, (role[0], app[0]))

        connection.commit()

        return True

    finally:
        connection.close()


def revoke_permission(role_name, app_name):

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT role_id
            FROM roles
            WHERE role_name = ?
        """, (role_name,))

        role = cursor.fetchone()

        cursor.execute("""
            SELECT app_id
            FROM applications
            WHERE app_name = ?
        """, (app_name,))

        app = cursor.fetchone()

        if role is None or app is None:
            return False

        cursor.execute("""
            UPDATE role_permissions
            SET can_access = 0
            WHERE role_id = ?
              AND app_id = ?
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

    connection = get_connection(row_factory=True)

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT app_id, app_name, description
            FROM applications
            ORDER BY app_id
        """)

        return [
            dict(app)
            for app in cursor.fetchall()
        ]

    finally:
        connection.close()


def create_application(app_name, description):

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            INSERT INTO applications (
                app_name,
                description
            )
            VALUES (?, ?)
        """, (app_name, description))

        connection.commit()

        return True

    except sqlite3.IntegrityError:
        return False

    finally:
        connection.close()


def get_role_permissions(role_name):

    connection = get_connection(row_factory=True)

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

        return [
            dict(permission)
            for permission in permissions
        ]

    finally:
        connection.close()


def rename_user(old_username, new_username):

    connection = get_connection()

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


# =========================================================
# USER ACCESS CONTEXT FUNCTIONS
# =========================================================

def get_user_access_context(username, context_key):

    connection = get_connection(row_factory=True)

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT *
            FROM user_access_contexts
            WHERE username = ?
              AND context_key = ?
        """, (username, context_key))

        result = cursor.fetchone()

        return dict(result) if result else None

    finally:
        connection.close()


def get_user_access_contexts(username):

    connection = get_connection(row_factory=True)

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT *
            FROM user_access_contexts
            WHERE username = ?
            ORDER BY updated_at DESC
        """, (username,))

        return [
            dict(row)
            for row in cursor.fetchall()
        ]

    finally:
        connection.close()


def save_user_access_context(
    username,
    context_key,
    browser,
    platform,
    user_agent,
    language,
    ip_address=None,
    ml_risk=None,
    assessed_at=None,
    expires_at=None
):

    if not username or not context_key:
        raise ValueError(
            "Username and context key are required."
        )

    if (
        ml_risk is not None
        and (
            isinstance(ml_risk, bool)
            or not isinstance(ml_risk, (int, float))
            or not 0 <= ml_risk <= 100
        )
    ):
        raise ValueError("Invalid ML risk value.")

    now = get_current_timestamp()

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            INSERT INTO user_access_contexts (
                username,
                context_key,
                browser,
                platform,
                user_agent,
                language,
                last_ip_address,
                ml_risk,
                assessed_at,
                expires_at,
                created_at,
                updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)

            ON CONFLICT(username, context_key)
            DO UPDATE SET
                browser = excluded.browser,
                platform = excluded.platform,
                user_agent = excluded.user_agent,
                language = excluded.language,

                previous_ip_address = CASE
                    WHEN user_access_contexts.last_ip_address
                         IS NOT excluded.last_ip_address
                    THEN user_access_contexts.last_ip_address
                    ELSE user_access_contexts.previous_ip_address
                END,

                last_ip_changed_at = CASE
                    WHEN user_access_contexts.last_ip_address
                         IS NOT excluded.last_ip_address
                    THEN excluded.updated_at
                    ELSE user_access_contexts.last_ip_changed_at
                END,

                last_ip_address = excluded.last_ip_address,
                ml_risk = excluded.ml_risk,
                assessed_at = excluded.assessed_at,
                expires_at = excluded.expires_at,
                updated_at = excluded.updated_at

        """, (
            username,
            context_key,
            browser,
            platform,
            user_agent,
            language,
            ip_address,
            ml_risk,
            assessed_at,
            expires_at,
            now,
            now
        ))

        connection.commit()

        return True

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def update_user_access_context_ip(
    username,
    context_key,
    ip_address
):

    now = get_current_timestamp()

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            UPDATE user_access_contexts
            SET
                previous_ip_address = CASE
                    WHEN last_ip_address IS NOT ?
                    THEN last_ip_address
                    ELSE previous_ip_address
                END,

                last_ip_changed_at = CASE
                    WHEN last_ip_address IS NOT ?
                    THEN ?
                    ELSE last_ip_changed_at
                END,

                last_ip_address = ?,
                updated_at = ?

            WHERE username = ?
              AND context_key = ?
        """, (
            ip_address,
            ip_address,
            now,
            ip_address,
            now,
            username,
            context_key
        ))

        connection.commit()

        return cursor.rowcount > 0

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def delete_user_access_context(username, context_key):

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            DELETE FROM user_access_contexts
            WHERE username = ?
              AND context_key = ?
        """, (username, context_key))

        connection.commit()

        return cursor.rowcount > 0

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# =========================================================
# USER-DEVICE ASSOCIATION
# =========================================================

def is_device_associated_with_user(username, device_id):

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT 1
            FROM device_user_associations
            WHERE username = ?
              AND device_id = ?
            LIMIT 1
        """, (username, device_id))

        return cursor.fetchone() is not None

    finally:
        connection.close()


def get_active_agent_for_user(username: str):

    connection = get_connection(row_factory=True)

    try:
        agent = connection.execute("""
            SELECT
                ad.device_id,
                ad.is_active,
                ad.last_connected_at
            FROM device_user_associations AS dua
            INNER JOIN agent_devices AS ad
                ON dua.device_id = ad.device_id
            WHERE dua.username = ?
              AND ad.is_active = 1
            ORDER BY
                CASE
                    WHEN ad.last_connected_at IS NULL THEN 1
                    ELSE 0
                END,
                ad.last_connected_at DESC
            LIMIT 1
        """, (username,)).fetchone()

        return dict(agent) if agent else None

    finally:
        connection.close()


def associate_device_with_user(
    username,
    device_id,
    associated_by
):

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT role
            FROM users
            WHERE username = ?
        """, (associated_by,))

        admin = cursor.fetchone()

        if not admin or admin[0] != "admin":
            raise PermissionError(
                "Only an administrator can associate devices."
            )

        cursor.execute("""
            SELECT 1
            FROM users
            WHERE username = ?
        """, (username,))

        if cursor.fetchone() is None:
            raise ValueError("User does not exist.")

        cursor.execute("""
            SELECT 1
            FROM agent_devices
            WHERE device_id = ?
              AND is_active = 1
        """, (device_id,))

        if cursor.fetchone() is None:
            raise ValueError(
                "Device is not registered or is inactive."
            )

        cursor.execute("""
            INSERT INTO device_user_associations (
                username,
                device_id,
                associated_by,
                associated_at
            )
            VALUES (?, ?, ?, ?)
        """, (
            username,
            device_id,
            associated_by,
            get_current_timestamp()
        ))

        connection.commit()

        return True

    except sqlite3.IntegrityError:
        connection.rollback()

        raise ValueError(
            "This device is already associated with this user."
        )

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# =========================================================
# LOGIN HISTORY FUNCTIONS
# =========================================================

def record_login_attempt_history(
    username,
    success,
    ip_address=None,
    failure_reason=None
):

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            INSERT INTO login_attempt_history (
                username,
                success,
                ip_address,
                failure_reason,
                created_at
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            username,
            1 if success else 0,
            ip_address,
            failure_reason,
            get_current_timestamp()
        ))

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def get_login_attempt_history_stats(username):

    connection = get_connection(row_factory=True)

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                COUNT(*) AS total_attempts,

                SUM(CASE WHEN success = 0
                    THEN 1 ELSE 0 END) AS total_failed_attempts,

                SUM(CASE WHEN success = 1
                    THEN 1 ELSE 0 END) AS total_successful_attempts,

                SUM(CASE
                    WHEN success = 0
                    AND datetime(created_at) >=
                        datetime('now', '-24 hours')
                    THEN 1 ELSE 0
                END) AS failed_attempts_24h,

                SUM(CASE
                    WHEN success = 1
                    AND datetime(created_at) >=
                        datetime('now', '-24 hours')
                    THEN 1 ELSE 0
                END) AS successful_attempts_24h,

                MAX(created_at) AS last_attempt_at

            FROM login_attempt_history
            WHERE username = ?
        """, (username,))

        result = cursor.fetchone()

        return {
            "total_attempts": result["total_attempts"] or 0,
            "total_failed_attempts":
                result["total_failed_attempts"] or 0,
            "total_successful_attempts":
                result["total_successful_attempts"] or 0,
            "failed_attempts_24h":
                result["failed_attempts_24h"] or 0,
            "successful_attempts_24h":
                result["successful_attempts_24h"] or 0,
            "last_attempt_at": result["last_attempt_at"]
        }

    finally:
        connection.close()


def get_user_failed_login_history(username):

    connection = get_connection(row_factory=True)

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                created_at,
                COUNT(*) AS failed_attempts
            FROM login_attempt_history
            WHERE username = ?
              AND success = 0
              AND datetime(created_at) >=
                  datetime('now', '-7 days')
            GROUP BY created_at
            ORDER BY created_at DESC
        """, (username,))

        return [
            dict(row)
            for row in cursor.fetchall()
        ]

    finally:
        connection.close()


# =========================================================
# ENDPOINT AGENT AUTHENTICATION
# =========================================================

def register_agent_device(device_id, token_hash):

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            INSERT INTO agent_devices (
                device_id,
                token_hash,
                created_at
            )
            VALUES (?, ?, ?)
        """, (
            device_id,
            token_hash,
            get_current_timestamp()
        ))

        connection.commit()

        return True

    except sqlite3.IntegrityError:
        return False

    finally:
        connection.close()


def get_agent_device(device_id):

    connection = get_connection(row_factory=True)

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT *
            FROM agent_devices
            WHERE device_id = ?
        """, (device_id,))

        result = cursor.fetchone()

        return dict(result) if result else None

    finally:
        connection.close()


def update_agent_last_connected(device_id):

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            UPDATE agent_devices
            SET last_connected_at = ?
            WHERE device_id = ?
        """, (
            get_current_timestamp(),
            device_id
        ))

        connection.commit()

        return cursor.rowcount > 0

    finally:
        connection.close()


# =========================================================
# ENDPOINT DEVICE ASSESSMENT FUNCTIONS
# =========================================================

def save_endpoint_device_assessment(
    device_id,
    device_version,
    security_posture,
    device_trust,
    assessment_status,
    assessment_reason,
    assessed_at,
    expires_at
):

    if not isinstance(device_id, str) or not device_id.strip():
        raise ValueError("Invalid device ID.")

    if (
        isinstance(device_version, bool)
        or not isinstance(device_version, int)
        or device_version < 1
    ):
        raise ValueError("Invalid device version.")

    if not isinstance(security_posture, dict):
        raise ValueError("Invalid security posture.")

    if assessment_status not in ("available", "unavailable"):
        raise ValueError("Invalid assessment status.")

    if assessment_status == "available":

        if (
            isinstance(device_trust, bool)
            or not isinstance(device_trust, (int, float))
            or not 0 <= device_trust <= 100
        ):
            raise ValueError("Invalid device trust score.")

    elif device_trust is not None:

        raise ValueError(
            "Unavailable assessments cannot have a trust score."
        )

    if not isinstance(assessed_at, str) or not isinstance(expires_at, str):
        raise ValueError("Assessment timestamps must be strings.")

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            INSERT INTO endpoint_device_assessments (
                device_id,
                device_version,
                security_posture_json,
                device_trust,
                assessment_status,
                assessment_reason,
                assessed_at,
                expires_at,
                received_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            device_id,
            device_version,
            json.dumps(security_posture),
            device_trust,
            assessment_status,
            assessment_reason,
            assessed_at,
            expires_at,
            get_current_timestamp()
        ))

        connection.commit()

        return True

    except sqlite3.IntegrityError:
        connection.rollback()
        return False

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def get_endpoint_device_assessment(
    device_id,
    device_version,
    now=None
):

    if not isinstance(device_id, str) or not device_id.strip():
        raise ValueError("Invalid device ID.")

    if (
        isinstance(device_version, bool)
        or not isinstance(device_version, int)
        or device_version < 1
    ):
        raise ValueError("Invalid device version.")

    if now is None:
        now = datetime.now(timezone.utc)

    if not isinstance(now, datetime):
        raise ValueError("Invalid current timestamp.")

    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError(
            "Current timestamp must include a timezone."
        )

    connection = get_connection(row_factory=True)

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT *
            FROM endpoint_device_assessments
            WHERE device_id = ?
              AND device_version = ?
              AND datetime(expires_at) > datetime(?)
            LIMIT 1
        """, (
            device_id,
            device_version,
            now.astimezone(timezone.utc).isoformat()
        ))

        result = cursor.fetchone()

        if result is None:
            return None

        assessment = dict(result)

        assessment["security_posture"] = json.loads(
            assessment.pop("security_posture_json")
        )

        return assessment

    finally:
        connection.close()


# =========================================================
# PASSWORD RESET REQUESTS
# =========================================================

def create_password_reset_requests_table():

    connection = get_connection()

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


def create_password_reset_tokens_table():

    connection = get_connection()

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

                FOREIGN KEY (user_id)
                    REFERENCES users(id),

                FOREIGN KEY (request_id)
                    REFERENCES password_reset_requests(id)
            )
        """)

        connection.commit()

    finally:
        connection.close()


def create_password_reset_request(username, email, reason):

    connection = get_connection(row_factory=True)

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
            return {
                "success": False,
                "message": "Unable to submit request."
            }

        cursor.execute("""
            SELECT id
            FROM password_reset_requests
            WHERE user_id = ?
              AND status = 'PENDING'
        """, (user["id"],))

        if cursor.fetchone():
            return {
                "success": True,
                "message": "A password reset request is already pending."
            }

        cursor.execute("""
            INSERT INTO password_reset_requests (
                user_id,
                submitted_email,
                reason,
                status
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

    connection = get_connection(row_factory=True)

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

        return [
            dict(request)
            for request in cursor.fetchall()
        ]

    finally:
        connection.close()


def get_approved_password_reset_requests():

    connection = get_connection(row_factory=True)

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

        return [
            dict(request)
            for request in cursor.fetchall()
        ]

    finally:
        connection.close()

def approve_password_reset_request(
    request_id,
    admin_id,
    admin_note=None
):
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            UPDATE password_reset_requests
            SET
                status = 'APPROVED',
                reviewed_by = ?,
                reviewed_at = CURRENT_TIMESTAMP,
                admin_note = ?
            WHERE id = ?
              AND status = 'PENDING'
        """, (admin_id, admin_note, request_id))

        if cursor.rowcount != 1:
            connection.rollback()

            return {
                "success": False,
                "message": "Pending request not found."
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


def reject_password_reset_request(
    request_id,
    admin_id,
    admin_note=None
):

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            UPDATE password_reset_requests
            SET
                status = 'REJECTED',
                reviewed_by = ?,
                reviewed_at = CURRENT_TIMESTAMP,
                admin_note = ?
            WHERE id = ?
              AND status = 'PENDING'
        """, (admin_id, admin_note, request_id))

        if cursor.rowcount != 1:
            connection.rollback()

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


def generate_password_reset_token(request_id):

    connection = get_connection(row_factory=True)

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

        token = secrets.token_urlsafe(32)

        token_hash = hashlib.sha256(
            token.encode("utf-8")
        ).hexdigest()

        expires_at = (
            datetime.now(timezone.utc) + timedelta(minutes=15)
        ).isoformat()

        cursor.execute("""
            UPDATE password_reset_tokens
            SET used = 1
            WHERE request_id = ?
              AND used = 0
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

    connection = get_connection(row_factory=True)

    try:
        cursor = connection.cursor()

        cursor.execute("BEGIN IMMEDIATE")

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

        cursor.execute("""
            UPDATE password_reset_tokens
            SET used = 1
            WHERE id = ?
              AND used = 0
        """, (reset_data["token_id"],))

        if cursor.rowcount != 1:
            connection.rollback()

            return {
                "success": False,
                "message": "Invalid or already used password reset link."
            }

        cursor.execute("""
            UPDATE users
            SET password_hash = ?,
                updated_at = ?
            WHERE id = ?
        """, (
            new_password_hash,
            get_current_timestamp(),
            reset_data["user_id"]
        ))

        if cursor.rowcount != 1:
            connection.rollback()

            return {
                "success": False,
                "message": "User account not found."
            }

        completed_at = get_current_timestamp()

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

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            UPDATE password_reset_tokens
            SET used = 1
            WHERE request_id = ?
              AND used = 0
        """, (request_id,))

        connection.commit()

        return True

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# =========================================================
# DATABASE TESTING
# =========================================================

if __name__ == "__main__":

    create_database()
    create_users_table()
    create_rbac_tables()

    create_activation_tokens_table()
    create_password_reset_requests_table()
    create_password_reset_tokens_table()
    create_settings_table()

    seed_initial_roles()
    seed_initial_applications()
    seed_initial_permissions()

    connection = get_connection()

    try:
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

    finally:
        connection.close()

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
