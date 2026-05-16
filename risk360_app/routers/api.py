from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional

from risk360_app.database import get_connection
from risk360_app.services import exposure


router = APIRouter(prefix="/api", tags=["Risk360 API"])


class LeadRequest(BaseModel):
    email: str
    companySize: str


class TicketRequest(BaseModel):
    connectorKey: str = "jira"
    sourceType: str = "remediation"
    sourceTitle: str
    title: str
    priority: str = "high"
    owner: str = "Security operations"
    aiRecommendation: Optional[str] = None
    rollbackPlan: Optional[str] = None


class ReportRequest(BaseModel):
    prompt: str = ""
    templateKey: Optional[str] = None
    audience: str = "Security leadership"
    cadence: str = "One-time"


@router.get("/health")
def health():
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1 AS ok")
            ok = cursor.fetchone()["ok"]
    return {"ok": ok == 1, "database": "postgresql"}


@router.get("/overview")
def overview(tenant: str = "healthcare"):
    with get_connection() as connection:
        return exposure.get_overview(connection, tenant)


@router.get("/findings")
def findings(tenant: str = "healthcare", severity: str = "all"):
    if severity not in {"all", "critical", "high", "medium", "low"}:
        raise HTTPException(status_code=400, detail="Unsupported severity filter.")
    with get_connection() as connection:
        return {"findings": exposure.get_findings(connection, tenant, severity)}


@router.get("/assets")
def assets(tenant: str = "healthcare"):
    with get_connection() as connection:
        return exposure.get_assets(connection, tenant)


@router.get("/compliance")
def compliance(tenant: str = "healthcare"):
    with get_connection() as connection:
        return {"controls": exposure.get_compliance(connection, tenant)}


@router.get("/integrations")
def integrations(tenant: str = "healthcare"):
    with get_connection() as connection:
        return {"integrations": exposure.get_integrations(connection, tenant)}


@router.get("/remediation")
def remediation(tenant: str = "healthcare"):
    with get_connection() as connection:
        return {"tasks": exposure.get_tasks(connection, tenant)}


@router.get("/guide")
def guide(tenant: str = "healthcare"):
    with get_connection() as connection:
        return exposure.get_guide(connection, tenant)


@router.get("/reports")
def reports(tenant: str = "healthcare"):
    with get_connection() as connection:
        return exposure.get_reports(connection, tenant)


@router.get("/itsm")
def itsm(tenant: str = "healthcare"):
    with get_connection() as connection:
        return exposure.get_itsm(connection, tenant)


@router.post("/itsm/tickets", status_code=201)
def create_itsm_ticket(payload: TicketRequest, tenant: str = "healthcare"):
    if payload.connectorKey not in {"jira", "servicenow", "remedy"}:
        raise HTTPException(status_code=400, detail="Unsupported ITSM connector.")
    if payload.priority not in {"critical", "high", "medium", "low"}:
        raise HTTPException(status_code=400, detail="Unsupported ticket priority.")
    with get_connection() as connection:
        try:
            ticket = exposure.create_itsm_ticket(connection, tenant, payload.dict())
        except ValueError as error:
            raise HTTPException(status_code=400, detail=str(error)) from error
    return {"ok": True, "ticket": ticket}


@router.post("/itsm/tickets/{ticket_id}/approve")
def approve_itsm_ticket(ticket_id: int, tenant: str = "healthcare"):
    with get_connection() as connection:
        try:
            ticket = exposure.approve_itsm_ticket(connection, tenant, ticket_id)
        except ValueError as error:
            raise HTTPException(status_code=404, detail=str(error)) from error
    return {"ok": True, "ticket": ticket}


@router.post("/itsm/tickets/{ticket_id}/close")
def close_itsm_ticket(ticket_id: int, tenant: str = "healthcare"):
    with get_connection() as connection:
        try:
            ticket = exposure.close_itsm_ticket(connection, tenant, ticket_id)
        except ValueError as error:
            raise HTTPException(status_code=400, detail=str(error)) from error
    return {"ok": True, "ticket": ticket}


@router.post("/reports/generate")
def generate_report(payload: ReportRequest, tenant: str = "healthcare"):
    if not payload.prompt.strip() and not payload.templateKey:
        raise HTTPException(status_code=400, detail="Report prompt or template is required.")
    with get_connection() as connection:
        return exposure.generate_report(
            connection,
            tenant,
            payload.prompt,
            payload.templateKey,
            payload.audience,
            payload.cadence,
        )


@router.get("/ai/insights")
def ai_insights(tenant: str = "healthcare"):
    with get_connection() as connection:
        return exposure.get_ai_insights(connection, tenant)


@router.post("/ai/brief")
def ai_brief(tenant: str = "healthcare"):
    with get_connection() as connection:
        return exposure.generate_ai_brief(connection, tenant)


@router.post("/leads", status_code=201)
def leads(payload: LeadRequest):
    if "@" not in payload.email:
        raise HTTPException(status_code=400, detail="Valid email is required.")
    if not payload.companySize.strip():
        raise HTTPException(status_code=400, detail="Company size is required.")
    with get_connection() as connection:
        row = exposure.create_lead(connection, payload.email, payload.companySize)
    return {"ok": True, "id": row["id"], "message": "Demo request captured."}
