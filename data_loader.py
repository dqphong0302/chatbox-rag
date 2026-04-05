"""
data_loader.py — Nạp dữ liệu đa định dạng (PDF, TXT, DOCX, Ảnh)
===================================================================
Module xử lý file upload từ Streamlit, trích xuất text và trả về
LangChain Document objects để pipeline RAG có thể xử lý tiếp.

Hỗ trợ: .pdf, .txt, .docx, .png, .jpg, .jpeg
"""

import io
import tempfile
from pathlib import Path

from langchain_core.documents import Document

# =============================================================================
# HÀM NẠP FILE CHÍNH
# =============================================================================


def load_file(uploaded_file) -> list[Document]:
    """
    Dispatch nạp file theo extension.

    Args:
        uploaded_file: Streamlit UploadedFile object.

    Returns:
        List[Document] — mỗi Document chứa page_content và metadata.

    Raises:
        ValueError: Nếu định dạng file không được hỗ trợ.
    """
    filename = uploaded_file.name
    suffix = Path(filename).suffix.lower()

    loaders = {
        ".pdf": _load_pdf,
        ".txt": _load_txt,
        ".docx": _load_docx,
        ".png": _load_image,
        ".jpg": _load_image,
        ".jpeg": _load_image,
    }

    loader = loaders.get(suffix)
    if loader is None:
        raise ValueError(
            f"Định dạng '{suffix}' chưa được hỗ trợ. "
            f"Các định dạng hỗ trợ: {', '.join(loaders.keys())}"
        )

    return loader(uploaded_file)


# =============================================================================
# LOADERS THEO ĐỊNH DẠNG
# =============================================================================


def _load_pdf(uploaded_file) -> list[Document]:
    """Trích xuất text từ PDF bằng pypdf."""
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(uploaded_file.read()))
    documents = []

    for i, page in enumerate(reader.pages):
        text = page.extract_text()
        if text and text.strip():
            documents.append(
                Document(
                    page_content=text.strip(),
                    metadata={
                        "source": uploaded_file.name,
                        "page": i + 1,
                        "type": "pdf",
                    },
                )
            )

    return documents


def _load_txt(uploaded_file) -> list[Document]:
    """Đọc file text UTF-8."""
    content = uploaded_file.read().decode("utf-8")

    if not content.strip():
        return []

    return [
        Document(
            page_content=content.strip(),
            metadata={
                "source": uploaded_file.name,
                "type": "txt",
            },
        )
    ]


def _load_docx(uploaded_file) -> list[Document]:
    """Đọc file DOCX bằng python-docx."""
    from docx import Document as DocxDocument

    doc = DocxDocument(io.BytesIO(uploaded_file.read()))

    paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
    content = "\n".join(paragraphs)

    if not content.strip():
        return []

    return [
        Document(
            page_content=content.strip(),
            metadata={
                "source": uploaded_file.name,
                "type": "docx",
            },
        )
    ]


def _load_image(uploaded_file) -> list[Document]:
    """OCR ảnh bằng pytesseract + Pillow."""
    try:
        import pytesseract
        from PIL import Image
    except ImportError:
        raise ImportError(
            "Cần cài pytesseract và Pillow để xử lý ảnh. "
            "Chạy: pip install pytesseract Pillow\n"
            "Và cài Tesseract OCR: https://github.com/tesseract-ocr/tesseract"
        )

    # Lưu file tạm để xử lý
    with tempfile.NamedTemporaryFile(
        suffix=Path(uploaded_file.name).suffix, delete=False
    ) as tmp:
        tmp.write(uploaded_file.read())
        tmp_path = tmp.name

    try:
        image = Image.open(tmp_path)
        # Sử dụng tiếng Việt + Anh cho OCR
        text = pytesseract.image_to_string(image, lang="vie+eng")

        if not text.strip():
            return []

        return [
            Document(
                page_content=text.strip(),
                metadata={
                    "source": uploaded_file.name,
                    "type": "image_ocr",
                },
            )
        ]
    finally:
        Path(tmp_path).unlink(missing_ok=True)


# =============================================================================
# TIỆN ÍCH
# =============================================================================


def get_supported_extensions() -> list[str]:
    """Trả về danh sách extension được hỗ trợ."""
    return ["pdf", "txt", "docx", "png", "jpg", "jpeg"]


def get_combined_text(documents: list[Document]) -> str:
    """Ghép nội dung tất cả documents thành 1 chuỗi (dùng cho domain detection)."""
    return "\n".join(doc.page_content for doc in documents)
