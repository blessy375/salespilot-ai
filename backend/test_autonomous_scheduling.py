
import json
from uuid import uuid4
from datetime import datetime, timezone, timedelta

from database import supabase
from autonomous_agent import run_agent
from agent_tools import get_lead


def run_tests():

    print("=" * 60)
    print("SALESPILOT AI - AUTONOMOUS SCHEDULING TEST")
    print("=" * 60)

    result = supabase.table("leads").insert({
        "name": "Autonomous Scheduling Customer",
        "email": f"booking-{uuid4().hex[:8]}@example.com",
        "company": "Demo Technologies",
        "industry": "Information Technology",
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

    ist = timezone(timedelta(hours=5, minutes=30))

    appointment_time = (
        datetime.now(ist) + timedelta(days=2)
    ).replace(
        hour=11,
        minute=0,
        second=0,
        microsecond=0
    )

    scenarios = [
        {
            "name": "Autonomous consultation request",
            "message": (
                "I confirm that I want a recruitment consultation "
                f"on {appointment_time.isoformat()}. "
                "Please schedule it."
            ),
            "expected_tool": "request_consultation"
        },
        {
            "name": "Autonomous follow-up",
            "message": (
                "I need some time to discuss this with my team. "
                "Please follow up with me by email after 48 hours."
            ),
            "expected_tool": "plan_follow_up"
        },
        {
            "name": "Customer opt-out",
            "message": (
                "I have changed my mind. "
                "Do not contact me again."
            ),
            "expected_tool": "stop_communication"
        }
    ]

    results = []
    checks = {}

    for index, scenario in enumerate(scenarios, 1):

        print("\n" + "=" * 60)
        print(f"TEST {index}: {scenario['name']}")
        print("=" * 60)

        print("CUSTOMER:", scenario["message"])

        response = run_agent(
            lead_id,
            scenario["message"]
        )

        print("\nAGENT RESPONSE:")
        print(response.get("response"))

        tools = response.get("tools_executed", [])

        print("\nTOOLS EXECUTED:")
        print(json.dumps(tools, indent=2))

        tool_success = any(
            tool["tool"] == scenario["expected_tool"]
            and tool["success"]
            for tool in tools
        )

        checks[scenario["name"]] = (
            response.get("success", False)
            and tool_success
        )

        results.append({
            "scenario": scenario["name"],
            "result": response
        })

    # Verify actual database records

    appointments = (
        supabase.table("appointments")
        .select("*")
        .eq("lead_id", lead_id)
        .execute()
    ).data or []

    follow_ups = (
        supabase.table("follow_ups")
        .select("*")
        .eq("lead_id", lead_id)
        .execute()
    ).data or []

    lead = get_lead(lead_id)

    checks["appointment_created"] = len(appointments) == 1

    checks["appointment_pending"] = (
        len(appointments) == 1
        and appointments[0]["status"] == "pending"
    )

    checks["appointment_time_correct"] = (
        len(appointments) == 1
        and datetime.fromisoformat(
            appointments[0]["scheduled_at"].replace("Z", "+00:00")
        ) == appointment_time
    )

    checks["follow_up_created"] = len(follow_ups) == 1

    checks["follow_up_cancelled_after_opt_out"] = (
        bool(follow_ups)
        and all(
            item["status"] == "cancelled"
            for item in follow_ups
        )
    )

    checks["customer_opted_out"] = (
        lead["opted_out"] is True
    )

    checks["email_consent_disabled"] = (
        lead["email_consent"] is False
    )

    checks["final_lead_status_correct"] = (
        lead["status"] == "opted_out"
    )

    print("\n" + "=" * 60)
    print("AUTONOMOUS SCHEDULING TEST SUMMARY")
    print("=" * 60)

    for name, passed in checks.items():

        status = "PASS" if passed else "FAIL"

        print(f"[{status}] {name}")

    passed_count = sum(checks.values())

    print(
        f"\nChecks passed: "
        f"{passed_count}/{len(checks)}"
    )

    report = {
        "lead_id": lead_id,
        "checks": checks,
        "passed_checks": passed_count,
        "total_checks": len(checks),
        "results": results,
        "appointments": appointments,
        "follow_ups": follow_ups,
        "final_lead": lead
    }

    with open(
        "autonomous_scheduling_results.json",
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
        "autonomous_scheduling_results.json"
    )


if __name__ == "__main__":
    run_tests()
