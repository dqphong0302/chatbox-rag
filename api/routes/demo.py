"""
api/routes/demo.py — Demo Agent Endpoints
==========================================
API cho Demo Agent — chạy test tự động, tạo báo cáo.
"""

from fastapi import APIRouter, Depends
from fastapi.responses import HTMLResponse

from api.auth import get_current_partner
from agents.demo_agent import DemoAgent

router = APIRouter(prefix="/demo", tags=["🎨 Demo Agent"])


@router.post(
    "/test",
    summary="Chạy test tự động",
    description="Demo Agent chạy test cases cho ngành (bat_dong_san, y_te, giao_duc, nha_hang).",
)
async def run_demo_test(
    industry: str = "bat_dong_san",
    partner: dict = Depends(get_current_partner),
):
    agent = DemoAgent(
        api_url="http://localhost:8000",
        api_key=partner["api_key"],
    )
    result = agent.execute(action="test", industry=industry)

    if not result.success:
        return {"error": result.error}

    return {
        "success": True,
        "industry": result.metadata.get("template", industry),
        "total_tests": result.data["total"],
        "passed": result.data["success"],
        "avg_time": result.data["avg_time"],
        "csv_path": result.data["csv_path"],
    }


@router.get(
    "/report",
    response_class=HTMLResponse,
    summary="Xem báo cáo test",
    description="Tạo và hiển thị báo cáo HTML từ kết quả test.",
)
async def demo_report(
    partner: dict = Depends(get_current_partner),
):
    agent = DemoAgent()
    result = agent.execute(action="report")

    if not result.success:
        return HTMLResponse(f"<h1>Error</h1><p>{result.error}</p>")

    with open(result.data["report_path"], "r", encoding="utf-8") as f:
        return HTMLResponse(f.read())
