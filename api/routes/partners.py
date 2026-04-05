"""
api/routes/partners.py — Endpoint Quản lý Đối tác
====================================================
Tạo, liệt kê, xóa partner. Đăng ký self-service + widget config.
"""

from fastapi import APIRouter, Depends, HTTPException, status

from api.auth import partner_manager, get_current_partner, verify_admin_key
from api.models import (
    PartnerCreate, PartnerRegister, PartnerResponse,
    PartnerListResponse, WidgetConfig,
)
from api.engine_manager import remove_engine_cache

router = APIRouter(prefix="/partners", tags=["🤝 Đối tác"])


# =============================================================================
# POST /partners/register — Đăng ký self-service (PUBLIC)
# =============================================================================


@router.post(
    "/register",
    response_model=PartnerResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Đăng ký doanh nghiệp (Public)",
    description="Doanh nghiệp tự đăng ký, nhận API Key ngay. Không cần admin.",
)
async def register_partner(data: PartnerRegister):
    """Self-service registration — doanh nghiệp đăng ký trực tiếp."""
    partner = partner_manager.create_partner(
        name=data.name,
        website=data.website,
        domain=data.industry,
    )

    return PartnerResponse(**partner, total_chunks=0)


# =============================================================================
# POST /partners — Tạo partner mới (Admin only)
# =============================================================================


@router.post(
    "",
    response_model=PartnerResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Tạo đối tác mới (Admin)",
    description="Tạo partner mới và cấp API Key. Cần admin API key.",
)
async def create_partner(
    data: PartnerCreate,
    _admin: str = Depends(verify_admin_key),
):
    """Tạo partner mới — chỉ admin."""
    partner = partner_manager.create_partner(
        name=data.name,
        website=data.website,
        domain=data.domain,
        model=data.model,
    )

    return PartnerResponse(**partner, total_chunks=0)


# =============================================================================
# GET /partners — Danh sách partners (Admin only)
# =============================================================================


@router.get(
    "",
    response_model=PartnerListResponse,
    summary="Danh sách đối tác",
    description="Liệt kê tất cả partners đã đăng ký. Cần admin API key.",
)
async def list_partners(
    _admin: str = Depends(verify_admin_key),
):
    """Liệt kê partners — chỉ admin."""
    partners = partner_manager.get_all()

    return PartnerListResponse(
        total=len(partners),
        partners=[PartnerResponse(**p, total_chunks=0) for p in partners],
    )


# =============================================================================
# GET /partners/me — Thông tin partner hiện tại
# =============================================================================


@router.get(
    "/me",
    response_model=PartnerResponse,
    summary="Thông tin partner hiện tại",
    description="Xem thông tin partner dựa trên API Key đang dùng.",
)
async def get_current(
    partner: dict = Depends(get_current_partner),
):
    """Thông tin partner hiện tại (dựa trên API key)."""
    from api.engine_manager import get_partner_engine

    engine = get_partner_engine(partner)
    return PartnerResponse(**partner, total_chunks=engine.doc_count)


# =============================================================================
# PUT /partners/widget — Cập nhật widget config
# =============================================================================


@router.put(
    "/widget",
    summary="Cập nhật cài đặt widget",
    description="Thay đổi tên, màu, logo, welcome message cho widget.",
)
async def update_widget(
    config: WidgetConfig,
    partner: dict = Depends(get_current_partner),
):
    """Cập nhật widget config cho partner hiện tại."""
    updated = partner_manager.update_widget_config(
        api_key=partner["api_key"],
        config=config.model_dump(exclude_unset=True),
    )
    if not updated:
        raise HTTPException(status_code=404, detail="Partner không tồn tại.")
    return {"success": True, "widget_config": updated.get("widget_config", {})}


# =============================================================================
# GET /partners/widget — Lấy widget config (PUBLIC — by API key query param)
# =============================================================================


@router.get(
    "/widget",
    summary="Lấy cấu hình widget (Public)",
    description="Widget JS gọi endpoint này để lấy config hiển thị.",
)
async def get_widget_config(key: str):
    """Trả widget config cho API key — public, widget JS gọi trực tiếp."""
    partner = partner_manager.get_by_api_key(key)
    if not partner:
        raise HTTPException(status_code=404, detail="API Key không hợp lệ.")

    wc = partner.get("widget_config", {})
    return {
        "company_name": wc.get("company_name", partner["name"]),
        "primary_color": wc.get("primary_color", "#2563eb"),
        "welcome_message": wc.get("welcome_message", "Xin chào!"),
        "logo_url": wc.get("logo_url", ""),
        "position": wc.get("position", "bottom-right"),
    }


# =============================================================================
# DELETE /partners/{partner_id} — Xóa partner (Admin only)
# =============================================================================


@router.delete(
    "/{partner_id}",
    summary="Xóa đối tác",
    description="Xóa partner theo ID. Cần admin API key.",
)
async def delete_partner(
    partner_id: str,
    _admin: str = Depends(verify_admin_key),
):
    """Xóa partner — chỉ admin."""
    success = partner_manager.delete_partner(partner_id)

    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Không tìm thấy partner với ID: {partner_id}",
        )

    # Xóa engine cache
    remove_engine_cache(partner_id)

    return {"success": True, "message": f"Đã xóa partner {partner_id}"}
