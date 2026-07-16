from dataclasses import dataclass
from typing import Literal

@dataclass
class IngestedDocument:
    source: str               # The full file path on your computer
    filename: str             # The file name (e.g., "agreement.pdf")
    doc_type: Literal["pdf", "docx", "scanned_pdf"]
    text: str                 # The clean raw text we pulled out
    page_count: int           # How many pages it was
    char_count: int           # Number of letters/characters inside
    extraction_method: str    # Which tool we used
    warnings: list[str]       # Any issues encountered during extraction

