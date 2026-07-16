from enum import Enum
from module2_extraction.extractor import llm_classify
from config import SIMILARITY_THRESHOLD, setup_logging

logger = setup_logging("query.classifier")

class LicensingStatus(str, Enum):
    CLEARED = "CLEARED"
    RESTRICTED = "RESTRICTED"
    AGREEMENT_FOUND = "AGREEMENT_FOUND"
    NO_AGREEMENT = "NO AGREEMENT ON FILE"

# Key terms indicating a restriction (kept as fast-path fallback)
RESTRICTION_BUZZWORDS = [
    "restriction", "prohibited", "shall not", "excluded", 
    "not allowed", "cannot", "forbidden", "limitations", "must not"
]

def classify_query(query: str, search_results: list) -> tuple:
    """Examines database matches to determine if an action is permitted.
    
    Uses a two-stage approach:
      1. Filter by similarity threshold
      2. Send to LLM for context-aware classification (falls back to keyword matching)
    """
    strong_matches = [r for r in search_results if r.similarity_score >= SIMILARITY_THRESHOLD]
    
    if not strong_matches:
        logger.info("No strong matches found — returning NO AGREEMENT.")
        return LicensingStatus.NO_AGREEMENT, [], "No matching contract clauses found in the database."

    # ── Stage 2: LLM-powered classification ──
    try:
        clause_dicts = [
            {
                "filename": m.filename,
                "field_name": m.field_name,
                "matched_text": m.matched_text,
                "raw_clause_text": m.raw_clause_text,
            }
            for m in strong_matches
        ]
        
        llm_result = llm_classify(query, clause_dicts)
        verdict_str = llm_result.get("verdict", "").upper().strip()
        reasoning = llm_result.get("reasoning", "")
        
        if "CLEARED" in verdict_str:
            logger.info(f"LLM verdict: CLEARED — {reasoning}")
            return LicensingStatus.CLEARED, strong_matches, reasoning
        elif "RESTRICTED" in verdict_str:
            logger.info(f"LLM verdict: RESTRICTED — {reasoning}")
            return LicensingStatus.RESTRICTED, strong_matches, reasoning
        elif "AGREEMENT_FOUND" in verdict_str or "INFO" in verdict_str:
            logger.info(f"LLM verdict: AGREEMENT_FOUND — {reasoning}")
            return LicensingStatus.AGREEMENT_FOUND, strong_matches, reasoning
        else:
            logger.info(f"LLM verdict: NO AGREEMENT — {reasoning}")
            return LicensingStatus.NO_AGREEMENT, strong_matches, reasoning
            
    except Exception as e:
        logger.warning(f"LLM classification failed, falling back to keyword matching: {e}")
        return _keyword_fallback(strong_matches)


def _keyword_fallback(strong_matches: list) -> tuple:
    """Original keyword-based classification as a fallback."""
    for match in strong_matches:
        if match.field_name == "restrictions":
            if any(word in match.raw_clause_text.lower() for word in RESTRICTION_BUZZWORDS):
                return LicensingStatus.RESTRICTED, strong_matches, "Keyword match: restriction buzzword detected."

    for match in strong_matches:
        if match.field_name == "usage_rights":
            return LicensingStatus.CLEARED, strong_matches, "Keyword match: usage rights clause found."

    return LicensingStatus.NO_AGREEMENT, strong_matches, "No conclusive match via keyword fallback."
