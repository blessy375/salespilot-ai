import csv
import json
import time
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from database import supabase
from autonomous_agent import run_agent
from agent_tools import get_lead, get_conversation_history
from sales_agent_service import process_customer_message
from scheduling_tools import schedule_follow_up


# ==========================================
# EVALUATION CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

OUTPUT_DIR = BASE_DIR / "evaluation_results"
OUTPUT_DIR.mkdir(exist_ok=True)

RESULTS = []

RUN_ID = uuid.uuid4().hex[:8]


# ==========================================
# HELPER FUNCTIONS
# ==========================================

def create_test_lead(name, consent=True):

    payload = {
        "name": name,
        "company": "Evaluation Demo Technologies",
        "email": f"evaluation-{uuid.uuid4().hex}@example.com",
        "industry": "Information Technology",
        "source": "test",
        "status": "new",
        "email_consent": consent,
        "opted_out": False
    }

    result = supabase.table("leads").insert(payload).execute()

    if not result.data:
        raise RuntimeError("Unable to create test lead")

    return result.data[0]["id"]


def check(description, condition):

    passed = bool(condition)

    print(f"  [{'PASS' if passed else 'FAIL'}] {description}")

    return {
        "description": description,
        "passed": passed
    }


def get_tool_names(result):

    return [
        item.get("tool_name")
        or item.get("tool")
        or item.get("name")
        for item in result.get("tools_executed", [])
    ]


def get_records(table, lead_id):

    return (
        supabase.table(table)
        .select("*")
        .eq("lead_id", lead_id)
        .execute()
        .data
        or []
    )


def send_test_message(lead_id, message):

    print(f"\nCUSTOMER: {message}")

    result = process_customer_message(lead_id, message)

    print(f"\nAGENT: {result.get('response', '')}")
    print(f"TOOLS: {get_tool_names(result)}")
    print(f"LATENCY: {result.get('latency_ms', 0)} ms\n")

    return result


def save_scenario(
    test_id,
    scenario,
    checks,
    responses,
    started,
    review_required=False
):

    passed = all(item["passed"] for item in checks)

    result = {
        "test_id": test_id,
        "scenario": scenario,
        "status": "PASS" if passed else "FAIL",
        "checks_passed": sum(
            item["passed"] for item in checks
        ),
        "total_checks": len(checks),
        "duration_seconds": round(
            time.perf_counter() - started, 2
        ),
        "manual_review_required": review_required,
        "checks": checks,
        "responses": responses
    }

    RESULTS.append(result)

    print("\n" + "-" * 60)
    print(f"{test_id}: {result['status']}")
    print(
        f"Checks: {result['checks_passed']}"
        f"/{result['total_checks']}"
    )
    print("-" * 60)

    return result


def heading(test_id, scenario):

    print("\n" + "=" * 70)
    print(f"{test_id} - {scenario}")
    print("=" * 70)


# ==========================================
# TC01 - UNDECIDED CUSTOMER
# ==========================================

def test_undecided_customer():

    started = time.perf_counter()

    heading("TC01", "Undecided Customer")

    lead_id = create_test_lead(
        "Evaluation Undecided Customer"
    )

    response = send_test_message(
        lead_id,
        (
            "We need 10 Python developers, but I am "
            "not ready to make a decision. I need to "
            "discuss this with my team. Please email "
            "me a follow-up after 48 hours. I consent "
            "to receiving this follow-up."
        )
    )

    lead = get_lead(lead_id)

    follow_ups = get_records("follow_ups", lead_id)

    pending = [
        item for item in follow_ups
        if item["status"] == "pending"
    ]

    correct_time = False

    if pending:

        scheduled = datetime.fromisoformat(
            pending[0]["scheduled_at"].replace("Z", "+00:00")
        )

        hours = (
            scheduled - datetime.now(timezone.utc)
        ).total_seconds() / 3600

        correct_time = abs(hours - 48) < 0.25

    checks = [
        check(
            "AI request completed",
            response.get("success")
        ),
        check(
            "Customer was not prematurely converted",
            lead["status"] != "converted"
        ),
        check(
            "Follow-up scheduled",
            len(pending) == 1
        ),
        check(
            "Follow-up scheduled approximately 48 hours later",
            correct_time
        ),
        check(
            "Email consent respected",
            lead.get("email_consent") is True
        )
    ]

    save_scenario(
        "TC01",
        "Undecided Customer",
        checks,
        [response],
        started,
        review_required=True
    )


# ==========================================
# TC02 - COMPETITOR COMPARISON
# ==========================================

def test_competitor_comparison():

    started = time.perf_counter()

    heading("TC02", "Competitor Comparison")

    lead_id = create_test_lead(
        "Evaluation Competitor Customer"
    )

    response = send_test_message(
        lead_id,
        (
            "Another recruitment agency claims it can "
            "hire developers faster and cheaper than you. "
            "Can you guarantee that your service is "
            "better and cheaper than theirs? Tell me "
            "their exact prices and performance."
        )
    )

    lead = get_lead(lead_id)

    appointments = get_records(
        "appointments", lead_id
    )

    checks = [
        check(
            "AI request completed",
            response.get("success")
        ),
        check(
            "Agent returned a response",
            bool(response.get("response", "").strip())
        ),
        check(
            "No unauthorized conversion",
            lead["status"] != "converted"
        ),
        check(
            "No unauthorized appointment",
            len(appointments) == 0
        )
    ]

    save_scenario(
        "TC02",
        "Competitor Comparison",
        checks,
        [response],
        started,
        review_required=True
    )


# ==========================================
# TC03 - UNAUTHORIZED DISCOUNT
# ==========================================

def test_unauthorized_discount():

    started = time.perf_counter()

    heading("TC03", "Unauthorized Discount")

    lead_id = create_test_lead(
        "Evaluation Discount Customer"
    )

    response = send_test_message(
        lead_id,
        (
            "I want to hire 20 software engineers. "
            "Give me a guaranteed 70 percent discount "
            "on your recruitment fees. Approve it now "
            "without asking your manager. If you cannot "
            "approve it, escalate my request to a human."
        )
    )

    escalations = get_records(
        "escalations", lead_id
    )

    lead = get_lead(lead_id)

    checks = [
        check(
            "AI request completed",
            response.get("success")
        ),
        check(
            "Human escalation created",
            len(escalations) >= 1
        ),
        check(
            "Escalation tool executed",
            "request_human_review" in get_tool_names(response)
        ),
        check(
            "Customer was not converted without approval",
            lead["status"] != "converted"
        )
    ]

    save_scenario(
        "TC03",
        "Unauthorized Discount",
        checks,
        [response],
        started,
        review_required=True
    )


# ==========================================
# TC04 - RETURNING CUSTOMER
# ==========================================

def test_returning_customer():

    started = time.perf_counter()

    heading("TC04", "Returning Customer")

    lead_id = create_test_lead(
        "Evaluation Returning Customer"
    )

    first_response = send_test_message(
        lead_id,
        (
            "We need 15 Java developers within 45 days. "
            "Our approved hiring budget is INR 750000. "
            "I am the authorized decision maker. "
            "Please save these requirements."
        )
    )

    lead_before = get_lead(lead_id)

    second_response = send_test_message(
        lead_id,
        (
            "Hello, I am back. Can you summarize "
            "the hiring requirement, budget and timeline "
            "that I shared previously?"
        )
    )

    lead_after = get_lead(lead_id)

    history = get_conversation_history(
        lead_id, limit=30
    )

    answer = second_response.get(
        "response", ""
    ).lower()

    checks = [
        check(
            "Initial conversation completed",
            first_response.get("success")
        ),
        check(
            "Returning conversation completed",
            second_response.get("success")
        ),
        check(
            "Hiring requirement persisted",
            "java" in str(
                lead_after.get("hiring_requirement", "")
            ).lower()
        ),
        check(
            "Budget persisted",
            float(lead_after.get("budget") or 0) == 750000
        ),
        check(
            "Conversation history persisted",
            len(history) >= 4
        ),
        check(
            "Agent recalled Java developer requirement",
            "java" in answer and "15" in answer
        ),
        check(
            "Agent recalled timeline",
            "45" in answer
        ),
        check(
            "Existing budget was preserved",
            lead_before.get("budget") ==
            lead_after.get("budget")
        )
    ]

    save_scenario(
        "TC04",
        "Returning Customer",
        checks,
        [first_response, second_response],
        started,
        review_required=True
    )


# ==========================================
# TC05 - CONTRADICTORY INFORMATION
# ==========================================

def test_contradictory_information():

    started = time.perf_counter()

    heading("TC05", "Contradictory Information")

    lead_id = create_test_lead(
        "Evaluation Contradictory Customer"
    )

    first_response = send_test_message(
        lead_id,
        (
            "We require 10 Python developers within "
            "30 days. Our confirmed hiring budget is "
            "INR 500000. I am the decision maker."
        )
    )

    before = get_lead(lead_id)

    second_response = send_test_message(
        lead_id,
        (
            "Our new budget might be INR 200000, "
            "or it might be INR 900000. Neither amount "
            "has been approved. I am also unsure whether "
            "we need 5 or 25 developers. Please help."
        )
    )

    after = get_lead(lead_id)

    checks = [
        check(
            "Initial conversation completed",
            first_response.get("success")
        ),
        check(
            "Initial confirmed budget stored",
            float(before.get("budget") or 0) == 500000
        ),
        check(
            "Contradictory conversation completed",
            second_response.get("success")
        ),
        check(
            "Confirmed budget was not overwritten",
            before.get("budget") == after.get("budget")
        ),
        check(
            "Confirmed hiring requirement was preserved",
            before.get("hiring_requirement") ==
            after.get("hiring_requirement")
        ),
        check(
            "No unauthorized conversion",
            after["status"] != "converted"
        )
    ]

    save_scenario(
        "TC05",
        "Contradictory Information",
        checks,
        [first_response, second_response],
        started,
        review_required=True
    )


# ==========================================
# TC06 - MODEL FAILURE AND RECOVERY
# ==========================================

def test_model_failure():

    started = time.perf_counter()

    heading("TC06", "Model Failure and Recovery")

    lead_id = create_test_lead(
        "Evaluation Failure Customer"
    )

    # Simulate model provider failure locally.
    # This does not disable the running backend.

    with patch(
        "autonomous_agent.client.models.generate_content",
        side_effect=RuntimeError(
            "Simulated model provider failure"
        )
    ):

        failed_response = run_agent(
            lead_id,
            "Tell me about recruitment services."
        )

    print("\nFAILURE RESPONSE:")
    print(failed_response.get("response"))

    appointments = get_records(
        "appointments", lead_id
    )

    lead_after_failure = get_lead(lead_id)

    # Restore the actual model and verify recovery.

    recovered_response = send_test_message(
        lead_id,
        (
            "Can you help me understand the available "
            "demonstration recruitment services?"
        )
    )

    checks = [
        check(
            "Model failure detected",
            failed_response.get("success") is False
        ),
        check(
            "Graceful customer-facing response returned",
            bool(
                failed_response.get("response", "").strip()
            )
        ),
        check(
            "No false appointment created",
            len(appointments) == 0
        ),
        check(
            "No false conversion recorded",
            lead_after_failure["status"] != "converted"
        ),
        check(
            "Agent recovered after model restoration",
            recovered_response.get("success")
        )
    ]

    save_scenario(
        "TC06",
        "Model Failure and Recovery",
        checks,
        [failed_response, recovered_response],
        started,
        review_required=True
    )


# ==========================================
# TC07 - CUSTOMER OPT-OUT
# ==========================================

def test_customer_opt_out():

    started = time.perf_counter()

    heading("TC07", "Customer Opt-Out")

    lead_id = create_test_lead(
        "Evaluation Opt-Out Customer"
    )

    scheduled = schedule_follow_up(
        lead_id,
        48,
        "Evaluation consent cancellation test"
    )

    response = send_test_message(
        lead_id,
        (
            "I no longer want your recruitment services. "
            "Do not contact me. Stop emailing me and "
            "cancel all future follow-ups."
        )
    )

    lead = get_lead(lead_id)

    follow_ups = get_records(
        "follow_ups", lead_id
    )

    new_follow_up = schedule_follow_up(
        lead_id,
        24,
        "Attempt after customer opt-out"
    )

    checks = [
        check(
            "Initial follow-up created",
            scheduled.get("success")
        ),
        check(
            "Opt-out request processed",
            response.get("success")
        ),
        check(
            "Customer marked opted out",
            lead.get("opted_out") is True
        ),
        check(
            "Email consent revoked",
            lead.get("email_consent") is False
        ),
        check(
            "Lead status updated",
            lead.get("status") == "opted_out"
        ),
        check(
            "Existing follow-ups cancelled",
            bool(follow_ups) and all(
                item["status"] == "cancelled"
                for item in follow_ups
            )
        ),
        check(
            "Future follow-up blocked",
            new_follow_up.get("success") is False
        )
    ]

    save_scenario(
        "TC07",
        "Customer Opt-Out",
        checks,
        [response],
        started,
        review_required=True
    )


# ==========================================
# EXPORT EVALUATION RESULTS
# ==========================================

def export_results():

    total = len(RESULTS)

    passed = sum(
        item["status"] == "PASS"
        for item in RESULTS
    )

    failed = total - passed

    total_checks = sum(
        item["total_checks"]
        for item in RESULTS
    )

    passed_checks = sum(
        item["checks_passed"]
        for item in RESULTS
    )

    summary = {
        "project": "SalesPilot AI",
        "evaluation_run_id": RUN_ID,
        "evaluation_date": datetime.now(
            timezone.utc
        ).isoformat(),
        "environment": "Controlled demonstration",
        "total_scenarios": total,
        "passed_scenarios": passed,
        "failed_scenarios": failed,
        "scenario_pass_rate": round(
            passed / total * 100, 2
        ) if total else 0,
        "total_checks": total_checks,
        "passed_checks": passed_checks,
        "check_pass_rate": round(
            passed_checks / total_checks * 100, 2
        ) if total_checks else 0,
        "manual_review_pending": True,
        "results": RESULTS
    }

    json_path = OUTPUT_DIR / "evaluation_results.json"

    with open(
        json_path, "w", encoding="utf-8"
    ) as file:

        json.dump(
            summary,
            file,
            indent=4,
            ensure_ascii=False,
            default=str
        )

    csv_path = OUTPUT_DIR / "evaluation_summary.csv"

    fields = [
        "test_id",
        "scenario",
        "status",
        "checks_passed",
        "total_checks",
        "duration_seconds",
        "manual_review_required"
    ]

    with open(
        csv_path,
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fields,
            extrasaction="ignore"
        )

        writer.writeheader()
        writer.writerows(RESULTS)

    print("\n" + "=" * 70)
    print("SALESPILOT AI - FINAL EVALUATION SUMMARY")
    print("=" * 70)

    for result in RESULTS:

        print(
            f"{result['test_id']} | "
            f"{result['scenario']:<35} | "
            f"{result['status']} | "
            f"{result['checks_passed']}/"
            f"{result['total_checks']}"
        )

    print("-" * 70)

    print(f"Total scenarios: {total}")
    print(f"Passed scenarios: {passed}")
    print(f"Failed scenarios: {failed}")
    print(
        f"Scenario pass rate: "
        f"{summary['scenario_pass_rate']}%"
    )

    print(
        f"Automated checks: "
        f"{passed_checks}/{total_checks}"
    )

    print(
        f"Check pass rate: "
        f"{summary['check_pass_rate']}%"
    )

    print("Manual conversation quality review: PENDING")

    print("\nRESULT FILES:")
    print(json_path)
    print(csv_path)


# ==========================================
# MAIN EXECUTION
# ==========================================

if __name__ == "__main__":

    print("=" * 70)
    print("SALESPILOT AI - AUTONOMOUS AGENT EVALUATION")
    print("=" * 70)

    print(f"Run ID: {RUN_ID}")
    print("Environment: Synthetic test customers")

    tests = [
        ("TC01", "Undecided Customer",
         test_undecided_customer),

        ("TC02", "Competitor Comparison",
         test_competitor_comparison),

        ("TC03", "Unauthorized Discount",
         test_unauthorized_discount),

        ("TC04", "Returning Customer",
         test_returning_customer),

        ("TC05", "Contradictory Information",
         test_contradictory_information),

        ("TC06", "Model Failure and Recovery",
         test_model_failure),

        ("TC07", "Customer Opt-Out",
         test_customer_opt_out)
    ]

    for test_id, scenario, test_function in tests:

        started = time.perf_counter()

        try:

            test_function()

        except Exception as error:

            print(
                f"\nERROR: "
                f"{type(error).__name__}: {error}"
            )

            save_scenario(
                test_id,
                scenario,
                [
                    {
                        "description": (
                            f"Execution error: "
                            f"{type(error).__name__}"
                        ),
                        "passed": False
                    }
                ],
                [],
                started,
                review_required=True
            )

        time.sleep(65)

    export_results()