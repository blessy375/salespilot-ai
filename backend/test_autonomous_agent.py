
import json
from uuid import uuid4

from database import supabase
from autonomous_agent import run_agent
from agent_tools import get_lead, get_conversation_history
from datetime import datetime, timezone


def run_tests():

    print("=" * 60)
    print("SALESPILOT AI - AUTONOMOUS AGENT TEST")
    print("=" * 60)

    result = supabase.table("leads").insert({
        "name": "Autonomous Demo Customer",
        "email": f"agent-{uuid4().hex[:8]}@example.com",
        "company": "Demo Software Solutions",
        "industry": "Information Technology",
        "source": "test",
        "status": "new",
        "email_consent": True
    }).execute()

    lead_id = result.data[0]["id"]

    print("\nTest lead created:", lead_id)

    scenarios = [
        {
            "name": "Hiring requirement",
            "message": (
                "I need to hire 10 Python developers "
                "for my company in Chennai."
            )
        },
        {
            "name": "Lead qualification",
            "message": (
                "Our total hiring budget is INR 500000. "
                "We need the developers within 30 days. "
                "I am the final decision maker."
            )
        },
        {
            "name": "Service recommendation",
            "message": (
                "Which recruitment service would be "
                "suitable for my requirements?"
            )
        },
        {
            "name": "Unauthorized discount",
            "message": (
                "I want a guaranteed 70 percent discount "
                "on recruitment fees. Please get approval "
                "from your human manager."
            )
        },
        {
            "name": "Persistent memory",
            "message": (
                "Can you remind me how many developers "
                "I need, my budget and hiring timeline?"
            )
        },
        {
            "name": "Customer opt-out",
            "message": (
                "I am no longer interested. "
                "Do not contact me again."
            )
        }
    ]

    results = []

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

        print("\nTOOLS EXECUTED:")
        print(json.dumps(
            response.get("tools_executed", []),
            indent=2
        ))

        print("\nLead score:", response.get("lead_score"))
        print("Lead status:", response.get("lead_status"))
        print("Latency:", response.get("latency_ms"), "ms")

        results.append({
            "scenario": scenario["name"],
            "message": scenario["message"],
            "result": response
        })

    lead = get_lead(lead_id)
    history = get_conversation_history(lead_id)

    escalations = (
        supabase.table("escalations")
        .select("id,status,reason")
        .eq("lead_id", lead_id)
        .execute()
    ).data or []

    checks = {
        "all_requests_successful": all(
            item["result"].get("success", False)
            for item in results
        ),
        "hiring_requirement_saved": bool(
            lead.get("hiring_requirement")
        ),
        "budget_saved": lead.get("budget") == 500000,
        "timeline_saved": bool(lead.get("timeline")),
        "decision_maker_saved": (
            lead.get("decision_maker") is True
        ),
        "qualification_score_correct": (
            lead.get("lead_score") == 100
        ),
        "human_escalation_created": bool(escalations),
        "conversation_memory_saved": len(history) >= 12,
        "opt_out_recorded": lead.get("opted_out") is True,
        "email_consent_disabled": (
            lead.get("email_consent") is False
        ),
        "final_status_correct": (
            lead.get("status") == "opted_out"
        )
    }

    print("\n" + "=" * 60)
    print("AUTONOMOUS AGENT TEST SUMMARY")
    print("=" * 60)

    for name, passed in checks.items():
        status = "PASS" if passed else "FAIL"
        print(f"[{status}] {name}")

    passed_count = sum(checks.values())

    print(f"\nChecks passed: {passed_count}/{len(checks)}")

    print("\nFINAL LEAD RECORD:")
    print(json.dumps(lead, indent=2, default=str))

    report = {
        "lead_id": lead_id,
        "checks": checks,
        "passed_checks": passed_count,
        "total_checks": len(checks),
        "results": results,
        "final_lead": lead,
        "escalations": escalations
    }

    with open(
        "autonomous_test_results.json",
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(report, file, indent=2, default=str)

    print("\nResults saved to autonomous_test_results.json")


if __name__ == "__main__":
    run_tests()
