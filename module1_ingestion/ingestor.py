from pathlib import Path
from .pdf_parser import parse_pdf
from .docx_parser import parse_docx
from .ocr_parser import parse_scanned_pdf
from config import setup_logging

logger = setup_logging("ingestion")

MIN_TEXT_THRESHOLD = 200 # If a PDF has fewer than 200 characters, it is probably a scanned image!

def ingest(file_path: str):
    """Accepts any document path and outputs clean structured text."""
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Oops, cannot find that file at: {file_path}")

    extension = path.suffix.lower()

    if extension == ".docx":
        return parse_docx(file_path)

    elif extension == ".pdf":
        # Start by assuming it's a digital PDF
        result = parse_pdf(file_path)
        
        # If the result has almost no text, rerun using the OCR Engine
        if result.char_count < MIN_TEXT_THRESHOLD:
            logger.info(f"[{path.name}] Detected minimal text. Rerouting to OCR Engine...")
            return parse_scanned_pdf(file_path)
            
        return result
    else:
        raise ValueError(f"File type '{extension}' is not supported by this engine.")

def ingest_folder(folder_path: str) -> list:
    """Helper function to ingest all files in a folder.
    Now includes error handling so one bad file doesn't crash the entire pipeline.
    """
    folder = Path(folder_path)
    files = list(folder.glob("*.pdf")) + list(folder.glob("*.docx"))
    logger.info(f"Found {len(files)} files to process in {folder_path}.")
    
    results = []
    for file in files:
        try:
            results.append(ingest(str(file)))
        except Exception as e:
            logger.error(f"Failed to ingest '{file.name}': {e}")
            logger.warning(f"Skipping '{file.name}' and continuing with remaining files.")
    
    return results
