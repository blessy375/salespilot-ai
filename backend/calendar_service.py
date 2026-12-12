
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

            credentials_info = json.loads(
                CREDENTIALS_JSON
            )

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

    if start_time.tzinfo is None:
        raise ValueError("Timezone is required.")

    if duration_minutes <= 0:
        raise ValueError("Duration must be positive.")

    service = get_calendar_service()

    end_time = start_time + timedelta(
        minutes=duration_minutes
    )

    page_token = None

    while True:

        result = service.events().list(
            calendarId=CALENDAR_ID,
            timeMin=start_time.isoformat(),
            timeMax=end_time.isoformat(),
            singleEvents=True,
            showDeleted=False,
            pageToken=page_token
        ).execute()

        events = result.get("items", [])

        busy_events = [
            event for event in events
            if event.get("status") != "cancelled"
            and event.get("transparency") != "transparent"
        ]

        if busy_events:
            return False

        page_token = result.get("nextPageToken")

        if not page_token:
            break

    return True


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

    if duration_minutes <= 0:
        raise ValueError("Duration must be positive.")

    service = get_calendar_service()

    # Deterministic event ID prevents duplicate
    # events during sequential appointment retries.

    event_id = UUID(str(appointment_id)).hex

    # ======================================
    # CHECK EXISTING EVENT
    # ======================================

    try:

        existing = service.events().get(
            calendarId=CALENDAR_ID,
            eventId=event_id
        ).execute()

        if existing.get("status") == "cancelled":

            return {
                "success": False,
                "error_code": "EVENT_CANCELLED",
                "error": "Existing event was cancelled.",
                "retryable": False
            }

        if existing.get("status") != "confirmed":

            return {
                "success": False,
                "error_code": "EVENT_NOT_CONFIRMED",
                "error": "Existing Calendar event is not confirmed.",
                "event_id": existing.get("id"),
                "status": existing.get("status"),
                "retryable": True
            }

        print(
            "[CALENDAR] Existing confirmed event retrieved.",
            flush=True
        )

        return {
            "success": True,
            "event_id": existing["id"],
            "event_link": existing.get("htmlLink"),
            "status": existing.get("status")
        }

    except HttpError as e:

        if e.resp.status != 404:
            raise

    # ======================================
    # VALIDATE APPOINTMENT TIME
    # ======================================

    if start_time <= datetime.now(timezone.utc):

        return {
            "success": False,
            "error_code": "INVALID_APPOINTMENT_TIME",
            "error": "Appointment must be in the future.",
            "retryable": False
        }

    # ======================================
    # CHECK SLOT AVAILABILITY
    # ======================================

    if not check_availability(
        start_time,
        duration_minutes
    ):

        print(
            "[CALENDAR] Requested time slot is unavailable.",
            flush=True
        )

        return {
            "success": False,
            "error_code": "SLOT_UNAVAILABLE",
            "error": "Requested time slot is unavailable.",
            "retryable": False
        }

    # ======================================
    # CREATE GOOGLE CALENDAR EVENT
    # ======================================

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

    if result.get("status") != "confirmed":

        return {
            "success": False,
            "error_code": "EVENT_NOT_CONFIRMED",
            "error": "Calendar event confirmation is pending.",
            "event_id": result.get("id"),
            "event_link": result.get("htmlLink"),
            "status": result.get("status"),
            "retryable": True
        }

    print(
        "[CALENDAR] Consultation event confirmed.",
        flush=True
    )

    return {
        "success": True,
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

        print("[ENABLED] Calendar availability checking")
        print("[ENABLED] Paginated event checking")
        print("[ENABLED] Existing event retrieval")
        print("[ENABLED] Sequential duplicate event protection")
        print("[ENABLED] Structured booking error codes")
        print("[ENABLED] Safe diagnostic logging")

    except Exception as e:

        print("CALENDAR INTEGRATION FAILED")
        print("Error type:", type(e).__name__)

        raise SystemExit(1) from None
