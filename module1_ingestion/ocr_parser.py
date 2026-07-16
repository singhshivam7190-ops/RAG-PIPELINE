import fitz
import pytesseract
import cv2
import numpy as np
from PIL import Image
from pathlib import Path
from .schema import IngestedDocument
from config import TESSERACT_PATH, setup_logging

logger = setup_logging("ingestion.ocr")

# Use configurable Tesseract path instead of hardcoded value
pytesseract.pytesseract.tesseract_cmd = TESSERACT_PATH

def preprocess_image(pil_image):
    """Enhances the image so the OCR engine can read blurry text easily."""
    img = np.array(pil_image)
    
    # 1. Convert image to grayscale
    gray = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)
    
    # 2. Denoise (smooth out paper grain artifacts)
    denoised = cv2.fastNlMeansDenoising(gray)
    
    # 3. Apply Thresholding (makes text purely black and background white)
    _, thresh = cv2.threshold(denoised, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    
    return Image.fromarray(thresh)

def parse_scanned_pdf(file_path: str) -> IngestedDocument:
    """Converts PDF pages into clean images, then reads them with OCR."""
    path = Path(file_path)
    doc = fitz.open(file_path)
    page_texts = []

    for page_num, page in enumerate(doc):
        # Render page at high resolution
        matrix = fitz.Matrix(300/72, 300/72)
        pixmap = page.get_pixmap(matrix=matrix)
        
        # Turn into a standard image
        img = Image.frombytes("RGB", [pixmap.width, pixmap.height], pixmap.samples)
        
        # Run our image enhancement function
        processed_img = preprocess_image(img)

        # Extract text (eng = English)
        text = pytesseract.image_to_string(
            processed_img,
            lang="eng",
            config="--oem 3 --psm 6"
        )
        page_texts.append(text)
        logger.info(f"OCR Scanner: Processed page {page_num + 1}/{len(doc)}")

    full_text = "\n\n".join(page_texts).strip()
    return IngestedDocument(
        source=file_path,
        filename=path.name,
        doc_type="scanned_pdf",
        text=full_text,
        page_count=len(doc),
        char_count=len(full_text),
        extraction_method="tesseract",
        warnings=["OCR text extracted. Watch for minor spelling errors."]
    )
