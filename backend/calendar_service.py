import os
from pathlib import Path
from datetime import datetime, timedelta, timezone

from dotenv import load_dotenv
from google.oauth2 import service_account
from googleapiclient.discovery import build

BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env")

CALENDAR_ID = os.getenv("GOOGLE_CALENDAR_ID")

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


def get_calendar_service():
    if not CALENDAR_ID:
        raise ValueError("Calendar ID is missing.")

    if not CREDENTIALS_FILE.exists():
        raise FileNotFoundError("Credentials file not found.")

    credentials = service_account.Credentials.from_service_account_file(
        str(CREDENTIALS_FILE),
        scopes=SCOPES
    )

    return build(
        "calendar",
        "v3",
        credentials=credentials,
        cache_discovery=False
    )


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
def check_availability(start_time, duration_minutes=30):
    service = get_calendar_service()

    if start_time.tzinfo is None:
        raise ValueError("Timezone is required.")

    end_time = start_time + timedelta(minutes=duration_minutes)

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


def create_consultation_event(
    appointment_id,
    start_time,
    duration_minutes=30
):
    from uuid import UUID
    from googleapiclient.errors import HttpError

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
            "success": True,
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

    if not check_availability(start_time, duration_minutes):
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

if __name__ == "__main__":
    try:
        event = create_test_event()

        print("GOOGLE CALENDAR INTEGRATION SUCCESSFUL")
        print("Event ID:", event["id"])
        print("Event Title:", event["summary"])
        print("Event Link:", event.get("htmlLink"))
        print("Status:", event.get("status"))

    except Exception as e:
        print("CALENDAR INTEGRATION FAILED")
        print(str(e))