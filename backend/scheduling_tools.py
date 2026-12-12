
from datetime import datetime, timezone, timedelta
from database import supabase
from agent_tools import get_lead


# ==========================================
# DATETIME PARSER
# ==========================================

def parse_datetime(value: str):
    dt = datetime.fromisoformat(
        value.replace("Z", "+00:00")
    )

    if dt.tzinfo is None:
        raise ValueError(
            "Datetime must include timezone."
        )

    return dt.astimezone(timezone.utc)


# ==========================================
# CONSULTATION BOOKING
# ==========================================

def book_consultation(
    lead_id: str,
    scheduled_at: str,
    notes: str = ""
):
    lead = get_lead(lead_id)

    if lead["opted_out"]:
        return {
            "success": False,
            "error": "Customer has opted out."
        }

    if lead.get("source") != "test":
        return {
            "success": False,
            "error": "Only synthetic test bookings are enabled."
        }

    try:
        appointment_time = parse_datetime(scheduled_at)

    except (ValueError, TypeError, AttributeError):
        return {
            "success": False,
            "error": "Invalid appointment datetime."
        }

    if appointment_time <= datetime.now(timezone.utc):
        return {
            "success": False,
            "error": "Appointment must be in the future."
        }

    # Check for existing active appointments

    existing = (
        supabase.table("appointments")
        .select("*")
        .eq("lead_id", lead_id)
        .in_("status", ["pending", "confirmed"])
        .execute()
    ).data or []

    # Retrieve existing appointment for safe retry

    if existing:

        for appointment in existing:

            existing_time = parse_datetime(
                appointment["scheduled_at"]
            )

            if existing_time == appointment_time:

                return {
                    "success": True,
                    "appointment_id": appointment["id"],
                    "scheduled_at": appointment["scheduled_at"],
                    "status": appointment["status"],
                    "calendar_event_id": appointment.get(
                        "calendar_event_id"
                    ),
                    "message": (
                        "Existing appointment retrieved."
                    )
                }

        # Prevent duplicate or conflicting bookings

        return {
            "success": False,
            "error": (
                "An active appointment exists at a different time."
            ),
            "appointment": existing[0]
        }

    # Create a new pending appointment

    result = (
        supabase.table("appointments")
        .insert({
            "lead_id": lead_id,
            "title": "Recruitment Consultation",
            "scheduled_at": appointment_time.isoformat(),
            "duration_minutes": 30,
            "timezone": "Asia/Kolkata",
            "notes": notes,
            "status": "pending"
        })
        .execute()
    )

    if not result.data:
        return {
            "success": False,
            "error": "Appointment request failed."
        }

    return {
        "success": True,
        "appointment_id": result.data[0]["id"],
        "scheduled_at": appointment_time.isoformat(),
        "status": "pending",
        "message": (
            "Consultation requested. "
            "Calendar confirmation is pending."
        )
    }


# ==========================================
# AUTONOMOUS FOLLOW-UP SCHEDULING
# ==========================================

def schedule_follow_up(
    lead_id: str,
    delay_hours: int,
    reason: str
):
    lead = get_lead(lead_id)

    if lead["opted_out"]:
        return {
            "success": False,
            "error": "Customer has opted out."
        }

    if not lead["email_consent"]:
        return {
            "success": False,
            "error": "Email consent is unavailable."
        }

    if not lead.get("email"):
        return {
            "success": False,
            "error": "Customer email is unavailable."
        }

    if lead["status"] in ["converted", "lost"]:
        return {
            "success": False,
            "error": "Lead is no longer active."
        }

    if not 1 <= delay_hours <= 168:
        return {
            "success": False,
            "error": "Delay must be between 1 and 168 hours."
        }

    # Prevent duplicate active follow-ups

    existing = (
        supabase.table("follow_ups")
        .select("id")
        .eq("lead_id", lead_id)
        .in_("status", ["pending", "processing"])
        .execute()
    ).data or []

    if existing:
        return {
            "success": False,
            "error": "An active follow-up already exists."
        }

    scheduled_at = (
        datetime.now(timezone.utc)
        + timedelta(hours=delay_hours)
    ).isoformat()

    result = (
        supabase.table("follow_ups")
        .insert({
            "lead_id": lead_id,
            "scheduled_at": scheduled_at,
            "channel": "email",
            "reason": reason,
            "status": "pending",
            "context": {
                "hiring_requirement": lead.get(
                    "hiring_requirement"
                ),
                "budget": lead.get("budget"),
                "timeline": lead.get("timeline"),
                "lead_score": lead.get("lead_score"),
                "source": lead.get("source")
            }
        })
        .execute()
    )

    if not result.data:
        return {
            "success": False,
            "error": "Follow-up scheduling failed."
        }

    return {
        "success": True,
        "follow_up_id": result.data[0]["id"],
        "scheduled_at": scheduled_at,
        "channel": "email",
        "status": "pending"
    }


# ==========================================
# CANCEL FOLLOW-UPS
# ==========================================

def cancel_follow_ups(lead_id: str):

    get_lead(lead_id)

    result = (
        supabase.table("follow_ups")
        .update({"status": "cancelled"})
        .eq("lead_id", lead_id)
        .eq("status", "pending")
        .execute()
    )

    return {
        "success": True,
        "cancelled_count": len(result.data or [])
    }


# ==========================================
# MODULE VERIFICATION
# ==========================================

if __name__ == "__main__":

    print("=" * 60)
    print("SALESPILOT AI - SCHEDULING TOOLS")
    print("=" * 60)

    print("[LOADED] book_consultation")
    print("[LOADED] schedule_follow_up")
    print("[LOADED] cancel_follow_ups")

    print("[ENABLED] Existing appointment retry")
    print("[ENABLED] Sequential duplicate booking prevention")
    print("[ENABLED] Customer consent validation")
    print("[ENABLED] Synthetic booking protection")

    print("\nScheduling tools loaded successfully.")
