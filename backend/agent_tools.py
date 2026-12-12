
from datetime import datetime, timezone
from database import supabase
from knowledge_base import get_services


def get_lead(lead_id):
    result = (
        supabase.table("leads")
        .select("*")
        .eq("id", lead_id)
        .limit(1)
        .execute()
    )

    if not result.data:
        raise ValueError("Lead not found.")

    return result.data[0]


def search_services(query="", demo_mode=False):
    services = get_services(demo_mode=demo_mode)

    query = query.lower().strip()

    matches = []

    for service in services:
        searchable = (
            service["name"] + " "
            + service["category"] + " "
            + service["description"]
        ).lower()

        if not query or query in searchable:
            matches.append(service)

    return {
        "success": True,
        "demo_mode": demo_mode,
        "services": matches
    }


def update_lead(
    lead_id,
    hiring_requirement=None,
    budget=None,
    timeline=None,
    decision_maker=None
):
    lead = get_lead(lead_id)

    if lead["opted_out"]:
        return {
            "success": False,
            "error": "Lead has opted out."
        }

    updates = {}

    if hiring_requirement:
        updates["hiring_requirement"] = hiring_requirement

    if budget is not None:
        if budget < 0:
            raise ValueError("Invalid budget.")
        updates["budget"] = budget

    if timeline:
        updates["timeline"] = timeline

    if decision_maker is not None:
        updates["decision_maker"] = decision_maker

    combined = {**lead, **updates}

    score = 0

    if combined.get("hiring_requirement"):
        score += 30

    if combined.get("budget") is not None:
        score += 25

    if combined.get("timeline"):
        score += 25

    if combined.get("decision_maker") is True:
        score += 20

    updates["lead_score"] = score

    if lead["status"] in [
        "new", "contacted", "qualified"
    ]:
        updates["status"] = (
            "qualified" if score >= 70
            else "contacted"
        )

    result = (
        supabase.table("leads")
        .update(updates)
        .eq("id", lead_id)
        .eq("opted_out", False)
        .execute()
    )

    return {
        "success": bool(result.data),
        "lead": result.data[0] if result.data else None
    }


def record_opt_out(lead_id):
    get_lead(lead_id)

    result = (
        supabase.table("leads")
        .update({
            "opted_out": True,
            "email_consent": False,
            "status": "opted_out"
        })
        .eq("id", lead_id)
        .execute()
    )

    if not result.data:
        return {
            "success": False,
            "error": "Opt-out update failed."
        }

    return {
        "success": True,
        "lead_id": lead_id,
        "opted_out": True,
        "message": "Opt-out recorded successfully."
    }


def escalate_to_human(
    lead_id,
    reason,
    priority="medium"
):
    lead = get_lead(lead_id)

    if lead["opted_out"]:
        return {
            "success": False,
            "error": "Lead has opted out."
        }

    if priority not in [
        "low", "medium", "high", "urgent"
    ]:
        priority = "medium"

    result = (
        supabase.table("escalations")
        .insert({
            "lead_id": lead_id,
            "reason": reason,
            "priority": priority,
            "status": "open"
        })
        .execute()
    )

    if not result.data:
        return {
            "success": False,
            "error": "Escalation failed."
        }

    return {
        "success": True,
        "escalation_id": result.data[0]["id"],
        "message": "Human review request created."
    }


def save_conversation(
    lead_id,
    role,
    message,
    channel="website"
):
    get_lead(lead_id)

    if role not in [
        "user", "assistant", "system", "tool"
    ]:
        raise ValueError("Invalid conversation role.")

    result = (
        supabase.table("conversations")
        .insert({
            "lead_id": lead_id,
            "role": role,
            "message": message,
            "channel": channel
        })
        .execute()
    )

    return {
        "success": bool(result.data)
    }


def get_conversation_history(lead_id, limit=20):
    get_lead(lead_id)

    result = (
        supabase.table("conversations")
        .select("role,message,created_at")
        .eq("lead_id", lead_id)
        .order("created_at", desc=True)
        .limit(limit)
        .execute()
    )

    return list(reversed(result.data or []))


if __name__ == "__main__":
    print("=" * 60)
    print("SALESPILOT AI - AGENT TOOLS")
    print("=" * 60)

    services = search_services(demo_mode=True)

    print("[OK] Service retrieval:", services["success"])
    print("[OK] Services found:", len(services["services"]))

    print("\nAvailable tools:")

    tools = [
        "get_lead",
        "search_services",
        "update_lead",
        "record_opt_out",
        "escalate_to_human",
        "save_conversation",
        "get_conversation_history"
    ]

    for tool in tools:
        print(f"[LOADED] {tool}")

    print("\nAgent tools module loaded successfully.")
