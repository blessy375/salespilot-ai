
from database import supabase
from agent_tools import get_lead
from scheduling_tools import parse_datetime
from calendar_service import create_consultation_event


# ==========================================
# APPOINTMENT CONFIRMATION
# ==========================================

def confirm_appointment(appointment_id):

    stage = "retrieve_appointment"

    try:

        print(
            f"[APPOINTMENT] Confirmation started: {appointment_id}",
            flush=True
        )

        result = (
            supabase.table("appointments")
            .select("*")
            .eq("id", appointment_id)
            .limit(1)
            .execute()
        )

        if not result.data:

            return {
                "success": False,
                "error": "Appointment not found."
            }

        appointment = result.data[0]

        # ======================================
        # VALIDATE CUSTOMER
        # ======================================

        stage = "validate_lead"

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

        # ======================================
        # EXISTING CONFIRMED APPOINTMENT
        # ======================================

        if appointment["status"] == "confirmed":

            if not appointment.get("calendar_event_id"):

                return {
                    "success": False,
                    "error": (
                        "Confirmed appointment has no "
                        "calendar event ID."
                    )
                }

            print(
                "[APPOINTMENT] Already confirmed.",
                flush=True
            )

            return {
                "success": True,
                "appointment_id": appointment_id,
                "calendar_event_id": appointment["calendar_event_id"],
                "scheduled_at": appointment["scheduled_at"],
                "status": "confirmed",
                "appointment": appointment,
                "message": "Appointment already confirmed."
            }

        if appointment["status"] != "pending":

            return {
                "success": False,
                "appointment_id": appointment_id,
                "status": appointment["status"],
                "error": "Appointment is not pending."
            }

        # ======================================
        # PARSE APPOINTMENT DATETIME
        # ======================================

        stage = "parse_datetime"

        start_time = parse_datetime(
            appointment["scheduled_at"]
        )

        # ======================================
        # GOOGLE CALENDAR CONFIRMATION
        # ======================================

        stage = "calendar_confirmation"

        print(
            "[APPOINTMENT] Requesting Google Calendar confirmation.",
            flush=True
        )

        calendar_result = create_consultation_event(
            appointment_id=appointment_id,
            start_time=start_time,
            duration_minutes=appointment["duration_minutes"]
        )

        # ======================================
        # AUTOMATIC FAILURE RECOVERY
        # ======================================

        if not calendar_result.get("success"):

            error_code = calendar_result.get(
                "error_code"
            )

            # Release only definitively unavailable
            # appointment slots.

            if error_code == "SLOT_UNAVAILABLE":

                stage = "release_unavailable_appointment"

                released = (
                    supabase.table("appointments")
                    .update({
                        "status": "cancelled"
                    })
                    .eq("id", appointment_id)
                    .eq("lead_id", appointment["lead_id"])
                    .eq("status", "pending")
                    .is_("calendar_event_id", "null")
                    .execute()
                )

                if not released.data:

                    print(
                        "[APPOINTMENT ERROR] "
                        "Unable to release pending appointment.",
                        flush=True
                    )

                    return {
                        "success": False,
                        "appointment_id": appointment_id,
                        "error_code": "RELEASE_FAILED",
                        "error": (
                            "The requested slot is unavailable, "
                            "but the pending appointment could "
                            "not be released."
                        ),
                        "alternative_booking_allowed": False
                    }

                print(
                    "[APPOINTMENT] Unavailable slot "
                    "automatically released.",
                    flush=True
                )

                return {
                    "success": False,
                    "appointment_id": appointment_id,
                    "error_code": "SLOT_UNAVAILABLE",
                    "error": (
                        "Requested time slot is unavailable. "
                        "Please choose another date or time."
                    ),
                    "status": "cancelled",
                    "retryable": False,
                    "alternative_booking_allowed": True
                }

            # Preserve pending appointments for
            # uncertain or temporary Calendar failures.

            print(
                "[APPOINTMENT ERROR] "
                "Calendar confirmation unsuccessful.",
                flush=True
            )

            return {
                **calendar_result,
                "appointment_id": appointment_id,
                "status": "pending",
                "alternative_booking_allowed": False
            }

        print(
            "[APPOINTMENT] Google Calendar event confirmed.",
            flush=True
        )

        # ======================================
        # SUPABASE APPOINTMENT SYNCHRONIZATION
        # ======================================

        stage = "database_synchronization"

        updated = (
            supabase.table("appointments")
            .update({
                "calendar_event_id": calendar_result["event_id"],
                "status": "confirmed"
            })
            .eq("id", appointment_id)
            .eq("status", "pending")
            .execute()
        )

        if not updated.data:

            print(
                "[APPOINTMENT ERROR] Database synchronization failed.",
                flush=True
            )

            return {
                "success": False,
                "appointment_id": appointment_id,
                "error_code": "DATABASE_SYNC_FAILED",
                "error": (
                    "Calendar event exists, "
                    "but database synchronization failed."
                )
            }

        # ======================================
        # AUTOMATIC LEAD CONVERSION
        # ======================================

        stage = "lead_conversion"

        converted = (
            supabase.table("leads")
            .update({
                "status": "converted"
            })
            .eq("id", appointment["lead_id"])
            .eq("opted_out", False)
            .execute()
        )

        if not converted.data:

            print(
                "[APPOINTMENT ERROR] Lead conversion failed.",
                flush=True
            )

            return {
                "success": False,
                "appointment_id": appointment_id,
                "status": "confirmed",
                "error_code": "LEAD_CONVERSION_FAILED",
                "error": (
                    "Calendar booking confirmed, "
                    "but lead conversion failed."
                )
            }

        # ======================================
        # CANCEL UNNECESSARY FOLLOW-UPS
        # ======================================

        stage = "cancel_follow_ups"

        (
            supabase.table("follow_ups")
            .update({
                "status": "cancelled"
            })
            .eq("lead_id", appointment["lead_id"])
            .eq("status", "pending")
            .execute()
        )

        print(
            "[APPOINTMENT] Confirmation and lead "
            "conversion successful.",
            flush=True
        )

        return {
            "success": True,
            "appointment_id": appointment_id,
            "calendar_event_id": calendar_result["event_id"],
            "event_link": calendar_result.get("event_link"),
            "scheduled_at": appointment["scheduled_at"],
            "status": "confirmed",
            "message": "Test consultation booking confirmed."
        }

    # ==========================================
    # SAFE ERROR LOGGING
    # ==========================================

    except Exception as e:

        error_type = type(e).__name__

        http_status = getattr(
            getattr(e, "resp", None),
            "status",
            None
        )

        print(
            f"[APPOINTMENT ERROR] "
            f"Stage={stage} | "
            f"Type={error_type} | "
            f"HTTP Status={http_status}",
            flush=True
        )

        return {
            "success": False,
            "appointment_id": appointment_id,
            "error_code": "APPOINTMENT_CONFIRMATION_ERROR",
            "error": error_type,
            "stage": stage,
            "http_status": http_status,
            "message": "Appointment confirmation failed."
        }


# ==========================================
# MODULE VERIFICATION
# ==========================================

if __name__ == "__main__":

    print("=" * 60)
    print("SALESPILOT AI - APPOINTMENT SERVICE")
    print("=" * 60)

    print("[LOADED] Appointment confirmation")
    print("[ENABLED] Google Calendar integration")
    print("[ENABLED] Existing appointment retrieval")
    print("[ENABLED] Automatic lead conversion")
    print("[ENABLED] Follow-up cancellation")
    print("[ENABLED] Structured error handling")
    print("[ENABLED] Automatic unavailable-slot recovery")
    print("[ENABLED] Alternative appointment booking")
    print("[ENABLED] Pending appointment protection")
    print("[ENABLED] Safe diagnostic logging")

    print("\nAppointment service loaded successfully.")
