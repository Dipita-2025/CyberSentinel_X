
from email_service import send_activation_email
import traceback

try:
    send_activation_email(
        receiver_email="dipitadutta06@gmail.com",
        username="Rupai_Dutta",
        activation_link="http://localhost:5173/activate-account?token=SMTP_TEST_ONLY"
    )

    print("EMAIL SENT SUCCESSFULLY!")

except Exception:
    print("EMAIL TEST FAILED:")
    traceback.print_exc()
