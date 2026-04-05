"""
agents/demo_agent.py — Demo Builder Agent
==========================================
Tự động tạo demo data + test cases cho từng ngành.
"""

import csv
import json
import time
import logging
import requests
from pathlib import Path

from agents.base import BaseAgent, AgentResult

logger = logging.getLogger(__name__)


# =============================================================================
# INDUSTRY TEMPLATES
# =============================================================================

INDUSTRY_TEMPLATES = {
    "bat_dong_san": {
        "name": "Bất động sản",
        "topics": [
            "tổng quan dự án", "bảng giá", "tiện ích", "pháp lý",
            "tiến độ", "chính sách thanh toán", "vay ngân hàng",
            "nội thất", "bảo hành", "vị trí & giao thông",
        ],
        "sample_questions": [
            "Danh sách dự án hiện có?",
            "Giá căn hộ 2 phòng ngủ?",
            "Có hỗ trợ trả góp không?",
            "Tiện ích dự án gồm những gì?",
            "Pháp lý dự án như thế nào?",
            "Bao giờ bàn giao?",
            "Ngân hàng nào liên kết?",
            "Nội thất bàn giao gồm gì?",
            "Bảo hành bao nhiêu năm?",
            "Dự án cách trung tâm bao xa?",
        ],
    },
    "y_te": {
        "name": "Y tế / Phòng khám",
        "topics": [
            "dịch vụ khám", "bảng giá", "bác sĩ", "giờ làm việc",
            "bảo hiểm", "đặt lịch", "chuyên khoa", "xét nghiệm",
        ],
        "sample_questions": [
            "Phòng khám có những dịch vụ gì?",
            "Giá khám tổng quát bao nhiêu?",
            "Bác sĩ chuyên khoa nào đang làm việc?",
            "Giờ làm việc của phòng khám?",
            "Có nhận bảo hiểm y tế không?",
            "Cách đặt lịch hẹn?",
        ],
    },
    "giao_duc": {
        "name": "Giáo dục / Trung tâm",
        "topics": [
            "chương trình học", "học phí", "giảng viên", "lịch khai giảng",
            "chứng chỉ", "ưu đãi", "cơ sở vật chất",
        ],
        "sample_questions": [
            "Có những khóa học nào?",
            "Học phí bao nhiêu?",
            "Giảng viên là ai?",
            "Khi nào khai giảng?",
            "Có cấp chứng chỉ không?",
        ],
    },
    "nha_hang": {
        "name": "Nhà hàng / F&B",
        "topics": [
            "thực đơn", "giá cả", "đặt bàn", "khuyến mãi",
            "địa chỉ", "giờ mở cửa", "dịch vụ tiệc",
        ],
        "sample_questions": [
            "Menu hôm nay có gì?",
            "Giá trung bình bao nhiêu?",
            "Cách đặt bàn?",
            "Có chương trình khuyến mãi không?",
            "Nhà hàng ở đâu?",
        ],
    },
}


class DemoAgent(BaseAgent):
    """Agent tự động tạo demo data và chạy test cho từng ngành."""

    def __init__(self, api_url: str = "http://localhost:8000", api_key: str = ""):
        self._api_url = api_url
        self._api_key = api_key
        self._headers = {
            "Content-Type": "application/json",
            "X-API-Key": api_key,
        }

    @property
    def name(self) -> str:
        return "🎨 Demo Agent"

    @property
    def description(self) -> str:
        return "Tự động tạo demo data, test cases, và báo cáo đánh giá"

    def execute(
        self,
        action: str = "test",  # "test" | "report"
        industry: str = "bat_dong_san",
        output_dir: str = "test_data",
        **kwargs,
    ) -> AgentResult:
        """
        Actions:
        - test: Chạy test cases và lưu kết quả
        - report: Tạo báo cáo HTML từ kết quả test
        """
        if action == "test":
            return self._run_tests(industry, output_dir)
        elif action == "report":
            return self._generate_report(output_dir)
        else:
            return AgentResult(success=False, error=f"Unknown action: {action}")

    # -----------------------------------------------------------------
    # Run Tests
    # -----------------------------------------------------------------
    def _run_tests(self, industry: str, output_dir: str) -> AgentResult:
        """Chạy test cases cho ngành."""
        template = INDUSTRY_TEMPLATES.get(industry)
        if not template:
            return AgentResult(
                success=False,
                error=f"Ngành '{industry}' không được hỗ trợ. Có: {list(INDUSTRY_TEMPLATES.keys())}",
            )

        questions = template["sample_questions"]
        results = []

        logger.info(f"[Demo Agent] Running {len(questions)} tests for '{template['name']}'")

        for i, question in enumerate(questions, 1):
            start = time.time()
            try:
                resp = requests.post(
                    f"{self._api_url}/api/v1/chat",
                    headers=self._headers,
                    json={"message": question},
                    timeout=60,
                )
                elapsed = round(time.time() - start, 2)

                if resp.ok:
                    data = resp.json()
                    results.append({
                        "stt": i,
                        "cau_hoi": question,
                        "trang_thai": "OK",
                        "thoi_gian_s": elapsed,
                        "domain": data.get("domain", ""),
                        "co_context": "Có" if data.get("context_found") else "Không",
                        "cau_tra_loi": data.get("answer", ""),
                        "danh_gia": "",
                    })
                else:
                    results.append({
                        "stt": i,
                        "cau_hoi": question,
                        "trang_thai": "ERROR",
                        "thoi_gian_s": elapsed,
                        "domain": "",
                        "co_context": "Không",
                        "cau_tra_loi": f"HTTP {resp.status_code}",
                        "danh_gia": "",
                    })
            except Exception as e:
                results.append({
                    "stt": i,
                    "cau_hoi": question,
                    "trang_thai": "ERROR",
                    "thoi_gian_s": round(time.time() - start, 2),
                    "domain": "",
                    "co_context": "Không",
                    "cau_tra_loi": str(e)[:200],
                    "danh_gia": "",
                })

        # Save CSV
        Path(output_dir).mkdir(exist_ok=True)
        csv_path = f"{output_dir}/demo_test_{industry}.csv"
        with open(csv_path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=list(results[0].keys()))
            writer.writeheader()
            writer.writerows(results)

        ok = sum(1 for r in results if r["trang_thai"] == "OK")
        avg_time = sum(r["thoi_gian_s"] for r in results) / len(results) if results else 0

        return AgentResult(
            data={
                "csv_path": csv_path,
                "total": len(results),
                "success": ok,
                "avg_time": round(avg_time, 2),
                "results": results,
            },
            metadata={"industry": industry, "template": template["name"]},
        )

    # -----------------------------------------------------------------
    # Generate Report
    # -----------------------------------------------------------------
    def _generate_report(self, output_dir: str) -> AgentResult:
        """Tạo báo cáo HTML tổng hợp từ kết quả test."""
        csv_files = list(Path(output_dir).glob("demo_test_*.csv"))
        if not csv_files:
            return AgentResult(success=False, error="Không tìm thấy file test results.")

        all_results = []
        for csv_file in csv_files:
            with open(csv_file, "r", encoding="utf-8-sig") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    row["file"] = csv_file.stem
                    all_results.append(row)

        # Build HTML
        total = len(all_results)
        ok = sum(1 for r in all_results if r.get("trang_thai") == "OK")

        html = f"""<!DOCTYPE html>
<html lang="vi"><head>
<meta charset="UTF-8">
<title>Báo cáo Test Chatbot</title>
<style>
body {{ font-family: 'Inter', sans-serif; background: #0f172a; color: #e2e8f0; padding: 2rem; }}
h1 {{ color: #38bdf8; }}
.stats {{ display: flex; gap: 1rem; margin: 1rem 0; }}
.stat {{ background: rgba(255,255,255,0.05); padding: 1rem 2rem; border-radius: 12px; text-align: center; }}
.stat h3 {{ font-size: 2rem; color: #38bdf8; margin: 0; }}
.stat p {{ color: #94a3b8; margin: 0.5rem 0 0; }}
table {{ width: 100%; border-collapse: collapse; margin-top: 2rem; }}
th {{ background: rgba(255,255,255,0.1); padding: 10px; text-align: left; }}
td {{ padding: 10px; border-top: 1px solid rgba(255,255,255,0.05); }}
tr:hover {{ background: rgba(255,255,255,0.03); }}
.ok {{ color: #4ade80; }} .err {{ color: #f87171; }}
</style></head><body>
<h1>📊 Báo cáo Test Chatbot RAG</h1>
<div class="stats">
<div class="stat"><h3>{ok}/{total}</h3><p>Thành công</p></div>
<div class="stat"><h3>{ok*100//total if total else 0}%</h3><p>Tỷ lệ</p></div>
</div>
<table><tr><th>#</th><th>Câu hỏi</th><th>Trạng thái</th><th>Thời gian</th><th>Câu trả lời</th></tr>
"""
        for r in all_results:
            status_class = "ok" if r.get("trang_thai") == "OK" else "err"
            answer_short = r.get("cau_tra_loi", "")[:150] + "..." if len(r.get("cau_tra_loi", "")) > 150 else r.get("cau_tra_loi", "")
            html += f"""<tr>
<td>{r.get('stt', '')}</td>
<td>{r.get('cau_hoi', '')}</td>
<td class="{status_class}">{r.get('trang_thai', '')}</td>
<td>{r.get('thoi_gian_s', '')}s</td>
<td>{answer_short}</td>
</tr>"""

        html += "</table></body></html>"

        report_path = f"{output_dir}/report.html"
        with open(report_path, "w", encoding="utf-8") as f:
            f.write(html)

        return AgentResult(
            data={"report_path": report_path, "total": total, "success": ok},
        )
