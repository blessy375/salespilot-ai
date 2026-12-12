
import os
import json
from pathlib import Path

import resend
from dotenv import load_dotenv


load_dotenv(Path(__file__).parent / ".env")

API_KEY = os.getenv("RESEND_API_KEY")

EMAIL_FROM = os.getenv(
    "EMAIL_FROM",
    "SalesPilot AI <onboarding@resend.dev>"
)

EMAIL_TEST_TO = os.getenv(
    "EMAIL_TEST_TO",
    "delivered@resend.dev"
)

EMAIL_TEST_MODE = (
    os.getenv("EMAIL_TEST_MODE", "true").lower()
    == "true"
)


def send_email(
    to_email: str,
    subject: str,
    html_content: str
) -> dict:

    if not API_KEY:
        return {
            "success": False,
            "error": "RESEND_API_KEY is missing."
        }

    if not EMAIL_TEST_MODE:
        return {
            "success": False,
            "error": "Production email sending is disabled."
        }

    resend.api_key = API_KEY

    recipient = EMAIL_TEST_TO

    try:

        params = {
            "from": EMAIL_FROM,
            "to": [recipient],
            "subject": subject,
            "html": html_content
        }

        response = resend.Emails.send(params)

        email_id = response.get("id")

        return {
            "success": bool(email_id),
            "provider": "Resend",
            "provider_message_id": email_id,
            "recipient": recipient,
            "test_mode": EMAIL_TEST_MODE,
            "status": "accepted" if email_id else "failed"
        }

    except Exception as error:

        return {
            "success": False,
            "provider": "Resend",
            "error": type(error).__name__,
            "message": str(error)
        }


if __name__ == "__main__":

    print("=" * 60)
    print("SALESPILOT AI - EMAIL SERVICE")
    print("=" * 60)

    print("Provider: Resend")
    print("Test mode:", EMAIL_TEST_MODE)
    print("API key configured:", bool(API_KEY))

    result = send_email(
        to_email=EMAIL_TEST_TO,
        subject="SalesPilot AI - Integration Test",
        html_content="""
        <div style="font-family:Arial;padding:24px;">
            <h1 style="color:#801027;">
                SalesPilot AI
            </h1>

            <h2>Email Integration Test</h2>

            <p>
                This is a test message from the
                autonomous AI sales agent.
            </p>

            <p>
                Resend email integration is operational
                if this message is successfully accepted.
            </p>

            <hr>

            <p>SalesPilot AI | Demonstration Environment</p>
        </div>
        """
    )

    print("\nEMAIL API RESPONSE:")

    print(json.dumps(result, indent=2))

    if result["success"]:
        print("\n[PASS] Email API accepted the test message.")
    else:
        print("\n[FAIL] Email integration test failed.")
