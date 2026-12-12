import time

from logging_service import run_logged_agent
from intelligence_service import extract_customer_intelligence
from agent_tools import get_lead


def process_customer_message(lead_id: str, message: str):

    start_time = time.perf_counter()

    try:

        if not message or not message.strip():
            return {
                "success": False,
                "error": "Message cannot be empty."
            }

        # Step 1: Execute autonomous AI agent
        # and record performance metrics.

        response = run_logged_agent(
            lead_id,
            message.strip()
        )

        if not response.get("success"):
            return response

        # Step 2: Retrieve current lead state.

        lead = get_lead(lead_id)

        # Step 3: Extract customer intelligence.

        if lead.get("opted_out"):

            intelligence = {
                "success": True,
                "status": "skipped_opted_out"
            }

        else:

            intelligence = extract_customer_intelligence(
                lead_id
            )

        # Step 4: Retrieve updated customer profile.

        updated_lead = get_lead(lead_id)

        # Step 5: Consolidate response.

        response["customer_intelligence"] = {
            "success": intelligence.get("success", False),
            "intent": updated_lead.get("intent"),
            "objections": updated_lead.get("objections") or [],
            "summary": updated_lead.get("summary"),
            "lost_reason": updated_lead.get("lost_reason")
        }

        response["lead_profile"] = {
            "id": updated_lead["id"],
            "name": updated_lead.get("name"),
            "company": updated_lead.get("company"),
            "hiring_requirement": updated_lead.get(
                "hiring_requirement"
            ),
            "budget": updated_lead.get("budget"),
            "timeline": updated_lead.get("timeline"),
            "decision_maker": updated_lead.get(
                "decision_maker"
            ),
            "lead_score": updated_lead.get("lead_score"),
            "status": updated_lead.get("status"),
            "email_consent": updated_lead.get(
                "email_consent"
            ),
            "opted_out": updated_lead.get("opted_out")
        }

        response["total_processing_time_ms"] = round(
            (time.perf_counter() - start_time) * 1000,
            2
        )

        return response

    except Exception as error:

        return {
            "success": False,
            "error": type(error).__name__,
            "response": (
                "A temporary processing issue occurred. "
                "Some actions may already have completed."
            ),
            "total_processing_time_ms": round(
                (time.perf_counter() - start_time) * 1000,
                2
            )
        }


if __name__ == "__main__":

    print("=" * 60)
    print("SALESPILOT AI - UNIFIED SALES AGENT")
    print("=" * 60)

    print("[LOADED] Autonomous conversation engine")
    print("[LOADED] Persistent conversation memory")
    print("[LOADED] Lead qualification")
    print("[LOADED] Business knowledge retrieval")
    print("[LOADED] Google Calendar booking")
    print("[LOADED] Follow-up scheduling")
    print("[LOADED] Human escalation")
    print("[LOADED] Performance logging")
    print("[LOADED] Customer intelligence")
    print("[LOADED] Opt-out protection")

    print("\nUnified sales agent loaded successfully.")