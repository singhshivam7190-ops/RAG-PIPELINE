import fitz  # PyMuPDF
import pytesseract
from PIL import Image
import io
from pathlib import Path
from .schema import IngestedDocument

MIN_CHARS_PER_PAGE = 40  # below this, assume scanned/image content

def _ocr_page(page, zoom: float = 3.0) -> str:
    """Rasterizes a page and runs OCR — used when digital text extraction fails."""
    mat = fitz.Matrix(zoom, zoom)
    pix = page.get_pixmap(matrix=mat)
    img = Image.open(io.BytesIO(pix.tobytes("png")))
    return pytesseract.image_to_string(img)

def parse_pdf(file_path: str) -> IngestedDocument:
    """Opens a PDF, extracts digital text, and OCR-falls-back on image-heavy pages
    (scanned stamps, seals, handwritten signature blocks, etc.)."""
    path = Path(file_path)
    doc = fitz.open(file_path)
    pages_text = []
    ocr_pages = []

    for i, page in enumerate(doc):
        text = page.get_text("text").strip()

        # If the page has little/no digital text, it's likely a scan/stamp/image —
        # fall back to OCR instead of leaving it blank.
        if len(text) < MIN_CHARS_PER_PAGE:
            ocr_text = _ocr_page(page)
            if len(ocr_text.strip()) > len(text):
                text = ocr_text.strip()
                ocr_pages.append(i + 1)

        pages_text.append(text)

    full_text = "\n\n".join(pages_text).strip()

    warnings = []
    if len(full_text) < 100:
        warnings.append("Extremely short text -- this might be a scanned PDF image!")
    if ocr_pages:
        warnings.append(f"OCR fallback used on page(s): {ocr_pages}")

    return IngestedDocument(
        source=file_path,
        filename=path.name,
        doc_type="pdf",
        text=full_text,
        page_count=len(doc),
        char_count=len(full_text),
        extraction_method="pymupdf+ocr" if ocr_pages else "pymupdf",
        warnings=warnings
    )