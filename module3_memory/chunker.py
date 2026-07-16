# module3_memory/chunker.py
from dataclasses import dataclass

@dataclass
class SearchableChunk:
    text: str
    field_name: str
    source_document: str
    filename: str
    raw_clause_text: str
    chunk_id: str

MAX_FALLBACK_QUOTE_LEN = 300  # keep fallback quotes short and readable

def _make_fallback_quote(field: str, content: str) -> str:
    content = content.strip()
    if len(content) > MAX_FALLBACK_QUOTE_LEN:
        content = content[:MAX_FALLBACK_QUOTE_LEN].rsplit(" ", 1)[0] + "..."
    return f"No raw citation available. Extracted summary: {content}"

def prepare_db_chunks(extracted) -> list[SearchableChunk]:
    """Flattens the structured JSON metadata into searchable blocks."""
    scalar_fields = {
        "territory": extracted.territory,
        "term": f"Term bounds: {extracted.term_start} to {extracted.term_end}",
        "content_covered": extracted.content_covered,
        "exclusivity": extracted.exclusivity,
        "governing_law": extracted.governing_law,
    }
    list_fields = {
        "usage_rights": extracted.usage_rights,
        "restrictions": extracted.restrictions,
        "parties": extracted.parties,
    }

    chunks = []

    # Scalar fields: one chunk each, same as before
    for field, val in scalar_fields.items():
        if not val:
            continue
        raw_legal_quote = (extracted.raw_clauses or {}).get(field, "")
        if not raw_legal_quote:
            raw_legal_quote = _make_fallback_quote(field, str(val))
        chunks.append(SearchableChunk(
            text=f"{field}: {val}",
            field_name=field,
            source_document=extracted.source_document,
            filename=extracted.filename,
            raw_clause_text=raw_legal_quote,
            chunk_id=f"{extracted.filename}_{field}",
        ))

    # List fields: ONE CHUNK PER ITEM, not one chunk for the whole list
    for field, items in list_fields.items():
        if not items:
            continue
        # Try to line up individual raw clauses if the model gave us a list;
        # otherwise fall back to a per-item summary quote.
        raw_clause_val = (extracted.raw_clauses or {}).get(field, "")
        raw_list = raw_clause_val if isinstance(raw_clause_val, list) else None

        for i, item in enumerate(items):
            if not item:
                continue
            if raw_list and i < len(raw_list) and raw_list[i]:
                raw_legal_quote = raw_list[i]
            elif isinstance(raw_clause_val, str) and raw_clause_val.strip():
                raw_legal_quote = raw_clause_val.strip()
            else:
                raw_legal_quote = _make_fallback_quote(field, str(item))

            chunks.append(SearchableChunk(
                text=f"{field}: {item}",
                field_name=field,
                source_document=extracted.source_document,
                filename=extracted.filename,
                raw_clause_text=raw_legal_quote,
                chunk_id=f"{extracted.filename}_{field}_{i}",
            ))

    # Add raw contract chunks to the vector database so we can search the full text!
    for i, chunk_text in enumerate(getattr(extracted, 'contract_chunks', [])):
        if chunk_text and chunk_text.strip():
            chunks.append(SearchableChunk(
                text=chunk_text.strip(),
                field_name="raw_contract_text",
                source_document=extracted.source_document,
                filename=extracted.filename,
                raw_clause_text=chunk_text.strip(),
                chunk_id=f"{extracted.filename}_raw_{i}",
            ))

    return chunks