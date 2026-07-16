from docx import Document
from pathlib import Path
from .schema import IngestedDocument

def parse_docx(file_path: str) -> IngestedDocument:
    """Reads Microsoft Word Documents, including any content locked in tables."""
    path = Path(file_path)
    doc = Document(file_path)
    text_parts = []

    # Extract regular paragraphs
    for para in doc.paragraphs:
        if para.text.strip():
            text_parts.append(para.text.strip())

    # Extract from tables
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                cell_text = cell.text.strip()
                if cell_text and cell_text not in text_parts:
                    text_parts.append(cell_text)

    full_text = "\n".join(text_parts)

    return IngestedDocument(
        source=file_path,
        filename=path.name,
        doc_type="docx",
        text=full_text,
        page_count=len(doc.sections),
        char_count=len(full_text),
        extraction_method="python-docx",
        warnings=[]
    )
