
import json
from uuid import uuid4
from datetime import datetime, timezone, timedelta

from database import supabase
from agent_tools import record_opt_out
from follow_up_worker import process_follow_up
from email_service import EMAIL_TEST_MODE


def create_test_lead(consent=True):

    result = supabase.table("leads").insert({
        "name": "Follow-up Demo Customer",
        "email": f"followup-{uuid4().hex[:8]}@example.com",
        "company": "Demo Technologies",
        "industry": "Information Technology",
        "source": "test",
        "status": "qualified",
        "lead_score": 100,
        "email_consent": consent,
        "hiring_requirement": "10 Python developers",
        "budget": 500000,
        "timeline": "30 days",
        "decision_maker": True
    }).execute()

    return result.data[0]


def create_test_follow_up(lead_id):

    scheduled_at = (
        datetime.now(timezone.utc)
        - timedelta(minutes=1)
    ).isoformat()

    result = supabase.table("follow_ups").insert({
        "lead_id": lead_id,
        "scheduled_at": scheduled_at,
        "channel": "email",
        "reason": "Discuss Python developer recruitment",
        "status": "pending",
        "context": {
            "source": "test"
        }
    }).execute()

    return result.data[0]


def get_follow_up(follow_up_id):

    result = (
        supabase.table("follow_ups")
        .select("*")
        .eq("id", follow_up_id)
        .execute()
    )

    return result.data[0]


def run_tests():

    print("=" * 60)
    print("SALESPILOT AI - FOLLOW-UP WORKER TEST")
    print("=" * 60)

    if not EMAIL_TEST_MODE:
        raise RuntimeError(
            "Enable EMAIL_TEST_MODE before testing."
        )

    checks = {}

    # TEST 1: Create synthetic customer

    lead = create_test_lead(consent=True)

    checks["test_lead_created"] = bool(lead.get("id"))

    print("\nTest lead:", lead["id"])

    # TEST 2: Create due follow-up

    follow_up = create_test_follow_up(lead["id"])

    checks["follow_up_created"] = bool(
        follow_up.get("id")
    )

    print("Follow-up ID:", follow_up["id"])

    # TEST 3: Process follow-up

    status = process_follow_up(follow_up)

    checks["email_api_accepted"] = status == "sent"

    record = get_follow_up(follow_up["id"])

    # TEST 4: Verify database status

    checks["database_status_updated"] = (
        record["status"] == "sent"
    )

    # TEST 5: Verify provider message ID

    checks["provider_message_id_saved"] = bool(
        record.get("provider_message_id")
    )

    # TEST 6: Verify generated message

    checks["follow_up_message_saved"] = bool(
        record.get("message")
    )

    # TEST 7: Verify sending timestamp

    checks["sent_timestamp_saved"] = bool(
        record.get("sent_at")
    )

    # TEST 8: Prevent duplicate sending

    duplicate_status = process_follow_up(follow_up)

    checks["duplicate_send_prevented"] = (
        duplicate_status == "skipped"
    )

    # TEST 9: Customer without email consent

    no_consent_lead = create_test_lead(
        consent=False
    )

    no_consent_follow_up = create_test_follow_up(
        no_consent_lead["id"]
    )

    no_consent_status = process_follow_up(
        no_consent_follow_up
    )

    checks["no_consent_email_blocked"] = (
        no_consent_status == "cancelled"
    )

    # TEST 10: Customer opts out before sending

    opted_out_lead = create_test_lead(
        consent=True
    )

    opted_out_follow_up = create_test_follow_up(
        opted_out_lead["id"]
    )

    record_opt_out(opted_out_lead["id"])

    opted_out_status = process_follow_up(
        opted_out_follow_up
    )

    opted_out_record = get_follow_up(
        opted_out_follow_up["id"]
    )

    checks["opted_out_email_blocked"] = (
        opted_out_status in ["skipped", "cancelled"]
        and opted_out_record["status"] == "cancelled"
        and not opted_out_record.get("provider_message_id")
    )

    print("\n" + "=" * 60)
    print("FOLLOW-UP WORKER TEST SUMMARY")
    print("=" * 60)

    for name, passed in checks.items():

        status = "PASS" if passed else "FAIL"

        print(f"[{status}] {name}")

    passed_count = sum(checks.values())

    print(
        f"\nChecks passed: "
        f"{passed_count}/{len(checks)}"
    )

    print("\nGENERATED FOLLOW-UP MESSAGE:")
    print(record.get("message"))

    print("\nPROVIDER MESSAGE ID:")
    print(record.get("provider_message_id"))

    report = {
        "checks": checks,
        "passed_checks": passed_count,
        "total_checks": len(checks),
        "email_test_mode": EMAIL_TEST_MODE,
        "follow_up_record": record
    }

    with open(
        "follow_up_test_results.json",
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            report,
            file,
            indent=2,
            default=str
        )

    print(
        "\nResults saved to "
        "follow_up_test_results.json"
    )


if __name__ == "__main__":
    run_tests()
