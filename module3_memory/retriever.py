from dataclasses import dataclass
from .vector_store import collection, EMBED_MODEL
from config import TOP_K_RESULTS, setup_logging

logger = setup_logging("memory.retriever")

@dataclass
class RetrievedResult:
    matched_text: str
    field_name: str
    filename: str
    source_document: str
    raw_clause_text: str
    similarity_score: float 

def search_database(question: str, top_k: int = TOP_K_RESULTS) -> list[RetrievedResult]:
    """Searches local storage for clauses related to user query."""
    query_vector = EMBED_MODEL.encode("query: " + question).tolist()
    
    results = collection.query(
        query_embeddings=[query_vector],
        n_results=top_k,
        include=["documents", "metadatas", "distances"]
    )
    
    output = []
    if not results or not results["documents"] or len(results["documents"][0]) == 0:
        logger.info(f"No results found for query: '{question[:80]}...'")
        return []

    for doc, meta, distance in zip(
        results["documents"][0], results["metadatas"][0], results["distances"][0]
    ):
        similarity = round(1.0 - distance, 3)
        output.append(RetrievedResult(
            matched_text=doc,
            field_name=meta["field_name"],
            filename=meta["filename"],
            source_document=meta["source_document"],
            raw_clause_text=meta.get("raw_clause_text", "No citation attached."),
            similarity_score=similarity
        ))
    
    logger.debug(f"Found {len(output)} results (top score: {output[0].similarity_score if output else 'N/A'})")
    return output
