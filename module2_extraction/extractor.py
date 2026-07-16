import ollama
import json
import re
from .prompts import SYSTEM_PROMPT, EXTRACTION_PROMPT, CLASSIFICATION_SYSTEM_PROMPT, CLASSIFICATION_PROMPT
from .schema import ExtractedRights
from config import OLLAMA_MODEL, CHUNK_SIZE, CHUNK_OVERLAP, setup_logging

logger = setup_logging("extraction")

# ──────────────────────────────────────────────────────────────
# Section-Aware Chunking
# ──────────────────────────────────────────────────────────────

# Common legal section delimiters
SECTION_PATTERN = re.compile(
    r'\n(?='
    r'(?:ARTICLE|SECTION|CLAUSE|SCHEDULE|EXHIBIT|ANNEX|PART|APPENDIX)\s+[IVXLCDM\d]'
    r'|(?:\d+\.)\s+[A-Z]'          # e.g. "4. TERRITORY"
    r'|\n[A-Z][A-Z\s]{4,}(?:\n|$)'  # ALL-CAPS HEADINGS
    r')',
    re.IGNORECASE
)

def chunk_text(text: str, max_chars: int = CHUNK_SIZE) -> list[str]:
    """Splits contracts into manageable chunks, preferring legal section boundaries.
    Falls back to character-based splitting with overlap for sections that are too long.
    """
    # First, try to split on legal section boundaries
    sections = SECTION_PATTERN.split(text)
    sections = [s.strip() for s in sections if s.strip()]
    
    chunks = []
    current_chunk = ""
    
    for section in sections:
        # If adding this section would exceed the limit, save current and start new
        if len(current_chunk) + len(section) > max_chars and current_chunk:
            chunks.append(current_chunk.strip())
            # Keep a small overlap from the end of the previous chunk
            overlap = current_chunk[-CHUNK_OVERLAP:] if len(current_chunk) > CHUNK_OVERLAP else ""
            current_chunk = overlap + "\n\n" + section
        elif len(section) > max_chars:
            # This single section is too long — sub-split it by character with overlap
            if current_chunk:
                chunks.append(current_chunk.strip())
                current_chunk = ""
            start = 0
            while start < len(section):
                chunks.append(section[start : start + max_chars])
                start += max_chars - CHUNK_OVERLAP
        else:
            current_chunk += "\n\n" + section
    
    if current_chunk.strip():
        chunks.append(current_chunk.strip())
    
    # Fallback: if section splitting produced nothing, use simple character split
    if not chunks:
        start = 0
        while start < len(text):
            chunks.append(text[start : start + max_chars])
            start += max_chars - CHUNK_OVERLAP
    
    return chunks

# ──────────────────────────────────────────────────────────────
# LLM Communication
# ──────────────────────────────────────────────────────────────

def extract_from_chunk(chunk: str) -> dict:
    """Communicates directly with the local Ollama LLM model."""
    try:
        response = ollama.chat(
            model=OLLAMA_MODEL,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": EXTRACTION_PROMPT + chunk},
            ],
            format="json"
        )
        content = response["message"]["content"].strip()
        
        # Super robust AI JSON cleanup (Sometimes AIs add text before/after the JSON)
        start_idx = content.find('{')
        end_idx = content.rfind('}')
        if start_idx != -1 and end_idx != -1:
            clean_json = content[start_idx:end_idx+1]
            return json.loads(clean_json)
        return {}
        
    except Exception as e:
        logger.warning(f"Failed to parse chunk due to: {e}")
        return {}


def llm_classify(query: str, clauses: list[dict]) -> dict:
    """Uses the LLM to classify whether an action is CLEARED, RESTRICTED, or NO AGREEMENT.
    This replaces the brittle keyword-based approach with context-aware reasoning.
    """
    clause_text = "\n\n".join(
        f"[From: {c.get('filename', 'unknown')} | Field: {c.get('field_name', 'unknown')}]\n{c.get('raw_clause_text', c.get('matched_text', ''))}"
        for c in clauses
    )
    
    prompt = CLASSIFICATION_PROMPT.format(query=query, clauses=clause_text)
    
    try:
        response = ollama.chat(
            model=OLLAMA_MODEL,
            messages=[
                {"role": "system", "content": CLASSIFICATION_SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ]
        )
        content = response["message"]["content"].strip()
        
        start_idx = content.find('{')
        end_idx = content.rfind('}')
        if start_idx != -1 and end_idx != -1:
            return json.loads(content[start_idx:end_idx+1])
        
        return {"verdict": "NO AGREEMENT ON FILE", "reasoning": "LLM response could not be parsed."}
    except Exception as e:
        logger.warning(f"LLM classification failed: {e}")
        return {"verdict": "NO AGREEMENT ON FILE", "reasoning": f"Classification error: {e}"}


# ──────────────────────────────────────────────────────────────
# Merging & Pipeline Entry
# ──────────────────────────────────────────────────────────────

def merge_results(results: list[dict]) -> dict:
    """Merges several extraction dictionaries into one coherent contract output."""
    merged = results[0].copy()
    for res in results[1:]:
        # Merge lists without duplicates
        for key in ["parties", "content_ids", "usage_rights", "restrictions"]:
            m_val = merged.get(key)
            r_val = res.get(key)
            
            if r_val:
                m_list = m_val if isinstance(m_val, list) else ([m_val] if m_val else [])
                r_list = r_val if isinstance(r_val, list) else ([r_val] if r_val else [])
                
                combined = []
                for item in m_list + r_list:
                    if item not in combined:
                        combined.append(item)
                merged[key] = combined
        # Fill in single-value fields if they were missing in chunk 1
        for key in ["licensor", "licensee", "territory", "term_start", "term_end", "governing_law"]:
            if not merged.get(key) and res.get(key):
                merged[key] = res[key]
        
        # Merge raw_clauses to preserve verbatim text across all chunks
        if "raw_clauses" in res and isinstance(res["raw_clauses"], dict):
            if "raw_clauses" not in merged or not isinstance(merged["raw_clauses"], dict):
                merged["raw_clauses"] = {}
            for rc_key, rc_val in res["raw_clauses"].items():
                if rc_val:
                    if merged["raw_clauses"].get(rc_key):
                        merged["raw_clauses"][rc_key] = f"{merged['raw_clauses'][rc_key]}\n\n...\n\n{rc_val}"
                    else:
                        merged["raw_clauses"][rc_key] = rc_val
    return merged

def extract_rights(doc) -> ExtractedRights:
    """The main entry point for Module 2."""
    chunks = chunk_text(doc.text)
    logger.info(f"Running extraction over {len(chunks)} chunk(s)...")
    
    results = []
    for i, chunk in enumerate(chunks):
        logger.debug(f"Processing chunk {i+1}/{len(chunks)} ({len(chunk)} chars)")
        res = extract_from_chunk(chunk)
        if res:
            results.append(res)
            
    if not results:
        results = [{}] # Fallback
        
    merged = merge_results(results) if len(results) > 1 else results[0]
    
    # Check for empty fields to calculate a basic confidence metric
    missing_fields = [k for k, v in merged.items() if not v]
    confidence = round(1.0 - (len(missing_fields) / 14), 2)

    return ExtractedRights(
        source_document=doc.source,
        filename=doc.filename,
        parties=merged.get("parties", []),
        licensor=merged.get("licensor", ""),
        licensee=merged.get("licensee", ""),
        content_covered=merged.get("content_covered", ""),
        content_ids=merged.get("content_ids", []),
        usage_rights=merged.get("usage_rights", []),
        restrictions=merged.get("restrictions", []),
        territory=merged.get("territory", ""),
        term_start=merged.get("term_start", ""),
        term_end=merged.get("term_end", ""),
        renewal_conditions=merged.get("renewal_conditions", ""),
        exclusivity=merged.get("exclusivity", ""),
        royalty_or_fee=merged.get("royalty_or_fee", ""),
        governing_law=merged.get("governing_law", ""),
        raw_clauses=merged.get("raw_clauses", {}),
        confidence_score=confidence,
        extraction_warnings=missing_fields,
        contract_chunks=chunks
    )
