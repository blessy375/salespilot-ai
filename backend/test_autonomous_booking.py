import json

from uuid import uuid4
from datetime import datetime, timedelta, timezone

from database import supabase
from autonomous_agent import run_agent
from agent_tools import get_lead
from calendar_service import (
    check_availability,
    get_calendar_service,
    CALENDAR_ID
)

passed = 0
failed = 0
results = []


def check(name, condition):
    global passed, failed

    status = "PASS" if condition else "FAIL"

    if condition:
        passed += 1
    else:
        failed += 1

    results.append({
        "test": name,
        "status": status
    })

    print(f"[{status}] {name}")


print("=" * 60)
print("SALESPILOT AI - AUTONOMOUS BOOKING TEST")
print("=" * 60)

# Create synthetic customer

lead = supabase.table("leads").insert({
    "name": "Autonomous Booking Customer",
    "email": f"booking-{uuid4().hex[:8]}@example.com",
    "company": "Demo Software Solutions",
    "source": "test",
    "hiring_requirement": "Hiring 15 software developers",
    "budget": 750000,
    "timeline": "30 days",
    "decision_maker": True,
    "lead_score": 100,
    "status": "qualified",
    "email_consent": True
}).execute().data[0]

lead_id = lead["id"]

check("Synthetic lead created", bool(lead_id))

# Find an available consultation slot

ist = timezone(timedelta(hours=5, minutes=30))

appointment_time = (
    datetime.now(ist) + timedelta(days=5)
).replace(
    hour=11,
    minute=0,
    second=0,
    microsecond=0
)

for _ in range(30):

    if check_availability(appointment_time):
        break

    appointment_time += timedelta(days=1)

else:
    raise RuntimeError("No available test slot found.")

check("Available calendar slot found", True)

# Create a pending follow-up

follow_up = supabase.table("follow_ups").insert({
    "lead_id": lead_id,
    "scheduled_at": (
        datetime.now(timezone.utc) + timedelta(days=1)
    ).isoformat(),
    "channel": "email",
    "reason": "Recruitment consultation follow-up",
    "status": "pending"
}).execute().data[0]

# Send natural language booking request to Gemini

message = (
    "I explicitly confirm that I want to book a "
    "30-minute demonstration recruitment consultation on "
    + appointment_time.strftime("%d %B %Y at %I:%M %p")
    + " IST (UTC+05:30). "
    "Please book this appointment now."
)

print("\nCUSTOMER MESSAGE:")
print(message)

response = run_agent(lead_id, message)

print("\nAI AGENT RESPONSE:")
print(json.dumps(response, indent=2, default=str))

check(
    "AI agent executed successfully",
    response.get("success") is True
)

check(
    "Gemini independently called booking tool",
    any(
        tool.get("tool") == "request_consultation"
        and tool.get("success") is True
        for tool in response.get("tools_executed", [])
    )
)

# Verify appointment in Supabase

appointments = supabase.table("appointments") \
    .select("*") \
    .eq("lead_id", lead_id) \
    .execute().data or []

check(
    "Appointment created in Supabase",
    len(appointments) == 1
)

appointment = appointments[0] if appointments else {}

check(
    "Appointment status confirmed",
    appointment.get("status") == "confirmed"
)

check(
    "Google Calendar event ID stored",
    bool(appointment.get("calendar_event_id"))
)

# Verify actual Google Calendar event

calendar_verified = False
time_verified = False

if appointment.get("calendar_event_id"):

    try:
        service = get_calendar_service()

        event = service.events().get(
            calendarId=CALENDAR_ID,
            eventId=appointment["calendar_event_id"]
        ).execute()

        calendar_verified = (
            event.get("status") == "confirmed"
        )

        actual_time = datetime.fromisoformat(
            event["start"]["dateTime"].replace(
                "Z", "+00:00"
            )
        )

        time_verified = actual_time == appointment_time

    except Exception as error:
        print("Calendar verification error:", type(error).__name__)

check(
    "Real Google Calendar event verified",
    calendar_verified
)

check(
    "Appointment time matches customer request",
    time_verified
)

# Verify lead conversion

updated_lead = get_lead(lead_id)

check(
    "Lead automatically converted",
    updated_lead["status"] == "converted"
)

# Verify follow-up cancellation

updated_follow_up = supabase.table("follow_ups") \
    .select("*") \
    .eq("id", follow_up["id"]) \
    .single() \
    .execute().data

check(
    "Pending follow-up automatically cancelled",
    updated_follow_up["status"] == "cancelled"
)

# Save evaluation results

summary = {
    "total_tests": passed + failed,
    "passed": passed,
    "failed": failed,
    "model": response.get("model"),
    "latency_ms": response.get("latency_ms"),
    "input_tokens": response.get("input_tokens"),
    "output_tokens": response.get("output_tokens"),
    "lead_status": updated_lead["status"],
    "appointment": appointment,
    "agent_response": response,
    "results": results
}

with open(
    "autonomous_booking_results.json",
    "w",
    encoding="utf-8"
) as file:

    json.dump(
        summary,
        file,
        indent=2,
        default=str
    )

print("\n" + "=" * 60)
print("FINAL TEST SUMMARY")
print("=" * 60)

print(f"Total tests: {passed + failed}")
print(f"Passed: {passed}")
print(f"Failed: {failed}")

print("AI latency:", response.get("latency_ms"), "ms")
print("Lead status:", updated_lead["status"])

if failed == 0:
    print("ALL AUTONOMOUS BOOKING TESTS PASSED")
else:
    print("SOME TESTS FAILED")

print("Results saved to autonomous_booking_results.json")
