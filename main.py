import json
import argparse
import sys
from pathlib import Path
from dataclasses import asdict
from config import OLLAMA_MODEL, OLLAMA_BASE_URL, TESSERACT_PATH, setup_logging

logger = setup_logging("pipeline")

def check_prerequisites() -> bool:
    """Verifies that Ollama and Tesseract are available before starting."""
    all_ok = True
    
    # Check Tesseract
    tesseract_path = Path(TESSERACT_PATH)
    if tesseract_path.exists():
        logger.info(f"✓ Tesseract found at {TESSERACT_PATH}")
    else:
        logger.warning(f"✗ Tesseract NOT found at {TESSERACT_PATH} — OCR for scanned PDFs will fail.")
        logger.warning(f"  Download from: https://github.com/UB-Mannheim/tesseract/wiki")
    
    # Check Ollama
    try:
        import ollama
        models = ollama.list()
        model_names = [m.get("name", m.get("model", "")) for m in models.get("models", [])]
        # Check if the configured model (or a tagged variant) is available
        if any(OLLAMA_MODEL in name for name in model_names):
            logger.info(f"✓ Ollama is running and '{OLLAMA_MODEL}' model is available.")
        else:
            logger.error(f"✗ Ollama is running but '{OLLAMA_MODEL}' model is not pulled.")
            logger.error(f"  Run: ollama pull {OLLAMA_MODEL}")
            all_ok = False
    except Exception as e:
        logger.error(f"✗ Cannot connect to Ollama at {OLLAMA_BASE_URL}: {e}")
        logger.error(f"  Make sure Ollama is installed and running (ollama serve).")
        all_ok = False
    
    return all_ok


def start_pipeline(file_filter: str = None, reprocess: bool = False):
    """Main pipeline: ingest → extract → store."""
    from module1_ingestion.ingestor import ingest_folder, ingest
    from module2_extraction.extractor import extract_rights
    from module3_memory.chunker import prepare_db_chunks
    from module3_memory.vector_store import save_all_chunks

    # Make sure we have directories to read and write data!
    Path("data/raw").mkdir(parents=True, exist_ok=True)
    Path("data/processed").mkdir(parents=True, exist_ok=True)

    print("==========================================================")
    print("      ADSTITCH LICENSING INTELLIGENCE PIPELINE RUNNER     ")
    print("==========================================================")
    
    # Pre-flight checks
    if not check_prerequisites():
        logger.error("Pre-flight checks failed. Fix the issues above and try again.")
        sys.exit(1)
    
    # 1. Ingestion
    if file_filter:
        # Process a single specific file
        file_path = Path("data/raw") / file_filter
        if not file_path.exists():
            logger.error(f"File not found: {file_path}")
            sys.exit(1)
        ingested_docs = [ingest(str(file_path))]
        logger.info(f"Processing single file: {file_filter}")
    else:
        ingested_docs = ingest_folder("data/raw")
    
    if not ingested_docs:
        logger.warning("data/raw/ is empty! Place your PDF/Word contracts there first.")
        return

    # Skip already-processed files unless --reprocess is set
    if not reprocess and not file_filter:
        already_processed = set()
        processed_dir = Path("data/processed")
        for p in processed_dir.glob("*.json"):
            already_processed.add(p.stem)  # e.g. "contract.pdf"
        
        before_count = len(ingested_docs)
        ingested_docs = [d for d in ingested_docs if d.filename not in already_processed]
        skipped = before_count - len(ingested_docs)
        if skipped > 0:
            logger.info(f"Skipping {skipped} already-processed file(s). Use --reprocess to force.")
        
        if not ingested_docs:
            logger.info("All files already processed. Nothing to do.")
            return

    # 2. AI Extraction & Vector Database Saving
    for doc in ingested_docs:
        logger.info(f"Processing File: {doc.filename}")
        
        try:
            extracted_data = extract_rights(doc)
            
            backup_path = Path("data/processed") / f"{doc.filename}.json"
            with open(backup_path, "w") as backup_file:
                json.dump(asdict(extracted_data), backup_file, indent=2)
                
            logger.info(f"  → Extracted metadata saved to {backup_path}")

            db_chunks = prepare_db_chunks(extracted_data)
            save_all_chunks(db_chunks)
        except Exception as e:
            logger.error(f"  ✗ Failed to process '{doc.filename}': {e}")
            logger.warning(f"  Skipping and continuing with remaining files.")

    print("\n==========================================================")
    print("  Pipeline Complete! Boot up the Web API using the command below:")
    print("  uvicorn module4_query.api:app --reload --port 8000")
    print("==========================================================")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="AdStitch Licensing Intelligence Pipeline")
    parser.add_argument("--file", type=str, help="Process a single specific file from data/raw/")
    parser.add_argument("--reprocess", action="store_true", help="Force re-process all files, even if already done")
    parser.add_argument("--check", action="store_true", help="Run pre-flight checks only (don't process files)")
    args = parser.parse_args()
    
    if args.check:
        print("Running pre-flight checks...")
        check_prerequisites()
    else:
        start_pipeline(file_filter=args.file, reprocess=args.reprocess)
