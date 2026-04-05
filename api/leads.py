"""
api/leads.py — Lead Management
================================
Lưu trữ và quản lý leads (khách hàng tiềm năng) per partner.
Dữ liệu lưu JSON file: data/leads_{partner_id}.json
"""

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

from api.config import DATA_DIR


class LeadManager:
    """Quản lý leads cho tất cả partners."""

    def __init__(self):
        DATA_DIR.mkdir(parents=True, exist_ok=True)

    def _file(self, partner_id: str) -> Path:
        return DATA_DIR / f"leads_{partner_id}.json"

    def _load(self, partner_id: str) -> list[dict]:
        f = self._file(partner_id)
        if f.exists():
            with open(f, "r", encoding="utf-8") as fh:
                return json.load(fh)
        return []

    def _save(self, partner_id: str, leads: list[dict]):
        with open(self._file(partner_id), "w", encoding="utf-8") as fh:
            json.dump(leads, fh, ensure_ascii=False, indent=2)

    def add_lead(
        self,
        partner_id: str,
        name: str,
        phone: str,
        source: str = "widget",
        notes: str = "",
    ) -> dict:
        """Thêm lead mới."""
        leads = self._load(partner_id)

        # Kiểm tra trùng SĐT
        for lead in leads:
            if lead["phone"] == phone:
                # Cập nhật nếu đã tồn tại
                lead["name"] = name or lead["name"]
                lead["notes"] = notes or lead["notes"]
                lead["last_active"] = datetime.now(timezone.utc).isoformat()
                lead["visit_count"] = lead.get("visit_count", 1) + 1
                self._save(partner_id, leads)
                return lead

        lead = {
            "id": str(uuid.uuid4())[:8],
            "name": name,
            "phone": phone,
            "source": source,
            "notes": notes,
            "status": "new",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "last_active": datetime.now(timezone.utc).isoformat(),
            "visit_count": 1,
        }
        leads.append(lead)
        self._save(partner_id, leads)
        return lead

    def get_leads(
        self,
        partner_id: str,
        status: str | None = None,
    ) -> list[dict]:
        """Lấy danh sách leads, filter by status."""
        leads = self._load(partner_id)
        if status:
            leads = [l for l in leads if l.get("status") == status]
        return sorted(leads, key=lambda x: x.get("created_at", ""), reverse=True)

    def update_status(self, partner_id: str, lead_id: str, new_status: str) -> dict | None:
        """Cập nhật trạng thái lead."""
        leads = self._load(partner_id)
        for lead in leads:
            if lead["id"] == lead_id:
                lead["status"] = new_status
                self._save(partner_id, leads)
                return lead
        return None

    def count(self, partner_id: str) -> int:
        return len(self._load(partner_id))

    def export_csv(self, partner_id: str) -> str:
        """Xuất leads ra CSV string."""
        leads = self._load(partner_id)
        if not leads:
            return "STT,Tên,SĐT,Nguồn,Trạng thái,Ngày tạo\n"

        lines = ["STT,Tên,SĐT,Nguồn,Trạng thái,Ngày tạo,Số lần truy cập"]
        for i, l in enumerate(leads, 1):
            lines.append(
                f'{i},"{l.get("name","")}",{l.get("phone","")},{l.get("source","")}'
                f',{l.get("status","")},{l.get("created_at","")[:10]},{l.get("visit_count",1)}'
            )
        return "\n".join(lines)


# Singleton
lead_manager = LeadManager()
