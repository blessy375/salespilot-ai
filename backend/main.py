import os
import secrets

from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional
from uuid import UUID, uuid4

from dotenv import load_dotenv

from fastapi import (
    FastAPI,
    HTTPException,
    Depends,
    Header,
    Query
)

from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from database import supabase

from agent_tools import (
    get_lead,
    get_conversation_history,
    record_opt_out
)

from sales_agent_service import process_customer_message
from analytics_service import get_sales_analytics
from knowledge_base import get_services

from report_service import generate_management_report

from report_scheduler import (
    start_report_scheduler,
    stop_report_scheduler,
    deliver_daily_report
)

from follow_up_worker import (
    start_follow_up_scheduler,
    stop_follow_up_scheduler,
    process_due_follow_ups
)


load_dotenv(Path(__file__).resolve().parent / ".env")

ADMIN_API_KEY = os.getenv("ADMIN_API_KEY", "")

FRONTEND_URL = os.getenv(
    "FRONTEND_URL",
    "http://localhost:5173"
)

ENABLE_SCHEDULERS = os.getenv(
    "ENABLE_SCHEDULERS", "true"
).lower() == "true"


# ==========================================
# API Authentication
# ==========================================

def verify_admin(
    x_api_key: Optional[str] = Header(default=None)
):

    if not ADMIN_API_KEY:
        raise HTTPException(
            status_code=503,
            detail="API authentication is not configured."
        )

    if not x_api_key or not secrets.compare_digest(
        x_api_key, ADMIN_API_KEY
    ):
        raise HTTPException(
            status_code=401,
            detail="Unauthorized access."
        )


# ==========================================
# Application lifecycle
# ==========================================

@asynccontextmanager
async def lifespan(app: FastAPI):

    print("[STARTUP] SalesPilot AI backend")

    try:

        if ENABLE_SCHEDULERS:
            start_follow_up_scheduler()
            start_report_scheduler()

        yield

    finally:

        stop_follow_up_scheduler()
        stop_report_scheduler()

        print("[SHUTDOWN] SalesPilot AI backend")


# ==========================================
# FastAPI configuration
# ==========================================

app = FastAPI(
    title="SalesPilot AI",
    description=(
        "Autonomous AI recruitment sales agent "
        "and management analytics platform."
    ),
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=list({
        FRONTEND_URL,
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    }),
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "X-API-Key"]
)


# ==========================================
# Request models
# ==========================================

class LeadCreate(BaseModel):

    name: str = Field(
        min_length=1,
        max_length=100
    )

    company: str = Field(
        min_length=1,
        max_length=200
    )

    industry: Optional[str] = Field(
        default=None,
        max_length=100
    )

    hiring_requirement: Optional[str] = Field(
        default=None,
        max_length=2000
    )

    email_consent: bool = False


class ChatRequest(BaseModel):

    lead_id: UUID

    message: str = Field(
        min_length=1,
        max_length=5000
    )


class OptOutRequest(BaseModel):

    lead_id: UUID


# ==========================================
# Health endpoints
# ==========================================

@app.get("/")
def root():

    return {
        "application": "SalesPilot AI",
        "version": "1.0.0",
        "status": "running",
        "documentation": "/docs"
    }


@app.get("/api/health")
def health():

    return {
        "status": "healthy",
        "backend": "FastAPI",
        "version": "1.0.0",
        "schedulers_enabled": ENABLE_SCHEDULERS
    }


# ==========================================
# Lead management
# ==========================================

@app.post(
    "/api/leads",
    dependencies=[Depends(verify_admin)]
)
def create_lead(payload: LeadCreate):

    try:

        # All leads created through this API
        # are synthetic demonstration leads.

        record = {
            "name": payload.name.strip(),
            "email": (
                f"demo-{uuid4().hex}@example.com"
            ),
            "company": payload.company.strip(),
            "industry": payload.industry,
            "hiring_requirement": (
                payload.hiring_requirement
            ),
            "source": "test",
            "status": "new",
            "email_consent": payload.email_consent,
            "opted_out": False
        }

        result = supabase.table("leads").insert(
            record
        ).execute()

        if not result.data:
            raise HTTPException(
                status_code=500,
                detail="Lead creation failed."
            )

        return {
            "success": True,
            "lead": result.data[0]
        }

    except HTTPException:
        raise

    except Exception:

        raise HTTPException(
            status_code=500,
            detail="Unable to create lead."
        )


@app.get(
    "/api/leads",
    dependencies=[Depends(verify_admin)]
)
def list_leads(
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0)
):

    result = supabase.table("leads") \
        .select("*") \
        .order("created_at", desc=True) \
        .range(offset, offset + limit - 1) \
        .execute()

    return {
        "success": True,
        "leads": result.data or []
    }


@app.get(
    "/api/leads/{lead_id}",
    dependencies=[Depends(verify_admin)]
)
def lead_details(lead_id: UUID):

    try:

        return {
            "success": True,
            "lead": get_lead(str(lead_id))
        }

    except ValueError:

        raise HTTPException(
            status_code=404,
            detail="Lead not found."
        )


# ==========================================
# Autonomous AI chat
# ==========================================

@app.post(
    "/api/chat",
    dependencies=[Depends(verify_admin)]
)
def chat(payload: ChatRequest):

    try:

        lead = get_lead(str(payload.lead_id))

    except ValueError:

        raise HTTPException(
            status_code=404,
            detail="Lead not found."
        )

    if lead.get("source") != "test":

        raise HTTPException(
            status_code=403,
            detail="Only demonstration leads are enabled."
        )

    return process_customer_message(
        str(payload.lead_id),
        payload.message
    )


@app.get(
    "/api/conversations/{lead_id}",
    dependencies=[Depends(verify_admin)]
)
def conversation_history(
    lead_id: UUID,
    limit: int = Query(50, ge=1, le=100)
):

    try:

        history = get_conversation_history(
            str(lead_id),
            limit=limit
        )

        return {
            "success": True,
            "conversations": history
        }

    except ValueError:

        raise HTTPException(
            status_code=404,
            detail="Lead not found."
        )


@app.post(
    "/api/opt-out",
    dependencies=[Depends(verify_admin)]
)
def opt_out(payload: OptOutRequest):

    try:

        return record_opt_out(
            str(payload.lead_id)
        )

    except ValueError:

        raise HTTPException(
            status_code=404,
            detail="Lead not found."
        )


# ==========================================
# Business knowledge
# ==========================================

@app.get(
    "/api/services",
    dependencies=[Depends(verify_admin)]
)
def services():

    return {
        "success": True,
        "demo_mode": True,
        "services": get_services(demo_mode=True)
    }


# ==========================================
# Management dashboard
# ==========================================

@app.get(
    "/api/analytics",
    dependencies=[Depends(verify_admin)]
)
def analytics(include_test: bool = True):

    return get_sales_analytics(
        include_test=include_test
    )


@app.get(
    "/api/appointments",
    dependencies=[Depends(verify_admin)]
)
def appointments():

    result = supabase.table("appointments") \
        .select("*") \
        .order("scheduled_at", desc=True) \
        .limit(200) \
        .execute()

    return {
        "success": True,
        "appointments": result.data or []
    }


@app.get(
    "/api/follow-ups",
    dependencies=[Depends(verify_admin)]
)
def follow_ups():

    result = supabase.table("follow_ups") \
        .select("*") \
        .order("scheduled_at", desc=True) \
        .limit(200) \
        .execute()

    return {
        "success": True,
        "follow_ups": result.data or []
    }


@app.get(
    "/api/escalations",
    dependencies=[Depends(verify_admin)]
)
def escalations():

    result = supabase.table("escalations") \
        .select("*") \
        .order("created_at", desc=True) \
        .limit(200) \
        .execute()

    return {
        "success": True,
        "escalations": result.data or []
    }


@app.get(
    "/api/logs",
    dependencies=[Depends(verify_admin)]
)
def logs():

    result = supabase.table("agent_logs") \
        .select("*") \
        .order("created_at", desc=True) \
        .limit(200) \
        .execute()

    return {
        "success": True,
        "logs": result.data or []
    }


# ==========================================
# Management reports
# ==========================================

@app.get(
    "/api/reports",
    dependencies=[Depends(verify_admin)]
)
def reports():

    result = supabase.table("daily_reports") \
        .select("*") \
        .order("report_date", desc=True) \
        .limit(30) \
        .execute()

    return {
        "success": True,
        "reports": result.data or []
    }


@app.post(
    "/api/reports/generate",
    dependencies=[Depends(verify_admin)]
)
def generate_report():

    return generate_management_report(
        include_test=True
    )


@app.post(
    "/api/reports/deliver",
    dependencies=[Depends(verify_admin)]
)
def deliver_report():

    return deliver_daily_report()


@app.post(
    "/api/follow-ups/process",
    dependencies=[Depends(verify_admin)]
)
def process_follow_ups():

    return process_due_follow_ups()