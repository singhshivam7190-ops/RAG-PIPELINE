import fitz  # PyMuPDF library
from pathlib import Path
from .schema import IngestedDocument

def parse_pdf(file_path: str) -> IngestedDocument:
    """Opens a digital PDF, reads all pages, and aggregates the text."""
    path = Path(file_path)
    doc = fitz.open(file_path)
    pages_text = []

    # Read pages one-by-one
    for page in doc:
        text = page.get_text("text")  # Extract plain text
        pages_text.append(text)

    # Join pages together
    full_text = "\n\n".join(pages_text).strip()

    return IngestedDocument(
        source=file_path,
        filename=path.name,
        doc_type="pdf",
        text=full_text,
        page_count=len(doc),
        char_count=len(full_text),
        extraction_method="pymupdf",
        warnings=[] if len(full_text) > 100 else ["Extremely short text -- this might be a scanned PDF image!"]
    )
