
import json
from uuid import uuid4
from datetime import datetime, timezone, timedelta
from database import supabase

from agent_tools import (
    get_lead,
    search_services,
    update_lead,
    record_opt_out,
    escalate_to_human,
    save_conversation,
    get_conversation_history
)


def run_tests():

    print("=" * 60)
    print("SALESPILOT AI - TOOL EXECUTION TEST")
    print("=" * 60)

    # TEST 1: Create synthetic lead
    result = supabase.table("leads").insert({
        "name": "Demo Customer",
        "email": f"demo-{uuid4().hex[:8]}@example.com",
        "company": "Demo Technologies",
        "industry": "Information Technology",
        "source": "test",
        "status": "new",
        "email_consent": True
    }).execute()

    lead_id = result.data[0]["id"]

    print("\n[PASS] Test 1: Lead created")
    print("Lead ID:", lead_id)

    # TEST 2: Retrieve lead
    lead = get_lead(lead_id)
    assert lead["id"] == lead_id

    print("\n[PASS] Test 2: Lead retrieved")
    print("Customer:", lead["name"])

    # TEST 3: Search services
    services = search_services(
        query="technical",
        demo_mode=True
    )

    assert services["success"]
    assert len(services["services"]) > 0

    print("\n[PASS] Test 3: Service search")

    # TEST 4: Lead qualification
    qualification = update_lead(
        lead_id=lead_id,
        hiring_requirement="10 Python developers",
        budget=500000,
        timeline="30 days",
        decision_maker=True
    )

    assert qualification["success"]
    assert qualification["lead"]["lead_score"] == 100
    assert qualification["lead"]["status"] == "qualified"

    print("\n[PASS] Test 4: Lead qualification")
    print("Lead score:", qualification["lead"]["lead_score"])
    print("Status:", qualification["lead"]["status"])

    # TEST 5: Conversation memory
    saved = save_conversation(
        lead_id,
        "user",
        "I need to hire 10 Python developers."
    )

    assert saved["success"]

    saved = save_conversation(
        lead_id,
        "assistant",
        "What is your hiring timeline?"
    )

    assert saved["success"]

    history = get_conversation_history(lead_id)

    assert len(history) == 2

    print("\n[PASS] Test 5: Conversation memory")
    print("Messages stored:", len(history))

    # TEST 6: Human escalation
    escalation = escalate_to_human(
        lead_id=lead_id,
        reason="Customer requested custom pricing.",
        priority="medium"
    )

    assert escalation["success"]

    print("\n[PASS] Test 6: Human escalation")
    print("Escalation ID:", escalation["escalation_id"])

    # TEST 7: Create a pending test follow-up
    scheduled_at = (
        datetime.now(timezone.utc)
        + timedelta(days=1)
    ).isoformat()

    follow_up = supabase.table("follow_ups").insert({
        "lead_id": lead_id,
        "scheduled_at": scheduled_at,
        "channel": "email",
        "reason": "Synthetic follow-up test",
        "status": "pending"
    }).execute()

    follow_up_id = follow_up.data[0]["id"]

    print("\n[PASS] Test 7: Pending follow-up created")

    # TEST 8: Record customer opt-out
    opt_out = record_opt_out(lead_id)

    assert opt_out["success"]

    updated_lead = get_lead(lead_id)

    assert updated_lead["opted_out"] is True
    assert updated_lead["email_consent"] is False
    assert updated_lead["status"] == "opted_out"

    print("\n[PASS] Test 8: Customer opt-out")
    print("Opted out:", updated_lead["opted_out"])
    print("Email consent:", updated_lead["email_consent"])

    # TEST 9: Verify automatic follow-up cancellation
    cancelled = (
        supabase.table("follow_ups")
        .select("status")
        .eq("id", follow_up_id)
        .execute()
    )

    assert cancelled.data[0]["status"] == "cancelled"

    print("\n[PASS] Test 9: Automatic follow-up cancellation")

    # TEST 10: Prevent updates after opt-out
    blocked = update_lead(
        lead_id=lead_id,
        timeline="60 days"
    )

    assert blocked["success"] is False

    print("\n[PASS] Test 10: Opt-out protection")

    print("\n" + "=" * 60)
    print("ALL 10 TESTS PASSED")
    print("=" * 60)

    print("\nFinal lead record:")
    print(json.dumps(updated_lead, indent=2, default=str))


if __name__ == "__main__":
    run_tests()
