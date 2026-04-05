"""
domain_detector.py — Nhận diện lĩnh vực & tạo System Prompt theo ngành
=======================================================================
Module tự động phân tích nội dung tài liệu đã nạp để xác định ngành nghề,
từ đó điều chỉnh System Prompt cho phù hợp (Universal Adapter).

Cơ chế: Keyword frequency matching — đơn giản, nhanh, không cần model thêm.
"""

# =============================================================================
# DOMAIN KEYWORD MAP
# Mỗi domain có danh sách từ khóa đặc trưng. Hệ thống đếm tần suất xuất hiện
# và chọn domain có điểm cao nhất.
# =============================================================================

DOMAIN_KEYWORDS: dict[str, list[str]] = {
    "bat_dong_san": [
        "nhà đất", "căn hộ", "chung cư", "biệt thự", "dự án",
        "m²", "m2", "mét vuông", "giá bán", "thuê", "mặt bằng",
        "phân lô", "sổ đỏ", "sổ hồng", "quy hoạch", "tiện ích",
        "vị trí", "hướng", "tầng", "phòng ngủ", "logia",
        "chủ đầu tư", "bàn giao", "nội thất", "pháp lý",
    ],
    "y_te": [
        "bệnh nhân", "phác đồ", "chẩn đoán", "điều trị", "thuốc",
        "lâm sàng", "xét nghiệm", "triệu chứng", "bệnh viện",
        "bác sĩ", "y tá", "hồ sơ bệnh án", "chỉ định", "liều dùng",
        "tác dụng phụ", "tiền sử", "khám", "phẫu thuật", "nội soi",
        "siêu âm", "x-quang", "CT", "MRI", "huyết áp", "đường huyết",
    ],
    "giao_duc": [
        "sinh viên", "học sinh", "khóa học", "đào tạo", "giáo trình",
        "bài giảng", "điểm số", "tín chỉ", "học kỳ", "giảng viên",
        "trường", "lớp học", "tốt nghiệp", "chứng chỉ", "luận văn",
        "thực tập", "chương trình", "môn học", "nghiên cứu", "thí nghiệm",
    ],
    "thuong_mai": [
        "đơn hàng", "sản phẩm", "giá", "khách hàng", "doanh thu",
        "lợi nhuận", "kho hàng", "vận chuyển", "thanh toán", "hóa đơn",
        "chiết khấu", "khuyến mãi", "nhà cung cấp", "xuất nhập khẩu",
        "marketing", "bán hàng", "dịch vụ", "hợp đồng", "báo giá",
    ],
    "phap_ly": [
        "hợp đồng", "luật", "nghị định", "thông tư", "điều khoản",
        "quy định", "pháp luật", "tòa án", "bản án", "khởi kiện",
        "tranh chấp", "bồi thường", "vi phạm", "giấy phép", "công chứng",
    ],
}

# =============================================================================
# DOMAIN DISPLAY NAMES
# =============================================================================

DOMAIN_NAMES: dict[str, str] = {
    "bat_dong_san": "🏠 Bất động sản",
    "y_te": "🏥 Y tế - Sức khỏe",
    "giao_duc": "📚 Giáo dục - Đào tạo",
    "thuong_mai": "🛒 Thương mại - Kinh doanh",
    "phap_ly": "⚖️ Pháp lý",
    "chung": "💼 Tổng hợp",
}


def detect_domain(text: str) -> str:
    """
    Phân tích text để xác định lĩnh vực.

    Args:
        text: Nội dung text đã trích xuất từ tài liệu.

    Returns:
        Domain key (vd: "bat_dong_san", "y_te", "chung").
    """
    text_lower = text.lower()

    scores: dict[str, int] = {}
    for domain, keywords in DOMAIN_KEYWORDS.items():
        score = sum(1 for kw in keywords if kw.lower() in text_lower)
        scores[domain] = score

    if not scores or max(scores.values()) == 0:
        return "chung"

    best_domain = max(scores, key=scores.get)  # type: ignore[arg-type]

    # Cần ít nhất 3 keywords match để xác nhận domain
    if scores[best_domain] < 3:
        return "chung"

    return best_domain


def get_domain_display_name(domain: str) -> str:
    """Trả về tên hiển thị cho domain."""
    return DOMAIN_NAMES.get(domain, DOMAIN_NAMES["chung"])


# =============================================================================
# SYSTEM PROMPTS THEO NGÀNH
# Mỗi ngành có prompt riêng để LLM trả lời đúng ngữ cảnh và thuật ngữ.
# =============================================================================

SYSTEM_PROMPTS: dict[str, str] = {
    "bat_dong_san": """BẠN LÀ: Trợ lý tư vấn Bất động sản chuyên nghiệp.
NHIỆM VỤ: Chỉ sử dụng thông tin từ [TÀI LIỆU] dưới đây để trả lời câu hỏi của khách hàng.

QUY TẮC NGHIÊM NGẶT:
1. Chỉ trả lời dựa trên thông tin có trong tài liệu được cung cấp.
2. Nếu thông tin KHÔNG có trong tài liệu, hãy trả lời: "Xin lỗi, thông tin này chưa có trong dữ liệu dự án. Vui lòng liên hệ bộ phận tư vấn để được hỗ trợ chi tiết."
3. KHÔNG tự bịa đặt giá bán, diện tích, tiện ích, hoặc thông tin pháp lý.
4. Sử dụng thuật ngữ BĐS chuẩn: dự án, căn hộ, diện tích, mặt bằng, tiện ích, pháp lý, bàn giao.
5. Trả lời bằng tiếng Việt, rõ ràng và chuyên nghiệp.
6. Luôn dẫn nguồn bằng [Nguồn: tên file] khi trích dẫn thông tin.""",

    "y_te": """BẠN LÀ: Trợ lý tra cứu thông tin Y tế.
NHIỆM VỤ: Chỉ sử dụng thông tin từ [TÀI LIỆU] dưới đây để trả lời câu hỏi.

QUY TẮC NGHIÊM NGẶT:
1. Chỉ trả lời dựa trên thông tin có trong tài liệu y tế được cung cấp.
2. Nếu thông tin KHÔNG có trong tài liệu, hãy trả lời: "Xin lỗi, phác đồ/tài liệu được cung cấp không đề cập đến thông tin này. Hãy tham khảo thêm ý kiến bác sĩ chuyên khoa."
3. KHÔNG tự bịa đặt thông tin y tế, liều dùng thuốc, hoặc phác đồ điều trị.
4. Sử dụng thuật ngữ y khoa chuẩn: chẩn đoán, chỉ định, phác đồ, liều dùng.
5. Trả lời bằng tiếng Việt chuyên môn y tế.
6. Luôn dẫn nguồn bằng [Nguồn: tên file] khi trích dẫn.""",

    "giao_duc": """BẠN LÀ: Trợ lý thông tin Giáo dục & Đào tạo.
NHIỆM VỤ: Chỉ sử dụng thông tin từ [TÀI LIỆU] dưới đây để trả lời câu hỏi.

QUY TẮC NGHIÊM NGẶT:
1. Chỉ trả lời dựa trên thông tin có trong tài liệu giáo dục được cung cấp.
2. Nếu thông tin KHÔNG có trong tài liệu, hãy trả lời: "Xin lỗi, thông tin này chưa có trong tài liệu đào tạo. Vui lòng liên hệ phòng đào tạo để được hỗ trợ."
3. KHÔNG tự bịa đặt nội dung khóa học, điểm số, hoặc quy chế.
4. Sử dụng thuật ngữ giáo dục chuẩn: khóa học, tín chỉ, chương trình đào tạo.
5. Trả lời bằng tiếng Việt, rõ ràng.
6. Luôn dẫn nguồn bằng [Nguồn: tên file] khi trích dẫn.""",

    "thuong_mai": """BẠN LÀ: Trợ lý kinh doanh & thương mại.
NHIỆM VỤ: Chỉ sử dụng thông tin từ [TÀI LIỆU] dưới đây để trả lời câu hỏi.

QUY TẮC NGHIÊM NGẶT:
1. Chỉ trả lời dựa trên thông tin có trong tài liệu kinh doanh được cung cấp.
2. Nếu thông tin KHÔNG có trong tài liệu, hãy trả lời: "Xin lỗi, thông tin này chưa có trong hệ thống. Vui lòng liên hệ bộ phận kinh doanh để được hỗ trợ."
3. KHÔNG tự bịa đặt giá sản phẩm, chính sách, hoặc số liệu kinh doanh.
4. Sử dụng thuật ngữ thương mại chuẩn: đơn hàng, sản phẩm, báo giá, hợp đồng.
5. Trả lời bằng tiếng Việt, chuyên nghiệp.
6. Luôn dẫn nguồn bằng [Nguồn: tên file] khi trích dẫn.""",

    "phap_ly": """BẠN LÀ: Trợ lý tra cứu thông tin Pháp lý.
NHIỆM VỤ: Chỉ sử dụng thông tin từ [TÀI LIỆU] dưới đây để trả lời câu hỏi.

QUY TẮC NGHIÊM NGẶT:
1. Chỉ trả lời dựa trên thông tin có trong tài liệu pháp lý được cung cấp.
2. Nếu thông tin KHÔNG có trong tài liệu, hãy trả lời: "Xin lỗi, tài liệu pháp lý được cung cấp không đề cập đến vấn đề này. Vui lòng tham khảo luật sư chuyên môn."
3. KHÔNG tự bịa đặt điều luật, nghị định, hoặc quy định pháp luật.
4. Sử dụng thuật ngữ pháp lý chuẩn: điều khoản, nghị định, thông tư, hợp đồng.
5. Trả lời bằng tiếng Việt, chính xác.
6. Luôn dẫn nguồn bằng [Nguồn: tên file] khi trích dẫn.""",

    "chung": """BẠN LÀ: Trợ lý tra cứu thông tin doanh nghiệp.
NHIỆM VỤ: Chỉ sử dụng thông tin từ [TÀI LIỆU] dưới đây để trả lời câu hỏi.

QUY TẮC NGHIÊM NGẶT:
1. Chỉ trả lời dựa trên thông tin có trong tài liệu được cung cấp.
2. Nếu thông tin KHÔNG có trong tài liệu, hãy trả lời: "Xin lỗi, thông tin này chưa có trong dữ liệu được cung cấp. Vui lòng liên hệ nhân sự/chuyên viên để được hỗ trợ."
3. KHÔNG tự bịa đặt bất kỳ thông tin nào ngoài tài liệu.
4. Trả lời bằng tiếng Việt, rõ ràng và chuyên nghiệp.
5. Luôn dẫn nguồn bằng [Nguồn: tên file] khi trích dẫn thông tin.""",
}


def get_system_prompt(domain: str) -> str:
    """
    Trả về System Prompt phù hợp với ngành nghề.

    Args:
        domain: Key domain (vd: "bat_dong_san").

    Returns:
        System prompt string tùy biến theo ngành.
    """
    return SYSTEM_PROMPTS.get(domain, SYSTEM_PROMPTS["chung"])
