import os
import json

from pathlib import Path
from datetime import datetime, timedelta, timezone
from uuid import UUID

from dotenv import load_dotenv
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError


BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env")

CALENDAR_ID = os.getenv("GOOGLE_CALENDAR_ID")

CREDENTIALS_JSON = os.getenv(
    "GOOGLE_CALENDAR_CREDENTIALS_JSON"
)

CREDENTIALS_FILE = BASE_DIR / os.getenv(
    "GOOGLE_CALENDAR_CREDENTIALS",
    "google_calendar_credentials.json"
)

TEST_MODE = os.getenv(
    "CALENDAR_TEST_MODE", "true"
).lower() == "true"

SCOPES = [
    "https://www.googleapis.com/auth/calendar.events"
]


# ==========================================
# GOOGLE CALENDAR AUTHENTICATION
# ==========================================

def get_calendar_service():

    if not CALENDAR_ID:
        raise ValueError("Calendar ID is missing.")

    # Railway / Cloud deployment
    if CREDENTIALS_JSON:

        try:
            credentials_info = json.loads(CREDENTIALS_JSON)

            credentials = (
                service_account.Credentials
                .from_service_account_info(
                    credentials_info,
                    scopes=SCOPES
                )
            )

        except (ValueError, TypeError, KeyError):
            raise ValueError(
                "Invalid Google Calendar credentials environment variable."
            ) from None

    # Local development
    elif CREDENTIALS_FILE.is_file():

        credentials = (
            service_account.Credentials
            .from_service_account_file(
                str(CREDENTIALS_FILE),
                scopes=SCOPES
            )
        )

    else:
        raise FileNotFoundError(
            "Google Calendar credentials are not configured."
        )

    return build(
        "calendar",
        "v3",
        credentials=credentials,
        cache_discovery=False
    )


# ==========================================
# TEST EVENT
# ==========================================

def create_test_event():

    if not TEST_MODE:
        raise ValueError("Test mode must be enabled.")

    service = get_calendar_service()

    start = datetime.now(timezone.utc) + timedelta(days=1)
    end = start + timedelta(minutes=30)

    event = {
        "summary": "[TEST] SalesPilot AI Consultation",
        "description": "Automated calendar integration test.",
        "start": {
            "dateTime": start.isoformat(),
            "timeZone": "Asia/Kolkata"
        },
        "end": {
            "dateTime": end.isoformat(),
            "timeZone": "Asia/Kolkata"
        }
    }

    result = service.events().insert(
        calendarId=CALENDAR_ID,
        body=event,
        sendUpdates="none"
    ).execute()

    return result


# ==========================================
# CHECK CALENDAR AVAILABILITY
# ==========================================

def check_availability(
    start_time,
    duration_minutes=30
):

    service = get_calendar_service()

    if start_time.tzinfo is None:
        raise ValueError("Timezone is required.")

    end_time = start_time + timedelta(
        minutes=duration_minutes
    )

    result = service.events().list(
        calendarId=CALENDAR_ID,
        timeMin=start_time.isoformat(),
        timeMax=end_time.isoformat(),
        singleEvents=True,
        showDeleted=False
    ).execute()

    events = result.get("items", [])

    busy_events = [
        event for event in events
        if event.get("status") != "cancelled"
        and event.get("transparency") != "transparent"
    ]

    return len(busy_events) == 0


# ==========================================
# CREATE CONSULTATION EVENT
# ==========================================

def create_consultation_event(
    appointment_id,
    start_time,
    duration_minutes=30
):

    if not TEST_MODE:
        raise ValueError("Only test bookings are enabled.")

    if start_time.tzinfo is None:
        raise ValueError("Timezone is required.")

    service = get_calendar_service()

    event_id = UUID(str(appointment_id)).hex

    try:

        existing = service.events().get(
            calendarId=CALENDAR_ID,
            eventId=event_id
        ).execute()

        if existing.get("status") == "cancelled":

            return {
                "success": False,
                "error": "Existing event was cancelled."
            }

        return {
            "success": existing.get("status") == "confirmed",
            "event_id": existing["id"],
            "event_link": existing.get("htmlLink"),
            "status": existing.get("status")
        }

    except HttpError as e:

        if e.resp.status != 404:
            raise

    if start_time <= datetime.now(timezone.utc):

        return {
            "success": False,
            "error": "Appointment must be in the future."
        }

    if not check_availability(
        start_time,
        duration_minutes
    ):

        return {
            "success": False,
            "error": "Requested time slot is unavailable."
        }

    end_time = start_time + timedelta(
        minutes=duration_minutes
    )

    event = {
        "id": event_id,
        "summary": "[TEST] Recruitment Consultation",
        "description": "Scheduled by SalesPilot AI.",
        "start": {
            "dateTime": start_time.isoformat(),
            "timeZone": "Asia/Kolkata"
        },
        "end": {
            "dateTime": end_time.isoformat(),
            "timeZone": "Asia/Kolkata"
        }
    }

    result = service.events().insert(
        calendarId=CALENDAR_ID,
        body=event,
        sendUpdates="none"
    ).execute()

    return {
        "success": result.get("status") == "confirmed",
        "event_id": result["id"],
        "event_link": result.get("htmlLink"),
        "status": result.get("status")
    }


# ==========================================
# MODULE VERIFICATION
# ==========================================

if __name__ == "__main__":

    try:

        service = get_calendar_service()

        service.events().list(
            calendarId=CALENDAR_ID,
            maxResults=1
        ).execute()

        print("=" * 60)
        print("GOOGLE CALENDAR INTEGRATION SUCCESSFUL")
        print("=" * 60)

        print(
            "Credential mode:",
            "Cloud Environment Variable"
            if CREDENTIALS_JSON
            else "Local JSON File"
        )

        print("Test mode:", TEST_MODE)
        print("Calendar API connection: Verified")

    except Exception as e:

        print("CALENDAR INTEGRATION FAILED")
        print("Error type:", type(e).__name__)

        raise SystemExit(1) from None