"""
api/routes/leads.py — Leads API Endpoints
==========================================
Thu thập và quản lý khách hàng tiềm năng.
"""

from fastapi import APIRouter, Depends, Query
from fastapi.responses import PlainTextResponse

from api.auth import get_current_partner
from api.leads import lead_manager

router = APIRouter(prefix="/leads", tags=["📋 Leads"])


@router.post(
    "",
    summary="Thu thập lead mới",
    description="Widget gửi thông tin khách (tên, SĐT) khi bắt đầu chat.",
)
async def capture_lead(
    name: str,
    phone: str,
    source: str = "widget",
    notes: str = "",
    partner: dict = Depends(get_current_partner),
):
    lead = lead_manager.add_lead(
        partner_id=partner["id"],
        name=name,
        phone=phone,
        source=source,
        notes=notes,
    )
    return {"success": True, "lead": lead}


@router.get(
    "",
    summary="Danh sách leads",
    description="Xem tất cả leads của partner. Filter theo status: new, contacted, converted.",
)
async def list_leads(
    status: str | None = Query(None, description="Filter: new, contacted, converted"),
    partner: dict = Depends(get_current_partner),
):
    leads = lead_manager.get_leads(partner["id"], status=status)
    return {
        "total": len(leads),
        "leads": leads,
    }


@router.put(
    "/{lead_id}/status",
    summary="Cập nhật trạng thái lead",
    description="Đổi status: new → contacted → converted.",
)
async def update_lead_status(
    lead_id: str,
    status: str,
    partner: dict = Depends(get_current_partner),
):
    lead = lead_manager.update_status(partner["id"], lead_id, status)
    if not lead:
        return {"success": False, "error": "Lead không tồn tại"}
    return {"success": True, "lead": lead}


@router.get(
    "/export",
    response_class=PlainTextResponse,
    summary="Xuất leads CSV",
    description="Tải về danh sách leads dạng CSV.",
)
async def export_leads(
    partner: dict = Depends(get_current_partner),
):
    csv = lead_manager.export_csv(partner["id"])
    return PlainTextResponse(
        content=csv,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=leads.csv"},
    )
