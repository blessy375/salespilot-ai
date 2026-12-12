import json

from collections import Counter
from datetime import datetime, timezone

from database import supabase


def fetch_records(table, columns="*"):

    records = []
    page_size = 500
    offset = 0

    while True:

        result = supabase.table(table) \
            .select(columns) \
            .order("id") \
            .range(offset, offset + page_size - 1) \
            .execute()

        batch = result.data or []
        records.extend(batch)

        if len(batch) < page_size:
            break

        offset += page_size

    return records


def get_sales_analytics(include_test=False):

    leads = fetch_records("leads")
    appointments = fetch_records("appointments")
    follow_ups = fetch_records("follow_ups")
    logs = fetch_records("agent_logs")
    escalations = fetch_records("escalations")

    # Separate demonstration data from real business data.

    if not include_test:
        leads = [
            lead for lead in leads
            if lead.get("source") != "test"
        ]

    lead_ids = {lead["id"] for lead in leads}

    appointments = [
        item for item in appointments
        if item.get("lead_id") in lead_ids
    ]

    follow_ups = [
        item for item in follow_ups
        if item.get("lead_id") in lead_ids
    ]

    logs = [
        item for item in logs
        if item.get("lead_id") in lead_ids
    ]

    escalations = [
        item for item in escalations
        if item.get("lead_id") in lead_ids
    ]

    # Sales funnel

    total_leads = len(leads)

    statuses = Counter(
        lead.get("status", "unknown")
        for lead in leads
    )

    qualified_leads = sum(
        1 for lead in leads
        if (lead.get("lead_score") or 0) >= 70
    )

    converted_leads = statuses.get("converted", 0)

    conversion_rate = (
        converted_leads / total_leads * 100
        if total_leads else 0
    )

    # Lead intent and objections

    intents = Counter()
    objections = Counter()
    hiring_demand = Counter()
    lost_reasons = Counter()
    sources = Counter()

    for lead in leads:

        if lead.get("intent"):
            intents[str(lead["intent"])] += 1

        if lead.get("hiring_requirement"):
            hiring_demand[
                str(lead["hiring_requirement"])
            ] += 1

        if lead.get("lost_reason"):
            lost_reasons[
                str(lead["lost_reason"])
            ] += 1

        sources[lead.get("source") or "unknown"] += 1

        for objection in lead.get("objections") or []:

            if isinstance(objection, dict):
                label = (
                    objection.get("type")
                    or objection.get("reason")
                    or str(objection)
                )
            else:
                label = str(objection)

            objections[str(label)] += 1

    # Appointment analytics

    appointment_statuses = Counter(
        item.get("status", "unknown")
        for item in appointments
    )

    # Follow-up analytics

    follow_up_statuses = Counter(
        item.get("status", "unknown")
        for item in follow_ups
    )

    # Escalation analytics

    escalation_statuses = Counter(
        item.get("status", "unknown")
        for item in escalations
    )

    # AI performance analytics

    response_logs = [
        log for log in logs
        if log.get("action") == "agent_response"
    ]

    tool_logs = [
        log for log in logs
        if log.get("action") == "tool_execution"
    ]

    total_requests = len(response_logs)

    successful_requests = sum(
        1 for log in response_logs
        if log.get("success")
    )

    failed_requests = (
        total_requests - successful_requests
    )

    latencies = [
        float(log["latency_ms"])
        for log in response_logs
        if log.get("latency_ms") is not None
    ]

    avg_latency = (
        sum(latencies) / len(latencies)
        if latencies else 0
    )

    input_tokens = sum(
        log.get("input_tokens") or 0
        for log in response_logs
    )

    output_tokens = sum(
        log.get("output_tokens") or 0
        for log in response_logs
    )

    known_costs = [
        float(log["cost_usd"])
        for log in response_logs
        if log.get("cost_usd") is not None
    ]

    total_cost = sum(known_costs)

    successful_tools = sum(
        1 for log in tool_logs
        if log.get("success")
    )

    model_usage = Counter(
        log.get("model") or "unknown"
        for log in response_logs
    )

    # Operational unit economics

    cost_per_lead = (
        total_cost / total_leads
        if total_leads else 0
    )

    cost_per_conversion = (
        total_cost / converted_leads
        if converted_leads else None
    )

    # Consolidated analytics

    return {
        "generated_at": datetime.now(
            timezone.utc
        ).isoformat(),

        "data_mode": (
            "includes_test_data"
            if include_test
            else "excludes_test_data"
        ),

        "sales_funnel": {
            "total_leads": total_leads,
            "new_leads": statuses.get("new", 0),
            "contacted_leads": statuses.get(
                "contacted", 0
            ),
            "qualified_leads": qualified_leads,
            "negotiation_leads": statuses.get(
                "negotiation", 0
            ),
            "converted_leads": converted_leads,
            "lost_leads": statuses.get("lost", 0),
            "opted_out_leads": statuses.get(
                "opted_out", 0
            ),
            "conversion_rate": round(
                conversion_rate, 2
            ),
            "status_distribution": dict(statuses)
        },

        "customer_insights": {
            "lead_intents": dict(intents),
            "common_objections": dict(objections),
            "hiring_demand": dict(hiring_demand),
            "lost_reasons": dict(lost_reasons),
            "lead_sources": dict(sources)
        },

        "appointments": {
            "total": len(appointments),
            "confirmed": appointment_statuses.get(
                "confirmed", 0
            ),
            "pending": appointment_statuses.get(
                "pending", 0
            ),
            "status_distribution": dict(
                appointment_statuses
            )
        },

        "follow_ups": {
            "total": len(follow_ups),
            "pending": follow_up_statuses.get(
                "pending", 0
            ),
            "sent": follow_up_statuses.get(
                "sent", 0
            ),
            "cancelled": follow_up_statuses.get(
                "cancelled", 0
            ),
            "failed": follow_up_statuses.get(
                "failed", 0
            )
        },

        "escalations": {
            "total": len(escalations),
            "open": escalation_statuses.get(
                "open", 0
            ),
            "resolved": escalation_statuses.get(
                "resolved", 0
            )
        },

        "ai_performance": {
            "total_requests": total_requests,
            "successful_requests": successful_requests,
            "failed_requests": failed_requests,
            "success_rate": round(
                successful_requests / total_requests * 100,
                2
            ) if total_requests else 0,
            "average_latency_ms": round(
                avg_latency, 2
            ),
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "total_tokens": input_tokens + output_tokens,
            "total_tool_executions": len(tool_logs),
            "successful_tools": successful_tools,
            "failed_tools": len(tool_logs) - successful_tools,
            "tool_success_rate": round(
                successful_tools / len(tool_logs) * 100,
                2
            ) if tool_logs else 0,
            "model_usage": dict(model_usage)
        },

        "unit_economics": {
            "known_estimated_cost_usd": round(
                total_cost, 8
            ),
            "requests_with_known_cost": len(known_costs),
            "requests_with_unknown_cost": (
                total_requests - len(known_costs)
            ),
            "estimated_cost_per_lead_usd": round(
                cost_per_lead, 8
            ) if known_costs else None,
            "estimated_cost_per_conversion_usd": round(
                cost_per_conversion, 8
            ) if (
                cost_per_conversion is not None
                and known_costs
            ) else None
        }
    }


if __name__ == "__main__":

    print("=" * 60)
    print("SALESPILOT AI - SALES ANALYTICS")
    print("=" * 60)

    analytics = get_sales_analytics(
        include_test=True
    )

    print(json.dumps(
        analytics,
        indent=2,
        default=str
    ))

    with open(
        "sales_analytics_results.json",
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            analytics,
            file,
            indent=2,
            default=str
        )

    print("\nSales analytics generated successfully.")
    print("Results saved to sales_analytics_results.json")