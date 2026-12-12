from database import supabase
from agent_tools import get_lead
from scheduling_tools import parse_datetime
from calendar_service import create_consultation_event


def confirm_appointment(appointment_id):
    try:
        result = supabase.table("appointments") \
            .select("*") \
            .eq("id", appointment_id) \
            .limit(1) \
            .execute()

        if not result.data:
            return {
                "success": False,
                "error": "Appointment not found."
            }

        appointment = result.data[0]
        lead = get_lead(appointment["lead_id"])

        if lead["opted_out"]:
            return {
                "success": False,
                "error": "Customer has opted out."
            }

        if lead.get("source") != "test":
            return {
                "success": False,
                "error": "Only synthetic test leads are enabled."
            }

        if appointment["status"] == "confirmed":
            return {
                "success": True,
                "appointment": appointment,
                "message": "Appointment already confirmed."
            }

        if appointment["status"] != "pending":
            return {
                "success": False,
                "error": "Appointment is not pending."
            }

        start_time = parse_datetime(
            appointment["scheduled_at"]
        )

        calendar_result = create_consultation_event(
            appointment_id=appointment_id,
            start_time=start_time,
            duration_minutes=appointment["duration_minutes"]
        )

        if not calendar_result["success"]:
            return calendar_result

        updated = supabase.table("appointments").update({
            "calendar_event_id": calendar_result["event_id"],
            "status": "confirmed"
        }).eq("id", appointment_id).eq(
            "status", "pending"
        ).execute()

        if not updated.data:
            return {
                "success": False,
                "error": "Calendar event exists, but database synchronization failed."
            }

        supabase.table("leads").update({
            "status": "converted"
        }).eq("id", appointment["lead_id"]).eq(
            "opted_out", False
        ).execute()

        supabase.table("follow_ups").update({
            "status": "cancelled"
        }).eq("lead_id", appointment["lead_id"]).eq(
            "status", "pending"
        ).execute()

        return {
            "success": True,
            "appointment_id": appointment_id,
            "calendar_event_id": calendar_result["event_id"],
            "event_link": calendar_result.get("event_link"),
            "scheduled_at": appointment["scheduled_at"],
            "status": "confirmed",
            "message": "Test consultation booking confirmed."
        }

    except Exception as e:
        return {
            "success": False,
            "error": type(e).__name__,
            "message": "Appointment confirmation failed."
        }


if __name__ == "__main__":
    print("Appointment service loaded successfully.")