"""
api/auth.py — Quản lý Partner & Xác thực API Key
==================================================
- PartnerManager: CRUD đối tác, lưu file JSON (./data/partners.json)
- get_current_partner(): FastAPI dependency inject — validate X-API-Key header
"""

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

from fastapi import Header, HTTPException, status

from api.config import ADMIN_API_KEY, PARTNERS_FILE, DATA_DIR


# =============================================================================
# PARTNER MANAGER
# =============================================================================


class PartnerManager:
    """Quản lý danh sách đối tác — lưu/đọc từ file JSON."""

    def __init__(self):
        # Đảm bảo thư mục data tồn tại
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        self._file = PARTNERS_FILE
        self._partners: dict[str, dict] = {}
        self._load()

    def _load(self) -> None:
        """Đọc dữ liệu từ file."""
        if self._file.exists():
            with open(self._file, "r", encoding="utf-8") as f:
                data = json.load(f)
                self._partners = {p["api_key"]: p for p in data}

    def _save(self) -> None:
        """Ghi dữ liệu ra file."""
        with open(self._file, "w", encoding="utf-8") as f:
            json.dump(list(self._partners.values()), f, ensure_ascii=False, indent=2)

    def create_partner(self, name: str, website: str, domain: str = "chung", model: str = "qwen2.5:3b") -> dict:
        """
        Tạo đối tác mới với API key unique.

        Returns:
            Dict thông tin partner đã tạo.
        """
        partner_id = str(uuid.uuid4())[:8]
        api_key = f"pk_{uuid.uuid4().hex}"

        partner = {
            "id": partner_id,
            "name": name,
            "website": website,
            "api_key": api_key,
            "domain": domain,
            "model": model,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "widget_config": {
                "company_name": name,
                "primary_color": "#2563eb",
                "welcome_message": f"Xin chào! {name} có thể giúp gì cho bạn?",
                "logo_url": "",
                "position": "bottom-right",
            },
        }

        self._partners[api_key] = partner
        self._save()
        return partner

    def update_widget_config(self, api_key: str, config: dict) -> dict | None:
        """Cập nhật widget config cho partner."""
        partner = self._partners.get(api_key)
        if not partner:
            return None
        if "widget_config" not in partner:
            partner["widget_config"] = {}
        partner["widget_config"].update(config)
        self._save()
        return partner

    def get_by_api_key(self, api_key: str) -> dict | None:
        """Tìm partner theo API key."""
        return self._partners.get(api_key)

    def get_all(self) -> list[dict]:
        """Lấy danh sách tất cả partners."""
        return list(self._partners.values())

    def delete_partner(self, partner_id: str) -> bool:
        """Xóa partner theo ID."""
        key_to_remove = None
        for key, p in self._partners.items():
            if p["id"] == partner_id:
                key_to_remove = key
                break

        if key_to_remove:
            del self._partners[key_to_remove]
            self._save()
            return True
        return False


# =============================================================================
# SINGLETON INSTANCE
# =============================================================================

partner_manager = PartnerManager()


# =============================================================================
# FASTAPI DEPENDENCY — Xác thực API Key
# =============================================================================


async def get_current_partner(x_api_key: str = Header(..., description="API Key của đối tác")) -> dict:
    """
    FastAPI dependency: validate X-API-Key header.

    Raises:
        HTTPException 401: Nếu API key không hợp lệ.

    Returns:
        Dict thông tin partner.
    """
    partner = partner_manager.get_by_api_key(x_api_key)
    if partner is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API Key không hợp lệ. Vui lòng kiểm tra lại hoặc liên hệ admin.",
        )
    return partner


async def verify_admin_key(x_api_key: str = Header(..., description="Admin API Key")) -> str:
    """
    FastAPI dependency: verify admin API key cho các endpoint quản trị.

    Raises:
        HTTPException 403: Nếu không phải admin key.
    """
    if x_api_key != ADMIN_API_KEY:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Chỉ admin mới có quyền truy cập endpoint này.",
        )
    return x_api_key
