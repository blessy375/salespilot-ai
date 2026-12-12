
from uuid import uuid4
from datetime import datetime, timezone, timedelta

from database import supabase
from agent_tools import record_opt_out
from scheduling_tools import (
    book_consultation,
    schedule_follow_up,
    cancel_follow_ups
)


def run_tests():

    print("=" * 60)
    print("SALESPILOT AI - SCHEDULING TESTS")
    print("=" * 60)

    result = supabase.table("leads").insert({
        "name": "Scheduling Demo Customer",
        "email": f"schedule-{uuid4().hex[:8]}@example.com",
        "company": "Demo Technologies",
        "source": "test",
        "status": "qualified",
        "lead_score": 100,
        "email_consent": True,
        "hiring_requirement": "10 Python developers",
        "budget": 500000,
        "timeline": "30 days",
        "decision_maker": True
    }).execute()

    lead_id = result.data[0]["id"]

    print("\nTest lead:", lead_id)

    # TEST 1: Appointment request
    appointment_time = (
        datetime.now(timezone.utc)
        + timedelta(days=2)
    ).isoformat()

    appointment = book_consultation(
        lead_id=lead_id,
        scheduled_at=appointment_time,
        notes="Synthetic recruitment consultation"
    )

    assert appointment["success"]
    assert appointment["status"] == "pending"

    print("\n[PASS] Test 1: Appointment request created")
    print("Appointment ID:", appointment["appointment_id"])

    # TEST 2: Duplicate appointment protection
    duplicate = book_consultation(
        lead_id=lead_id,
        scheduled_at=appointment_time
    )

    assert duplicate["success"] is False

    print("[PASS] Test 2: Duplicate appointment blocked")

    # TEST 3: Schedule follow-up
    follow_up = schedule_follow_up(
        lead_id=lead_id,
        delay_hours=24,
        reason="Discuss recruitment requirements"
    )

    assert follow_up["success"]

    print("[PASS] Test 3: Follow-up scheduled")
    print("Follow-up ID:", follow_up["follow_up_id"])

    # TEST 4: Duplicate follow-up protection
    duplicate = schedule_follow_up(
        lead_id=lead_id,
        delay_hours=48,
        reason="Duplicate follow-up test"
    )

    assert duplicate["success"] is False

    print("[PASS] Test 4: Duplicate follow-up blocked")

    # TEST 5: Cancel pending follow-up
    cancellation = cancel_follow_ups(lead_id)

    assert cancellation["success"]
    assert cancellation["cancelled_count"] == 1

    print("[PASS] Test 5: Follow-up cancelled")

    # TEST 6: Invalid delay protection
    invalid = schedule_follow_up(
        lead_id=lead_id,
        delay_hours=-5,
        reason="Invalid delay test"
    )

    assert invalid["success"] is False

    print("[PASS] Test 6: Invalid delay blocked")

    # TEST 7: Create another follow-up
    follow_up = schedule_follow_up(
        lead_id=lead_id,
        delay_hours=48,
        reason="Opt-out cancellation test"
    )

    assert follow_up["success"]

    print("[PASS] Test 7: New follow-up scheduled")

    # TEST 8: Customer opt-out
    opt_out = record_opt_out(lead_id)

    assert opt_out["success"]

    print("[PASS] Test 8: Customer opt-out recorded")

    # TEST 9: Automatic cancellation after opt-out
    record = (
        supabase.table("follow_ups")
        .select("status")
        .eq("id", follow_up["follow_up_id"])
        .execute()
    )

    assert record.data[0]["status"] == "cancelled"

    print("[PASS] Test 9: Opt-out cancelled follow-up")

    # TEST 10: Prevent future follow-ups
    blocked = schedule_follow_up(
        lead_id=lead_id,
        delay_hours=24,
        reason="Post opt-out test"
    )

    assert blocked["success"] is False

    print("[PASS] Test 10: Post opt-out follow-up blocked")

    # TEST 11: Prevent appointment requests after opt-out
    blocked = book_consultation(
        lead_id=lead_id,
        scheduled_at=appointment_time
    )

    assert blocked["success"] is False

    print("[PASS] Test 11: Post opt-out booking blocked")

    print("\n" + "=" * 60)
    print("ALL 11 SCHEDULING TESTS PASSED")
    print("=" * 60)


if __name__ == "__main__":
    run_tests()
