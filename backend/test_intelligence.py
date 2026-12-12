import json

from uuid import uuid4

from database import supabase
from agent_tools import save_conversation, get_lead
from intelligence_service import extract_customer_intelligence

print("=" * 60)
print("SALESPILOT AI - CUSTOMER INTELLIGENCE TEST")
print("=" * 60)

# Create synthetic customer

lead = supabase.table("leads").insert({
    "name": "Intelligence Test Customer",
    "email": f"intelligence-{uuid4().hex[:8]}@example.com",
    "company": "Demo Software Company",
    "source": "test",
    "status": "contacted",
    "email_consent": False
}).execute().data[0]

lead_id = lead["id"]

print("[PASS] Synthetic lead created")

# Simulate customer conversation

conversation = [
    (
        "user",
        "We need to hire 20 software developers within 45 days."
    ),
    (
        "assistant",
        "Could you share your budget and hiring requirements?"
    ),
    (
        "user",
        "Our budget is INR 800000, but I am concerned "
        "that your recruitment fees may be too expensive."
    ),
    (
        "assistant",
        "Our demonstration services use custom pricing."
    ),
    (
        "user",
        "Another recruitment agency has offered lower fees. "
        "I am interested, but I need to compare both options "
        "before making a decision."
    )
]

for role, message in conversation:

    result = save_conversation(
        lead_id,
        role,
        message
    )

    assert result.get("success"), "Conversation storage failed"

print("[PASS] Conversation history stored")

# Extract customer intelligence

result = extract_customer_intelligence(lead_id)

print("\nEXTRACTED INTELLIGENCE:")
print(json.dumps(result, indent=2, default=str))

assert result.get("success"), "Intelligence extraction failed"

print("[PASS] AI intelligence extraction")

# Verify database records

updated_lead = get_lead(lead_id)

assert updated_lead.get("intent") in {
    "high",
    "medium",
    "low",
    "undecided"
}

print("[PASS] Customer interest identified")

assert updated_lead.get("summary")

print("[PASS] Conversation summary generated")

objections = updated_lead.get("objections") or []

categories = {
    item.get("type")
    for item in objections
    if isinstance(item, dict)
}

assert "pricing" in categories or "budget" in categories

print("[PASS] Pricing or budget objection identified")

assert "competitor" in categories

print("[PASS] Competitor objection identified")

assert updated_lead.get("lost_reason") is None

print("[PASS] No fabricated lost reason")

assert updated_lead["status"] == "contacted"

print("[PASS] Existing lead status preserved")

# Save evaluation results

summary = {
    "total_tests": 9,
    "passed": 9,
    "failed": 0,
    "intent": updated_lead["intent"],
    "objections": objections,
    "summary": updated_lead["summary"],
    "lost_reason": updated_lead.get("lost_reason"),
    "lead_status": updated_lead["status"]
}

with open(
    "intelligence_test_results.json",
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

print(json.dumps(summary, indent=2))

print("\nALL 9 INTELLIGENCE TESTS PASSED")
print("Results saved to intelligence_test_results.json")