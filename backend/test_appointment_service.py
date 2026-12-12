from datetime import datetime, timedelta, timezone
from uuid import uuid4
import json

from database import supabase
from scheduling_tools import book_consultation
from appointment_service import confirm_appointment
from agent_tools import get_lead

passed = 0
failed = 0
results = []


def check(name, condition):
    global passed, failed

    if condition:
        passed += 1
        status = "PASS"
    else:
        failed += 1
        status = "FAIL"

    results.append({
        "test": name,
        "status": status
    })

    print(f"[{status}] {name}")


print("=" * 60)
print("SALESPILOT AI - APPOINTMENT INTEGRATION TEST")
print("=" * 60)

# Create a synthetic customer
lead = supabase.table("leads").insert({
    "name": "Calendar Test Customer",
    "email": f"calendar-{uuid4().hex[:8]}@example.com",
    "company": "Demo Technology Company",
    "source": "test",
    "hiring_requirement": "Hiring 10 Python developers",
    "budget": 500000,
    "timeline": "30 days",
    "decision_maker": True,
    "lead_score": 100,
    "status": "qualified",
    "email_consent": True
}).execute().data[0]

lead_id = lead["id"]

check("Synthetic lead created", bool(lead_id))

# Request an appointment
scheduled_at = (
    datetime.now(timezone.utc) + timedelta(days=3)
).isoformat()

booking = book_consultation(
    lead_id=lead_id,
    scheduled_at=scheduled_at,
    notes="Automated appointment integration test."
)

check(
    "Appointment request created",
    booking.get("success") is True
)

check(
    "Initial appointment status is pending",
    booking.get("status") == "pending"
)

if not booking.get("success"):
    raise RuntimeError(booking)

appointment_id = booking["appointment_id"]

# Create a pending follow-up
follow_up = supabase.table("follow_ups").insert({
    "lead_id": lead_id,
    "scheduled_at": (
        datetime.now(timezone.utc) + timedelta(days=1)
    ).isoformat(),
    "channel": "email",
    "reason": "Test consultation follow-up",
    "status": "pending"
}).execute().data[0]

# Confirm appointment through Google Calendar
confirmation = confirm_appointment(appointment_id)

print("\nCALENDAR RESPONSE:")
print(json.dumps(confirmation, indent=2, default=str))

check(
    "Google Calendar booking successful",
    confirmation.get("success") is True
)

check(
    "Calendar event ID generated",
    bool(confirmation.get("calendar_event_id"))
)

# Verify database synchronization
appointment = supabase.table("appointments") \
    .select("*") \
    .eq("id", appointment_id) \
    .single() \
    .execute().data

check(
    "Database appointment confirmed",
    appointment["status"] == "confirmed"
)

check(
    "Calendar event ID stored in Supabase",
    bool(appointment.get("calendar_event_id"))
)

updated_lead = get_lead(lead_id)

check(
    "Lead converted automatically",
    updated_lead["status"] == "converted"
)

# Verify follow-up cancellation
updated_follow_up = supabase.table("follow_ups") \
    .select("*") \
    .eq("id", follow_up["id"]) \
    .single() \
    .execute().data

check(
    "Unnecessary follow-up cancelled",
    updated_follow_up["status"] == "cancelled"
)

# Verify duplicate prevention
duplicate = confirm_appointment(appointment_id)

check(
    "Repeated confirmation handled safely",
    duplicate.get("success") is True
    and duplicate.get("appointment", {}).get(
        "calendar_event_id"
    ) == appointment.get("calendar_event_id")
    and bool(appointment.get("calendar_event_id"))
)

summary = {
    "total_tests": passed + failed,
    "passed": passed,
    "failed": failed,
    "results": results,
    "appointment_id": appointment_id,
    "calendar_event_id": appointment.get(
        "calendar_event_id"
    )
}

with open(
    "appointment_test_results.json",
    "w",
    encoding="utf-8"
) as file:
    json.dump(summary, file, indent=2, default=str)

print("\n" + "=" * 60)
print("FINAL TEST SUMMARY")
print("=" * 60)
print(f"Total tests: {passed + failed}")
print(f"Passed: {passed}")
print(f"Failed: {failed}")

if failed == 0:
    print("ALL APPOINTMENT TESTS PASSED")
else:
    print("SOME TESTS FAILED")

print("Results saved to appointment_test_results.json")