
import os
import smtplib

from email.message import EmailMessage
from dotenv import load_dotenv


# Load environment variables from the project root .env file
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ENV_PATH = os.path.join(BASE_DIR, ".env")

load_dotenv(ENV_PATH)


SMTP_SERVER = os.getenv("SMTP_SERVER", "smtp.gmail.com")
SMTP_EMAIL = os.getenv("SMTP_EMAIL")
SMTP_APP_PASSWORD = os.getenv("SMTP_APP_PASSWORD")


def send_activation_email(receiver_email: str, username: str, activation_link: str):

    if not SMTP_EMAIL or not SMTP_APP_PASSWORD:
        raise ValueError("Gmail SMTP credentials are not configured.")

    message = EmailMessage()

    message["Subject"] = "Activate Your CyberSentinelX Account"
    message["From"] = SMTP_EMAIL
    message["To"] = receiver_email

    message.set_content(f"""
Hello {username},

Welcome to CyberSentinelX!

Your account has been created by the administrator.

Click the link below to activate your account and create your password:

{activation_link}

This activation link is valid for 24 hours and can only be used once.

If you did not expect this email, please ignore it.

Regards,
CyberSentinelX Security Team
""")

    with smtplib.SMTP(SMTP_SERVER, 587) as server:
        server.starttls()
        server.login(SMTP_EMAIL, SMTP_APP_PASSWORD)
        server.send_message(message)

    return True


def send_password_reset_email(
    receiver_email: str,
    username: str,
    reset_link: str
):

    if not SMTP_EMAIL or not SMTP_APP_PASSWORD:
        raise ValueError("Gmail SMTP credentials are not configured.")

    message = EmailMessage()

    message["Subject"] = "CyberSentinelX Password Reset"
    message["From"] = SMTP_EMAIL
    message["To"] = receiver_email

    message.set_content(f"""
Hello {username},

Your password reset request has been approved by the administrator.

Click the link below to create your new password:

{reset_link}

This link:
- Expires after 15 minutes.
- Can only be used once.
- Is intended only for your account.

If you did not request this password reset, please contact your administrator.

Regards,
CyberSentinelX Security Team
""")

    with smtplib.SMTP(SMTP_SERVER, 587) as server:
        server.starttls()
        server.login(SMTP_EMAIL, SMTP_APP_PASSWORD)
        server.send_message(message)

    return True