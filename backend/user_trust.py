
from datetime import datetime, timedelta, timezone

try:
    from .database import get_user_failed_login_history
except ImportError:
    from database import get_user_failed_login_history


def calculate_user_trust(username):

    if not username:
        raise ValueError("Username is required.")

    failed_history = get_user_failed_login_history(username)

    now = datetime.now(timezone.utc)

    deduction = 0

    for event in failed_history:

        created_at = datetime.fromisoformat(
            event["created_at"]
        )

        if created_at.tzinfo is None:
            created_at = created_at.replace(
                tzinfo=timezone.utc
            )

        age = now - created_at

        # Ignore future timestamps.
        if age < timedelta(0):
            continue

        count = event["failed_attempts"]

        if age <= timedelta(hours=24):
            deduction += count * 5

        elif age <= timedelta(hours=72):
            deduction += count * 2

        elif age <= timedelta(days=7):
            deduction += count * 1

    user_trust = max(
        0,
        100 - deduction
    )

    return float(user_trust)
