"""
test_chatbot_50.py — Chạy 50 câu hỏi test qua API và lưu kết quả CSV
=====================================================================
Usage: python test_chatbot_50.py
Output: test_data/test_results.csv
"""

import csv
import json
import os
import time
import requests

API_URL = "http://localhost:8000/api/v1/chat"
API_KEY = os.environ.get("TEST_API_KEY", "pk_test_key_here")
OUTPUT_FILE = "test_data/test_results.csv"

# 50 câu hỏi test đa dạng
QUESTIONS = [
    # --- Tổng quan & Danh sách ---
    "Công ty SunCity Group là gì?",
    "Có bao nhiêu dự án đang bán?",
    "Liệt kê tất cả dự án hiện có",
    "Địa chỉ trụ sở công ty ở đâu?",
    "Hotline liên hệ là gì?",
    
    # --- Sunrise City ---
    "Sunrise City ở đâu?",
    "Sunrise City có bao nhiêu tòa tháp?",
    "Giá căn studio Sunrise City bao nhiêu?",
    "Căn 2 phòng ngủ Sunrise City giá bao nhiêu?",
    "Căn penthouse Sunrise City giá bao nhiêu?",
    "Tower C khác gì Tower A?",
    "Còn bao nhiêu căn chưa bán ở Sunrise City?",
    "Tiện ích Sunrise City có những gì?",
    "Sunrise City bao giờ bàn giao?",
    "Pháp lý Sunrise City như thế nào?",
    
    # --- SunCity Garden ---
    "SunCity Garden ở quận mấy?",
    "Biệt thự đơn lập giá bao nhiêu?",
    "Biệt thự song lập có sân vườn không?",
    "Nhà phố liền kề có thể kinh doanh không?",
    "SunCity Garden có những phân khu nào?",
    "Palm Villa Type C giá bao nhiêu?",
    "Orchid Villa có thang máy không?",
    "Daisy Type C có mấy mặt tiền?",
    
    # --- SunCity Shophouse ---
    "Shophouse ở quận nào?",
    "Shophouse mặt tiền đại lộ giá bao nhiêu?",
    "SunCity Shophouse đã bàn giao chưa?",
    "Tỷ lệ lấp đầy shophouse hiện tại bao nhiêu?",
    
    # --- SunCity Marina ---
    "SunCity Marina ở đâu?",
    "Condotel cam kết lợi nhuận bao nhiêu phần trăm?",
    "Condotel cho thuê thu nhập bao nhiêu mỗi tháng?",
    "Marina có bãi biển riêng không?",
    "Phí quản lý SunCity Marina bao nhiêu?",
    
    # --- Chính sách thanh toán ---
    "Thanh toán nhanh được chiết khấu bao nhiêu?",
    "Có hỗ trợ vay ngân hàng không?",
    "Ngân hàng nào liên kết?",
    "Lãi suất vay ưu đãi bao nhiêu?",
    "Có trả góp 0% không?",
    "Mua 2 căn có ưu đãi gì?",
    
    # --- Nội thất & Bàn giao ---
    "Nội thất bàn giao gồm những gì?",
    "Máy lạnh bàn giao hãng gì?",
    "Penthouse có nội thất gì khác biệt?",
    "Cửa chính dùng khóa gì?",
    
    # --- Pháp lý & Bảo hành ---
    "Người nước ngoài có mua được không?",
    "Bảo hành kết cấu bao nhiêu năm?",
    "SunCity App có tính năng gì?",
    
    # --- Giao thông & Vị trí ---
    "Sunrise City cách trung tâm bao xa?",
    "SunCity Garden gần metro nào?",
    "Marina cách sân bay bao nhiêu phút?",
    
    # --- Tư vấn đầu tư ---
    "Dự án nào phù hợp đầu tư?",
    "Ngân sách 3 tỷ nên mua dự án nào?",
    "Muốn thu nhập thụ động nên mua gì?",
]


def main():
    print(f"🧪 Bắt đầu test {len(QUESTIONS)} câu hỏi...")
    print(f"📁 Kết quả lưu tại: {OUTPUT_FILE}")
    print()

    results = []
    headers = {"Content-Type": "application/json", "X-API-Key": API_KEY}

    for i, question in enumerate(QUESTIONS, 1):
        print(f"  [{i:02d}/50] {question[:50]}...", end=" ", flush=True)
        start = time.time()

        try:
            resp = requests.post(
                API_URL,
                headers=headers,
                json={"message": question},
                timeout=60,
            )
            elapsed = round(time.time() - start, 2)

            if resp.ok:
                data = resp.json()
                answer = data.get("answer", "")
                domain = data.get("domain", "")
                context = data.get("context_found", False)
                status = "OK"
            else:
                answer = f"HTTP {resp.status_code}: {resp.text[:200]}"
                domain = ""
                context = False
                status = "ERROR"
                elapsed = round(time.time() - start, 2)

        except Exception as e:
            elapsed = round(time.time() - start, 2)
            answer = f"Exception: {str(e)[:200]}"
            domain = ""
            context = False
            status = "ERROR"

        results.append({
            "stt": i,
            "cau_hoi": question,
            "trang_thai": status,
            "thoi_gian_s": elapsed,
            "domain": domain,
            "co_context": "Có" if context else "Không",
            "cau_tra_loi": answer,
            "danh_gia": "",  # Để trống cho user đánh giá
        })

        print(f"{'✅' if status == 'OK' else '❌'} ({elapsed}s)")

    # Write CSV
    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=[
            "stt", "cau_hoi", "trang_thai", "thoi_gian_s",
            "domain", "co_context", "cau_tra_loi", "danh_gia",
        ])
        writer.writeheader()
        writer.writerows(results)

    # Summary
    ok = sum(1 for r in results if r["trang_thai"] == "OK")
    avg_time = sum(r["thoi_gian_s"] for r in results) / len(results)
    print(f"\n{'='*60}")
    print(f"📊 KẾT QUẢ: {ok}/50 thành công")
    print(f"⏱️  Thời gian trung bình: {avg_time:.2f}s/câu")
    print(f"📁 File CSV: {OUTPUT_FILE}")
    print(f"{'='*60}")


if __name__ == "__main__":
    main()
